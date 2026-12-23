# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util
import os
import sys
import types
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pymupdf
import pytest
from PyQt6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])
ROOT = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


def _load():
    pk = types.ModuleType("pdf_tsopy"); pk.__path__ = []
    i18 = types.ModuleType("pdf_tsopy.i18n"); i18.get_language = lambda: "el"
    ops = types.ModuleType("pdf_tsopy.operations"); ops.__path__ = []
    conv = types.ModuleType("pdf_tsopy.operations.convert")
    conv.to_markdown = lambda doc, out: (Path(out).write_text(doc[0].get_text(), encoding="utf-8"), Path(out))[1]
    ops.convert = conv
    fake = {"pdf_tsopy": pk, "pdf_tsopy.i18n": i18, "pdf_tsopy.operations": ops, "pdf_tsopy.operations.convert": conv}
    saved = {k: sys.modules.get(k) for k in fake}; sys.modules.update(fake)
    try:
        spec = importlib.util.spec_from_file_location("batch_t", ROOT / "ui/batch_dialog.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    finally:
        pass
    return m, saved


mod, _saved = _load()   # τα fake μένουν όσο τρέχουν οι δοκιμές αυτού του αρχείου


def teardown_module(_m):
    for k, v in _saved.items():
        sys.modules.pop(k, None)
        if v is not None:
            sys.modules[k] = v


def _pdf(path: Path, text="hello"):
    d = pymupdf.open(); d.new_page().insert_text((72, 100), text); d.save(str(path)); d.close(); return path


def test_unique_path(tmp_path):
    p = tmp_path / "a.txt"; p.write_text("x")
    assert mod.unique_path(p).name == "a_2.txt"


def test_markdown_and_compress(tmp_path):
    src = _pdf(tmp_path / "doc.pdf")
    out = tmp_path / "out"
    md = mod.process_file("markdown", src, out)
    assert md[0].read_text(encoding="utf-8").strip() == "hello"
    pdf = mod.process_file("compress", src, out)
    assert pymupdf.open(str(pdf[0])).page_count == 1
    assert src.exists()                                     # το αρχικό μένει
    mod.process_file("compress", src, out)                  # δεύτερη φορά: νέο όνομα
    assert len(list(out.glob("doc_compressed*.pdf"))) == 2


def test_encrypted_is_reported(tmp_path):
    d = pymupdf.open(); d.new_page()
    p = tmp_path / "e.pdf"
    d.save(str(p), encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="u", owner_pw="o")
    with pytest.raises(ValueError):
        mod.process_file("compress", p, tmp_path / "o")


def test_dialog_runs_batch(tmp_path):
    a, b = _pdf(tmp_path / "a.pdf"), _pdf(tmp_path / "b.pdf", "bye")
    dlg = mod.BatchDialog()
    dlg.add_paths([a, b, tmp_path / "ignored.txt"])
    assert len(dlg.files()) == 2
    dlg._combo.setCurrentIndex(dlg._combo.findData("markdown"))
    dlg._start_or_cancel(); dlg._worker.wait(10000); app.processEvents()
    texts = [dlg._log.item(i).text() for i in range(dlg._log.count())]
    assert sum(t.startswith("✔") for t in texts) == 2 and "2 επιτυχία" in texts[-1]
    assert (tmp_path / "PDF-Tsopy-output" / "a.md").exists()
