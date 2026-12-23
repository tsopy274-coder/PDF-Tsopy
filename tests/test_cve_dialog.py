# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util
import os
import sys
import types
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])
ROOT = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


class _Blocked(Exception):
    pass


def _load(blocked=False, deps=None, code=None):
    fake = {}
    pk = types.ModuleType("pdf_tsopy"); fake["pdf_tsopy"] = pk
    ck = types.ModuleType("pdf_tsopy.cve_checker")
    ck.get_installed_packages = lambda: {"a": "1"}
    ck.scan_dependencies = lambda p: deps if deps is not None else []
    ck.scan_source_code = lambda: code or {"available": True, "reason": "", "issues": []}
    nw = types.ModuleType("pdf_tsopy.network"); nw.is_blocked = lambda: blocked; nw.NetworkBlockedError = _Blocked
    i18 = types.ModuleType("pdf_tsopy.i18n"); i18.get_language = lambda: "el"
    pk.cve_checker, pk.network = ck, nw
    fake.update({"pdf_tsopy.cve_checker": ck, "pdf_tsopy.network": nw, "pdf_tsopy.i18n": i18})
    msgs = importlib.util.spec_from_file_location("pdf_tsopy.cve_messages", ROOT / "cve_messages.py")
    m = importlib.util.module_from_spec(msgs); msgs.loader.exec_module(m); fake["pdf_tsopy.cve_messages"] = m
    saved = {k: sys.modules.get(k) for k in fake}
    sys.modules.update(fake)
    try:
        spec = importlib.util.spec_from_file_location("cve_dialog_t", ROOT / "ui/cve_dialog.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    finally:
        for k, v in saved.items():
            sys.modules.pop(k, None)
            if v is not None:
                sys.modules[k] = v
    # Αποθήκευση αγνοημένων στη μνήμη: τα τεστ δεν αγγίζουν τα πραγματικά QSettings.
    mod._store = set()
    mod._load_ignored = lambda: set(mod._store)
    mod._save_ignored = lambda items: (mod._store.clear(), mod._store.update(items))
    return mod


def test_run_scan_blocked_skips_network():
    mod = _load(blocked=True)
    r = mod.run_scan()
    assert r["blocked"] and r["deps"] == []


def test_clean_result_shows_none_message():
    mod = _load(deps=[{"package": "a", "version": "1", "vulnerabilities": []}])
    dlg = mod.CVEDialog(); dlg._worker.wait(3000); app.processEvents()
    assert "Δεν εντοπίστηκαν ευπάθειες" in dlg._status.text() and dlg._deps.rowCount() == 1


def test_vulnerabilities_and_code_issues_listed():
    deps = [{"package": "x", "version": "2", "vulnerabilities": [{"id": "CVE-1", "summary": "bad"}]}]
    code = {"available": True, "reason": "", "issues": [
        {"file": "a.py", "line": 3, "severity": "HIGH", "issue_text": "eval"}]}
    mod = _load(deps=deps, code=code)
    dlg = mod.CVEDialog(); dlg._worker.wait(3000); app.processEvents()
    assert "CVE-1: bad" in dlg._deps.item(0, 2).text()
    assert dlg._code.rowCount() == 1 and "Βρέθηκαν" in dlg._status.text()


def test_ignore_selected_finding_and_restore():
    deps = [{"package": "Pillow", "version": "13.0.0", "vulnerabilities": [{"id": "GHSA-x", "summary": "dos"}]},
            {"package": "ok", "version": "1", "vulnerabilities": []}]
    mod = _load(deps=deps)
    dlg = mod.CVEDialog(); dlg._worker.wait(3000); app.processEvents()
    assert "GHSA-x" in dlg._deps.item(0, 2).text() and not dlg._btn_ignore.isEnabled()
    dlg._deps.selectRow(0); app.processEvents()
    assert dlg._btn_ignore.isEnabled()
    dlg._btn_ignore.click(); app.processEvents()
    assert dlg._deps.item(0, 2).text() == "—" and "Αγνοήθηκαν 1" in dlg._status.text()
    assert mod._store == {"Pillow==13.0.0:GHSA-x"}
    dlg._btn_reset.click(); app.processEvents()
    assert "GHSA-x" in dlg._deps.item(0, 2).text() and mod._store == set()


def test_ignored_only_for_same_version():
    deps = [{"package": "Pillow", "version": "13.1.0", "vulnerabilities": [{"id": "GHSA-x", "summary": "dos"}]}]
    mod = _load(deps=deps)
    mod._store.add("Pillow==13.0.0:GHSA-x")          # αγνοήθηκε για παλιότερη έκδοση
    dlg = mod.CVEDialog(); dlg._worker.wait(3000); app.processEvents()
    assert "GHSA-x" in dlg._deps.item(0, 2).text()
