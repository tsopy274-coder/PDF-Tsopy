# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Οθόνη εκκίνησης. Προδιαγραφή: docs/specs/ui_launch_screen.md"""
from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPixmap
from PyQt6.QtWidgets import QApplication, QWidget

W, H = 600, 338
_IMAGE = "tsopy-launch.png"


def _language() -> str:
    """Η γλώσσα που έχει διαλέξει ο χρήστης (ίδιο κλειδί με το i18n)."""
    try:
        from PyQt6.QtCore import QSettings

        lang = str(QSettings("PDF-Tsopy", "PDF-Tsopy").value("language", "el"))
    except Exception:
        return "el"
    return lang if lang in ("el", "en", "de", "fr", "it", "es") else "el"


def _image_name() -> str:
    lang = _language()
    return _IMAGE if lang == "el" else f"tsopy-launch_{lang}.png"


def _find_image() -> Path | None:
    roots = []
    if getattr(sys, "_MEIPASS", None):
        roots.append(Path(sys._MEIPASS))
    here = Path(__file__).resolve()
    roots += [here.parents[3], here.parents[2], Path.cwd()]
    for root in roots:
        for rel in ("assets/images", "images", "assets"):
            for name in (_image_name(), _IMAGE):
                p = root / rel / name
                if p.is_file():
                    return p
    return None


class LaunchScreen(QWidget):
    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.SplashScreen
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(W, H)
        self._percent = 0
        self._text = ""
        path = _find_image()
        self._pixmap = QPixmap(str(path)) if path else QPixmap()
        if not self._pixmap.isNull():
            self._pixmap = self._pixmap.scaled(
                W * 2, H * 2, Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation)
        self._center()

    def _center(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            self.move(geo.center().x() - W // 2, geo.center().y() - H // 2)

    def set_progress(self, percent: int, text: str = "") -> None:
        self._percent = max(0, min(100, int(percent)))
        self._text = text
        self.repaint()
        QApplication.processEvents()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self._pixmap.isNull():
            p.fillRect(0, 0, W, H, QColor("#0E1630"))
        else:
            p.drawPixmap(QRectF(0, 0, W, H), self._pixmap, QRectF(self._pixmap.rect()))
        # ζώνη κατάστασης
        p.fillRect(0, H - 46, W, 46, QColor(0, 0, 0, 150))
        f = QFont(self.font()); f.setPixelSize(12); p.setFont(f)
        p.setPen(QColor("#8BD96A"))
        p.drawText(QRectF(14, H - 44, W - 28, 20), Qt.AlignmentFlag.AlignVCenter, self._text)
        # μπάρα προόδου
        bar = QRectF(14, H - 18, W - 28, 6)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 50)); p.drawRoundedRect(bar, 3, 3)
        if self._percent:
            p.setBrush(QColor("#6BBF4E"))
            p.drawRoundedRect(QRectF(bar.x(), bar.y(), bar.width() * self._percent / 100, bar.height()), 3, 3)
        p.end()
