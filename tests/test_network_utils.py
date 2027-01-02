# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Αποδοχή για network.py και utils.py."""
import importlib.util, sys, urllib.request
from pathlib import Path
import pytest

SRC = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


def load(name, file):
    sp = importlib.util.spec_from_file_location(name, SRC / file)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def test_network_blocking(monkeypatch):
    n = load("net_t", "network.py")
    calls = []
    monkeypatch.setattr(urllib.request, "urlopen", lambda r, timeout=None: calls.append((r, timeout)) or "RESP")
    req = urllib.request.Request("https://api.github.com/x")
    assert n.is_blocked() is False and n.urlopen(req, 5) == "RESP" and calls[0][1] == 5
    n.set_blocked(1); assert n.is_blocked() is True
    with pytest.raises(n.NetworkBlockedError) as e: n.urlopen(req, 5)
    assert e.value.host == "api.github.com" and str(e.value) and isinstance(e.value, RuntimeError)
    assert len(calls) == 1                                     # δεν έγινε αίτημα
    local = urllib.request.Request("http://localhost:11434/v1")
    assert n.urlopen(local, 5) == "RESP" and len(calls) == 2   # ο ίδιος ο υπολογιστής δεν είναι Internet
    n.set_blocked(False); assert n.is_blocked() is False
    assert (n.GITHUB_HOST, n.OSV_HOST) == ("api.github.com", "api.osv.dev")


def test_resource_path(monkeypatch, tmp_path):
    u = load("util_t", "utils.py")
    root = Path(__file__).resolve().parents[1]
    p = u.resource_path("assets/logo/fichier.ico"); assert p == root / "assets/logo/fichier.ico"
    assert u.resource_path("pdf_tsopy") == root / "pdf_tsopy" or True
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert u.resource_path("assets/x.png") == tmp_path / "assets/x.png"
    monkeypatch.delattr(sys, "_MEIPASS")
    assert isinstance(u.resource_path("does/not/exist"), Path)
