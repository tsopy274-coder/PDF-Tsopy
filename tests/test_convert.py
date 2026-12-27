# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys, types
from pathlib import Path
import pymupdf
import pytest

pytest.importorskip("pdfplumber"); pytest.importorskip("openpyxl"); pytest.importorskip("pptx"); pytest.importorskip("PIL")
spec = importlib.util.spec_from_file_location("convert_mod", os.path.join(os.path.dirname(__file__), "..", "src", "pdf_tsopy", "operations", "convert.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)


def rich_pdf(path):
    d = pymupdf.open(); p = d.new_page()
    p.insert_text((72, 80), "Main Title", fontsize=24, fontname="hebo")
    p.insert_text((72, 120), "Subtitle here", fontsize=16, fontname="hebo")
    y = 150
    for line in ["This is a normal paragraph of body text that goes on.", "It continues on a second line with more words."]:
        p.insert_text((72, y), line, fontsize=11); y += 14
    x0, y0 = 72, 300
    for r in range(4): p.draw_line((x0, y0 + r * 25), (x0 + 300, y0 + r * 25))
    for c in range(4): p.draw_line((x0 + c * 100, y0), (x0 + c * 100, y0 + 75))
    for r, row in enumerate([["Name", "Qty", "Price"], ["Apple", "3", "1.5"], ["Pear", "10", "2.25"]]):
        for c, v in enumerate(row): p.insert_text((x0 + c * 100 + 5, y0 + r * 25 + 17), v, fontsize=11)
    p2 = d.new_page(); p2.insert_text((72, 100), "Page two heading", fontsize=20, fontname="hebo"); p2.insert_text((72, 130), "Some text on page two.", fontsize=11)
    d.save(path); return pymupdf.open(path)


@pytest.fixture
def doc(tmp_path):
    return rich_pdf(str(tmp_path / "rich.pdf"))


def test_ranges():
    f = C.parse_page_ranges
    assert f("1-3", 5) == [0, 1, 2] and f("1,3,5", 5) == [0, 2, 4] and f("2-", 5) == [1, 2, 3, 4] and f("-2", 5) == [0, 1]
    assert f(" 1 - 2 , 4 ", 5) == [0, 1, 3] and f("1-3,2-4", 5) == [0, 1, 2, 3] and f("5,1", 5) == [0, 4]
    for bad in ("", "0", "9", "3-1", "a"):
        with pytest.raises(ValueError):
            f(bad, 5)


def test_formats_and_planned(tmp_path):
    assert C._image_format("JPEG") == ("JPEG", ".jpg") and C._image_format("tif") == ("TIFF", ".tiff")
    with pytest.raises(ValueError):
        C._image_format("xyz")
    assert [p.name for p in C.planned_image_paths(12, [0, 1, 11], tmp_path, "page", "png")] == ["page_001.png", "page_002.png", "page_012.png"]
    assert len(C.planned_image_paths(3, None, tmp_path, "x", "jpg")) == 3


def test_export_images(doc, tmp_path):
    from PIL import Image
    out = C.export_images(doc, tmp_path / "e")
    assert [p.name for p in out] == ["page_001.png", "page_002.png"] and Image.open(out[0]).size == (1240, 1755)
    o2 = C.export_images(doc, tmp_path / "e2", fmt="jpg", dpi=72, pages=[1], prefix="img", grayscale=True)
    assert [p.name for p in o2] == ["img_002.jpg"] and Image.open(o2[0]).size == (595, 842) and Image.open(o2[0]).mode == "L"
    calls = []
    C.export_images(doc, tmp_path / "e3", dpi=50, progress_cb=lambda *a: calls.append(a))
    assert calls == [(1, 2, "1 / 2"), (2, 2, "2 / 2")]
    with pytest.raises(ValueError, match="too large"):
        C.export_images(doc, tmp_path / "e4", dpi=20000)
    with pytest.raises(IndexError):
        C.export_images(doc, tmp_path / "e5", pages=[7])
    for fmt in ("webp", "tiff", "bmp"):
        assert C.export_images(doc, tmp_path / fmt, fmt=fmt, dpi=40, pages=[0])[0].exists()


def test_export_cancel(doc, tmp_path, monkeypatch):
    class OcrCancelled(Exception): pass
    for k in ("pdf_tsopy", "pdf_tsopy.operations", "pdf_tsopy.operations.ocr"):
        monkeypatch.setitem(sys.modules, k, types.ModuleType(k))
    sys.modules["pdf_tsopy.operations.ocr"].OcrCancelled = OcrCancelled
    with pytest.raises(OcrCancelled):
        C.export_images(doc, tmp_path / "c", dpi=40, cancel_cb=lambda: True)


def test_to_images(doc, tmp_path):
    assert [p.name for p in C.to_images(doc, tmp_path / "ti", zoom=1.0)] == ["page_1.png", "page_2.png"]


def test_image_to_pdf(tmp_path):
    from PIL import Image
    Image.new("RGB", (200, 100), (255, 0, 0)).save(tmp_path / "a.png"); Image.new("RGBA", (100, 300), (0, 255, 0, 128)).save(tmp_path / "b.png")
    r = C.image_to_pdf([tmp_path / "a.png", tmp_path / "b.png"], tmp_path / "o.pdf")
    d = pymupdf.open(r); assert [tuple(p.rect)[2:] for p in d] == [(595, 842)] * 2
    b0 = d[0].get_image_info()[0]["bbox"]; b1 = d[1].get_image_info()[0]["bbox"]
    assert abs(b0[1] - 272.2) < 1 and abs(b0[3] - 569.8) < 1 and abs(b1[0] - 157.2) < 1 and abs(b1[2] - 437.8) < 1
    with pytest.raises(ValueError):
        C.image_to_pdf([], tmp_path / "x.pdf")


def test_markdown(doc, tmp_path):
    txt = Path(C.to_markdown(doc, tmp_path / "r.md")).read_text(encoding="utf-8")
    assert "# **Main Title**" in txt and "## **Subtitle here**" in txt and "# **Page two heading**" in txt
    assert "This is a normal paragraph of body text that goes on.\nIt continues on a second line" in txt
    assert "| Name | Qty | Price |\n| --- | --- | --- |\n| Apple | 3 | 1.5 |\n| Pear | 10 | 2.25 |" in txt
    assert "\n---\n" in txt and txt.count("Apple") == 1 and not txt.rstrip().endswith("---")


def test_excel(doc, tmp_path):
    import openpyxl
    wb = openpyxl.load_workbook(C.to_excel(doc, tmp_path / "r.xlsx"))
    assert wb.sheetnames == ["Page 1", "Page 2"]
    rows = [[c.value for c in r] for r in wb["Page 1"].iter_rows()]
    assert rows[-3:] == [["Name", "Qty", "Price"], ["Apple", 3, 1.5], ["Pear", 10, 2.25]]
    assert rows[0][0] == "Main Title" and wb["Page 2"]["A1"].value == "Page two heading"
    wb = openpyxl.load_workbook(C.to_excel(doc, tmp_path / "o.xlsx", ocr_tables={1: [["x", "y"], ["1.240,50 €", "=A1"]]}))
    assert [[c.value for c in r] for r in wb["Page 2"].iter_rows()] == [["x", "y"], [1240.5, "=A1"]]
    assert wb["Page 2"]["B2"].data_type == "s"


def test_powerpoint(doc, tmp_path):
    import pptx
    pr = pptx.Presentation(C.to_powerpoint(doc, tmp_path / "r.pptx"))
    assert (pr.slide_width, pr.slide_height) == (7556500, 10693400) and len(pr.slides) == 2
    for s in pr.slides:
        assert len(s.shapes) == 1 and s.shapes[0].shape_type == 13 and s.shapes[0].width == 7556500


def test_word_and_ocr_helpers(doc, tmp_path):
    docx = pytest.importorskip("docx"); pytest.importorskip("pdf2docx")
    out = C.to_word(doc, Path(doc.name), tmp_path / "r.docx")
    texts = " ".join(p.text for p in docx.Document(out).paragraphs)
    assert "Main Title" in texts and "Some text on page two." in texts
    assert doc.page_count == 2
    assert C._has_ocr_text(doc[0]) is False and C._reveal_ocr_text(doc) == 0
    d2 = pymupdf.open(); p = d2.new_page(); p.insert_text((72, 100), "hidden words", render_mode=3)
    assert C._has_ocr_text(p) is True
    assert C._reveal_ocr_text(d2) == 1 and C._has_ocr_text(d2[0]) is False and "hidden words" in d2[0].get_text()
    assert len([w for w in d2[0].get_text("words")]) == 2


def test_office_helpers(tmp_path):
    assert C.detect_office_engine() in (None, "word", "libreoffice")
    with pytest.raises(FileNotFoundError):
        C.office_to_pdf(tmp_path / "nofile.docx", tmp_path / "x.pdf")
