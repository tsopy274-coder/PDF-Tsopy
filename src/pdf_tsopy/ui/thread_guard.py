# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Προστασία νημάτων: ένα QThread που τρέχει ακόμα δεν πρέπει ποτέ να καταστραφεί
(αλλιώς το Qt γράφει «QThread: Destroyed while thread is still running»)."""
from __future__ import annotations

from PyQt6.QtCore import QThread

_RETIRED: list[QThread] = []


def retire(thread: QThread) -> None:
    """Αποσυνδέει το νήμα από τον γονέα του και το κρατά ζωντανό ώσπου να τελειώσει."""
    if thread is None:
        return
    try:
        if not thread.isRunning():
            return
        thread.setParent(None)
    except RuntimeError:
        return
    _RETIRED.append(thread)

    def _forget():
        if thread in _RETIRED:
            _RETIRED.remove(thread)
    thread.finished.connect(_forget)


def settle(thread: QThread, wait_ms: int = 2000) -> None:
    """Περιμένει λίγο το νήμα· αν δεν τελείωσε, το «συνταξιοδοτεί» (retire)."""
    try:
        if thread is not None and thread.isRunning():
            thread.requestInterruption()
            if not thread.wait(wait_ms):
                retire(thread)
    except RuntimeError:
        pass


def wait_all(wait_ms: int = 3000) -> None:
    """Καλείται στο aboutToQuit: δίνει χρόνο στα νήματα που έμειναν."""
    for th in list(_RETIRED):
        try:
            th.wait(wait_ms)
        except RuntimeError:
            pass
    _RETIRED.clear()
