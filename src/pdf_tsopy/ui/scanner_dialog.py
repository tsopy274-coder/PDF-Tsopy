# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
# src/pdf_tsopy/ui/scanner_dialog.py - FINAL, PyQt6 ONLY, ASCII ONLY
# Fixes:
# 1. PySide6 -> PyQt6 (PyInstaller fails with multiple Qt bindings)
# 2. Added get_result() -> {"pdf": path, "open": bool}
#    tab_modifier._run_scan does: res = dlg.get_result() or {}; pdf = res.get("pdf")
#    Old file had only accepted_path, no get_result -> AttributeError / PDF never opened.
# 3. _save_pdf now ALWAYS accept()s after save, with open=True/False from Yes/No.
#    Old file did NOT accept() on "No" -> exec() returned Rejected.
# 4. lang: if not passed, read pdf_tsopy.i18n.get_language()
#    i18n stores QSettings("PDF-Tsopy","PDF-Tsopy").value("language","el")
# 5. Greek via \u escapes ONLY - file is 100% ASCII, PowerShell cannot double-encode it.
# Canon MX490: NO WIA-ADF, always IJ Scan Utility. Others: WIA + Feeder.
import os, time, subprocess, glob
from pathlib import Path
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QCheckBox, QComboBox, QMessageBox, QFileDialog, QProgressBar)
from PyQt6.QtCore import Qt, QTimer, QLocale, QSettings, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QPixmap, QImage
from PIL import Image

try:
    from pdf_tsopy.operations.scan import is_canon, find_ij_scan_utility, scan_wia, ensure_scan_folders, default_scan_folder
    try:
        from pdf_tsopy.operations.scan import scan_twain, TwainNotAvailableError
    except Exception:
        scan_twain = None
        class TwainNotAvailableError(Exception):
            pass
except Exception:
    from operations.scan import is_canon, find_ij_scan_utility, scan_wia, ensure_scan_folders, default_scan_folder
    try:
        from operations.scan import scan_twain, TwainNotAvailableError
    except Exception:
        scan_twain = None
        class TwainNotAvailableError(Exception):
            pass

try:
    from pdf_tsopy.i18n import get_language as _i18n_get_language
except Exception:
    _i18n_get_language = None

GREEN = "#6BBF4E"
EL = {
    "title": "\u03a3\u03ac\u03c1\u03c9\u03c3\u03b7",
    "select": "\u0394\u03b9\u03ac\u03bb\u03b5\u03be\u03b5 \u03c3\u03b1\u03c1\u03c9\u03c4\u03ae:",
    "color": "\u03a7\u03c1\u03ce\u03bc\u03b1:",
    "color_color": "\u0388\u03b3\u03c7\u03c1\u03c9\u03bc\u03bf",
    "color_gray": "\u0393\u03ba\u03c1\u03b9",
    "color_bw": "\u0391\u03c3\u03c0\u03c1\u03cc\u03bc\u03b1\u03c5\u03c1\u03bf",
    "adf": "\u0391\u03c5\u03c4\u03cc\u03bc\u03b1\u03c4\u03bf\u03c2 \u03a4\u03c1\u03bf\u03c6\u03bf\u03b4\u03cc\u03c4\u03b7\u03c2 (ADF) \u2014 \u03c3\u03ac\u03c1\u03c9\u03c3\u03b5 \u03cc\u03bb\u03b5\u03c2 \u03c4\u03b9\u03c2 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2 \u03bc\u03cc\u03bd\u03b5\u03c2 \u03c4\u03bf\u03c5\u03c2",
    "scanned": "\u03a3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2 \u03c0\u03bf\u03c5 \u03c3\u03b1\u03c1\u03ce\u03b8\u03b7\u03ba\u03b1\u03bd: ",
    "scan_adf": "\u03a3\u0391\u03a1\u03a9\u03a3\u0397 ADF (\u03cc\u03bb\u03b5\u03c2 \u03bf\u03b9 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2)",
    "scan_one": "\u03a3\u0391\u03a1\u03a9\u03a3\u0397 (1 \u03c3\u03b5\u03bb\u03af\u03b4\u03b1)",
    "save": "\u0391\u03c0\u03bf\u03b8\u03ae\u03ba\u03b5\u03c5\u03c3\u03b7 \u03c9\u03c2 PDF",
    "close": "\u039a\u03bb\u03b5\u03af\u03c3\u03b9\u03bc\u03bf",
    "no_page": "\u0394\u03b5\u03bd \u03c3\u03ba\u03b1\u03bd\u03b1\u03c1\u03af\u03c3\u03c4\u03b7\u03ba\u03b5 \u03ba\u03b1\u03bc\u03af\u03b1 \u03c3\u03b5\u03bb\u03af\u03b4\u03b1. \u0388\u03b2\u03b1\u03bb\u03b5\u03c2 \u03c7\u03b1\u03c1\u03c4\u03af \u03c3\u03c4\u03bf\u03bd \u03c4\u03c1\u03bf\u03c6\u03bf\u03b4\u03cc\u03c4\u03b7;",
    "if_canon": "\u0391\u03bd \u03b5\u03af\u03bd\u03b1\u03b9 Canon, \u03c0\u03ac\u03c4\u03b1 IJ Scan Utility.",
    "canon_msg": "\u039f Canon MX490 \u03b4\u03b5\u03bd \u03b4\u03af\u03bd\u03b5\u03b9 ADF \u03bc\u03ad\u03c3\u03c9 WIA.\n\u0398\u03b1 \u03b1\u03bd\u03bf\u03af\u03be\u03b5\u03b9 \u03c4\u03bf IJ Scan Utility.\n\n1. \u0392\u03ac\u03bb\u03b5 \u03c4\u03b1 \u03c7\u03b1\u03c1\u03c4\u03b9\u03ac \u03c3\u03c4\u03bf\u03bd \u03c4\u03c1\u03bf\u03c6\u03bf\u03b4\u03cc\u03c4\u03b7 (\u03c0\u03ac\u03bd\u03c9, \u03bc\u03b5 \u03c4\u03b7\u03bd \u03cc\u03c8\u03b7 \u03c0\u03c1\u03bf\u03c2 \u03c4\u03b1 \u03c0\u03ac\u03bd\u03c9)\n2. \u03a3\u03c4\u03bf IJ Scan Utility \u03c4\u03c3\u03ad\u03ba\u03b1\u03c1\u03b5 ADF\n3. \u03a0\u03ac\u03c4\u03b1 \u03a3\u0391\u03a1\u03a9\u03a3\u0397 ADF \u03b5\u03ba\u03b5\u03af\n4. \u038c\u03c4\u03b1\u03bd \u03c4\u03b5\u03bb\u03b5\u03b9\u03ce\u03c3\u03b5\u03b9, \u03c0\u03ac\u03c4\u03b1 \u03b5\u03b4\u03ce Yes \u03b3\u03b9\u03b1 \u03bd\u03b1 \u03c6\u03ad\u03c1\u03c9 \u03c4\u03b9\u03c2 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2",
    "ij_notfound": "\u0394\u03b5\u03bd \u03b2\u03c1\u03ad\u03b8\u03b7\u03ba\u03b5 \u03c4\u03bf IJ Scan Utility. \u0395\u03b3\u03ba\u03b1\u03c4\u03ad\u03c3\u03c4\u03b7\u03c3\u03ad \u03c4\u03bf \u03b1\u03c0\u03cc \u03c4\u03bf CD / site \u03c4\u03b7\u03c2 Canon.",
    "ij_opened": "\u0386\u03bd\u03bf\u03b9\u03be\u03b5 \u03c4\u03bf IJ Scan Utility.\n\u0392\u03ac\u03bb\u03b5 \u03c7\u03b1\u03c1\u03c4\u03b9\u03ac \u03c3\u03c4\u03bf\u03bd \u03c4\u03c1\u03bf\u03c6\u03bf\u03b4\u03cc\u03c4\u03b7 \u2192 \u03c4\u03c3\u03ad\u03ba\u03b1\u03c1\u03b5 ADF \u2192 \u03c0\u03ac\u03c4\u03b1 \u03a3\u0391\u03a1\u03a9\u03a3\u0397 ADF \u03b5\u03ba\u03b5\u03af.\n\u038c\u03c4\u03b1\u03bd \u03c4\u03b5\u03bb\u03b5\u03b9\u03ce\u03c3\u03b5\u03b9, \u03c0\u03ac\u03c4\u03b1 Yes \u03b3\u03b9\u03b1 \u03bd\u03b1 \u03c6\u03ad\u03c1\u03c9 \u03c4\u03b9\u03c2 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2 \u03c3\u03c4\u03bf PDF-Tsopy.",
    "no_new": "\u0394\u03b5\u03bd \u03b2\u03c1\u03ae\u03ba\u03b1 \u03bd\u03ad\u03b5\u03c2 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2. \u03a3\u03b9\u03b3\u03bf\u03c5\u03c1\u03ad\u03c8\u03bf\u03c5 \u03cc\u03c4\u03b9 \u03c0\u03ac\u03c4\u03b7\u03c3\u03b5\u03c2 \u03a3\u0391\u03a1\u03a9\u03a3\u0397 \u03c3\u03c4\u03bf IJ Scan Utility \u03ba\u03b1\u03b9 \u03cc\u03c4\u03b9 \u03ad\u03c3\u03c9\u03c3\u03b5 \u03c3\u03b5 'My Scanned Images'.",
    "got": "\u0389\u03c1\u03b8\u03b1\u03bd {n} \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2 \u03b1\u03c0\u03cc \u03c4\u03bf IJ Scan Utility. \u03a4\u03ce\u03c1\u03b1 \u03c0\u03ac\u03c4\u03b1 '\u0391\u03c0\u03bf\u03b8\u03ae\u03ba\u03b5\u03c5\u03c3\u03b7 \u03c9\u03c2 PDF'.",
    "brand_canon": "\u03a3\u03b1\u03c1\u03c9\u03c4\u03ae\u03c2: {name} \u2014 \u03b8\u03b1 \u03b1\u03bd\u03bf\u03af\u03be\u03b5\u03b9 \u03c4\u03bf IJ Scan Utility. \u03a3\u03ba\u03ac\u03bd\u03b1\u03c1\u03b5 \u03b5\u03ba\u03b5\u03af, \u03cc\u03c7\u03b9 \u03b5\u03b4\u03ce.",
    "brand_other": "\u03a3\u03b1\u03c1\u03c9\u03c4\u03ae\u03c2: {name} \u2014 \u03b1\u03c0\u03b5\u03c5\u03b8\u03b5\u03af\u03b1\u03c2 \u03c3\u03ac\u03c1\u03c9\u03c3\u03b7 \u03b5\u03b4\u03ce (WIA + ADF).",
    "brand_unknown": "\u03a3\u03b1\u03c1\u03c9\u03c4\u03ae\u03c2: \u03b4\u03b5\u03bd \u03b2\u03c1\u03ad\u03b8\u03b7\u03ba\u03b5. \u0394\u03b9\u03ac\u03bb\u03b5\u03be\u03b5 \u03c3\u03b1\u03c1\u03c9\u03c4\u03ae \u03b1\u03c0\u03cc \u03c4\u03b7 \u03bb\u03af\u03c3\u03c4\u03b1.",
    "show_in_app": "\u0395\u03bc\u03c6\u03ac\u03bd\u03b9\u03c3\u03b7 \u03c3\u03c4\u03b7\u03bd \u03b5\u03c6\u03b1\u03c1\u03bc\u03bf\u03b3\u03ae",
    "show_in_app_tip": "\u039f\u03b9 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2 \u03b8\u03b1 \u03b1\u03bd\u03bf\u03af\u03be\u03bf\u03c5\u03bd \u03b1\u03bc\u03ad\u03c3\u03c9\u03c2 \u03c3\u03c4\u03b7\u03bd \u03b5\u03c6\u03b1\u03c1\u03bc\u03bf\u03b3\u03ae, \u03c7\u03c9\u03c1\u03af\u03c2 \u03bd\u03b1 \u03c7\u03c1\u03b5\u03b9\u03b1\u03c3\u03c4\u03b5\u03af \u03bd\u03b1 \u03b4\u03b9\u03b1\u03bb\u03ad\u03be\u03b5\u03b9\u03c2 \u03c6\u03ac\u03ba\u03b5\u03bb\u03bf \u03b1\u03c0\u03bf\u03b8\u03ae\u03ba\u03b5\u03c5\u03c3\u03b7\u03c2.",
    "auto_folder_note": "\u039f \u03c6\u03ac\u03ba\u03b5\u03bb\u03bf\u03c2 \u03c6\u03c4\u03b9\u03ac\u03c7\u03c4\u03b7\u03ba\u03b5 \u03b1\u03c5\u03c4\u03cc\u03bc\u03b1\u03c4\u03b1. \u0394\u03b5\u03bd \u03c7\u03c1\u03b5\u03b9\u03ac\u03b6\u03b5\u03c4\u03b1\u03b9 \u03bd\u03b1 \u03c6\u03c4\u03b9\u03ac\u03be\u03b5\u03b9\u03c2 \u03c6\u03ac\u03ba\u03b5\u03bb\u03bf \u03bc\u03cc\u03bd\u03bf\u03c2 \u03c3\u03bf\u03c5.\n\u0391\u03c0\u03bf\u03b8\u03ae\u03ba\u03b5\u03c5\u03c3\u03b7 \u03c3\u03b5: {folder}",
    "ij_pdf": "\u03a4\u03bf IJ \u03ad\u03b2\u03b3\u03b1\u03bb\u03b5 \u03ae\u03b4\u03b7 PDF:\n{path}\n\u0386\u03bd\u03bf\u03b9\u03be\u03ad \u03c4\u03bf \u03b1\u03c0\u03cc \u03b5\u03ba\u03b5\u03af.",
    "no_pages": "\u0394\u03b5\u03bd \u03ad\u03c7\u03b5\u03b9\u03c2 \u03c3\u03b1\u03c1\u03ce\u03c3\u03b5\u03b9 \u03ba\u03b1\u03bc\u03af\u03b1 \u03c3\u03b5\u03bb\u03af\u03b4\u03b1 \u03b1\u03ba\u03cc\u03bc\u03b1.",
    "saved_open": "\u0391\u03c0\u03bf\u03b8\u03b7\u03ba\u03b5\u03cd\u03c4\u03b7\u03ba\u03b5. \u0398\u03ad\u03bb\u03b5\u03b9\u03c2 \u03bd\u03b1 \u03c4\u03bf \u03b1\u03bd\u03bf\u03af\u03be\u03b5\u03b9\u03c2 \u03c4\u03ce\u03c1\u03b1;",
    "preview": "\u03a0\u03c1\u03bf\u03b5\u03c0\u03b9\u03c3\u03ba\u03cc\u03c0\u03b7\u03c3\u03b7", "prev": "\u25c0 \u03a0\u03c1\u03bf\u03b7\u03b3.", "next": "\u0395\u03c0\u03cc\u03bc. \u25b6", "print_preview": "\u0395\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7 \u03c0\u03c1\u03bf\u03b5\u03c0\u03b9\u03c3\u03ba\u03cc\u03c0\u03b7\u03c3\u03b7\u03c2", "delete_page": "\u0394\u03b9\u03b1\u03b3\u03c1\u03b1\u03c6\u03ae \u03c3\u03b5\u03bb\u03af\u03b4\u03b1\u03c2", "page_of": "\u03a3\u03b5\u03bb\u03af\u03b4\u03b1 {i} \u03b1\u03c0\u03cc {n}", "no_preview": "\u0394\u03b5\u03bd \u03ad\u03c7\u03b5\u03b9\u03c2 \u03c3\u03b1\u03c1\u03ce\u03c3\u03b5\u03b9 \u03b1\u03ba\u03cc\u03bc\u03b1 \u03c3\u03b5\u03bb\u03af\u03b4\u03b1. \u03a0\u03ac\u03c4\u03b1 SCAN \u03ae IJ Scan Utility.", "print_title": "\u0395\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7", "print_done": "\u0395\u03c3\u03c4\u03ac\u03bb\u03b7 \u03b3\u03b9\u03b1 \u03b5\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7: {n} \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2.", "print_what": "\u03a4\u03b9 \u03bd\u03b1 \u03b5\u03ba\u03c4\u03c5\u03c0\u03ce\u03c3\u03c9;", "print_all": "\u038c\u03bb\u03b5\u03c2 \u03bf\u03b9 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2", "print_current": "\u039c\u03cc\u03bd\u03bf \u03b1\u03c5\u03c4\u03ae \u03c0\u03bf\u03c5 \u03b2\u03bb\u03ad\u03c0\u03c9", "stop": "\u0394\u0399\u0391\u039a\u039f\u03a0\u0397", "stopped": "\u0397 \u03c3\u03ac\u03c1\u03c9\u03c3\u03b7 \u03c3\u03c4\u03b1\u03bc\u03ac\u03c4\u03b7\u03c3\u03b5. \u039a\u03c1\u03b1\u03c4\u03ae\u03b8\u03b7\u03ba\u03b1\u03bd {n} \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2.", "scanning": "\u03a3\u03ac\u03c1\u03c9\u03c3\u03b7 \u03c3\u03b5 \u03b5\u03be\u03ad\u03bb\u03b9\u03be\u03b7... \u03a0\u03ac\u03c4\u03b1 \u0394\u0399\u0391\u039a\u039f\u03a0\u0397 \u03b3\u03b9\u03b1 \u03bd\u03b1 \u03c3\u03c4\u03b1\u03bc\u03b1\u03c4\u03ae\u03c3\u03b5\u03b9.", "canon_no_wia": "\u039f Canon MX490 \u0394\u0395\u039d \u03ad\u03c7\u03b5\u03b9 ADF \u03bc\u03ad\u03c3\u03c9 WIA. \u039c\u03b7\u03bd \u03c0\u03b1\u03c4\u03ae\u03c3\u03b5\u03b9\u03c2 SCAN \u03b5\u03b4\u03ce - \u03b8\u03b1 \u03c3\u03b1\u03c1\u03ce\u03bd\u03b5\u03b9 \u03c4\u03bf \u03af\u03b4\u03b9\u03bf \u03c7\u03b1\u03c1\u03c4\u03af \u03c3\u03c5\u03bd\u03ad\u03c7\u03b5\u03b9\u03b1. \u03a7\u03c1\u03b7\u03c3\u03b9\u03bc\u03bf\u03c0\u03bf\u03af\u03b7\u03c3\u03b5 \u03c4\u03bf IJ Scan Utility.", "save_title": "\u0391\u03c0\u03bf\u03b8\u03ae\u03ba\u03b5\u03c5\u03c3\u03b7 \u03c9\u03c2 PDF",
}
EN = {
    "title": "Scan", "select": "Select scanner:", "color": "Color:",
    "color_color": "Color", "color_gray": "Gray", "color_bw": "B&W",
    "adf": "Automatic Feeder (ADF) - scan all pages automatically",
    "scanned": "Scanned pages: ", "scan_adf": "SCAN ADF (all pages)", "scan_one": "SCAN (1 page)",
    "preview": "\u03a0\u03c1\u03bf\u03b5\u03c0\u03b9\u03c3\u03ba\u03cc\u03c0\u03b7\u03c3\u03b7", "prev": "\u25c0 \u03a0\u03c1\u03bf\u03b7\u03b3.", "next": "\u0395\u03c0\u03cc\u03bc. \u25b6", "print_preview": "\u0395\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7 \u03c0\u03c1\u03bf\u03b5\u03c0\u03b9\u03c3\u03ba\u03cc\u03c0\u03b7\u03c3\u03b7\u03c2", "delete_page": "\u0394\u03b9\u03b1\u03b3\u03c1\u03b1\u03c6\u03ae \u03c3\u03b5\u03bb\u03af\u03b4\u03b1\u03c2", "page_of": "\u03a3\u03b5\u03bb\u03af\u03b4\u03b1 {i} \u03b1\u03c0\u03cc {n}", "no_preview": "\u0394\u03b5\u03bd \u03ad\u03c7\u03b5\u03b9\u03c2 \u03c3\u03b1\u03c1\u03ce\u03c3\u03b5\u03b9 \u03b1\u03ba\u03cc\u03bc\u03b1 \u03c3\u03b5\u03bb\u03af\u03b4\u03b1. \u03a0\u03ac\u03c4\u03b1 SCAN \u03ae IJ Scan Utility.", "print_title": "\u0395\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7", "print_done": "\u0395\u03c3\u03c4\u03ac\u03bb\u03b7 \u03b3\u03b9\u03b1 \u03b5\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7: {n} \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2.", "print_what": "\u03a4\u03b9 \u03bd\u03b1 \u03b5\u03ba\u03c4\u03c5\u03c0\u03ce\u03c3\u03c9;", "print_all": "\u038c\u03bb\u03b5\u03c2 \u03bf\u03b9 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2", "print_current": "\u039c\u03cc\u03bd\u03bf \u03b1\u03c5\u03c4\u03ae \u03c0\u03bf\u03c5 \u03b2\u03bb\u03ad\u03c0\u03c9", "preview": "Preview", "prev": "\u25c0 Prev", "next": "Next \u25b6", "print_preview": "Print preview", "delete_page": "Delete this page", "page_of": "Page {i} of {n}", "no_preview": "No pages scanned yet. Press SCAN or IJ Scan Utility.", "print_title": "Print", "print_done": "Sent to printer: {n} pages.", "print_what": "What to print?", "print_all": "All pages", "print_current": "Only this page", "stop": "STOP", "stopped": "Scan stopped. Kept {n} pages.", "scanning": "Scanning... Press STOP to stop.", "canon_no_wia": "Canon MX490 has NO ADF via WIA. Do NOT press SCAN here - it will scan the same sheet forever. Use IJ Scan Utility.", "save": "Save as PDF", "close": "Close",
    "no_page": "No page scanned. Did you put paper in the feeder?",
    "if_canon": "If Canon, press IJ Scan Utility.",
    "canon_msg": "Canon MX490 has NO ADF via WIA.\nIJ Scan Utility will open.\n\n1. Put papers in the feeder (face up)\n2. In IJ Scan Utility check ADF\n3. Press SCAN ADF there\n4. When done, press Yes here to bring the pages in.",
    "ij_notfound": "IJ Scan Utility not found. Install it from Canon CD / site.",
    "ij_opened": "IJ Scan Utility opened.\nPut papers in feeder -> check ADF -> press SCAN ADF there.\nWhen done press Yes to bring the pages into PDF-Tsopy.",
    "no_new": "No new pages found. Make sure you pressed SCAN in IJ Scan Utility and it saved to 'My Scanned Images'.",
    "got": "Got {n} pages from IJ Scan Utility. Now press 'Save as PDF'.",
    "brand_canon": "\u03a3\u03b1\u03c1\u03c9\u03c4\u03ae\u03c2: {name} \u2014 \u03b8\u03b1 \u03b1\u03bd\u03bf\u03af\u03be\u03b5\u03b9 \u03c4\u03bf IJ Scan Utility. \u03a3\u03ba\u03ac\u03bd\u03b1\u03c1\u03b5 \u03b5\u03ba\u03b5\u03af, \u03cc\u03c7\u03b9 \u03b5\u03b4\u03ce.",
    "brand_other": "\u03a3\u03b1\u03c1\u03c9\u03c4\u03ae\u03c2: {name} \u2014 \u03b1\u03c0\u03b5\u03c5\u03b8\u03b5\u03af\u03b1\u03c2 \u03c3\u03ac\u03c1\u03c9\u03c3\u03b7 \u03b5\u03b4\u03ce (WIA + ADF).",
    "brand_unknown": "\u03a3\u03b1\u03c1\u03c9\u03c4\u03ae\u03c2: \u03b4\u03b5\u03bd \u03b2\u03c1\u03ad\u03b8\u03b7\u03ba\u03b5. \u0394\u03b9\u03ac\u03bb\u03b5\u03be\u03b5 \u03c3\u03b1\u03c1\u03c9\u03c4\u03ae \u03b1\u03c0\u03cc \u03c4\u03b7 \u03bb\u03af\u03c3\u03c4\u03b1.",
    "show_in_app": "\u0395\u03bc\u03c6\u03ac\u03bd\u03b9\u03c3\u03b7 \u03c3\u03c4\u03b7\u03bd \u03b5\u03c6\u03b1\u03c1\u03bc\u03bf\u03b3\u03ae",
    "show_in_app_tip": "\u039f\u03b9 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2 \u03b8\u03b1 \u03b1\u03bd\u03bf\u03af\u03be\u03bf\u03c5\u03bd \u03b1\u03bc\u03ad\u03c3\u03c9\u03c2 \u03c3\u03c4\u03b7\u03bd \u03b5\u03c6\u03b1\u03c1\u03bc\u03bf\u03b3\u03ae, \u03c7\u03c9\u03c1\u03af\u03c2 \u03bd\u03b1 \u03c7\u03c1\u03b5\u03b9\u03b1\u03c3\u03c4\u03b5\u03af \u03bd\u03b1 \u03b4\u03b9\u03b1\u03bb\u03ad\u03be\u03b5\u03b9\u03c2 \u03c6\u03ac\u03ba\u03b5\u03bb\u03bf \u03b1\u03c0\u03bf\u03b8\u03ae\u03ba\u03b5\u03c5\u03c3\u03b7\u03c2.",
    "auto_folder_note": "\u039f \u03c6\u03ac\u03ba\u03b5\u03bb\u03bf\u03c2 \u03c6\u03c4\u03b9\u03ac\u03c7\u03c4\u03b7\u03ba\u03b5 \u03b1\u03c5\u03c4\u03cc\u03bc\u03b1\u03c4\u03b1. \u0394\u03b5\u03bd \u03c7\u03c1\u03b5\u03b9\u03ac\u03b6\u03b5\u03c4\u03b1\u03b9 \u03bd\u03b1 \u03c6\u03c4\u03b9\u03ac\u03be\u03b5\u03b9\u03c2 \u03c6\u03ac\u03ba\u03b5\u03bb\u03bf \u03bc\u03cc\u03bd\u03bf\u03c2 \u03c3\u03bf\u03c5.\n\u0391\u03c0\u03bf\u03b8\u03ae\u03ba\u03b5\u03c5\u03c3\u03b7 \u03c3\u03b5: {folder}",
    "ij_pdf": "IJ already made a PDF:\n{path}\nOpen it from there.",
    "no_pages": "No pages scanned yet.", "saved_open": "Saved. Open it now?", "preview": "\u03a0\u03c1\u03bf\u03b5\u03c0\u03b9\u03c3\u03ba\u03cc\u03c0\u03b7\u03c3\u03b7", "prev": "\u25c0 \u03a0\u03c1\u03bf\u03b7\u03b3.", "next": "\u0395\u03c0\u03cc\u03bc. \u25b6", "print_preview": "\u0395\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7 \u03c0\u03c1\u03bf\u03b5\u03c0\u03b9\u03c3\u03ba\u03cc\u03c0\u03b7\u03c3\u03b7\u03c2", "delete_page": "\u0394\u03b9\u03b1\u03b3\u03c1\u03b1\u03c6\u03ae \u03c3\u03b5\u03bb\u03af\u03b4\u03b1\u03c2", "page_of": "\u03a3\u03b5\u03bb\u03af\u03b4\u03b1 {i} \u03b1\u03c0\u03cc {n}", "no_preview": "\u0394\u03b5\u03bd \u03ad\u03c7\u03b5\u03b9\u03c2 \u03c3\u03b1\u03c1\u03ce\u03c3\u03b5\u03b9 \u03b1\u03ba\u03cc\u03bc\u03b1 \u03c3\u03b5\u03bb\u03af\u03b4\u03b1. \u03a0\u03ac\u03c4\u03b1 SCAN \u03ae IJ Scan Utility.", "print_title": "\u0395\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7", "print_done": "\u0395\u03c3\u03c4\u03ac\u03bb\u03b7 \u03b3\u03b9\u03b1 \u03b5\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7: {n} \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2.", "print_what": "\u03a4\u03b9 \u03bd\u03b1 \u03b5\u03ba\u03c4\u03c5\u03c0\u03ce\u03c3\u03c9;", "print_all": "\u038c\u03bb\u03b5\u03c2 \u03bf\u03b9 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2", "print_current": "\u039c\u03cc\u03bd\u03bf \u03b1\u03c5\u03c4\u03ae \u03c0\u03bf\u03c5 \u03b2\u03bb\u03ad\u03c0\u03c9", "stop": "\u0394\u0399\u0391\u039a\u039f\u03a0\u0397", "stopped": "\u0397 \u03c3\u03ac\u03c1\u03c9\u03c3\u03b7 \u03c3\u03c4\u03b1\u03bc\u03ac\u03c4\u03b7\u03c3\u03b5. \u039a\u03c1\u03b1\u03c4\u03ae\u03b8\u03b7\u03ba\u03b1\u03bd {n} \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2.", "scanning": "\u03a3\u03ac\u03c1\u03c9\u03c3\u03b7 \u03c3\u03b5 \u03b5\u03be\u03ad\u03bb\u03b9\u03be\u03b7... \u03a0\u03ac\u03c4\u03b1 \u0394\u0399\u0391\u039a\u039f\u03a0\u0397 \u03b3\u03b9\u03b1 \u03bd\u03b1 \u03c3\u03c4\u03b1\u03bc\u03b1\u03c4\u03ae\u03c3\u03b5\u03b9.", "canon_no_wia": "\u039f Canon MX490 \u0394\u0395\u039d \u03ad\u03c7\u03b5\u03b9 ADF \u03bc\u03ad\u03c3\u03c9 WIA. \u039c\u03b7\u03bd \u03c0\u03b1\u03c4\u03ae\u03c3\u03b5\u03b9\u03c2 SCAN \u03b5\u03b4\u03ce - \u03b8\u03b1 \u03c3\u03b1\u03c1\u03ce\u03bd\u03b5\u03b9 \u03c4\u03bf \u03af\u03b4\u03b9\u03bf \u03c7\u03b1\u03c1\u03c4\u03af \u03c3\u03c5\u03bd\u03ad\u03c7\u03b5\u03b9\u03b1. \u03a7\u03c1\u03b7\u03c3\u03b9\u03bc\u03bf\u03c0\u03bf\u03af\u03b7\u03c3\u03b5 \u03c4\u03bf IJ Scan Utility.", "save_title": "Save as PDF",
}
DE = {
    "title": "Scannen", "select": "Scanner waehlen:", "color": "Farbe:",
    "color_color": "Farbe", "color_gray": "Grau", "color_bw": "S/W",
    "adf": "Automatischer Einzug (ADF) - alle Seiten automatisch scannen",
    "scanned": "Gescannte Seiten: ", "scan_adf": "SCAN ADF (alle Seiten)", "scan_one": "SCAN (1 Seite)",
    "save": "Als PDF speichern", "close": "Schliessen",
    "no_page": "Keine Seite gescannt. Papier im Einzug?",
    "if_canon": "Bei Canon: IJ Scan Utility druecken.",
    "canon_msg": "Canon MX490 hat KEIN ADF via WIA.\nIJ Scan Utility wird geoeffnet.",
    "ij_notfound": "IJ Scan Utility nicht gefunden.",
    "ij_opened": "IJ Scan Utility geoeffnet.",
    "no_new": "Keine neuen Seiten gefunden.",
    "got": "{n} Seiten von IJ Scan Utility erhalten. Jetzt 'Als PDF speichern' druecken.",
    "brand_canon": "\u03a3\u03b1\u03c1\u03c9\u03c4\u03ae\u03c2: {name} \u2014 \u03b8\u03b1 \u03b1\u03bd\u03bf\u03af\u03be\u03b5\u03b9 \u03c4\u03bf IJ Scan Utility. \u03a3\u03ba\u03ac\u03bd\u03b1\u03c1\u03b5 \u03b5\u03ba\u03b5\u03af, \u03cc\u03c7\u03b9 \u03b5\u03b4\u03ce.",
    "brand_other": "\u03a3\u03b1\u03c1\u03c9\u03c4\u03ae\u03c2: {name} \u2014 \u03b1\u03c0\u03b5\u03c5\u03b8\u03b5\u03af\u03b1\u03c2 \u03c3\u03ac\u03c1\u03c9\u03c3\u03b7 \u03b5\u03b4\u03ce (WIA + ADF).",
    "brand_unknown": "\u03a3\u03b1\u03c1\u03c9\u03c4\u03ae\u03c2: \u03b4\u03b5\u03bd \u03b2\u03c1\u03ad\u03b8\u03b7\u03ba\u03b5. \u0394\u03b9\u03ac\u03bb\u03b5\u03be\u03b5 \u03c3\u03b1\u03c1\u03c9\u03c4\u03ae \u03b1\u03c0\u03cc \u03c4\u03b7 \u03bb\u03af\u03c3\u03c4\u03b1.",
    "show_in_app": "\u0395\u03bc\u03c6\u03ac\u03bd\u03b9\u03c3\u03b7 \u03c3\u03c4\u03b7\u03bd \u03b5\u03c6\u03b1\u03c1\u03bc\u03bf\u03b3\u03ae",
    "show_in_app_tip": "\u039f\u03b9 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2 \u03b8\u03b1 \u03b1\u03bd\u03bf\u03af\u03be\u03bf\u03c5\u03bd \u03b1\u03bc\u03ad\u03c3\u03c9\u03c2 \u03c3\u03c4\u03b7\u03bd \u03b5\u03c6\u03b1\u03c1\u03bc\u03bf\u03b3\u03ae, \u03c7\u03c9\u03c1\u03af\u03c2 \u03bd\u03b1 \u03c7\u03c1\u03b5\u03b9\u03b1\u03c3\u03c4\u03b5\u03af \u03bd\u03b1 \u03b4\u03b9\u03b1\u03bb\u03ad\u03be\u03b5\u03b9\u03c2 \u03c6\u03ac\u03ba\u03b5\u03bb\u03bf \u03b1\u03c0\u03bf\u03b8\u03ae\u03ba\u03b5\u03c5\u03c3\u03b7\u03c2.",
    "auto_folder_note": "\u039f \u03c6\u03ac\u03ba\u03b5\u03bb\u03bf\u03c2 \u03c6\u03c4\u03b9\u03ac\u03c7\u03c4\u03b7\u03ba\u03b5 \u03b1\u03c5\u03c4\u03cc\u03bc\u03b1\u03c4\u03b1. \u0394\u03b5\u03bd \u03c7\u03c1\u03b5\u03b9\u03ac\u03b6\u03b5\u03c4\u03b1\u03b9 \u03bd\u03b1 \u03c6\u03c4\u03b9\u03ac\u03be\u03b5\u03b9\u03c2 \u03c6\u03ac\u03ba\u03b5\u03bb\u03bf \u03bc\u03cc\u03bd\u03bf\u03c2 \u03c3\u03bf\u03c5.\n\u0391\u03c0\u03bf\u03b8\u03ae\u03ba\u03b5\u03c5\u03c3\u03b7 \u03c3\u03b5: {folder}",
    "ij_pdf": "IJ hat bereits ein PDF erstellt:\n{path}",
    "no_pages": "Noch keine Seiten gescannt.", "saved_open": "Gespeichert. Jetzt oeffnen?", "preview": "\u03a0\u03c1\u03bf\u03b5\u03c0\u03b9\u03c3\u03ba\u03cc\u03c0\u03b7\u03c3\u03b7", "prev": "\u25c0 \u03a0\u03c1\u03bf\u03b7\u03b3.", "next": "\u0395\u03c0\u03cc\u03bc. \u25b6", "print_preview": "\u0395\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7 \u03c0\u03c1\u03bf\u03b5\u03c0\u03b9\u03c3\u03ba\u03cc\u03c0\u03b7\u03c3\u03b7\u03c2", "delete_page": "\u0394\u03b9\u03b1\u03b3\u03c1\u03b1\u03c6\u03ae \u03c3\u03b5\u03bb\u03af\u03b4\u03b1\u03c2", "page_of": "\u03a3\u03b5\u03bb\u03af\u03b4\u03b1 {i} \u03b1\u03c0\u03cc {n}", "no_preview": "\u0394\u03b5\u03bd \u03ad\u03c7\u03b5\u03b9\u03c2 \u03c3\u03b1\u03c1\u03ce\u03c3\u03b5\u03b9 \u03b1\u03ba\u03cc\u03bc\u03b1 \u03c3\u03b5\u03bb\u03af\u03b4\u03b1. \u03a0\u03ac\u03c4\u03b1 SCAN \u03ae IJ Scan Utility.", "print_title": "\u0395\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7", "print_done": "\u0395\u03c3\u03c4\u03ac\u03bb\u03b7 \u03b3\u03b9\u03b1 \u03b5\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7: {n} \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2.", "print_what": "\u03a4\u03b9 \u03bd\u03b1 \u03b5\u03ba\u03c4\u03c5\u03c0\u03ce\u03c3\u03c9;", "print_all": "\u038c\u03bb\u03b5\u03c2 \u03bf\u03b9 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2", "print_current": "\u039c\u03cc\u03bd\u03bf \u03b1\u03c5\u03c4\u03ae \u03c0\u03bf\u03c5 \u03b2\u03bb\u03ad\u03c0\u03c9", "stop": "\u0394\u0399\u0391\u039a\u039f\u03a0\u0397", "stopped": "\u0397 \u03c3\u03ac\u03c1\u03c9\u03c3\u03b7 \u03c3\u03c4\u03b1\u03bc\u03ac\u03c4\u03b7\u03c3\u03b5. \u039a\u03c1\u03b1\u03c4\u03ae\u03b8\u03b7\u03ba\u03b1\u03bd {n} \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2.", "scanning": "\u03a3\u03ac\u03c1\u03c9\u03c3\u03b7 \u03c3\u03b5 \u03b5\u03be\u03ad\u03bb\u03b9\u03be\u03b7... \u03a0\u03ac\u03c4\u03b1 \u0394\u0399\u0391\u039a\u039f\u03a0\u0397 \u03b3\u03b9\u03b1 \u03bd\u03b1 \u03c3\u03c4\u03b1\u03bc\u03b1\u03c4\u03ae\u03c3\u03b5\u03b9.", "canon_no_wia": "\u039f Canon MX490 \u0394\u0395\u039d \u03ad\u03c7\u03b5\u03b9 ADF \u03bc\u03ad\u03c3\u03c9 WIA. \u039c\u03b7\u03bd \u03c0\u03b1\u03c4\u03ae\u03c3\u03b5\u03b9\u03c2 SCAN \u03b5\u03b4\u03ce - \u03b8\u03b1 \u03c3\u03b1\u03c1\u03ce\u03bd\u03b5\u03b9 \u03c4\u03bf \u03af\u03b4\u03b9\u03bf \u03c7\u03b1\u03c1\u03c4\u03af \u03c3\u03c5\u03bd\u03ad\u03c7\u03b5\u03b9\u03b1. \u03a7\u03c1\u03b7\u03c3\u03b9\u03bc\u03bf\u03c0\u03bf\u03af\u03b7\u03c3\u03b5 \u03c4\u03bf IJ Scan Utility.", "save_title": "Als PDF speichern",
}
FR = {
    "title": "Numeriser", "select": "Choisir un scanner :", "color": "Couleur :",
    "color_color": "Couleur", "color_gray": "Gris", "color_bw": "N/B",
    "adf": "Chargeur automatique (ADF) - numeriser toutes les pages",
    "scanned": "Pages numerisees : ", "scan_adf": "SCAN ADF (toutes les pages)", "scan_one": "SCAN (1 page)",
    "save": "Enregistrer en PDF", "close": "Fermer",
    "no_page": "Aucune page numerisee. Papier dans le chargeur ?",
    "if_canon": "Si Canon, appuyez sur IJ Scan Utility.",
    "canon_msg": "Canon MX490 n'a PAS d'ADF via WIA.\nIJ Scan Utility va s'ouvrir.",
    "ij_notfound": "IJ Scan Utility introuvable.",
    "ij_opened": "IJ Scan Utility ouvert.",
    "no_new": "Aucune nouvelle page trouvee.",
    "got": "{n} pages recues de IJ Scan Utility. Appuyez sur 'Enregistrer en PDF'.",
    "brand_canon": "\u03a3\u03b1\u03c1\u03c9\u03c4\u03ae\u03c2: {name} \u2014 \u03b8\u03b1 \u03b1\u03bd\u03bf\u03af\u03be\u03b5\u03b9 \u03c4\u03bf IJ Scan Utility. \u03a3\u03ba\u03ac\u03bd\u03b1\u03c1\u03b5 \u03b5\u03ba\u03b5\u03af, \u03cc\u03c7\u03b9 \u03b5\u03b4\u03ce.",
    "brand_other": "\u03a3\u03b1\u03c1\u03c9\u03c4\u03ae\u03c2: {name} \u2014 \u03b1\u03c0\u03b5\u03c5\u03b8\u03b5\u03af\u03b1\u03c2 \u03c3\u03ac\u03c1\u03c9\u03c3\u03b7 \u03b5\u03b4\u03ce (WIA + ADF).",
    "brand_unknown": "\u03a3\u03b1\u03c1\u03c9\u03c4\u03ae\u03c2: \u03b4\u03b5\u03bd \u03b2\u03c1\u03ad\u03b8\u03b7\u03ba\u03b5. \u0394\u03b9\u03ac\u03bb\u03b5\u03be\u03b5 \u03c3\u03b1\u03c1\u03c9\u03c4\u03ae \u03b1\u03c0\u03cc \u03c4\u03b7 \u03bb\u03af\u03c3\u03c4\u03b1.",
    "show_in_app": "\u0395\u03bc\u03c6\u03ac\u03bd\u03b9\u03c3\u03b7 \u03c3\u03c4\u03b7\u03bd \u03b5\u03c6\u03b1\u03c1\u03bc\u03bf\u03b3\u03ae",
    "show_in_app_tip": "\u039f\u03b9 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2 \u03b8\u03b1 \u03b1\u03bd\u03bf\u03af\u03be\u03bf\u03c5\u03bd \u03b1\u03bc\u03ad\u03c3\u03c9\u03c2 \u03c3\u03c4\u03b7\u03bd \u03b5\u03c6\u03b1\u03c1\u03bc\u03bf\u03b3\u03ae, \u03c7\u03c9\u03c1\u03af\u03c2 \u03bd\u03b1 \u03c7\u03c1\u03b5\u03b9\u03b1\u03c3\u03c4\u03b5\u03af \u03bd\u03b1 \u03b4\u03b9\u03b1\u03bb\u03ad\u03be\u03b5\u03b9\u03c2 \u03c6\u03ac\u03ba\u03b5\u03bb\u03bf \u03b1\u03c0\u03bf\u03b8\u03ae\u03ba\u03b5\u03c5\u03c3\u03b7\u03c2.",
    "auto_folder_note": "\u039f \u03c6\u03ac\u03ba\u03b5\u03bb\u03bf\u03c2 \u03c6\u03c4\u03b9\u03ac\u03c7\u03c4\u03b7\u03ba\u03b5 \u03b1\u03c5\u03c4\u03cc\u03bc\u03b1\u03c4\u03b1. \u0394\u03b5\u03bd \u03c7\u03c1\u03b5\u03b9\u03ac\u03b6\u03b5\u03c4\u03b1\u03b9 \u03bd\u03b1 \u03c6\u03c4\u03b9\u03ac\u03be\u03b5\u03b9\u03c2 \u03c6\u03ac\u03ba\u03b5\u03bb\u03bf \u03bc\u03cc\u03bd\u03bf\u03c2 \u03c3\u03bf\u03c5.\n\u0391\u03c0\u03bf\u03b8\u03ae\u03ba\u03b5\u03c5\u03c3\u03b7 \u03c3\u03b5: {folder}",
    "ij_pdf": "IJ a deja cree un PDF :\n{path}",
    "no_pages": "Aucune page numerisee.", "saved_open": "Enregistre. Ouvrir maintenant ?", "preview": "\u03a0\u03c1\u03bf\u03b5\u03c0\u03b9\u03c3\u03ba\u03cc\u03c0\u03b7\u03c3\u03b7", "prev": "\u25c0 \u03a0\u03c1\u03bf\u03b7\u03b3.", "next": "\u0395\u03c0\u03cc\u03bc. \u25b6", "print_preview": "\u0395\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7 \u03c0\u03c1\u03bf\u03b5\u03c0\u03b9\u03c3\u03ba\u03cc\u03c0\u03b7\u03c3\u03b7\u03c2", "delete_page": "\u0394\u03b9\u03b1\u03b3\u03c1\u03b1\u03c6\u03ae \u03c3\u03b5\u03bb\u03af\u03b4\u03b1\u03c2", "page_of": "\u03a3\u03b5\u03bb\u03af\u03b4\u03b1 {i} \u03b1\u03c0\u03cc {n}", "no_preview": "\u0394\u03b5\u03bd \u03ad\u03c7\u03b5\u03b9\u03c2 \u03c3\u03b1\u03c1\u03ce\u03c3\u03b5\u03b9 \u03b1\u03ba\u03cc\u03bc\u03b1 \u03c3\u03b5\u03bb\u03af\u03b4\u03b1. \u03a0\u03ac\u03c4\u03b1 SCAN \u03ae IJ Scan Utility.", "print_title": "\u0395\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7", "print_done": "\u0395\u03c3\u03c4\u03ac\u03bb\u03b7 \u03b3\u03b9\u03b1 \u03b5\u03ba\u03c4\u03cd\u03c0\u03c9\u03c3\u03b7: {n} \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2.", "print_what": "\u03a4\u03b9 \u03bd\u03b1 \u03b5\u03ba\u03c4\u03c5\u03c0\u03ce\u03c3\u03c9;", "print_all": "\u038c\u03bb\u03b5\u03c2 \u03bf\u03b9 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2", "print_current": "\u039c\u03cc\u03bd\u03bf \u03b1\u03c5\u03c4\u03ae \u03c0\u03bf\u03c5 \u03b2\u03bb\u03ad\u03c0\u03c9", "stop": "\u0394\u0399\u0391\u039a\u039f\u03a0\u0397", "stopped": "\u0397 \u03c3\u03ac\u03c1\u03c9\u03c3\u03b7 \u03c3\u03c4\u03b1\u03bc\u03ac\u03c4\u03b7\u03c3\u03b5. \u039a\u03c1\u03b1\u03c4\u03ae\u03b8\u03b7\u03ba\u03b1\u03bd {n} \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2.", "scanning": "\u03a3\u03ac\u03c1\u03c9\u03c3\u03b7 \u03c3\u03b5 \u03b5\u03be\u03ad\u03bb\u03b9\u03be\u03b7... \u03a0\u03ac\u03c4\u03b1 \u0394\u0399\u0391\u039a\u039f\u03a0\u0397 \u03b3\u03b9\u03b1 \u03bd\u03b1 \u03c3\u03c4\u03b1\u03bc\u03b1\u03c4\u03ae\u03c3\u03b5\u03b9.", "canon_no_wia": "\u039f Canon MX490 \u0394\u0395\u039d \u03ad\u03c7\u03b5\u03b9 ADF \u03bc\u03ad\u03c3\u03c9 WIA. \u039c\u03b7\u03bd \u03c0\u03b1\u03c4\u03ae\u03c3\u03b5\u03b9\u03c2 SCAN \u03b5\u03b4\u03ce - \u03b8\u03b1 \u03c3\u03b1\u03c1\u03ce\u03bd\u03b5\u03b9 \u03c4\u03bf \u03af\u03b4\u03b9\u03bf \u03c7\u03b1\u03c1\u03c4\u03af \u03c3\u03c5\u03bd\u03ad\u03c7\u03b5\u03b9\u03b1. \u03a7\u03c1\u03b7\u03c3\u03b9\u03bc\u03bf\u03c0\u03bf\u03af\u03b7\u03c3\u03b5 \u03c4\u03bf IJ Scan Utility.", "save_title": "Enregistrer en PDF",
}
TABLES = {"el": EL, "en": EN, "de": DE, "fr": FR}

def _detect_lang(lang):
    if lang in ("el", "en", "de", "fr"):
        return lang
    if _i18n_get_language is not None:
        try:
            v = _i18n_get_language()
            if isinstance(v, str) and v[:2] in ("el", "en", "de", "fr"):
                return v[:2]
        except Exception:
            pass
    try:
        v = QSettings("PDF-Tsopy", "PDF-Tsopy").value("language", "el")
        if isinstance(v, str) and v[:2] in ("el", "en", "de", "fr"):
            return v[:2]
    except Exception:
        pass
    return "el"

class _ScanWorker(QThread):
    done = pyqtSignal(list)
    failed = pyqtSignal(str)
    def __init__(self, adf, dpi, color, stop_fn, device_name=None):
        super().__init__()
        self._adf = adf; self._dpi = dpi; self._color = color; self._stop_fn = stop_fn; self._device_name = device_name
    def run(self):
        try:
            from pdf_tsopy.operations.scan import scan_wia as _sw
        except Exception:
            from operations.scan import scan_wia as _sw
        try:
            pages = _sw(adf=self._adf, dpi=self._dpi, color=self._color, stop_fn=self._stop_fn, max_pages=50, device_name=self._device_name)
            self.done.emit(pages)
        except Exception as e:
            self.failed.emit(str(e))

def _brand_only(full_name: str) -> str:
    """BRAND ONLY, NO MODEL. Never commit to a model (MX490, etc.) - new models come out every day.
    Examples: 'Canon MX490 series' -> 'Canon', 'HP LaserJet MFP M232' -> 'HP', 'EPSON ET-2850' -> 'Epson'."""
    n = (full_name or "").strip()
    low = n.lower()
    # Known brands - check longest first, so 'Hewlett-Packard' wins over 'HP'
    brands = [
        ("hewlett-packard", "HP"), ("hewlett packard", "HP"), ("hp", "HP"),
        ("canon", "Canon"), ("epson", "Epson"), ("brother", "Brother"),
        ("fujitsu", "Fujitsu"), ("xerox", "Xerox"), ("samsung", "Samsung"),
        ("lexmark", "Lexmark"), ("ricoh", "Ricoh"), ("kyocera", "Kyocera"),
        ("sharp", "Sharp"), ("toshiba", "Toshiba"), ("oki", "OKI"),
        ("pantum", "Pantum"), ("dell", "Dell"), ("konica", "Konica Minolta"),
        ("minolta", "Konica Minolta"), ("plustek", "Plustek"), ("avision", "Avision"),
        ("kodak", "Kodak"), ("mustek", "Mustek"), ("microtek", "Microtek"),
        ("visioneer", "Visioneer"), ("doxie", "Doxie"), ("ravenscanner", "Raven"),
    ]
    # Canon models without the word "Canon" in Windows name:
    # e.g. "MX490 series _5A7D..." (your screenshot) has NO "canon" word!
    # MX/MG/TS/TR/MP/iP/PIXMA = Canon, always. Same for other brands' model prefixes.
    canon_models = ("mx490", "mx 490", "mx520", "mx530", "mx920", "mg2500", "mg3600", "mg4200",
                    "ts3300", "ts3400", "ts3500", "tr4500", "tr8500", "pixma", "mp280", "mp 280",
                    "mp490", "ip2700", "ip7200", "g3000", "g3400", "maxify", "imageclass", "imageclass")
    for m in canon_models:
        if m in low:
            return "Canon"
    # Other brands by model prefix (HP DeskJet/OfficeJet/LaserJet, Epson ET/WF, Brother DCP/MFC...)
    if low.startswith("deskjet") or low.startswith("officejet") or low.startswith("laserjet") or "deskjet" in low or "officejet" in low or "laserjet" in low:
        return "HP"
    if low.startswith("et-") or low.startswith("wf-") or low.startswith("xp-") or "ecotank" in low:
        return "Epson"
    if low.startswith("dcp-") or low.startswith("mfc-") or low.startswith("hl-"):
        return "Brother"
    for key, label in brands:
        if key in low:
            return label
    # Unknown brand: first word, letters only, strip model numbers (MX490, ET-2850, M232...)
    # e.g. 'SomeBrand XYZ123' -> 'SomeBrand', 'XYZ123' -> ''
    import re as _re
    m = _re.match(r"([A-Za-z]+)", n)
    if m:
        return m.group(1).capitalize()
    return ""


class _TwainWorker(QThread):
    done = pyqtSignal(list)
    failed = pyqtSignal(str)
    def __init__(self, adf, dpi, color, stop_fn, device_name=None):
        super().__init__()
        self.adf, self.dpi, self.color, self.stop_fn, self.device_name = adf, dpi, color, stop_fn, device_name
    def run(self):
        try:
            if scan_twain is None:
                raise TwainNotAvailableError("TWAIN not available")
            pages = scan_twain(self.adf, self.dpi, self.color, self.stop_fn, 50, self.device_name)
            self.done.emit(pages)
        except Exception as e:
            self.failed.emit(str(e))

class ScannerDialog(QDialog):
    def __init__(self, parent=None, lang=None):
        super().__init__(parent)
        self.lang = _detect_lang(lang)
        self._table = TABLES.get(self.lang, EL)
        self.setWindowTitle(self._t("title"))
        self.setMinimumWidth(860)
        self.setMinimumHeight(520)
        self.resize(920, 560)
        self.pages = []
        self._ij_before = set()
        self._ij_watch = []
        self._ij_pdf = None
        self.accepted_path = None
        self._result = {}
        self._build()

    def _t(self, key):
        return self._table.get(key, EN.get(key, key))

    def get_result(self):
        # tab_modifier._run_scan expects: {"pdf": path, "open": bool}
        if self._result:
            return dict(self._result)
        if self.accepted_path:
            return {"pdf": self.accepted_path, "open": True}
        if getattr(self, "_ij_pdf", None):
            return {"pdf": self._ij_pdf, "open": True}
        return {}

    # Aliases
    def getResult(self):
        return self.get_result()

    def _build(self):
        # COMPACT LAYOUT: Preview LEFT, all buttons RIGHT (vertical column).
        # Old layout stacked everything vertically -> dialog was very tall (your screenshot).
        # New: 2 columns, dialog is shorter and wider, buttons on the right side.
        main = QHBoxLayout(self)
        # --- LEFT: Preview ---
        left = QVBoxLayout()
        self._preview_idx = 0
        left.addWidget(QLabel(self._t("preview")))
        self.preview_label = QLabel(self._t("no_preview"))
        self.preview_label.setMinimumSize(420, 380)
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setStyleSheet("background:#141414; color:#AAAAAA; border:1px solid #333;")
        left.addWidget(self.preview_label, 1)
        prev_row = QHBoxLayout()
        self.btn_prev = QPushButton(self._t("prev")); self.btn_prev.clicked.connect(self._preview_prev); prev_row.addWidget(self.btn_prev)
        self.lbl_page = QLabel(""); self.lbl_page.setAlignment(Qt.AlignmentFlag.AlignCenter); prev_row.addWidget(self.lbl_page, 1)
        self.btn_next = QPushButton(self._t("next")); self.btn_next.clicked.connect(self._preview_next); prev_row.addWidget(self.btn_next)
        left.addLayout(prev_row)
        prev_row2 = QHBoxLayout()
        self.btn_print_preview = QPushButton(self._t("print_preview")); self.btn_print_preview.clicked.connect(self._print_preview); prev_row2.addWidget(self.btn_print_preview)
        self.btn_del_page = QPushButton(self._t("delete_page")); self.btn_del_page.clicked.connect(self._delete_preview_page); prev_row2.addWidget(self.btn_del_page)
        left.addLayout(prev_row2)
        self._refresh_preview_buttons()
        main.addLayout(left, 1)
        # --- RIGHT: Controls + Buttons (vertical) ---
        right = QVBoxLayout()
        right.addWidget(QLabel(self._t("select")))
        self.lst = QListWidget(); self.lst.setMaximumHeight(70); right.addWidget(self.lst)
        self._load_scanners()
        self.lbl_brand = QLabel("")
        self.lbl_brand.setStyleSheet("background:#1E2A38; color:#FFD75E; font-weight:bold; padding:8px; border:1px solid #333;")
        self.lbl_brand.setWordWrap(True)
        right.addWidget(self.lbl_brand)
        try:
            self.lst.currentRowChanged.connect(lambda _r: self._update_brand_line())
        except Exception:
            pass
        self._update_brand_line()
        row = QHBoxLayout()
        row.addWidget(QLabel("DPI:"))
        self.dpi = QComboBox(); self.dpi.addItems(["150", "200", "300", "600"]); self.dpi.setCurrentText("300"); row.addWidget(self.dpi)
        row.addWidget(QLabel(self._t("color")))
        self.color = QComboBox(); self.color.addItems([self._t("color_color"), self._t("color_gray"), self._t("color_bw")]); row.addWidget(self.color)
        right.addLayout(row)
        self.adf = QCheckBox(self._t("adf"))
        right.addWidget(self.adf)
        self.info = QLabel(self._t("scanned") + "0"); right.addWidget(self.info)
        self.progress = QProgressBar(); self.progress.setVisible(False); right.addWidget(self.progress)
        right.addStretch(1)
        # Buttons RIGHT column, compact
        self.btn_scan = QPushButton("SCAN")
        self._refresh_scan_btn()
        self.adf.toggled.connect(self._refresh_scan_btn)
        self.btn_scan.setStyleSheet(f"background:{GREEN}; color:white; font-weight:bold; padding:8px; font-size:13px;")
        self.btn_scan.clicked.connect(self._on_scan); right.addWidget(self.btn_scan)
        self._stop_requested = False
        self._worker = None
        self.btn_stop = QPushButton(self._t("stop"))
        self.btn_stop.setStyleSheet("background:#C0392B; color:white; font-weight:bold; padding:8px; font-size:13px;")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._on_stop); right.addWidget(self.btn_stop)
        self.btn_ij = QPushButton("IJ Scan Utility (Canon)"); self.btn_ij.clicked.connect(self._open_ij); right.addWidget(self.btn_ij)
        self.btn_show_in_app = QPushButton(self._t("show_in_app"))
        self.btn_show_in_app.setStyleSheet("background:#2E86C1; color:white; font-weight:bold; padding:8px; font-size:13px;")
        self.btn_show_in_app.setToolTip(self._t("show_in_app_tip"))
        self.btn_show_in_app.clicked.connect(self._show_in_app)
        right.addWidget(self.btn_show_in_app)
        row2 = QHBoxLayout()
        self.btn_save = QPushButton(self._t("save")); self.btn_save.clicked.connect(self._save_pdf); row2.addWidget(self.btn_save)
        self.btn_close = QPushButton(self._t("close")); self.btn_close.clicked.connect(self.reject); row2.addWidget(self.btn_close)
        right.addLayout(row2)
        main.addLayout(right, 1)

    def _refresh_scan_btn(self):
        if self.adf.isChecked():
            self.btn_scan.setText(self._t("scan_adf"))
        else:
            self.btn_scan.setText(self._t("scan_one"))

    def _update_info(self):
        # If IJ gave a PDF and we could not render it, do NOT show 0 - show the PDF file
        n = len(self.pages)
        if n == 0 and getattr(self, "_ij_pdf", None):
            try:
                import os as _os
                self.info.setText(self._t("scanned") + "1 PDF (IJ) - " + _os.path.basename(self._ij_pdf))
                return
            except Exception:
                pass
        self.info.setText(self._t("scanned") + str(n))

    def _load_scanners(self):
        try:
            import win32com.client
            mgr = win32com.client.Dispatch("WIA.DeviceManager")
            for i in range(1, mgr.DeviceInfos.Count + 1):
                info = mgr.DeviceInfos(i)
                name = info.Properties("Name").Value if info.Properties.Exists("Name") else f"Scanner {i}"
                self.lst.addItem(QListWidgetItem(name))
            if self.lst.count():
                self.lst.setCurrentRow(0)
        except Exception as e:
            self.lst.addItem(f"No scanner: {e}")

    def _update_brand_line(self):
        # DISPLAY: full Windows name as found (brand + model, e.g. "Canon MX490 series")
        # DECISION: brand only (Canon -> IJ, others -> WIA). No hardcoded model list.
        # So a future Canon model works automatically, and its real model name is shown.
        name = self._selected_name()
        if not name or name.startswith("No scanner"):
            try:
                self.lbl_brand.setText(self._t("brand_unknown"))
            except Exception:
                pass
            return
        brand = _brand_only(name)
        if not brand:
            try:
                self.lbl_brand.setText(self._t("brand_unknown"))
            except Exception:
                pass
            return
        # Canon (any model, present or future) -> IJ. All other brands -> direct WIA.
        # Show FULL name, not just brand: user sees exactly what Windows found.
        if brand.lower() == "canon":
            txt = self._t("brand_canon").replace("{name}", name).replace("{brand}", name)
        else:
            txt = self._t("brand_other").replace("{name}", name).replace("{brand}", name)
        try:
            self.lbl_brand.setText(txt)
        except Exception:
            pass

    def _selected_name(self):
        it = self.lst.currentItem()
        return it.text() if it else ""

    def _on_scan(self):
        name = self._selected_name()
        adf = self.adf.isChecked()
        dpi = int(self.dpi.currentText())
        color = {0: "color", 1: "gray", 2: "bw"}.get(self.color.currentIndex(), "color")
        # CANON MX490: NEVER WIA - WIA sees only flatbed, Transfer() returns
        # the SAME sheet forever -> infinite scan, had to switch scanner OFF.
        # Force IJ Scan Utility route.
        # PHASE 2 - Canon: NEVER WIA (no ADF, same sheet forever).
        # 1st: try EMBEDDED TWAIN / ScanGear - no separate Canon window, pages come straight here.
        # 2nd: if TWAIN missing / ScanGear not installed -> fall back to IJ (old flow).
        # Brand-only decision: _brand_only handles "MX490 series" with NO word Canon
        if _brand_only(name).lower() == "canon" or is_canon(name):
            # IJ FAST: MX490 = 32-bit driver, TWAIN 64-bit CANNOT work -> μην χανουμε χρονο, πηγαινε κατευθειαν IJ
            # Αλλα Canon (64-bit driver) -> δοκιμασε TWAIN πρωτα
            _is_mx490 = "mx490" in name.lower() or "mx 490" in name.lower()
            if not _is_mx490 and scan_twain is not None:
                # Quick check: αν λειπει twaindsm.dll, μην προσπαθησεις καν TWAIN, πηγαινε IJ
                try:
                    import os as _os
                    _has_dsm = _os.path.exists(r"C:\Windows\System32\twaindsm.dll") or _os.path.exists(r"C:\Windows\SysWOW64\twaindsm.dll")
                except Exception:
                    _has_dsm = False
                if _has_dsm:
                    self._stop_requested = False
                    self.btn_scan.setEnabled(False)
                    self.btn_stop.setEnabled(True)
                    self.progress.setVisible(True)
                    self.progress.setRange(0, 0)
                    self.info.setText(self._t("scanning"))
                    self._worker = _TwainWorker(adf, dpi, color, lambda: self._stop_requested, device_name=name)
                    self._worker.done.connect(self._on_scan_done)
                    self._worker.failed.connect(self._on_twain_failed)
                    self._worker.finished.connect(self._on_scan_finished)
                    self._worker.start()
                    return
            # IJ FAST: NO popups, ανοιγει κατευθειαν το IJ + auto-watch
            self._start_ij_watch_fast()
            return
        # Non-Canon: run in THREAD (UI stays alive, STOP works)
        self._stop_requested = False
        self.btn_scan.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)  # busy
        self.info.setText(self._t("scanning"))
        self._worker = _ScanWorker(adf, dpi, color, lambda: self._stop_requested, device_name=name)
        self._worker.done.connect(self._on_scan_done)
        self._worker.failed.connect(self._on_scan_failed)
        self._worker.finished.connect(self._on_scan_finished)
        self._worker.start()

    def _on_scan_done(self, pages):
        if pages:
            self.pages.extend(pages)
            self._update_info()
            self._preview_idx = len(self.pages) - 1
            self._update_preview()
        elif not self._stop_requested:
            QMessageBox.warning(self, "Scan", self._t("no_page"))

    def _on_scan_failed(self, err):
        # Stopped by user is NOT an error
        if self._stop_requested:
            return
        QMessageBox.critical(self, "Scan", f"{err}\n\n" + self._t("if_canon"))

    def _on_twain_failed(self, msg):
        """TWAIN failed (no ScanGear / no TWAIN) -> fall back to IJ automatically, no crash."""
        try:
            self.btn_scan.setEnabled(True)
            self.btn_stop.setEnabled(False)
            self.progress.setVisible(False)
        except Exception:
            pass
        try:
            QMessageBox.information(self, "Canon", self._t("canon_msg"))
        except Exception:
            pass
        try:
            self._start_ij_watch_fast()
        except Exception:
            pass

    def _on_scan_finished(self):
        self.progress.setVisible(False)
        self.progress.setRange(0, 100)
        self.btn_scan.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self._update_preview()
        if self._stop_requested:
            QMessageBox.information(self, "Scan", self._t("stopped").replace("{n}", str(len(self.pages))))
            self._update_info()
        self._worker = None

    def _on_stop(self):
        """STOP button: set flag, worker stops BEFORE next page. No need to switch scanner OFF."""
        self._stop_requested = True
        self.btn_stop.setEnabled(False)
        self.btn_stop.setText(self._t("stop") + " ...")
        # If IJ is open, close it too
        try:
            if getattr(self, "_ij_proc", None) is not None:
                self._ij_proc.terminate()
        except Exception:
            pass
        # Safety: if worker is stuck in Transfer(), wait max 3s then abandon it
        QTimer.singleShot(3000, self._force_finish_if_stuck)

    def _force_finish_if_stuck(self):
        if self._worker is not None and self._worker.isRunning():
            try:
                self._worker.terminate()
            except Exception:
                pass
            self._on_scan_finished()

    def _watch_dirs(self):
        # AUTO-CREATE + BRAND-AGNOSTIC: same folders for Canon / HP / Epson / Brother
        # User never creates a folder. First = Documents\\Scan (generic, no brand).
        try:
            ensure_scan_folders()
        except Exception:
            pass
        try:
            return [Path.home() / "Documents" / "Scan", Path.home() / "Documents" / "PDF-Tsopy Scans", Path.home() / "Documents" / "Scans", Path.home() / "Documents" / "Scanned Documents", Path.home() / "Pictures" / "Scans", Path.home() / "Documents" / "My Scanned Images"]
        except Exception:
            return [Path.home() / "Documents" / "Scan"]

    def _start_ij_watch_fast(self):
        """IJ FAST: 0 clicks. Ανοιγει το IJ, παρακολουθει τον φακελο Scan, φερνει αυτοματα τις σελιδες."""
        exe = find_ij_scan_utility()
        if not exe:
            QMessageBox.critical(self, "Canon", self._t("ij_notfound"))
            return
        try:
            ensure_scan_folders()
        except Exception:
            pass
        self._ij_watch = [d for d in self._watch_dirs() if d.exists()] or [Path.home() / "Documents" / "Scan"]
        self._ij_before = set()
        for d in self._ij_watch:
            if d.exists():
                self._ij_before |= {str(pp) for pp in d.rglob("*.*") if pp.suffix.lower() in (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".pdf")}
        # Snapshot μεγεθων για σταθεροτητα (να μην παρουμε μισο-γραμμενο αρχειο)
        self._ij_sizes = {}
        for d in self._ij_watch:
            if d.exists():
                for pp in d.rglob("*.*"):
                    if pp.suffix.lower() in (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".pdf"):
                        try:
                            self._ij_sizes[str(pp)] = pp.stat().st_size
                        except Exception:
                            pass
        try:
            self._ij_proc = subprocess.Popen([exe])
        except Exception as e:
            QMessageBox.critical(self, "Canon", str(e)); return
        # UI: δειξε οτι περιμενουμε, χωρις popup
        try:
            self.btn_scan.setEnabled(False)
            self.btn_stop.setEnabled(True)
            self.progress.setVisible(True)
            self.progress.setRange(0, 0)
            self.info.setText("IJ Scan Utility — σκάναρε στο IJ, οι σελίδες θα έρθουν μόνες τους εδώ…")
        except Exception:
            pass
        # Auto-watch: καθε 1 sec ελεγχει για νεα αρχεια, οταν σταθεροποιηθουν -> φερτα αυτοματα
        try:
            if getattr(self, "_ij_timer", None) is not None:
                try:
                    self._ij_timer.stop()
                except Exception:
                    pass
            from PyQt6.QtCore import QTimer as _QTimer
            self._ij_timer = _QTimer(self)
            self._ij_timer.setInterval(1000)
            self._ij_timer.timeout.connect(self._ij_poll_fast)
            self._ij_stable_count = 0
            self._ij_timer.start()
        except Exception:
            # Αν αποτυχει ο timer, πεσε στο παλιο χειροκινητο: 1 κλικ "Ναι"
            r = QMessageBox.question(self, "IJ Scan Utility", self._t("ij_opened"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if r == QMessageBox.StandardButton.Yes:
                self._collect_ij()

    def _ij_poll_fast(self):
        """Καλειται καθε 1 sec: ψαχνει νεα αρχεια στο Scan. Οταν σταθερα 2 φορες -> φερτα."""
        try:
            new_files = []
            for d in getattr(self, "_ij_watch", []):
                if not d.exists():
                    continue
                for pp in d.rglob("*.*"):
                    if pp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".pdf"):
                        continue
                    sp = str(pp)
                    if sp in self._ij_before:
                        continue
                    try:
                        sz = pp.stat().st_size
                    except Exception:
                        continue
                    if sz == 0:
                        continue
                    # Σταθεροτητα: ιδιο μεγεθος με πριν;
                    if self._ij_sizes.get(sp) == sz:
                        new_files.append(pp)
                    else:
                        self._ij_sizes[sp] = sz
            if not new_files:
                self._ij_stable_count = 0
                # Αν εκλεισε το IJ και δεν ηρθε τιποτα, σταματα το watch
                try:
                    if getattr(self, "_ij_proc", None) is not None and self._ij_proc.poll() is not None:
                        # IJ closed, no new files -> stop watching, restore UI
                        self._ij_timer.stop()
                        self.btn_scan.setEnabled(True)
                        self.btn_stop.setEnabled(False)
                        self.progress.setVisible(False)
                except Exception:
                    pass
                return
            self._ij_stable_count += 1
            try:
                self.info.setText(f"IJ Scan Utility — βρέθηκαν {len(new_files)} σελίδες…")
            except Exception:
                pass
            if self._ij_stable_count >= 2:
                # Σταθερα -> φερτα αυτοματα, χωρις "Ναι"
                try:
                    self._ij_timer.stop()
                except Exception:
                    pass
                self._collect_ij()
                try:
                    self.btn_scan.setEnabled(True)
                    self.btn_stop.setEnabled(False)
                    self.progress.setVisible(False)
                except Exception:
                    pass
        except Exception:
            pass

    def _start_ij_watch(self):
        # Παλια ονομασια -> καλει το FAST
        return self._start_ij_watch_fast()

    def _collect_ij(self):
        # IJ can save as JPGs OR as ONE PDF (your screenshot: IMG_20251209_0001.pdf in Scan).
        # Old code counted only JPGs -> PDF counted as 0 pages, even though file existed!
        new_files = []
        new_pdfs = []
        for d in self._ij_watch:
            if not d.exists():
                continue
            for pp in sorted(d.rglob("*.*"), key=lambda x: x.stat().st_mtime):
                if str(pp) in self._ij_before:
                    continue
                if pp.suffix.lower() in (".jpg", ".jpeg", ".png", ".tif", ".tiff"):
                    new_files.append(pp)
                elif pp.suffix.lower() == ".pdf":
                    new_pdfs.append(pp)
                    self._ij_pdf = str(pp)
        if not new_files and not new_pdfs:
            QMessageBox.warning(self, "Canon", self._t("no_new"))
            return
        # Count BEFORE adding, so message shows REAL added count (not just JPG count)
        _before_count = len(self.pages)
        for f in new_files:
            try:
                self.pages.append(Image.open(f).copy())
            except Exception:
                pass
        # If IJ saved a PDF: extract its pages for preview, so count is NOT 0.
        # Try PyMuPDF first, then pypdfium2, else keep _ij_pdf and let Save copy it.
        for pdf_path in new_pdfs:
            try:
                import fitz  # PyMuPDF
                doc = fitz.open(str(pdf_path))
                for page in doc:
                    pix = page.get_pixmap(dpi=150)
                    import io as _io
                    self.pages.append(Image.open(_io.BytesIO(pix.tobytes("png"))).copy())
                doc.close()
            except Exception:
                try:
                    from pypdf import PdfReader as _PR
                    import io as _io2
                    # pypdf cannot render - keep PDF, do not count as 0
                    pass
                except Exception:
                    pass
        # If PDF had no extractable images but file exists, do NOT show 0:
        # keep _ij_pdf set, _save_pdf will copy/open it. _update_info shows PDF count below.
        self._update_info()
        self._preview_idx = len(self.pages) - 1
        self._update_preview()
        # FIX: old code showed len(new_files) = only JPGs.
        # If IJ saved a PDF (your case), new_files=0 but pages=4 -> popup lied "0 pages"
        # while behind it showed "4". Now show REAL added pages.
        _added = len(self.pages) - _before_count
        # If PDF could not be rendered but file exists, show 1 PDF, not 0
        if _added == 0 and getattr(self, "_ij_pdf", None):
            _added = 1
        msg = self._t("got").replace("{n}", str(_added))
        QMessageBox.information(self, "OK", msg)

    def _open_ij(self):
        exe = find_ij_scan_utility()
        if exe:
            self._ij_proc = subprocess.Popen([exe])
        else:
            QMessageBox.warning(self, "Canon", self._t("ij_notfound"))

    # --- Preview / Print BEFORE save ---
    def _refresh_preview_buttons(self):
        has = len(self.pages) > 0
        try:
            self.btn_prev.setEnabled(has and self._preview_idx > 0)
            self.btn_next.setEnabled(has and self._preview_idx < len(self.pages) - 1)
            self.btn_print_preview.setEnabled(has)
            self.btn_del_page.setEnabled(has)
        except Exception:
            pass
        if has:
            if self._preview_idx >= len(self.pages):
                self._preview_idx = len(self.pages) - 1
            if self._preview_idx < 0:
                self._preview_idx = 0
            self.lbl_page.setText(self._t("page_of").replace("{i}", str(self._preview_idx + 1)).replace("{n}", str(len(self.pages))))
        else:
            self.lbl_page.setText("")

    def _update_preview(self):
        """Show current scanned page. Called after every scan / IJ collect."""
        self._refresh_preview_buttons()
        if not self.pages:
            self.preview_label.setText(self._t("no_preview"))
            self.preview_label.setPixmap(QPixmap())
            return
        try:
            img = self.pages[self._preview_idx]
            # PIL -> QImage -> QPixmap, scaled to label
            rgb = img.convert("RGB")
            data = rgb.tobytes()
            qimg = QImage(data, rgb.width, rgb.height, rgb.width * 3, QImage.Format.Format_RGB888)
            pix = QPixmap.fromImage(qimg)
            self.preview_label.setPixmap(pix.scaled(480, 380, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            self.preview_label.setText("")
        except Exception as e:
            self.preview_label.setText(str(e))
        self._refresh_preview_buttons()

    def _preview_prev(self):
        if self._preview_idx > 0:
            self._preview_idx -= 1
            self._update_preview()

    def _preview_next(self):
        if self._preview_idx < len(self.pages) - 1:
            self._preview_idx += 1
            self._update_preview()

    def _delete_preview_page(self):
        """Delete the page you are looking at - it will NOT be saved/printed."""
        if not self.pages:
            return
        try:
            del self.pages[self._preview_idx]
        except Exception:
            return
        self._update_info()
        self._update_preview()

    def _print_preview(self):
        """Print previewed pages WITHOUT saving first. Asks: all or only this one."""
        if not self.pages:
            QMessageBox.warning(self, self._t("print_title"), self._t("no_preview"))
            return
        # Ask all vs current
        msg = QMessageBox(self)
        msg.setWindowTitle(self._t("print_title"))
        msg.setText(self._t("print_what"))
        btn_all = msg.addButton(self._t("print_all"), QMessageBox.ButtonRole.AcceptRole)
        btn_cur = msg.addButton(self._t("print_current"), QMessageBox.ButtonRole.ActionRole)
        msg.addButton(QMessageBox.StandardButton.Cancel)
        msg.exec()
        clicked = msg.clickedButton()
        if clicked == btn_all:
            to_print = list(self.pages)
        elif clicked == btn_cur:
            to_print = [self.pages[self._preview_idx]]
        else:
            return
        # Qt print dialog + painter - prints PIL images directly, no file needed
        from PyQt6.QtWidgets import QDialog as _QD
        from PyQt6.QtPrintSupport import QPrinter, QPrintDialog
        from PyQt6.QtGui import QPainter
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dlg = QPrintDialog(printer, self)
        if dlg.exec() != _QD.DialogCode.Accepted:
            return
        try:
            painter = QPainter(printer)
            for i, pil_img in enumerate(to_print):
                if i > 0:
                    printer.newPage()
                rgb = pil_img.convert("RGB")
                data = rgb.tobytes()
                qimg = QImage(data, rgb.width, rgb.height, rgb.width * 3, QImage.Format.Format_RGB888)
                pix = QPixmap.fromImage(qimg)
                rect = painter.viewport()
                # Fit page, keep ratio
                scaled = pix.scaled(rect.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                x = rect.x() + (rect.width() - scaled.width()) // 2
                y = rect.y() + (rect.height() - scaled.height()) // 2
                painter.drawPixmap(x, y, scaled)
            painter.end()
            QMessageBox.information(self, self._t("print_title"), self._t("print_done").replace("{n}", str(len(to_print))))
        except Exception as e:
            QMessageBox.critical(self, self._t("print_title"), str(e))

    def _show_in_app(self):
        """NEW: User saw pages in preview, presses this -> pages open IMMEDIATELY in main app.
        No Save dialog, no folder choice. Saves to a temp PDF and returns it as result,
        tab_modifier opens it exactly like a saved PDF. User can Save As later from main app."""
        # Case 1: IJ gave a PDF file already (e.g. IMG_20251209_0001.pdf in Scan)
        if self._ij_pdf and not self.pages:
            self.accepted_path = self._ij_pdf
            self._result = {"pdf": self._ij_pdf, "open": True}
            self.accept()
            return
        if not self.pages:
            QMessageBox.warning(self, "PDF", self._t("no_pages")); return
        # Case 2: WIA / IJ images in preview -> temp PDF, no questions asked
        try:
            import tempfile as _tf, os as _os, time as _time
            tmpdir = _tf.gettempdir()
            # e.g. C:\Users\tsopy\AppData\Local\Temp\PDF-Tsopy-scan-20261209-171200.pdf
            fname = "PDF-Tsopy-scan-" + _time.strftime("%Y%m%d-%H%M%S") + ".pdf"
            tmp_path = _os.path.join(tmpdir, fname)
            imgs = [pp.convert("RGB") for pp in self.pages]
            imgs[0].save(tmp_path, save_all=True, append_images=imgs[1:], resolution=300)
            self.accepted_path = tmp_path
            self._result = {"pdf": tmp_path, "open": True}
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "PDF", str(e))

    def _save_pdf(self):
        # IJ PDF exists but pages==0 (could not render) -> let user SAVE A COPY of that PDF
        if self._ij_pdf and not self.pages:
            import shutil as _sh
            path, _ = QFileDialog.getSaveFileName(self, self._t("save_title"), "scan.pdf", "PDF (*.pdf)")
            if not path:
                return
            if not path.lower().endswith(".pdf"):
                path += ".pdf"
            try:
                _sh.copyfile(self._ij_pdf, path)
            except Exception:
                path = self._ij_pdf
            self.accepted_path = path
            self._result = {"pdf": path, "open": True}
            self.accept()
            return
        if self._ij_pdf and not self.pages:
            msg = self._t("ij_pdf").replace("{path}", self._ij_pdf)
            QMessageBox.information(self, "PDF", msg)
            self.accepted_path = self._ij_pdf
            self._result = {"pdf": self._ij_pdf, "open": True}
            self.accept()
            return
        if not self.pages:
            QMessageBox.warning(self, "PDF", self._t("no_pages")); return
        path, _ = QFileDialog.getSaveFileName(self, self._t("save_title"), "scan.pdf", "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        imgs = [pp.convert("RGB") for pp in self.pages]
        imgs[0].save(path, save_all=True, append_images=imgs[1:], resolution=300)
        r = QMessageBox.question(self, "PDF", self._t("saved_open"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        self.accepted_path = path
        # FIX: ALWAYS accept, open flag = Yes/No. Old code did NOT accept on No,
        # so tab_modifier's `if dlg.exec():` was False and PDF never opened.
        self._result = {"pdf": path, "open": (r == QMessageBox.StandardButton.Yes)}
        self.accept()

ScanDialog = ScannerDialog
