# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pdf_tsopy import theme as T


def test_remap_and_unknown_kept():
    m = T.THEMES["purple"]
    out = T.remap("background: #1f2733; color: #F0F0F0; border: 1px solid #3A4457;", m)
    assert "#1A1230" in out and "#F0F0F0" in out and "#3D2F6B" in out and "#1f2733" not in out
    assert T.remap("x", {}) == "x" and T.remap("#123456", m) == "#123456"


def test_all_themes_have_names_and_same_keys():
    keys = set(T.THEMES["midnight"])
    for tid, m in T.THEMES.items():
        assert tid in T.NAMES and len(T.NAMES[tid]) == 6
        assert tid == "classic" or set(m) == keys
    assert set(T.TITLE) == set(T.RESTART) == {"el", "en", "de", "fr", "it", "es"}


def test_default_is_purple():
    assert T.DEFAULT == "purple" and T.DEFAULT in T.THEMES
