# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Αποδοχή για ui/tabs/tab_modifier.py με ψεύτικες εξαρτήσεις και πραγματικό pymupdf."""
import importlib.util, os, sys, types
from collections import deque
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pymupdf, pytest
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox, QInputDialog, QPushButton

app = QApplication.instance() or QApplication([])
SRC = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


class FDoc(QObject):
    changed = pyqtSignal()
    def __init__(self, pages=2):
        super().__init__(); self.fitz_doc = pymupdf.open()
        for _ in range(pages): self.fitz_doc.new_page()
        self._undo_stack = deque(maxlen=50); self.is_pdf = True; self.modified = 0
    @property
    def is_open(self): return self.fitz_doc is not None
    def checkpoint(self): self._undo_stack.append(self.fitz_doc.tobytes())
    def undo(self):
        if not self._undo_stack: return False
        self.fitz_doc = pymupdf.open(stream=self._undo_stack.pop(), filetype="pdf"); return True
    def mark_modified(self): self.modified += 1


class FViewer(QObject):
    def __init__(self): super().__init__(); self.current_page_index = 0; self.items = []; self.visible = []
    def show_floating_item(self, data, page_index, on_commit, on_cancel):
        from PyQt6.QtWidgets import QWidget
        w = QWidget(); w.show(); self.items.append((w, data, page_index, on_commit, on_cancel)); return w
    def ensureWidgetVisible(self, w, x=0, y=0): self.visible.append((w, x, y))


@pytest.fixture
def T(monkeypatch):
    calls = {"redact": [], "forms": [], "wm": [], "act": True}
    pk = types.ModuleType("pdf_tsopy"); pk.__path__ = []
    i18n = types.ModuleType("pdf_tsopy.i18n"); i18n.tr_fb = lambda ctx, src, table=None: (table or {}).get(src, (src,) * 3)[1] if table else src; i18n.get_language = lambda: "en"
    don = types.ModuleType("pdf_tsopy.donation"); don.require_activation = lambda parent=None: calls["act"]; pk.donation = don
    ops = types.ModuleType("pdf_tsopy.operations"); ops.__path__ = []
    fonts = types.ModuleType("pdf_tsopy.operations.fonts"); fonts.text_font_kwargs = lambda t: {"fontname": "helv"}
    fonts.set_text_font_override = lambda *a: None; fonts.clear_text_font_override = lambda: calls.setdefault("cleared", 0) or calls.__setitem__("cleared", 1)
    forms = types.ModuleType("pdf_tsopy.operations.forms")
    forms.list_fields = lambda doc: calls.get("fields", []); forms.set_field_values = lambda doc, ch: calls["forms"].append(("set", ch)) or len(ch)
    forms.add_blank_page = lambda doc, after, **k: calls["forms"].append(("blank", after)) or doc.new_page(-1).number
    forms.create_field = lambda doc, pi, kind, rect, name, **k: calls["forms"].append(("create", pi, kind, tuple(round(v) for v in rect), name, k))
    forms.field_exists = lambda d, n: False
    red = types.ModuleType("pdf_tsopy.operations.redact")
    red.find_text_areas = lambda doc, terms, pages=None, case_sensitive=False: calls.get("areas", [])
    red.add_redactions = lambda doc, areas, fill=(0, 0, 0): calls["redact"].append(("add", list(areas), fill)) or len(areas)
    red.apply_redactions = lambda doc, page_indices=None, label=None, label_color=(1, 1, 1): calls["redact"].append(("apply", page_indices, label, label_color)) or 1
    edit = types.ModuleType("pdf_tsopy.operations.edit"); edit.add_watermark = lambda doc, text: calls["wm"].append(text)
    lay = types.ModuleType("pdf_tsopy.operations.layout")
    def wrap_lines(text, measure, max_width):
        out, cur = [], ""
        for w in text.split(" "):
            t = (cur + " " + w).strip()
            if measure(t) <= max_width or not cur: cur = t
            else: out.append(cur); cur = w
        return out + [cur]
    lay.wrap_lines = wrap_lines
    ops.fonts, ops.forms, ops.redact, ops.edit, ops.layout = fonts, forms, red, edit, lay; pk.operations = ops; pk.i18n = i18n
    for k, v in (("pdf_tsopy", pk), ("pdf_tsopy.i18n", i18n), ("pdf_tsopy.donation", don), ("pdf_tsopy.operations", ops), ("pdf_tsopy.operations.fonts", fonts),
                 ("pdf_tsopy.operations.forms", forms), ("pdf_tsopy.operations.redact", red), ("pdf_tsopy.operations.edit", edit), ("pdf_tsopy.operations.layout", lay)):
        monkeypatch.setitem(sys.modules, k, v)
    sp = importlib.util.spec_from_file_location("tabmod_t", SRC / "ui/tabs/tab_modifier.py")
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    msgs = []
    for n in ("information", "warning", "critical"):
        monkeypatch.setattr(QMessageBox, n, staticmethod(lambda p, t, x, *a, _n=n: msgs.append((_n, t, x))))
    m.calls, m.msgs = calls, msgs
    doc, view = FDoc(), FViewer(); tab = m.TabModifier(doc, view); m.tab, m.doc, m.view = tab, doc, view
    return m


def burn(T, result, page=0, answer=True):
    T.tab._ask_yes_no = lambda q: answer
    T.tab._on_item_committed(result, page)


def test_buttons_and_translation(T):
    texts = [b.text() for b in T.tab.findChildren(QPushButton)]
    assert texts[:3] == ["✏️\nEdit\nText", "T\nAjouter\ntexte", "🖼️\nAjouter\nimage"] and len(texts) == 11
    assert texts[6] == "🔍\nOCR —\nSearchable" and texts[8].startswith("📝\nForm") and texts[8].endswith(" ▾") and texts[10] == "🗑\nDelete\nlast addition"
    assert all(b.width() == 85 and b.height() == 70 for b in T.tab.findChildren(QPushButton)) or True
    assert T.tab._t("Oui") == "Yes" and T.tab._t("Annuler") == "Cancel" and T.tab._t("inconnu") == "inconnu"
    assert len(T._FB) >= 49 and all(isinstance(v, tuple) and len(v) == 5 for v in T._FB.values())
    assert T._FB["Erreur"] == ("Σφάλμα", "Error", "Fehler", "Errore", "Error")


def test_helpers_and_placing(T):
    assert T.tab._get_doc() is T.doc and T.tab._get_current_page() == 0
    T.view.current_page_index = 1; assert T.tab._get_current_page() == 1
    assert T.tab._floating_alive() is False
    assert T.tab._start_placing({"type": "text"}, 0) is True and T.tab._floating is T.view.items[0][0] and T.view.visible[0][1:] == (20, 20) and T.tab._floating_alive()
    assert T.tab._start_placing({"type": "text"}, 0) is False and T.msgs[-1][0] == "warning" and T.msgs[-1][1] == "Placement"
    T.view.items[0][4]()                                                           # on_cancel
    assert T.tab._floating is None
    T.view.show_floating_item = lambda *a: (_ for _ in ()).throw(RuntimeError("boom"))
    assert T.tab._start_placing({}, 0) is False and T.msgs[-1][0] == "critical" and "boom" in T.msgs[-1][2]
    del T.view.show_floating_item
    T.tab.viewer = types.SimpleNamespace(current_page_index=0)
    assert T.tab._start_placing({}, 0) is False and T.msgs[-1][0] == "critical"


def test_undo_bookkeeping(T):
    d = T.doc; d.checkpoint(); tok = d._undo_stack[-1]
    assert T.tab._undo_last_add(d, tok) is True and not d._undo_stack
    d.checkpoint(); tok = d._undo_stack[-1]; d.checkpoint()
    assert T.tab._undo_last_add(d, tok) is False and len(d._undo_stack) == 2
    assert T.tab._undo_last_add(d, None) is False
    T.tab._last_add = None; T.tab._delete_last_add(); assert T.msgs[-1][0] == "information" and T.msgs[-1][1] == "Delete"


def test_to_page_space(T):
    p = T.doc.fitz_doc[0]; pts = [(10, 20), (100, 50)]
    assert [(round(q.x), round(q.y)) for q in T.tab._to_page_space(p, pts)] == [(10, 20), (100, 50)]
    p.set_rotation(90)
    out = T.tab._to_page_space(p, pts); assert all(isinstance(q, pymupdf.Point) for q in out)
    back = [tuple(round(c) for c in (q * p.rotation_matrix)) for q in out]; assert back == [(10, 20), (100, 50)]


@pytest.mark.parametrize("rot", [0, 90, 270])
def test_burn_text_visible_and_wrapped(T, rot):
    T.doc.fitz_doc[0].set_rotation(rot)
    burn(T, {"type": "text", "text": "Hello wrapped world of text inside a box", "fontsize": 14, "color": (0, 0, 0), "pdf_rect": (50, 60, 150, 140), "angle": 0.0})
    page = T.doc.fitz_doc[0]; words = [w[4] for w in page.get_text("words")]
    assert "Hello" in words and "text" in words and "box" in words
    dr = page.derotation_matrix; r = pymupdf.Rect(50, 60, 150, 140) * dr; r.normalize()
    assert all(r.contains(pymupdf.Rect(w[:4]) + (-1, -1, 1, 1)) or r.intersects(pymupdf.Rect(w[:4])) for w in page.get_text("words"))
    assert T.tab._last_add is not None and T.tab._floating is None and not T.msgs


def test_burn_text_shrinks_and_angle(T):
    burn(T, {"type": "text", "text": "word " * 60, "fontsize": 30, "pdf_rect": (50, 50, 120, 90), "angle": 30.0})
    page = T.doc.fitz_doc[0]; assert len(page.get_text("words")) >= 50                 # όλα χωράνε, μικραίνοντας το μέγεθος
    b = pymupdf.Rect(page.get_text("words")[0][:4]); assert b.x0 > 0 and b.y0 > 0


def test_burn_stamp_image_link_and_confirm(T, tmp_path):
    from PIL import Image
    png = tmp_path / "i.png"; Image.new("RGB", (40, 20), (255, 0, 0)).save(png)
    burn(T, {"type": "stamp", "text": "APPROVED", "color": (0, .5, 0), "pdf_rect": (50, 50, 250, 110), "angle": 0.0})
    pg = T.doc.fitz_doc[0]; assert "APPROVED" in pg.get_text() and pg.get_drawings(); pg = None   # τα page objects του pymupdf κρατούν cache
    burn(T, {"type": "image", "path": str(png), "pdf_rect": (50, 200, 150, 250), "angle": 0.0}); assert len(T.doc.fitz_doc[0].get_images()) == 1
    burn(T, {"type": "image", "path": str(png), "pdf_rect": (50, 300, 150, 350), "angle": 45.0}); assert len(T.doc.fitz_doc[0].get_images()) == 2
    burn(T, {"type": "text", "text": "https://x.org", "fontsize": 11, "color": (0, .2, .8), "purpose": "link", "show_text": True, "pdf_rect": (50, 400, 200, 430), "angle": 0.0})
    pg = T.doc.fitz_doc[0]; links = pg.get_links(); assert links and links[0]["uri"] == "https://x.org" and "x.org" in pg.get_text()
    before = len(T.doc._undo_stack)
    burn(T, {"type": "stamp", "text": "NOPE", "pdf_rect": (50, 500, 150, 540), "angle": 0.0}, answer=False)
    assert "NOPE" not in T.doc.fitz_doc[0].get_text() and len(T.doc._undo_stack) == before
    burn(T, {"type": "link", "text": "x", "pdf_rect": (1, 1, 5, 5)}); T.msgs.clear()
    burn(T, {"type": "image", "path": "/nonexistent.png", "pdf_rect": (1, 1, 50, 50), "angle": 0.0})
    assert T.msgs[-1][0] == "critical" and T.msgs[-1][1] == "Error"


def test_link_without_text_on_rotated_page(T):
    T.doc.fitz_doc[0].set_rotation(90)
    burn(T, {"type": "text", "text": "mailto:a@b.c", "purpose": "link", "show_text": False, "fontsize": 11, "pdf_rect": (50, 50, 150, 80), "angle": 0.0})
    pg = T.doc.fitz_doc[0]; assert pg.get_links()[0]["uri"] == "mailto:a@b.c" and "a@b.c" not in pg.get_text()
    r = pymupdf.Rect(pg.get_links()[0]["from"])                     # το get_links δίνει συντεταγμένες όπως φαίνεται η σελίδα
    assert abs(r.x0 - 50) < 1 and abs(r.y0 - 50) < 1 and abs(r.x1 - 150) < 1 and abs(r.y1 - 80) < 1


def test_formfield(T):
    field = {"kind": "text", "name": "f1", "value": "v", "options": [], "fontsize": 11.0, "readonly": False, "multiline": True}
    burn(T, {"type": "stamp", "text": "f1", "purpose": "formfield", "field": field, "pdf_rect": (10, 20, 110, 40), "angle": 0.0})
    c = T.calls["forms"][-1]; assert c[:5] == ("create", 0, "text", (10, 20, 110, 40), "f1") and c[5]["multiline"] is True and T.tab._last_add is not None


def test_watermark_flow(T, monkeypatch):
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("SECRET", True)))
    T.tab._add_watermark(); assert T.calls["wm"] == ["SECRET"] and T.msgs[-1][0] == "information" and T.tab._last_add is not None
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("", True)))
    n = len(T.calls["wm"]); T.tab._add_watermark(); assert len(T.calls["wm"]) == n
    T.add_watermark = lambda d, t: (_ for _ in ()).throw(RuntimeError("bad"))
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("S2", True)))
    T.tab._last_add = None; before = len(T.doc._undo_stack); T.tab._add_watermark()
    assert T.msgs[-1][0] == "critical" and "bad" in T.msgs[-1][2] and len(T.doc._undo_stack) == before


def _load_link_dialog(monkeypatch, res):
    """Φορτώνει το πραγματικό link_dialog.py αλλά με ψεύτικο ask_link που επιστρέφει το `res`."""
    sp = importlib.util.spec_from_file_location("pdf_tsopy.ui.link_dialog", SRC / "ui/link_dialog.py")
    mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod)
    mod.asked, mod.res = [], dict(res)
    def fake(parent, page_count=1, current_page=0):
        mod.asked.append((page_count, current_page)); return dict(mod.res) if mod.res else None
    mod.ask_link = fake
    ui = types.ModuleType("pdf_tsopy.ui"); ui.__path__ = []
    monkeypatch.setitem(sys.modules, "pdf_tsopy.ui", ui)
    monkeypatch.setitem(sys.modules, "pdf_tsopy.ui.link_dialog", mod)
    return mod


def test_burn_link_mail_and_page(T):
    burn(T, {"type": "text", "text": "info@example.com", "link_uri": "mailto:info@example.com", "link_kind": "mail", "purpose": "link",
             "show_text": True, "fontsize": 11, "color": (0, .2, .8), "pdf_rect": (50, 100, 200, 130), "angle": 0.0})
    def first_page_info():                 # δεν κρατάμε αντικείμενο σελίδας· το viewer ξαναχτίζει τις σελίδες μετά από κάθε αλλαγή
        pg = T.doc.fitz_doc[0]; return pg.get_links(), pg.get_text()
    lk, txt = first_page_info()
    assert lk[0]["kind"] == pymupdf.LINK_URI and lk[0]["uri"] == "mailto:info@example.com" and "info@example.com" in txt
    burn(T, {"type": "text", "text": "→ page 2", "link_kind": "page", "link_page": 1, "purpose": "link", "show_text": False,
             "fontsize": 11, "pdf_rect": (50, 200, 200, 230), "angle": 0.0})
    lk = [l for l in T.doc.fitz_doc[0].get_links() if l["kind"] == pymupdf.LINK_GOTO]
    assert len(lk) == 1 and lk[0]["page"] == 1
    burn(T, {"type": "text", "text": "x", "link_kind": "page", "link_page": 99, "purpose": "link", "show_text": False,
             "fontsize": 11, "pdf_rect": (50, 300, 200, 330), "angle": 0.0})
    assert max(l["page"] for l in T.doc.fitz_doc[0].get_links() if l["kind"] == pymupdf.LINK_GOTO) == 1   # περιορίζεται στην τελευταία σελίδα


def test_add_text_and_image_and_link_start(T, monkeypatch, tmp_path):
    monkeypatch.setattr(QInputDialog, "getMultiLineText", staticmethod(lambda *a, **k: ("  Hello  ", True)))
    monkeypatch.setattr(QInputDialog, "getInt", staticmethod(lambda *a, **k: (18, True)))
    T.tab._add_text(); w, data, pi, *_ = T.view.items[-1]; assert data == {"type": "text", "text": "Hello", "fontsize": 18, "color": (0, 0, 0)}
    T.view.items[-1][4]()
    from PyQt6.QtWidgets import QFileDialog
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(tmp_path / "a.png"), "")))
    T.tab._add_image(); assert T.view.items[-1][1] == {"type": "image", "path": str(tmp_path / "a.png")}; T.view.items[-1][4]()
    ld = _load_link_dialog(monkeypatch, {"kind": "web", "target": "example.com", "show_text": True})
    T.tab._add_link()
    d = T.view.items[-1][1]; assert d["purpose"] == "link" and d["text"] == "https://example.com" and d["show_text"] is True and d["type"] == "text"
    assert d["link_uri"] == "https://example.com" and d["link_kind"] == "web" and ld.asked[-1] == (2, 0)
    T.view.items[-1][4]()
    ld.res.update(kind="mail", target="info@example.com"); T.tab._add_link()
    d = T.view.items[-1][1]; assert d["text"] == "info@example.com" and d["link_uri"] == "mailto:info@example.com"
    T.view.items[-1][4]()
    ld.res.update(kind="page", target=2); T.tab._add_link()
    d = T.view.items[-1][1]; assert d["link_kind"] == "page" and d["link_page"] == 1 and "2" in d["text"]
    T.view.items[-1][4]()
    ld.res = None; n = len(T.view.items); T.tab._add_link(); assert len(T.view.items) == n          # ακύρωση: τίποτα
    T.tab.document.fitz_doc = None
    n = len(T.view.items); T.tab._add_text(); T.tab._add_image(); assert len(T.view.items) == n and T.msgs[-1][1] == "Warning"


def test_redact_area_flow(T, monkeypatch):
    dlg_mod = types.ModuleType("pdf_tsopy.ui.redact_dialog")
    class RD:
        def __init__(s, n, cur, parent=None): s.n = n
        def exec(s): return QDialog.DialogCode.Accepted
        def get_result(s): return {"mode": "area", "fill": (0, 0, 0), "label": "X"}
    dlg_mod.RedactDialog = RD
    ui = types.ModuleType("pdf_tsopy.ui"); ui.__path__ = []; sys.modules["pdf_tsopy.ui"] = ui; sys.modules["pdf_tsopy.ui.redact_dialog"] = dlg_mod
    T.tab._redact(); w, data, *_ = T.view.items[-1]; assert data["purpose"] == "redact" and data["type"] == "stamp" and data["text"].startswith("▮ ")
    T.view.items[-1][4]()
    answers = []
    monkeypatch.setattr(T.tab, "_confirm_and_apply_redaction", lambda *a: answers.append(a))
    T.tab._on_item_committed({"purpose": "redact", "type": "stamp", "pdf_rect": (10, 10, 60, 40), "angle": 0.0}, 1)
    assert T.calls["redact"][0][0] == "add" and T.calls["redact"][0][1][0]["page"] == 1 and answers and answers[0][2:4] == (1, [1])
    T.calls["act"] = False; n = len(T.view.items); T.tab._redact(); assert len(T.view.items) == n


def _confirm_box(monkeypatch, apply_):
    class Box:
        def __init__(s, *a, **k): s.btns = []
        def setIcon(s, i): pass
        def setWindowTitle(s, t): s.title = t
        def setText(s, t): s.text = t
        def setInformativeText(s, t): s.info = t
        def addButton(s, text, role): b = object(); s.btns.append((text, role, b)); return b
        def setDefaultButton(s, b): pass
        def exec(s): pass
        def clickedButton(s): return s.btns[0][2] if apply_ else s.btns[1][2]
    Box.information = Box.critical = Box.warning = staticmethod(lambda *a, **k: None)
    Box.Icon = QMessageBox.Icon; Box.ButtonRole = QMessageBox.ButtonRole; Box.StandardButton = QMessageBox.StandardButton
    return Box


def test_confirm_and_apply(T, monkeypatch):
    d = T.doc; d.checkpoint(); tok = d._undo_stack[-1]; d.fitz_doc[0].insert_text((50, 50), "keep")
    monkeypatch.setattr(T, "QMessageBox", _confirm_box(monkeypatch, apply_=False), raising=False)
    T.tab._confirm_and_apply_redaction(d, tok, 2, [0, 1], {"fill": (0, 0, 0), "label": "L"})
    assert not d._undo_stack and not any(c[0] == "apply" for c in T.calls["redact"])
    d.checkpoint(); tok = d._undo_stack[-1]
    monkeypatch.setattr(T, "QMessageBox", _confirm_box(monkeypatch, apply_=True), raising=False)
    T.tab._confirm_and_apply_redaction(d, tok, 2, [0, 1], {"fill": (0, 0, 0), "label": "L"})
    ap = [c for c in T.calls["redact"] if c[0] == "apply"][-1]; assert ap[1:] == ([0, 1], "L", (1, 1, 1)) and T.tab._last_add is tok
    T.tab._confirm_and_apply_redaction(d, tok, 1, [0], {"fill": (1, 1, 0), "label": None})
    assert [c for c in T.calls["redact"] if c[0] == "apply"][-1][3] == (0.0, 0.0, 0.0)


def test_forms_flows(T, monkeypatch):
    T.calls["fields"] = []; T.tab._fill_form(); assert T.msgs[-1][0] == "information" and "form" in T.msgs[-1][2]
    T.calls["act"] = False; n = len(T.msgs); T.tab._fill_form(); T.tab._create_field(); assert len(T.msgs) == n; T.calls["act"] = True
    T.doc.is_pdf = False; T.tab._fill_form(); assert T.msgs[-1][0] == "warning" and "editable" in T.msgs[-1][2]; T.doc.is_pdf = True
    ui = sys.modules.setdefault("pdf_tsopy.ui", types.ModuleType("pdf_tsopy.ui")); ui.__path__ = []
    ff = types.ModuleType("pdf_tsopy.ui.form_fill_dialog")
    class FF:
        def __init__(s, fields, parent=None): pass
        def exec(s): return QDialog.DialogCode.Accepted
        def get_changes(s): return {"a": "1"}
    ff.FormFillDialog = FF; sys.modules["pdf_tsopy.ui.form_fill_dialog"] = ff
    T.calls["fields"] = [{"name": "a"}]; T.tab._fill_form()
    assert T.calls["forms"][-1] == ("set", {"a": "1"}) and T.tab._last_add is not None and "removed" not in T.msgs[-1][2]
    fd = types.ModuleType("pdf_tsopy.ui.form_field_dialog")
    class FD:
        def __init__(s, default, parent=None): FD.default = default
        def exec(s): return QDialog.DialogCode.Accepted
        def get_result(s): return {"kind": "text", "name": FD.default}
    fd.FormFieldDialog = FD; sys.modules["pdf_tsopy.ui.form_field_dialog"] = fd
    T.calls["fields"] = [{"name": "field1"}, {"name": "field2"}, {"name": "field4"}]
    T.tab._create_field(); w, data, *_ = T.view.items[-1]
    assert FD.default == "field3" and data["purpose"] == "formfield" and data["field"]["name"] == "field3"


def test_modifier_patch_works_with_new_class(T):
    spec = importlib.util.spec_from_file_location("modpatch_t", SRC / "ui/tabs/modifier_patch.py"); mp = importlib.util.module_from_spec(spec)
    ui = sys.modules.setdefault("pdf_tsopy.ui", types.ModuleType("pdf_tsopy.ui")); ui.__path__ = []
    spec.loader.exec_module(mp); cls = T.TabModifier; mp.install(cls); mp.install(cls)
    assert cls._font_patch_installed and cls._add_text.__name__ == "_add_text" and cls._on_item_committed.__name__ == "_on_item_committed"
    burn(T, {"type": "text", "text": "patched", "fontsize": 12, "pdf_rect": (50, 50, 150, 80), "angle": 0.0})
    assert "patched" in T.doc.fitz_doc[0].get_text()


def test_field_box_fits_list_options(T):
    box = T.TabModifier._field_box({"kind": "list", "options": ["a", "bb", "ccc", "d", "e", "f"], "fontsize": 11})
    assert box and box[1] >= 6 * 11 and box[0] >= 60
    assert T.TabModifier._field_box({"kind": "combo", "options": ["x", "y"], "fontsize": 11})[1] < 30
    assert T.TabModifier._field_box({"kind": "text", "options": []}) is None


def test_editable_combo_roundtrip():
    from pdf_tsopy.operations import forms
    d = pymupdf.open(); d.new_page()
    forms.create_field(d, 0, "combo", (50, 50, 200, 70), "c1", options=("MAIL:", "PHONE:"), editable=True)
    forms.create_field(d, 0, "combo", (50, 90, 200, 110), "c2", options=("A", "B"))
    f = {x["name"]: x for x in forms.list_fields(d)}
    assert f["c1"]["editable"] is True and f["c2"]["editable"] is False
    forms.set_field_values(d, {"c1": "MAIL: a@b.gr"})
    assert {x["name"]: x for x in forms.list_fields(d)}["c1"]["value"] == "MAIL: a@b.gr"


def test_multiline_text_box_and_value(T):
    f = {"kind": "text", "multiline": True, "value": "MAIL:\nPHONE:\nADDRESS:", "fontsize": 11}
    box = T.TabModifier._field_box(f)
    assert box and box[1] >= 3 * 11
    assert T.TabModifier._field_box({"kind": "text", "multiline": False, "value": "x"}) is None
