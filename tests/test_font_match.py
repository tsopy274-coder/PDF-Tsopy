# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import os
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pymupdf
import pytest
from PyQt6 import QtWidgets

from pdf_tsopy.operations import font_match as fm
from pdf_tsopy.operations import fonts

FONTS = Path(__file__).resolve().parents[1] / "fonts"
_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture(autouse=True)
def only_bundled(monkeypatch):
    monkeypatch.setattr(fm, "_font_dirs", lambda: [FONTS])
    monkeypatch.setattr(fm, "_catalog", None)
    fonts.clear_text_font_override()
    yield
    fonts.clear_text_font_override()


def pdf_with(fontfile=None, fontname="helv", size=14, color=(1, 0, 0), text="Hello world sample text"):
    d = pymupdf.open(); p = d.new_page()
    kw = {"fontfile": str(FONTS / fontfile), "fontname": "f1"} if fontfile else {"fontname": fontname}
    p.insert_text((72, 100), text, fontsize=size, color=color, **kw)
    return d, p


def test_normalize():
    n = fm.normalize_family
    assert n("ABCDEF+Arial-BoldMT") == "arial" and n("TimesNewRomanPS-BoldItalicMT") == "timesnewroman"
    assert n("Liberation Serif") == "liberationserif" and n("Calibri") == "calibri"


def test_catalog_and_variants():
    cat = fm.font_catalog()
    assert {"liberationserif", "dejavusans", "liberationmono"} <= {e.key for e in cat}
    e = fm.family_variant("Liberation Serif", False, False)
    assert e and e.family == "Liberation Serif" and not e.bold
    assert "Liberation Sans" in fm.families() and fm.families("καλημέρα")      # DejaVu/Liberation έχουν ελληνικά


def test_detect_embedded_font_size_color():
    _, page = pdf_with("LiberationSerif-Regular.ttf", size=14, color=(1, 0, 0))
    det = fm.detect_page_font(page)
    assert det.key == "liberationserif" and det.size == 14 and det.color == (1.0, 0.0, 0.0) and not det.bold
    assert fm.detect_page_font(pymupdf.open().new_page()) is None


def test_match_prefers_same_family_and_covers_greek():
    _, page = pdf_with("LiberationSerif-Regular.ttf")
    entry = fm.match_font(fm.detect_page_font(page), "Καλημέρα κόσμε")
    assert entry.family == "Liberation Serif" and fm.covers(entry, "Καλημέρα")


@pytest.mark.parametrize("base14,expected", [("helv", "liberationsans"), ("tiro", "liberationserif"), ("cour", "liberationmono")])
def test_base14_maps_to_similar_font(base14, expected):
    _, page = pdf_with(fontname=base14)
    entry = fm.match_font(fm.detect_page_font(page), "text")
    assert entry.key == expected


def test_nearest_span_and_dominant():
    d = pymupdf.open(); p = d.new_page()
    p.insert_text((72, 100), "Big serif text long long", fontsize=20, fontfile=str(FONTS / "LiberationSerif-Regular.ttf"), fontname="a")
    p.insert_text((72, 700), "sans", fontsize=9, fontfile=str(FONTS / "LiberationSans-Regular.ttf"), fontname="b")
    assert fm.detect_page_font(p).key == "liberationserif"
    assert fm.detect_page_font(p, near=pymupdf.Point(80, 698)).key == "liberationsans"


def test_font_kwargs_and_override():
    e = fm.family_variant("DejaVu Sans", False, False)
    kw = fm.font_kwargs(e)
    assert kw["fontfile"].endswith("DejaVuSans.ttf") and kw["fontname"].startswith("tsopy_u")
    assert fm.font_kwargs(None) == {}
    fonts.set_text_font_override("abc", kw)
    assert fonts.text_font_kwargs("abc") == kw and fonts.text_font_kwargs("other") != kw
    fonts.clear_text_font_override(); assert fonts.text_font_kwargs("abc") != kw


def test_dialog_uses_detected_font_and_allows_choice():
    from pdf_tsopy.ui.add_text_dialog import AddTextDialog
    _, page = pdf_with("LiberationSerif-Regular.ttf", size=14, color=(0, 0, 1))
    dlg = AddTextDialog(None, page)
    assert dlg._size.value() == 14 and dlg._font.itemText(0) and dlg._font.currentData() is None
    dlg._edit.setPlainText("Καλημέρα")
    r = dlg.result_data()
    assert r["font_family"] == "Liberation Serif" and r["fontsize"] == 14 and r["color"] == (0.0, 0.0, 1.0)
    assert r["font_kwargs"]["fontfile"].endswith("LiberationSerif-Regular.ttf")
    dlg._font.setCurrentIndex(dlg._font.findData("DejaVu Sans")); dlg._bold.setChecked(True)
    assert dlg.result_data()["font_family"].startswith("DejaVu Sans")
    dlg._edit.setPlainText("   "); assert dlg.result_data() is None


def test_patch_replaces_add_text_and_clears_override(monkeypatch):
    from pdf_tsopy.ui.tabs import modifier_patch
    from pdf_tsopy.ui import add_text_dialog
    calls = []

    class Doc:
        is_open = True
        fitz_doc = [None]

    class Tab:
        viewer = type("V", (), {"current_page_index": 0})()
        _floating = None
        def _get_doc(self): return Doc()
        def _t(self, k): return k
        def _start_placing(self, data, idx): calls.append((data, idx, fonts.text_font_kwargs("Hi")))
        def _on_item_committed(self, result, idx): calls.append(("committed", fonts.text_font_kwargs("Hi")))
    modifier_patch.install(Tab); modifier_patch.install(Tab)          # ιδεμπόταντ
    monkeypatch.setattr(add_text_dialog, "ask_new_text", lambda parent, page=None, default_size=11: {
        "text": "Hi", "fontsize": 12.0, "color": (0, 0, 0), "font_kwargs": {"fontname": "x1", "fontfile": "f.ttf"}})
    t = Tab(); t._add_text()
    d0 = calls[0][0]
    assert (d0["type"], d0["text"], d0["fontsize"], d0["color"]) == ("text", "Hi", 12.0, (0, 0, 0))
    assert d0["font_kwargs"]["fontfile"] == "f.ttf" and d0["bold"] is False and d0["italic"] is False
    assert calls[0][2]["fontfile"] == "f.ttf"
    t._on_item_committed({}, 0)
    assert calls[1][1]["fontfile"] == "f.ttf"                          # κατά την εγγραφή ισχύει η επιλογή
    assert fonts.text_font_kwargs("Hi").get("fontfile") != "f.ttf"     # και μετά καθαρίζεται
    # αλλαγή γραμματοσειράς μέσα στο πλαίσιο: ισχύει η νέα επιλογή κατά την εγγραφή
    t._on_item_committed({"type": "text", "text": "Hi", "font_kwargs": {"fontname": "x2", "fontfile": "g.ttf"}}, 0)
    assert calls[2][1]["fontfile"] == "g.ttf"
    assert fonts.text_font_kwargs("Hi").get("fontfile") != "g.ttf"
    monkeypatch.setattr(add_text_dialog, "ask_new_text", lambda *a, **k: None)
    n = len(calls); t._add_text(); assert len(calls) == n               # άκυρο: τίποτα
