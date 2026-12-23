# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Helpers: locating bundled assets (source tree or PyInstaller exe)."""
from __future__ import annotations

import sys
from pathlib import Path


def resource_path(relative: str) -> Path:
    """Return the path of a bundled asset. Never raises."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass) / relative

    try:
        root = Path(__file__).resolve().parent.parent.parent
    except Exception:
        root = Path(__file__).parent.parent.parent
    first = root / relative
    try:
        if first.exists():
            return first
        second = Path(sys.prefix) / "share" / "pdf-tsopy" / relative
        if second.exists():
            return second
    except Exception:
        pass
    return first
