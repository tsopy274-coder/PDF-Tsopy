# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Δεξί κλικ στο κείμενο της σελίδας: αντιγραφή και σχόλια."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import pymupdf
from PyQt6.QtCore import QPoint, QRect
from PyQt6.QtGui import QContextMenuEvent, QPixmap
from PyQt6.QtWidgets import QApplication, QMenu

from pdf_tsopy.ui import viewer as V

app = QApplication.instance() or QApplication([])


def _label(zoom=1.0):
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 100), "Hello world from Tsopy", fontsize=14)
    page.insert_text((72, 130), "second line here", fontsize=14)
    lab = V._PageLabel(page, zoom, QPixmap(10, 10), None, 0)
    lab._doc = doc
    return lab


def _event(lab, x, y):
    return QContextMenuEvent(QContextMenuEvent.Reason.Mouse, QPoint(x, y), lab.mapToGlobal(QPoint(x, y)))


def _choose(monkeypatch, index):
    monkeypatch.setattr(QMenu, "exec", lambda self, *a, **k: [a for a in self.actions() if not a.isSeparator()][index])


def test_word_under_cursor_is_copied(monkeypatch):
    lab = _label()
    _choose(monkeypatch, 0)  # Αντιγραφή
    lab.contextMenuEvent(_event(lab, 85, 95))
    assert QApplication.clipboard().text() == "Hello"


def test_selection_copied_in_reading_order(monkeypatch):
    lab = _label()
    lab._sel_rect = QRect(60, 85, 300, 60)   # καλύπτει και τις δύο γραμμές
    _choose(monkeypatch, 0)
    lab.contextMenuEvent(_event(lab, 85, 95))
    assert QApplication.clipboard().text() == "Hello world from Tsopy\nsecond line here"


def test_highlight_emits_signal(monkeypatch):
    lab = _label()
    got = []
    lab.text_action.connect(lambda p, q, k: got.append((p, len(q), k)))
    _choose(monkeypatch, 1)  # Επισήμανση
    lab.contextMenuEvent(_event(lab, 85, 95))
    assert got == [(0, 1, "highlight")]


def test_no_text_falls_back_to_image_menu(monkeypatch):
    lab = _label()
    called = []
    monkeypatch.setattr(lab, "_image_context_menu", lambda e: called.append(True))
    lab.contextMenuEvent(_event(lab, 400, 600))   # κενό σημείο
    assert called


def test_erase_and_blackout_emit(monkeypatch):
    lab = _label()
    got = []
    lab.text_action.connect(lambda p, q, k: got.append(k))
    _choose(monkeypatch, 4)   # Απαλοιφή
    lab.contextMenuEvent(_event(lab, 85, 95))
    _choose(monkeypatch, 5)   # Μαύρισμα
    lab.contextMenuEvent(_event(lab, 85, 95))
    assert got == ["erase", "blackout"]
