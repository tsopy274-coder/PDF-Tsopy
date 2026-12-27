# SPDX-License-Identifier: GPL-3.0-or-later
"""Legacy PDFEquilibrist.Document cleanup in pdf_tsopy.registration (fake winreg)."""
import importlib.util
import sys
import types
from pathlib import Path

import pytest

_SRC = Path(__file__).resolve().parents[1] / "src" / "pdf_tsopy" / "registration.py"


class _FakeReg:
    """Tiny in-memory stand-in for winreg (HKCU only)."""

    HKEY_CURRENT_USER = "HKCU"
    KEY_SET_VALUE = 2
    KEY_ALL_ACCESS = 0xF003F

    def __init__(self):
        self.keys = {}  # path(lower) -> {value name: data}

    def add(self, path, values=None):
        self.keys[path.lower()] = dict(values or {})

    def OpenKey(self, hive, path, reserved=0, access=0):
        if path.lower() not in self.keys:
            raise FileNotFoundError(path)
        return path.lower()

    def QueryValueEx(self, key, name):
        vals = self.keys[key]
        if name not in vals:
            raise FileNotFoundError(name)
        return vals[name], 1

    def CloseKey(self, key):
        pass

    def EnumKey(self, key, i):
        prefix = key + "\\"
        subs = sorted({
            p[len(prefix):].split("\\")[0] for p in self.keys if p.startswith(prefix)
        })
        if i >= len(subs):
            raise OSError
        return subs[i]

    def DeleteKey(self, hive, path):
        self.keys.pop(path.lower(), None)

    def DeleteValue(self, key, name):
        if name not in self.keys[key]:
            raise FileNotFoundError(name)
        del self.keys[key][name]


@pytest.fixture()
def reg(monkeypatch):
    fake = _FakeReg()
    mod = types.ModuleType("winreg")
    for n in ("HKEY_CURRENT_USER", "KEY_SET_VALUE", "KEY_ALL_ACCESS"):
        setattr(mod, n, getattr(fake, n))
    for n in ("OpenKey", "QueryValueEx", "CloseKey", "EnumKey", "DeleteKey", "DeleteValue"):
        setattr(mod, n, getattr(fake, n))
    monkeypatch.setitem(sys.modules, "winreg", mod)
    spec = importlib.util.spec_from_file_location("registration_under_test", _SRC)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return fake, m


LEG = "software\\classes\\pdfequilibrist.document"
OWP = "software\\classes\\.pdf\\openwithprogids"


def _legacy(fake, command):
    fake.add(LEG, {"": "PDF Equilibrist Document"})
    fake.add(LEG + "\\defaulticon", {"": '""C:\\x.exe",0"'})
    fake.add(LEG + "\\shell")
    fake.add(LEG + "\\shell\\open")
    fake.add(LEG + "\\shell\\open\\command", {"": command})
    fake.add(OWP, {"PDFEquilibrist.Document": "", "PDFTsopy.Document": ""})


def test_removes_legacy_progid_pointing_at_tsopy(reg):
    fake, m = reg
    _legacy(fake, '"C:\\Program Files\\PDF-Tsopy\\PDF-Tsopy.exe" "%1"')
    assert m._remove_legacy_progid() is True
    assert not any(k.startswith(LEG) for k in fake.keys)
    assert "PDFEquilibrist.Document" not in fake.keys[OWP]
    assert "PDFTsopy.Document" in fake.keys[OWP]


def test_keeps_real_pdf_equilibrist_install(reg):
    fake, m = reg
    _legacy(fake, '"C:\\Program Files\\PDF-Equilibrist\\PDF-Equilibrist.exe" "%1"')
    assert m._remove_legacy_progid() is False
    assert LEG in fake.keys
    assert "PDFEquilibrist.Document" in fake.keys[OWP]


def test_nothing_to_do_when_absent(reg):
    fake, m = reg
    assert m._remove_legacy_progid() is False
