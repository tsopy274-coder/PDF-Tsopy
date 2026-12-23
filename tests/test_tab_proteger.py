# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys, types
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6 import QtWidgets

_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
SRC = os.path.join(os.path.dirname(__file__), "..", "src", "pdf_tsopy", "ui", "tabs", "tab_proteger.py")


class FakeDoc:
    def __init__(self, encrypted=False, perms=-1, is_open=True):
        self.is_open = is_open; self.path = os.path.join("x", "a.pdf")
        class F: pass
        self.fitz_doc = F(); self.fitz_doc.is_encrypted = encrypted; self.fitz_doc.permissions = perms
        self.cp = 0; self.changed = types.SimpleNamespace(emit=lambda: self.__dict__.setdefault("emitted", []).append(1))
    def checkpoint(self): self.cp += 1


@pytest.fixture
def mod(monkeypatch):
    calls = {"info": [], "err": [], "enc": [], "dec": []}
    class RB(QtWidgets.QPushButton):
        def __init__(self, icon, label): super().__init__(label)
    class RG(QtWidgets.QGroupBox):
        def __init__(self, title): super().__init__(title); QtWidgets.QHBoxLayout(self)
        def add(self, *w): [self.layout().addWidget(x) for x in w]
    fakes = {
        "pdf_tsopy": types.ModuleType("pdf_tsopy"), "pdf_tsopy.ui": types.ModuleType("pdf_tsopy.ui"),
        "pdf_tsopy.operations": types.ModuleType("pdf_tsopy.operations"),
    }
    m = types.ModuleType("pdf_tsopy.i18n"); m.get_language = lambda: "en"; fakes[m.__name__] = m
    m = types.ModuleType("pdf_tsopy.operations.protect"); m.decrypt = lambda d, pw: calls["dec"].append(pw) or pw == "ok"; fakes[m.__name__] = m
    m = types.ModuleType("pdf_tsopy.operations.protect_perms"); m.encrypt_with_permissions = lambda *a: calls["enc"].append(a); fakes[m.__name__] = m
    m = types.ModuleType("pdf_tsopy.ui.dialogs")
    m.ask_password = lambda p, t: calls.get("pw", "ok"); m.ensure_suffix = lambda p, s: p if p.endswith(s) else p + s
    m.show_info = lambda p, t, msg: calls["info"].append(msg); m.show_error = lambda p, t, msg: calls["err"].append(msg); fakes[m.__name__] = m
    m = types.ModuleType("pdf_tsopy.ui.encrypt_dialog"); m.ask_encrypt_options = lambda p: calls.get("opts"); fakes[m.__name__] = m
    m = types.ModuleType("pdf_tsopy.ui.widgets"); m.RibbonButton, m.RibbonGroup = RB, RG; fakes[m.__name__] = m
    for k, v in fakes.items(): monkeypatch.setitem(sys.modules, k, v)
    spec = importlib.util.spec_from_file_location("tp", SRC); tp = importlib.util.module_from_spec(spec); spec.loader.exec_module(tp)
    tp.calls = calls
    return tp


def test_decrypt_not_encrypted(mod):
    tab = mod.TabProteger(FakeDoc())
    tab._decrypt()
    assert mod.calls["info"] and not mod.calls["dec"]


def test_decrypt_flow(mod):
    doc = FakeDoc(encrypted=True); tab = mod.TabProteger(doc)
    tab._decrypt()
    assert doc.cp == 1 and mod.calls["dec"] == ["ok"] and doc.emitted == [1]
    mod.calls["pw"] = "bad"; mod.calls["info"].clear()
    tab._decrypt()
    assert mod.calls["err"]


def test_decrypt_restricted_detected(mod):
    import pymupdf
    doc = FakeDoc(perms=pymupdf.PDF_PERM_PRINT)          # λείπουν τα άλλα
    mod.TabProteger(doc)._decrypt()
    assert mod.calls["dec"] == ["ok"]


def test_encrypt_flow_and_closed_doc(mod, monkeypatch):
    mod.calls["opts"] = ("u", "o", 5)
    monkeypatch.setattr(mod.QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: ("out", "")))
    tab = mod.TabProteger(FakeDoc()); tab._encrypt()
    from pathlib import Path
    assert mod.calls["enc"][0][1:] == (Path("out.pdf"), "u", "o", 5)
    assert mod.calls["info"]
    mod.calls["enc"].clear()
    mod.TabProteger(FakeDoc(is_open=False))._encrypt()
    assert mod.calls["enc"] == []
