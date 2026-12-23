# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Διάλογος «Σύνδεσμος»: web, email, σελίδα εγγράφου."""
import importlib.util, os
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtWidgets import QApplication

_app = QApplication.instance() or QApplication([])
PATH = Path(__file__).resolve().parents[1] / "src/pdf_tsopy/ui/link_dialog.py"
sp = importlib.util.spec_from_file_location("link_dialog_t", PATH)
L = importlib.util.module_from_spec(sp); sp.loader.exec_module(L)


@pytest.mark.parametrize("addr,ok", [("a@b.gr", True), ("first.last@sub.example.com", True), ("a@b", False),
                                     ("a b@c.gr", False), ("@c.gr", False), ("a@@c.gr", False), ("", False)])
def test_email_validation(addr, ok):
    assert L.is_valid_email(addr) is ok


def test_normalize_web():
    assert L.normalize_web(" example.com ") == "https://example.com"
    assert L.normalize_web("http://x.org") == "http://x.org"
    assert L.normalize_web("mailto:a@b.gr") == "mailto:a@b.gr"


def test_item_data_kinds():
    w = L.link_item_data({"kind": "web", "target": "example.com", "show_text": True}, lang="en")
    assert w["link_uri"] == "https://example.com" and w["text"] == "https://example.com" and w["show_text"] is True
    m = L.link_item_data({"kind": "mail", "target": " a@b.gr ", "show_text": False}, lang="en")
    assert m["link_uri"] == "mailto:a@b.gr" and m["text"] == "a@b.gr" and m["show_text"] is False
    p = L.link_item_data({"kind": "page", "target": 3, "show_text": True}, lang="de")
    assert p["link_page"] == 2 and p["text"] == "→ Seite 3" and "link_uri" not in p
    assert L.link_item_data({"kind": "page", "target": 3}, lang="fr")["text"] == "→ page 3"
    assert L.link_item_data({"kind": "page", "target": 3}, lang="el")["text"] == "→ σελίδα 3"


def test_dialog_validation_and_result():
    d = L.LinkDialog(None, page_count=5, current_page=2, lang="en")
    assert d._spin.value() == 3 and d._spin.maximum() == 5
    d._edit.setText("")
    d._accept(); assert d.result() != 1 and d._err.text()                      # άδεια διεύθυνση: δεν κλείνει
    d._edit.setText("example.com"); d._accept(); assert d.result_data() == {"kind": "web", "target": "example.com", "show_text": True}
    d2 = L.LinkDialog(None, 5, 0, "en"); d2._r_mail.setChecked(True); d2._edit.setText("nope")
    d2._accept(); assert "valid" in d2._err.text()
    d2._edit.setText("me@x.gr"); d2._accept(); assert d2._err.text() == "" and d2.result_data()["kind"] == "mail"
    d3 = L.LinkDialog(None, 4, 0, "en"); d3._r_page.setChecked(True); d3._spin.setValue(4); d3._show.setChecked(False)
    assert d3.result_data() == {"kind": "page", "target": 4, "show_text": False}


def test_dialog_all_languages_have_all_keys():
    keys = set(L._T["el"])
    assert all(set(v) == keys for v in L._T.values())
