# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util
from pathlib import Path

import pymupdf

spec = importlib.util.spec_from_file_location(
    "erase", Path(__file__).resolve().parents[1] / "src/pdf_tsopy/operations/erase.py")
erase = importlib.util.module_from_spec(spec); spec.loader.exec_module(erase)


def _page():
    doc = pymupdf.open(); page = doc.new_page()
    page.insert_text((72, 100), "Hello secret world", fontsize=14)
    return doc, page


def test_erase_removes_text_for_good():
    doc, page = _page()
    quads = [pymupdf.Rect(w[:4]).quad for w in page.get_text("words") if w[4] == "secret"]
    assert erase.erase_text(page, quads) == 1
    text = page.get_text()
    assert "secret" not in text and "Hello" in text and "world" in text


def test_blackout_also_removes_text_and_draws_box():
    doc, page = _page()
    quads = [pymupdf.Rect(w[:4]).quad for w in page.get_text("words") if w[4] == "secret"]
    erase.erase_text(page, quads, blackout=True)
    assert "secret" not in page.get_text()
    pix = page.get_pixmap(clip=pymupdf.Rect(quads[0].rect))
    dark = sum(1 for i in range(0, len(pix.samples), pix.n) if pix.samples[i] < 20)
    assert dark > 0.6 * pix.width * pix.height


def test_no_quads_does_nothing():
    doc, page = _page()
    assert erase.erase_text(page, []) == 0 and "secret" in page.get_text()
