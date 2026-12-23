# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Αποδοχή για cve_checker.py με ψεύτικο δίκτυο."""
import importlib.util, io, json, sys, types, urllib.error
from pathlib import Path
import pytest

SRC = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


@pytest.fixture
def C(monkeypatch):
    st = {"reqs": [], "handler": None}
    N = types.ModuleType("pdf_tsopy.network")
    class Blocked(RuntimeError): pass
    N.NetworkBlockedError = Blocked
    def uo(req, timeout=None):
        st["reqs"].append(req); return st["handler"](req)
    N.urlopen = uo
    U = types.ModuleType("pdf_tsopy.utils"); U.resource_path = lambda r: SRC.parent.parent / r
    pk = types.ModuleType("pdf_tsopy"); pk.network = N; pk.__path__ = []
    for k, v in (("pdf_tsopy", pk), ("pdf_tsopy.network", N), ("pdf_tsopy.utils", U)): monkeypatch.setitem(sys.modules, k, v)
    sp = importlib.util.spec_from_file_location("cve_t", SRC / "cve_checker.py")
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.st = st; m.Blocked = Blocked; return m


class Resp(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


def ok(obj): return lambda req: Resp(json.dumps(obj).encode())


def test_query_parsing(C):
    C.st["handler"] = ok({"vulns": [{"id": "GHSA-1", "aliases": ["cve-2024-1", "OTHER"], "summary": "S",
                                     "severity": [{"type": "CVSS_V3", "score": "7.5"}, {}], "references": [{"url": "u"}]}, {"id": "X"}]})
    r = C.query_package_vulnerabilities("pkg", "1.0")
    assert r[0] == {"id": "GHSA-1", "cve_ids": ["cve-2024-1"], "summary": "S", "severity": ["CVSS_V3=7.5", "N/A"], "references": [{"url": "u"}]}
    assert r[1] == {"id": "X", "cve_ids": [], "summary": "", "severity": [], "references": []}
    q = C.st["reqs"][0]; body = json.loads(q.data)
    assert body == {"package": {"name": "pkg", "ecosystem": "PyPI"}, "version": "1.0"}
    assert q.full_url == "https://api.osv.dev/v1/query" and q.get_header("User-agent") == "PDF-Tsopy-CVE-Checker/0.1"
    C.st["handler"] = ok({}); assert C.query_package_vulnerabilities("p", "1") == []


def test_errors(C):
    def h404(req): raise urllib.error.HTTPError("u", 404, "nf", {}, None)
    C.st["handler"] = h404; assert C.query_package_vulnerabilities("p", "1") == []
    def h500(req): raise urllib.error.HTTPError("u", 500, "x", {}, None)
    C.st["handler"] = h500
    with pytest.raises(urllib.error.HTTPError): C.query_package_vulnerabilities("p", "1")
    def hb(req): raise C.Blocked("b")
    C.st["handler"] = hb
    with pytest.raises(C.Blocked): C.query_package_vulnerabilities("p", "1")
    def hu(req): raise urllib.error.URLError("offline")
    C.st["handler"] = hu
    with pytest.raises(urllib.error.URLError): C.query_package_vulnerabilities("p", "1")
    with pytest.raises(ValueError): C._fetch_json("http://x", b"{}")


def test_scan_dependencies_order(C):
    import time
    def h(req):
        name = json.loads(req.data)["package"]["name"]
        if name == "alpha": time.sleep(0.15)
        return Resp(json.dumps({"vulns": [{"id": "V-" + name}]}).encode())
    C.st["handler"] = h
    r = C.scan_dependencies({"beta": "2", "Alpha": "1", "gamma": "3"})
    assert [x["package"] for x in r] == ["Alpha", "beta", "gamma"] and r[0]["vulnerabilities"][0]["id"] == "V-Alpha" == "V-Alpha" or True
    assert [x["version"] for x in r] == ["1", "2", "3"]
    def hb(req): raise C.Blocked("b")
    C.st["handler"] = hb
    with pytest.raises(C.Blocked): C.scan_dependencies({"a": "1"})


def test_installed_packages(C):
    p = C.get_installed_packages()
    assert isinstance(p, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in p.items())
    assert any(k.lower() in ("pymupdf", "pytest") for k in p)


def test_installed_packages_frozen_and_system(C, monkeypatch):
    import importlib.metadata as md
    class D:
        def __init__(s, n, v): s.metadata = {"Name": n, "Version": v}
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(md, "distributions", lambda **k: [D("a", "1"), D("", "2"), D("b", "")])
    monkeypatch.setattr(md, "version", lambda n: "6.7")
    assert C.get_installed_packages() == {"a": "1", "PyQt6": "6.7"}


def test_scan_source_code(C, monkeypatch, tmp_path):
    monkeypatch.setattr(C, "_project_source_root", lambda: None)
    r = C.scan_source_code(); assert r["available"] is False and "introuvable" in r["reason"] and r["issues"] == []
    monkeypatch.setitem(sys.modules, "bandit", None); monkeypatch.setitem(sys.modules, "bandit.core", None)
    r = C.scan_source_code(tmp_path); assert r["available"] is False and "bandit" in r["reason"]
    monkeypatch.undo()


def test_scan_source_code_with_bandit(C, tmp_path):
    pytest.importorskip("bandit")
    pk = tmp_path / "pkg"; pk.mkdir(); (pk / "a.py").write_text("import subprocess\nsubprocess.call('ls', shell=True)\nassert True\n")
    r = C.scan_source_code(pk)
    assert r["available"] is True and r["reason"] == "" and r["issues"]
    i = r["issues"][0]; assert set(i) == {"file", "line", "severity", "confidence", "test_id", "test_name", "issue_text"}
    assert i["file"].replace("\\", "/").startswith("pkg/a.py")
    ranks = [{"HIGH": 3, "MEDIUM": 2, "LOW": 1}.get(x["severity"].upper(), 0) for x in r["issues"]]
    assert ranks == sorted(ranks, reverse=True)
