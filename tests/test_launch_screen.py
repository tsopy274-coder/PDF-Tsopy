# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("sp", ROOT / "src/pdf_tsopy/ui/launch_screen.py")
sp = importlib.util.module_from_spec(spec); spec.loader.exec_module(sp)


def test_image_found_and_size():
    s = sp.LaunchScreen()
    assert (s.width(), s.height()) == (600, 338)
    assert not s._pixmap.isNull()


def test_progress_clamped_and_paint():
    s = sp.LaunchScreen(); s.show()
    s.set_progress(150, "x"); assert s._percent == 100
    s.set_progress(-5, "y"); assert s._percent == 0
    s.set_progress(55, "Φόρτωση"); img = s.grab().toImage(); assert img.width() == 600
    s.hide(); s.close(); s.deleteLater()


def test_image_follows_language(monkeypatch):
    for lang, name in (("el", "tsopy-launch.png"), ("en", "tsopy-launch_en.png"),
                       ("de", "tsopy-launch_de.png"), ("fr", "tsopy-launch_fr.png"), ("xx", "tsopy-launch.png")):
        monkeypatch.setattr(sp, "_language", lambda l=lang: l if l in ("el", "en", "de", "fr") else "el")
        assert sp._find_image().name == name
