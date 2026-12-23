# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util
import os
import sys
import types
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pymupdf
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])
ROOT = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


class _Block:
    def __init__(self, bbox, text):
        self.page_index, self.bbox, self.origin = 0, pymupdf.Rect(bbox), pymupdf.Point(bbox[0], bbox[3])
        self.text, self.size, self.color = text, 14.0, (0, 0, 0)


def _fake_edit():
    ops = types.ModuleType("pdf_tsopy.operations"); ops.__path__ = []
    ed = types.ModuleType("pdf_tsopy.operations.edit")
    def apply_text_edits(doc, edits):
        for e in edits:
            page = doc[e["page_index"]]
            page.add_redact_annot(pymupdf.Rect(e["rect"]), fill=None); page.apply_redactions()
            page.insert_text(pymupdf.Point(e["origin"]), e["text"], fontsize=e["fontsize"], overlay=True)
    ed.apply_text_edits = apply_text_edits
    return {"pdf_tsopy": types.ModuleType("pdf_tsopy"), "pdf_tsopy.operations": ops, "pdf_tsopy.operations.edit": ed}


def _make():
    fake = _fake_edit()
    saved = {k: sys.modules.get(k) for k in fake}; sys.modules.update(fake)
    spec = importlib.util.spec_from_file_location("pew_t", ROOT / "ui/page_edit_widget.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    doc = pymupdf.open(); page = doc.new_page(); page.insert_text((72, 100), "Hello world", fontsize=14)
    blk = _Block(page.get_text("blocks")[0][:4], "Hello world")
    pix = page.get_pixmap(matrix=pymupdf.Matrix(1, 1), alpha=False)
    from PyQt6.QtGui import QImage
    qp = QPixmap.fromImage(QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888).copy())
    w = m.PageEditWidget(qp, [blk], 1.0, doc, 0)
    w.show(); app.processEvents()
    return m, w, doc, blk, saved


def test_hover_and_size():
    m, w, doc, blk, saved = _make()
    try:
        assert (w.width(), w.height()) == (595, 842)
        r = w._block_rect(blk); c = r.center()
        assert w.block_at(c) == 0 and w.block_at(QPointF(5, 5)) is None
    finally:
        for k, v in saved.items():
            sys.modules.pop(k, None)
            if v is not None: sys.modules[k] = v


def test_edit_commit_changes_pdf_and_emits():
    m, w, doc, blk, saved = _make()
    try:
        got = []; w.text_edited.connect(got.append)
        w._open_editor(0)
        w._editor.setPlainText("Changed text")
        w._finish(apply=True)
        assert got == [0] and blk.text == "Changed text"
        txt = doc[0].get_text()
        assert "Changed" in txt and "Hello" not in txt
    finally:
        for k, v in saved.items():
            sys.modules.pop(k, None)
            if v is not None: sys.modules[k] = v


def test_cancel_leaves_document_alone():
    m, w, doc, blk, saved = _make()
    try:
        w._open_editor(0); w._editor.setPlainText("nope"); w._finish(apply=False)
        assert "Hello" in doc[0].get_text() and blk.text == "Hello world"
    finally:
        for k, v in saved.items():
            sys.modules.pop(k, None)
            if v is not None: sys.modules[k] = v
