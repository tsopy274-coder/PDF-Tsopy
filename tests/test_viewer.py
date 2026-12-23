# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Αποδοχή για ui/viewer.py (πραγματικό πακέτο· δες και test_viewer_context_menu / test_tab_page_crop)."""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import pymupdf, pytest
from PyQt6.QtCore import QPoint, QPointF, Qt, QEvent, QRect
from PyQt6.QtGui import QPixmap, QWheelEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])


@pytest.fixture
def vw(tmp_path):
    from pdf_tsopy.core.document import Document
    from pdf_tsopy.ui import viewer as V
    d = pymupdf.open()
    for i in range(3):
        p = d.new_page(); p.insert_text((72, 100), f"Hello page {i}", fontsize=14)
    f = tmp_path / "v.pdf"; d.save(str(f))
    doc = Document(); doc.open(str(f))
    v = V.PdfViewer(doc); v.resize(900, 700); v.show(); app.processEvents()
    return V, doc, v


def test_constants(vw):
    V, doc, v = vw
    assert V._ZOOM_LEVELS == [0.25, 0.33, 0.5, 0.67, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0]
    assert (V.ACCENT, V.PAGE_MARGIN, V.PAGE_SPACING) == ("#6BBF4E", 24, 12)


def test_zoom_levels_match_tab(vw):
    V, *_ = vw
    from pdf_tsopy.ui.tabs.tab_afficher import ZOOM_LEVELS
    assert [z for _, z in ZOOM_LEVELS] == V._ZOOM_LEVELS


def test_refresh_pages_and_welcome(vw):
    V, doc, v = vw
    assert len(v._page_widgets) == 3 and all(isinstance(w, V._PageLabel) for w in v._page_widgets)
    assert v._pages_widget.isVisibleTo(v) and not v._welcome.isVisibleTo(v)
    from pdf_tsopy.core.document import Document
    v2 = V.PdfViewer(Document()); v2.show()
    assert v2._page_widgets == [] and v2._welcome.isVisibleTo(v2) and not v2._pages_widget.isVisibleTo(v2)
    v2.grab()  # paintEvent της αρχικής σελίδας δεν σκάει


def test_zoom(vw):
    V, doc, v = vw
    w0 = v._page_widgets[0].width()
    v.set_zoom(2.0); assert v.zoom == 2.0 and abs(v._page_widgets[0].width() - 2 * w0) <= 2
    v.set_zoom(99); assert v.zoom == 4.0
    v.set_zoom(0.01); assert v.zoom == 0.25


def _wheel(v, delta, ctrl):
    mods = Qt.KeyboardModifier.ControlModifier if ctrl else Qt.KeyboardModifier.NoModifier
    e = QWheelEvent(QPointF(50, 50), QPointF(50, 50), QPoint(0, 0), QPoint(0, delta), Qt.MouseButton.NoButton, mods, Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(v.viewport(), e) if False else v.wheelEvent(e)
    return e


def test_ctrl_wheel_steps_and_signal(vw):
    V, doc, v = vw
    got = []; v.zoom_changed.connect(got.append)
    _wheel(v, 120, True); assert v.zoom == 1.25 and got == [1.25]
    _wheel(v, -120, True); _wheel(v, -120, True); assert v.zoom == 0.75
    v.set_zoom(4.0); n = len(got); _wheel(v, 120, True); assert v.zoom == 4.0 and len(got) == n
    before = v.verticalScrollBar().value(); _wheel(v, -120, False); assert v.zoom == 4.0 and len(got) == n


def test_current_page_index_and_scroll(vw):
    V, doc, v = vw
    assert v.current_page_index == 0
    v._scroll_to_page(2); app.processEvents(); assert v.current_page_index == 2
    v.scroll_to_search_result(0); app.processEvents(); assert v.current_page_index == 0
    v._scroll_to_page(99)  # εκτός ορίων: δεν σκάει


def test_search(vw):
    V, doc, v = vw
    res = v.search_in_doc("Hello")
    assert [p for p, _ in res] == [0, 1, 2] and all(r for _, r in res)
    assert v._page_widgets[1]._search_rects
    assert v.search_in_doc("zzzzzz") == [] and not v._page_widgets[1]._search_rects
    v.search_in_doc("Hello"); v.clear_search(); assert not v._page_widgets[0]._search_rects
    v.search_in_doc(""); assert v.search_in_doc("") == []
    v._page_widgets[0].grab()


def _drag(w, p0, p1, mods=Qt.KeyboardModifier.NoModifier):
    QTest.mousePress(w, Qt.MouseButton.LeftButton, mods, p0)
    QTest.mouseMove(w, p1)
    QTest.mouseRelease(w, Qt.MouseButton.LeftButton, mods, p1)
    app.processEvents()


def test_region_selection(vw):
    V, doc, v = vw
    w = v._page_widgets[0]; got = []; w.region_selected.connect(lambda *a: got.append(a))
    w.start_region("crop"); assert w._region_action == "crop"
    z = w._zoom; _drag(w, QPoint(int(100 * z), int(100 * z)), QPoint(int(300 * z), int(400 * z)))
    assert w._region_action is None and len(got) == 1
    i, act, rect = got[0]; assert (i, act) == (0, "crop") and [round(x) for x in rect] == [100, 100, 300, 400]
    w.start_region("export"); _drag(w, QPoint(20, 20), QPoint(22, 22)); assert got[1:] == []   # πολύ μικρό
    w.start_region("x"); QTest.mouseClick(w, Qt.MouseButton.RightButton, pos=QPoint(5, 5)); assert w._region_action is None


def test_esc_cancels_region_and_drawing(vw):
    V, doc, v = vw
    v._page_widgets[1].start_region("erase")
    QTest.keyClick(v, Qt.Key.Key_Escape); assert v._page_widgets[1]._region_action is None
    modes = []; v.draw_mode_changed.connect(modes.append)
    v.set_draw_mode("pencil", (0, 0, 1), 3); assert modes == ["pencil"] and v._page_widgets[0]._draw_kind == "pencil"
    assert v._page_widgets[0]._draw_color == (0, 0, 1) and v._page_widgets[0]._draw_width == 3.0
    QTest.keyClick(v, Qt.Key.Key_Escape); assert v._draw_kind is None and modes == ["pencil", None]
    v.set_draw_mode("rect"); v.refresh(); assert v._page_widgets[2]._draw_kind == "rect"   # διατηρείται μετά το refresh


def test_draw_shapes_signal(vw):
    V, doc, v = vw
    got = []; v.draw_finished.connect(lambda *a: got.append(a))
    v.set_draw_mode("rect"); w = v._page_widgets[1]; z = w._zoom
    _drag(w, QPoint(int(50 * z), int(50 * z)), QPoint(int(150 * z), int(120 * z)))
    (i, kind, pts), = got; assert (i, kind) == (1, "rect") and [(round(x), round(y)) for x, y in pts] == [(50, 50), (150, 120)]
    _drag(w, QPoint(10, 10), QPoint(11, 10)); assert len(got) == 1                 # κλικ χωρίς σύρσιμο
    v.set_draw_mode("pencil")
    QTest.mousePress(w, Qt.MouseButton.LeftButton, pos=QPoint(30, 30))
    for k in range(1, 6): QTest.mouseMove(w, QPoint(30 + 10 * k, 30 + 5 * k))
    QTest.mouseRelease(w, Qt.MouseButton.LeftButton, pos=QPoint(80, 55)); app.processEvents()
    assert got[-1][1] == "pencil" and len(got[-1][2]) >= 4
    v.set_draw_mode("line"); w.grab()
    _drag(w, QPoint(40, 40), QPoint(140, 60), Qt.KeyboardModifier.ShiftModifier)
    (x0, y0), (x1, y1) = got[-1][2]; assert abs(y1 - y0) < 1e-6 and x1 > x0                 # 45° snap → οριζόντια


def test_shift_square_constraint(vw):
    V, doc, v = vw
    w = v._page_widgets[0]; w.set_draw_mode("rect")
    class E:  # ελάχιστο event
        def modifiers(self): return Qt.KeyboardModifier.ShiftModifier
    assert w._draw_constrain((10, 10), (110, 40), E()) == (110, 110)
    assert w._draw_constrain((10, 10), (-40, 30), E()) == (-40, 60)
    class N:
        def modifiers(self): return Qt.KeyboardModifier.NoModifier
    assert w._draw_constrain((10, 10), (110, 40), N()) == (110, 40)


def test_text_selection_signal(vw):
    V, doc, v = vw
    w = v._page_widgets[0]; got = []; w.text_selected.connect(lambda p, q: got.append((p, len(q))))
    _drag(w, QPoint(60, 80), QPoint(300, 110)); assert got and got[0][0] == 0 and got[0][1] >= 2
    assert w._sel_rect is not None
    v.clear_selection(); assert w._sel_rect is None
    v.text_selected.connect(lambda *a: None)


def test_viewer_relays_signals(vw):
    V, doc, v = vw
    got = []; v.text_selected.connect(lambda p, q: got.append("sel")); v.text_action.connect(lambda p, q, k: got.append(k))
    v.draw_finished.connect(lambda *a: got.append("draw"))
    w = v._page_widgets[0]; w.text_action.emit(0, [], "highlight"); w.draw_finished.emit(0, "line", []); w.text_selected.emit(0, [])
    assert got == ["highlight", "draw", "sel"]


def test_links(vw, tmp_path, monkeypatch):
    V, doc, v = vw
    w = v._page_widgets[0]
    goto, opened = [], []; w.goto_page.connect(goto.append); w.open_pdf.connect(opened.append)
    w._handle_link({"kind": pymupdf.LINK_GOTO, "page": 2}); assert goto == [2]
    other = tmp_path / "other.pdf"; other.write_bytes(b"x")
    w._handle_link({"kind": pymupdf.LINK_GOTOR, "file": "other.pdf"}); assert opened == [str(other.resolve())]
    w._handle_link({"kind": pymupdf.LINK_GOTOR, "file": ""}); assert len(opened) == 1
    sys_open = []; monkeypatch.setattr(V._PageLabel, "_open_with_system", staticmethod(lambda p: sys_open.append(p)))
    w._handle_link({"kind": pymupdf.LINK_GOTOR, "file": "missing.pdf"}); assert sys_open and sys_open[0].endswith("missing.pdf")
    from PyQt6.QtWidgets import QMessageBox
    web = []; monkeypatch.setattr(V.webbrowser, "open", lambda u: web.append(u))
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.No))
    w._handle_link({"kind": pymupdf.LINK_URI, "uri": "https://e.x"}); assert web == []
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
    w._handle_link({"kind": pymupdf.LINK_URI, "uri": "https://e.x"}); assert web == ["https://e.x"]
    sys_open.clear()
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *a, **k: QMessageBox.StandardButton.No))
    w._handle_link({"kind": pymupdf.LINK_LAUNCH, "file": "a.exe"}); assert sys_open == []
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
    w._handle_link({"kind": pymupdf.LINK_LAUNCH, "file": "a.exe"}); assert sys_open == ["a.exe"]
    ow = []; v.open_pdf_requested.connect(ow.append); w.open_pdf.emit("zz.pdf"); assert ow == ["zz.pdf"]


def test_link_click_and_cursor(tmp_path):
    from pdf_tsopy.core.document import Document
    from pdf_tsopy.ui import viewer as V
    d = pymupdf.open(); d.new_page(); d.new_page(); p = d[0]; p.insert_text((72, 100), "go")
    p.insert_link({"kind": pymupdf.LINK_GOTO, "from": pymupdf.Rect(60, 80, 120, 110), "page": 1})
    f = tmp_path / "l.pdf"; d.save(str(f)); doc = Document(); doc.open(str(f))
    v = V.PdfViewer(doc); v.resize(900, 700); v.show(); app.processEvents()
    w = v._page_widgets[0]; assert w._link_at(QPoint(80, 90)) and w._link_at(QPoint(400, 400)) is None
    QTest.mouseMove(w, QPoint(80, 90)); app.processEvents()
    assert w.cursor().shape() == Qt.CursorShape.PointingHandCursor
    v.verticalScrollBar().setValue(0); QTest.mouseClick(w, Qt.MouseButton.LeftButton, pos=QPoint(80, 90)); app.processEvents()
    assert v.current_page_index == 1


def test_region_actions_dispatch(vw, monkeypatch):
    V, doc, v = vw
    from pdf_tsopy.ui import images_dialog as I
    calls = []
    for n in ("do_region_export", "do_region_erase", "do_region_place"):
        monkeypatch.setattr(I, n, lambda parent, document, pi, rect, n=n: calls.append((n, pi, rect)))
    monkeypatch.setattr(I, "do_replace", lambda *a: calls.append(("replace",) + a[2:]))
    monkeypatch.setattr(I, "do_delete", lambda *a: calls.append(("delete",) + a[2:]))
    monkeypatch.setattr(I, "do_export", lambda *a: calls.append(("export",) + a[2:]))
    for act in ("export", "erase", "place", "crop"):
        v._on_region_selected(1, act, (1, 2, 3, 4))
    assert [c[0] for c in calls] == ["do_region_export", "do_region_erase", "do_region_place"] and calls[0][1:] == (1, (1, 2, 3, 4))
    calls.clear()
    v._on_image_action(0, 7, "replace"); v._on_image_action(0, 7, "delete"); v._on_image_action(0, 7, "export")
    assert calls == [("replace", 0, 7), ("delete", 0, 7), ("export", 7)]
    from pdf_tsopy.core.document import Document
    v2 = V.PdfViewer(Document()); calls.clear(); v2._on_region_selected(0, "export", (1, 2, 3, 4)); v2._on_image_action(0, 1, "delete"); assert calls == []


def test_image_context_menu(tmp_path, monkeypatch):
    from pdf_tsopy.core.document import Document
    from pdf_tsopy.ui import viewer as V
    from PyQt6.QtWidgets import QMenu
    from PyQt6.QtGui import QContextMenuEvent, QImage
    img = tmp_path / "i.png"; QImage(40, 40, QImage.Format.Format_RGB32).save(str(img))
    d = pymupdf.open(); p = d.new_page(); p.insert_image(pymupdf.Rect(100, 100, 200, 200), filename=str(img))
    f = tmp_path / "im.pdf"; d.save(str(f)); doc = Document(); doc.open(str(f))
    v = V.PdfViewer(doc); v.resize(900, 700); v.show(); app.processEvents()
    from pdf_tsopy.ui import images_dialog as I
    monkeypatch.setattr(I, "do_delete", lambda *a: None)          # το πραγματικό ανοίγει παράθυρο επιβεβαίωσης
    w = v._page_widgets[0]; got = []; w.image_action.connect(lambda *a: got.append(a))
    labels = []
    def fake(self, *a, **k):
        acts = [x for x in self.actions() if not x.isSeparator()]; labels.append(len(acts)); return acts[-2]      # δεύτερη από το τέλος = Supprimer
    monkeypatch.setattr(QMenu, "exec", fake)
    ev = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, QPoint(150, 150), w.mapToGlobal(QPoint(150, 150)))
    w.contextMenuEvent(ev)
    assert labels == [3] and got and got[0][0] == 0 and got[0][2] == "delete" and w._img_hl is None
    ev2 = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, QPoint(400, 600), w.mapToGlobal(QPoint(400, 600)))
    w.contextMenuEvent(ev2); assert labels == [3]                   # κενό σημείο: κανένα μενού


def test_full_page_image_offers_zone_actions(tmp_path, monkeypatch):
    from pdf_tsopy.core.document import Document
    from pdf_tsopy.ui import viewer as V
    from PyQt6.QtWidgets import QMenu
    from PyQt6.QtGui import QContextMenuEvent, QImage
    img = tmp_path / "i.png"; QImage(595, 842, QImage.Format.Format_RGB32).save(str(img))     # ίδιες αναλογίες με τη σελίδα
    d = pymupdf.open(); p = d.new_page(); p.insert_image(p.rect, filename=str(img))
    f = tmp_path / "sc.pdf"; d.save(str(f)); doc = Document(); doc.open(str(f))
    v = V.PdfViewer(doc); v.resize(900, 700); v.show(); app.processEvents()
    w = v._page_widgets[0]
    monkeypatch.setattr(QMenu, "exec", lambda self, *a, **k: [x for x in self.actions() if not x.isSeparator()][1])    # «Effacer une zone»
    ev = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, QPoint(100, 100), w.mapToGlobal(QPoint(100, 100)))
    w.contextMenuEvent(ev); assert w._region_action == "erase"


def test_edit_mode_and_floating_item(vw, monkeypatch):
    V, doc, v = vw
    assert v.is_edit_mode is False and v.enter_edit_mode({}) is False and v.enter_edit_mode({0: []}) is False
    from pdf_tsopy.ui import page_edit_widget as P
    class FakeEdit(P.QWidget):
        def __init__(self, **kw): super().__init__(); self.kw = kw
    monkeypatch.setattr(P, "PageEditWidget", FakeEdit)
    assert v.enter_edit_mode({1: [object()]}) is True and v.is_edit_mode
    assert isinstance(v._page_widgets[1], FakeEdit) and v._page_widgets[1].kw["page_index"] == 1 and isinstance(v._page_widgets[0], V._PageLabel)
    v.set_zoom(2.0); assert v.zoom == 2.0 and isinstance(v._page_widgets[1], FakeEdit)     # χωρίς refresh σε edit mode
    v.set_draw_mode("line")                                                                    # δεν σκάει με μη-_PageLabel
    v.exit_edit_mode(); assert not v.is_edit_mode and all(isinstance(w, V._PageLabel) for w in v._page_widgets)
    doc.changed.emit(); assert len(v._page_widgets) == 3


def test_show_floating_item(vw):
    V, doc, v = vw
    done, cancelled = [], []
    item = v.show_floating_item({"type": "text", "text": "Hi"}, 1, lambda r, p: done.append((r, p)), lambda: cancelled.append(1))
    assert item is not None and item.parent() is v._page_widgets[1]
    item.committed.emit({"pdf_rect": (1, 2, 3, 4)}); assert done == [({"pdf_rect": (1, 2, 3, 4)}, 1)]
    item2 = v.show_floating_item({"type": "text", "text": "Hi"}, 0, lambda r, p: None, None)
    item2.cancelled.emit()
    item3 = v.show_floating_item({"type": "text", "text": "Hi"}, 0, lambda r, p: None, lambda: cancelled.append(2)); item3.cancelled.emit(); assert cancelled == [2]
    assert v.show_floating_item({"type": "text"}, 99, lambda *a: None, None) is None
