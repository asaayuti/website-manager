"""Server HTTP Website Manager: file statis + API JSON lokal (loopback + IP LAN mesin)."""

from __future__ import annotations

import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from . import netinfo
from .store import ValidationError, validate_site_fields

log = logging.getLogger("website_manager.server")

MAX_BODY = 64 * 1024
BASE_HOSTNAMES = {"127.0.0.1", "localhost", "::1"}


def allowed_hostnames() -> set[str]:
    """Loopback + alamat IP milik mesin ini (Wi-Fi rumah, Tailscale, dll.)."""
    try:
        lan = netinfo.lan_ips()
    except Exception:
        lan = []
    return BASE_HOSTNAMES | {str(ip).lower() for ip in lan if ip}


CSP = (
    "default-src 'self'; img-src 'self' data: http: https:; style-src 'self'; "
    "script-src 'self'; font-src 'self'; connect-src 'self'; base-uri 'none'; "
    "form-action 'self'; frame-ancestors 'none'"
)
ICON_CSP = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml; charset=utf-8",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
    ".json": "application/json; charset=utf-8",
    ".webmanifest": "application/manifest+json; charset=utf-8",
}


class WebsiteManagerHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, handler, *, hub, static_dir):
        super().__init__(address, handler)
        self.hub = hub
        self.static_dir = Path(static_dir).resolve()


class WebsiteManagerHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "WebsiteManager/1.0"
    sys_version = ""
    server: WebsiteManagerHTTPServer

    def log_message(self, fmt, *args):  # noqa: D401 - bungkam log akses rutin
        return

    # --- keamanan dasar ---
    def _host_allowed(self) -> bool:
        raw = (self.headers.get("Host") or "").strip().lower()
        if not raw:
            return False
        if raw.startswith("["):
            end = raw.find("]")
            name = raw[1:end] if end != -1 else raw
        else:
            name = raw.rsplit(":", 1)[0] if ":" in raw else raw
        return name in allowed_hostnames()

    def _origin_allowed(self) -> bool:
        origin = self.headers.get("Origin")
        if not origin:
            return True
        try:
            parts = urlsplit(origin)
            port = parts.port or 80
        except ValueError:
            return False
        return (
            parts.scheme == "http"
            and (parts.hostname or "").lower() in allowed_hostnames()
            and port == self.server.server_port
        )

    def _security_headers(self, csp: str = CSP) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", csp)
        self.send_header(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )

    def _send_bytes(
        self,
        status: int,
        body: bytes,
        content_type: str,
        *,
        cache: str,
        head: bool = False,
        close: bool = False,
        csp: str = CSP,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        if close:
            self.send_header("Connection", "close")
            self.close_connection = True
        self._security_headers(csp)
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def _send_json(self, status: int, payload, *, head: bool = False) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(
            status,
            body,
            "application/json; charset=utf-8",
            cache="no-store",
            head=head,
            close=True,
        )

    def _send_error_json(
        self, status: int, message: str, *, head: bool = False
    ) -> None:
        self._send_json(status, {"error": message}, head=head)

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise ValidationError("Content-Length tidak valid.")
        if length <= 0:
            raise ValidationError("Body JSON wajib diisi.")
        if length > MAX_BODY:
            raise ValidationError("Body terlalu besar.")
        content_type = (
            (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        )
        if content_type and content_type != "application/json":
            raise ValidationError("Content-Type harus application/json.")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ValidationError("JSON tidak valid.")
        if not isinstance(data, dict):
            raise ValidationError("Body harus objek JSON.")
        return data

    # --- GET / HEAD ---
    def do_GET(self):
        self._handle_get(head=False)

    def do_HEAD(self):
        self._handle_get(head=True)

    def _handle_get(self, *, head: bool) -> None:
        if not self._host_allowed():
            return self._send_error_json(403, "Host tidak diizinkan.", head=head)
        path = urlsplit(self.path).path
        if path == "/api/state":
            return self._send_json(200, self.server.hub.state(), head=head)
        if path == "/api/health":
            return self._send_json(200, {"ok": True}, head=head)
        if path.startswith("/api/icon/"):
            sid = unquote(path[len("/api/icon/") :])
            return self._serve_icon(sid, head=head)
        if path.startswith("/api/"):
            return self._send_error_json(404, "Endpoint tidak ditemukan.", head=head)
        if path == "/":
            return self._serve_file("index.html", head=head)
        if path == "/favicon.ico":
            return self._serve_file("favicon.svg", head=head)
        if path.startswith("/static/"):
            return self._serve_file(unquote(path[len("/static/") :]), head=head)
        return self._send_error_json(404, "Halaman tidak ditemukan.", head=head)

    def _serve_icon(self, site_id: str, *, head: bool) -> None:
        favicons = getattr(self.server.hub, "favicons", None)
        if not site_id or favicons is None:
            return self._send_error_json(404, "Ikon tidak ditemukan.", head=head)
        item = favicons.read(site_id)
        if not item:
            return self._send_error_json(404, "Ikon tidak ditemukan.", head=head)
        body, content_type, _version = item
        self._send_bytes(
            200,
            body,
            content_type,
            cache="public, max-age=3600",
            head=head,
            csp=ICON_CSP,
        )

    def _serve_file(self, relative: str, *, head: bool) -> None:
        static_dir = self.server.static_dir
        if not relative or "\x00" in relative:
            return self._send_error_json(404, "Berkas tidak ditemukan.", head=head)
        try:
            candidate = (static_dir / relative).resolve()
        except (OSError, RuntimeError):
            return self._send_error_json(404, "Berkas tidak ditemukan.", head=head)
        if not candidate.is_relative_to(static_dir) or not candidate.is_file():
            return self._send_error_json(404, "Berkas tidak ditemukan.", head=head)
        suffix = candidate.suffix.lower()
        content_type = MIME_TYPES.get(suffix, "application/octet-stream")
        cache = (
            "no-cache"
            if suffix in {".html", ".css", ".js", ".json"}
            else "public, max-age=3600"
        )
        try:
            body = candidate.read_bytes()
        except OSError:
            return self._send_error_json(404, "Berkas tidak ditemukan.", head=head)
        self._send_bytes(200, body, content_type, cache=cache, head=head)

    # --- POST / PUT / DELETE ---
    def do_POST(self):
        self._handle_write("POST")

    def do_PUT(self):
        self._handle_write("PUT")

    def do_DELETE(self):
        self._handle_write("DELETE")

    def _handle_write(self, method: str) -> None:
        if not self._host_allowed():
            return self._send_error_json(403, "Host tidak diizinkan.")
        if not self._origin_allowed():
            return self._send_error_json(403, "Origin tidak diizinkan.")
        path = urlsplit(self.path).path
        hub = self.server.hub
        try:
            if method == "POST" and path == "/api/refresh":
                hub.refresh()
                return self._send_json(200, hub.state())
            if method == "POST" and path == "/api/sites":
                fields = validate_site_fields(self._read_json())
                hub.store.add_site(fields)
                hub.refresh_manual()
                return self._send_json(201, hub.state())
            if method == "POST" and path == "/api/hidden":
                sid = self._read_json().get("id")
                if not isinstance(sid, str) or not sid.startswith("auto-"):
                    raise ValidationError("ID situs otomatis tidak valid.")
                known = {rec.get("id") for rec in hub.store.snapshot_detected()}
                if sid not in known:
                    return self._send_error_json(404, "Situs tidak ditemukan.")
                hub.store.hide(sid)
                hub.refresh_manual()
                return self._send_json(200, hub.state())
            if path.startswith("/api/sites/"):
                sid = unquote(path[len("/api/sites/") :]).strip("/")
                if not sid or "/" in sid:
                    return self._send_error_json(404, "Situs tidak ditemukan.")
                if method == "PUT":
                    fields = validate_site_fields(self._read_json(), partial=True)
                    if hub.store.update_site(sid, fields) is None:
                        return self._send_error_json(404, "Situs tidak ditemukan.")
                    hub.refresh_manual()
                    return self._send_json(200, hub.state())
                if method == "DELETE":
                    if not hub.store.delete_site(sid):
                        return self._send_error_json(404, "Situs tidak ditemukan.")
                    hub.refresh_manual()
                    return self._send_json(200, hub.state())
            if method == "DELETE" and path.startswith("/api/hidden/"):
                sid = unquote(path[len("/api/hidden/") :]).strip("/")
                if not sid:
                    return self._send_error_json(404, "Situs tidak ditemukan.")
                hub.store.unhide(sid)
                hub.refresh_manual()
                return self._send_json(200, hub.state())
            return self._send_error_json(404, "Endpoint tidak ditemukan.")
        except ValidationError as exc:
            return self._send_error_json(400, str(exc))
        except Exception:
            log.exception("kesalahan saat menangani %s %s", method, path)
            return self._send_error_json(500, "Terjadi kesalahan di server.")


def create_server(host: str, port: int, hub, static_dir) -> WebsiteManagerHTTPServer:
    return WebsiteManagerHTTPServer((host, port), WebsiteManagerHandler, hub=hub, static_dir=static_dir)
