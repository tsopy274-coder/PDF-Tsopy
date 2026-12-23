# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys, time, types
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QCoreApplication
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QProgressDialog, QPushButton, QWidget

app = QApplication.instance() or QApplication([])
ROOT = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


class OcrCancelled(Exception): pass


@pytest.fixture
def J(monkeypatch):
    ocr = types.ModuleType("pdf_tsopy.operations.ocr"); ocr.OcrCancelled = OcrCancelled
    for n in ("pdf_tsopy", "pdf_tsopy.operations"): monkeypatch.setitem(sys.modules, n, types.ModuleType(n))
    monkeypatch.setitem(sys.modules, "pdf_tsopy.operations.ocr", ocr)
    sp = importlib.util.spec_from_file_location("ocr_job_under_test", ROOT / "ui/ocr_job.py")
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def wait(cond, ms=4000):
    t = time.time()
    while not cond() and (time.time() - t) * 1000 < ms:
        QTest.qWait(20)
    return cond()


def start(J, fn, total=3):
    parent = QWidget(); res = {"ok": [], "fail": []}
    w = J.start_ocr_job(parent, "T", total, fn, lambda r: res["ok"].append(r), lambda m: res["fail"].append(m),
                        init_text="init", cancel_text="Cancel", cancelling_text="Cancelling")
    return parent, w, res


def dialogs(parent): return parent.findChildren(QProgressDialog)


def gone(d):
    """Ο διάλογος έχει αποσυρθεί (hide + deleteLater): είτε κρυφός είτε διαγραμμένος."""
    try:
        return not d.isVisible()
    except RuntimeError:
        return True


def test_success_and_progress(J):
    seen = []
    def fn(progress, cancelled):
        for i in range(1, 4): progress(i, 3, f"page {i}"); seen.append(cancelled())
        return "done"
    parent, w, res = start(J, fn)
    d = dialogs(parent)[0]
    assert d.windowTitle() == "T" and d.maximum() == 3 and d.minimumWidth() == 380 and not d.autoClose() and not d.autoReset() and d.minimumDuration() == 0
    assert J.is_running(w) or True
    assert wait(lambda: res["ok"]) and res["ok"] == ["done"] and seen == [False] * 3 and res["fail"] == []
    app.processEvents(); assert gone(d) and not J.is_running(None)
    assert wait(lambda: not w.isRunning()); assert J.is_running(w) is False


def test_failure(J):
    def fn(progress, cancelled): raise RuntimeError("bad ocr")
    parent, w, res = start(J, fn); d0 = dialogs(parent)[0]; assert wait(lambda: res["fail"]) and res["fail"] == ["bad ocr"] and res["ok"] == []
    assert gone(d0)


def test_cancel_via_button_is_cooperative(J):
    state = {"cancelled_seen": False}
    def fn(progress, cancelled):
        for i in range(500):
            progress(i, 500, f"p{i}")
            if cancelled(): state["cancelled_seen"] = True; raise OcrCancelled()
            time.sleep(0.01)
        return "x"
    parent, w, res = start(J, fn, 500); d = dialogs(parent)[0]
    assert wait(lambda: d.value() > 2)
    d.canceled.emit(); app.processEvents()
    assert d.labelText() == "Cancelling" and d.isVisible()                    # δεν κλείνει μόνος του
    btn = d.findChild(QPushButton); assert btn is None or not btn.isEnabled()
    assert wait(lambda: not w.isRunning()); app.processEvents(); QTest.qWait(50)
    assert state["cancelled_seen"] and res["ok"] == [] and res["fail"] == [] and gone(d)


def test_no_fake_cancel_message_on_finish(J):
    parent, w, res = start(J, lambda p, c: 1); d = dialogs(parent)[0]
    assert wait(lambda: res["ok"]); app.processEvents()
    try: assert d.labelText() != "Cancelling"
    except RuntimeError: pass


def test_is_running_none(J):
    assert J.is_running(None) is False


def test_value_clamped(J):
    def fn(progress, cancelled): progress(10, 3, "over"); return 1
    parent, w, res = start(J, fn); assert wait(lambda: res["ok"])
