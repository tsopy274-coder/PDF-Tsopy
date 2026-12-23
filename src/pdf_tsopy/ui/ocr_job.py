# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Εκτέλεση μακράς εργασίας OCR σε νήμα παρασκηνίου με διάλογο προόδου.

Η ακύρωση γίνεται συνεργατικά (requestInterruption) και όχι με
QThread.terminate(), ώστε το έγγραφο να μην μένει ασυνεπές.
"""

from typing import Callable

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import QProgressDialog, QPushButton


class OcrWorker(QThread):
    """Νήμα που εκτελεί τη συνάρτηση `fn` και αναφέρει το αποτέλεσμα."""

    progress = pyqtSignal(int, int, str)
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)
    cancelled = pyqtSignal()

    def __init__(self, fn: Callable, parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self) -> None:
        # Lazy εισαγωγή: το OCR φορτώνεται μόνο όταν χρειάζεται.
        from pdf_tsopy.operations.ocr import OcrCancelled

        try:
            result = self._fn(self.progress.emit, self.isInterruptionRequested)
        except OcrCancelled:
            self.cancelled.emit()
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))
        else:
            self.succeeded.emit(result)


def is_running(worker) -> bool:
    """Αληθές μόνο αν υπάρχει worker και τρέχει ακόμη."""
    return worker is not None and worker.isRunning()


def start_ocr_job(
    parent,
    title: str,
    total: int,
    fn: Callable,
    on_succeeded: Callable | None,
    on_failed: Callable | None,
    *,
    init_text: str,
    cancel_text: str,
    cancelling_text: str,
) -> OcrWorker:
    """Ξεκινά την εργασία και εμφανίζει διάλογο προόδου με ακύρωση."""
    maximum = max(total, 1)
    dlg = QProgressDialog(init_text, cancel_text, 0, maximum, parent)
    dlg.setWindowTitle(title)
    dlg.setWindowModality(Qt.WindowModality.WindowModal)
    dlg.setMinimumWidth(380)
    dlg.setAutoClose(False)
    dlg.setAutoReset(False)
    dlg.setMinimumDuration(0)  # να φαίνεται αμέσως

    worker = OcrWorker(fn, parent)

    # Το προεπιλεγμένο canceled κρύβει τον διάλογο· το αντικαθιστούμε,
    # γιατί το νήμα διαβάζει ακόμη το έγγραφο.
    dlg.canceled.disconnect()

    def _on_cancel() -> None:
        worker.requestInterruption()
        dlg.setLabelText(cancelling_text)
        btn = dlg.findChild(QPushButton)
        if btn is not None:
            btn.setEnabled(False)

    dlg.canceled.connect(_on_cancel)

    def _on_progress(cur: int, tot: int, msg: str) -> None:
        if not worker.isInterruptionRequested():
            dlg.setLabelText(msg)
        dlg.setValue(min(cur, maximum))

    def _finish(callback, *args) -> None:
        # Πρώτα αποσύνδεση, αλλιώς το κλείσιμο θα έδειχνε ψεύτικη «ακύρωση».
        dlg.canceled.disconnect()
        # reset: σταματά το χρονόμετρο ώστε να μην ξαναεμφανιστεί
        for step in (dlg.reset, dlg.hide, dlg.deleteLater):
            step()
        if callback:
            callback(*args)

    worker.progress.connect(_on_progress)
    worker.succeeded.connect(lambda result: _finish(on_succeeded, result))
    worker.failed.connect(lambda msg: _finish(on_failed, msg))
    worker.cancelled.connect(lambda: _finish(None))

    dlg.show()
    worker.start()
    return worker
