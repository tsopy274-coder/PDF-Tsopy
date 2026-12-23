# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys, types
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QSettings

ROOT = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


@pytest.fixture
def S(monkeypatch, tmp_path):
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path))
    QSettings("Bit-Scripts", "PDF-Tsopy").clear()
    calls = []
    net = types.ModuleType("pdf_tsopy.network"); net.set_blocked = lambda b: calls.append(b)
    pkg = types.ModuleType("pdf_tsopy"); pkg.network = net
    monkeypatch.setitem(sys.modules, "pdf_tsopy", pkg); monkeypatch.setitem(sys.modules, "pdf_tsopy.network", net)
    sp = importlib.util.spec_from_file_location("settings_under_test", ROOT / "settings.py")
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.calls = calls
    return m


def test_defaults(S, monkeypatch):
    assert S.network_blocked() is False and S.ocr_dpi() == 300
    monkeypatch.setattr(sys, "platform", "win32"); assert S.startup_update_check() is True
    monkeypatch.setattr(sys, "platform", "linux"); assert S.startup_update_check() is False


def test_roundtrip_and_keys(S):
    S.set_network_blocked(True); assert S.network_blocked() is True and S.calls == [True]
    S.set_network_blocked(False); assert S.network_blocked() is False and S.calls == [True, False]
    S.set_startup_update_check(True); assert S.startup_update_check() is True
    S.set_startup_update_check(False); assert S.startup_update_check() is False
    S.set_ocr_dpi(500); assert S.ocr_dpi() == 500 and isinstance(S.ocr_dpi(), int)
    s = QSettings("Bit-Scripts", "PDF-Tsopy")
    assert s.contains("network/blocked") and s.contains("network/check_updates_on_startup") and s.contains("ocr/dpi")


def test_apply_network_policy(S):
    S.apply_network_policy(); assert S.calls == [False]
    QSettings("Bit-Scripts", "PDF-Tsopy").setValue("network/blocked", True)
    S.apply_network_policy(); assert S.calls == [False, True]


def test_cve_ignored_roundtrip(S):
    assert S.cve_ignored() == set()
    S.set_cve_ignored({"Pillow==13.0.0:GHSA-x", "a==1:CVE-2"})
    assert S.cve_ignored() == {"Pillow==13.0.0:GHSA-x", "a==1:CVE-2"}
    S.set_cve_ignored(set()); assert S.cve_ignored() == set()
    S.set_cve_ignored({"only"}); assert S.cve_ignored() == {"only"}
