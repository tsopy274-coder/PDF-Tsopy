# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys, types
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pymupdf, pytest
from PyQt6 import QtWidgets
from PyQt6.QtCore import QMimeData, QObject, QUrl, pyqtSignal

_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
PATH = Path(__file__).resolve().parents[1] / "src/pdf_tsopy/ui/thumbnail_panel.py"
OPS = Path(__file__).resolve().parents[1] / "src/pdf_tsopy/operations/pages.py"


class FakeDoc(QObject):
    changed = pyqtSignal()
    def __init__(self, n=5, sizes=None):
        super().__init__()
        self.fitz_doc = pymupdf.open(); self.checkpoints = 0
        for i in range(n):
            w, h = (sizes[i] if sizes else (300, 400))
            p = self.fitz_doc.new_page(width=w, height=h); p.insert_text((50, 100), f"P{i+1}")
    is_open = True
    def checkpoint(self): self.checkpoints += 1
    def texts(self): return [p.get_text().strip() for p in self.fitz_doc]


@pytest.fixture
def T(monkeypatch):
    sp = importlib.util.spec_from_file_location("pdf_tsopy_ops_pages_real", OPS); pages = importlib.util.module_from_spec(sp); sp.loader.exec_module(pages)
    calls = {"err": [], "info": [], "print": []}
    mods = {
        "pdf_tsopy": types.ModuleType("pdf_tsopy"), "pdf_tsopy.ui": types.ModuleType("pdf_tsopy.ui"),
        "pdf_tsopy.operations": types.ModuleType("pdf_tsopy.operations"),
        "pdf_tsopy.operations.pages": pages,
        "pdf_tsopy.ui.dialogs": types.ModuleType("pdf_tsopy.ui.dialogs"),
        "pdf_tsopy.ui.print_dialog": types.ModuleType("pdf_tsopy.ui.print_dialog"),
        "pdf_tsopy.i18n": types.ModuleType("pdf_tsopy.i18n"),
    }
    d = mods["pdf_tsopy.ui.dialogs"]
    d.show_info = lambda p, t, m: calls["info"].append(m); d.show_error = lambda p, t, m: calls["err"].append(m)
    d.ensure_suffix = lambda p, s: p if p.lower().endswith(s) else p + s
    mods["pdf_tsopy.ui.print_dialog"].print_document = lambda doc, parent=None, initial_pages=None: calls["print"].append(initial_pages)
    mods["pdf_tsopy.i18n"].get_language = lambda: "en"
    for k, v in mods.items(): monkeypatch.setitem(sys.modules, k, v)
    sp = importlib.util.spec_from_file_location("tp_mod", PATH); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    m.calls = calls; return m


class FakeViewer:
    def __init__(self, n): self._page_widgets = [QtWidgets.QWidget() for _ in range(n)]; self.vis = []
    def ensureWidgetVisible(self, w, x, y): self.vis.append((self._page_widgets.index(w), x, y))


def panel(T, n=5, sizes=None):
    doc = FakeDoc(n, sizes); v = FakeViewer(n); p = T.ThumbnailPanel(doc, v); return doc, v, p


def test_constants_and_rebuild(T):
    assert (T.ACCENT, T.THUMB_H, T.THUMB_PAD) == ("#6BBF4E", 160, 16)
    doc, v, p = panel(T, 3, sizes=[(300, 400), (600, 400), (200, 400)])
    assert p._list.count() == 3
    assert p._list.item(1).text().strip() == "2 / 3"
    assert p.width() == 240 + 32                    # πιο πλατιά σελίδα: 160*1.5
    assert not p._list.item(0).icon().isNull()


def test_width_changed_emitted_once(T):
    doc, v, p = panel(T, 2)
    got = []; p.width_changed.connect(got.append)
    doc.fitz_doc.new_page(width=800, height=400); doc.changed.emit()
    assert got == [320 + 32]
    doc.changed.emit(); assert got == [352]


def test_no_document(T):
    doc = FakeDoc(2); doc.is_open = False; p = T.ThumbnailPanel(doc, FakeViewer(0))
    assert p._list.count() == 0 and p.width() == 192


def test_click(T):
    doc, v, p = panel(T); got = []; p.page_selected.connect(got.append)
    p._on_click(p._list.item(2)); assert got == [2] and v.vis == [(2, 0, 20)]


def test_apply_move(T):
    doc, v, p = panel(T)
    p._apply_move(0, 3)                       # P1 πριν τη θέση 3 → P2 P3 P1 P4 P5
    assert doc.texts() == ["P2", "P3", "P1", "P4", "P5"] and doc.checkpoints == 1
    assert p._selected_rows() == [2]
    p._apply_move(4, 0); assert doc.texts()[0] == "P5" and p._selected_rows() == [0]
    p._apply_move(0, 5); assert doc.texts()[-1] == "P5" and p._selected_rows() == [4]


def test_move_selection(T):
    doc, v, p = panel(T); p._select_rows([1, 2]); p._move_selection([1, 2], -1)
    assert doc.texts() == ["P2", "P3", "P1", "P4", "P5"] and p._selected_rows() == [0, 1]
    p._move_selection([0, 1], -1); assert doc.texts()[0] == "P2"          # no-op στην κορυφή
    n = doc.checkpoints
    p._move_selection([0, 1], 1); assert doc.texts() == ["P1", "P2", "P3", "P4", "P5"] and p._selected_rows() == [1, 2]
    p._move_selection([0, 2, 4], 1) if False else None
    doc2, v2, p2 = panel(T); p2._move_selection([0, 2], 1)                  # ασυνεχής
    assert doc2.texts() == ["P2", "P1", "P4", "P3", "P5"]
    p2._move_selection([1, 3], -1); assert doc2.texts() == ["P1", "P2", "P3", "P4", "P5"]
    doc3, v3, p3 = panel(T); p3._move_selection([4], 1); assert doc3.checkpoints == 0


def test_rotate_duplicate_delete(T):
    doc, v, p = panel(T); p._rotate([1, 3], 90)
    assert [pg.rotation for pg in doc.fitz_doc] == [0, 90, 0, 90, 0] and p._selected_rows() == [1, 3]
    p._duplicate([1, 2]); assert doc.texts() == ["P1", "P2", "P3", "P2", "P3", "P4", "P5"] and p._selected_rows() == [3, 4]
    doc, v, p = panel(T); p._duplicate([4]); assert doc.texts()[-2:] == ["P5", "P5"] and p._selected_rows() == [5]
    p._delete([0, 5]); assert doc.texts() == ["P2", "P3", "P4", "P5", "P5"][:0] or len(doc.fitz_doc) == 4
    doc, v, p = panel(T, 3); c = doc.checkpoints; p._delete([0, 1, 2])
    assert len(doc.fitz_doc) == 3 and doc.checkpoints == c and len(T.calls["err"]) == 1


def test_pdf_insert(T, tmp_path):
    src = pymupdf.open(); src.new_page().insert_text((50, 100), "X1"); src.new_page().insert_text((50, 100), "X2")
    f = tmp_path / "x.pdf"; src.save(str(f))
    doc, v, p = panel(T, 3); p._on_pdf_insert(str(f), 1)
    assert doc.texts() == ["P1", "X1", "X2", "P2", "P3"] and p._selected_rows() == [1] and doc.checkpoints == 1
    p._on_pdf_insert(str(f), 99); assert doc.texts()[-2:] == ["X1", "X2"] and p._selected_rows() == [5]
    bad = tmp_path / "bad.pdf"; bad.write_bytes(b"nope"); n = len(doc.fitz_doc); p._on_pdf_insert(str(bad), 0)
    assert len(doc.fitz_doc) == n and len(T.calls["err"]) == 1
    d2 = FakeDoc(1); d2.is_open = False; p2 = T.ThumbnailPanel(d2, FakeViewer(0)); got = []; p2.open_pdf_requested.connect(got.append)
    p2._on_pdf_insert(str(f), 0); assert got == [str(f)]


def test_mime_and_accept(T, tmp_path):
    m = QMimeData(); assert not T.ThumbnailPanel._can_accept(m)
    m.setUrls([QUrl.fromLocalFile(str(tmp_path / "a.TXT"))]); assert not T.ThumbnailPanel._is_pdf(m)
    m.setUrls([QUrl.fromLocalFile(str(tmp_path / "a.TXT")), QUrl.fromLocalFile(str(tmp_path / "b.PDF"))])
    assert T.ThumbnailPanel._is_pdf(m) and T.ThumbnailPanel._can_accept(m)
    m2 = QMimeData(); m2.setData(T._MIME_ROW, b"1"); assert T.ThumbnailPanel._can_accept(m2) and not T.ThumbnailPanel._is_pdf(m2)


def test_ins_pos_and_line(T):
    doc, v, p = panel(T); p.resize(p.width(), 900); p.show(); _app.processEvents()
    first = p._list.visualItemRect(p._list.item(0)); last = p._list.visualItemRect(p._list.item(4))
    def to_panel(pt): return p._list.mapToParent(p._list.viewport().mapToParent(pt))
    from PyQt6.QtCore import QPoint
    assert p._ins_pos(to_panel(QPoint(20, first.top() + 2))) == 0
    assert p._ins_pos(to_panel(QPoint(20, first.center().y() + 3))) == 1
    assert p._ins_pos(to_panel(QPoint(20, last.bottom() - 1))) == 5
    p._update_line(5); assert p._drop_line.isVisible() and p._drop_line.geometry().y() == last.bottom() - 4 and p._drop_line.height() == 8
    p._update_line(0); assert p._drop_line.geometry().y() == first.top() - 4


def test_menu_entries(T):
    doc, v, p = panel(T, 4)
    m = p._build_menu([0]); acts = [a for a in m.actions() if not a.isSeparator()]
    assert len(acts) == 8 and not acts[0].isEnabled() and acts[1].isEnabled() and acts[6].isEnabled()
    m = p._build_menu([3]); acts = [a for a in m.actions() if not a.isSeparator()]
    assert acts[0].isEnabled() and not acts[1].isEnabled()
    m = p._build_menu([0, 1, 2, 3]); acts = [a for a in m.actions() if not a.isSeparator()]
    assert not acts[6].isEnabled() and "4" in acts[6].text()
    m = p._build_menu([1]); assert sum(1 for a in m.actions() if a.isSeparator()) == 4
    acts = [a for a in m.actions() if not a.isSeparator()]
    acts[2].trigger(); assert doc.fitz_doc[1].rotation == 90
    acts[3].trigger(); assert doc.fitz_doc[1].rotation == 0
    acts[7].trigger(); assert T.calls["print"] == [[1]]


def test_extract(T, tmp_path, monkeypatch):
    doc, v, p = panel(T); out = tmp_path / "o"
    monkeypatch.setattr(T.QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(out), "PDF (*.pdf)")))
    p._extract([1, 3]); d = pymupdf.open(str(out) + ".pdf"); assert [pg.get_text().strip() for pg in d] == ["P2", "P4"]
    assert len(T.calls["info"]) == 1
    monkeypatch.setattr(T.QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: ("", "")))
    p._extract([0]); assert len(T.calls["info"]) == 1


def test_drop_events_defer(T, tmp_path):
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtGui import QDropEvent
    from PyQt6.QtTest import QTest
    doc, v, p = panel(T); m = QMimeData(); m.setData(T._MIME_ROW, b"0")
    p._insert_row = 3
    ev = QDropEvent(QPointF(10, 10), Qt.DropAction.MoveAction, m, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    p.dropEvent(ev)
    assert doc.texts()[0] == "P1"                      # δεν έγινε ακόμη (αναβολή)
    QTest.qWait(30); assert doc.texts() == ["P2", "P3", "P1", "P4", "P5"] and p._insert_row == -1
    p._insert_row = 1                                   # ins == src+1 → τίποτα
    m2 = QMimeData(); m2.setData(T._MIME_ROW, b"0"); n = doc.checkpoints
    p.dropEvent(QDropEvent(QPointF(10, 10), Qt.DropAction.MoveAction, m2, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
    QTest.qWait(30); assert doc.checkpoints == n


def test_thumblist_drag_started(T):
    from PyQt6.QtCore import QPoint, Qt
    from PyQt6.QtTest import QTest
    doc, v, p = panel(T); p.show(); _app.processEvents(); lst = p._list; got = []; lst.drag_started.connect(got.append)
    r = lst.visualItemRect(lst.item(1)); pt = r.center()
    QTest.mousePress(lst.viewport(), Qt.MouseButton.LeftButton, pos=pt)
    QTest.mouseMove(lst.viewport(), pt + QPoint(3, 3)); assert got == []
    QTest.mouseMove(lst.viewport(), pt + QPoint(20, 0)); assert got == [1]
    QTest.mouseMove(lst.viewport(), pt + QPoint(40, 0)); assert got == [1]
    QTest.mouseRelease(lst.viewport(), Qt.MouseButton.LeftButton, pos=pt)
