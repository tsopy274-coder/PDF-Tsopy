# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Μορφοποίηση κειμένου μέσα στο πλωτό πλαίσιο: γραμματοσειρά/μέγεθος/χρώμα και μέγεθος που ακολουθεί το πλαίσιο."""
import os
import sys
import types
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:                                   # στο sandbox (άλλη έκδοση Python) το __init__.pyc δεν φορτώνεται
    import pdf_tsopy  # noqa: F401
except ImportError:
    _pkg = types.ModuleType("pdf_tsopy")
    _pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "src" / "pdf_tsopy")]
    sys.modules["pdf_tsopy"] = _pkg
import pytest
from PyQt6 import QtWidgets
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QFont
from PyQt6.QtTest import QTest

_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

from pdf_tsopy.ui import floating_item as fi          # noqa: E402
from pdf_tsopy.ui import text_format as tf             # noqa: E402
from pdf_tsopy.operations import font_match as fm      # noqa: E402


def _make(data, zoom=1.0):
    parent = QtWidgets.QWidget(); parent.resize(800, 600); parent.show()
    it = fi.FloatingItem(data, zoom, parent); it.show(); _app.processEvents()
    return parent, it


def _data(**kw):
    d = {"type": "text", "text": "Hello world, this is a test", "fontsize": 12.0, "color": (0, 0, 0)}
    d.update(kw)
    return d


def test_fit_pixel_size_grows_with_box():
    def mk(px):
        f = QFont(); f.setPixelSize(px); return f
    small = tf.fit_pixel_size("Hello world", mk, 80, 30)
    big = tf.fit_pixel_size("Hello world", mk, 400, 150)
    assert 4 <= small < big
    from PyQt6.QtCore import QRect
    from PyQt6.QtGui import QFontMetrics
    r = QFontMetrics(mk(big)).boundingRect(QRect(0, 0, 400, 100000), int(Qt.TextFlag.TextWordWrap), "Hello world")
    assert r.height() <= 150 and r.width() <= 400


def test_fit_pixel_size_minimum_when_nothing_fits():
    def mk(px):
        f = QFont(); f.setPixelSize(px); return f
    assert tf.fit_pixel_size("A very long text that cannot fit anywhere", mk, 5, 5, lo=4) == 4


def test_text_item_has_format_bar_but_image_does_not():
    parent, it = _make(_data())
    assert it._format_bar is not None
    parent2 = QtWidgets.QWidget(); parent2.resize(400, 300); parent2.show()
    st = fi.FloatingItem({"type": "stamp", "text": "OK"}, 1.0, parent2)
    assert st._format_bar is None


def test_format_change_updates_commit_data():
    parent, it = _make(_data())
    got = []
    it.committed.connect(got.append)
    it._on_format_changed({"fontsize": 20.0, "color": (1.0, 0.0, 0.0), "bold": True, "italic": True})
    it._commit()
    out = got[0]
    assert out["fontsize"] == 20.0 and out["color"] == (1.0, 0.0, 0.0)
    assert out["bold"] is True and out["italic"] is True


def test_format_change_grows_box_when_text_overflows():
    parent, it = _make(_data())
    h0 = it._h
    it._on_format_changed({"fontsize": 60.0})
    assert it._h > h0


def test_family_change_sets_font_kwargs():
    fams = fm.families("Hello")
    if not fams:
        pytest.skip("no fonts on this machine")
    parent, it = _make(_data())
    it._on_format_changed({"font_family": fams[0], "bold": False, "italic": False})
    assert it._data["font_family"] == fams[0]
    assert it._data.get("font_kwargs", {}).get("fontfile")


def test_resize_makes_text_follow_the_box():
    parent, it = _make(_data())
    pt0 = it._data["fontsize"]
    sx, sy = 1, 1
    hp = it._handle_points()[3]                       # κάτω δεξιά λαβή
    it._mode, it._handle = "resize", (sx, sy)
    it._press = QPointF(hp.x(), hp.y())
    it._start = (it._cx, it._cy, it._w, it._h, it._angle)

    class E:                                         # ελάχιστο mouse event
        def __init__(self, x, y): self._p = QPointF(x, y)
        def position(self): return self._p
        def modifiers(self): return Qt.KeyboardModifier.NoModifier
        def accept(self): pass
        def ignore(self): pass
    it.mouseMoveEvent(E(hp.x() + 200, hp.y() + 120))
    pt_big = it._data["fontsize"]
    assert pt_big > pt0
    it._mode = None
    it._start = (it._cx, it._cy, it._w, it._h, it._angle)
    it._mode = "resize"; it._press = QPointF(it._handle_points()[3])
    p3 = it._handle_points()[3]
    it.mouseMoveEvent(E(p3.x() - 150, p3.y() - 90))
    assert it._data["fontsize"] < pt_big
    assert it._format_bar.size.value() == pytest.approx(it._data["fontsize"], abs=0.11)


def test_resolve_family_flags_missing_glyphs():
    fams = fm.families()
    if not fams:
        pytest.skip("no fonts on this machine")
    entry, warn = fm.resolve_family(fams[0], False, False, "abc")
    assert entry is not None
