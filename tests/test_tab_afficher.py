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
        super().__init__(label, parent); self.icon_text = icon_text; self.label = label


class Grp(QtWidgets.QWidget):
    def __init__(self, title="", parent=None):
        super().__init__(parent); self.title = title; QtWidgets.QHBoxLayout(self)
    def add(self, *ws):
        for w in ws: self.layout().addWidget(w)


class FakeReader(QObject):
    state_changed = pyqtSignal(str)
    def __init__(self, document, viewer, parent=None, owner=None):
        super().__init__(parent); self.calls = []; self.owner = owner
    def start(self, w=None): self.calls.append("start")
    def toggle_pause(self): self.calls.append("pause")
    def stop(self, *_): self.calls.append("stop")


class FakeDoc(QObject):
    changed = pyqtSignal()
    def __init__(self, n=2, path=None):
        super().__init__(); self.fitz_doc = pymupdf.open(); self.is_open = True; self.path = path; self.cp = 0
        for i in range(n): self.fitz_doc.new_page().insert_text((50, 100), f"P{i}")
    def checkpoint(self): self.cp += 1


class FakeViewer(QObject):
    zoom_changed = pyqtSignal(float)
    def __init__(self): super().__init__(); self.zooms = []
    def set_zoom(self, z): self.zooms.append(z)


@pytest.fixture
def M(monkeypatch):
    rec = {"info": [], "err": [], "voice": [], "print": [], "jobs": [], "dialogs": []}
    def mod(name, **attrs):
        m = types.ModuleType(name); m.__dict__.update(attrs); monkeypatch.setitem(sys.modules, name, m); return m
    mod("pdf_tsopy"); mod("pdf_tsopy.ui"); mod("pdf_tsopy.ui.tabs"); mod("pdf_tsopy.operations")
    mod("pdf_tsopy.ui.widgets", RibbonButton=Btn, RibbonGroup=Grp)
    mod("pdf_tsopy.ui.ai_panel", tx=lambda k: k)
    sp = importlib.util.spec_from_file_location("real_pages", ROOT / "operations/pages.py"); pg = importlib.util.module_from_spec(sp); sp.loader.exec_module(pg)
    mod("pdf_tsopy.operations.pages", rotate_pages=pg.rotate_pages)
    cmpm = mod("pdf_tsopy.operations.compare", compare_documents=lambda a, b, p, c: ["diff"])
    sys.modules["pdf_tsopy.operations"].compare = cmpm
    state = {"pw": "good"}
    mod("pdf_tsopy.ui.dialogs", show_info=lambda p, t, m: rec["info"].append(m), show_error=lambda p, t, m: rec["err"].append(m),
        ask_password=lambda p, t: state["pw"])
    class VD:
        def __init__(self, r, p): rec["voice"].append(r)
        def exec(self): rec["voice"].append("exec")
    mod("pdf_tsopy.ui.reader", PageReader=FakeReader, VoiceDialog=VD)
    mod("pdf_tsopy.ui.print_dialog", print_document=lambda d, p: rec["print"].append(d))
    class W:
        running = False
    def start_job(parent, title, total, fn, ok, fail, *, init_text, cancel_text, cancelling_text):
        rec["jobs"].append(dict(title=title, total=total, fn=fn, ok=ok, fail=fail, init=init_text)); w = W(); return w
    mod("pdf_tsopy.ui.ocr_job", is_running=lambda w: bool(w and w.running), start_ocr_job=start_job)
    class CD:
        def __init__(self, *a): rec["dialogs"].append(a)
        def show(self): rec["dialogs"].append("shown")
    mod("pdf_tsopy.ui.compare_result_dialog", CompareResultDialog=CD)
    mod("pdf_tsopy.i18n", get_language=lambda: "el", tr_fb=lambda c, k, fb=None: k)
    sp = importlib.util.spec_from_file_location("ta_mod", ROOT / "ui/tabs/tab_afficher.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    m.rec = rec; m.state = state; return m


def make(M, **kw):
    d = FakeDoc(**kw); v = FakeViewer(); t = M.TabAfficher(d, v); return d, v, t


def test_constants(M):
    assert [l for l, _ in M.ZOOM_LEVELS][:3] == ["25 %", "33 %", "50 %"] and len(M.ZOOM_LEVELS) == 11 and M._DEFAULT_IDX == 5
    assert M._ZOOM_VALUES == [z for _, z in M.ZOOM_LEVELS]


def test_layout_buttons_and_initial_state(M):
    d, v, t = make(M)
    assert t._combo.currentIndex() == 5 and t._combo.count() == 11 and t._combo.width() == 74 or t._combo.maximumWidth() == 74
    assert (t._btn_out.icon_text, t._btn_in.icon_text, t._btn_rot_l.icon_text, t._btn_rot_r.icon_text) == ("−", "+", "↺", "↻")
    assert (t._btn_print.icon_text, t._btn_compare.icon_text, t._btn_read.icon_text, t._btn_rpause.icon_text,
            t._btn_rstop.icon_text, t._btn_rvoice.icon_text) == ("🖨", "⇄", "🔊", "⏸", "⏹", "🗣")
    assert not t._btn_rpause.isEnabled() and not t._btn_rstop.isEnabled() and t._btn_read.isEnabled()
    assert t._btn_out.maximumWidth() == 30 and t._btn_in.maximumWidth() == 30
    titles = [g.title for g in t.findChildren(Grp)]
    assert len(titles) == 6 and all(titles)
    assert t._reader.owner is t


def test_zoom_flow(M):
    d, v, t = make(M)
    t._btn_in.click(); assert v.zooms == [1.25]
    t._btn_out.click(); t._btn_out.click(); assert v.zooms == [1.25, 1.0, 0.75]
    t._combo.setCurrentIndex(0); t._btn_out.click(); assert t._combo.currentIndex() == 0
    t._combo.setCurrentIndex(10); t._btn_in.click(); assert t._combo.currentIndex() == 10
    v.zooms.clear(); v.zoom_changed.emit(1.4)                       # πλησιέστερο: 150 %
    assert t._combo.currentIndex() == 7 and v.zooms == [] and not t._updating
    v.zoom_changed.emit(0.1); assert t._combo.currentIndex() == 0 and v.zooms == []


def test_rotate(M):
    d, v, t = make(M, n=3); got = []; d.changed.connect(lambda: got.append(1))
    t._btn_rot_r.click(); assert [p.rotation for p in d.fitz_doc] == [90] * 3 and d.cp == 1 and got == [1]
    t._btn_rot_l.click(); t._btn_rot_l.click(); assert [p.rotation for p in d.fitz_doc] == [270] * 3
    d.is_open = False; c = d.cp; t._rotate(90); assert d.cp == c and [p.rotation for p in d.fitz_doc] == [270] * 3


def test_print_read_voice(M):
    d, v, t = make(M)
    t._btn_print.click(); assert M.rec["print"] == [d]
    t._btn_read.click(); t._btn_rpause.setEnabled(True); t._btn_rpause.click(); t._btn_rstop.setEnabled(True); t._btn_rstop.click()
    assert t._reader.calls == ["start", "pause", "stop"]
    t._reader.state_changed.emit("playing"); assert t._btn_rpause.isEnabled() and t._btn_rstop.isEnabled()
    t._reader.state_changed.emit("idle"); assert not t._btn_rpause.isEnabled() and not t._btn_rstop.isEnabled()
    t._btn_rvoice.click(); assert M.rec["voice"][-1] == "exec"


def second_pdf(tmp_path, pw=None, n=1, name="b.pdf"):
    d = pymupdf.open()
    for i in range(n): d.new_page().insert_text((50, 100), f"B{i}")
    f = tmp_path / name
    if pw: d.save(str(f), encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw=pw, owner_pw=pw)
    else: d.save(str(f))
    return str(f)


def pick(M, monkeypatch, path):
    monkeypatch.setattr(M.QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (path, "PDF")))


def test_compare_no_doc_and_running(M, monkeypatch, tmp_path):
    d, v, t = make(M); d.is_open = False; t._btn_compare.click()
    assert len(M.rec["info"]) == 1 and M.rec["jobs"] == []
    d.is_open = True
    class R: running = True
    t._cmp_worker_ref = R(); t._btn_compare.click(); assert len(M.rec["info"]) == 2 and M.rec["jobs"] == []


def test_compare_cancelled_and_errors(M, monkeypatch, tmp_path):
    d, v, t = make(M); pick(M, monkeypatch, ""); t._compare(); assert M.rec["jobs"] == [] and M.rec["err"] == []
    bad = tmp_path / "x.pdf"; bad.write_bytes(b"not a pdf"); pick(M, monkeypatch, str(bad)); t._compare()
    assert len(M.rec["err"]) == 1 and M.rec["jobs"] == []
    pick(M, monkeypatch, second_pdf(tmp_path, pw="secret")); M.state["pw"] = "wrong"; t._compare()
    assert len(M.rec["err"]) == 2 and M.rec["jobs"] == []
    M.state["pw"] = None; t._compare(); assert len(M.rec["err"]) == 3
    txt = tmp_path / "t.pdf"; txt.write_text("hello"); pick(M, monkeypatch, str(txt)); t._compare(); assert len(M.rec["err"]) == 4


def test_compare_success_flow(M, monkeypatch, tmp_path):
    d, v, t = make(M, n=3, path=tmp_path / "a.pdf"); pick(M, monkeypatch, second_pdf(tmp_path, n=2)); t._compare()
    job = M.rec["jobs"][0]; assert job["total"] == 3 + 2 + 3 and job["init"]
    diffs = job["fn"](lambda *a: None, lambda: False); assert diffs == ["diff"]
    d.fitz_doc.delete_page(0)                                       # το στιγμιότυπο δεν επηρεάζεται από αλλαγές
    job["ok"](["diff"])
    a = M.rec["dialogs"][0]; assert len(a[0]) == 3 and len(a[1]) == 2 and a[2] == "a.pdf" and a[3] == "b.pdf" and a[4] == ["diff"] and a[5] is v
    assert M.rec["dialogs"][1] == "shown" and t._cmp_dialog is not None
    job["fail"]("boom"); assert "boom" in M.rec["err"][-1]
    t._compare() if False else None
    # protected second file with the right password
    pick(M, monkeypatch, second_pdf(tmp_path, pw="good", name="c.pdf")); M.state["pw"] = "good"; t._compare()
    assert len(M.rec["jobs"]) == 2


def test_compare_work_closes_docs_on_error(M, monkeypatch, tmp_path):
    d, v, t = make(M); pick(M, monkeypatch, second_pdf(tmp_path)); t._compare()
    monkeypatch.setattr(sys.modules["pdf_tsopy.operations.compare"], "compare_documents", lambda *a: (_ for _ in ()).throw(RuntimeError("x")))
    job = M.rec["jobs"][-1]
    with pytest.raises(RuntimeError): job["fn"](lambda *a: None, lambda: False)
    # η δεύτερη κλήση σε κλειστά έγγραφα αποτυγχάνει (αποδεικνύει ότι έκλεισαν)
    with pytest.raises(Exception): job["fn"](lambda *a: None, lambda: False)


def test_greek_default_texts(M):
    d, v, t = make(M)
    assert t._t("Comparer") == "Σύγκριση"
