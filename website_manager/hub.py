"""Hub: orkestrasi pemindaian berkala + status entri manual + state publik."""

from __future__ import annotations

import logging
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlsplit

from . import detector, icons, netinfo, probe, routes
from .bridge import BridgeManager
from .naming import PALETTE
from .store import Store, build_state, iso_now

log = logging.getLogger("website_manager.hub")


class Hub:
    def __init__(
        self,
        store: Store,
        *,
        scan_fn=None,
        check_fn=None,
        ignore_ports=(),
        interval: float = 8.0,
        local_check=None,
        bridges=None,
        lan_ip_fn=None,
        favicon_fetch=None,
        routes_fn=None,
    ):
        self.store = store
        self.scan_fn = scan_fn or detector.scan
        self.check_fn = check_fn or probe.check_url
        self.local_check = local_check or probe.is_local_url
        self.bridges = bridges if bridges is not None else BridgeManager()
        self.lan_ip_fn = lan_ip_fn or netinfo.primary_lan_ip
        self.favicons = icons.FaviconStore(store.dir)
        self.favicon_fetch = favicon_fetch or icons.fetch_icon
        self.routes_fn = routes_fn or routes.discover
        self._remote_routes: dict[int, list[dict]] = {}
        self.ignore_ports = set(ignore_ports)
        self.interval = interval
        self._scan_lock = threading.Lock()
        self._manual_alive: dict[str, bool] = {}
        self._scanning = False
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # --- scanning ---
    def refresh(self) -> None:
        with self._scan_lock:
            self._scanning = True
            try:
                records = self.scan_fn(ignore_ports=self.ignore_ports)
                try:
                    self._remote_routes = routes.by_port(self.routes_fn())
                except Exception:
                    log.exception("gagal mendeteksi rute Tailscale/Cloudflare")
                now = iso_now()
                old = {rec.get("id"): rec for rec in self.store.snapshot_detected()}
                palette = list(PALETTE)
                used = Counter(str(item.get("color")) for item in old.values())
                merged: list[dict] = []
                seen: set[str] = set()
                for record in records:
                    rid = record.get("id")
                    if not rid or rid in seen:
                        continue
                    previous = old.get(rid, {})
                    if not previous:
                        # sebar warna tinta agar tidak menumpuk pada situs baru
                        color = min(
                            palette, key=lambda name: (used[name], palette.index(name))
                        )
                        used[color] += 1
                        record = {**record, "color": color}
                    merged.append(
                        {
                            **previous,
                            **record,
                            "firstSeen": previous.get("firstSeen") or now,
                            "alive": True,
                            "misses": 0,
                            "lastChecked": now,
                            "lastSeen": now,
                        }
                    )
                    seen.add(rid)
                for rid, previous in old.items():
                    if rid not in seen:
                        # Dua kali gagal berturut-turut baru dicap mati (hindari salah cap saat probe lambat).
                        misses = int(previous.get("misses", 0)) + 1
                        alive = bool(previous.get("alive")) and misses < 2
                        merged.append(
                            {
                                **previous,
                                "alive": alive,
                                "misses": misses,
                                "lastChecked": now,
                            }
                        )
                self.store.replace_detected(merged)
                self._ensure_auto_favicons(merged)
            finally:
                self._scanning = False
            self.refresh_manual()

    @staticmethod
    def _auto_icon_candidates(record: dict) -> list[str]:
        candidates: list[str] = []
        raw = record.get("iconCandidates")
        if isinstance(raw, list):
            candidates.extend(
                item for item in raw if isinstance(item, str) and item.strip()
            )
        url = record.get("url")
        if isinstance(url, str) and url:
            fallback = urljoin(url, "/favicon.ico")
            if fallback not in candidates:
                candidates.append(fallback)
        return candidates

    def _ensure_auto_favicons(self, records: list[dict]) -> None:
        jobs: list[tuple[str, list[str]]] = []
        for record in records:
            sid = record.get("id")
            if not record.get("alive") or not isinstance(sid, str) or not sid:
                continue
            candidates = self._auto_icon_candidates(record)
            if candidates:
                jobs.append((sid, candidates))
        if not jobs:
            return

        def work(job: tuple[str, list[str]]) -> None:
            sid, candidates = job
            try:
                self.favicons.ensure(sid, candidates, fetch=self.favicon_fetch)
            except Exception:  # pragma: no cover - pertahanan terakhir
                log.exception("gagal menyiapkan favicon %s", sid)

        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(work, jobs))

    def _ensure_manual_favicons(
        self, sites: list[dict], results: dict[str, bool]
    ) -> None:
        jobs: list[tuple[str, list[str]]] = []
        for site in sites:
            sid = site.get("id")
            if not sid or site.get("iconUrl"):
                continue
            if results.get(sid) is not True:
                continue
            url = site.get("url", "")
            if not isinstance(url, str) or not url:
                continue
            jobs.append((sid, [urljoin(url, "/favicon.ico")]))
        if not jobs:
            return

        def work(job: tuple[str, list[str]]) -> None:
            sid, candidates = job
            try:
                self.favicons.ensure(sid, candidates, fetch=self.favicon_fetch)
            except Exception:  # pragma: no cover - pertahanan terakhir
                log.exception("gagal menyiapkan favicon manual %s", sid)

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(work, jobs))

    def refresh_manual(self) -> None:
        """Cek status entri manual yang mengarah ke host lokal, lalu selaraskan jembatan LAN."""
        sites = self.store.snapshot_manual()
        if not sites:
            self._manual_alive = {}
            self._sync_bridges()
            return

        def check(site: dict):
            url = site.get("url", "")
            if not self.local_check(url):
                return site.get("id"), None
            try:
                return site.get("id"), bool(self.check_fn(url))
            except Exception:  # pragma: no cover - pertahanan terakhir
                return site.get("id"), False

        results: dict[str, bool] = {}
        with ThreadPoolExecutor(max_workers=6) as pool:
            for sid, alive in pool.map(check, sites):
                if sid and alive is not None:
                    results[sid] = alive
        self._manual_alive = results
        self._ensure_manual_favicons(sites, results)
        self._sync_bridges()

    def _lan_ip(self) -> str | None:
        try:
            ip = self.lan_ip_fn()
        except Exception:
            return None
        return ip if isinstance(ip, str) and ip else None

    def _sync_bridges(self) -> None:
        """Buka jembatan LAN hanya untuk port yang benar-benar loopback-only / entri manual loopback."""
        ports: set[int] = set()
        hidden = set(self.store.hidden_ids())
        for record in self.store.snapshot_detected():
            if record.get("id") in hidden:
                continue  # situs yang disembunyikan tidak dijembatani ke LAN
            if (
                record.get("bind_scope") == "loopback"
                and record.get("alive")
                and record.get("port")
            ):
                try:
                    ports.add(int(record["port"]))
                except (TypeError, ValueError):
                    continue
        for site in self.store.snapshot_manual():
            try:
                parts = urlsplit(site.get("url", ""))
            except ValueError:
                continue
            host = (parts.hostname or "").lower()
            if host in ("localhost", "localhost.localdomain", "::1") or host.startswith(
                "127."
            ):
                port = parts.port or (443 if parts.scheme == "https" else 80)
                if port:
                    ports.add(int(port))
        try:
            self.bridges.sync(ports, self._lan_ip())
        except Exception:
            log.exception("gagal menyelaraskan jembatan LAN")

    # --- background loop ---
    def start_background(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._loop, name="website-manager-scan", daemon=True
        )
        self._thread.start()

    def stop_background(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2.5)
        self.bridges.stop_all()

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.refresh()
            except Exception:
                log.exception("pemindaian gagal")
            if self._stop.wait(self.interval):
                break

    # --- public state ---
    def state(self) -> dict:
        state = build_state(
            self.store.snapshot_manual(),
            self.store.snapshot_detected(),
            self.store.hidden_ids(),
            dict(self._manual_alive),
            now=iso_now(),
            lan_ip=self._lan_ip(),
            remote_routes=self._remote_routes,
        )
        for group in ("sites", "hidden"):
            for site in state.get(group, []):
                sid = site.get("id")
                if isinstance(sid, str) and sid:
                    site["faviconUrl"] = self.favicons.url_for(sid)
        state["scanning"] = self._scanning
        state["interval"] = self.interval
        return state
