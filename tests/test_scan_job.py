# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6 import QtCore, QtWidgets

_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
spec = importlib.util.spec_from_file_location("sj", os.path.join(os.path.dirname(__file__), "..", "src", "pdf_tsopy", "ui", "scan_job.py"))
sj = importlib.util.module_from_spec(spec); spec.loader.exec_module(sj)


def _run(fn):
    job = sj.ScanJob(fn); got = []
    job.succeeded.connect(lambda r: got.append(("ok", r)))
    job.failed.connect(lambda m: got.append(("err", m)))
    job.cancelled.connect(lambda: got.append(("cancel", None)))
    job.start(); job.wait(3000)
    QtCore.QCoreApplication.processEvents()
    return got


def test_success():
    assert _run(lambda stop: ["a.png"]) == [("ok", ["a.png"])]


def test_failure():
    def boom(stop): raise RuntimeError("no scanner")
    assert _run(boom) == [("err", "no scanner")]


def test_cancel():
    class ScanCancelled(Exception): pass
    def f(stop): raise ScanCancelled()
    assert _run(f) == [("cancel", None)]
