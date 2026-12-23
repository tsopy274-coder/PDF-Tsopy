# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Ρύθμιση της εφαρμογής (εμφάνιση) και δημιουργία του κύριου παραθύρου. Προδιαγραφή: docs/specs/app_py.md"""
from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtGui import QColor, QFont, QIcon, QPalette
from PyQt6.QtWidgets import QApplication

from pdf_tsopy import theme as _theme

ACCENT = "#6BBF4E"
_BG = "#2D2D2D"
_PANEL = "#1F2733"
_PANEL_ALT = "#252B36"
_BUTTON = "#3A3A3A"
_TEXT = "#F0F0F0"
_DIM = "#8A94A6"
_SELECT = "#3A5A8C"

STYLE = f"""
QDialog, QMessageBox, QInputDialog, QFileDialog {{ background: {_BG}; }}
QLabel {{ color: {_TEXT}; }}
QToolTip {{ background: {_PANEL}; color: {_TEXT}; border: 1px solid #3A3A3A; padding: 4px; }}
QPushButton {{ background: {_BUTTON}; color: {_TEXT}; border: 1px solid #4A4A4A; border-radius: 4px; padding: 6px 16px; min-width: 64px; }}
QPushButton:hover {{ background: #4A4A4A; }}
QPushButton:pressed {{ background: #555555; }}
QPushButton:default {{ border: 1px solid {_SELECT}; }}
QPushButton:disabled {{ color: #777777; background: #333333; border-color: #3A3A3A; }}
QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: {_PANEL}; color: {_TEXT}; border: 1px solid #3A3A3A; border-radius: 4px; padding: 4px;
    selection-background-color: {_SELECT}; selection-color: #FFFFFF; }}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{ border: 1px solid {_SELECT}; }}
QComboBox QAbstractItemView {{ background: {_PANEL}; color: {_TEXT}; selection-background-color: {_SELECT}; border: 1px solid #3A3A3A; }}
QCheckBox, QRadioButton {{ color: {_TEXT}; spacing: 6px; }}
QGroupBox {{ color: {_TEXT}; border: 1px solid #3A3A3A; border-radius: 6px; margin-top: 10px; padding-top: 8px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; }}
QMenu {{ background: {_PANEL}; color: {_TEXT}; border: 1px solid #3A3A3A; padding: 4px 0; }}
QMenu::item {{ padding: 6px 28px; background: transparent; }}
QMenu::item:selected {{ background: {_SELECT}; color: #FFFFFF; }}
QMenu::item:disabled {{ color: #777777; }}
QMenu::separator {{ height: 1px; background: #3A3A3A; margin: 4px 0; }}
QScrollBar:vertical {{ background: {_PANEL}; width: 12px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #4A5568; border-radius: 5px; min-height: 28px; margin: 2px; }}
QScrollBar::handle:vertical:hover {{ background: #5D6B82; }}
QScrollBar:horizontal {{ background: {_PANEL}; height: 12px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: #4A5568; border-radius: 5px; min-width: 28px; margin: 2px; }}
QScrollBar::handle:horizontal:hover {{ background: #5D6B82; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QTabWidget::pane {{ border: 1px solid #3A3A3A; }}
QTabBar::tab {{ background: {_PANEL_ALT}; color: #CCCCCC; padding: 6px 14px; }}
QTabBar::tab:selected {{ background: {_SELECT}; color: #FFFFFF; }}
QProgressBar {{ background: {_PANEL}; border: 1px solid #3A3A3A; border-radius: 4px; text-align: center; color: {_TEXT}; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 3px; }}
QHeaderView::section {{ background: {_PANEL_ALT}; color: #CCCCCC; border: none; padding: 4px; }}
QTableView, QTableWidget, QListView, QListWidget, QTreeView {{ background: {_PANEL}; color: {_TEXT}; border: 1px solid #3A3A3A; gridline-color: #333333; }}
QListView::item:selected, QTableView::item:selected, QTreeView::item:selected {{ background: {_SELECT}; color: #FFFFFF; }}
"""


def _dark_palette() -> QPalette:
    p = QPalette()
    roles = {
        QPalette.ColorRole.Window: _BG, QPalette.ColorRole.WindowText: _TEXT,
        QPalette.ColorRole.Base: _PANEL, QPalette.ColorRole.AlternateBase: _PANEL_ALT,
        QPalette.ColorRole.Text: _TEXT, QPalette.ColorRole.Button: _BUTTON,
        QPalette.ColorRole.ButtonText: _TEXT, QPalette.ColorRole.ToolTipBase: _PANEL,
        QPalette.ColorRole.ToolTipText: _TEXT, QPalette.ColorRole.Highlight: _SELECT,
        QPalette.ColorRole.HighlightedText: "#FFFFFF", QPalette.ColorRole.PlaceholderText: _DIM,
        QPalette.ColorRole.Link: "#6CB2FF",
    }
    for role, color in roles.items():
        p.setColor(role, QColor(_theme.color(color)))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, role, QColor("#777777"))
    return p


def _find_logo() -> Path | None:
    roots = []
    if getattr(sys, "_MEIPASS", None):
        roots.append(Path(sys._MEIPASS))
    here = Path(__file__).resolve()
    roots += [here.parents[2], here.parents[1], Path.cwd()]
    for r in roots:
        p = r / "assets" / "logo" / "PDF-by-tsopy.ico"
        if p.is_file():
            return p
    return None


def create_app(app: QApplication) -> QApplication:
    """Ρυθμίζει την εμφάνιση, δημιουργεί και εμφανίζει το κύριο παράθυρο (`app._main_window`)."""
    _theme.install()
    app.setStyle("Fusion")
    try:
        from pdf_tsopy.ui.thread_guard import wait_all
        app.aboutToQuit.connect(wait_all)
    except Exception:
        pass
    app.setPalette(_dark_palette())
    app.setStyleSheet(STYLE)
    if sys.platform == "win32":
        app.setFont(QFont("Segoe UI", 10))
    logo = _find_logo()
    if logo:
        app.setWindowIcon(QIcon(str(logo)))

    from pdf_tsopy.ui.main_window import MainWindow
    win = MainWindow()
    win.show()
    app._main_window = win    # κρατά αναφορά ώστε να μην το καθαρίσει ο garbage collector
    return app
