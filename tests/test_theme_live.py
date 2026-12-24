# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QApplication, QLabel, QWidget

app = QApplication.instance() or QApplication([])
ROOT = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


def test_live_switch(tmp_path):
    from PyQt6.QtWidgets import QWidget as W, QApplication as A
    keep = (W.setStyleSheet, A.setStyleSheet)
    sp = importlib.util.spec_from_file_location("theme_t", ROOT / "theme.py")
    th = importlib.util.module_from_spec(sp); sp.loader.exec_module(th)
    # Ποτέ τα πραγματικά QSettings του χρήστη: μόνο αρχείο ini μέσα στον προσωρινό φάκελο.
    th.QSettings = lambda *a: QSettings(str(tmp_path / "theme_test.ini"), QSettings.Format.IniFormat)
    try:
        th.install("classic")
        w = QWidget(); lab = QLabel("x", w)
        w.setStyleSheet("background:#1F2733;")
        lab.setStyleSheet("QLabel { color:#6BBF4E; }")
        assert "#1F2733" in w.styleSheet().upper()
        assert th.apply_live("purple") is True
        assert "#1A1230" in w.styleSheet().upper() and "#2DD4BF" in lab.styleSheet().upper()
        assert th.current() == "purple"
        th.apply_live("forest")
        assert "#14231C" in w.styleSheet().upper() and "#1A1230" not in w.styleSheet().upper()
        th.apply_live("classic")                     # επιστροφή στα αρχικά
        assert "#1F2733" in w.styleSheet().upper() and "#6BBF4E" in lab.styleSheet().upper()
        assert th.apply_live("nope") is False
    finally:
        W.setStyleSheet, A.setStyleSheet = keep
