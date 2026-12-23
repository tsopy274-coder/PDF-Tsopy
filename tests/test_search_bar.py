# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Δοκιμές για ui/search_bar.py (offscreen). Φορτώνει το αρχείο απευθείας."""
import importlib.util
import os
import sys
import types
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtWidgets import QApplication, QWidget

app = QApplication.instance() or QApplication([])
fake = types.ModuleType("pdf_tsopy.i18n"); fake.get_language = lambda: "el"
_saved = {k: sys.modules.get(k) for k in ("pdf_tsopy", "pdf_tsopy.i18n")}
sys.modules["pdf_tsopy"] = types.ModuleType("pdf_tsopy"); sys.modules["pdf_tsopy.i18n"] = fake
spec = importlib.util.spec_from_file_location(
    "sb", Path(__file__).resolve().parents[1] / "src/pdf_tsopy/ui/search_bar.py")
sb = importlib.util.module_from_spec(spec); spec.loader.exec_module(sb)
for _k, _v in _saved.items():
    sys.modules.pop(_k, None)
    if _v is not None:
        sys.modules[_k] = _v


class FakeViewer:
    def __init__(self): self.cleared = 0; self.scrolled = []
    def search_in_doc(self, t): return [(0, [1, 2]), (3, [1])] if t == "ab" else []
    def clear_search(self): self.cleared += 1
    def scroll_to_search_result(self, p): self.scrolled.append(p)


_KEEP = []


def make():
    v = FakeViewer(); host = QWidget(); bar = sb.SearchBar(v, host); bar._host = host; host.show(); _KEEP.append(host); return v, bar


def test_hidden_and_toggle():
    v, bar = make(); bar.hide(); assert not bar.isVisible()
    bar.toggle(); assert bar.isVisible(); bar.toggle(); assert not bar.isVisible()


def test_search_and_navigation():
    v, bar = make(); bar.show(); bar._edit.setText("ab"); bar._search()
    assert v.scrolled[-1] == 0 and "3" in bar._info.text()
    bar.next_result(); assert v.scrolled[-1] == 3
    bar.next_result(); assert v.scrolled[-1] == 0
    bar.prev_result(); assert v.scrolled[-1] == 3


def test_no_results_and_close_clears():
    v, bar = make(); bar.show(); bar._edit.setText("zz"); bar._search()
    assert bar._info.text() == "Κανένα αποτέλεσμα" and not bar._btn_next.isEnabled()
    n = v.cleared; bar.close_bar(); assert v.cleared == n + 1 and not bar.isVisible()
