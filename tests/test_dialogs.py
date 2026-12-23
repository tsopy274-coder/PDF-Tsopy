# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6 import QtWidgets
from PyQt6.QtWidgets import QDialog

_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
spec = importlib.util.spec_from_file_location("dlgs", os.path.join(os.path.dirname(__file__), "..", "src", "pdf_tsopy", "ui", "dialogs.py"))
d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)


def _auto(monkeypatch, accept=True, fill=None):
    def fake(self):
        if fill: fill(self)
        return QDialog.DialogCode.Accepted if accept else QDialog.DialogCode.Rejected
    monkeypatch.setattr(QDialog, "exec", fake)


def test_ensure_suffix():
    assert d.ensure_suffix("a", ".pdf") == "a.pdf"
    assert d.ensure_suffix("a.PDF", ".pdf") == "a.PDF"
    assert d.ensure_suffix("", ".pdf") == ""


def test_password_ok_and_cancel(monkeypatch):
    _auto(monkeypatch, True, lambda dlg: dlg.findChild(QtWidgets.QLineEdit).setText("pw"))
    assert d.ask_password(None, "T") == "pw"
    _auto(monkeypatch, False)
    assert d.ask_password(None, "T") is None


def test_page_index_is_zero_based(monkeypatch):
    def fill(dlg): dlg.findChild(QtWidgets.QSpinBox).setValue(3)
    _auto(monkeypatch, True, fill)
    assert d.ask_page_index(None, 5) == 2
    def fill_max(dlg):
        s = dlg.findChild(QtWidgets.QSpinBox); s.setValue(99); assert s.maximum() == 5
    _auto(monkeypatch, True, fill_max)
    assert d.ask_page_index(None, 5) == 4


def test_encrypt_requires_matching(monkeypatch):
    def fill(dlg):
        e = dlg.findChildren(QtWidgets.QLineEdit)
        e[0].setText("a"); e[1].setText("b"); e[2].setText("o")
        bb = dlg.findChild(QtWidgets.QDialogButtonBox)
        bb.accepted.emit()                       # ασύμφωνοι: δεν κλείνει
        assert dlg.result() != QDialog.DialogCode.Accepted
        e[1].setText("a"); bb.accepted.emit()
    def fake(self):
        fill(self); return QDialog.DialogCode(self.result())
    monkeypatch.setattr(QDialog, "exec", fake)
    assert d.ask_encrypt_passwords(None) == ("a", "o")


def test_format_and_watermark(monkeypatch):
    _auto(monkeypatch, True, lambda dlg: dlg.findChild(QtWidgets.QComboBox).setCurrentIndex(1))
    assert d.ask_image_format(None) == "jpg"
    _auto(monkeypatch, True, lambda dlg: dlg.findChild(QtWidgets.QLineEdit).setText("  "))
    assert d.ask_watermark_text(None) is None
    _auto(monkeypatch, True, lambda dlg: dlg.findChild(QtWidgets.QLineEdit).setText("DRAFT"))
    assert d.ask_watermark_text(None) == "DRAFT"
