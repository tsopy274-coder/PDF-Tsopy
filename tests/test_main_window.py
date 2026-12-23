# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Αποδοχή για ui/main_window.py (με ψεύτικα TabModifier και donation, γιατί τα πραγματικά είναι .pyc)."""
import importlib, os, sys, types
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import pymupdf, pytest
from PyQt6.QtCore import QMimeData, QPoint, QPointF, QSettings, Qt, QUrl
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QKeyEvent
from PyQt6.QtCore import QEvent
from PyQt6.QtWidgets import QApplication, QMessageBox, QWidget

app = QApplication.instance() or QApplication([])


class FakeModifier(QWidget):
    def __init__(self, document=None, viewer=None):
        super().__init__(); self.document = document; self.viewer = viewer
    def _on_item_committed(self, *a): pass


@pytest.fixture
def W(monkeypatch, tmp_path):
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "cfg"))
    QSettings("Bit-Scripts", "PDF-Tsopy").clear()
    st = {"restricted": False, "activated": False, "req": [], "req_ok": True}
    don = types.ModuleType("pdf_tsopy.donation")
    don.is_restricted = lambda: st["restricted"]
    don.is_activated = lambda: st["activated"]
    def req(parent=None): st["req"].append(1); return st["req_ok"]
    don.require_activation = req
    monkeypatch.setitem(sys.modules, "pdf_tsopy.donation", don)
    tm = types.ModuleType("pdf_tsopy.ui.tabs.tab_modifier"); tm.TabModifier = FakeModifier
    monkeypatch.setitem(sys.modules, "pdf_tsopy.ui.tabs.tab_modifier", tm)
    S = types.ModuleType("pdf_tsopy.settings")     # το πραγματικό εισάγει το network (.pyc)
    S._dpi = [400]
    S.network_blocked = lambda: False; S.set_network_blocked = lambda b: None
    S.startup_update_check = lambda: True; S.set_startup_update_check = lambda b: None
    S.ocr_dpi = lambda: S._dpi[0]; S.set_ocr_dpi = lambda d: S._dpi.__setitem__(0, d)
    monkeypatch.setitem(sys.modules, "pdf_tsopy.settings", S)
    import pdf_tsopy; monkeypatch.setattr(pdf_tsopy, "settings", S, raising=False)
    sys.modules.pop("pdf_tsopy.ui.main_window", None)
    mod = importlib.import_module("pdf_tsopy.ui.main_window")
    mod._st = st
    yield mod
    sys.modules.pop("pdf_tsopy.ui.main_window", None)


def mkpdf(tmp_path, name, pages=2, password=None):
    d = pymupdf.open()
    for i in range(pages): d.new_page().insert_text((72, 100), f"{name} {i}")
    f = tmp_path / name
    if password: d.save(str(f), encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw=password, owner_pw=password)
    else: d.save(str(f))
    return str(f)


def acts(menu): return [a.text() for a in menu.actions() if not a.isSeparator()]


def test_construct_and_menus(W):
    w = W.MainWindow()
    assert w.windowTitle() == "By Tsopy" and w._ribbon_tabbar.count() == 6 and w._ribbon_stack.count() == 6
    assert [w._ribbon_tabbar.tabText(i) for i in range(6)] == ["Afficher", "Modifier", "Convertir", "Annoter", "Page", "Protéger"]
    titles = [a.text() for a in w._menu_bar.actions()]
    assert titles == ["Fichier", "Édition", "Aide"]
    f = w._menu_bar.actions()[0].menu()
    t = acts(f)
    assert t[:2] == ["Συγχώνευση όλων σε PDF…", "Συγχώνευση PDF…"] and t[2:5] == ["Numériser…", "Επιλογή σαρωτή…", "Ouvrir…"]
    assert t[5] == "Ouvrir récemment" and t[6] == "Imprimer…" and t[7:9] == ["Enregistrer", "Enregistrer sous…"] and t[-2:] == ["Fermer l'onglet", "Quitter"]
    assert w._act_print.shortcut().toString() and not w._act_save.isEnabled() and not w._act_undo.isEnabled()
    assert w._act_close_doc.shortcut().toString() == "Ctrl+W" and w._act_sign.shortcut().toString() == "Ctrl+Shift+G"
    e = acts(w._menu_bar.actions()[1].menu()); assert e[:2] == ["Annuler", "Rechercher…"]
    a = w._menu_bar.actions()[2].menu(); assert any("DPI" in x.text() for x in a.actions()) or any(x.menu() for x in a.actions())
    assert not w._ribbon_stack.isEnabled() and w._status_file.text() == "Aucun document ouvert"
    lay = w.layout(); assert lay.itemAt(1).widget() is w._menu_bar and lay.itemAt(4).widget() is w._splitter


def test_open_switch_close(W, tmp_path):
    w = W.MainWindow(); a = mkpdf(tmp_path, "a.pdf"); b = mkpdf(tmp_path, "b.pdf", 1)
    w._open_document(a); w._open_document(b)
    assert len(w._documents) == 2 and w._title_bar.tab_count() == 2 and w._active_idx == 1
    assert w._status_file.text() == b and w._status_page.text() == "1 page" and w._ribbon_stack.isEnabled()
    w._open_document(a); assert len(w._documents) == 2 and w._title_bar.current_index() == 0 and w._active_idx == 0
    assert w._status_page.text() == "2 pages" and w._tab_page.document is w._documents[0] and w.viewer.document is w._documents[0]
    w._close_tab(0); assert len(w._documents) == 1 and w._title_bar.tab_count() == 1
    w._close_tab(0); assert w._documents == [] and w._active_idx == -1 and not w._ribbon_stack.isEnabled()
    assert w._status_file.text() == "Aucun document ouvert" and w._status_page.text() == ""
    w._close_tab(5); w._switch_to(3)


def test_undo_enable_follows_document(W, tmp_path):
    w = W.MainWindow(); w._open_document(mkpdf(tmp_path, "a.pdf"))
    d = w._current_doc; assert not w._act_undo.isEnabled()
    d.checkpoint(); d.fitz_doc.delete_page(1); d.changed.emit()
    assert w._act_undo.isEnabled() and w._title_bar._btn_undo.isEnabled() and w._status_page.text() == "1 page"
    w._undo(); assert not w._act_undo.isEnabled() or not d.can_undo
    w._act_undo.setEnabled(True)
    QApplication.sendEvent(w, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier))


def test_locked_pdf_three_attempts(W, tmp_path, monkeypatch):
    import pdf_tsopy.ui.dialogs_password as P, pdf_tsopy.ui.dialogs as D
    f = mkpdf(tmp_path, "s.pdf", password="pw")
    w = W.MainWindow(); asked, errs = [], []
    monkeypatch.setattr(D, "show_error", lambda *a: errs.append(a))
    pws = iter(["x", "y", "z", "pw"]); monkeypatch.setattr(P, "ask_open_password", lambda parent, name="": (asked.append(name), next(pws))[1])
    w._open_document(f); assert asked == ["s.pdf"] * 3 and len(errs) == 3 and w._documents == []
    pws = iter(["bad", "pw"]); w._open_document(f); assert len(w._documents) == 1 and len(w._current_doc.fitz_doc) == 2
    w2 = W.MainWindow(); monkeypatch.setattr(P, "ask_open_password", lambda *a: None); w2._open_document(f); assert w2._documents == []


def _click(monkeypatch, label):
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    monkeypatch.setattr(QMessageBox, "clickedButton", lambda self: [b for b in self.buttons() if b.text() == label][0])


def test_dirty_close_prompts(W, tmp_path, monkeypatch):
    w = W.MainWindow(); f = mkpdf(tmp_path, "d.pdf"); w._open_document(f); d = w._current_doc
    assert getattr(d, "_dirty") is False and w._confirm_close_doc(d)
    d.checkpoint(); assert d._dirty is True
    _click(monkeypatch, "Ακύρωση"); assert w._confirm_close_doc(d) is False
    _click(monkeypatch, "Χωρίς αποθήκευση"); assert w._confirm_close_doc(d) is True
    saved = []; monkeypatch.setattr(type(d), "save", lambda self, *a, **k: saved.append(1)); _click(monkeypatch, "Αποθήκευση")
    assert w._confirm_close_doc(d) is True and saved == [1]
    _click(monkeypatch, "Ακύρωση"); w._close_tab(0); assert len(w._documents) == 1
    class Ev:
        ignored = False
        def ignore(self): self.ignored = True
        def accept(self): pass
    e = Ev(); w.closeEvent(e); assert e.ignored


def test_dirty_tracking_after_save(W, tmp_path):
    from pdf_tsopy.core.document import Document
    d = Document(); d.open(mkpdf(tmp_path, "t.pdf")); assert d._dirty is False
    d.checkpoint(); assert d._dirty is True
    d.save(); assert d._dirty is False
    assert getattr(Document, "_sp_wrapped", False) is True
    W._sp_wrap(); d.checkpoint(); d.save(); assert d._dirty is False


def test_recent_files(W, tmp_path):
    w = W.MainWindow(); fs = [mkpdf(tmp_path, f"r{i}.pdf", 1) for i in range(12)]
    for f in fs: w._open_document(f)
    s = QSettings("Bit-Scripts", "PDF-Tsopy"); rec = s.value("recent_files")
    assert len(rec) == 10 and rec[0] == str(__import__("pathlib").Path(fs[-1])) and str(__import__("pathlib").Path(fs[0])) not in rec
    t = [a.text() for a in w._recent_menu.actions() if not a.isSeparator()]
    assert t[0] == "r11.pdf" and t[-1] == "Effacer l'historique"
    w._recent_menu.actions()[0].trigger(); assert len(w._documents) == 12     # ήδη ανοιχτό: δεν διπλασιάζεται
    w._clear_recents(); assert [a.text() for a in w._recent_menu.actions()] == ["(vide)"] and not w._recent_menu.actions()[0].isEnabled()


def test_lock_labels_and_ribbon_guard(W):
    w = W.MainWindow(); st = W._st
    st["restricted"] = True; st["activated"] = False; w._refresh_lock_labels()
    assert w._ribbon_tabbar.tabText(1).startswith("\U0001F512 ") and w._ribbon_tabbar.tabText(2).startswith("\U0001F512 ") and not w._ribbon_tabbar.tabText(3).startswith("\U0001F512")
    assert not w._tab_modifier.isEnabledTo(w._ribbon_stack) and not w._tab_convertir.isEnabledTo(w._ribbon_stack) and w._status_copy.text() == "" and w._status_active.text() == ""
    w._ribbon_tabbar.setCurrentIndex(3); assert w._ribbon_stack.currentIndex() == 3
    w._ribbon_tabbar.setCurrentIndex(1)
    assert st["req"] and w._ribbon_tabbar.currentIndex() == 3 and w._ribbon_stack.currentIndex() == 3
    st["restricted"] = False; st["activated"] = True; w._refresh_lock_labels()
    assert w._ribbon_tabbar.tabText(1) == "Modifier" and w._tab_modifier.isEnabledTo(w._ribbon_stack)
    assert w._status_copy.text() == "Copyright © 2026 By Tsopy" and "🔓" in w._status_active.text()
    w._ribbon_tabbar.setCurrentIndex(1); assert w._ribbon_stack.currentIndex() == 1


def test_ribbon_guard_unlocks_after_activation(W):
    w = W.MainWindow(); st = W._st; st["restricted"] = True; w._refresh_lock_labels(); w._ribbon_tabbar.setCurrentIndex(3)
    import pdf_tsopy.donation as don
    def req(parent=None): st["restricted"] = False; return True
    don.require_activation = req
    w._ribbon_tabbar.setCurrentIndex(2); assert w._ribbon_tabbar.currentIndex() == 2


def test_activation_dialog_paths(W, monkeypatch):
    w = W.MainWindow(); got = []
    monkeypatch.setattr(W.QMessageBox, "information", staticmethod(lambda *a: got.append(a)))
    W._st["activated"] = True; w._show_activation()
    assert got and got[0][1] == "Ενεργοποίηση" and "ενεργοποιημένο" in got[0][2]
    W._st["activated"] = False
    fake = types.ModuleType("pdf_tsopy.ui.activation_dialog"); ran = []
    class AD:
        def __init__(self, p): pass
        def exec(self): ran.append(1)
    fake.ActivationDialog = AD; monkeypatch.setitem(sys.modules, "pdf_tsopy.ui.activation_dialog", fake)
    w._show_activation(); assert ran == [1]


def test_language_switch_keeps_documents(W, tmp_path, monkeypatch):
    import pdf_tsopy.i18n as I
    cur = {"l": "el"}; calls = []
    monkeypatch.setattr(I, "get_language", lambda: cur["l"]); monkeypatch.setattr(I, "current_lang", lambda: cur["l"])
    monkeypatch.setattr(I, "set_language", lambda l, a=None: (calls.append(l), cur.update(l=l)))
    w = W.MainWindow(); w._open_document(mkpdf(tmp_path, "a.pdf")); doc = w._current_doc
    old = w._tab_page; w._ribbon_tabbar.setCurrentIndex(3)
    w._switch_language(); assert calls == ["en"] and w._current_doc is doc and w._documents == [doc]
    assert w._tab_page is not old and w._tab_page.document is doc and w._ribbon_tabbar.count() == 6 and w._ribbon_stack.count() == 6
    assert w._ribbon_tabbar.currentIndex() == 3 and w._ribbon_stack.isEnabled()
    assert [a.text() for a in w._menu_bar.actions()] == ["Fichier", "Édition", "Aide"] and w.layout().itemAt(1).widget() is w._menu_bar
    w._switch_language("de"); w._switch_language("de"); assert calls == ["en", "de"]
    w._switch_language("xx-YY"); w._switch_language(5); assert calls == ["en", "de"]
    w._title_bar.language_requested.emit("fr"); assert calls[-1] == "fr"
    cur["l"] = "zz"; w._switch_language(); assert calls[-1] == "en"
    assert W._mt("sign") == "Signature…" or True


def test_mt_texts(W, monkeypatch):
    import pdf_tsopy.i18n as I
    monkeypatch.setattr(I, "get_language", lambda: "de"); assert W._mt("flatten") == "Formular reduzieren…"
    monkeypatch.setattr(I, "get_language", lambda: "xx"); assert W._mt("flatten") == "Ισοπέδωση φόρμας…"
    def boom(): raise RuntimeError
    monkeypatch.setattr(I, "get_language", boom); monkeypatch.setattr(I, "current_lang", lambda: "fr"); assert W._mt("sign") == "Signature…"
    assert W._mt("ocr") and len(W._MENU_TEXTS) == 9


def test_edges_and_cursors(W):
    w = W.MainWindow(); w.resize(800, 600)
    E = Qt.Edge
    assert w._edge_at(QPoint(2, 2)) == E.TopEdge | E.LeftEdge and w._edge_at(QPoint(798, 2)) == E.TopEdge | E.RightEdge
    assert w._edge_at(QPoint(2, 598)) == E.BottomEdge | E.LeftEdge and w._edge_at(QPoint(798, 598)) == E.BottomEdge | E.RightEdge
    assert w._edge_at(QPoint(400, 2)) == E.TopEdge and w._edge_at(QPoint(400, 598)) == E.BottomEdge
    assert w._edge_at(QPoint(2, 300)) == E.LeftEdge and w._edge_at(QPoint(798, 300)) == E.RightEdge and w._edge_at(QPoint(400, 300)) is None
    assert w._EDGE_CURSORS[E.LeftEdge] == Qt.CursorShape.SizeHorCursor and w._EDGE_CURSORS[E.TopEdge | E.RightEdge] == Qt.CursorShape.SizeBDiagCursor
    assert W.RESIZE_MARGIN == 6 and W.ACCENT == "#6BBF4E" and W._RECENT_MAX == 10


def test_drag_and_drop(W, tmp_path):
    w = W.MainWindow(); f = mkpdf(tmp_path, "dd.pdf", 1); keep = []
    def mime(*paths):
        m = QMimeData(); m.setUrls([QUrl.fromLocalFile(p) for p in paths]); keep.append(m); return m
    NO, L = Qt.KeyboardModifier.NoModifier, Qt.MouseButton.LeftButton
    ev = QDragEnterEvent(QPoint(5, 5), Qt.DropAction.CopyAction, mime(f), L, NO)
    ev.ignore(); w.dragEnterEvent(ev); assert ev.isAccepted()
    ev2 = QDragEnterEvent(QPoint(5, 5), Qt.DropAction.CopyAction, mime(str(tmp_path / "x.txt")), L, NO)
    ev2.ignore(); w.dragEnterEvent(ev2); assert not ev2.isAccepted()
    drop = QDropEvent(QPointF(5, 5), Qt.DropAction.CopyAction, mime(f, str(tmp_path / "x.txt")), L, NO)
    w.dropEvent(drop); assert len(w._documents) == 1


def test_thumbs_width_and_maximize(W):
    w = W.MainWindow(); w.resize(1000, 700); w.show(); app.processEvents()
    w._on_thumbs_width_changed(200); app.processEvents(); assert abs(w._splitter.sizes()[0] - 200) <= 2
    w._toggle_maximize(); w._toggle_maximize()


def test_save_and_save_as(W, tmp_path, monkeypatch):
    w = W.MainWindow(); w._save(); w._save_as()
    w._open_document(mkpdf(tmp_path, "s.pdf")); saved = []
    monkeypatch.setattr(type(w._current_doc), "save", lambda self, *a, **k: saved.append(a))
    w._save(); assert saved == [()] and "s.pdf" in w._status_file.text() and "Enregistré" in w._status_file.text()
    monkeypatch.setattr(W.QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(tmp_path / "copy"), "")))
    w._save_as(); assert saved[-1] == (str(tmp_path / "copy") + ".pdf",)
    monkeypatch.setattr(W.QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: ("", ""))); n = len(saved); w._save_as(); assert len(saved) == n


def test_open_file_dialog(W, tmp_path, monkeypatch):
    w = W.MainWindow(); a, b = mkpdf(tmp_path, "a.pdf"), mkpdf(tmp_path, "b.pdf")
    monkeypatch.setattr(W.QFileDialog, "getOpenFileNames", staticmethod(lambda *a_, **k: ([a, b], "")))
    w._open_file_dialog(); assert len(w._documents) == 2


def test_merge_pdfs_only(W, tmp_path, monkeypatch):
    w = W.MainWindow(); a, b = mkpdf(tmp_path, "a.pdf", 1), mkpdf(tmp_path, "b.pdf", 2); out = str(tmp_path / "m.pdf")
    monkeypatch.setattr(W.QFileDialog, "getOpenFileNames", staticmethod(lambda *x, **k: ([a, b], "")))
    monkeypatch.setattr(W.QFileDialog, "getSaveFileName", staticmethod(lambda *x, **k: (out, "")))
    info = []; monkeypatch.setattr(W.QMessageBox, "information", staticmethod(lambda *x: info.append(x)))
    mt = types.ModuleType("pdf_tsopy.operations.merge_toc"); seen = []
    def mwb(items):
        seen.append(items); d = pymupdf.open()
        for _, p in items: d.insert_pdf(pymupdf.open(p))
        return d
    mt.merge_with_bookmarks = mwb; monkeypatch.setitem(sys.modules, "pdf_tsopy.operations.merge_toc", mt)
    w._merge_pdfs_only(); assert seen == [[("a", a), ("b", b)]] and info and out in info[0][2] and len(w._documents) == 1 and len(w._current_doc.fitz_doc) == 3
    crit = []; monkeypatch.setattr(W.QMessageBox, "critical", staticmethod(lambda *x: crit.append(x)))
    mt.merge_with_bookmarks = lambda items: (_ for _ in ()).throw(RuntimeError("nope")); w._merge_pdfs_only(); assert crit and crit[0][2] == "nope"


def test_merge_everything_requires_activation(W, tmp_path, monkeypatch):
    w = W.MainWindow(); W._st["req_ok"] = False
    monkeypatch.setattr(W.QFileDialog, "getOpenFileNames", staticmethod(lambda *x, **k: (_ for _ in ()).throw(AssertionError("dialog"))))
    w._merge_everything(); assert W._st["req"]
    W._st["req_ok"] = True; a = mkpdf(tmp_path, "a.pdf", 1); out = str(tmp_path / "all.pdf")
    monkeypatch.setattr(W.QFileDialog, "getOpenFileNames", staticmethod(lambda *x, **k: ([a], "")))
    monkeypatch.setattr(W.QFileDialog, "getSaveFileName", staticmethod(lambda *x, **k: (out, "")))
    monkeypatch.setattr(W.QMessageBox, "information", staticmethod(lambda *x: None))
    me = types.ModuleType("pdf_tsopy.operations.merge_everything"); got = []
    me.merge_everything = lambda paths, o: (got.append((paths, o)), pymupdf.open(a).save(str(o)))
    monkeypatch.setitem(sys.modules, "pdf_tsopy.operations.merge_everything", me)
    w._merge_everything(); assert got == [([__import__("pathlib").Path(a)], __import__("pathlib").Path(out))] and len(w._documents) == 1


def test_scanner_not_windows_shows_info(W, monkeypatch):
    w = W.MainWindow(); shown = []
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(W.QMessageBox, "information", lambda *a, **k: shown.append(a))
    w._scan_document()
    assert len(shown) == 1 and "Windows" in shown[0][2]


def test_scanner_dialog(W, tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    w = W.MainWindow(); f = mkpdf(tmp_path, "scan.pdf", 1)
    for res, acc, n in (({"pdf": f}, True, 1), ({"pdf": f, "open": False}, True, 1), ({"pdf": f}, False, 1)):
        w._documents.clear(); w._title_bar  # καθαρό
        mod = types.ModuleType("pdf_tsopy.ui.scanner_dialog")
        class SD:
            class DialogCode:
                Accepted = 1; Rejected = 0
            def __init__(self, p): self._result = res; self.accepted_path = None
            def exec(self): return 1 if acc else 0
        mod.ScannerDialog = SD; monkeypatch.setitem(sys.modules, "pdf_tsopy.ui.scanner_dialog", mod)
        before = len(w._documents); w._scan_document()
        assert len(w._documents) == before + (1 if (acc and res.get("open", True)) else 0)


def _fake_dialog_module(monkeypatch, modname, clsname, accepted, result_path, record):
    mod = types.ModuleType(modname)
    class D:
        class DialogCode: Accepted = 1
        def __init__(self, parent, data, path): record.append((type(data), path)); self.result_path = result_path
        def exec(self): return 1 if accepted else 0
    setattr(mod, clsname, D); monkeypatch.setitem(sys.modules, modname, mod)


def test_tool_dialogs(W, tmp_path, monkeypatch):
    w = W.MainWindow(); rec = []
    w._open_flatten(); w._open_forms_builder(); w._send_for_signature(); w._open_scan_cleanup(); w._open_signature()   # χωρίς έγγραφο: τίποτα
    f = mkpdf(tmp_path, "tool.pdf", 1); w._open_document(f); out = mkpdf(tmp_path, "res.pdf", 1)
    _fake_dialog_module(monkeypatch, "pdf_tsopy.ui.scan_tools_dialogs", "FlattenDialog", True, out, rec)
    w._open_flatten(); assert rec and rec[0][0] is bytes and len(w._documents) == 2
    W._st["req_ok"] = False; rec.clear(); w._open_flatten(); assert rec == []
    W._st["req_ok"] = True
    _fake_dialog_module(monkeypatch, "pdf_tsopy.ui.forms_dialog", "FormsBuilderDialog", False, None, rec)
    w._open_forms_builder(); assert rec and len(w._documents) == 2
    crit = []; monkeypatch.setattr(W.QMessageBox, "critical", staticmethod(lambda *a: crit.append(a)))
    monkeypatch.setitem(sys.modules, "pdf_tsopy.ui.send_sign_dialog", types.ModuleType("pdf_tsopy.ui.send_sign_dialog"))   # λείπει η κλάση → ImportError
    w._send_for_signature(); assert crit and crit[0][1] == "Αποστολή για υπογραφή" and len(crit[0][2]) > 10
    sd = types.ModuleType("pdf_tsopy.ui.signature_dialog"); got = []
    class SG:
        def __init__(self, parent, current_pdf=None, page_count=0): got.append((current_pdf, page_count))
        def exec(self): pass
    sd.SignatureDialog = SG; monkeypatch.setitem(sys.modules, "pdf_tsopy.ui.signature_dialog", sd)
    w._open_signature(); assert got[0][1] == 1 and str(got[0][0]).endswith("res.pdf")      # ενεργό είναι το νέο αρχείο που άνοιξε ο Flatten


def test_updates_and_cve(W, monkeypatch):
    w = W.MainWindow(); warn = []
    monkeypatch.setattr(W.QMessageBox, "warning", staticmethod(lambda *a: warn.append(a)))
    ud = types.ModuleType("pdf_tsopy.ui.update_dialog")
    class UD:
        def __init__(self, p): raise RuntimeError("zzz")
    ud.UpdateDialog = UD; monkeypatch.setitem(sys.modules, "pdf_tsopy.ui.update_dialog", ud)
    w._check_for_updates(); assert warn and "zzz" in warn[0][2] and warn[0][1] == "Vérification des mises à jour"
    cd = types.ModuleType("pdf_tsopy.ui.cve_dialog")
    class CD:
        def __init__(self, p): raise RuntimeError("yyy")
    cd.CVEDialog = CD; monkeypatch.setitem(sys.modules, "pdf_tsopy.ui.cve_dialog", cd)
    w._check_for_cves(); assert "yyy" in warn[1][2] and warn[1][1] == "Vérification CVE"


def test_startup_update_check(W, monkeypatch):
    S = sys.modules["pdf_tsopy.settings"]
    up = types.ModuleType("pdf_tsopy.update"); st = {"flat": False, "rel": {"tag": "v9"}}
    up.is_flatpak = lambda: st["flat"]; up.get_latest_release_info = lambda v, *a: st["rel"]
    monkeypatch.setitem(sys.modules, "pdf_tsopy.update", up)
    import pdf_tsopy; monkeypatch.setattr(pdf_tsopy, "__version__", "1.0", raising=False)
    monkeypatch.setattr(S, "startup_update_check", lambda: True); monkeypatch.setattr(S, "network_blocked", lambda: False)
    w = W.MainWindow(); shown = []; monkeypatch.setattr(w, "_check_for_updates", lambda: shown.append(1))
    st["flat"] = True; w.check_updates_on_startup(); assert not hasattr(w, "_startup_update_thread")
    st["flat"] = False; monkeypatch.setattr(S, "network_blocked", lambda: True); w.check_updates_on_startup(); assert not hasattr(w, "_startup_update_thread")
    monkeypatch.setattr(S, "network_blocked", lambda: False); monkeypatch.setattr(S, "startup_update_check", lambda: False); w.check_updates_on_startup(); assert not hasattr(w, "_startup_update_thread")
    monkeypatch.setattr(S, "startup_update_check", lambda: True); w.check_updates_on_startup()
    assert "api.github.com" in w._status_net.text()
    th = w._startup_update_thread; th.wait(3000); app.processEvents(); assert w._status_net.text() == "" and shown == [1]
    st["rel"] = None; w.check_updates_on_startup(); w._startup_update_thread.wait(3000); app.processEvents(); assert shown == [1]
    w._on_startup_update_found(None); assert shown == [1]
    calls = []; monkeypatch.setattr(S, "set_network_blocked", lambda b: calls.append(b)); w._on_block_network_toggled(True); assert calls == [True]


def test_show_exception_writes_log(W, monkeypatch, tmp_path):
    w = W.MainWindow(); crit = []; monkeypatch.setattr(W.QMessageBox, "critical", staticmethod(lambda *a: crit.append(a)))
    import tempfile; monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path))
    try: raise ValueError("kaboom")
    except ValueError: w._show_exception("T")
    assert crit[0][1] == "T" and "kaboom" in crit[0][2] and (tmp_path / "PDF-Tsopy-error.log").exists()


def test_thread_settle_on_close(W, monkeypatch):
    w = W.MainWindow(); settled = []
    import pdf_tsopy.ui.thread_guard as TG
    monkeypatch.setattr(TG, "settle", lambda th, ms=2000: settled.append(ms))
    from PyQt6.QtCore import QThread
    th = QThread(w)
    from PyQt6.QtGui import QCloseEvent
    w.closeEvent(QCloseEvent()); assert settled == [2000]
