# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pymupdf
import pytest
from PyQt6 import QtWidgets

from pdf_tsopy.operations import font_match as fm
from pdf_tsopy.operations.edit_text import list_text_blocks, replace_block_text

FONTS = Path(__file__).resolve().parents[1] / "fonts"
SERIF = {"fontname": "fs", "fontfile": str(FONTS / "LiberationSerif-Regular.ttf")}
SANS = {"fontname": "fa", "fontfile": str(FONTS / "LiberationSans-Regular.ttf")}
_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
TEXT = ("Η παράδοση θα γίνει την Δευτέρα στις δέκα το πρωί στο γραφείο μας. Παρακαλούμε να έχετε "
        "μαζί σας την ταυτότητα και το παραστατικό της παραγγελίας. Αν δεν μπορείτε να έρθετε, "
        "τηλεφωνήστε στο κατάστημα μία ημέρα νωρίτερα. Ευχαριστούμε πολύ για τη συνεργασία.")


@pytest.fixture(autouse=True)
def only_bundled(monkeypatch):
    monkeypatch.setattr(fm, "_font_dirs", lambda: [FONTS])
    monkeypatch.setattr(fm, "_catalog", None)


def paragraph(align=0, rotation=0):
    d = pymupdf.open(); p = d.new_page()
    p.insert_textbox((72, 100, 372, 260), TEXT, fontsize=12, align=align, **SERIF)
    p.insert_text((72, 80), "Τίτλος από πάνω", fontsize=12, **SANS)
    if rotation:
        p.set_rotation(rotation)
    return d


def words(d):
    return " ".join(" ".join(b["text"] for b in list_text_blocks(d, 0)).split())


def lines(d, i=0):
    return [(ln["text"], round(ln["origin"][1], 1), round(ln["x0"], 1)) for b in list_text_blocks(d, 0) for ln in b["lines"]]


def block(d, needle):
    return next(b for b in list_text_blocks(d, 0) if needle in b["text"])


@pytest.mark.parametrize("align", [0, 3])
@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_same_length_word_keeps_every_line(align, rotation):
    d = paragraph(align, rotation); before = lines(d); b = block(d, "παράδοση")
    replace_block_text(d, 0, b, b["text"].replace("Δευτέρα", "Τετάρτη"))
    after = lines(d)
    assert [x[1:] for x in after] == [x[1:] for x in before]
    assert [x[0] for x in after] == [x[0].replace("Δευτέρα", "Τετάρτη") for x in before]


def test_no_text_is_lost_and_longer_text_flows():
    d = paragraph(); b = block(d, "παράδοση"); right = max(ln["x1"] for ln in b["lines"])
    new = "αμέσως μετά τις μεγάλες γιορτές του Δεκεμβρίου"
    replace_block_text(d, 0, b, b["text"].replace("Δευτέρα", new))
    assert " ".join(TEXT.replace("Δευτέρα", new).split()) in words(d)
    assert max(ln["x1"] for ln in block(d, "παράδοση")["lines"]) <= right + 5
    ys = sorted({x[1] for x in lines(d)})
    assert min(b - a for a, b in zip(ys, ys[1:])) > 10


def test_only_tail_of_changed_line_is_rewritten():
    d = paragraph(); b = block(d, "παράδοση")
    replace_block_text(d, 0, b, b["text"].replace("δέκα", "εννέα"))
    first = d[0].get_text("dict")["blocks"]
    span = next(s for x in first for ln in x["lines"] for s in ln["spans"] if "παράδοση" in s["text"])
    assert "εννέα" not in span["text"] and "Serif" in span["font"]


def test_long_single_line_is_not_lost():
    d = pymupdf.open(); p = d.new_page()
    p.insert_text((72, 100), "Σύνολο", fontsize=11, **SANS); p.insert_text((160, 100), "150,00", fontsize=11, **SANS)
    b = block(d, "Σύνολο")
    replace_block_text(d, 0, b, b["text"].replace("Σύνολο", "Γενικό σύνολο όλων"))
    assert "Γενικό σύνολο όλων" in words(d) and "150,00" in words(d)


def test_background_link_and_neighbours_stay():
    d = pymupdf.open(); p = d.new_page()
    p.draw_rect((60, 80, 400, 130), fill=(1, .9, .3), color=None)
    p.insert_text((72, 100), "Κόκκινη γραμμή", fontsize=12, color=(1, 0, 0), **SANS)
    p.insert_text((72, 110), "Η πολύ κοντινή", fontsize=12, **SANS)
    p.insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(72, 88, 200, 103), "uri": "https://pdf-tsopy.gr"})
    d = pymupdf.open("pdf", d.tobytes()); assert d[0].get_links()
    b = block(d, "Κόκκινη")
    replace_block_text(d, 0, b, b["text"].replace("Κόκκινη", "Μεγάλη"))
    assert "Η πολύ κοντινή" in words(d) and "Μεγάλη γραμμή" in words(d) and "Κόκκινη" not in words(d)
    assert d[0].get_links()[0]["uri"] == "https://pdf-tsopy.gr"
    pix = d[0].get_pixmap()
    assert pix.pixel(300, 98) == pix.pixel(390, 85) != (255, 255, 255)
    assert block(d, "Μεγάλη")["lines"][0]["styles"][0].color == 0xFF0000


def test_size_and_deleted_line():
    d = paragraph(); b = block(d, "παράδοση"); n = len(b["lines"])
    replace_block_text(d, 0, b, "\n".join(b["text"].split("\n")[:-1]))
    b = block(d, "παράδοση"); assert len(b["lines"]) == n - 1
    replace_block_text(d, 0, b, b["text"], fontsize=9)
    assert block(d, "παράδοση")["fontsize"] == 9.0


def test_vertical_text():
    d = pymupdf.open(); p = d.new_page()
    p.insert_text((200, 400), "Κάθετο κείμενο", fontsize=14, rotate=90, **SANS)
    b = block(d, "Κάθετο"); o = b["lines"][0]
    replace_block_text(d, 0, b, "Κάθετο σημείωμα")
    m = block(d, "σημείωμα")["lines"]
    assert all(pytest.approx(o["dir"]) == x["dir"] and abs(x["origin"][0] - 200) < 1 for x in m) and "Κάθετο σημείωμα" in words(d)


def test_hidden_ocr_text_covers_the_scan():
    d = pymupdf.open(); p = d.new_page()
    img = pymupdf.Pixmap(pymupdf.csRGB, (0, 0, 300, 100), False); img.set_rect(img.irect, (120, 120, 120))
    p.insert_image((60, 60, 360, 160), pixmap=img)
    p.insert_text((72, 100), "Παλιό γράμμα", fontsize=12, render_mode=3, **SANS)
    b = block(d, "Παλιό"); replace_block_text(d, 0, b, "Νέο γράμμα")
    assert "Νέο γράμμα" in words(d) and d[0].get_pixmap().pixel(100, 102) == (255, 255, 255)


def test_dialog_applies_and_keeps_half_sizes(monkeypatch):
    from pdf_tsopy.ui import edit_text_dialog as m
    monkeypatch.setattr(m.QMessageBox, "information", lambda *a, **k: None)
    d = pymupdf.open(); d.new_page().insert_text((72, 100), "Μισό μέγεθος", fontsize=10.5, **SANS)
    dlg = m.EditTextDialog(d, lang="el"); dlg._on_pick(dlg.list_blocks.item(0))
    assert dlg.spin_font.value() == 10.5
    dlg.txt_new.setPlainText("Μισό κομμάτι"); dlg._on_apply()
    assert dlg.get_result() and "Μισό κομμάτι" in words(d) and block(d, "Μισό")["fontsize"] == 10.5


def test_correcting_twice_finds_the_same_paragraph():
    d = paragraph(); before = lines(d)
    for a, b in (("Δευτέρα", "Τετάρτη"), ("Τετάρτη", "Παρασκευή"), ("ταυτότητα", "κάρτα"), ("Παρασκευή", "Δευτέρα"), ("κάρτα", "ταυτότητα")):
        x = block(d, "παράδοση"); assert a in x["text"]
        replace_block_text(d, 0, x, x["text"].replace(a, b))
    after = lines(d)
    assert [x[1:] for x in after] == [x[1:] for x in before] and [x[0] for x in after] == [x[0] for x in before]


def test_same_font_as_the_document():
    d = paragraph(); d = pymupdf.open("pdf", d.tobytes()); b = block(d, "παράδοση")
    replace_block_text(d, 0, b, b["text"].replace("Δευτέρα", "Τετάρτη"))
    assert {s["font"] for x in d[0].get_text("dict")["blocks"] for ln in x["lines"] for s in ln["spans"]
            if "Τετάρτη" in s["text"]} == {"LiberationSerif"}


def test_wrong_serif_flag_is_ignored(monkeypatch):
    from pdf_tsopy.operations import edit_text as m
    d = pymupdf.open(); d.new_page().insert_text((72, 100), "Βάψιμο τοίχων και οροφής", fontsize=12, **SANS)
    ln = list_text_blocks(d, 0)[0]["lines"][0]
    st = m.Style("Nimbus-Regular", 4, 12.0, 0, 0.0)
    f = m._Fonts(None, [dict(ln, styles=[st] * len(ln["styles"]))])
    assert "LiberationSans" in f.get(st, "ταβανιού")[1]["fontfile"]
