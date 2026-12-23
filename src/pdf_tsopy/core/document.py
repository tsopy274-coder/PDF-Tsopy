# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Το ανοιχτό έγγραφο PDF και το ιστορικό αναίρεσης. Προδιαγραφή: docs/specs/core_document.md"""
from __future__ import annotations

import shutil
import tempfile
from collections import deque
from pathlib import Path

import pymupdf
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap

UNDO_LIMIT = 20


class Document(QObject):
    changed = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.path: Path | None = None
        self.fitz_doc: pymupdf.Document | None = None
        self._undo_stack: deque[bytes] = deque(maxlen=UNDO_LIMIT)

    # ── κατάσταση ───────────────────────────────────────────────────────────
    @property
    def is_open(self) -> bool:
        doc = self.fitz_doc
        return doc is not None and not doc.is_closed

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_stack) and self.is_open

    # ── άνοιγμα / κλείσιμο ──────────────────────────────────────────────────
    def open(self, path: str | Path) -> None:
        self._release()
        self.path = Path(path)
        self.fitz_doc = pymupdf.open(str(self.path))
        self._undo_stack.clear()
        self.changed.emit()

    def close(self) -> None:
        self._release()
        self.path = None
        self._undo_stack.clear()
        self.changed.emit()

    def _release(self) -> None:
        if self.fitz_doc is not None:
            try:
                self.fitz_doc.close()
            except Exception:  # noqa: BLE001
                pass
        self.fitz_doc = None

    # ── αποθήκευση ──────────────────────────────────────────────────────────
    def save(self, path: str | Path | None = None) -> None:
        """Αποθηκεύει στο `path` (ή στο αρχικό αρχείο). Γράφει πρώτα σε τοπικό προσωρινό αρχείο και μετά το αντιγράφει,
        ώστε να δουλεύει και σε δικτυακές διαδρομές. Το `self.path` δεν αλλάζει."""
        if not self.is_open:
            raise RuntimeError("no open document")
        target = Path(path) if path else self.path
        if target is None:
            raise ValueError("no target path")
        with tempfile.NamedTemporaryFile(suffix=target.suffix or ".pdf", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            self.fitz_doc.save(str(tmp_path))
            shutil.copy2(tmp_path, target)
        finally:
            try:
                tmp_path.unlink()
            except OSError:
                pass

    # ── ιστορικό αναίρεσης ──────────────────────────────────────────────────
    def checkpoint(self) -> None:
        """Κρατά την τρέχουσα κατάσταση πριν από μια αλλαγή."""
        if self.is_open:
            self._undo_stack.append(self.fitz_doc.tobytes())

    def undo(self) -> bool:
        if not self.can_undo:
            return False
        state = self._undo_stack.pop()
        old = self.fitz_doc
        self.fitz_doc = pymupdf.open(stream=state, filetype="pdf")
        try:
            old.close()
        except Exception:  # noqa: BLE001
            pass
        self.changed.emit()
        return True

    # ── εμφάνιση ────────────────────────────────────────────────────────────
    def render_page(self, page_num: int, zoom: float = 1.0) -> QPixmap:
        page = self.fitz_doc[page_num]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        image = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888).copy()
        return QPixmap.fromImage(image)
