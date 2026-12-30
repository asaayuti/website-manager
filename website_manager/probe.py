"""Probe HTTP ringan, ekstraksi judul, dan validasi URL lokal."""

from __future__ import annotations

import http.client
import ipaddress
import re
import socket
import ssl
from dataclasses import dataclass, field
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

MAX_BODY = 65536
MAX_ICON_LINKS = 8
USER_AGENT = "WebsiteManager/1.0 (launcher lokal)"


@dataclass(frozen=True)
class ProbeResult:
    status: int
    title: str
    path: str
    icon_urls: tuple[str, ...] = field(default_factory=tuple)


class _IconLinkParser(HTMLParser):
    """Kumpulkan href dari <link rel="icon"> dan apple-touch-icon."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.icons: list[str] = []
        self.apple: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "link":
            return
        data = {name.lower(): (value or "") for name, value in attrs}
        href = data.get("href", "").strip()
        if not href:
            return
        rel = {token.lower() for token in data.get("rel", "").split()}
        if "icon" in rel:
            self.icons.append(href)
        elif rel & {"apple-touch-icon", "apple-touch-icon-precomposed"}:
            self.apple.append(href)


def extract_icon_urls(document: str, base_url: str) -> tuple[str, ...]:
    """Ambil URL ikon dari HTML (rel=icon lalu apple-touch-icon), sudah di-resolve."""
    parser = _IconLinkParser()
    try:
        parser.feed(document)
        parser.close()
    except Exception:
        pass
    urls: list[str] = []
    for href in parser.icons + parser.apple:
        resolved = urljoin(base_url, href)
        parts = urlsplit(resolved)
        if parts.scheme in ("http", "https"):
            if not parts.hostname:
                continue
        elif parts.scheme == "data":
            if not resolved.lower().startswith("data:image/"):
                continue
        else:
            continue
        if resolved not in urls:
            urls.append(resolved)
            if len(urls) >= MAX_ICON_LINKS:
                break
    return tuple(urls)


def fmt_host(host: str) -> str:
    """Bungkus host IPv6 dengan kurung siku untuk URL."""
    return f"[{host}]" if ":" in host else host


def build_url(host: str, port: int, scheme: str = "http", path: str = "") -> str:
    return f"{scheme}://{fmt_host(host)}:{port}{path}"


def _decode(body: bytes, content_type: str) -> str:
    match = re.search(r"charset=([\w.-]+)", content_type, flags=re.I)
    charset = match.group(1) if match else "utf-8"
    try:
        return body.decode(charset, errors="replace")
    except LookupError:
        return body.decode("utf-8", errors="replace")


def extract_title(document: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", document, flags=re.S | re.I)
    if not match:
        return ""
    return re.sub(r"\s+", " ", match.group(1)).strip()[:120]


def probe_http(
    host: str,
    port: int,
    *,
    timeout: float = 1.2,
    max_redirects: int = 2,
    path: str = "/",
) -> ProbeResult | None:
    """Ambil halaman HTML dari host:port. Ikuti redirect same-host, kembalikan None bila bukan HTML."""
    for hop in range(max_redirects + 1):
        conn = http.client.HTTPConnection(host, port, timeout=timeout)
        try:
            conn.request(
                "GET",
                path,
                headers={
                    "Accept": "text/html,application/xhtml+xml",
                    "User-Agent": USER_AGENT,
                    "Connection": "close",
                },
            )
            response = conn.getresponse()
            status = response.status
            headers = {k.lower(): v for k, v in response.getheaders()}
            body = response.read(MAX_BODY)
        except (OSError, http.client.HTTPException):
            return None
        finally:
            conn.close()

        location = headers.get("location")
        if status in (301, 302, 303, 307, 308) and location and hop < max_redirects:
            target = urlsplit(urljoin(build_url(host, port, "http", path), location))
            target_port = target.port or 80
            if target.hostname != host or target_port != port:
                return None
            path = target.path or "/"
            if target.query:
                path = f"{path}?{target.query}"
            continue

        content_type = headers.get("content-type", "")
        is_html = (
            "text/html" in content_type.lower()
            or "application/xhtml+xml" in content_type.lower()
        )
        if not is_html:
            return None
        if not (200 <= status < 400 or status in (401, 403)):
            return None
        document = _decode(body, content_type)
        page_url = build_url(host, port, "http", path)
        return ProbeResult(
            status=status,
            title=extract_title(document),
            path=path,
            icon_urls=extract_icon_urls(document, page_url),
        )
    return None


def check_url(url: str, *, timeout: float = 1.0) -> bool:
    """True bila URL lokal menjawab HTTP (status apa pun). Hanya untuk URL lokal."""
    parts = urlsplit(url)
    host = parts.hostname
    if not host:
        return False
    port = parts.port or (443 if parts.scheme == "https" else 80)
    path = parts.path or "/"
    if parts.query:
        path = f"{path}?{parts.query}"
    if parts.scheme == "https":
        context = ssl._create_unverified_context()
        conn: http.client.HTTPConnection = http.client.HTTPSConnection(
            host, port, timeout=timeout, context=context
        )
    else:
        conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.request(
            "GET", path, headers={"User-Agent": USER_AGENT, "Connection": "close"}
        )
        response = conn.getresponse()
        response.read(2048)
        return True
    except (OSError, http.client.HTTPException, ssl.SSLError):
        return False
    finally:
        conn.close()


def is_local_hostname(host: str) -> bool:
    """True untuk localhost, IP loopback/privat/link-local/CGNAT (tanpa DNS)."""
    if not host:
        return False
    if host in ("localhost", "localhost.localdomain") or host.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return False
    return not ip.is_global


def is_local_url(url: str) -> bool:
    """True bila host URL lokal (termasuk hasil resolusi DNS ke IP lokal)."""
    parts = urlsplit(url)
    host = parts.hostname
    if not host:
        return False
    if is_local_hostname(host):
        return True
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return False
    for info in infos:
        address = info[4][0]
        try:
            if not ipaddress.ip_address(address.split("%")[0]).is_global:
                return True
        except ValueError:
            continue
    return False


def normalize_url(raw: str) -> str | None:
    """Validasi + rapikan URL manual. Kembalikan None bila tidak valid."""
    text = (raw or "").strip()
    if not text or len(text) > 500 or any(ch.isspace() for ch in text):
        return None
    if "://" not in text:
        text = "http://" + text
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    if parts.username or parts.password:
        return None
    try:
        _ = parts.port
    except ValueError:
        return None
    return text


def local_port(url: str) -> int | None:
    """Port bila URL menunjuk host lokal literal (localhost / IP lokal)."""
    parts = urlsplit(url)
    if not parts.hostname or not is_local_hostname(parts.hostname):
        return None
    return parts.port or (443 if parts.scheme == "https" else 80)
