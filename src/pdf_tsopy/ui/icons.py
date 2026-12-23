# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Σετ εικονιδίων του ribbon (διανυσματικά SVG μέσα στον κώδικα, ενιαίο στυλ).

Σχεδιάστηκαν από την αρχή για το PDF-Tsopy. Χρήση: icon_pixmap(όνομα, μέγεθος, disabled).
Το KEY_MAP αντιστοιχίζει τα παλιά σύμβολα κειμένου (π.χ. "🖨") στα ονόματα των εικονιδίων.
"""
from __future__ import annotations

from PyQt6.QtCore import QByteArray, QRectF, Qt
from PyQt6.QtGui import QGuiApplication, QPainter, QPixmap

try:  # το QtSvg περιλαμβάνεται στο PyQt6· αν λείπει, τα κουμπιά δείχνουν το σύμβολο κειμένου
    from PyQt6.QtSvg import QSvgRenderer
except ImportError:  # pragma: no cover
    QSvgRenderer = None

INK = "#DCE3EE"      # περίγραμμα
BLUE = "#4DA3FF"
TEAL = "#35C9B5"
GREEN = "#6BBF4E"
ORANGE = "#FFA94D"
RED = "#FF6B6B"
PURPLE = "#A78BFA"
YELLOW = "#FFD166"

_HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{ink}" '
         'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">').format(ink=INK)


def _svg(body: str) -> str:
    return _HEAD + body + "</svg>"


_PAGE = '<path d="M6 3h8l5 5v13H6z"/><path d="M14 3v5h5"/>'


def _badge_doc(color: str, glyph: str) -> str:
    return (f'<path d="M5 2.5h9l5 5v14H5z" fill="{color}" stroke="none"/>'
            f'<path d="M14 2.5v5h5" stroke="#FFFFFF" stroke-opacity=".7"/>'
            f'<g stroke="#FFFFFF" stroke-width="2">{glyph}</g>')


def _magnifier(cx=10, cy=10, r=6) -> str:
    return f'<circle cx="{cx}" cy="{cy}" r="{r}"/><path d="M{cx + r * .72:.1f} {cy + r * .72:.1f}L20 20"/>'


def _ocr(badge_color: str, glyph: str) -> str:
    return (f'<path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3" stroke="{PURPLE}"/>'
            f'<path d="M7 9h8M7 12.5h5" stroke="{INK}"/>'
            f'<rect x="12.5" y="12.5" width="10" height="10" rx="2.5" fill="{badge_color}" stroke="#1F2733" stroke-width="1.2"/>'
            f'<g stroke="#FFFFFF" stroke-width="1.5">{glyph}</g>')


ICONS: dict[str, str] = {
    "zoom_out": _svg(_magnifier() + '<path d="M7 10h6" stroke="' + BLUE + '"/>'),
    "zoom_in": _svg(_magnifier() + '<path d="M7 10h6M10 7v6" stroke="' + BLUE + '"/>'),
    "rotate_left": _svg(f'<path d="M4.5 9.5A8 8 0 1 1 4 14" stroke="{BLUE}"/><path d="M4 4.5v5h5" stroke="{BLUE}"/>'),
    "rotate_right": _svg(f'<g transform="translate(24 0) scale(-1 1)"><path d="M4.5 9.5A8 8 0 1 1 4 14" stroke="{BLUE}"/><path d="M4 4.5v5h5" stroke="{BLUE}"/></g>'),
    "print": _svg(f'<rect x="6.5" y="3" width="11" height="5.5" rx="1"/><rect x="3" y="8.5" width="18" height="8.5" rx="2" fill="{BLUE}" fill-opacity=".25"/>'
                  f'<rect x="7" y="14" width="10" height="7" rx="1" fill="#1F2733"/><circle cx="17.5" cy="11.5" r=".8" fill="{INK}"/>'),
    "compare": _svg(f'<path d="M4 8h14M14.5 4.5L18 8l-3.5 3.5" stroke="{BLUE}"/><path d="M20 16H6M9.5 12.5L6 16l3.5 3.5" stroke="{ORANGE}"/>'),
    "read": _svg(f'<path d="M4 9.5h3.5L13 5v14l-5.5-4.5H4z" fill="{BLUE}" fill-opacity=".35"/>'
                 f'<path d="M16 9a4.2 4.2 0 0 1 0 6" stroke="{TEAL}"/><path d="M18.7 6.5a8 8 0 0 1 0 11" stroke="{TEAL}"/>'),
    "pause": _svg(f'<rect x="6" y="4.5" width="4" height="15" rx="1.3" fill="{BLUE}" stroke="none"/><rect x="14" y="4.5" width="4" height="15" rx="1.3" fill="{BLUE}" stroke="none"/>'),
    "stop": _svg(f'<rect x="5.5" y="5.5" width="13" height="13" rx="2.5" fill="{BLUE}" stroke="none"/>'),
    "voice": _svg(f'<rect x="9" y="3" width="6" height="11" rx="3" fill="{PURPLE}" fill-opacity=".4" stroke="{PURPLE}"/>'
                  f'<path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3M9 21h6"/>'),
    "highlight": _svg(f'<rect x="3.5" y="17.5" width="17" height="3.5" rx="1.2" fill="{YELLOW}" stroke="none"/>'
                      f'<path d="M14.5 3l5 5-8 8H6.5v-5z" fill="{ORANGE}" fill-opacity=".35"/>'),
    "strike": _svg(f'<path d="M16.5 7C15.5 5 13.5 4 11.5 4 8.5 4 6.5 5.7 6.5 8c0 4.5 10.5 3 10.5 8 0 2.3-2.2 4-5 4-2.2 0-4.2-1-5.2-3"/><path d="M3.5 12h17" stroke="{RED}"/>'),
    "underline": _svg(f'<path d="M7 4v8a5 5 0 0 0 10 0V4"/><path d="M4.5 20.5h15" stroke="{BLUE}"/>'),
    "textbox": _svg(f'<rect x="3" y="5" width="18" height="14" rx="2.2" stroke-dasharray="2.6 2.4" stroke="{BLUE}"/><path d="M8.5 9.5h7M12 9.5V16"/>'),
    "pencil": _svg(f'<path d="M4 20l1-5L16.5 3.5l4 4L9 19z" fill="{ORANGE}" fill-opacity=".3" stroke="{ORANGE}"/><path d="M13.5 6.5l4 4M4 20l5-1"/>'),
    "shape": _svg(f'<rect x="3.5" y="10" width="10.5" height="10.5" rx="2" fill="{BLUE}" fill-opacity=".3" stroke="{BLUE}"/>'
                  f'<circle cx="15" cy="9" r="5.5" fill="{PURPLE}" fill-opacity=".35" stroke="{PURPLE}"/>'),
    "word": _svg(_badge_doc("#2B7CD3", '<path d="M8 10.5l1.5 7 2.5-6 2.5 6 1.5-7" stroke-width="1.6"/>')),
    "excel": _svg(_badge_doc("#21A366", '<path d="M9 10l6 8M15 10l-6 8" stroke-width="1.8"/>')),
    "powerpoint": _svg(_badge_doc("#E8590C", '<path d="M10 18.5V10h3a2.6 2.6 0 0 1 0 5.2h-3" stroke-width="1.7"/>')),
    "image": _svg(f'<rect x="3" y="4.5" width="18" height="15" rx="2.2" fill="{TEAL}" fill-opacity=".2" stroke="{TEAL}"/>'
                  f'<circle cx="8.5" cy="9.5" r="1.8" fill="{YELLOW}" stroke="none"/><path d="M3.5 17.5l5-5 3.5 3.5 3-4 5.5 6"/>'),
    "markdown": _svg(f'<rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="M6 15V9.5l2.8 3.2 2.8-3.2V15" stroke="{INK}"/>'
                     f'<path d="M17 9.5v5m-2.4-2.4L17 14.6l2.4-2.5" stroke="{GREEN}"/>'),
    "ocr_pdf": _svg(_ocr(RED, '<path d="M15 16h5M15 18.5h5M15 21h3"/>')),
    "ocr_markdown": _svg(_ocr("#6E7B91", '<path d="M14.5 21v-5l2 2.5 2-2.5v5"/>')),
    "ocr_word": _svg(_ocr("#2B7CD3", '<path d="M14 15.5l1 5 1.5-4 1.5 4 1-5"/>')),
    "ocr_excel": _svg(_ocr("#21A366", '<path d="M14.5 15.5l5 5M19.5 15.5l-5 5"/>')),
    "office_to_pdf": _svg(f'<rect x="3.5" y="3.5" width="10.5" height="17" rx="1.5" fill="{BLUE}" fill-opacity=".25" stroke="{BLUE}"/>'
                          f'<path d="M6.5 7.5h1.5M10 7.5h1.5M6.5 11h1.5M10 11h1.5M6.5 14.5h1.5M10 14.5h1.5"/>'
                          f'<path d="M14 12h6.5V20.5H14z" fill="{RED}" fill-opacity=".85" stroke="none"/><path d="M16 15h2.7M16 17.5h2.7" stroke="#FFFFFF" stroke-width="1.3"/>'),
    "image_to_pdf": _svg(f'<rect x="3" y="4.5" width="12.5" height="11" rx="2" fill="{TEAL}" fill-opacity=".2" stroke="{TEAL}"/>'
                         f'<path d="M4 14l3.5-3.5 2.5 2.5 2-2.5 2.5 3.5"/>'
                         f'<path d="M11.5 12H21v9h-9.5z" fill="{RED}" fill-opacity=".9" stroke="none"/><path d="M14 15.5h4.5M14 18h4.5" stroke="#FFFFFF" stroke-width="1.3"/>'),
    "batch": _svg(f'<circle cx="12" cy="12" r="8.2" stroke-width="3" stroke-dasharray="3.2 3.2" stroke-dashoffset="1.6" stroke="{PURPLE}"/>'
                  f'<circle cx="12" cy="12" r="6" fill="{PURPLE}" fill-opacity=".3" stroke="{PURPLE}"/><circle cx="12" cy="12" r="2.3"/>'),
    "insert_page": _svg(f'{_PAGE}<circle cx="17.5" cy="17.5" r="4.6" fill="{GREEN}" stroke="#1F2733" stroke-width="1.2"/><path d="M17.5 15.3v4.4M15.3 17.5h4.4" stroke="#FFFFFF" stroke-width="1.6"/>'),
    "split": _svg(f'<rect x="3" y="5" width="7.5" height="14" rx="1.5" fill="{BLUE}" fill-opacity=".25" stroke="{BLUE}"/>'
                  f'<rect x="13.5" y="5" width="7.5" height="14" rx="1.5" fill="{BLUE}" fill-opacity=".25" stroke="{BLUE}"/>'
                  f'<path d="M12 3v18" stroke="{ORANGE}" stroke-dasharray="2 2"/>'),
    "merge": _svg(f'<rect x="3" y="5" width="7.5" height="14" rx="1.5" fill="{GREEN}" fill-opacity=".25" stroke="{GREEN}"/>'
                  f'<rect x="13.5" y="5" width="7.5" height="14" rx="1.5" fill="{GREEN}" fill-opacity=".25" stroke="{GREEN}"/>'
                  f'<path d="M7 12h10M14.5 9.5L17 12l-2.5 2.5"/>'),
    "invert": _svg(f'<path d="M8 20V5M4.5 8.5L8 5l3.5 3.5" stroke="{BLUE}"/><path d="M16 4v15M12.5 15.5L16 19l3.5-3.5" stroke="{ORANGE}"/>'),
    "crop": _svg(f'<path d="M7 3v14h14M3 7h14v14" stroke="{ORANGE}"/>'),
    "page_size": _svg(f'<rect x="4" y="4" width="16" height="16" rx="2.2" stroke-dasharray="2.6 2.4"/><path d="M9.5 14.5l5-5M10 9.5h4.5V14" stroke="{BLUE}"/>'),
    "delete_page": _svg(f'<path d="M4.5 6.5h15M9 6.5V4.5h6v2M6.5 6.5l1 14h9l1-14" fill="{RED}" fill-opacity=".22" stroke="{RED}"/><path d="M10 10.5v6M14 10.5v6"/>'),
    "move_page": _svg(f'<path d="M12 3v18M8 7l4-4 4 4M8 17l4 4 4-4" stroke="{BLUE}"/>'),
    "number_pages": _svg(f'<path d="M9.5 4L8 20M16 4l-1.5 16M4.5 9h16M3.5 15h16" stroke="{TEAL}"/>'),
    "page_images": _svg(f'<rect x="3" y="4.5" width="18" height="15" rx="2.2" fill="{TEAL}" fill-opacity=".2" stroke="{TEAL}"/>'
                        f'<circle cx="8.5" cy="9.5" r="1.8" fill="{YELLOW}" stroke="none"/><path d="M3.5 17.5l5-5 3.5 3.5 3-4 5.5 6"/>'),
    "lock": _svg(f'<rect x="5" y="11" width="14" height="10" rx="2.4" fill="{ORANGE}" stroke="{ORANGE}"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/><circle cx="12" cy="16" r="1.3" fill="#1F2733" stroke="none"/>'),
    "unlock": _svg(f'<rect x="5" y="11" width="14" height="10" rx="2.4" fill="{GREEN}" stroke="{GREEN}"/><path d="M8 11V8a4 4 0 0 1 7.6-1.7"/><circle cx="12" cy="16" r="1.3" fill="#1F2733" stroke="none"/>'),
    "edit_text": _svg(f'<path d="M4 6.5h9M4 11h6M4 15.5h4" stroke="{INK}"/><path d="M20 8.5l-9 9-3.5 1 1-3.5 9-9z" fill="{ORANGE}" fill-opacity=".3" stroke="{ORANGE}"/>'),
    "watermark": _svg(f'<path d="M12 3.5C9 8 6 11 6 14.5a6 6 0 0 0 12 0C18 11 15 8 12 3.5z" fill="{BLUE}" fill-opacity=".3" stroke="{BLUE}"/><path d="M9.2 15a3 3 0 0 0 2.3 2.4" stroke="{INK}"/>'),
    "compress": _svg(f'<path d="M4 4.5h16v15H4z" fill="{TEAL}" fill-opacity=".15" stroke="{TEAL}"/><path d="M9 8l3 3 3-3M9 16l3-3 3 3" stroke="{TEAL}"/><path d="M12 4.5v3M12 16.5v3" stroke="{INK}"/>'),
    "searchable": _svg(f'<path d="M5 2.5h9l5 5v14H5z"/><path d="M14 2.5v5h5"/>' + f'<circle cx="11" cy="14" r="3.6" fill="{BLUE}" fill-opacity=".25" stroke="{BLUE}"/><path d="M13.7 16.7L17 20" stroke="{BLUE}"/>'),
    "signature": _svg(f'<path d="M3.5 17c2-5 3.5-9 5-9 2 0-1.5 8.5 0 8.5 1.5 0 2-3.5 3.5-3.5s.5 3 2 3c1 0 1.5-1.5 2.5-1.5" stroke="{PURPLE}"/><path d="M3.5 20.5h17" stroke="{INK}"/>'),
    "link": _svg(f'<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1" stroke="{BLUE}"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" stroke="{TEAL}"/>'),
    "form": _svg(f'<rect x="4" y="3.5" width="16" height="17" rx="2.2" fill="{GREEN}" fill-opacity=".15" stroke="{GREEN}"/><path d="M8 8.5h8M8 12h8M8 15.5h4" stroke="{INK}"/><path d="M14.5 16l1.5 1.5 3-3.5" stroke="{GREEN}"/>'),
    "redact": _svg(f'<rect x="3" y="9.5" width="18" height="5.5" rx="1" fill="#0F141C" stroke="{INK}"/><path d="M5 5h9M5 19h6" stroke="{INK}" stroke-opacity=".6"/>'),
    "undo": _svg(f'<path d="M9 14L4 9l5-5" stroke="{BLUE}"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H10" stroke="{BLUE}"/>'),
    "delete_last": _svg(f'<path d="M9 7H5V3" stroke="{ORANGE}"/><path d="M5.3 7A8 8 0 1 1 4.5 13" stroke="{ORANGE}"/><path d="M9.5 10.5l5 5M14.5 10.5l-5 5" stroke="{RED}"/>'),
}

# Παλιά σύμβολα κειμένου των κουμπιών -> όνομα εικονιδίου
KEY_MAP: dict[str, str] = {
    "−": "zoom_out", "+": "zoom_in", "↺": "rotate_left", "↻": "rotate_right", "🖨": "print", "⇄": "compare",
    "🔊": "read", "⏸": "pause", "⏹": "stop", "🗣": "voice",
    "▬": "highlight", "S̶": "strike", "U̲": "underline", "T": "textbox", "✏": "pencil", "◻": "shape",
    "W": "word", "X": "excel", "P": "powerpoint", "🖼": "image", "M↓": "markdown",
    "🔍📄": "ocr_pdf", "🔍M↓": "ocr_markdown", "🔍W": "ocr_word", "🔍X": "ocr_excel",
    "🏢": "office_to_pdf", "📄": "image_to_pdf", "⚙": "batch",
    "⊕": "insert_page", "⊣⊢": "split", "⊢⊣": "merge", "⇅": "invert", "⊡": "crop", "⬜": "page_size",
    "🗑": "delete_page", "🖼️": "image", "↕": "move_page", "#": "number_pages", "🔒": "lock", "🔓": "unlock", "↶": "undo",
}

# Το 🖼 στην καρτέλα Σελίδα είναι «εικόνες της σελίδας»· ο κώδικας το ξεχωρίζει από την ετικέτα
_NEEDS_PAGE_IMAGES = ("σελίδας", "de la page", "of the page", "der seite")

_cache: dict[tuple, QPixmap] = {}


def has_icon(key: str) -> bool:
    return QSvgRenderer is not None and key in KEY_MAP


def name_for(key: str, label: str = "") -> str | None:
    name = KEY_MAP.get(key)
    if name == "image" and any(w in label.lower() for w in _NEEDS_PAGE_IMAGES):
        return "page_images"
    return name


def icon_pixmap(name: str, size: int = 20, disabled: bool = False) -> QPixmap | None:
    if QSvgRenderer is None or name not in ICONS:
        return None
    app = QGuiApplication.instance()
    screen = QGuiApplication.primaryScreen() if app else None
    dpr = screen.devicePixelRatio() if screen else 1.0
    key = (name, size, disabled, dpr)
    if key in _cache:
        return _cache[key]
    px = QPixmap(int(size * dpr), int(size * dpr))
    px.setDevicePixelRatio(dpr)
    px.fill(Qt.GlobalColor.transparent)
    renderer = QSvgRenderer(QByteArray(ICONS[name].encode("utf-8")))
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setOpacity(0.38 if disabled else 1.0)
    renderer.render(p, QRectF(0, 0, size, size))
    p.end()
    _cache[key] = px
    return px
