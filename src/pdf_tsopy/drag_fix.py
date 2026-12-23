# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
drag_fix.py — Διορθώνει το «φάντασμα» που μένει στα μικρογραφήματα όταν αλλάζεις σειρά σελίδων (1.6.8)
=======================================================================================================
Πριν: το dropEvent άλλαζε τη σειρά και ξαναέφτιαχνε ΟΛΑ τα μικρογραφήματα μέσα στο ίδιο το «άφημα»,
ενώ το σχέδιο της μεταφοράς ήταν ακόμα στην οθόνη (και ήταν υπό διαγραφή η λίστα που το ξεκίνησε).
Τώρα: η αλλαγή γίνεται αμέσως ΜΕΤΑ το άφημα (QTimer.singleShot(0)), οπότε το σχέδιο εξαφανίζεται πρώτα.
"""
from __future__ import annotations

from PyQt6.QtCore import QTimer


def install() -> None:
    from pdf_tsopy.ui import thumbnail_panel as tp
    cls = tp.ThumbnailPanel
    if getattr(cls, "_drag_fix_installed", False):
        return
    for name in ("_apply_move", "_on_pdf_insert"):
        orig = getattr(cls, name, None)
        if orig is None:
            continue

        def _deferred(self, *args, _orig=orig, **kwargs):
            QTimer.singleShot(0, lambda: _orig(self, *args, **kwargs))

        setattr(cls, name, _deferred)
    cls._drag_fix_installed = True


install()
