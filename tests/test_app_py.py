# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util
import os
import sys
import types
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtGui import QPalette
from PyQt6.QtWidgets import QApplication, QWidget

qapp = QApplication.instance() or QApplication([])
ROOT = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


class _FakeWindow(QWidget):
    shown = False
    def show(self):
        _FakeWindow.shown = True
        super().show()


def _load():
    fake = {k: types.ModuleType(k) for k in ("pdf_tsopy", "pdf_tsopy.ui", "pdf_tsopy.ui.main_window")}
    fake["pdf_tsopy.ui.main_window"].MainWindow = _FakeWindow
    tspec = importlib.util.spec_from_file_location("pdf_tsopy.theme", ROOT / "theme.py")
    tm = importlib.util.module_from_spec(tspec); tspec.loader.exec_module(tm)
    fake["pdf_tsopy"].theme = tm; fake["pdf_tsopy.theme"] = tm
    saved = {k: sys.modules.get(k) for k in fake}; sys.modules.update(fake)
    spec = importlib.util.spec_from_file_location("app_t", ROOT / "app.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m, saved


def test_create_app_sets_theme_and_keeps_window():
    m, saved = _load()
    try:
        out = m.create_app(qapp)
        assert out is qapp and isinstance(qapp._main_window, _FakeWindow) and _FakeWindow.shown
        assert qapp.palette().color(QPalette.ColorRole.Window).name().upper() == m._theme.color("#2D2D2D").upper()
        assert "QPushButton" in qapp.styleSheet() and m.ACCENT == "#6BBF4E"
    finally:
        for k, v in saved.items():
            sys.modules.pop(k, None)
            if v is not None:
                sys.modules[k] = v
