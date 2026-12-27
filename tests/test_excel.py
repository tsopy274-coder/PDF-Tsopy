# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
from pathlib import Path

import pymupdf
import pytest

openpyxl = pytest.importorskip("openpyxl"); pytest.importorskip("pdfplumber")
from pdf_tsopy.operations import convert as C
from pdf_tsopy.operations.excel_layout import decimal_mark, to_number

FONT = {"fontname": "fa", "fontfile": str(Path(__file__).resolve().parents[1] / "fonts" / "LiberationSans-Regular.ttf")}


def rows(d, tmp_path, i=0):
    ws = openpyxl.load_workbook(C.to_excel(d, tmp_path / "x.xlsx")).worksheets[i]
    return [r for r in ([c.value for c in r] for r in ws.iter_rows()) if any(v is not None for v in r)], ws


def put(p, data, size=10):
    for x, y, t in data:
        p.insert_text((x, y), t, fontsize=size, **FONT)


def invoice(rotation=0):
    d = pymupdf.open(); p = d.new_page()
    put(p, [(50, 60, "Τιμολόγιο παροχής υπηρεσιών"), (50, 90, "Αριθμός:"), (160, 90, "Α-0001"), (50, 108, "ΑΦΜ:"), (160, 108, "012345678")])
    for i, r in enumerate((("Περιγραφή", "Ποσότητα", "Τιμή", "Σύνολο"), ("Σχεδιασμός", "1", "1.300,00 €", "1.300,00 €"),
                           ("Φιλοξενία ιστοσελίδας", "2", "60,50 €", "121,00 €"))):
        put(p, [(x, 150 + 20 * i, t) for x, t in zip((50, 300, 380, 460), r)])
        p.draw_line((50, 155 + 20 * i), (540, 155 + 20 * i))
    put(p, [(375, 230, "Καθαρή αξία:"), (465, 230, "1.421,00 €")])
    if rotation:
        p.set_rotation(rotation)
    return d


@pytest.mark.parametrize("rotation", [0, 90])
def test_table_without_vertical_lines(tmp_path, rotation):
    got, ws = rows(invoice(rotation), tmp_path)
    if rotation:                                 # η σελίδα φαίνεται γυρισμένη: το κείμενο δεν χάνεται
        assert "Σχεδιασμός" in str(got)
        return
    assert got == [["Τιμολόγιο παροχής υπηρεσιών", None, None, None], ["Αριθμός:", "Α-0001", None, None], ["ΑΦΜ:", "012345678", None, None],
                   ["Περιγραφή", "Ποσότητα", "Τιμή", "Σύνολο"], ["Σχεδιασμός", 1, 1300, 1300], ["Φιλοξενία ιστοσελίδας", 2, 60.5, 121],
                   [None, None, "Καθαρή αξία:", 1421]]
    assert any(c.value == 1300 and "€" in c.number_format for c in ws["C"])


def test_framed_table_and_text_around_it(tmp_path):
    d = pymupdf.open(); p = d.new_page()
    put(p, [(50, 50, "Πριν τον πίνακα")])
    for k in range(4):
        p.draw_line((50, 80 + 30 * k), (350, 80 + 30 * k)); p.draw_line((50 + 100 * k, 80), (50 + 100 * k, 170))
    put(p, [(55 + 100 * c, 95 + 30 * r, f"κ{r}{c}") for r in range(3) for c in range(3)] + [(55, 106, "β γραμμή"), (50, 200, "Μετά τον πίνακα")])
    got, _ = rows(d, tmp_path)
    assert got == [["Πριν τον πίνακα", None, None], ["κ00\nβ γραμμή", "κ01", "κ02"], ["κ10", "κ11", "κ12"], ["κ20", "κ21", "κ22"], ["Μετά τον πίνακα", None, None]]


@pytest.mark.parametrize("text,mark,value", [
    ("300.00 €", ".", 300.0), ("1.240,00 €", ",", 1240.0), ("1,240.50", ".", 1240.5), ("-5,25", ",", -5.25), ("24%", None, .24), ("€ 12,5", ",", 12.5),
    ("1.240", ",", 1240), ("1.240", ".", 1.24), ("1.240", None, None), ("1.240 €", None, 1240), ("1.234.567", None, 1234567), ("0,125", None, .125),
    ("012345678", None, None), ("6901234567", None, None), ("01/01/2026", None, None), ("1.2.3", None, None), ("210 0000000", None, None), ("12-5", None, None), ("5.", None, None)])
def test_numbers(text, mark, value):
    got = to_number(text, mark)
    assert (got and got[0]) == value


def test_decimal_mark():
    assert decimal_mark(["1.240,00 €", "5"]) == "," and decimal_mark(["300.00 €"]) == "." and decimal_mark(["1.240"]) is None


def test_formula_text_stays_text(tmp_path):
    d = pymupdf.open(); put(d.new_page(), [(50, 50, "=1+1")])
    got, ws = rows(d, tmp_path)
    assert got == [["=1+1"]] and ws["A1"].data_type == "s"


def test_scanned_pages_say_so(tmp_path):
    d = pymupdf.open(); d.new_page()
    with pytest.raises(C.NoTextError, match="OCR"):
        C.to_excel(d, tmp_path / "x.xlsx")
    assert not (tmp_path / "x.xlsx").exists()


def test_forbidden_characters_are_removed():
    from pdf_tsopy.operations.excel_layout import clean
    assert clean("α\x00β\x0bγ\ud800δ\uffff\nε") == "αβγδ\nε"
