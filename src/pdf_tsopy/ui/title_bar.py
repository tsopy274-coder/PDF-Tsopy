# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Μπάρα τίτλου με καρτέλες εγγράφων. Προδιαγραφή: docs/specs/ui_title_bar.md"""
from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMenu, QPushButton, QToolButton, QWidget

from pdf_tsopy.i18n import get_language

BAR_H = 32
_BG = "#19202B"
_TAB = "#252D3B"
_TAB_ACTIVE = "#2F3B50"
_TEXT = "#E6EAF0"
_TEXT_DIM = "#8A94A6"
_HOVER = "#33415A"
_MAX_TAB_W = 200

_TIPS = {
    "el": {"undo": "Αναίρεση (Ctrl+Z)", "new": "Άνοιγμα PDF", "lang": "Αλλαγή γλώσσας", "min": "Ελαχιστοποίηση", "max": "Μεγιστοποίηση",
           "restore": "Επαναφορά", "close": "Κλείσιμο", "tabclose": "Κλείσιμο καρτέλας"},
    "en": {"undo": "Undo (Ctrl+Z)", "new": "Open PDF", "lang": "Change language", "min": "Minimize", "max": "Maximize",
           "restore": "Restore", "close": "Close", "tabclose": "Close tab"},
    "fr": {"undo": "Annuler (Ctrl+Z)", "new": "Ouvrir un PDF", "lang": "Changer de langue", "min": "Réduire", "max": "Agrandir",
           "restore": "Restaurer", "close": "Fermer", "tabclose": "Fermer l'onglet"},
    "de": {"undo": "Rückgängig (Strg+Z)", "new": "PDF öffnen", "lang": "Sprache wechseln", "min": "Minimieren", "max": "Maximieren",
           "restore": "Wiederherstellen", "close": "Schließen", "tabclose": "Tab schließen"},
    "it": {
        'undo': "Annulla (Ctrl+Z)",
        'new': "Apri PDF",
        'lang': "Cambia lingua",
        'min': "Riduci a icona",
        'max': "Ingrandisci",
        'restore': "Ripristina",
        'close': "Chiudi",
        'tabclose': "Chiudi scheda",
    },
    "es": {
        'undo': "Deshacer (Ctrl+Z)",
        'new': "Abrir PDF",
        'lang': "Cambiar idioma",
        'min': "Minimizar",
        'max': "Maximizar",
        'restore': "Restaurar",
        'close': "Cerrar",
        'tabclose': "Cerrar pestaña",
    },
}


LANGUAGES = (("el", "Ελληνικά"), ("en", "English"), ("de", "Deutsch"), ("fr", "Français"),
             ("it", "Italiano"), ("es", "Español"))
_MENU_STYLE = (
    "QMenu { background: #1F2733; color: #F0F0F0; border: 1px solid #3A3A3A; padding: 4px 0; }"
    "QMenu::item { padding: 7px 26px 7px 12px; background: transparent; }"
    "QMenu::item:selected { background: #3A5A8C; color: #FFFFFF; }")


def _tip(key: str) -> str:
    return _TIPS.get(get_language(), _TIPS["en"])[key]


def _find_asset(rel: str) -> Path | None:
    roots = []
    if getattr(sys, "_MEIPASS", None):
        roots.append(Path(sys._MEIPASS))
    here = Path(__file__).resolve()
    roots += [here.parents[3], here.parents[2], Path.cwd()]
    for r in roots:
        p = r / rel
        if p.is_file():
            return p
    return None


class _WinButton(QToolButton):
    """Κουμπί παραθύρου με ζωγραφισμένο σύμβολο: min | max | restore | close."""

    def __init__(self, kind: str, danger: bool = False):
        super().__init__()
        self.kind = kind
        self._danger = danger
        self.setFixedSize(44, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_kind(self, kind: str) -> None:
        self.kind = kind
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        hover = self.underMouse()
        fill = QColor("#C0392B" if self._danger else _HOVER) if hover else QColor(0, 0, 0, 0)
        border = fill if hover else QColor("#44516A")
        p.setPen(QPen(border, 1))
        p.setBrush(fill)
        p.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 4, 4)
        p.setPen(QPen(QColor("#FFFFFF" if hover else _TEXT), 1.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        cx, cy = self.width() / 2, self.height() / 2
        if self.kind == "min":
            p.drawLine(int(cx - 5), int(cy + 3), int(cx + 5), int(cy + 3))
        elif self.kind == "max":
            p.drawRect(int(cx - 5), int(cy - 4), 10, 8)
        elif self.kind == "restore":
            p.drawRect(int(cx - 5), int(cy - 2), 7, 6)
            p.drawLine(int(cx - 2), int(cy - 4), int(cx + 5), int(cy - 4))
            p.drawLine(int(cx + 5), int(cy - 4), int(cx + 5), int(cy + 2))
        else:  # close
            p.drawLine(int(cx - 4), int(cy - 4), int(cx + 4), int(cy + 4))
            p.drawLine(int(cx - 4), int(cy + 4), int(cx + 4), int(cy - 4))
        p.end()

    def enterEvent(self, e) -> None:  # noqa: N802
        self.update(); super().enterEvent(e)

    def leaveEvent(self, e) -> None:  # noqa: N802
        self.update(); super().leaveEvent(e)


class _Tab(QFrame):
    clicked = pyqtSignal(object)
    close_clicked = pyqtSignal(object)

    def __init__(self, title: str):
        super().__init__()
        self.setObjectName("docTab")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._full = title
        self._label = QLabel()
        self._label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._close = QToolButton()
        self._close.setText("✕")
        self._close.setCursor(Qt.CursorShape.ArrowCursor)
        self._close.setAutoRaise(True)
        self._close.clicked.connect(lambda: self.close_clicked.emit(self))
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 4, 0)
        lay.setSpacing(4)
        lay.addWidget(self._label, 1)
        lay.addWidget(self._close)
        self.setFixedHeight(BAR_H - 6)
        self.set_title(title)
        self.set_active(False)

    def set_title(self, title: str) -> None:
        self._full = title
        self._label.setText(title)
        want = self._label.sizeHint().width() + 54          # κείμενο + περιθώρια + κουμπί ✕
        width = min(_MAX_TAB_W, max(110, want))
        room = width - 54
        if self._label.sizeHint().width() > room:
            self._label.setText(self._label.fontMetrics().elidedText(title, Qt.TextElideMode.ElideMiddle, room))
        self.setToolTip(title)
        self.setFixedWidth(width)

    def set_active(self, active: bool) -> None:
        bg = _TAB_ACTIVE if active else _TAB
        fg = _TEXT if active else _TEXT_DIM
        self.setStyleSheet(
            f"QFrame#docTab {{ background: {bg}; border-radius: 6px; border: none; }}"
            f"QFrame#docTab QLabel {{ color: {fg}; background: transparent; border: none; }}"
            f"QFrame#docTab QToolButton {{ color: {fg}; background: transparent; border: none; border-radius: 4px; padding: 2px 5px; }}"
            f"QFrame#docTab QToolButton:hover {{ background: {_HOVER}; color: #FFFFFF; }}")

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.MiddleButton:
            self.close_clicked.emit(self)
        elif event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self)


class TitleBar(QWidget):
    minimize_requested = pyqtSignal()
    maximize_requested = pyqtSignal()
    close_requested = pyqtSignal()
    new_tab_requested = pyqtSignal()
    tab_close_requested = pyqtSignal(int)
    tab_changed = pyqtSignal(int)
    undo_requested = pyqtSignal()
    language_requested = pyqtSignal(str)   # κωδικός γλώσσας που διάλεξε ο χρήστης: el | en | de | fr

    def __init__(self, window: QWidget | None = None):
        super().__init__(window)
        self._window = window
        self._tabs: list[_Tab] = []
        self._current = -1
        self._maximized = False
        self.setFixedHeight(BAR_H)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"TitleBar {{ background: {_BG}; }}")

        # λογότυπο
        self._logo = QLabel()
        logo = _find_asset("assets/logo/PDF-by-tsopy.png")
        if logo:
            from PyQt6.QtGui import QPixmap
            self._logo.setPixmap(QPixmap(str(logo)).scaled(
                20, 20, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        self._brand = QLabel("By Tsopy")
        self._brand.setStyleSheet(f"color: {_TEXT_DIM}; font-weight: bold; background: transparent;")
        self._logo.setStyleSheet("background: transparent;")
        brand = QFrame()
        brand.setStyleSheet("QFrame { background: transparent; }")
        bl = QHBoxLayout(brand)
        bl.setContentsMargins(10, 0, 10, 0)
        bl.setSpacing(6)
        bl.addWidget(self._logo)
        bl.addWidget(self._brand)

        self._tab_row = QHBoxLayout()
        self._tab_row.setContentsMargins(0, 0, 0, 0)
        self._tab_row.setSpacing(4)

        self._btn_new = QToolButton()
        self._btn_new.setText("+")
        self._btn_new.setFixedSize(26, 24)
        self._btn_new.setStyleSheet(
            f"QToolButton {{ color: {_TEXT}; background: transparent; border: none; border-radius: 5px; font-size: 16px; }}"
            f"QToolButton:hover {{ background: {_HOVER}; }}")
        self._btn_new.clicked.connect(self.new_tab_requested)

        self._btn_undo = QToolButton()
        self._btn_undo.setText("↶")
        self._btn_undo.setFixedSize(30, 24)
        self._btn_undo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_undo.setStyleSheet(
            f"QToolButton {{ color: {_TEXT}; background: transparent; border: none; border-radius: 5px; font-size: 17px; }}"
            f"QToolButton:hover {{ background: {_HOVER}; }}"
            f"QToolButton:disabled {{ color: #4A5366; }}")
        self._btn_undo.setEnabled(False)
        self._btn_undo.clicked.connect(self.undo_requested)

        self._btn_lang = QPushButton()
        self._btn_lang.setFlat(True)
        self._btn_lang.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_lang.setStyleSheet(
            f"QPushButton {{ color: {_TEXT}; background: transparent; border: none; border-radius: 5px; padding: 3px 8px; }}"
            f"QPushButton:hover {{ background: {_HOVER}; }}")
        self._btn_lang.clicked.connect(self._show_language_menu)

        self._btn_min = _WinButton("min")
        self._btn_max = _WinButton("max")
        self._btn_close = _WinButton("close", danger=True)
        self._btn_min.clicked.connect(self.minimize_requested)
        self._btn_max.clicked.connect(self.maximize_requested)
        self._btn_close.clicked.connect(self.close_requested)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 6, 0)
        lay.setSpacing(4)
        lay.addWidget(brand)
        lay.addLayout(self._tab_row)
        lay.addWidget(self._btn_new)
        lay.addStretch(1)
        lay.addWidget(self._btn_undo)
        lay.addWidget(self._btn_lang)
        lay.addSpacing(8)
        lay.addWidget(self._btn_min)
        lay.addWidget(self._btn_max)
        lay.addWidget(self._btn_close)
        self.retranslate()

    # ── κατασκευή ───────────────────────────────────────────────────────────
    # ── δημόσιο API ─────────────────────────────────────────────────────────
    def tab_count(self) -> int:
        return len(self._tabs)

    def current_index(self) -> int:
        return self._current

    def tab_title(self, idx: int) -> str:
        return self._tabs[idx]._full

    def add_tab(self, title: str) -> int:
        tab = _Tab(title)
        tab.clicked.connect(self._on_tab_clicked)
        tab.close_clicked.connect(self._on_tab_close)
        self._tabs.append(tab)
        self._tab_row.addWidget(tab)
        self._select(len(self._tabs) - 1)
        return len(self._tabs) - 1

    def remove_tab(self, idx: int) -> None:
        if not 0 <= idx < len(self._tabs):
            return
        tab = self._tabs.pop(idx)
        self._tab_row.removeWidget(tab)
        tab.hide()
        tab.deleteLater()
        if not self._tabs:
            self._current = -1
        elif idx < self._current or self._current >= len(self._tabs):
            self._select(min(max(self._current - (1 if idx < self._current else 0), 0), len(self._tabs) - 1))
        else:
            self._select(self._current)

    def set_current_index(self, idx: int) -> None:
        if 0 <= idx < len(self._tabs):
            self._select(idx)
            self.tab_changed.emit(idx)

    def set_tab_title(self, idx: int, title: str) -> None:
        if 0 <= idx < len(self._tabs):
            self._tabs[idx].set_title(title)

    def update_max_button(self, maximized: bool) -> None:
        self._maximized = bool(maximized)
        self._btn_max.set_kind("restore" if maximized else "max")
        self._btn_max.setToolTip(_tip("restore" if maximized else "max"))

    def set_undo_enabled(self, enabled: bool) -> None:
        """Ενεργοποιεί/απενεργοποιεί το κουμπί «Αναίρεση»."""
        self._btn_undo.setEnabled(bool(enabled))

    def retranslate(self) -> None:
        self._btn_lang.setText(f"🌐 {get_language()[:2].upper()}")
        self._btn_lang.setToolTip(_tip("lang"))
        self._btn_undo.setToolTip(_tip("undo"))
        self._btn_new.setToolTip(_tip("new"))
        self._btn_min.setToolTip(_tip("min"))
        self._btn_close.setToolTip(_tip("close"))
        for t in self._tabs:
            t._close.setToolTip(_tip("tabclose"))
        self.update_max_button(self._maximized)

    # ── εσωτερικά ───────────────────────────────────────────────────────────
    def _show_language_menu(self) -> None:
        """Μενού επιλογής γλώσσας κάτω από το κουμπί· η τρέχουσα φαίνεται με ✓."""
        menu = QMenu(self)
        menu.setStyleSheet(_MENU_STYLE)
        current = get_language()[:2]
        actions = {}
        for code, name in LANGUAGES:
            act = menu.addAction(("✓  " if code == current else "     ") + name)
            actions[act] = code
        chosen = menu.exec(self._btn_lang.mapToGlobal(self._btn_lang.rect().bottomLeft()))
        if chosen is not None and actions[chosen] != current:
            self.language_requested.emit(actions[chosen])

    def _select(self, idx: int) -> None:
        self._current = idx
        for i, t in enumerate(self._tabs):
            t.set_active(i == idx)
            t._close.setToolTip(_tip("tabclose"))

    def _on_tab_clicked(self, tab: _Tab) -> None:
        idx = self._tabs.index(tab)
        if idx != self._current:
            self.set_current_index(idx)

    def _on_tab_close(self, tab: _Tab) -> None:
        self.tab_close_requested.emit(self._tabs.index(tab))

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and not self._maximized:
            handle = self.window().windowHandle() if self.window() else None
            if handle:
                handle.startSystemMove()
                return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.maximize_requested.emit()
        else:
            super().mouseDoubleClickEvent(event)
