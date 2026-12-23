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
_fake = {"pdf_tsopy": types.ModuleType("pdf_tsopy"), "pdf_tsopy.i18n": types.ModuleType("pdf_tsopy.i18n")}
_fake["pdf_tsopy.i18n"].get_language = lambda: "el"
_saved = {k: sys.modules.get(k) for k in _fake}
sys.modules.update(_fake)
_spec = importlib.util.spec_from_file_location("tb_t", ROOT / "ui/title_bar.py")
tb = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(tb)
for _k, _v in _saved.items():
    sys.modules.pop(_k, None)
    if _v is not None:
        sys.modules[_k] = _v


def _bar():
    bar = tb.TitleBar(); bar.resize(900, 32); bar.show(); app.processEvents(); return bar


def test_add_selects_without_signal_and_set_current_emits():
    bar = _bar(); seen = []
    bar.tab_changed.connect(seen.append)
    bar.add_tab("a.pdf"); bar.add_tab("b.pdf")
    assert bar.current_index() == 1 and seen == []
    bar.set_current_index(0)
    assert bar.current_index() == 0 and seen == [0]


def test_remove_keeps_selection_consistent():
    bar = _bar()
    for n in "abc":
        bar.add_tab(n)
    bar.set_current_index(2)
    bar.remove_tab(0)
    assert bar.tab_count() == 2 and bar.current_index() == 1 and bar.tab_title(1) == "c"
    bar.remove_tab(1)
    assert bar.current_index() == 0
    bar.remove_tab(0)
    assert bar.current_index() == -1 and bar.tab_count() == 0


def test_click_and_close_signals():
    bar = _bar(); changed, closed = [], []
    bar.tab_changed.connect(changed.append); bar.tab_close_requested.connect(closed.append)
    bar.add_tab("a"); bar.add_tab("b")
    bar._tabs[0].clicked.emit(bar._tabs[0])
    bar._tabs[1].close_clicked.emit(bar._tabs[1])
    assert changed == [0] and closed == [1]


def test_buttons_and_title_and_language_label():
    bar = _bar(); got = []
    for s in ("minimize_requested", "maximize_requested", "close_requested", "new_tab_requested"):
        getattr(bar, s).connect(lambda s=s: got.append(s))
    for b in (bar._btn_min, bar._btn_max, bar._btn_close, bar._btn_new):
        b.click()
    assert got == ["minimize_requested", "maximize_requested", "close_requested", "new_tab_requested"]
    bar.add_tab("x.pdf"); bar.set_tab_title(0, "renamed.pdf")
    assert bar.tab_title(0) == "renamed.pdf" and "EL" in bar._btn_lang.text()
    bar.update_max_button(True); assert bar._maximized


def test_language_menu_lists_languages_and_emits_choice(monkeypatch):
    from PyQt6.QtWidgets import QMenu
    bar = _bar(); chosen = []
    bar.language_requested.connect(chosen.append)
    seen = {}
    def fake_exec(self, *a, **k):
        seen["items"] = [a.text() for a in self.actions()]
        return self.actions()[2]          # Deutsch
    monkeypatch.setattr(QMenu, "exec", fake_exec)
    bar._btn_lang.click()
    assert len(seen["items"]) == 4 and seen["items"][0].strip().startswith("✓") and "English" in seen["items"][1]
    assert chosen == ["de"]
    monkeypatch.setattr(QMenu, "exec", lambda self, *a, **k: self.actions()[0])   # ίδια γλώσσα (el): χωρίς εκπομπή
    bar._btn_lang.click()
    assert chosen == ["de"]



def test_undo_button_signal_and_enabled():
    bar = _bar()
    assert not bar._btn_undo.isEnabled()
    got = []; bar.undo_requested.connect(lambda: got.append(1))
    bar.set_undo_enabled(True); bar._btn_undo.click(); assert got == [1]
    bar.set_undo_enabled(False); assert not bar._btn_undo.isEnabled()
    assert "Ctrl+Z" in bar._btn_undo.toolTip()
