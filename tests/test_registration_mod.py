# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Αποδοχή για registration.py με ψεύτικο μητρώο των Windows."""
import importlib.util, sys, types
from pathlib import Path
import pytest

SRC = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"
HK = "HKCU"; REG_SZ = 1


class FakeReg(types.ModuleType):
    HKEY_CURRENT_USER = HK; REG_SZ = REG_SZ; KEY_ALL_ACCESS = 0xF003F; KEY_SET_VALUE = 2; KEY_READ = 0x20019

    def __init__(self):
        super().__init__("winreg"); self.keys = {}

    def _p(self, h, path): return path.strip("\\").lower() if path else ""
    def CreateKey(self, h, path):
        p = self._p(h, path); parts = p.split("\\")
        for i in range(1, len(parts) + 1): self.keys.setdefault("\\".join(parts[:i]), {})
        return p
    def OpenKey(self, h, path, reserved=0, access=0):
        p = self._p(h, path)
        if p not in self.keys: raise FileNotFoundError(path)
        return p
    def SetValueEx(self, k, name, r, t, v): self.keys[k][name.lower() if False else name] = (v, t)
    def QueryValueEx(self, k, name):
        if name not in self.keys[k]: raise FileNotFoundError(name)
        return self.keys[k][name]
    def EnumKey(self, k, i):
        subs = sorted(x for x in self.keys if x.startswith(k + "\\") and "\\" not in x[len(k) + 1:])
        if i >= len(subs): raise OSError
        return subs[i].split("\\")[-1]
    def EnumValue(self, k, i):
        items = list(self.keys[k].items())
        if i >= len(items): raise OSError
        n, (v, t) = items[i]; return n, v, t
    def DeleteValue(self, k, name):
        if name not in self.keys[k]: raise FileNotFoundError(name)
        del self.keys[k][name]
    def DeleteKey(self, h, path):
        p = self._p(h, path)
        if any(x.startswith(p + "\\") for x in self.keys): raise OSError("has subkeys")
        del self.keys[p]


@pytest.fixture
def R(monkeypatch, tmp_path):
    reg = FakeReg(); monkeypatch.setitem(sys.modules, "winreg", reg)
    ico = tmp_path / "res" / "assets" / "logo"; ico.mkdir(parents=True); (ico / "fichier.ico").write_bytes(b"ICO")
    U = types.ModuleType("pdf_tsopy.utils"); U.resource_path = lambda r: tmp_path / "res" / r
    pk = types.ModuleType("pdf_tsopy"); pk.__path__ = []
    monkeypatch.setitem(sys.modules, "pdf_tsopy", pk); monkeypatch.setitem(sys.modules, "pdf_tsopy.utils", U)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    sp = importlib.util.spec_from_file_location("reg_t", SRC / "registration.py")
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.reg = reg; m.notified = []
    monkeypatch.setattr(m, "_notify_shell", lambda: m.notified.append(1)); return m


EXE = r"C:\Apps\PDF-Tsopy.exe"


def test_register_writes_keys(R):
    assert R.is_registered() is False and R.register(EXE) is True and R.is_registered() is True
    k = R.reg.keys; pid = r"software\classes\pdftsopy.document"
    assert k[pid][""][0] == "PDF Tsopy Document"
    assert k[pid + r"\shell\open\command"][""][0] == '"' + EXE + '" "%1"'
    assert k[pid + r"\defaulticon"][""][0].endswith(',0') and "fichier.ico" in k[pid + r"\defaulticon"][""][0]
    assert "PDFTsopy.Document" in k[r"software\classes\.pdf\openwithprogids"]
    app = r"software\classes\applications\pdf-tsopy.exe"
    assert k[app]["FriendlyAppName"][0] == "PDF Tsopy" and k[app + r"\shell\open\command"][""][0] == '"' + EXE + '" "%1"'
    assert R.notified and (Path(R.reg.keys and __import__("os").environ["LOCALAPPDATA"]) / "PDFTsopy" / "fichier.ico").read_bytes() == b"ICO"
    assert R._is_registered_for(EXE) and not R._is_registered_for(r"D:\Other\PDF-Tsopy.exe")


def test_icon_fallback(R, monkeypatch):
    monkeypatch.setattr(sys.modules["pdf_tsopy.utils"], "resource_path", lambda r: Path("/nonexistent/x.ico"))
    assert R._ensure_file_icon(EXE) == '"' + EXE + '",0'


def test_unregister(R):
    R.register(EXE); assert R.unregister() is True
    k = R.reg.keys
    assert not any(x.startswith(r"software\classes\pdftsopy.document") for x in k) and not any("applications\\pdf-tsopy.exe" in x for x in k)
    assert "PDFTsopy.Document" not in k[r"software\classes\.pdf\openwithprogids"] and R.is_registered() is False


def test_cleanups(R):
    mru = r"software\microsoft\windows\currentversion\explorer\fileexts\.pdf\openwithlist"
    R.reg.CreateKey(HK, mru); R.reg.keys[mru].update({"a": ("Acrobat.exe", 1), "b": ("PDF-Tsopy.exe", 1), "c": ("Reader.exe", 1), "MRUList": ("abc", 1)})
    ow = r"software\classes\.pdf\openwithprogids"
    R.reg.CreateKey(HK, ow); R.reg.keys[ow].update({"PDFTsopy.Document": ("", 1), "PDF-Tsopy.exe": ("", 1), "AcroExch.Document": ("", 1)})
    R._clean_mru_duplicates(); R._clean_open_with_progids()
    assert set(R.reg.keys[mru]) == {"a", "c", "MRUList"} and R.reg.keys[mru]["MRUList"][0] == "ac"
    assert set(R.reg.keys[ow]) == {"PDFTsopy.Document", "AcroExch.Document"}
    R._clean_mru_duplicates()                                                  # ξανά: κανένα σφάλμα


def test_delete_tree_and_errors(R):
    for p in ("a", "a\\b", "a\\b\\c", "a\\d"): R.reg.CreateKey(HK, p)
    R._delete_tree(HK, "a"); assert not R.reg.keys
    R._delete_tree(HK, "missing")                                              # καμία εξαίρεση


def test_auto_register(R, monkeypatch):
    monkeypatch.setattr(sys, "frozen", False, raising=False); assert R._get_exe_path() is None and R.auto_register() is False
    monkeypatch.setattr(sys, "frozen", True, raising=False); monkeypatch.setattr(sys, "executable", EXE)
    monkeypatch.setattr(sys, "platform", "linux"); assert R.auto_register() is False
    monkeypatch.setattr(sys, "platform", "win32"); assert R._get_exe_path() == EXE
    assert R.auto_register() is True and R._is_registered_for(EXE)
    called = []; monkeypatch.setattr(R, "register", lambda e: called.append(e) or True)
    assert R.auto_register() is True and called == []                           # ήδη σωστό: δεν ξαναγράφει
    monkeypatch.setattr(sys, "executable", r"D:\New\PDF-Tsopy.exe"); assert R.auto_register() is True and called == [r"D:\New\PDF-Tsopy.exe"]
