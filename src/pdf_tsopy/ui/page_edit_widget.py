# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Σελίδα με επεξεργασία κειμένου επί τόπου. Προδιαγραφή: docs/specs/ui_page_edit_widget.md"""
from __future__ import annotations

import pymupdf
from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QPlainTextEdit, QWidget


class _InlineEditor(QPlainTextEdit):
    commit = pyqtSignal()
    cancel = pyqtSignal()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        ctrl = event.modifiers() & Qt.KeyboardModifier.ControlModifier
        if event.key() == Qt.Key.Key_Escape:
            self.cancel.emit()
        elif ctrl and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.commit.emit()
        else:
            super().keyPressEvent(event)


class PageEditWidget(QWidget):
    text_edited = pyqtSignal(int)

    def __init__(self, pixmap: QPixmap, blocks: list, zoom: float, doc, page_index: int,
                 page_origin: tuple[float, float] = (0, 0), parent: QWidget | None = None):
        super().__init__(parent)
        self._pixmap = pixmap
        self._blocks = list(blocks)
        self._zoom = max(float(zoom), 0.01)
        self._doc = doc
        self._page_index = page_index
        self._origin = page_origin
        self._hover: int | None = None
        self._editing: int | None = None
        self._editor: _InlineEditor | None = None
        self.setMouseTracking(True)
        self._fit_to_pixmap()

    # ── γεωμετρία ───────────────────────────────────────────────────────────
    def _fit_to_pixmap(self) -> None:
        ratio = self._pixmap.devicePixelRatio() or 1.0
        self.setFixedSize(round(self._pixmap.width() / ratio), round(self._pixmap.height() / ratio))

    def _block_rect(self, block) -> QRectF:
        r = pymupdf.Rect(block.bbox)
        z = self._zoom
        return QRectF(r.x0 * z + self._origin[0], r.y0 * z + self._origin[1], r.width * z, r.height * z)

    def block_at(self, pos) -> int | None:
        p = QPointF(pos)
        for i, b in enumerate(self._blocks):
            if self._block_rect(b).contains(p):
                return i
        return None

    # ── ζωγραφική ───────────────────────────────────────────────────────────
    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.drawPixmap(0, 0, self._pixmap)
        if self._hover is not None and self._hover != self._editing:
            rect = self._block_rect(self._blocks[self._hover]).adjusted(-2, -2, 2, 2)
            p.setPen(QPen(QColor("#4DA3FF"), 1.5))
            p.setBrush(QColor(77, 163, 255, 40))
            p.drawRoundedRect(rect, 3, 3)
        p.end()

    # ── ποντίκι ─────────────────────────────────────────────────────────────
    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        idx = self.block_at(event.position())
        if idx != self._hover:
            self._hover = idx
            self.setCursor(Qt.CursorShape.IBeamCursor if idx is not None else Qt.CursorShape.ArrowCursor)
            self.update()

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = None
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        idx = self.block_at(event.position())
        if self._editor is not None:
            self._finish(apply=True)
        if idx is not None:
            self._open_editor(idx)

    # ── επεξεργαστής ────────────────────────────────────────────────────────
    def _open_editor(self, idx: int) -> None:
        block = self._blocks[idx]
        rect = self._block_rect(block).adjusted(-3, -3, 3, 3)
        ed = _InlineEditor(self)
        ed.setPlainText(block.text)
        f = QFont(ed.font())
        f.setPixelSize(max(8, int(block.size * self._zoom)))
        ed.setFont(f)
        ed.setStyleSheet("QPlainTextEdit { background: #FFFFFF; color: #000000; border: 2px solid #4DA3FF; }")
        ed.setGeometry(rect.toRect())
        ed.commit.connect(lambda: self._finish(apply=True))
        ed.cancel.connect(lambda: self._finish(apply=False))
        ed.show()
        ed.setFocus()
        ed.selectAll()
        self._editor, self._editing = ed, idx
        self.update()

    def _finish(self, apply: bool) -> None:
        ed, idx = self._editor, self._editing
        self._editor = self._editing = None
        if ed is None or idx is None:
            return
        new_text = ed.toPlainText()
        ed.hide()
        ed.deleteLater()
        block = self._blocks[idx]
        if apply and new_text != block.text:
            self._apply(block, new_text)
        self.update()

    def _apply(self, block, new_text: str) -> None:
        from pdf_tsopy.operations.edit import apply_text_edits
        apply_text_edits(self._doc, [{
            "page_index": self._page_index,
            "rect": block.bbox,
            "text": new_text,
            "origin": block.origin,
            "fontsize": block.size,
            "color": block.color,
        }])
        block.text = new_text
        self._rerender()
        self.text_edited.emit(self._page_index)

    def _rerender(self) -> None:
        page = self._doc[self._page_index]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(self._zoom, self._zoom), alpha=False)
        from PyQt6.QtGui import QImage
        img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888).copy()
        self._pixmap = QPixmap.fromImage(img)
        self._fit_to_pixmap()
