# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Γενικός runner σάρωσης σε νήμα παρασκηνίου (βλ. docs/specs/ui_scan_job.md)."""
from __future__ import annotations

import threading

from PyQt6.QtCore import QThread, pyqtSignal


class ScanJob(QThread):
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)
    cancelled = pyqtSignal()

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn
        self._stop = threading.Event()

    def cancel(self) -> None:
        self._stop.set()

    def is_cancelled(self) -> bool:
        return self._stop.is_set()

    def run(self) -> None:
        try:
            result = self._fn(self._stop.is_set)
        except Exception as exc:
            if type(exc).__name__ == "ScanCancelled" or self._stop.is_set():
                self.cancelled.emit()
            else:
                self.failed.emit(str(exc) or type(exc).__name__)
            return
        if self._stop.is_set():
            self.cancelled.emit()
        else:
            self.succeeded.emit(result)
