# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Αναγνώριση γραμματοσειράς κειμένου μιας σελίδας και αντιστοίχιση σε γραμματοσειρά
που υπάρχει στον υπολογιστή (για να γράφεται το νέο κείμενο με την ίδια όψη).

Δημόσιο API:
    font_catalog() -> list[FontEntry]          όλες οι διαθέσιμες γραμματοσειρές (.ttf/.otf)
    detect_page_font(page, near=None)          -> DetectedFont | None
    match_font(detected, text)                 -> FontEntry | None  (καλύπτει όλους τους χαρακτήρες)
    family_variant(family, bold, italic, text) -> FontEntry | None
    font_kwargs(entry)                         -> {"fontname", "fontfile"} για page.insert_text
"""
from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import pymupdf

_STYLE_WORDS = re.compile(
    r"(bolditalic|boldoblique|bold|italic|oblique|regular|book|medium|semibold|demibold|light|black|heavy|"
    r"narrow|condensed|bd|it|mt|psmt|ps)$")


@dataclass(frozen=True)
class FontEntry:
    family: str          # όνομα για εμφάνιση, π.χ. "Liberation Serif"
    key: str             # κανονικοποιημένο κλειδί οικογένειας
    path: str
    bold: bool
    italic: bool
    serif: bool
    mono: bool


@dataclass(frozen=True)
class DetectedFont:
    name: str
    key: str
    size: float
    color: tuple         # (r, g, b) 0..1
    bold: bool
    italic: bool
    serif: bool
    mono: bool


# αντιστοιχίσεις γνωστών ονομάτων PDF → όμοιες γραμματοσειρές υπολογιστή
_ALIASES = {
    "helvetica": ("arial", "liberationsans", "dejavusans"),
    "arial": ("arial", "liberationsans", "dejavusans"),
    "times": ("timesnewroman", "liberationserif", "dejavuserif"),
    "timesroman": ("timesnewroman", "liberationserif", "dejavuserif"),
    "timesnewroman": ("timesnewroman", "liberationserif", "dejavuserif"),
    "courier": ("couriernew", "liberationmono", "consolas", "dejavusansmono"),
    "couriernew": ("couriernew", "liberationmono", "consolas", "dejavusansmono"),
    "calibri": ("calibri", "carlito", "liberationsans"),
    "cambria": ("cambria", "caladea", "liberationserif"),
}
_FALLBACK = {
    "mono": ("couriernew", "consolas", "liberationmono", "dejavusansmono"),
    "serif": ("timesnewroman", "georgia", "liberationserif", "dejavuserif"),
    "sans": ("arial", "segoeui", "tahoma", "liberationsans", "dejavusans"),
}

_catalog: list[FontEntry] | None = None
_font_cache: dict[str, pymupdf.Font | None] = {}


# ── ονόματα ────────────────────────────────────────────────────────────────
def normalize_family(name: str) -> str:
    """«ABCDEF+Arial-BoldMT» → «arial»· αφαιρεί πρόθεμα υποσυνόλου, κενά και λέξεις στυλ."""
    n = re.sub(r"^[A-Z]{6}\+", "", name or "")
    n = re.sub(r"[\s_,\-]+", "", n).lower()
    prev = None
    while prev != n:
        prev = n
        n = _STYLE_WORDS.sub("", n)
    return n


def _display_family(name: str) -> str:
    base = re.sub(r"^[A-Z]{6}\+", "", name or "").replace("-", " ").replace("_", " ")
    words = base.split()
    while words and re.fullmatch(r"(?i)(bold|italic|oblique|regular|book|medium|semibold|bolditalic|light|black)", words[-1]):
        words.pop()
    return " ".join(words) or name


def _open_font(path: str):
    if path not in _font_cache:
        try:
            _font_cache[path] = pymupdf.Font(fontfile=path)
        except Exception:
            _font_cache[path] = None
    return _font_cache[path]


def covers(entry: FontEntry, text: str) -> bool:
    f = _open_font(entry.path)
    if f is None:
        return False
    return all(ch.isspace() or f.has_glyph(ord(ch)) for ch in text)


# ── κατάλογος ──────────────────────────────────────────────────────────────
def _font_dirs() -> list[Path]:
    dirs: list[Path] = []
    try:
        from pdf_tsopy.user_fonts import bundled_dir, fonts_dir
        dirs += [bundled_dir(), fonts_dir()]
    except Exception:
        dirs.append(Path(__file__).resolve().parents[3] / "fonts")
    win = os.environ.get("WINDIR")
    if win:
        dirs.append(Path(win) / "Fonts")
    local = os.environ.get("LOCALAPPDATA")
    if local:
        dirs.append(Path(local) / "Microsoft" / "Windows" / "Fonts")
    if sys.platform.startswith("linux"):
        dirs += [Path("/usr/share/fonts"), Path.home() / ".fonts"]
    elif sys.platform == "darwin":
        dirs += [Path("/Library/Fonts"), Path.home() / "Library" / "Fonts"]
    return [d for d in dirs if d.is_dir()]


def font_catalog(refresh: bool = False) -> list[FontEntry]:
    global _catalog
    if _catalog is not None and not refresh:
        return _catalog
    seen: set[str] = set()
    out: list[FontEntry] = []
    for d in _font_dirs():
        for p in sorted(d.rglob("*")):
            if p.suffix.lower() not in (".ttf", ".otf") or str(p) in seen:
                continue
            seen.add(str(p))
            f = _open_font(str(p))
            if f is None or not f.name:
                continue
            out.append(FontEntry(
                family=_display_family(f.name), key=normalize_family(f.name), path=str(p),
                bold=bool(f.is_bold), italic=bool(f.is_italic), serif=bool(f.is_serif), mono=bool(f.is_monospaced)))
    _catalog = out
    return out


def families(text: str = "") -> list[str]:
    """Ονόματα οικογενειών (ταξινομημένα) που καλύπτουν το κείμενο (αν δοθεί)."""
    seen: dict[str, str] = {}
    for e in font_catalog():
        if e.key in seen:
            continue
        if text and not covers(e, text):
            continue
        seen[e.key] = e.family
    return sorted(seen.values(), key=str.lower)


def family_variant(family: str, bold: bool, italic: bool, text: str = "") -> FontEntry | None:
    """Η καλύτερη παραλλαγή (έντονη/πλάγια) της οικογένειας· None αν δεν υπάρχει/καλύπτει το κείμενο."""
    key = normalize_family(family)
    cands = [e for e in font_catalog() if e.key == key and (not text or covers(e, text))]
    if not cands:
        return None
    return min(cands, key=lambda e: (e.bold != bold) * 2 + (e.italic != italic))


def resolve_family(family: str, bold: bool, italic: bool, text: str = "") -> tuple[FontEntry | None, bool]:
    """Η παραλλαγή της οικογένειας που θα χρησιμοποιηθεί και αν χρειάστηκε εναλλακτική.

    Επιστρέφει (entry, warn): warn=True όταν η οικογένεια δεν έχει όλους τους χαρακτήρες του
    κειμένου και διαλέχτηκε κοντινή γραμματοσειρά.
    """
    entry = family_variant(family, bold, italic, text)
    if entry is not None:
        return entry, False
    any_entry = family_variant(family, bold, italic)
    probe = DetectedFont(name=family, key=normalize_family(family), size=11, color=(0, 0, 0),
                         bold=bold, italic=italic,
                         serif=bool(any_entry and any_entry.serif), mono=bool(any_entry and any_entry.mono))
    return match_font(probe, text), True


# ── αναγνώριση ─────────────────────────────────────────────────────────────
def _rgb(c: int) -> tuple:
    return ((c >> 16 & 255) / 255, (c >> 8 & 255) / 255, (c & 255) / 255)


def _style(span: dict) -> tuple[bool, bool, bool, bool]:
    flags = span.get("flags", 0)
    name = (span.get("font") or "").lower()
    bold = bool(flags & 16) or "bold" in name or name.endswith("-bd")
    italic = bool(flags & 2) or "italic" in name or "oblique" in name
    return bold, italic, bool(flags & 4), bool(flags & 8)


def detect_page_font(page, near=None) -> DetectedFont | None:
    """Η κυρίαρχη γραμματοσειρά της σελίδας (κατά πλήθος χαρακτήρων)· αν δοθεί `near` (Point),
    η γραμματοσειρά του κοντινότερου κειμένου."""
    try:
        data = page.get_text("dict")
    except Exception:
        return None
    spans = [s for b in data.get("blocks", []) if b.get("type") == 0
             for ln in b.get("lines", []) for s in ln.get("spans", []) if s.get("text", "").strip()]
    if not spans:
        return None
    if near is not None:
        def dist(s):
            r = pymupdf.Rect(s["bbox"])
            dx = max(r.x0 - near.x, 0, near.x - r.x1)
            dy = max(r.y0 - near.y, 0, near.y - r.y1)
            return dx * dx + dy * dy
        chosen = min(spans, key=dist)
    else:
        counts: dict[tuple, int] = {}
        for s in spans:
            k = (s.get("font"), round(s.get("size", 11) * 2) / 2, s.get("color", 0))
            counts[k] = counts.get(k, 0) + len(s["text"].strip())
        best = max(counts, key=counts.get)
        chosen = next(s for s in spans if (s.get("font"), round(s.get("size", 11) * 2) / 2, s.get("color", 0)) == best)
    bold, italic, serif, mono = _style(chosen)
    name = chosen.get("font") or ""
    return DetectedFont(name=re.sub(r"^[A-Z]{6}\+", "", name), key=normalize_family(name),
                        size=round(float(chosen.get("size", 11)), 1), color=_rgb(int(chosen.get("color", 0))),
                        bold=bold, italic=italic, serif=serif, mono=mono)


# ── αντιστοίχιση ───────────────────────────────────────────────────────────
def match_font(det: DetectedFont | None, text: str = "") -> FontEntry | None:
    """Γραμματοσειρά του υπολογιστή που μοιάζει με την αναγνωρισμένη και έχει όλους τους χαρακτήρες."""
    if det is None:
        keys: tuple = _FALLBACK["sans"]
    else:
        keys = (det.key,) + _ALIASES.get(det.key, ())
        keys += _FALLBACK["mono" if det.mono else "serif" if det.serif else "sans"]
    bold = det.bold if det else False
    italic = det.italic if det else False
    for key in keys:
        cands = [e for e in font_catalog() if e.key == key and (not text or covers(e, text))]
        if cands:
            return min(cands, key=lambda e: (e.bold != bold) * 2 + (e.italic != italic))
    # τελευταία λύση: οτιδήποτε καλύπτει το κείμενο
    for e in font_catalog():
        if covers(e, text or "a"):
            return e
    return None


def font_kwargs(entry: FontEntry | None) -> dict:
    """Ορίσματα για page.insert_text()· {} αν δεν υπάρχει επιλογή (χρησιμοποιείται η προεπιλογή)."""
    if entry is None:
        return {}
    from pdf_tsopy.user_fonts import pdf_font_name
    return {"fontname": pdf_font_name(entry.path), "fontfile": entry.path}
