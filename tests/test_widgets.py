# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Δοκιμές για ui/widgets.py (τρέχουν χωρίς οθόνη: QT_QPA_PLATFORM=offscreen)."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest, QSignalSpy
from PyQt6.QtWidgets import QApplication, QComboBox, QHBoxLayout, QWidget

from pdf_tsopy.ui.widgets import RibbonButton, RibbonGroup

app = QApplication.instance() or QApplication([])


def test_click_emits_and_does_not_toggle():
    b = RibbonButton("🔒", "Chiffrer")
    b.show()
    spy = QSignalSpy(b.clicked)
    QTest.mouseClick(b, Qt.MouseButton.LeftButton)
    assert len(spy) == 1
    assert b.isChecked() is False


def test_set_checked_programmatic():
    b = RibbonButton("✏", "Crayon")
    b.setChecked(True)
    assert b.isChecked() is True
    b.setChecked(False)
    assert b.isChecked() is False


def test_fixed_width_enabled_tooltip():
    b = RibbonButton("−", "")
    b.setFixedWidth(30)
    assert b.width() == 30 or b.minimumWidth() == 30 == b.maximumWidth()
    b.setEnabled(False)
    assert not b.isEnabled()
    b.setToolTip("tip")
    assert b.toolTip() == "tip"
    assert b._text_label.isHidden()


def test_two_line_label_kept():
    b = RibbonButton("W", "Power\nPoint")
    assert b._text_label.text() == "Power\nPoint"


def test_group_add_order_and_layout():
    b1, b2 = RibbonButton("a", "A"), RibbonButton("b", "B")
    combo = QComboBox()
    g = RibbonGroup("Zoom")
    g.add(b1, combo, b2)
    host = QWidget()
    lay = QHBoxLayout(host)
    lay.addWidget(g)
    host.show()
    items = [g._row.itemAt(i).widget() for i in range(g._row.count())]
    assert items == [b1, combo, b2]
    assert g._title.text() == "Zoom"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK", name)


def test_no_stray_top_level_window():
    """Η ετικέτα δεν πρέπει να εμφανιστεί ως ξεχωριστό παράθυρο κατά τη δημιουργία (π.χ. στην αλλαγή γλώσσας)."""
    b = RibbonButton("T", "Κείμενο")
    app.processEvents()
    assert not b._text_label.isVisible() or not b._text_label.isWindow()
    assert not b._icon_label.isWindow() or not b._icon_label.isVisible()
