# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys, types
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
import fitz
from PyQt6 import QtWidgets, QtGui, QtCore

ROOT = os.path.join(os.path.dirname(__file__), "..", "src", "pdf_tsopy", "ui")


def _load():
    saved = {k: sys.modules.get(k) for k in ("pdf_tsopy", "pdf_tsopy.ui", "pdf_tsopy.ui.print_dialog_win32", "pdf_tsopy.i18n")}
    for k in ("pdf_tsopy", "pdf_tsopy.ui"):
        sys.modules[k] = types.ModuleType(k)
    i18n = types.ModuleType("pdf_tsopy.i18n"); i18n.get_language = lambda: "en"; sys.modules["pdf_tsopy.i18n"] = i18n
    mods = {}
    for name in ("print_dialog_win32", "print_dialog"):
        spec = importlib.util.spec_from_file_location("pdf_tsopy.ui." + name, os.path.join(ROOT, name + ".py"))
        m = importlib.util.module_from_spec(spec); sys.modules["pdf_tsopy.ui." + name] = m
        spec.loader.exec_module(m); mods[name] = m
    for k, v in saved.items():
        if v is None: sys.modules.pop(k, None)
        else: sys.modules[k] = v
    return mods


M = _load(); pd = M["print_dialog"]; w32 = M["print_dialog_win32"]
@pytest.fixture(autouse=True)
def _fakes():
    keys = ("pdf_tsopy", "pdf_tsopy.ui", "pdf_tsopy.ui.print_dialog_win32")
    saved = {k: sys.modules.get(k) for k in keys}
    sys.modules["pdf_tsopy"] = types.ModuleType("pdf_tsopy")
    sys.modules["pdf_tsopy.ui"] = types.ModuleType("pdf_tsopy.ui")
    sys.modules["pdf_tsopy.ui.print_dialog_win32"] = w32
    yield
    for k, v in saved.items():
        if v is None: sys.modules.pop(k, None)
        else: sys.modules[k] = v


_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


class FakeDoc:
    def __init__(self, n=5):
        self.fitz_doc = fitz.open()
        for _ in range(n):
            self.fitz_doc.new_page().insert_text((72, 72), "Hi")
        self.is_open = True


def test_parse_range():
    assert pd.parse_page_range("", 4) == [0, 1, 2, 3]
    assert pd.parse_page_range("1-2, 4", 4) == [0, 1, 3]
    assert pd.parse_page_range("3-", 5) == [2, 3, 4]
    assert pd.parse_page_range("2,2,1", 3) == [1, 0]
    for bad in ("0", "9", "3-1", "a", "-"):
        if bad == "-":
            assert pd.parse_page_range(bad, 3) == [0, 1, 2]; continue
        with pytest.raises(ValueError):
            pd.parse_page_range(bad, 5 if bad != "9" else 5)


def test_dialog_accepts_lang_and_initial():
    d = pd.PrintDialog(None, FakeDoc(), initial_pages=[3, 1], lang="de")
    assert d.windowTitle() == "Drucken"
    assert d.selected_pages() == [1, 3]
    d._range.setText("2-3"); d._r_custom.setChecked(True)
    assert d.selected_pages() == [1, 2]
    assert d.copies() == 1 and d.fit_to_page() and not d.grayscale()


def test_dialog_all_without_initial():
    d = pd.PrintDialog(None, FakeDoc(3))
    assert d.selected_pages() == [0, 1, 2]


def test_printers_never_raise():
    assert isinstance(w32.list_printers(), list)
    assert isinstance(w32.default_printer(), str)


def test_render_to_pdf_printer(tmp_path):
    from PyQt6.QtPrintSupport import QPrinter
    out = tmp_path / "o.pdf"
    pr = QPrinter(QPrinter.PrinterMode.HighResolution)
    pr.setOutputFormat(QPrinter.OutputFormat.PdfFormat); pr.setOutputFileName(str(out))
    seen = []
    n = pd.render_to_printer(FakeDoc(3).fitz_doc, [0, 2], pr, progress=lambda i, t: seen.append((i, t)))
    assert n == 2 and seen[-1] == (2, 2)
    assert fitz.open(str(out)).page_count == 2
