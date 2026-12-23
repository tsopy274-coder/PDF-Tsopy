# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, time
from PyQt6 import QtCore, QtWidgets
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
spec = importlib.util.spec_from_file_location("tg", os.path.join(os.path.dirname(__file__), "..", "src", "pdf_tsopy", "ui", "thread_guard.py"))
tg = importlib.util.module_from_spec(spec); spec.loader.exec_module(tg)


class Slow(QtCore.QThread):
    def run(self): time.sleep(0.4)


def test_settle_retires_slow_thread_and_forgets_after_finish():
    parent = QtCore.QObject()
    th = Slow(parent); th.start()
    tg.settle(th, 50)                       # δεν προλαβαίνει → retire
    assert th in tg._RETIRED and th.parent() is None
    del parent                              # ο γονέας φεύγει, το νήμα ζει
    assert th.isRunning()
    tg.wait_all(3000)
    assert not th.isRunning() and tg._RETIRED == []


def test_settle_fast_thread_not_retired():
    class Fast(QtCore.QThread):
        def run(self): pass
    th = Fast(); th.start(); tg.settle(th, 1000)
    assert th not in tg._RETIRED
