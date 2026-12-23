# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys, types
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pymupdf, pytest
from PyQt6 import QtWidgets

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


class FakeDoc:
    def __init__(self, path, n=3):
        self.path = path; self.is_open = True; self.fitz_doc = pymupdf.open()
        for i in range(n): self.fitz_doc.new_page().insert_text((50, 100), f"P{i}")


class FakeViewer:
    current_page_index = 2


@pytest.fixture
def M(monkeypatch):
    rec = {"info": [], "err": [], "calls": [], "jobs": [], "ocr": [], "dlg": {}}
    state = {"running": False, "result": None, "engine": "libreoffice", "md_error": None, "fail": None}
    def mod(name, **attrs):
        m = types.ModuleType(name); m.__dict__.update(attrs); monkeypatch.setitem(sys.modules, name, m); return m
    mod("pdf_tsopy"); mod("pdf_tsopy.ui"); mod("pdf_tsopy.operations")
    mod("pdf_tsopy.ui.widgets", RibbonButton=Btn, RibbonGroup=Grp)
    mod("pdf_tsopy.ui.dialogs", show_info=lambda p, t, m: rec["info"].append((t, m)), show_error=lambda p, t, m: rec["err"].append((t, m)),
        ensure_suffix=lambda p, s: p if p.lower().endswith(s) else p + s)
    def rec_fn(name):
        def f(*a, **k):
            rec["calls"].append((name, a, k))
            if state["fail"] == name: raise RuntimeError("boom")
            if name == "to_markdown" and state["md_error"]: raise ValueError(state["md_error"])
            return a[-1] if a and isinstance(a[-1], Path) else None
        return f
    conv = mod("pdf_tsopy.operations.convert", detect_office_engine=lambda: state["engine"], office_to_pdf=rec_fn("office_to_pdf"),
               **{n: rec_fn(n) for n in ("to_word", "to_excel", "to_powerpoint", "to_markdown", "image_to_pdf")},
               planned_image_paths=lambda n, pages, d, prefix, fmt: [d / f"{prefix}{p}.{fmt}" for p in pages],
               export_images=lambda *a, **k: rec["calls"].append(("export_images", a, k)) or ["x"])
    sys.modules["pdf_tsopy.operations"].convert = conv
    class W:
        def __init__(self): self.running = False
    def start_job(parent, title, total, fn, ok, fail, *, init_text, cancel_text, cancelling_text):
        rec["jobs"].append(dict(title=title, total=total, fn=fn, ok=ok, fail=fail, init=init_text, cancel=cancel_text, cancelling=cancelling_text)); w = W(); w.running = state["running"]; return w
    mod("pdf_tsopy.ui.ocr_job", is_running=lambda w: bool(w and w.running), start_ocr_job=start_job)
    mod("pdf_tsopy.operations.ocr", apply_ocr_to_pdf=lambda d, p, c: rec["ocr"].append("apply") or 3,
        ocr_to_markdown=lambda d, p: rec["ocr"].append(("md", p)), ocr_to_excel=lambda d, p, pc, cc: rec["ocr"].append(("xl", p)) or "ok")
    class IED:
        def __init__(self, doc, cur, folder, stem, parent): rec["dlg"]["args"] = (cur, folder, stem)
        def exec(self): return QtWidgets.QDialog.DialogCode.Accepted if state["result"] else QtWidgets.QDialog.DialogCode.Rejected
        def get_result(self): return state["result"]
    mod("pdf_tsopy.ui.image_export_dialog", ImageExportDialog=IED)
    class BD:
        def __init__(self, p): pass
        def exec(self): rec["dlg"]["batch"] = True
    mod("pdf_tsopy.ui.batch_dialog", BatchDialog=BD)
    mod("pdf_tsopy.i18n", get_language=lambda: "el")
    sp = importlib.util.spec_from_file_location("tcv_mod", ROOT / "ui/tabs/tab_convertir.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    m.rec = rec; m.state = state; return m


def make(M, tmp_path, with_viewer=True):
    d = FakeDoc(tmp_path / "doc.pdf"); return d, M.TabConvertir(d, FakeViewer() if with_viewer else None)


def save_as(M, monkeypatch, out):
    seen = {}
    def f(parent, title, default, flt):
        seen.update(title=title, default=default, flt=flt); return (out, flt)
    monkeypatch.setattr(M.QFileDialog, "getSaveFileName", staticmethod(f)); return seen


def test_layout(M, tmp_path):
    d, t = make(M, tmp_path)
    icons = {"_btn_word": "W", "_btn_xl": "X", "_btn_ppt": "P", "_btn_img": "🖼", "_btn_md": "M↓", "_btn_ocr_pdf": "🔍📄",
             "_btn_ocr_md": "🔍M↓", "_btn_ocr_word": "🔍W", "_btn_ocr_xl": "🔍X", "_btn_office2pdf": "🏢", "_btn_img2pdf": "📄", "_btn_batch": "⚙"}
    for k, v in icons.items(): assert getattr(t, k).icon_text == v
    assert len(t.findChildren(Grp)) == 6 and t._t("zzz") == "zzz"


@pytest.mark.parametrize("btn,ext,fn,flt", [("_btn_word", ".docx", "to_word", "Word"), ("_btn_xl", ".xlsx", "to_excel", "Excel"),
                                            ("_btn_ppt", ".pptx", "to_powerpoint", "PowerPoint"), ("_btn_md", ".md", "to_markdown", "Markdown")])
def test_simple_conversions(M, tmp_path, monkeypatch, btn, ext, fn, flt):
    d, t = make(M, tmp_path); out = str(tmp_path / "o")
    seen = save_as(M, monkeypatch, out); getattr(t, btn).click()
    assert seen["default"] == str(d.path.with_suffix(ext)) and flt in seen["flt"]
    name, a, k = M.rec["calls"][-1]; assert name == fn and a[-1] == Path(out + ext) and len(M.rec["info"]) == 1 and out + ext in M.rec["info"][0][1]
    if fn == "to_word": assert a[1] == d.path
    save_as(M, monkeypatch, ""); n = len(M.rec["calls"]); getattr(t, btn).click(); assert len(M.rec["calls"]) == n
    save_as(M, monkeypatch, out); M.state["fail"] = fn; getattr(t, btn).click(); assert len(M.rec["err"]) == 1
    d.is_open = False; M.state["fail"] = None; n = len(M.rec["calls"]); getattr(t, btn).click(); assert len(M.rec["calls"]) == n


def test_markdown_value_error(M, tmp_path, monkeypatch):
    d, t = make(M, tmp_path); save_as(M, monkeypatch, str(tmp_path / "o.md")); M.state["md_error"] = "no text"; t._btn_md.click()
    assert M.rec["err"] and M.rec["err"][0][1] == "no text" and M.rec["info"] == []


def test_no_dialog_without_document(M, tmp_path, monkeypatch):
    d, t = make(M, tmp_path); d.is_open = False
    monkeypatch.setattr(M.QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (_ for _ in ()).throw(AssertionError("dialog"))))
    for b in (t._btn_word, t._btn_xl, t._btn_ppt, t._btn_md, t._btn_ocr_pdf, t._btn_ocr_md, t._btn_ocr_word, t._btn_ocr_xl, t._btn_img): b.click()
    assert M.rec["jobs"] == [] and M.rec["calls"] == []


def test_ocr_to_pdf(M, tmp_path, monkeypatch):
    d, t = make(M, tmp_path); out = tmp_path / "res.pdf"; seen = save_as(M, monkeypatch, str(out)); t._btn_ocr_pdf.click()
    assert seen["default"] == str(d.path.with_stem("doc_OCR")) and "pdf" in seen["flt"].lower()
    job = M.rec["jobs"][0]; assert job["total"] == 3 and job["init"] and job["cancel"] and job["cancelling"]
    assert job["fn"](lambda *a: None, lambda: False) == 3 and M.rec["ocr"] == ["apply"]
    job["ok"](3); assert out.exists() and pymupdf.open(str(out)).page_count == 3 and len(M.rec["info"]) == 1
    job["fail"]("bad"); assert "bad" in M.rec["err"][-1][1]


def test_ocr_running_guard(M, tmp_path, monkeypatch):
    d, t = make(M, tmp_path); save_as(M, monkeypatch, str(tmp_path / "x.pdf"))
    t._btn_ocr_pdf.click(); t._ocr_worker_ref.running = True
    t._btn_ocr_word.click(); assert len(M.rec["jobs"]) == 1 and len(M.rec["info"]) == 1


def test_ocr_to_word_markdown_excel(M, tmp_path, monkeypatch):
    d, t = make(M, tmp_path)
    save_as(M, monkeypatch, str(tmp_path / "w")); t._btn_ocr_word.click(); M.rec["jobs"][-1]["ok"](1)
    assert M.rec["calls"][-1][0] == "to_word" and M.rec["calls"][-1][1][1] == d.path and M.rec["calls"][-1][1][2] == tmp_path / "w.docx"
    save_as(M, monkeypatch, str(tmp_path / "m")); t._btn_ocr_md.click(); M.rec["jobs"][-1]["ok"](1)
    assert M.rec["ocr"][-1] == ("md", tmp_path / "m.md")
    t._ocr_worker_ref = None
    save_as(M, monkeypatch, str(tmp_path / "e")); t._btn_ocr_xl.click(); job = M.rec["jobs"][-1]
    assert job["total"] == 3 and job["fn"](lambda *a: None, lambda: False) == "ok" and M.rec["ocr"][-1] == ("xl", tmp_path / "e.xlsx")
    job["ok"]("ok"); assert "e.xlsx" in M.rec["info"][-1][1]


def test_images(M, tmp_path, monkeypatch):
    d, t = make(M, tmp_path)
    M.state["result"] = None; t._btn_img.click(); assert M.rec["jobs"] == [] and M.rec["dlg"]["args"] == (2, str(d.path.parent / "doc_images"), "doc")
    out = tmp_path / "imgs"; out.mkdir(); (out / "p1.png").write_bytes(b"x")
    M.state["result"] = dict(folder=str(out), prefix="p", fmt="png", dpi=150, pages=[1, 2], quality=90, grayscale=False)
    t._confirm_replace = lambda title, n: False; t._btn_img.click(); assert M.rec["jobs"] == []
    asked = []; t._confirm_replace = lambda title, n: asked.append(n) or True; t._btn_img.click()
    assert asked == [1] and len(M.rec["jobs"]) == 1
    job = M.rec["jobs"][0]; assert job["total"] == 2
    assert job["fn"](lambda *a: None, lambda: False) == ["x"]
    c = M.rec["calls"][-1]; assert c[0] == "export_images" and c[1][1:8] == (out, "png", 150, [1, 2], 90, "p", False)
    job["ok"](["a", "b"]); assert "2" in M.rec["info"][-1][1] and str(out) in M.rec["info"][-1][1]
    job["fail"]("x"); assert "x" in M.rec["err"][-1][1]
    t._img_worker_ref.running = True; n = len(M.rec["jobs"]); t._btn_img.click(); assert len(M.rec["jobs"]) == n
    d2, t2 = make(M, tmp_path, with_viewer=False); M.state["result"] = None; t2._btn_img.click(); assert M.rec["dlg"]["args"][0] == 0


def test_batch_without_document(M, tmp_path):
    d, t = make(M, tmp_path); d.is_open = False; t._btn_batch.click(); assert M.rec["dlg"]["batch"]


def test_office_to_pdf(M, tmp_path, monkeypatch):
    d, t = make(M, tmp_path); d.is_open = False
    M.state["engine"] = None; t._btn_office2pdf.click(); assert len(M.rec["err"]) == 1
    M.state["engine"] = "msoffice"
    monkeypatch.setattr(M.QFileDialog, "getOpenFileNames", staticmethod(lambda *a, **k: ([str(tmp_path / "a.docx"), str(tmp_path / "b.xlsx")], "")))
    monkeypatch.setattr(M.QFileDialog, "getExistingDirectory", staticmethod(lambda *a, **k: str(tmp_path / "out")))
    t._btn_office2pdf.click()
    assert [(c[1][0].name, c[1][1]) for c in M.rec["calls"]] == [("a.docx", tmp_path / "out" / "a.pdf"), ("b.xlsx", tmp_path / "out" / "b.pdf")]
    assert "Microsoft Office" in M.rec["info"][-1][1] and "2" in M.rec["info"][-1][1]
    M.state["fail"] = "office_to_pdf"; t._btn_office2pdf.click()
    assert "a.docx" in M.rec["err"][-1][1] and "b.xlsx" in M.rec["err"][-1][1]
    M.state["engine"] = "libreoffice"; M.state["fail"] = None; t._btn_office2pdf.click(); assert "LibreOffice" in M.rec["info"][-1][1]
    monkeypatch.setattr(M.QFileDialog, "getExistingDirectory", staticmethod(lambda *a, **k: "")); n = len(M.rec["calls"]); t._btn_office2pdf.click(); assert len(M.rec["calls"]) == n
    monkeypatch.setattr(M.QFileDialog, "getOpenFileNames", staticmethod(lambda *a, **k: ([], ""))); t._btn_office2pdf.click(); assert len(M.rec["calls"]) == n


def test_image_to_pdf(M, tmp_path, monkeypatch):
    d, t = make(M, tmp_path); d.is_open = False
    monkeypatch.setattr(M.QFileDialog, "getOpenFileNames", staticmethod(lambda *a, **k: ([str(tmp_path / "1.png"), str(tmp_path / "2.jpg")], "")))
    save_as(M, monkeypatch, str(tmp_path / "out")); t._btn_img2pdf.click()
    c = M.rec["calls"][-1]; assert c[0] == "image_to_pdf" and c[1] == ([tmp_path / "1.png", tmp_path / "2.jpg"], tmp_path / "out.pdf")
    save_as(M, monkeypatch, ""); n = len(M.rec["calls"]); t._btn_img2pdf.click(); assert len(M.rec["calls"]) == n
    save_as(M, monkeypatch, str(tmp_path / "o2")); M.state["fail"] = "image_to_pdf"; t._btn_img2pdf.click(); assert len(M.rec["err"]) == 1
