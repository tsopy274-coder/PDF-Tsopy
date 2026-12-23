# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys, types
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6 import QtWidgets, QtCore

_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
spec = importlib.util.spec_from_file_location("ud", os.path.join(os.path.dirname(__file__), "..", "src", "pdf_tsopy", "ui", "update_dialog.py"))
ud = importlib.util.module_from_spec(spec); spec.loader.exec_module(ud)


@pytest.fixture
def fake(monkeypatch):
    pkg = types.ModuleType("pdf_tsopy"); pkg.__version__ = "1.0.0"
    up = types.ModuleType("pdf_tsopy.update")
    up.DEFAULT_GITHUB_REPO = "x/y"
    up.is_flatpak = lambda: False
    up.linux_update_command = lambda: None
    up.get_download_stats = lambda repo, v: {"current": 3, "total": 10, "releases": 2}
    up.find_installer_asset = lambda r: {"name": "a.exe"}
    up.get_release_page_url = lambda r: "https://example.com/r"
    st = types.ModuleType("pdf_tsopy.settings"); st.network_blocked = lambda: False
    pkg.update, pkg.settings = up, st
    for k, m in (("pdf_tsopy", pkg), ("pdf_tsopy.update", up), ("pdf_tsopy.settings", st)):
        monkeypatch.setitem(sys.modules, k, m)
    monkeypatch.setattr(sys, "platform", "win32")
    return up, st


def _wait(dlg):
    for th in dlg._threads: th.wait(3000)
    QtCore.QCoreApplication.processEvents()


def test_up_to_date(fake):
    fake[0].get_latest_release_info = lambda v, r=None: None
    d = ud.UpdateDialog(); _wait(d)
    assert "1.0.0" in d._lbl_status.text() and "πρόσφατη" in d._lbl_status.text()
    assert d._val_this.text() == "3" and d._val_total.text() == "10"
    assert d._btn_install.isEnabled() and d._btn_page.isEnabled()


def test_new_release(fake):
    fake[0].get_latest_release_info = lambda v, r=None: {"tag_name": "v2.0", "body": "Notes"}
    d = ud.UpdateDialog(); _wait(d)
    assert "v2.0" in d._lbl_status.text() and d._notes.toPlainText() == "Notes"
    assert d._btn_install.isEnabled() and d._btn_page.isEnabled()


def test_error_and_blocked(fake):
    def boom(v, r=None): raise RuntimeError("offline")
    fake[0].get_latest_release_info = boom
    d = ud.UpdateDialog(); _wait(d)
    assert "offline" in d._lbl_status.text()
    fake[1].network_blocked = lambda: True
    d2 = ud.UpdateDialog()
    assert d2._threads == [] and d2._lbl_status.text()


def test_open_page_fallback(fake, monkeypatch):
    fake[0].get_latest_release_info = lambda v, r=None: None
    opened = []
    monkeypatch.setattr(ud.QDesktopServices, "openUrl", lambda u: opened.append(u.toString()))
    d = ud.UpdateDialog(); _wait(d)
    d._btn_page.click()
    assert opened == ["https://github.com/x/y/releases"]


def test_download_opens_website(fake, monkeypatch):
    fake[0].get_latest_release_info = lambda v, r=None: None
    opened = []
    monkeypatch.setattr(ud.QDesktopServices, "openUrl", lambda u: opened.append(u.toString()))
    d = ud.UpdateDialog(); _wait(d)
    d._btn_install.click()
    assert opened == ["https://pdf-tsopy.gr/"]
