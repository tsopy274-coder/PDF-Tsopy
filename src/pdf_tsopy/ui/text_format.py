# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Μορφοποίηση κειμένου μέσα στο πλωτό πλαίσιο (FloatingItem).

* ``fit_pixel_size``: το μεγαλύτερο μέγεθος γραμμάτων (px) που χωράει το κείμενο, με αναδίπλωση, σε πλαίσιο w×h.
* ``qfont_for``: QFont που ταιριάζει με την οικογένεια/έντονα/πλάγια που επέλεξε ο χρήστης.
* ``TextFormatBar``: γραμμή με γραμματοσειρά, μέγεθος, B, I και χρώμα· εκπέμπει ``changed(dict)``.
"""
from __future__ import annotations

from typing import Callable

from PyQt6.QtCore import QRect, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QFontMetrics
from PyQt6.QtWidgets import (QColorDialog, QComboBox, QDoubleSpinBox, QHBoxLayout, QPushButton,
                             QWidget)

_TIPS = {
    "el": dict(bold="Έντονα", italic="Πλάγια", color="Χρώμα", size="Μέγεθος (pt)", font="Γραμματοσειρά"),
    "en": dict(bold="Bold", italic="Italic", color="Colour", size="Size (pt)", font="Font"),
    "de": dict(bold="Fett", italic="Kursiv", color="Farbe", size="Größe (pt)", font="Schriftart"),
    "fr": dict(bold="Gras", italic="Italique", color="Couleur", size="Taille (pt)", font="Police"),
    "it": dict(bold="Grassetto",
         italic="Corsivo",
         color="Colore",
         size="Dimensione (pt)",
         font="Carattere"),
    "es": dict(bold="Negrita",
         italic="Cursiva",
         color="Color",
         size="Tamaño (pt)",
         font="Fuente"),
}
_font_ids: dict[str, list[str]] = {}


def fit_pixel_size(text: str, make_font: Callable[[int], QFont], w: float, h: float,
                   lo: int = 4, hi: int = 800) -> int:
    """Μεγαλύτερο μέγεθος px (lo..hi) ώστε το κείμενο να χωράει με αναδίπλωση σε πλαίσιο w×h."""
    avail_w = max(1, int(w))
    avail_h = max(1, int(h))

    def fits(px: int) -> bool:
        fm = QFontMetrics(make_font(px))
        r = fm.boundingRect(QRect(0, 0, avail_w, 100000), int(Qt.TextFlag.TextWordWrap), text)
        return r.height() <= avail_h and r.width() <= avail_w

    if not fits(lo):
        return lo
    a, b = lo, hi
    while a < b:
        mid = (a + b + 1) // 2
        if fits(mid):
            a = mid
        else:
            b = mid - 1
    return a


def _family_for_path(path: str) -> str | None:
    """Φορτώνει (μία φορά) την γραμματοσειρά αρχείου στο Qt και επιστρέφει το όνομα οικογένειας."""
    if path not in _font_ids:
        fid = QFontDatabase.addApplicationFont(path)
        _font_ids[path] = list(QFontDatabase.applicationFontFamilies(fid)) if fid >= 0 else []
    fams = _font_ids[path]
    return fams[0] if fams else None


def qfont_for(data: dict, px: int) -> QFont:
    """QFont με βάση τα data του στοιχείου: font_family, bold, italic."""
    font = QFont()
    fam = data.get("font_family")
    entry = None
    if fam:
        try:
            from pdf_tsopy.operations import font_match as fm
            entry, _ = fm.resolve_family(fam, bool(data.get("bold")), bool(data.get("italic")),
                                         str(data.get("text", "")))
        except Exception:
            entry = None
    if entry is not None:
        qf = _family_for_path(entry.path)
        if qf:
            font = QFont(qf)
    bold, italic = bool(data.get("bold")), bool(data.get("italic"))
    font.setBold(bold and (entry is None or not entry.bold))
    font.setItalic(italic and (entry is None or not entry.italic))
    font.setPixelSize(max(1, int(px)))
    return font


def apply_format(data: dict, **changes) -> dict:
    """Ενημερώνει τα data (fontsize, color, bold, italic, font_family) και ξαναϋπολογίζει το font_kwargs."""
    data.update(changes)
    try:
        from pdf_tsopy.operations import font_match as fm
        fam = data.get("font_family")
        if fam:
            entry, _ = fm.resolve_family(fam, bool(data.get("bold")), bool(data.get("italic")),
                                         str(data.get("text", "")))
            data["font_kwargs"] = fm.font_kwargs(entry)
    except Exception:
        pass
    return data


class TextFormatBar(QWidget):
    """Μικρή γραμμή εργαλείων μορφοποίησης κειμένου."""

    changed = pyqtSignal(dict)

    def __init__(self, data: dict, lang: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        tips = _TIPS.get(lang, _TIPS["el"])
        self._color = tuple(data.get("color") or (0, 0, 0))
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        self.family = QComboBox(self)
        self.family.setToolTip(tips["font"])
        self.family.setMaximumWidth(150)
        self.family.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        fams: list[str] = []
        try:
            from pdf_tsopy.operations import font_match as fm
            fams = fm.families(str(data.get("text", "")))
        except Exception:
            fams = []
        cur = data.get("font_family")
        if cur and cur not in fams:
            fams.insert(0, cur)
        self.family.addItem("—", None)
        for f in fams:
            self.family.addItem(f, f)
        idx = self.family.findData(cur) if cur else 0
        self.family.setCurrentIndex(max(0, idx))

        self.size = QDoubleSpinBox(self)
        self.size.setToolTip(tips["size"])
        self.size.setRange(4, 300)
        self.size.setDecimals(1)
        self.size.setValue(float(data.get("fontsize", 12)))
        self.size.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

        self.bold = self._toggle("B", tips["bold"], bool(data.get("bold")))
        self.italic = self._toggle("I", tips["italic"], bool(data.get("italic")))
        f = self.bold.font(); f.setBold(True); self.bold.setFont(f)
        f = self.italic.font(); f.setItalic(True); self.italic.setFont(f)

        self.color = QPushButton(self)
        self.color.setToolTip(tips["color"])
        self.color.setFixedWidth(30)
        self.color.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.color.setCursor(Qt.CursorShape.PointingHandCursor)
        self._paint_color()

        for w in (self.family, self.size, self.bold, self.italic, self.color):
            lay.addWidget(w)

        self.family.currentIndexChanged.connect(self._emit)
        self.size.valueChanged.connect(self._emit)
        self.bold.toggled.connect(self._emit)
        self.italic.toggled.connect(self._emit)
        self.color.clicked.connect(self._pick_color)

    def _toggle(self, label: str, tip: str, on: bool) -> QPushButton:
        b = QPushButton(label, self)
        b.setCheckable(True)
        b.setChecked(on)
        b.setToolTip(tip)
        b.setFixedWidth(28)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setStyleSheet("QPushButton:checked{background:#3A6B2F;border-radius:5px;}")
        return b

    def _paint_color(self) -> None:
        c = QColor.fromRgbF(*[max(0.0, min(1.0, float(v))) for v in self._color[:3]])
        self.color.setStyleSheet(f"QPushButton{{background:{c.name()};border:1px solid #8A94A6;"
                                 "border-radius:4px;min-height:16px;}")

    def _pick_color(self) -> None:
        cur = QColor.fromRgbF(*[max(0.0, min(1.0, float(v))) for v in self._color[:3]])
        c = QColorDialog.getColor(cur, None)
        if c.isValid():
            self._color = (c.redF(), c.greenF(), c.blueF())
            self._paint_color()
            self._emit()

    def values(self) -> dict:
        out = {"fontsize": float(self.size.value()), "color": tuple(self._color),
               "bold": self.bold.isChecked(), "italic": self.italic.isChecked()}
        fam = self.family.currentData()
        if fam:
            out["font_family"] = fam
        return out

    def _emit(self, *_a) -> None:
        self.changed.emit(self.values())
