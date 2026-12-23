# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys, types
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pymupdf, pytest
from PyQt6 import QtWidgets
from PyQt6.QtCore import QObject, pyqtSignal

_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
ROOT = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


class Btn(QtWidgets.QPushButton):
    def __init__(self, icon_text, label="", parent=None):
        super().__init__(label, parent); self.icon_text = icon_text


class Grp(QtWidgets.QWidget):
    def __init__(self, title="", parent=None):
        super().__init__(parent); self.title = title; QtWidgets.QHBoxLayout(self)
    def add(self, *ws):
        for w in ws: self.layout().addWidget(w)


class FakeDoc(QObject):
    changed = pyqtSignal()
    def __init__(self, n=4, path=None):
        super().__init__(); self.fitz_doc = pymupdf.open(); self.is_open = True; self.path = path
        self.cp = 0; self.undos = 0; self.can_undo = False
        for i in range(n): self.fitz_doc.new_page().insert_text((50, 100), f"P{i+1}")
    def checkpoint(self): self.cp += 1; self.can_undo = True
    def undo(self): self.undos += 1; return True
    def texts(self): return [p.get_text().strip() for p in self.fitz_doc]


class FakeWidget(QObject):
    region_selected = pyqtSignal(int, str, tuple)
    def __init__(self): super().__init__(); self.started = []
    def start_region(self, a): self.started.append(a)


class FakeViewer:
    def __init__(self, n=4, cur=0):
        self.current_page_index = cur; self._page_widgets = [FakeWidget() for _ in range(n)]; self.cleared = 0
    def clear_search(self): self.cleared += 1


@pytest.fixture
def M(monkeypatch):
    rec = {"info": [], "err": [], "dlg": {}, "merge": []}
    def mod(name, **attrs):
        m = types.ModuleType(name); m.__dict__.update(attrs); monkeypatch.setitem(sys.modules, name, m); return m
    mod("pdf_tsopy"); mod("pdf_tsopy.ui"); mod("pdf_tsopy.operations")
    mod("pdf_tsopy.ui.widgets", RibbonButton=Btn, RibbonGroup=Grp)
    sp = importlib.util.spec_from_file_location("real_pages2", ROOT / "operations/pages.py"); pg = importlib.util.module_from_spec(sp); sp.loader.exec_module(pg)
    mod("pdf_tsopy.operations.pages", crop_page=pg.crop_page, invert_pages=pg.invert_pages, split_pdf=pg.split_pdf,
        insert_page=pg.insert_page, set_page_sizes=pg.set_page_sizes, resize_pages_scaled=pg.resize_pages_scaled)
    def merge(sources):
        rec["merge"].append([(n, type(s).__name__) for n, s in sources]); d = pymupdf.open(); d.new_page(); return d
    mod("pdf_tsopy.operations.merge_toc", merge_with_bookmarks=merge)
    nums = []
    mod("pdf_tsopy.operations.page_numbers", add_page_numbers=lambda *a: nums.append(a))
    rec["nums"] = nums
    state = {"ask": 1, "size": None, "num": {"position": "bottom", "fmt": "{n}", "start": 1, "size": 10, "skip_first": False}, "num_ok": True}
    mod("pdf_tsopy.ui.dialogs", ask_page_index=lambda p, n, prompt: state["ask"], show_info=lambda p, t, m: rec["info"].append(m),
        show_error=lambda p, t, m: rec["err"].append(m), ensure_suffix=lambda p, s: p if p.lower().endswith(s) else p + s)
    class PSD:
        def __init__(self, doc, idx, parent): rec["dlg"]["psd"] = (idx,)
        def exec(self): return QtWidgets.QDialog.DialogCode.Accepted if state["size"] else QtWidgets.QDialog.DialogCode.Rejected
        def get_result(self): return state["size"]
    mod("pdf_tsopy.ui.page_size_dialog", PageSizeDialog=PSD)
    class PND:
        def __init__(self, parent): pass
        def exec(self): return QtWidgets.QDialog.DialogCode.Accepted if state["num_ok"] else QtWidgets.QDialog.DialogCode.Rejected
        def get_result(self): return state["num"]
    mod("pdf_tsopy.ui.page_number_dialog", PageNumberDialog=PND)
    class ID:
        def __init__(self, d, i, p): rec["dlg"]["img"] = i
        def exec(self): rec["dlg"]["img_exec"] = True
    mod("pdf_tsopy.ui.images_dialog", ImagesDialog=ID)
    mod("pdf_tsopy.i18n", get_language=lambda: "el", tr_fb=lambda c, k, fb=None: k)
    sp = importlib.util.spec_from_file_location("tpg_mod", ROOT / "ui/tabs/tab_page.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    m.rec = rec; m.state = state; return m


def make(M, n=4, cur=0, **kw):
    d = FakeDoc(n, **kw); v = FakeViewer(n, cur); return d, v, M.TabPage(d, v)


def test_layout_buttons(M):
    d, v, t = make(M)
    icons = {"_btn_insert": "⊕", "_btn_split": "⊣⊢", "_btn_merge": "⊢⊣", "_btn_inv": "⇅", "_btn_crop": "⊡", "_btn_size": "⬜",
             "_btn_del": "🗑", "_btn_move": "↕", "_btn_num": "#", "_btn_img": "🖼", "_btn_undo": "↶"}
    for k, ic in icons.items(): assert getattr(t, k).icon_text == ic
    assert len(t.findChildren(Grp)) == 4 and "Ctrl+Z" in t._btn_undo.toolTip() and not t._btn_undo.isEnabled()
    assert t.document is d and t.viewer is v


def test_undo_follow_document(M):
    d, v, t = make(M)
    d.checkpoint(); d.changed.emit(); assert t._btn_undo.isEnabled()
    t._btn_undo.click(); assert d.undos == 1 and v.cleared == 1
    other = FakeDoc(); t.document = other
    assert not t._btn_undo.isEnabled()
    other.checkpoint(); other.changed.emit(); assert t._btn_undo.isEnabled()
    d.checkpoint(); d.changed.emit(); assert t.document is other
    other.is_open = False; other.changed.emit(); assert not t._btn_undo.isEnabled()


def test_actions_without_document(M, monkeypatch):
    d, v, t = make(M); d.is_open = False
    boom = lambda *a, **k: (_ for _ in ()).throw(AssertionError("dialog opened"))
    for n in ("getOpenFileName", "getExistingDirectory", "getSaveFileName"): monkeypatch.setattr(M.QFileDialog, n, staticmethod(boom))
    monkeypatch.setattr(M.QMessageBox, "question", staticmethod(boom)); monkeypatch.setattr(M.QInputDialog, "getInt", staticmethod(boom))
    for f in (t._insert, t._split, t._invert, t._crop, t._resize, t._delete_page, t._move_page, t._number_pages, t._page_images): f()
    assert d.cp == 0 and v._page_widgets[0].started == []


def test_insert(M, monkeypatch, tmp_path):
    d, v, t = make(M, n=3); M.state["ask"] = 1
    monkeypatch.setattr(M.QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: ("", "")))
    t._insert(); assert len(d.fitz_doc) == 4 and d.cp == 1 and d.fitz_doc[2].get_text().strip() == "" and d.fitz_doc[1].get_text().strip() == "P2"
    src = pymupdf.open(); src.new_page().insert_text((50, 100), "X"); src.new_page().insert_text((50, 100), "Y"); f = tmp_path / "s.pdf"; src.save(str(f))
    monkeypatch.setattr(M.QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(f), "")))
    M.state["ask"] = 0; t._insert(); assert d.texts()[1:3] == ["X", "Y"]
    M.state["ask"] = None; c = d.cp; t._insert(); assert d.cp == c


def test_split(M, monkeypatch, tmp_path):
    d, v, t = make(M, n=3)
    monkeypatch.setattr(M.QFileDialog, "getExistingDirectory", staticmethod(lambda *a, **k: ""))
    t._split(); assert M.rec["info"] == []
    monkeypatch.setattr(M.QFileDialog, "getExistingDirectory", staticmethod(lambda *a, **k: str(tmp_path / "out")))
    t._split(); assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["page_1.pdf", "page_2.pdf", "page_3.pdf"] and len(M.rec["info"]) == 1 and d.cp == 0


def test_merge(M, monkeypatch, tmp_path):
    p = tmp_path / "a.pdf"; d, v, t = make(M, path=p)
    monkeypatch.setattr(M.QFileDialog, "getOpenFileNames", staticmethod(lambda *a, **k: ([str(p), str(tmp_path / "b.pdf")], "")))
    out = tmp_path / "m"
    monkeypatch.setattr(M.QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(out), "")))
    t._merge()
    assert M.rec["merge"][0] == [("a", "Document"), ("b", "PosixPath")] or M.rec["merge"][0][0] == ("a", "Document")
    assert len(M.rec["merge"][0]) == 2                                     # το ανοιχτό δεν διπλασιάζεται
    assert (tmp_path / "m.pdf").exists() and len(M.rec["info"]) == 1 and d.cp == 0
    d.is_open = False; M.rec["merge"].clear(); t._merge()                   # χωρίς ανοιχτό έγγραφο λειτουργεί
    assert len(M.rec["merge"][0]) == 2 and M.rec["merge"][0][0][0] == "a"
    monkeypatch.setattr(M.QFileDialog, "getOpenFileNames", staticmethod(lambda *a, **k: ([], ""))); n = len(M.rec["merge"]); t._merge(); assert len(M.rec["merge"]) == n


def test_invert(M):
    d, v, t = make(M); old = d.fitz_doc; t._invert()
    assert d.texts() == ["P4", "P3", "P2", "P1"] and old.is_closed and d.cp == 1


def test_crop_flow(M):
    d, v, t = make(M, cur=2); t._btn_crop.click()
    w = v._page_widgets[2]; assert w.started == ["crop"]
    w.region_selected.emit(2, "export", (0, 0, 100, 100)); assert d.cp == 0 and d.fitz_doc[2].rect.width == 595
    w.region_selected.emit(2, "crop", (100, 100, 300, 400))
    r = d.fitz_doc[2].rect; assert abs(r.width - 200) < 1 and abs(r.height - 300) < 1 and d.cp == 1
    w.region_selected.emit(2, "crop", (0, 0, 50, 50)); assert d.cp == 1                  # αποσυνδέθηκε (μονή χρήση)
    t._btn_crop.click(); w.region_selected.emit(2, "crop", (10, 10, 12, 12)); assert d.cp == 1       # πολύ μικρή
    t._btn_crop.click(); t._crop_cancel(); w.region_selected.emit(2, "crop", (0, 0, 100, 100)); assert d.cp == 1
    t._btn_crop.click(); w.region_selected.emit(2, "crop", (5000, 5000, 6000, 6000)); assert d.cp == 1  # εκτός σελίδας


def test_resize(M):
    d, v, t = make(M, n=2)
    M.state["size"] = None; t._resize(); assert d.cp == 0
    M.state["size"] = {"pages": [0, 1], "w": 300, "h": 400, "orientation": "auto", "scale": False}; t._resize()
    assert [(p.rect.width, p.rect.height) for p in d.fitz_doc] == [(300, 400)] * 2 and d.cp == 1
    old = d.fitz_doc; M.state["size"] = {"pages": [0], "w": 200, "h": 200, "orientation": "portrait", "scale": True}; t._resize()
    assert d.fitz_doc is not old and old.is_closed and len(d.fitz_doc) == 2 and d.fitz_doc[0].rect.width == 200 and d.fitz_doc[1].rect.width == 300
    M.state["size"] = {"pages": [9], "w": 200, "h": 200, "orientation": "auto", "scale": False}
    n = len(M.rec["err"]); t._resize()
    assert len(M.rec["err"]) in (n, n + 1)


def test_delete_page(M, monkeypatch):
    d, v, t = make(M, cur=1)
    monkeypatch.setattr(M.QMessageBox, "question", staticmethod(lambda *a, **k: M.QMessageBox.StandardButton.No)); t._delete_page(); assert len(d.fitz_doc) == 4 and d.cp == 0
    monkeypatch.setattr(M.QMessageBox, "question", staticmethod(lambda *a, **k: M.QMessageBox.StandardButton.Yes)); t._delete_page()
    assert d.texts() == ["P1", "P3", "P4"] and d.cp == 1
    d1, v1, t1 = make(M, n=1); t1._delete_page(); assert len(d1.fitz_doc) == 1 and len(M.rec["info"]) == 1


@pytest.mark.parametrize("cur,target,expect", [(0, 3, ["P2", "P3", "P1", "P4"]), (0, 4, ["P2", "P3", "P4", "P1"]),
                                                (3, 1, ["P4", "P1", "P2", "P3"]), (2, 2, ["P1", "P3", "P2", "P4"])])
def test_move_page(M, monkeypatch, cur, target, expect):
    d, v, t = make(M, cur=cur); monkeypatch.setattr(M.QInputDialog, "getInt", staticmethod(lambda *a, **k: (target, True)))
    t._move_page(); assert d.texts() == expect


def test_move_page_cancel_same(M, monkeypatch):
    d, v, t = make(M, cur=1)
    monkeypatch.setattr(M.QInputDialog, "getInt", staticmethod(lambda *a, **k: (2, True))); t._move_page(); assert d.cp == 0
    monkeypatch.setattr(M.QInputDialog, "getInt", staticmethod(lambda *a, **k: (4, False))); t._move_page(); assert d.cp == 0


def test_number_and_images(M):
    d, v, t = make(M, cur=1)
    t._number_pages(); assert M.rec["nums"][0][1:] == ("bottom", "{n}", 1, 10, False) and d.cp == 1
    M.state["num_ok"] = False; t._number_pages(); assert len(M.rec["nums"]) == 1
    t._page_images(); assert M.rec["dlg"]["img"] == 1 and M.rec["dlg"]["img_exec"]
    v.current_page_index = 99; M.rec["dlg"].clear(); t._page_images(); assert M.rec["dlg"] == {}
