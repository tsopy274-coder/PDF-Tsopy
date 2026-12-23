# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pymupdf
from PyQt6 import QtWidgets

_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def docs():
    a, b = pymupdf.open(), pymupdf.open()
    for t in ("Alpha beta gamma", "Same page text", "Only in A"):
        a.new_page().insert_text((72, 100), t, fontsize=14)
    for t in ("Alpha beta delta", "Same page text"):
        b.new_page().insert_text((72, 100), t, fontsize=14)
    return a, b


def test_dialog_rows_preview_report_and_close(monkeypatch, tmp_path):
    from pdf_tsopy.operations import compare
    from pdf_tsopy.ui.compare_result_dialog import CompareResultDialog
    a, b = docs()
    diffs = compare.compare_documents(a, b)
    jumps = []
    class V:
        def _scroll_to_page(self, i): jumps.append(i)
    dlg = CompareResultDialog(a, b, "a.pdf", "b.pdf", diffs, V(), None)
    assert dlg._table.rowCount() == sum(1 for d in diffs if d.differs) >= 2
    dlg._only.setChecked(False); assert dlg._table.rowCount() == len(diffs)
    dlg._only.setChecked(True)
    first = dlg.current_diff(); assert first is not None and not dlg._prev_a.pixmap().isNull()
    dlg._goto(); assert jumps == [first.index_a]
    for kind, needle in (("html", "<table"), ("txt", "="), ("csv", ",")):
        assert needle in dlg.build_report(kind)
    out = tmp_path / "r"
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", staticmethod(lambda *x, **k: (str(out), "CSV (*.csv)")))
    monkeypatch.setattr(QtWidgets.QMessageBox, "information", staticmethod(lambda *x, **k: None))
    dlg._save_report(); assert (tmp_path / "r.csv").read_text(encoding="utf-8-sig").count("\n") >= 2
    dlg.show(); dlg.close()
    assert a.is_closed and b.is_closed


def test_identical_documents_message():
    from pdf_tsopy.operations import compare
    from pdf_tsopy.ui.compare_result_dialog import CompareResultDialog
    a, b = pymupdf.open(), pymupdf.open()
    for d in (a, b): d.new_page().insert_text((72, 100), "same")
    dlg = CompareResultDialog(a, b, "a", "b", compare.compare_documents(a, b), None, None)
    assert dlg._table.rowCount() == 0 and dlg._summary.text()
