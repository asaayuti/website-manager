"""Ambil, validasi, dan cache favicon situs lokal (hanya host lokal, tanpa jaringan luar)."""

from __future__ import annotations

import base64
import binascii
import hashlib
import http.client
import json
import os
import re
import ssl
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, unquote_to_bytes, urljoin, urlsplit

from .probe import USER_AGENT, is_local_hostname

MAX_ICON_BYTES = 512 * 1024
ICON_TIMEOUT = 1.5
MAX_REDIRECTS = 2
RETRY_AFTER = 300.0
SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")
SAFE_EXT = re.compile(r"^[a-z0-9]{2,5}$")
SVG_SCRIPT = re.compile(rb"<script\b", re.I)


def _iso_now() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


@dataclass(frozen=True)
class IconData:
    content_type: str
    extension: str
    data: bytes


def detect_image_type(data: bytes, content_type: str = "") -> tuple[str, str] | None:
    """Kenali format gambar dari magic bytes; tolak HTML/JSON dan SVG ber-script."""
    if not data:
        return None
    ctype = (content_type or "").split(";")[0].strip().lower()
    if ctype in ("text/html", "application/xhtml+xml", "application/json"):
        return None
    if len(data) >= 8 and data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", "png"
    if len(data) >= 6 and data[:4] in (b"\x00\x00\x01\x00", b"\x00\x00\x02\x00"):
        return "image/x-icon", "ico"
    if len(data) >= 3 and data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif", "gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", "webp"
    if len(data) >= 12 and data[4:8] == b"ftyp" and data[8:12] in (b"avif", b"avis"):
        return "image/avif", "avif"
    head = data[:2048].lstrip(b"\xef\xbb\xbf \t\r\n")
    is_svg = head.startswith(b"<svg") or (
        (head.startswith(b"<?xml") or head.startswith(b"<!--")) and b"<svg" in head.lower()
    )
    if is_svg and ctype not in ("image/svg+xml", "text/xml", "application/xml", "text/plain", "application/octet-stream", ""):
        return None
    if is_svg and not SVG_SCRIPT.search(data):
        return "image/svg+xml", "svg"
    return None


def _decode_data_icon(url: str, *, max_bytes: int) -> IconData | None:
    if not url.lower().startswith("data:"):
        return None
    try:
        header, payload = url[5:].split(",", 1)
    except ValueError:
        return None
    meta = [part.strip() for part in header.split(";")]
    media = meta[0].lower() if meta else ""
    if not media.startswith("image/"):
        return None
    is_base64 = any(part.lower() == "base64" for part in meta[1:])
    if is_base64:
        compact = "".join(payload.split())
        if len(compact) > (max_bytes * 4 // 3) + 16:
            return None
        compact += "=" * (-len(compact) % 4)
        try:
            data = base64.b64decode(compact, validate=False)
        except (binascii.Error, ValueError):
            return None
    else:
        if len(payload) > max_bytes * 3:
            return None
        data = unquote_to_bytes(payload)
    if len(data) > max_bytes:
        return None
    found = detect_image_type(data, media)
    if not found:
        return None
    return IconData(found[0], found[1], data)


def fetch_icon(
    url: str,
    *,
    timeout: float = ICON_TIMEOUT,
    max_bytes: int = MAX_ICON_BYTES,
) -> IconData | None:
    """Unduh satu ikon http/https lokal (atau data:image) dan validasi isinya."""
    if not isinstance(url, str):
        return None
    url = url.strip()
    if url.lower().startswith("data:"):
        return _decode_data_icon(url, max_bytes=max_bytes)
    current = url
    for hop in range(MAX_REDIRECTS + 1):
        parts = urlsplit(current)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return None
        if parts.username or parts.password:
            return None
        if not is_local_hostname(parts.hostname):
            return None  # jangan ambil ikon dari internet
        try:
            port = parts.port or (443 if parts.scheme == "https" else 80)
        except ValueError:
            return None
        path = parts.path or "/"
        if parts.query:
            path = f"{path}?{parts.query}"
        if parts.scheme == "https":
            conn: http.client.HTTPConnection = http.client.HTTPSConnection(
                parts.hostname,
                port,
                timeout=timeout,
                context=ssl._create_unverified_context(),
            )
        else:
            conn = http.client.HTTPConnection(parts.hostname, port, timeout=timeout)
        try:
            conn.request(
                "GET",
                path,
                headers={
                    "Accept": "image/avif,image/webp,image/png,image/svg+xml,image/*;q=0.8,*/*;q=0.1",
                    "User-Agent": USER_AGENT,
                    "Connection": "close",
                },
            )
            response = conn.getresponse()
            status = response.status
            headers = {key.lower(): value for key, value in response.getheaders()}
            if status in (301, 302, 303, 307, 308) and headers.get("location") and hop < MAX_REDIRECTS:
                current = urljoin(current, headers["location"])
                continue
            if status != 200:
                return None
            ctype = headers.get("content-type", "").split(";")[0].strip().lower()
            if ctype in ("text/html", "application/xhtml+xml", "application/json"):
                return None
            data = response.read(max_bytes + 1)
        except (OSError, http.client.HTTPException, ssl.SSLError, ValueError):
            return None
        finally:
            conn.close()
        if len(data) > max_bytes:
            return None
        found = detect_image_type(data, ctype)
        if not found:
            return None
        return IconData(found[0], found[1], data)
    return None


class FaviconStore:
    """Cache ikon di data/icons/ + indeks JSON; aman dipakai dari beberapa thread."""

    def __init__(
        self,
        data_dir: str | os.PathLike,
        *,
        retry_after: float = RETRY_AFTER,
        clock=time.monotonic,
    ):
        self.dir = Path(data_dir) / "icons"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.dir / "index.json"
        self.retry_after = retry_after
        self._clock = clock
        self._lock = threading.RLock()
        self._index = self._load_index()
        self._misses: dict[str, tuple[tuple[str, ...], float]] = {}

    @staticmethod
    def valid_id(site_id) -> bool:
        return (
            isinstance(site_id, str)
            and bool(SAFE_ID.match(site_id))
            and ".." not in site_id
        )

    def _load_index(self) -> dict:
        try:
            raw = json.loads(self.index_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(raw, dict):
            return {}
        return {
            key: value
            for key, value in raw.items()
            if self.valid_id(key)
            and isinstance(value, dict)
            and isinstance(value.get("file"), str)
            and Path(value["file"]).name == value["file"]
        }

    def _save_index_locked(self) -> None:
        tmp = self.index_path.with_name(self.index_path.name + ".tmp")
        tmp.write_text(
            json.dumps(self._index, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(tmp, self.index_path)

    def _existing_locked(self, site_id: str) -> dict | None:
        entry = self._index.get(site_id)
        if not isinstance(entry, dict):
            return None
        filename = entry.get("file")
        if (
            not isinstance(filename, str)
            or Path(filename).name != filename
            or not (self.dir / filename).is_file()
        ):
            return None
        return dict(entry)

    def get_entry(self, site_id: str) -> dict | None:
        if not self.valid_id(site_id):
            return None
        with self._lock:
            return self._existing_locked(site_id)

    def url_for(self, site_id: str) -> str | None:
        entry = self.get_entry(site_id)
        if not entry:
            return None
        version = entry.get("hash") or ""
        suffix = f"?v={quote(str(version), safe='')}" if version else ""
        return f"/api/icon/{quote(site_id, safe='')}{suffix}"

    def read(self, site_id: str) -> tuple[bytes, str, str] | None:
        entry = self.get_entry(site_id)
        if not entry:
            return None
        try:
            data = (self.dir / entry["file"]).read_bytes()
        except OSError:
            return None
        content_type = entry.get("contentType") or "application/octet-stream"
        return data, content_type, str(entry.get("hash") or "")

    def ensure(
        self,
        site_id: str,
        candidates,
        *,
        fetch=None,
    ) -> dict | None:
        """Pastikan ikon untuk site_id tersedia dari daftar kandidat URL berurutan."""
        if not self.valid_id(site_id):
            return None
        fetch = fetch or fetch_icon
        urls: list[str] = []
        for candidate in candidates or []:
            if isinstance(candidate, str) and candidate.strip():
                value = candidate.strip()
                if value not in urls:
                    urls.append(value)
        if not urls:
            return None
        key = tuple(urls)
        now = self._clock()
        with self._lock:
            existing = self._existing_locked(site_id)
            if existing and existing.get("source") in urls:
                return existing
            miss = self._misses.get(site_id)
            if miss and miss[0] == key and (now - miss[1]) < self.retry_after:
                return None

        for candidate in urls:
            try:
                result = fetch(candidate)
            except Exception:
                result = None
            if result is None:
                continue
            data = getattr(result, "data", None)
            extension = getattr(result, "extension", "")
            content_type = getattr(result, "content_type", "")
            if (
                not isinstance(data, bytes)
                or not data
                or len(data) > MAX_ICON_BYTES
                or not isinstance(extension, str)
                or not SAFE_EXT.match(extension)
                or not isinstance(content_type, str)
                or not content_type.startswith("image/")
            ):
                continue
            filename = f"{site_id}.{extension}"
            path = self.dir / filename
            tmp = self.dir / f".{site_id}.{os.getpid()}.{threading.get_ident()}.tmp"
            try:
                tmp.write_bytes(data)
                os.replace(tmp, path)
            except OSError:
                try:
                    tmp.unlink()
                except OSError:
                    pass
                continue
            digest = hashlib.sha256(data).hexdigest()[:12]
            entry = {
                "file": filename,
                "contentType": content_type,
                "source": candidate,
                "hash": digest,
                "fetchedAt": _iso_now(),
            }
            with self._lock:
                self._index[site_id] = entry
                self._misses.pop(site_id, None)
                try:
                    self._save_index_locked()
                except OSError:
                    pass
                return dict(entry)

        with self._lock:
            self._misses[site_id] = (key, now)
        return None
