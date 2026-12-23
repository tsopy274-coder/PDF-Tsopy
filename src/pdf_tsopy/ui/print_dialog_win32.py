# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Λίστα εκτυπωτών: win32print όταν υπάρχει, αλλιώς Qt. Δεν ρίχνει ποτέ εξαίρεση."""
from __future__ import annotations


def _qt_printers() -> list[str]:
    try:
        from PyQt6.QtPrintSupport import QPrinterInfo
        return [p.printerName() for p in QPrinterInfo.availablePrinters()]
    except Exception:
        return []


def list_printers() -> list[str]:
    try:
        import win32print  # type: ignore
        flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
        names = [p[2] for p in win32print.EnumPrinters(flags)]
        if names:
            return names
    except Exception:
        pass
    return _qt_printers()


def default_printer() -> str:
    try:
        import win32print  # type: ignore
        name = win32print.GetDefaultPrinter()
        if name:
            return name
    except Exception:
        pass
    try:
        from PyQt6.QtPrintSupport import QPrinterInfo
        name = QPrinterInfo.defaultPrinter().printerName()
        if name:
            return name
    except Exception:
        pass
    names = list_printers()
    return names[0] if names else ""
