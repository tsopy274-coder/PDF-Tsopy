# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6 import QtWidgets
from pdf_tsopy.ui import icons
from pdf_tsopy.ui.legacy_buttons import restyle_legacy_buttons

_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
TEXTS = ["✎\nΕπεξεργασία\nκειμένου", "T\nΠροσθήκη\nκειμένου", "🖼️\nΠροσθήκη\nεικόνας", "💧\nΥδατογράφημα", "🗜️\nΣυμπίεση",
         "🔍\nΚάντε το\nαναζητήσιμο", "✍️\nΥπογραφή\n/ Σφραγίδα", "🔀\nΣύγκριση PDF", "✏️\nΔιόρθωση\nκειμένου",
         "🔍\nOCR — Αναζήτησιμο", "🔗\nΣύνδεσμος", "📝\nΦόρμα ▾", "▮\nΑπαλοιφή", "🗑\nΔιαγραφή\nτελευταίας"]


def _host():
    w = QtWidgets.QWidget(); lay = QtWidgets.QHBoxLayout(w)
    for t in TEXTS:
        b = QtWidgets.QToolButton(); b.setText(t); b.setFixedSize(60, 50); lay.addWidget(b)
    return w


def test_all_new_icons_exist():
    for n in ("edit_text", "watermark", "compress", "searchable", "signature", "link", "form", "redact", "delete_last"):
        assert icons.icon_pixmap(n, 22) is not None


def test_restyle_converts_every_button():
    w = _host()
    assert restyle_legacy_buttons(w) == len(TEXTS)
    for b in w.findChildren(QtWidgets.QToolButton):
        assert not b.icon().isNull() and "\n" not in b.text().split("\n")[0][:1] and b.text()[0].isalpha() or b.text()[0] in "/Ο"
        fm = b.fontMetrics()
        assert b.width() >= max(fm.horizontalAdvance(l) for l in b.text().split("\n")) + 20     # δεν κόβεται
    assert restyle_legacy_buttons(w) == 0                                                      # ιδεμπόταντ


def test_ocr_button_gets_ocr_icon_and_unknown_untouched():
    w = QtWidgets.QWidget(); lay = QtWidgets.QHBoxLayout(w)
    a = QtWidgets.QToolButton(); a.setText("🔍\nOCR — Αναζήτησιμο"); b = QtWidgets.QToolButton(); b.setText("Χωρίς σύμβολο")
    lay.addWidget(a); lay.addWidget(b)
    assert restyle_legacy_buttons(w) == 1 and b.text() == "Χωρίς σύμβολο" and a.text() == "OCR — Αναζήτησιμο"


def test_push_buttons_are_restyled_and_keep_signals():
    w = QtWidgets.QWidget(); lay = QtWidgets.QHBoxLayout(w); hits = []
    b = QtWidgets.QPushButton("💧\nΥδατογράφημα"); b.setFixedSize(60, 50); b.clicked.connect(lambda: hits.append(1)); lay.addWidget(b)
    assert restyle_legacy_buttons(w) == 1
    assert b.text() == "" and [l.text() for l in b.findChildren(QtWidgets.QLabel)][1] == "Υδατογράφημα"
    fm = b.fontMetrics(); assert b.width() >= fm.horizontalAdvance("Υδατογράφημα") + 16
    b.click(); assert hits == [1]
    b.setEnabled(False); b.setEnabled(True)               # δεν σκάει
    assert restyle_legacy_buttons(w) == 0


def test_spacing_between_buttons_increased():
    w = _host()
    w.layout().setSpacing(2)
    restyle_legacy_buttons(w)
    assert w.layout().spacing() >= 14
