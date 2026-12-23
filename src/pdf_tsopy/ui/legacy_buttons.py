# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Αναβάθμιση παλιών κουμπιών ribbon (QToolButton με κείμενο «σύμβολο\\nετικέτα»)
σε κουμπιά με τα νέα διανυσματικά εικονίδια και σωστό μέγεθος ετικέτας.

Χρησιμοποιείται για καρτέλες που δεν έχουν ξαναγραφτεί ακόμα (π.χ. «Επεξεργασία»)."""
from __future__ import annotations

from PyQt6.QtCore import QEvent, QObject, QSize, Qt
from PyQt6.QtGui import QFontMetrics, QIcon
from PyQt6.QtWidgets import QLabel, QPushButton, QToolButton, QVBoxLayout, QWidget

from pdf_tsopy.ui import icons

_SYMBOLS = {
    "✎": "edit_text", "T": "textbox", "🖼": "image", "💧": "watermark", "🗜": "compress",
    "🔍": "searchable", "✍": "signature", "🔀": "compare", "✏": "pencil", "🔗": "link",
    "📝": "form", "▮": "redact", "🗑": "delete_last",
}

_STYLE = (
    "QToolButton { background: transparent; border: none; border-radius: 6px; color: #E8EAED;"
    " font-size: 11px; padding: 3px 4px; }"
    "QToolButton:hover { background: #2B3444; }"
    "QToolButton:pressed { background: #374257; }"
    "QToolButton:disabled { color: #6B7385; }"
    "QToolButton::menu-indicator { image: none; width: 0px; }"
)


def _clean(symbol: str) -> str:
    return symbol.replace("\ufe0f", "").strip()


def _icon_name(symbol: str, label: str) -> str | None:
    name = _SYMBOLS.get(_clean(symbol))
    if name == "searchable" and "ocr" in label.lower():
        return "ocr_pdf"
    return name


_SIDE_PAD = 26     # κενό αριστερά+δεξιά από το πιο πλατύ κείμενο
_MIN_W = 80
_GAP = 14          # απόσταση ανάμεσα στα κουμπιά

_PUSH_STYLE = (
    "QPushButton { background: transparent; border: none; border-radius: 6px; padding: 0px; }"
    "QPushButton:hover { background: #2B3444; }"
    "QPushButton:pressed { background: #374257; }"
)


class _EnabledWatcher(QObject):
    """Αλλάζει το εικονίδιο/χρώμα του QPushButton όταν ενεργοποιείται ή απενεργοποιείται."""

    def __init__(self, btn: QPushButton, icon_lbl: QLabel, text_lbl: QLabel, name: str, px: int):
        super().__init__(btn)
        self._btn, self._icon, self._text, self._name, self._px = btn, icon_lbl, text_lbl, name, px
        btn.installEventFilter(self)
        self.refresh()

    def fit(self) -> None:
        """Πλάτος/ύψος από το ΠΡΑΓΜΑΤΙΚΟ μέγεθος της ετικέτας (μετά το στυλ), ώστε να μη κόβεται ποτέ."""
        self._text.ensurePolished()
        hint = self._text.sizeHint()
        lines = max(1, self._text.text().count("\n") + 1)
        width = max(_MIN_W, hint.width() + _SIDE_PAD)
        height = max(66, self._px + hint.height() + 26)
        if (self._btn.width(), self._btn.height()) != (width, height):
            self._btn.setFixedSize(width, height)

    def refresh(self) -> None:
        on = self._btn.isEnabled()
        pm = icons.icon_pixmap(self._name, self._px, disabled=not on)
        if pm is not None:
            self._icon.setPixmap(pm)
        colour = "#E8EAED" if on else "#6B7385"
        self._text.setStyleSheet(f"color: {colour}; font-size: 11px; background: transparent; border: none;")

    def eventFilter(self, obj, event):
        et = event.type()
        if et == QEvent.Type.EnabledChange:
            self.refresh()
        elif et in (QEvent.Type.Show, QEvent.Type.FontChange, QEvent.Type.StyleChange, QEvent.Type.Polish):
            self.fit()
        return False


def _restyle_push(btn: QPushButton, name: str, label_lines: list[str], icon_px: int) -> None:
    btn.setText("")
    btn.setIcon(QIcon())
    btn.setStyleSheet(_PUSH_STYLE)
    lay = QVBoxLayout(btn)
    lay.setContentsMargins(4, 6, 4, 4)
    lay.setSpacing(3)
    icon_lbl = QLabel()
    icon_lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
    text_lbl = QLabel("\n".join(label_lines))
    text_lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
    for w in (icon_lbl, text_lbl):
        w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        lay.addWidget(w)
    lay.setAlignment(icon_lbl, Qt.AlignmentFlag.AlignHCenter)
    watcher = _EnabledWatcher(btn, icon_lbl, text_lbl, name, icon_px)   # εφαρμόζει και το στυλ γραμμάτων
    watcher.fit()


def restyle_legacy_buttons(root: QWidget, icon_px: int = 22) -> int:
    """Επιστρέφει πόσα κουμπιά αναβαθμίστηκαν."""
    done = 0
    buttons = root.findChildren(QToolButton) + root.findChildren(QPushButton)
    for btn in buttons:
        if btn.property("_legacy_done"):
            continue
        parts = btn.text().split("\n")
        if len(parts) < 2:
            continue
        label_lines = [p.strip() for p in parts[1:] if p.strip()]
        name = _icon_name(parts[0], " ".join(label_lines))
        pm = icons.icon_pixmap(name, icon_px) if name else None
        if pm is None:
            continue
        btn.setProperty("_legacy_done", True)
        if isinstance(btn, QPushButton):
            _restyle_push(btn, name, label_lines, icon_px)
            done += 1
            continue
        btn.setText("\n".join(label_lines))
        btn.setIcon(QIcon(pm))
        btn.setIconSize(QSize(icon_px, icon_px))
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn.setStyleSheet(_STYLE)
        font = btn.font()
        font.setPixelSize(12)
        fm = QFontMetrics(font)
        width = max(fm.horizontalAdvance(line) for line in label_lines) + _SIDE_PAD
        height = icon_px + fm.height() * len(label_lines) + 22
        btn.setFixedSize(max(_MIN_W, width), max(66, height))
        done += 1
    _spread(root, buttons)
    return done


def _spread(root: QWidget, buttons) -> None:
    """Περισσότερος χώρος ανάμεσα στα κουμπιά: αυξάνει το spacing των layouts που τα περιέχουν."""
    seen = set()
    for btn in buttons:
        if not btn.property("_legacy_done"):
            continue
        parent = btn.parentWidget()
        lay = parent.layout() if parent is not None else None
        if lay is not None and id(lay) not in seen and hasattr(lay, "setSpacing"):
            seen.add(id(lay))
            lay.setSpacing(max(lay.spacing(), _GAP))
