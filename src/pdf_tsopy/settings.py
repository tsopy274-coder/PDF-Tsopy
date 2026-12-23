# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Ρυθμίσεις της εφαρμογής PDF-Tsopy, αποθηκευμένες μέσω QSettings."""

import sys

from PyQt6.QtCore import QSettings

from pdf_tsopy import network

_KEY_BLOCKED = "network/blocked"
_KEY_STARTUP_CHECK = "network/check_updates_on_startup"
_KEY_OCR_DPI = "ocr/dpi"
_KEY_CVE_IGNORED = "cve/ignored"


def _settings() -> QSettings:
    """Επιστρέφει νέο αντικείμενο QSettings για την εφαρμογή."""
    return QSettings("Bit-Scripts", "PDF-Tsopy")


def network_blocked() -> bool:
    """Δείχνει αν η πρόσβαση στο δίκτυο είναι αποκλεισμένη (προεπιλογή: όχι)."""
    return _settings().value(_KEY_BLOCKED, False, type=bool)


def set_network_blocked(blocked: bool) -> None:
    """Αποθηκεύει τον αποκλεισμό δικτύου και τον εφαρμόζει αμέσως."""
    _settings().setValue(_KEY_BLOCKED, bool(blocked))
    network.set_blocked(blocked)


def startup_update_check() -> bool:
    """Δείχνει αν γίνεται έλεγχος ενημερώσεων στην εκκίνηση (προεπιλογή μόνο στα Windows)."""
    default = sys.platform == "win32"
    return _settings().value(_KEY_STARTUP_CHECK, default, type=bool)


def set_startup_update_check(enabled: bool) -> None:
    """Αποθηκεύει αν θα γίνεται έλεγχος ενημερώσεων στην εκκίνηση."""
    _settings().setValue(_KEY_STARTUP_CHECK, bool(enabled))


def apply_network_policy() -> None:
    """Εφαρμόζει την αποθηκευμένη πολιτική δικτύου κατά την εκκίνηση."""
    network.set_blocked(network_blocked())


def ocr_dpi() -> int:
    """Επιστρέφει το DPI του OCR (προεπιλογή 300· στο UI: 300, 400, 500, 600)."""
    return int(_settings().value(_KEY_OCR_DPI, 300, type=int))


def set_ocr_dpi(dpi: int) -> None:
    """Αποθηκεύει το DPI του OCR."""
    _settings().setValue(_KEY_OCR_DPI, int(dpi))


def cve_ignored() -> set:
    """Ευπάθειες βιβλιοθηκών που ο χρήστης έχει αξιολογήσει και αγνοεί (κλειδιά «πακέτο==έκδοση:id»)."""
    raw = _settings().value(_KEY_CVE_IGNORED, [])
    if isinstance(raw, str):
        raw = [raw] if raw else []
    return {str(x) for x in (raw or [])}


def set_cve_ignored(items) -> None:
    """Αποθηκεύει τη λίστα των αγνοημένων ευπαθειών."""
    _settings().setValue(_KEY_CVE_IGNORED, sorted(str(x) for x in items))
