# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pymupdf
import pytest
from PyQt6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])
spec = importlib.util.spec_from_file_location(
    "doc_t", Path(__file__).resolve().parents[1] / "src/pdf_tsopy/core/document.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
Document = mod.Document


def _pdf(path: Path, pages=1):
    d = pymupdf.open()
    for i in range(pages):
        d.new_page().insert_text((72, 100), f"page {i + 1}")
    d.save(str(path)); d.close(); return path


def test_open_close_and_signal(tmp_path):
    d = Document(); n = []; d.changed.connect(lambda: n.append(1))
    assert not d.is_open
    d.open(_pdf(tmp_path / "a.pdf", 2))
    assert d.is_open and d.path.name == "a.pdf" and len(d.fitz_doc) == 2
    d.close()
    assert not d.is_open and d.path is None and len(n) == 2


def test_checkpoint_undo_roundtrip(tmp_path):
    d = Document(); d.open(_pdf(tmp_path / "a.pdf", 2))
    assert not d.can_undo and d.undo() is False
    d.checkpoint(); d.fitz_doc.delete_page(0)
    assert len(d.fitz_doc) == 1 and d.can_undo
    assert d.undo() is True and len(d.fitz_doc) == 2 and not d.can_undo


def test_undo_stack_limit_and_identity(tmp_path):
    d = Document(); d.open(_pdf(tmp_path / "a.pdf"))
    for _ in range(30):
        d.checkpoint()
    assert len(d._undo_stack) == 20
    top = d._undo_stack[-1]
    d.checkpoint()
    assert d._undo_stack[-1] is not top and len(d._undo_stack) == 20


def test_save_in_place_and_as(tmp_path):
    src = _pdf(tmp_path / "a.pdf", 1)
    d = Document(); d.open(src)
    d.fitz_doc.new_page()
    d.save()
    assert pymupdf.open(str(src)).page_count == 2
    copy = tmp_path / "copy.pdf"; d.save(copy)
    assert pymupdf.open(str(copy)).page_count == 2 and d.path == src
    d.close()
    with pytest.raises(RuntimeError):
        d.save()


def test_render_page(tmp_path):
    d = Document(); d.open(_pdf(tmp_path / "a.pdf"))
    px = d.render_page(0, 1.0)
    assert (px.width(), px.height()) == (595, 842)
    assert d.render_page(0, 2.0).width() == 1190
