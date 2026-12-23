# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
"""ui/page_number_dialog.py — Παράθυρο ρυθμίσεων αρίθμησης σελίδων."""
from PyQt6.QtWidgets import (QDialog, QFormLayout, QComboBox, QSpinBox,
                             QCheckBox, QDialogButtonBox, QVBoxLayout)
from pdf_tsopy.i18n import tr_fb
from pdf_tsopy.operations.page_numbers import POSITIONS, FORMATS

_FB = {
    "Numéroter les pages": {"el": "Αρίθμηση σελίδων", "en": "Number pages", "de": "Seiten nummerieren"},
    "Position :": {"el": "Θέση:", "en": "Position:", "de": "Position:"},
    "Format :": {"el": "Μορφή:", "en": "Format:", "de": "Format:"},
    "Premier numéro :": {"el": "Αρχικός αριθμός:", "en": "First number:", "de": "Erste Nummer:"},
    "Taille :": {"el": "Μέγεθος:", "en": "Size:", "de": "Größe:"},
    "Ne pas numéroter la première page": {
        "el": "Χωρίς αριθμό στην πρώτη σελίδα", "en": "Skip the first page",
        "de": "Erste Seite nicht nummerieren"},
    "bottom_center": {"el": "Κάτω στη μέση", "en": "Bottom center", "de": "Unten Mitte"},
    "bottom_right": {"el": "Κάτω δεξιά", "en": "Bottom right", "de": "Unten rechts"},
    "bottom_left": {"el": "Κάτω αριστερά", "en": "Bottom left", "de": "Unten links"},
    "top_center": {"el": "Πάνω στη μέση", "en": "Top center", "de": "Oben Mitte"},
    "top_right": {"el": "Πάνω δεξιά", "en": "Top right", "de": "Oben rechts"},
    "top_left": {"el": "Πάνω αριστερά", "en": "Top left", "de": "Oben links"},
}


def _t(k):
    return tr_fb("PageNumberDialog", k, _FB)


class PageNumberDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_t("Numéroter les pages"))
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self._pos = QComboBox()
        for p in POSITIONS:
            self._pos.addItem(_t(p), p)
        self._fmt = QComboBox()
        for f in FORMATS:
            self._fmt.addItem(f.replace("{n}", "5").replace("{total}", "12"), f)
        self._start = QSpinBox(); self._start.setRange(-999, 99999); self._start.setValue(1)
        self._size = QSpinBox(); self._size.setRange(6, 48); self._size.setValue(10)
        self._skip = QCheckBox(_t("Ne pas numéroter la première page"))
        form.addRow(_t("Position :"), self._pos)
        form.addRow(_t("Format :"), self._fmt)
        form.addRow(_t("Premier numéro :"), self._start)
        form.addRow(_t("Taille :"), self._size)
        lay.addLayout(form)
        lay.addWidget(self._skip)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                              QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def get_result(self):
        return {"position": self._pos.currentData(), "fmt": self._fmt.currentData(),
                "start": self._start.value(), "size": self._size.value(),
                "skip_first": self._skip.isChecked()}
