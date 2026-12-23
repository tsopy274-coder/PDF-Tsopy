# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys, types
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6 import QtWidgets
from PyQt6.QtGui import QPixmap, QColor

_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
PATH = Path(__file__).resolve().parents[1] / "src/pdf_tsopy/ui/floating_item.py"


@pytest.fixture
def F(monkeypatch):
    pkg = types.ModuleType("pdf_tsopy"); i18n = types.ModuleType("pdf_tsopy.i18n")
    i18n.get_language = lambda: "en"; i18n.tr_fb = lambda c, k, fb=None: k
    monkeypatch.setitem(sys.modules, "pdf_tsopy", pkg); monkeypatch.setitem(sys.modules, "pdf_tsopy.i18n", i18n)
    spec = importlib.util.spec_from_file_location("fi_mod", PATH); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); return m


def rg(F, *a, **k):
    (c, w, h) = F.resize_geometry(*a, **k)
    return (round(c[0], 3), round(c[1], 3)), round(w, 3), round(h, 3)

C = (200, 200)
CASES = [
    ((C, 100, 50, 0, 1, 0, 30, 0), {}, ((215, 200), 130, 50)),
    ((C, 100, 50, 0, -1, 0, -30, 0), {}, ((185, 200), 130, 50)),
    ((C, 100, 50, 0, 1, 1, 20, 10), {}, ((210, 205), 120, 60)),
    ((C, 100, 50, 0, -1, -1, -20, -10), {}, ((190, 195), 120, 60)),
    ((C, 100, 50, 0, 0, -1, 0, -20), {}, ((200, 190), 100, 70)),
    ((C, 100, 50, 0, 0, 1, 0, -30), {}, ((200, 195), 100, 40)),
    ((C, 100, 50, 90, 1, 0, 0, 30), {}, ((200, 215), 130, 50)),
    ((C, 100, 50, 0, 1, 1, 40, 0), dict(keep_aspect=True), ((220, 210), 140, 70)),
    ((C, 100, 50, 0, 1, 1, 0, 40), dict(keep_aspect=True), ((240, 220), 180, 90)),
    ((C, 100, 50, 0, 1, -1, 30, -20), dict(keep_aspect=True), ((220, 190), 140, 70)),
    ((C, 100, 50, 0, -1, 1, -30, 20), dict(keep_aspect=True), ((180, 210), 140, 70)),
    ((C, 100, 50, 0, 0, 1, 0, 20), dict(keep_aspect=True), ((200, 210), 100, 70)),
    ((C, 100, 50, 0, 1, 0, 20, 0), dict(keep_aspect=True), ((210, 200), 120, 50)),
    ((C, 100, 50, 0, 1, 0, -200, 0), {}, ((170, 200), 40, 50)),
    ((C, 100, 50, 0, -1, 0, 200, 0), {}, ((230, 200), 40, 50)),
    ((C, 100, 50, 45, 1, 0, 30, 0), {}, ((207.5, 207.5), 121.213, 50)),
    ((C, 100, 50, 30, 1, 1, 20, 20), dict(keep_aspect=True), ((208.415, 212.745), 127.321, 63.66)),
    ((C, 100, 50, 0, 1, 0, 500, 0), dict(bounds=(400, 300)), ((275, 200), 250, 50)),
    ((C, 100, 50, 0, -1, 0, -500, 0), dict(bounds=(400, 300)), ((125, 200), 250, 50)),
    ((C, 100, 50, 0, 0, 1, 0, 500), dict(bounds=(400, 300)), ((200, 237.5), 100, 125)),
    ((C, 100, 50, 0, 1, 1, 500, 500), dict(bounds=(400, 300), keep_aspect=True), ((275, 237.5), 250, 125)),
    (((350, 200), 100, 50, 0, 1, 0, 100, 0), dict(bounds=(400, 300)), ((350, 200), 100, 50)),
    ((C, 100, 50, 90, 1, 0, 0, 500), dict(bounds=(400, 300)), ((200, 450), 600, 50)),
    ((C, 100, 50, 45, 1, 0, 500, 0), dict(bounds=(400, 300)), ((325, 325), 453.553, 50)),
    ((C, 100, 50, 0, 1, 0, 100, 0), dict(bounds=(400, 300), min_size=10), ((250, 200), 200, 50)),
    ((C, 100, 50, 0, 1, 0, -95, 0), dict(min_size=10), ((155, 200), 10, 50)),
    ((C, 100, 50, 0, 0, 0, 50, 50), {}, ((200, 200), 100, 50)),
]


@pytest.mark.parametrize("args,kw,exp", CASES)
def test_resize_geometry(F, args, kw, exp):
    assert rg(F, *args, **kw) == (exp[0], pytest.approx(exp[1], abs=1e-2), pytest.approx(exp[2], abs=1e-2)) or \
        (rg(F, *args, **kw)[0] == pytest.approx(exp[0], abs=1e-2))
    c, w, h = F.resize_geometry(*args, **kw)
    assert c == pytest.approx(exp[0], abs=1e-2) and w == pytest.approx(exp[1], abs=1e-2) and h == pytest.approx(exp[2], abs=1e-2)
    assert isinstance(c, tuple) and len(c) == 2


def test_constants(F):
    assert (F.HANDLE_R, F.ROT_DIST, F.MIN_SIZE, F.MIN_PDF) == (6, 28, 40, 2.0)
    assert F.HANDLE_DIR == [(-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1), (0, 1), (-1, 0), (1, 0)]


def make(F, data, zoom=1.5, size=(800, 600)):
    parent = QtWidgets.QWidget(); parent.resize(*size); parent.show()
    it = F.FloatingItem(data, zoom, parent); it.show(); _app.processEvents()
    return parent, it


def test_initial_sizes_and_centering(F, tmp_path):
    p, it = make(F, {"type": "stamp", "text": "OK", "color": (1, 0, 0)})
    assert (it._w, it._h) == (200, 44) and (it._cx, it._cy) == (400, 300)
    p, it = make(F, {"type": "foo"}); assert (it._w, it._h) == (200, 60)
    big = tmp_path / "b.png"; pm = QPixmap(1000, 500); pm.fill(QColor("red")); pm.save(str(big))
    p, it = make(F, {"type": "image", "path": str(big)}, zoom=1.0)
    assert it._w == pytest.approx(300) and it._h == pytest.approx(150)
    small = tmp_path / "s.png"; pm = QPixmap(100, 20); pm.fill(QColor("red")); pm.save(str(small))
    p, it = make(F, {"type": "image", "path": str(small)}, zoom=1.0)
    assert it._w == 100 and it._h == 40 or (it._w == 100 and it._h >= 40)
    p, it = make(F, {"type": "image", "path": str(tmp_path / "none.png")}); assert (it._w, it._h) == (200, 60)
    p, it = make(F, {"type": "text", "text": "Hi", "fontsize": 11, "color": (0, 0, 0)}, zoom=1.0)
    assert it._w == 120 and it._h >= 40
    long = "x" * 400
    p, it = make(F, {"type": "text", "text": long, "fontsize": 11, "color": "#112233"}, zoom=1.0)
    assert it._w == 760


def test_commit_and_cancel(F):
    p, it = make(F, {"type": "stamp", "text": "A", "color": (0, 0, 1)}, zoom=2.0)
    got = []; it.committed.connect(got.append); it.cancelled.connect(lambda: got.append("c"))
    it._angle = 30.0; it._commit(); it._commit(); it._cancel()
    assert len(got) == 1
    r = got[0]
    assert r["type"] == "stamp" and r["angle"] == 30.0
    assert r["pdf_rect"] == pytest.approx((150.0 - 0 , 139.0, 250.0, 161.0), abs=1e-6) or r["pdf_rect"] == pytest.approx(((400-100)/2, (300-22)/2, (400+100)/2, (300+22)/2))
    p, it = make(F, {"type": "stamp", "text": "A", "color": (0, 0, 1)})
    got = []; it.cancelled.connect(lambda: got.append("c")); it.committed.connect(got.append)
    it._cancel(); it._cancel(); it._commit(); assert got == ["c"]


def test_min_pdf_rect(F):
    p, it = make(F, {"type": "stamp", "text": "A", "color": (0, 0, 1)}, zoom=100.0)
    it._w = it._h = 10.0
    got = []; it.committed.connect(got.append); it._commit()
    x0, y0, x1, y1 = got[0]["pdf_rect"]
    assert x1 - x0 >= 2.0 - 1e-9 and y1 - y0 >= 2.0 - 1e-9


def test_keys_and_buttons_el(monkeypatch, F):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    p, it = make(F, {"type": "stamp", "text": "A", "color": (0, 0, 1)})
    got = []; it.cancelled.connect(lambda: got.append("c")); it.committed.connect(lambda d: got.append("ok"))
    QTest.keyClick(it, Qt.Key.Key_Delete); assert got == ["c"]
    p, it = make(F, {"type": "stamp", "text": "A", "color": (0, 0, 1)})
    got = []; it.committed.connect(lambda d: got.append("ok")); QTest.keyClick(it, Qt.Key.Key_Return); assert got == ["ok"]
    texts = [b.text() for b in it.findChildren(QtWidgets.QPushButton)]
    assert any("Place" in t for t in texts) and any("Delete" in t for t in texts)
    # κουμπιά
    p, it = make(F, {"type": "stamp", "text": "A", "color": (0, 0, 1)}); got = []
    it.cancelled.connect(lambda: got.append("c"))
    [b for b in it.findChildren(QtWidgets.QPushButton) if "Delete" in b.text()][0].click(); assert got == ["c"]


def test_paint_renders(F, tmp_path):
    img = tmp_path / "i.png"; pm = QPixmap(60, 40); pm.fill(QColor("blue")); pm.save(str(img))
    for d in ({"type": "text", "text": "Καλημέρα\nκόσμε", "fontsize": 12, "color": (1, 0, 0)},
              {"type": "image", "path": str(img)}, {"type": "stamp", "text": "ΕΓΚΡΙΘΗΚΕ", "color": "#00aa00"}):
        p, it = make(F, d); it._angle = 20.0; it.update(); _app.processEvents()
        assert not it.grab().isNull()


def _mouse(kind, x, y, button=None):
    from PyQt6.QtCore import QEvent, QPointF, Qt
    from PyQt6.QtGui import QMouseEvent
    t = {"move": QEvent.Type.MouseMove, "press": QEvent.Type.MouseButtonPress}[kind]
    b = button if button is not None else Qt.MouseButton.NoButton
    return QMouseEvent(t, QPointF(x, y), QPointF(x, y), b, b, Qt.KeyboardModifier.NoModifier)


def test_not_following_by_default(F):
    p, it = make(F, {"type": "stamp", "text": "A", "color": (0, 0, 1)})
    assert it.following is False and (it._cx, it._cy) == (400, 300)


def test_following_moves_with_cursor_and_click_drops(F):
    from PyQt6.QtCore import Qt
    p, it = make(F, {"type": "stamp", "text": "A", "color": (0, 0, 1)})
    it.start_following(); assert it.following is True
    assert it.eventFilter(p, _mouse("move", 120, 90)) is False      # η σελίδα συνεχίζει να παίρνει το γεγονός
    assert (it._cx, it._cy) == (120, 90)
    it.mouseMoveEvent(_mouse("move", 300, 250)); assert (it._cx, it._cy) == (300, 250)   # και από πάνω από το ίδιο το στοιχείο
    consumed = it.eventFilter(p, _mouse("press", 200, 150, Qt.MouseButton.LeftButton))
    assert consumed is True and it.following is False and (it._cx, it._cy) == (200, 150)
    it.eventFilter(p, _mouse("move", 10, 10)); assert (it._cx, it._cy) == (200, 150)     # μετά το κλικ δεν ακολουθεί πια


def test_following_click_on_item_and_clamping(F):
    from PyQt6.QtCore import Qt
    p, it = make(F, {"type": "stamp", "text": "A", "color": (0, 0, 1)})
    it.start_following()
    it.eventFilter(p, _mouse("move", -50, 9999)); assert (it._cx, it._cy) == (0, float(it.height()))   # μένει μέσα στη σελίδα
    it.mouseMoveEvent(_mouse("move", 500, 400))
    it.mousePressEvent(_mouse("press", 510, 410, Qt.MouseButton.LeftButton))
    assert it.following is False and (it._cx, it._cy) == (510, 410)


def test_following_right_click_ignored_and_escape_cancels(F):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    p, it = make(F, {"type": "stamp", "text": "A", "color": (0, 0, 1)})
    it.start_following()
    assert it.eventFilter(p, _mouse("press", 50, 50, Qt.MouseButton.RightButton)) is False and it.following
    got = []; it.cancelled.connect(lambda: got.append("c"))
    QTest.keyClick(it, Qt.Key.Key_Escape); assert got == ["c"]
    it.start_following(); assert it.following is False    # μετά την ακύρωση δεν ξεκινά ξανά
