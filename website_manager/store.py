"""Penyimpanan JSON lokal + validasi entri manual + penggabungan state."""

from __future__ import annotations

import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from .naming import PALETTE, derive_monogram, pick_color
from .probe import fmt_host, local_port, normalize_url


def iso_now() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


class ValidationError(ValueError):
    """Input pengguna tidak valid."""


def _clean_text(value, label: str, *, max_len: int = 60) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{label} harus berupa teks.")
    text = " ".join(value.split())
    if not text:
        raise ValidationError(f"{label} wajib diisi.")
    if len(text) > max_len:
        raise ValidationError(f"{label} maksimal {max_len} karakter.")
    return text


def validate_site_fields(payload: dict, *, partial: bool = False) -> dict:
    """Validasi field entri manual. partial=True untuk PUT."""
    if not isinstance(payload, dict):
        raise ValidationError("Data yang dikirim harus objek JSON.")
    fields: dict = {}

    if "name" in payload or not partial:
        fields["name"] = _clean_text(payload.get("name"), "Nama")

    if "url" in payload or not partial:
        url = normalize_url(
            payload.get("url") if isinstance(payload.get("url"), str) else ""
        )
        if not url:
            raise ValidationError(
                "Alamat situs tidak valid. Contoh: http://127.0.0.1:5000"
            )
        fields["url"] = url

    if "color" in payload:
        color = payload.get("color")
        if color in (None, ""):
            fields["color"] = None
        elif isinstance(color, str) and color in PALETTE:
            fields["color"] = color
        else:
            raise ValidationError("Warna tidak dikenal.")

    if "monogram" in payload:
        mono = payload.get("monogram")
        if mono in (None, ""):
            fields["monogram"] = None
        elif (
            isinstance(mono, str)
            and 1 <= len(mono.strip()) <= 2
            and mono.strip().isalnum()
        ):
            fields["monogram"] = mono.strip().upper()
        else:
            raise ValidationError("Huruf ikon harus 1–2 huruf atau angka.")

    if "iconUrl" in payload:
        raw_icon = payload.get("iconUrl")
        if raw_icon in (None, ""):
            fields["iconUrl"] = None
        else:
            icon = normalize_url(raw_icon if isinstance(raw_icon, str) else "")
            if not icon:
                raise ValidationError("URL ikon tidak valid.")
            fields["iconUrl"] = icon

    return fields


class Store:
    """File: sites.json (manual), prefs.json (tersembunyi), detected.json (cache auto)."""

    def __init__(self, data_dir: str | os.PathLike):
        self.dir = Path(data_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._manual: list[dict] = self._load("sites.json", list)
        self._prefs: dict = self._load("prefs.json", dict)
        self._detected: list[dict] = self._load("detected.json", list)
        if not isinstance(self._prefs.get("hidden"), list):
            self._prefs["hidden"] = []

    def _load(self, name: str, kind: type):
        path = self.dir / name
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return kind()
        if not isinstance(data, kind):
            return kind()
        return data

    def _save(self, name: str, data) -> None:
        path = self.dir / name
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        os.replace(tmp, path)

    # --- manual sites ---
    def snapshot_manual(self) -> list[dict]:
        with self._lock:
            return [dict(site) for site in self._manual if isinstance(site, dict)]

    def add_site(self, fields: dict) -> dict:
        with self._lock:
            existing = {s.get("id") for s in self._manual}
            sid = "m-" + uuid.uuid4().hex[:8]
            while sid in existing:
                sid = "m-" + uuid.uuid4().hex[:8]
            now = iso_now()
            site = {
                "id": sid,
                "source": "manual",
                **fields,
                "createdAt": now,
                "updatedAt": now,
            }
            self._manual.append(site)
            self._save("sites.json", self._manual)
            return dict(site)

    def update_site(self, sid: str, fields: dict) -> dict | None:
        with self._lock:
            for index, site in enumerate(self._manual):
                if site.get("id") == sid:
                    updated = {**site, **fields, "updatedAt": iso_now()}
                    self._manual[index] = updated
                    self._save("sites.json", self._manual)
                    return dict(updated)
            return None

    def delete_site(self, sid: str) -> bool:
        with self._lock:
            remaining = [site for site in self._manual if site.get("id") != sid]
            if len(remaining) == len(self._manual):
                return False
            self._manual = remaining
            self._save("sites.json", self._manual)
            return True

    # --- hidden auto entries ---
    def hidden_ids(self) -> list[str]:
        with self._lock:
            return [str(item) for item in self._prefs.get("hidden", [])]

    def hide(self, sid: str) -> None:
        with self._lock:
            hidden = self.hidden_ids()
            if sid not in hidden:
                hidden.append(sid)
            self._prefs["hidden"] = hidden
            self._save("prefs.json", self._prefs)

    def unhide(self, sid: str) -> None:
        with self._lock:
            self._prefs["hidden"] = [item for item in self.hidden_ids() if item != sid]
            self._save("prefs.json", self._prefs)

    # --- detected cache ---
    def snapshot_detected(self) -> list[dict]:
        with self._lock:
            return [dict(site) for site in self._detected if isinstance(site, dict)]

    def replace_detected(self, records: list[dict]) -> None:
        with self._lock:
            self._detected = [dict(record) for record in records]
            self._save("detected.json", self._detected)


def _with_host(url: str, host: str) -> str:
    """Ganti hostname URL dengan host lain, port/path/query tetap."""
    parts = urlsplit(url)
    try:
        port = parts.port
    except ValueError:
        port = None
    netloc = fmt_host(host)
    if port is not None:
        netloc = f"{netloc}:{port}"
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))


def _auto_lan_url(record: dict, url: str, lan_ip: str | None) -> str:
    """URL yang bisa dibuka dari HP di Wi-Fi rumah (IP LAN mesin, lewat jembatan bila perlu)."""
    if not lan_ip or not url:
        return url
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return url
    scope = record.get("bind_scope") or ""
    if not scope:
        loopback = host in ("localhost", "::1") or host.startswith("127.")
        scope = "loopback" if loopback else "lan"
    if scope in ("any", "loopback"):
        return _with_host(url, lan_ip)
    return url  # bind ke IP tertentu (mis. 192.168.1.4 / Tailscale): pakai URL aslinya


def _manual_lan_url(url: str, lan_ip: str | None) -> str:
    if not lan_ip or not url:
        return url
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return url
    if host in ("localhost", "localhost.localdomain", "::1") or host.startswith("127."):
        return _with_host(url, lan_ip)
    return url


def _remote_urls(remote_routes: dict | None, port) -> list[dict]:
    if not isinstance(remote_routes, dict) or port is None:
        return []
    try:
        items = remote_routes.get(int(port)) or remote_routes.get(port) or []
    except (TypeError, ValueError):
        return []
    return [dict(item) for item in items if isinstance(item, dict)]


def _public_auto(
    record: dict, lan_ip: str | None = None, remote_routes: dict | None = None
) -> dict:
    url = record.get("url", "")
    return {
        "id": record.get("id"),
        "source": "auto",
        "port": record.get("port"),
        "url": url,
        "lanUrl": _auto_lan_url(record, url, lan_ip),
        "remoteUrls": _remote_urls(remote_routes, record.get("port")),
        "name": record.get("name") or f"Port {record.get('port')}",
        "monogram": record.get("monogram") or derive_monogram(record.get("name", "")),
        "color": record.get("color") or pick_color(str(record.get("id", ""))),
        "alive": bool(record.get("alive", False)),
        "local": True,
        "iconUrl": None,
        "faviconUrl": None,
        "service": record.get("service"),
        "pageTitle": record.get("pageTitle", ""),
        "hint": record.get("hint", ""),
        "lastChecked": record.get("lastChecked"),
        "lastSeen": record.get("lastSeen"),
        "firstSeen": record.get("firstSeen"),
    }


def _public_manual(
    site: dict,
    alive: bool | None,
    is_local: bool,
    lan_ip: str | None = None,
    remote_routes: dict | None = None,
) -> dict:
    name = site.get("name", "")
    url = site.get("url", "")
    parts = urlsplit(url)
    try:
        explicit_port = parts.port
    except ValueError:
        explicit_port = None
    port = explicit_port or (443 if parts.scheme == "https" else 80)
    return {
        "id": site.get("id"),
        "source": "manual",
        "port": port if is_local or explicit_port else None,
        "url": url,
        "lanUrl": _manual_lan_url(url, lan_ip),
        "remoteUrls": _remote_urls(remote_routes, port),
        "name": name,
        "monogram": site.get("monogram") or derive_monogram(name),
        "color": site.get("color") or pick_color(str(site.get("id", ""))),
        "alive": alive if is_local else None,
        "local": bool(is_local),
        "iconUrl": site.get("iconUrl"),
        "faviconUrl": None,
        "service": None,
        "pageTitle": "",
        "hint": "",
        "host": parts.hostname,
        "lastChecked": None,
        "lastSeen": None,
        "firstSeen": site.get("createdAt"),
    }


def build_state(
    manual: list[dict],
    detected: list[dict],
    hidden: list[str],
    manual_alive: dict[str, bool],
    now: str | None = None,
    lan_ip: str | None = None,
    remote_routes: dict | None = None,
) -> dict:
    """Gabungkan entri auto + manual menjadi state publik yang siap dikirim ke UI."""
    hidden_set = set(hidden)
    manual_ports = {local_port(site.get("url", "")) for site in manual}
    manual_ports.discard(None)

    sites: list[dict] = []
    hidden_records: list[dict] = []
    for record in detected:
        if record.get("id") in hidden_set:
            hidden_records.append(_public_auto(record, lan_ip, remote_routes))
            continue
        if record.get("port") in manual_ports:
            continue  # entri manual dengan port sama menggantikan hasil deteksi
        sites.append(_public_auto(record, lan_ip, remote_routes))

    for site in manual:
        sid = site.get("id", "")
        is_local = sid in manual_alive or local_port(site.get("url", "")) is not None
        alive = manual_alive.get(sid) if sid in manual_alive else None
        sites.append(_public_manual(site, alive, is_local, lan_ip, remote_routes))

    sites.sort(
        key=lambda item: ((item.get("name") or "").casefold(), item.get("id") or "")
    )
    hidden_records.sort(
        key=lambda item: ((item.get("name") or "").casefold(), item.get("id") or "")
    )

    stamps = [item.get("lastChecked") for item in detected if item.get("lastChecked")]
    return {
        "sites": sites,
        "hidden": hidden_records,
        "stats": {
            "total": len(sites),
            "alive": sum(1 for s in sites if s.get("alive") is True),
            "dead": sum(1 for s in sites if s.get("alive") is False),
            "links": sum(1 for s in sites if s.get("alive") is None),
            "local": sum(1 for s in sites if s.get("local")),
            "manual": sum(1 for s in sites if s.get("source") == "manual"),
            "hidden": len(hidden_records),
        },
        "lastScan": max(stamps) if stamps else None,
        "lanIp": lan_ip,
        "generatedAt": now or iso_now(),
    }
