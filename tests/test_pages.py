# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os
from pathlib import Path
import pymupdf
import pytest

spec = importlib.util.spec_from_file_location("pages_mod", os.path.join(os.path.dirname(__file__), "..", "src", "pdf_tsopy", "operations", "pages.py"))
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)


def mk(n=4, sizes=None):
    d = pymupdf.open()
    for i in range(n):
        w, h = sizes[i] if sizes else (595, 842)
        p = d.new_page(width=w, height=h); p.insert_text((72, 100), f"PAGE{i+1}")
    return d


def texts(d):
    return [p.get_text().strip() for p in d]


def test_rotate():
    d = mk(); P.rotate_pages(d, 90); assert [p.rotation for p in d] == [90] * 4
    d = mk(); P.rotate_pages(d, -90, [1, 2]); assert [p.rotation for p in d] == [0, 270, 270, 0]
    d = mk(); P.rotate_pages(d, 90, [0]); P.rotate_pages(d, 270, [0]); assert d[0].rotation == 0
    with pytest.raises(ValueError):
        P.rotate_pages(mk(), 45)


def test_invert_extract_merge_split(tmp_path):
    d = mk(); r = P.invert_pages(d)
    assert texts(d) == ["PAGE1", "PAGE2", "PAGE3", "PAGE4"] and texts(r) == ["PAGE4", "PAGE3", "PAGE2", "PAGE1"]
    n = P.extract_pages(d, [2, 0, 9]); assert texts(n) == ["PAGE1", "PAGE3"] and len(d) == 4
    assert len(P.extract_pages(d, [])) == 0
    d3 = mk(3); d3.save(tmp_path / "a.pdf"); mk(2).save(tmp_path / "b.pdf")
    assert texts(P.merge_pdfs([tmp_path / "b.pdf", tmp_path / "a.pdf"])) == ["PAGE1", "PAGE2", "PAGE1", "PAGE2", "PAGE3"]
    assert len(P.merge_pdfs([])) == 0
    out = P.split_pdf(pymupdf.open(tmp_path / "a.pdf"), tmp_path / "o" / "x")
    assert [p.name for p in out] == ["page_1.pdf", "page_2.pdf", "page_3.pdf"]
    assert all(pymupdf.open(p).page_count == 1 for p in out)


def test_insert(tmp_path):
    d = mk(2); P.insert_page(d, 0); assert texts(d) == ["PAGE1", "", "PAGE2"] and tuple(d[1].rect) == (0, 0, 595, 842)
    d = mk(2); P.insert_page(d, -1); assert texts(d)[1:] == ["PAGE1", "PAGE2"]
    mk(3).save(tmp_path / "s.pdf"); d = mk(2); P.insert_page(d, 1, tmp_path / "s.pdf")
    assert texts(d) == ["PAGE1", "PAGE2", "PAGE1", "PAGE2", "PAGE3"]


def test_crop_and_size():
    d = mk(2); P.crop_page(d, 0, pymupdf.Rect(50, 50, 300, 400))
    assert tuple(d[0].cropbox) == (50, 50, 300, 400) and tuple(d[0].rect) == (0, 0, 250, 350) and tuple(d[0].mediabox) == (0, 0, 595, 842)
    d = mk(2); P.set_page_size(d, 0, 300, 400)
    assert tuple(d[0].rect) == (0, 0, 300, 400)
    w = d[0].get_text("words")[0]; assert abs(w[0] - 72) < 5 and 85 < w[1] < 100          # κείμενο στην ίδια θέση από πάνω-αριστερά
    P.set_page_size(d, 1, 700, 900); assert tuple(d[1].rect) == (0, 0, 700, 900)
    d = mk(1); d[0].set_rotation(90); P.set_page_size(d, 0, 300, 200)
    assert d[0].rotation == 90 and (round(d[0].rect.width), round(d[0].rect.height)) == (300, 200)


def test_set_page_sizes_orientation():
    d = mk(3, [(595, 842), (842, 595), (595, 842)]); d[2].set_rotation(90)
    P.set_page_sizes(d, [0, 1, 2], 400, 300, "auto")
    assert [(p.rect.width, p.rect.height) for p in d] == [(300, 400), (400, 300), (400, 300)]
    d = mk(2, [(595, 842), (842, 595)]); P.set_page_sizes(d, [0, 1], 400, 300, "portrait")
    assert [(p.rect.width, p.rect.height) for p in d] == [(300, 400)] * 2
    d = mk(2, [(595, 842), (842, 595)]); P.set_page_sizes(d, [0], 400, 300, "landscape")
    assert [(p.rect.width, p.rect.height) for p in d] == [(400, 300), (842, 595)]


def test_resize_scaled_links_and_text():
    d = mk(2); d[0].insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(70, 90, 150, 110), "uri": "https://x.org"})
    n = P.resize_pages_scaled(d, [0], 400, 300, "auto")
    assert len(n) == 2 and len(d) == 2 and n is not d
    assert [(p.rect.width, p.rect.height) for p in n] == [(300, 400), (595, 842)]
    assert texts(n) == ["PAGE1", "PAGE2"]
    l = n[0].get_links()
    assert len(l) == 1 and l[0]["kind"] == pymupdf.LINK_URI and l[0].get("uri") == "https://x.org"
    r = l[0]["from"]; exp = (41.9, 42.8, 79.9, 52.3)
    assert all(abs(a - b) < 1.0 for a, b in zip(tuple(r), exp))
    assert [(p.rect.width, p.rect.height) for p in P.resize_pages_scaled(mk(2), None, 300, 300, "portrait")] == [(300, 300)] * 2
