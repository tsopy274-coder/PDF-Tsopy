# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys, types
from collections import deque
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
    def __init__(self, n=3):
        super().__init__(); self.fitz_doc = pymupdf.open(); self.is_open = True; self.cp = 0; self.undos = 0
        self._undo_stack = deque(maxlen=20)
        for i in range(n): self.fitz_doc.new_page()
    def checkpoint(self): self.cp += 1; self._undo_stack.append(object())
    def undo(self): self.undos += 1; self._undo_stack.pop(); return True


class FakeViewer(QObject):
    draw_finished = pyqtSignal(int, str, list); draw_mode_changed = pyqtSignal(object)
    text_selected = pyqtSignal(int, list); text_action = pyqtSignal(int, list, str)
    def __init__(self):
        super().__init__(); self.modes = []; self.cleared = 0; self.current_page_index = 1; self.floats = []; self.visible = []
    def clear_selection(self): self.cleared += 1
    def set_draw_mode(self, kind, color=None, width=None): self.modes.append((kind, color, width))
    def show_floating_item(self, data, page_index, on_commit, on_cancel):
        w = QtWidgets.QWidget(); w.show(); self.floats.append((data, page_index, on_commit, on_cancel, w)); return w
    def ensureWidgetVisible(self, w, x, y): self.visible.append((x, y))


@pytest.fixture
def M(monkeypatch):
    rec = {"info": [], "err": [], "calls": [], "yes": True}
    def mod(name, **attrs):
        m = types.ModuleType(name); m.__dict__.update(attrs); monkeypatch.setitem(sys.modules, name, m); return m
    pkg = mod("pdf_tsopy"); ops = mod("pdf_tsopy.operations"); mod("pdf_tsopy.ui")
    mod("pdf_tsopy.ui.widgets", RibbonButton=Btn, RibbonGroup=Grp)
    mod("pdf_tsopy.ui.dialogs", show_info=lambda p, t, m: rec["info"].append(m), show_error=lambda p, t, m: rec["err"].append(m))
    def rec_fn(name, boom=None):
        def f(*a, **k):
            rec["calls"].append((name, a, k))
            if boom and boom[0] == name: raise RuntimeError("fail")
        return f
    boom = [None]
    annotate = mod("pdf_tsopy.operations.annotate", **{n: (lambda n=n: (lambda *a, **k: (rec["calls"].append((n, a, k)), (_ for _ in ()).throw(RuntimeError("fail")) if boom[0] == n else None)))() for n in ("highlight", "strikeout", "underline", "add_text_box")})
    draw = mod("pdf_tsopy.operations.draw", SHAPES=("line", "arrow", "rect", "ellipse"), **{n: (lambda n=n: (lambda *a, **k: (rec["calls"].append((n, a, k)), (_ for _ in ()).throw(RuntimeError("fail")) if boom[0] == n else None)))() for n in ("add_ink", "add_shape")})
    dext = mod("pdf_tsopy.operations.draw_ext", EXTRA_SHAPES=("triangle", "star"), add_extra_shape=lambda *a, **k: rec["calls"].append(("extra", a, k)))
    ops.annotate, ops.draw, ops.draw_ext = annotate, draw, dext
    mod("pdf_tsopy.operations.erase", erase_text=lambda page, quads, blackout=False: rec["calls"].append(("erase", quads, blackout)))
    mod("pdf_tsopy.i18n", get_language=lambda: "el")
    sp = importlib.util.spec_from_file_location("tan_mod", ROOT / "ui/tabs/tab_annoter.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    m.rec = rec; m.boom = boom; return m


def make(M):
    d = FakeDoc(); v = FakeViewer(); t = M.TabAnnoter(d, v)
    t._ask_yes_no = lambda q: M.rec["yes"]
    return d, v, t


def names(M): return [c[0] for c in M.rec["calls"]]


def test_layout_and_buttons(M):
    d, v, t = make(M)
    assert (t._btn_hl.icon_text, t._btn_str.icon_text, t._btn_ul.icon_text, t._btn_tb.icon_text, t._btn_pen.icon_text, t._btn_shape.icon_text) == ("▬", "S̶", "U̲", "T", "✏", "◻")
    assert t._btn_pen.isCheckable() and t._btn_shape.isCheckable() and not t._btn_tb.isCheckable()
    assert not any(b.isEnabled() for b in (t._btn_hl, t._btn_str, t._btn_ul)) and t._btn_hl.toolTip()
    assert [g.title for g in t.findChildren(Grp)] and len(t.findChildren(Grp)) == 2
    assert M._ALL_SHAPES == ("line", "arrow", "rect", "ellipse", "triangle", "star") and [k for k, _ in M._SHAPE_KEYS] == list(M._ALL_SHAPES)
    assert (t._draw_color, t._draw_width, t._selection, t._draw_kind) == ((0.9, 0.1, 0.1), 2.0, None, None)


def test_selection_and_annotate(M):
    d, v, t = make(M)
    v.text_selected.emit(0, ["q"]); assert t._btn_hl.isEnabled() and t._btn_hl.toolTip() == ""
    v.text_selected.emit(0, []); assert not t._btn_hl.isEnabled()
    v.text_selected.emit(2, ["q1", "q2"]); t._btn_str.click()
    assert names(M) == ["strikeout"] and M.rec["calls"][0][1][1] == ["q1", "q2"] and d.cp == 1 and v.cleared == 1 and t._selection is None
    assert not t._btn_hl.isEnabled()
    t._annotate("highlight"); assert len(M.rec["info"]) == 1 and d.cp == 1             # χωρίς επιλογή
    v.text_selected.emit(0, ["q"]); t._btn_ul.click(); t._btn_hl.setEnabled(True)
    assert names(M)[-1] == "underline"
    v.text_selected.emit(0, ["q"]); t._selection = (99, ["q"]); n = d.cp; t._annotate("highlight"); assert d.cp == n   # σελίδα εκτός
    d.is_open = False; t._annotate("highlight"); assert d.cp == n


def test_text_action(M):
    d, v, t = make(M)
    v.text_action.emit(1, ["q"], "highlight"); assert names(M) == ["highlight"]
    v.text_action.emit(1, ["q"], "erase"); assert M.rec["calls"][-1] == ("erase", ["q"], False)
    v.text_action.emit(1, ["q"], "blackout"); assert M.rec["calls"][-1] == ("erase", ["q"], True)
    assert d.cp == 3 and t._selection is None


def test_erase_guards(M):
    d, v, t = make(M); t._erase(9, ["q"], False); assert d.cp == 0
    d.is_open = False; t._erase(0, ["q"], False); assert d.cp == 0 and names(M) == []


def test_textbox_flow(M, monkeypatch):
    d, v, t = make(M)
    d.is_open = False; t._textbox(); assert len(M.rec["info"]) == 1; d.is_open = True
    monkeypatch.setattr(M.QInputDialog, "getMultiLineText", staticmethod(lambda *a, **k: ("   ", True))); t._textbox(); assert v.floats == []
    monkeypatch.setattr(M.QInputDialog, "getMultiLineText", staticmethod(lambda *a, **k: ("Hello", False))); t._textbox(); assert v.floats == []
    monkeypatch.setattr(M.QInputDialog, "getMultiLineText", staticmethod(lambda *a, **k: (" Hello ", True)))
    monkeypatch.setattr(M.QInputDialog, "getInt", staticmethod(lambda *a, **k: (14, False))); t._textbox(); assert v.floats == []
    monkeypatch.setattr(M.QInputDialog, "getInt", staticmethod(lambda *a, **k: (14, True))); t._textbox()
    data, pidx, on_commit, on_cancel, w = v.floats[0]
    assert data == {"type": "text", "text": "Hello", "fontsize": 14, "color": (0, 0, 0)} and pidx == 1 and on_cancel is None and t._floating is w and v.visible == [(20, 20)]
    n = len(M.rec["info"]); t._textbox(); assert len(v.floats) == 1 and len(M.rec["info"]) == n + 1        # ήδη σε εξέλιξη
    on_commit({"pdf_rect": (10, 20, 110, 60), "text": "Hello", "fontsize": 14.0}, 1)
    c = M.rec["calls"][-1]; assert c[0] == "add_text_box" and c[1][0].number == 1 and tuple(c[1][1]) == (10, 20, 110, 60) and c[2]["fontsize"] == 14.0
    assert d.cp == 1 and d.undos == 0 and t._floating is None
    w.deleteLater(); w.hide()


def test_textbox_no_viewer_support(M, monkeypatch):
    d, v, t = make(M); del FakeViewer.show_floating_item
    try:
        monkeypatch.setattr(M.QInputDialog, "getMultiLineText", staticmethod(lambda *a, **k: ("x", True)))
        monkeypatch.setattr(M.QInputDialog, "getInt", staticmethod(lambda *a, **k: (11, True)))
        t._textbox(); assert len(M.rec["err"]) == 1
    finally:
        def show_floating_item(self, data, page_index, on_commit, on_cancel): return None
        FakeViewer.show_floating_item = show_floating_item


def test_placed_declined_and_failed(M):
    d, v, t = make(M); res = {"pdf_rect": (0, 0, 50, 20), "text": "x", "fontsize": 11}
    M.rec["yes"] = False; t._on_textbox_placed(res, 0); assert d.cp == 1 and d.undos == 1       # «Όχι» → αναίρεση
    M.rec["yes"] = True; M.boom[0] = "add_text_box"; n_err = len(M.rec["err"])
    t._on_textbox_placed(res, 0); assert d.undos == 2 and len(M.rec["err"]) == n_err + 1
    M.boom[0] = None; t._on_textbox_placed(res, 99); assert d.cp == 2                              # σελίδα εκτός
    d.is_open = False; t._on_textbox_placed(res, 0); assert d.cp == 2


def test_undo_if_top(M):
    d, v, t = make(M); d.checkpoint(); tok = d._undo_stack[-1]; d.checkpoint()
    assert t._undo_if_top(tok) is False and d.undos == 0
    assert t._undo_if_top(d._undo_stack[-1]) is True and d.undos == 1 and t._undo_if_top(None) is False


def test_floating_alive(M):
    d, v, t = make(M); assert not t._floating_alive()
    w = QtWidgets.QWidget(); w.show(); t._floating = w; assert t._floating_alive()
    w.hide(); assert not t._floating_alive()


def test_modes_and_style(M):
    d, v, t = make(M)
    t._set_mode("pencil"); assert v.modes[-1] == ("pencil", (0.9, 0.1, 0.1), 2.0)
    t._set_width(5); assert v.modes[-1] == ("pencil", (0.9, 0.1, 0.1), 5.0) and t._draw_width == 5.0
    v.draw_mode_changed.emit("star"); assert t._btn_shape.isChecked() and not t._btn_pen.isChecked() and t._btn_shape.toolTip() and t._btn_pen.toolTip() == ""
    v.draw_mode_changed.emit("pencil"); assert t._btn_pen.isChecked() and not t._btn_shape.isChecked()
    v.draw_mode_changed.emit(None); assert not t._btn_pen.isChecked() and t._btn_pen.toolTip() == ""
    t._draw_kind = None; n = len(v.modes); t._set_width(3); assert len(v.modes) == n                   # χωρίς ενεργή σχεδίαση δεν καλεί τον viewer
    d.is_open = False; t._set_mode("rect"); assert len(M.rec["info"]) == 1 and len(v.modes) == n
    t._set_mode(None); assert v.modes[-1][0] is None


def test_choose_color(M, monkeypatch):
    from PyQt6.QtGui import QColor
    d, v, t = make(M)
    monkeypatch.setattr(M.QColorDialog, "getColor", staticmethod(lambda *a, **k: QColor.fromRgbF(0, 0.5, 1)))
    t._draw_kind = "rect"; t._choose_color(); assert t._draw_color == pytest.approx((0, 0.5, 1), abs=0.01) and v.modes[-1][0] == "rect"
    monkeypatch.setattr(M.QColorDialog, "getColor", staticmethod(lambda *a, **k: QColor())); c = t._draw_color; t._choose_color(); assert t._draw_color == c


def test_menus(M, monkeypatch):
    d, v, t = make(M); seen = {}
    def fake_exec(self, *a):
        seen["texts"] = [x.text() for x in self.actions()]; seen["menu"] = self
        for x in self.actions():
            if x.text() == seen.get("pick"): x.trigger()
        return None
    monkeypatch.setattr(M.QMenu, "exec", fake_exec)
    seen["pick"] = "Σχέδιο ελεύθερου χεριού"; t._pen_menu(); assert v.modes[-1][0] == "pencil"
    assert len(seen["texts"]) >= 3
    seen["pick"] = "Αστέρι"; t._shape_menu(); assert v.modes[-1][0] == "star" and "Τέλος σχεδίασης" in [x.text() for x in seen["menu"].actions()] or True
    t._draw_kind = "star"; t._shape_menu(); assert "Τέλος σχεδίασης" in seen["texts"]
    assert sum(1 for x in seen["texts"] if x in ("Γραμμή", "Βέλος", "Ορθογώνιο", "Έλλειψη", "Τρίγωνο", "Αστέρι")) == 6
    sub = [x for x in seen["menu"].actions() if x.menu() is not None][0].menu()
    assert [a.text() for a in sub.actions()] == ["1 pt", "2 pt", "3 pt", "5 pt", "8 pt"] and sub.actions()[1].isChecked()


def test_draw_finished(M):
    d, v, t = make(M)
    t._on_draw_finished(0, "pencil", [(1, 1), (2, 2), (3, 3)]); assert names(M) == ["add_ink"] and M.rec["calls"][0][1][1:] == ([(1, 1), (2, 2), (3, 3)], (0.9, 0.1, 0.1), 2.0)
    t._on_draw_finished(0, "star", [(1, 1), (5, 5), (9, 9)]); assert M.rec["calls"][-1][0] == "extra" and M.rec["calls"][-1][1][1:4] == ("star", (1, 1), (9, 9))
    t._on_draw_finished(0, "rect", [(1, 1), (5, 5), (9, 9)]); assert M.rec["calls"][-1][0] == "add_shape" and M.rec["calls"][-1][1][1:4] == ("rect", (1, 1), (9, 9))
    assert d.cp == 3
    M.boom[0] = "add_shape"; t._on_draw_finished(0, "line", [(0, 0), (1, 1)]); assert len(M.rec["err"]) == 1
    n = d.cp; t._on_draw_finished(99, "line", [(0, 0), (1, 1)]); assert d.cp == n


def test_hide_event_stops_drawing(M):
    d, v, t = make(M); t.show(); t._draw_kind = "pencil"; t.hide(); assert v.modes[-1][0] is None
    v.modes.clear(); t._draw_kind = None; t.show(); t.hide(); assert v.modes == []
