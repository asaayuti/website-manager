"""Penamaan, monogram, dan palet tinta prangko untuk Website Manager."""

from __future__ import annotations

import html
import re

# Palet tinta prangko. Setiap pasangan bg/ink sudah dicek kontras >= 4.5:1.
PALETTE: dict[str, dict[str, str]] = {
    "mustard": {"bg": "#E9B64A", "ink": "#1F1A0E"},
    "coral": {"bg": "#F09072", "ink": "#24120D"},
    "sage": {"bg": "#A8C6A1", "ink": "#122016"},
    "sky": {"bg": "#93C9DB", "ink": "#0F2026"},
    "rose": {"bg": "#EDAFBB", "ink": "#24141A"},
    "lilac": {"bg": "#C4B2E2", "ink": "#1A1527"},
    "cream": {"bg": "#F1E4C6", "ink": "#1B231F"},
    "indigo": {"bg": "#2B457E", "ink": "#F6EFDD"},
}

GENERIC_TITLES = {
    "dashboard",
    "home",
    "homepage",
    "login",
    "masuk",
    "beranda",
    "index",
    "app",
    "localhost",
    "untitled",
    "document",
    "web",
}


def clean_title(title: str) -> str:
    """Bersihkan <title> halaman: entity, spasi, dan potong tagline setelah pemisah."""
    text = html.unescape(re.sub(r"\s+", " ", title or "")).strip()
    text = re.split(r"\s+[—–|·]\s+|\s+-\s+", text)[0].strip()
    return text[:80].strip()


def is_human_title(title: str) -> bool:
    """True bila judul halaman layak jadi nama situs (bukan 'Dashboard' generik)."""
    if len(title) < 3:
        return False
    if not title[0].isupper():
        return False
    if title.casefold() in GENERIC_TITLES:
        return False
    return True


def clean_service_name(description: str) -> str:
    """Ubah Description systemd menjadi nama pendek yang enak dibaca."""
    text = re.sub(r"\s*\([^)]*\)", "", description or "")
    text = re.split(r"\s+[—–|·]\s+|\s+-\s+", text)[0]
    text = re.split(r"\s+(?:proxy|gateway|bridge|helper)\b", text, flags=re.I)[0]
    text = re.split(
        r"\s+(?:next\.?js|fastapi|node\.?js|python|uvicorn|streamlit)\b",
        text,
        flags=re.I,
    )[0]
    role_words = {
        "setup",
        "web",
        "local",
        "dashboard",
        "frontend",
        "backend",
        "server",
        "service",
        "app",
        "ui",
    }
    words = text.split()
    while words and words[-1].lower() in role_words:
        words.pop()
    return " ".join(words).strip(" -—–|·")[:80].strip()


def prettify_slug(slug: str) -> str:
    """'situs-saya' -> 'Situs Saya'."""
    parts = re.split(r"[-_\s]+", (slug or "").strip())
    return " ".join(p[:1].upper() + p[1:] for p in parts if p)[:80]


def derive_monogram(name: str) -> str:
    """Dua huruf awal untuk prangko: 'Meja Cockpit' -> 'MC', 'Nocturne' -> 'N'."""
    words = re.findall(r"[A-Za-zÀ-ÿ0-9]+", name or "")
    if not words:
        return "?"
    if len(words) == 1:
        return words[0][0].upper()
    return (words[0][0] + words[1][0]).upper()


def pick_color(key: str) -> str:
    """Warna tinta deterministik dari kunci situs (FNV-1a)."""
    digest = 2166136261
    for byte in (key or "").encode("utf-8"):
        digest = ((digest ^ byte) * 16777619) & 0xFFFFFFFF
    return list(PALETTE)[digest % len(PALETTE)]
