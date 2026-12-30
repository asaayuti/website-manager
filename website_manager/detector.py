"""Deteksi service web lokal: socket listen -> PID -> unit systemd -> probe HTTP."""

from __future__ import annotations

import os
import re
import socket
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from .naming import (
    clean_service_name,
    clean_title,
    derive_monogram,
    is_human_title,
    pick_color,
    prettify_slug,
)
from .probe import ProbeResult, build_url, probe_http

# Port infrastruktur yang bukan "website milik user".
DEFAULT_IGNORE_PORTS = frozenset(
    {
        53,  # DNS
        631,  # CUPS
        3389,  # remote desktop
        4747,  # opencode-cli
        5037,  # adb
        7777,  # stitch proxy
        8384,
        22000,  # syncthing
        19988,  # browse CDP
        20241,
        20242,  # cloudflared
        24180,  # agy-byom
        49374,  # opencode-cli
    }
)


@dataclass(frozen=True)
class Listener:
    ip: str
    port: int
    inode: str


def _decode_proc_ip(hex_ip: str, v6: bool) -> str:
    if v6:
        raw = bytes.fromhex(hex_ip)
        packed = b"".join(raw[i : i + 4][::-1] for i in range(0, 16, 4))
        return socket.inet_ntop(socket.AF_INET6, packed)
    return socket.inet_ntoa(struct.pack("<I", int(hex_ip, 16)))


def parse_proc_net(text: str, v6: bool = False) -> list[Listener]:
    """Parse isi /proc/net/tcp atau /proc/net/tcp6, kembalikan socket berstatus LISTEN."""
    listeners: list[Listener] = []
    for line in text.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 10 or parts[3] != "0A":
            continue
        try:
            hex_ip, hex_port = parts[1].split(":")
            port = int(hex_port, 16)
            ip = _decode_proc_ip(hex_ip, v6)
        except (ValueError, OSError):
            continue
        inode = parts[9]
        if port <= 0 or inode == "0":
            continue
        listeners.append(Listener(ip=ip, port=port, inode=inode))
    return listeners


def read_listeners(proc_root: str = "/proc") -> list[Listener]:
    listeners: list[Listener] = []
    for name, v6 in (("net/tcp", False), ("net/tcp6", True)):
        try:
            with open(
                os.path.join(proc_root, name), encoding="utf-8", errors="replace"
            ) as handle:
                listeners.extend(parse_proc_net(handle.read(), v6=v6))
        except OSError:
            continue
    return listeners


def map_inodes_to_pids(inodes: set[str], proc_root: str = "/proc") -> dict[str, int]:
    """Cari PID pemilik socket inode dengan menelusuri /proc/<pid>/fd."""
    wanted = {f"socket:[{inode}]": inode for inode in inodes}
    found: dict[str, int] = {}
    try:
        entries = os.listdir(proc_root)
    except OSError:
        return found
    for entry in entries:
        if not entry.isdigit():
            continue
        fd_dir = os.path.join(proc_root, entry, "fd")
        try:
            fds = os.listdir(fd_dir)
        except OSError:
            continue
        for fd in fds:
            if len(found) == len(wanted):
                return found
            try:
                target = os.readlink(os.path.join(fd_dir, fd))
            except OSError:
                continue
            inode = wanted.get(target)
            if inode is not None and inode not in found:
                found[inode] = int(entry)
    return found


def unit_for_pid(pid: int, proc_root: str = "/proc") -> str | None:
    """Ambil unit systemd user dari cgroup proses; None untuk proses ad-hoc."""
    try:
        with open(
            os.path.join(proc_root, str(pid), "cgroup"), encoding="utf-8"
        ) as handle:
            text = handle.read()
    except OSError:
        return None
    for line in text.splitlines():
        for part in reversed(line.split("/")):
            part = part.strip()
            if not part.endswith(".service"):
                continue
            if re.fullmatch(r"user@\d+\.service", part):
                return None
            return part
    return None


def fetch_unit_info(units: set[str]) -> dict[str, dict[str, str]]:
    """Batch `systemctl --user show` untuk deskripsi + WorkingDirectory."""
    if not units:
        return {}
    try:
        result = subprocess.run(
            [
                "systemctl",
                "--user",
                "show",
                *sorted(units),
                "-p",
                "Id",
                "-p",
                "Description",
                "-p",
                "WorkingDirectory",
                "--no-pager",
            ],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    info: dict[str, dict[str, str]] = {}
    current: dict[str, str] = {}
    for line in result.stdout.splitlines():
        if not line.strip():
            current = {}
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key == "Id":
            current = {"id": value}
            info[value] = current
        elif current:
            current[key.lower()] = value
    return info


def choose_hosts(listeners: list[Listener]) -> list[str]:
    """Host yang layak diprobe untuk satu port, any-bind lebih dulu."""
    hosts: list[str] = []

    def add(host: str) -> None:
        if host and host not in hosts:
            hosts.append(host)

    for listener in listeners:
        if listener.ip in ("0.0.0.0", "::", "*"):
            add("127.0.0.1")
            if listener.ip == "::":
                add("::1")
    for listener in listeners:
        if listener.ip.startswith("127.") or listener.ip == "::1":
            add(listener.ip)
    for listener in listeners:
        if (
            listener.ip not in ("0.0.0.0", "::", "*")
            and not listener.ip.startswith("127.")
            and listener.ip != "::1"
        ):
            add(listener.ip)
    return hosts


def classify_bind(listeners: list[Listener]) -> str:
    """'any' (0.0.0.0/::), 'lan' (IP tertentu non-loopback), atau 'loopback' (127.0.0.1/::1)."""
    ips = {listener.ip for listener in listeners}
    if ips & {"0.0.0.0", "::", "*"}:
        return "any"
    for ip in ips:
        if not (ip.startswith("127.") or ip == "::1"):
            return "lan"
    return "loopback"


def _fallback_name(pid: int | None, port: int, proc_root: str = "/proc") -> str:
    if pid:
        try:
            cwd = os.readlink(os.path.join(proc_root, str(pid), "cwd"))
            base = os.path.basename(cwd.rstrip("/"))
            if base:
                return prettify_slug(base)
        except OSError:
            pass
        try:
            with open(
                os.path.join(proc_root, str(pid), "comm"), encoding="utf-8"
            ) as handle:
                comm = handle.read().strip()
            if comm:
                return prettify_slug(comm)
        except OSError:
            pass
    return f"Port {port}"


def _detect_port(
    port: int,
    hosts: list[str],
    pids: list[int],
    units: list[str],
    unit_info: dict[str, dict[str, str]],
    timeout: float,
    host_probe,
    bind_scope: str = "loopback",
) -> dict | None:
    result: ProbeResult | None = None
    used_host = hosts[0] if hosts else "127.0.0.1"
    for host in hosts:
        result = host_probe(host, port, timeout=timeout)
        if result is not None and result.title:
            used_host = host
            break
    if result is None or not result.title:
        return None

    unit = units[0] if units else None
    service_name = clean_service_name(unit_info.get(unit, {}).get("description", ""))
    title_name = clean_title(result.title)
    if is_human_title(title_name):
        name = title_name
        hint = service_name if service_name.casefold() != name.casefold() else ""
    elif service_name:
        name = service_name
        hint = ""
    elif title_name:
        name = title_name
        hint = ""
    else:
        name = _fallback_name(pids[0] if pids else None, port)
        hint = ""

    sid = f"auto-{port}"
    icon_candidates: list[str] = list(result.icon_urls)
    fallback_icon = build_url(used_host, port, "http", "/favicon.ico")
    if fallback_icon not in icon_candidates:
        icon_candidates.append(fallback_icon)
    return {
        "id": sid,
        "source": "auto",
        "port": port,
        "url": build_url(used_host, port),
        "name": name,
        "monogram": derive_monogram(name),
        "color": pick_color(sid),
        "pageTitle": result.title,
        "service": unit,
        "hint": hint,
        "bind_scope": bind_scope,
        "iconCandidates": icon_candidates,
    }


def scan(
    *,
    ignore_ports=frozenset(),
    proc_root: str = "/proc",
    timeout: float = 1.8,
    host_probe=probe_http,
    unit_fetch=fetch_unit_info,
    exclude_pids: set[int] | None = None,
) -> list[dict]:
    """Pindai semua port listen, kembalikan kandidat situs lokal yang menjawab HTML berjudul."""
    skip = set(DEFAULT_IGNORE_PORTS) | set(ignore_ports)
    listeners = [ls for ls in read_listeners(proc_root) if ls.port not in skip]
    if not listeners:
        return []

    inode_pids = map_inodes_to_pids({ls.inode for ls in listeners}, proc_root=proc_root)
    # Socket milik proses Website Manager sendiri (server HTTP + jembatan LAN) tidak ikut dipindai.
    own_pids = {os.getpid()} if exclude_pids is None else set(exclude_pids)
    listeners = [ls for ls in listeners if inode_pids.get(ls.inode) not in own_pids]
    if not listeners:
        return []

    by_port: dict[int, list[Listener]] = {}
    for listener in listeners:
        by_port.setdefault(listener.port, []).append(listener)

    port_meta: dict[int, dict] = {}
    all_units: set[str] = set()
    for port, entries in by_port.items():
        pids = sorted(
            {inode_pids[ls.inode] for ls in entries if ls.inode in inode_pids}
        )
        units: list[str] = []
        for pid in pids:
            unit = unit_for_pid(pid, proc_root=proc_root)
            if unit and unit not in units:
                units.append(unit)
                all_units.add(unit)
        port_meta[port] = {
            "hosts": choose_hosts(entries),
            "pids": pids,
            "units": units,
            "bind_scope": classify_bind(entries),
        }

    unit_info = unit_fetch(all_units) if all_units else {}

    def work(port: int) -> dict | None:
        meta = port_meta[port]
        return _detect_port(
            port,
            meta["hosts"],
            meta["pids"],
            meta["units"],
            unit_info,
            timeout,
            host_probe,
            bind_scope=meta["bind_scope"],
        )

    with ThreadPoolExecutor(max_workers=12) as pool:
        records = [rec for rec in pool.map(work, sorted(port_meta)) if rec]
    return sorted(records, key=lambda rec: rec["port"])
