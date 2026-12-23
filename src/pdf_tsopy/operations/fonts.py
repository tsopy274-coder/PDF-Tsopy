# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
operations/fonts.py — Γραμματοσειρά για το page.insert_text()
=============================================================
Αντικαθιστά το παλιό fonts.pyc (ίδιο API) και προσθέτει την προαιρετική «γραμματοσειρά χρήστη»
(βλ. user_fonts.py). Χωρίς επιλογή χρήστη, η συμπεριφορά είναι η ίδια όπως πριν:
Helvetica ("helv") για Latin-1 και ένα Unicode TrueType (DejaVu / Arial / Segoe UI / Tahoma) για τα υπόλοιπα.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

_FONT_NAME = "tsopy_uni"


def _user_font() -> str | None:
    try:
        from pdf_tsopy.user_fonts import get_user_font
        return get_user_font()
    except Exception:
        return None


def _candidates():
    out = []
    base = getattr(sys, "_MEIPASS", None)
    if base:
        out.append(Path(base) / "fonts" / "DejaVuSans.ttf")
    out.append(Path(__file__).resolve().parents[3] / "fonts" / "DejaVuSans.ttf")
    win = Path(os.environ.get("WINDIR", "C:\\Windows")) / "Fonts"
    for n in ("arial.ttf", "segoeui.ttf", "tahoma.ttf"):
        out.append(win / n)
    return out


def unicode_font_file() -> str | None:
    u = _user_font()
    if u:
        return u
    for p in _candidates():
        if p.exists():
            return str(p)
    return None


def needs_unicode(text: str) -> bool:
    """True αν το κείμενο έχει χαρακτήρες που δεν υπάρχουν στη Helvetica (Latin-1)."""
    return any(ord(ch) > 255 for ch in text)


_override: tuple[str, dict] | None = None


def set_text_font_override(text: str, kwargs: dict | None) -> None:
    """Για το επόμενο κείμενο ΑΥΤΗΣ της ακριβώς συμβολοσειράς: χρησιμοποίησε αυτά τα ορίσματα γραμματοσειράς
    (επιλογή του διαλόγου «Προσθήκη κειμένου»). `None`/κενό = καμία παράκαμψη."""
    global _override
    _override = (text, dict(kwargs)) if kwargs else None


def clear_text_font_override() -> None:
    global _override
    _override = None


def text_font_kwargs(text: str) -> dict:
    """Ορίσματα γραμματοσειράς για page.insert_text()."""
    if _override is not None and _override[0] == text:
        return dict(_override[1])
    u = _user_font()
    if u:
        from pdf_tsopy.user_fonts import pdf_font_name
        return {"fontname": pdf_font_name(u), "fontfile": u}
    if needs_unicode(text):
        f = unicode_font_file()
        if f:
            return {"fontname": _FONT_NAME, "fontfile": f}
    return {"fontname": "helv"}
