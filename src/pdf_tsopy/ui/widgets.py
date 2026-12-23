# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Στοιχεία του ribbon: RibbonButton και RibbonGroup.

Γράφτηκε από την προδιαγραφή docs/specs/ui_widgets.md.
"""
from __future__ import annotations

from PyQt6.QtCore import QEvent, QSize, Qt

from pdf_tsopy.ui import icons as _icons
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

_ICON_PX = 22
_TEXT = "#F0F0F0"
_TEXT_DISABLED = "#707070"
_BORDER = "#2E3747"
_HOVER = "#2B3444"
_PRESSED = "#374257"
_CHECKED = "#2F5E8E"
_GROUP_TITLE = "#8A94A6"


class RibbonButton(QPushButton):
    """Κουμπί με σύμβολο στην κορυφή και ετικέτα (μία ή δύο γραμμές) από κάτω."""

    def __init__(self, icon_text: str, label: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("ribbonButton")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        
        self._icon_name = _icons.name_for(icon_text, label) if _icons.has_icon(icon_text) else None
        self._icon_label = QLabel("" if self._icon_name else icon_text)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._text_label = QLabel(label)
        self._text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._text_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 5, 8, 4)
        layout.setSpacing(3)
        layout.addStretch(1)
        layout.addWidget(self._icon_label)
        layout.addWidget(self._text_label)
        layout.addStretch(1)
        if not label:
            self._text_label.hide()

        self._apply_label_colors()
        self.setStyleSheet(
            f"""
            QPushButton#ribbonButton {{
                background: transparent;
                border: 1px solid transparent;
                border-radius: 6px;
            }}
            QPushButton#ribbonButton:hover {{ background: {_HOVER}; border-color: #3B4658; }}
            QPushButton#ribbonButton:pressed {{ background: {_PRESSED}; }}
            QPushButton#ribbonButton:checked {{ background: {_CHECKED}; border-color: {_CHECKED}; }}
            """
        )

    def _apply_label_colors(self) -> None:
        color = _TEXT if self.isEnabled() else _TEXT_DISABLED
        if self._icon_name:
            self._icon_label.setPixmap(
                _icons.icon_pixmap(self._icon_name, _ICON_PX, disabled=not self.isEnabled()))
        self._icon_label.setStyleSheet(
            f"font-size: 18px; color: {color}; background: transparent; border: none;"
        )
        self._text_label.setStyleSheet(
            f"font-size: 11px; color: {color}; background: transparent; border: none;"
        )

    def changeEvent(self, event) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange:
            self._apply_label_colors()

    def sizeHint(self) -> QSize:  # noqa: N802
        # Το QPushButton χωρίς δικό του κείμενο δεν «βλέπει» το layout· παίρνουμε το μέγεθος από αυτό.
        hint = self.layout().sizeHint()
        return QSize(max(hint.width(), 64), max(hint.height(), 62))

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    def nextCheckState(self) -> None:  # noqa: N802 (όνομα Qt)
        # Το πάτημα δεν αλλάζει την κατάσταση «ενεργό»: την ορίζει μόνο ο κώδικας με setChecked().
        pass

    def setToolTip(self, text: str) -> None:  # noqa: N802
        super().setToolTip(text)
        self._icon_label.setToolTip(text)
        self._text_label.setToolTip(text)


class RibbonGroup(QWidget):
    """Ομάδα του ribbon: σειρά από widgets, από κάτω ο τίτλος της ομάδας."""

    def __init__(self, title: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("ribbonGroup")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            f"QWidget#ribbonGroup {{ background: transparent; border: none; border-right: 1px solid {_BORDER}; }}"
        )

        self._row = QHBoxLayout()
        self._row.setContentsMargins(0, 0, 0, 0)
        self._row.setSpacing(6)

        self._title = QLabel(title)
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title.setStyleSheet(
            f"color: {_GROUP_TITLE}; font-size: 10px; background: transparent; border: none;"
        )

        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 5, 10, 3)
        outer.setSpacing(3)
        outer.addLayout(self._row, 1)
        outer.addWidget(self._title)

    def add(self, *widgets: QWidget) -> None:
        for w in widgets:
            self._row.addWidget(w)
