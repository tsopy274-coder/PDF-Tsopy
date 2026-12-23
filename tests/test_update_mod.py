# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Αποδοχή για update.py με ψεύτικο δίκτυο."""
import importlib.util, io, json, os, sys, types, urllib.error
from pathlib import Path
import pytest

SRC = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


class Resp(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


@pytest.fixture
def U(monkeypatch):
    st = {"reqs": [], "h": None}
    N = types.ModuleType("pdf_tsopy.network")
    class Blocked(RuntimeError): pass
    N.NetworkBlockedError = Blocked
    N.urlopen = lambda req, timeout=None: (st["reqs"].append((req, timeout)), st["h"](req))[1]
    pk = types.ModuleType("pdf_tsopy"); pk.network = N; pk.__path__ = []
    for k, v in (("pdf_tsopy", pk), ("pdf_tsopy.network", N)): monkeypatch.setitem(sys.modules, k, v)
    monkeypatch.delenv("pdf_tsopy_UPDATE_REPO", raising=False)
    sp = importlib.util.spec_from_file_location("upd_t", SRC / "update.py")
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.st = st; m.Blocked = Blocked; return m


def js(o): return lambda req: Resp(json.dumps(o).encode())


def test_versions(U):
    assert U._normalize_version("v1.7.1") == (1, 7, 1) and U._normalize_version("1.7.1-beta") == (1, 7, 1) and U._normalize_version("abc") == () and U._normalize_version("7") == ()
    r = lambda t: {"tag_name": t}
    assert U.is_newer_release("1.7.0", r("v1.7.1")) and not U.is_newer_release("1.7.1", r("v1.7.1")) and not U.is_newer_release("1.10", r("1.9"))
    assert U.is_newer_release("1.9", r("1.10")) and not U.is_newer_release("", r("1.1")) and not U.is_newer_release("1.0", {})
    assert U.is_newer_release("1.0", {"name": "PDF 1.1"})


def test_latest_release(U):
    U.st["h"] = js({"tag_name": "v2.0.0"})
    assert U.get_latest_release_info("1.0.0") == {"tag_name": "v2.0.0"} and U.get_latest_release_info("2.0.0") is None
    req, to = U.st["reqs"][0]
    assert req.full_url == "https://api.github.com/repos/tsopy274-coder/PDF-Tsopy/releases/latest" and req.get_header("User-agent") == "PDF-Tsopy-Updater/0.1"
    assert req.get_header("Accept") == "application/vnd.github+json" and to == 10
    U.latest_release("a/b"); assert U.st["reqs"][-1][0].full_url.endswith("/repos/a/b/releases/latest")
    def h404(req): raise urllib.error.HTTPError("u", 404, "x", {}, None)
    U.st["h"] = h404; assert U.latest_release() is None and U.get_latest_release_info("1.0") is None
    def h500(req): raise urllib.error.HTTPError("u", 500, "x", {}, None)
    U.st["h"] = h500
    with pytest.raises(urllib.error.HTTPError): U.latest_release()
    with pytest.raises(ValueError): U.latest_release("noslash")
    with pytest.raises(ValueError): U._fetch_json("http://x")


def test_assets_and_paths(U, tmp_path):
    rel = {"assets": [{"name": "notes.txt"}, {"name": "PDF-Tsopy-Setup.EXE", "browser_download_url": "https://x/y"}], "html_url": "https://h"}
    assert U.find_installer_asset(rel)["name"] == "PDF-Tsopy-Setup.EXE" and U.find_installer_asset({"assets": None}) is None and U.find_installer_asset({}) is None
    assert U.get_release_page_url(rel) == "https://h" and U.get_release_page_url({}) is None
    assert U.get_download_target({"name": "../../evil.exe"}).name == "evil.exe" and U.get_download_target({}).name == "PDF-Tsopy-Update.exe"
    import tempfile; assert U.get_download_target({"name": "a.exe"}).parent == Path(tempfile.gettempdir())


def test_download(U, tmp_path):
    U.st["h"] = lambda req: Resp(b"BINARY")
    out = U.download_release_asset({"browser_download_url": "https://x/a.exe"}, tmp_path / "sub" / "a.exe")
    assert out.read_bytes() == b"BINARY" and U.st["reqs"][-1][0].get_header("Accept") == "application/octet-stream" and U.st["reqs"][-1][1] == 120
    with pytest.raises(ValueError): U.download_release_asset({}, tmp_path / "b")
    with pytest.raises(ValueError): U.download_release_asset({"browser_download_url": "file:///etc/passwd"}, tmp_path / "b")
    assert not (tmp_path / "b").exists()


def test_stats(U):
    U.st["h"] = js([{"tag_name": "v1.1", "assets": [{"download_count": 5}, {"download_count": None}]}, {"tag_name": "v1.0", "assets": [{"download_count": 7}]}, {"tag_name": "x", "assets": None}])
    assert U.get_download_stats(current_version="1.1") == {"current": 5, "total": 12, "releases": 3}
    assert U.get_download_stats()["current"] == 0
    U.st["h"] = js({"not": "a list"}); assert U.all_releases() == []
    def hu(req): raise urllib.error.URLError("off")
    U.st["h"] = hu; assert U.all_releases() == [] and U.get_download_stats() == {"current": 0, "total": 0, "releases": 0}
    def hb(req): raise U.Blocked("b")
    U.st["h"] = hb
    with pytest.raises(U.Blocked): U.all_releases()


def test_flatpak_and_linux(U, monkeypatch, tmp_path):
    monkeypatch.delenv("FLATPAK_ID", raising=False)
    monkeypatch.setattr(os.path, "exists", lambda p: False if p == "/.flatpak-info" else os.path.lexists(p))
    assert U.is_flatpak() is False
    monkeypatch.setenv("FLATPAK_ID", "x"); assert U.is_flatpak() is True; monkeypatch.delenv("FLATPAK_ID")
    monkeypatch.setattr(sys, "platform", "linux")
    orig = Path.read_text
    def rt(self, *a, **k):
        if str(self) == "/etc/os-release": return rt.content
        return orig(self, *a, **k)
    monkeypatch.setattr(Path, "read_text", rt)
    rt.content = 'NAME="X"\nID=manjaro\nID_LIKE="arch"\n'; assert U.linux_update_command() == "yay -Syu"
    rt.content = "ID=ubuntu\n"; assert U.linux_update_command().startswith("sudo apt") and "pdf-tsopy" in U.linux_update_command()
    rt.content = "ID=fedora\n"; assert U.linux_update_command().startswith("sudo dnf")
    rt.content = "ID=alpine\n"; assert U.linux_update_command() is None
    monkeypatch.setattr(sys, "platform", "win32"); rt.content = "ID=ubuntu\n"; assert U.linux_update_command() is None
