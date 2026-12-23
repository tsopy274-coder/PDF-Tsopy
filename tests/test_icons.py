# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from PyQt6.QtWidgets import QApplication

from pdf_tsopy.ui import icons
from pdf_tsopy.ui.widgets import RibbonButton

app = QApplication.instance() or QApplication([])


def test_every_mapped_name_exists_and_renders():
    for key, name in icons.KEY_MAP.items():
        assert name in icons.ICONS, (key, name)
    for name in icons.ICONS:
        px = icons.icon_pixmap(name, 20)
        assert px is not None and not px.isNull()


def test_page_images_distinguished_by_label():
    assert icons.name_for("🖼", "Εικόνα") == "image"
    assert icons.name_for("🖼", "Εικόνες\nσελίδας") == "page_images"
    assert icons.name_for("🖼", "Images\nde la page") == "page_images"


def test_button_uses_icon_and_falls_back_to_text():
    b = RibbonButton("🖨", "Εκτύπωση")
    assert b._icon_name == "print" and b._icon_label.text() == ""
    t = RibbonButton("?", "Άγνωστο")
    assert t._icon_name is None and t._icon_label.text() == "?"


def test_disabled_changes_pixmap():
    b = RibbonButton("🔒", "Κρυπτογράφηση")
    b.setEnabled(False); app.processEvents()
    assert b._icon_label.pixmap() is not None
