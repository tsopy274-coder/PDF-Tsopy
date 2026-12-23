# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Αποδοχή για operations/ocr.py με ψεύτικη μηχανή OCR (τα πραγματικά μοντέλα δεν χρειάζονται)."""
import importlib.util, sys, types
from pathlib import Path
import pymupdf, pytest

ROOT = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


@pytest.fixture
def O(monkeypatch):
    st = {"dpi": 300, "excel": []}
    S = types.ModuleType("pdf_tsopy.settings"); S.ocr_dpi = lambda: st["dpi"]
    C = types.ModuleType("pdf_tsopy.operations.convert"); C.to_excel = lambda doc, out, **kw: st["excel"].append((doc, out, kw))
    pk = types.ModuleType("pdf_tsopy"); pk.settings = S
    ops = types.ModuleType("pdf_tsopy.operations"); ops.convert = C
    for n, m in (("pdf_tsopy", pk), ("pdf_tsopy.settings", S), ("pdf_tsopy.operations", ops), ("pdf_tsopy.operations.convert", C)):
        monkeypatch.setitem(sys.modules, n, m)
    sp = importlib.util.spec_from_file_location("ocr_ops_under_test", ROOT / "operations/ocr.py")
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.st = st
    return m


class Out:
    def __init__(self, items):
        self.boxes = [b for b, _t, _s in items]; self.txts = [t for _b, t, _s in items]; self.scores = [s for _b, _t, s in items]


def box(x0, y0, x1, y1): return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def scanned_doc(pages=2, text_pages=()):
    d = pymupdf.open()
    src = pymupdf.open(); sp = src.new_page(); sp.draw_rect(pymupdf.Rect(50, 50, 300, 120), fill=(0.8, 0.8, 0.8))
    pix = sp.get_pixmap(alpha=False)
    for i in range(pages):
        p = d.new_page()
        if i in text_pages: p.insert_text((72, 100), f"Text page {i}")
        else: p.insert_image(p.rect, pixmap=pix)
    return d


def test_scanned_detection(O):
    d = scanned_doc(3, text_pages=(1,)); assert [O._is_scanned_page(p) for p in d] == [True, False, True]
    assert O._is_scanned_page(pymupdf.open().new_page()) is False


def test_models_errors(O, monkeypatch, tmp_path):
    monkeypatch.setattr(O, "_models_dir", lambda: tmp_path)
    with pytest.raises(O.OcrModelsMissingError) as e: O._check_models()
    assert "PP-OCRv6_det_medium.onnx" in str(e.value) and str(tmp_path) in str(e.value)
    for f in O._MODEL_FILES: (tmp_path / f).write_bytes(b"x")
    O._check_models()
    monkeypatch.setattr("importlib.util.find_spec", lambda n: None)
    monkeypatch.undo() if False else None


def test_models_dir_when_package_missing(O, monkeypatch):
    import importlib.util as iu
    monkeypatch.setattr(iu, "find_spec", lambda n: None)
    with pytest.raises(O.OcrModelsMissingError): O._models_dir.__wrapped__() if hasattr(O._models_dir, "__wrapped__") else O._models_dir()


def test_cancel_and_exceptions(O):
    O._check_cancel(None); O._check_cancel(lambda: False)
    with pytest.raises(O.OcrCancelled): O._check_cancel(lambda: True)
    assert issubclass(O.OcrModelsMissingError, RuntimeError) and issubclass(O.OcrCancelled, Exception)


def test_currency_repairs(O):
    assert O._repair_currency_in_text("1 284,60 · TTC") == "1 284,60 € TTC"
    assert O._repair_currency_in_text("Total 15,00 •") == "Total 15,00 €"
    assert O._repair_currency_in_text("pas de montant") == "pas de montant"
    assert O._repair_currency_in_cell("420,00.") == "420,00 €" and O._repair_currency_in_cell("420,00 ·") == "420,00 €"
    assert O._repair_currency_in_cell("  abc  ") == "abc"
    t = [["a", "10,00 €"], ["b", "20,00"], ["c", "x"]]; O._restore_currency_by_column(t)
    assert t == [["a", "10,00 €"], ["b", "20,00 €"], ["c", "x"]]
    t2 = [["1,00", "2,00"]]; O._restore_currency_by_column(t2); assert t2 == [["1,00", "2,00"]]
    O._restore_currency_by_column([])


def test_cluster_slot(O):
    assert O._cluster([1, 2, 30, 31, 100], 5) == [1.5, 30.5, 100] and O._cluster([], 5) == []
    e = [0, 10, 20]
    assert O._slot(-1, e) is None and O._slot(0, e) == 0 and O._slot(9.9, e) == 0 and O._slot(10, e) == 1 and O._slot(20, e) is None


def test_geometry_helpers(O):
    it = {"bbox": box(10, 20, 30, 60), "text": "x"}
    assert O._box_center_and_height(it) == (20, 40, 40)
    r = O._bbox_to_pdf_rect(box(144, 72, 288, 144), 2.0); assert (r.x0, r.y0, r.x1, r.y1) == (72, 36, 144, 72)


def test_grouping_and_lines(O):
    items = [{"bbox": box(100, 10, 140, 30), "text": "B"}, {"bbox": box(10, 12, 50, 32), "text": "A"}, {"bbox": box(10, 100, 50, 120), "text": "C"}]
    g = O._group_lines(items); assert [[i["text"] for i in x] for x in g] == [["B", "A"], ["C"]]
    assert O._line_text(g[0]) == "A B"
    assert O._rows_from_boxes(items) == [["A", "B"], ["C"]]
    assert O._rows_from_boxes([{"bbox": box(0, 0, 10, 10), "text": "420,00."}]) == [["420,00 €"]]


def test_table_rows_with_grid(O):
    xs, ys = [0, 100, 200], [50, 100, 150]
    items = [{"bbox": box(10, 55, 60, 90), "text": "Nom"}, {"bbox": box(110, 55, 160, 90), "text": "Prix"},
             {"bbox": box(10, 105, 60, 140), "text": "Pomme"}, {"bbox": box(110, 105, 160, 140), "text": "1,50 €"},
             {"bbox": box(10, 10, 80, 30), "text": "Titre"}, {"bbox": box(10, 170, 80, 190), "text": "Bas"}]
    assert O.table_rows_from_items(items, xs, ys) == [["Titre"], ["Nom", "Prix"], ["Pomme", "1,50 €"], ["Bas"]]
    assert O.table_rows_from_items(items[:2], [], []) == [["Nom", "Prix"]]
    items2 = [{"bbox": box(10, 55, 60, 90), "text": "A"}, {"bbox": box(12, 95, 60, 99), "text": "B"}]   # δύο κείμενα στο ίδιο κελί
    assert O.table_rows_from_items([{"bbox": box(10, 55, 60, 70), "text": "x"}, {"bbox": box(10, 75, 60, 90), "text": "y"}], xs, ys)[0] == ["x y", ""]


def test_detect_grid_real_image(O):
    import numpy as np
    from PIL import Image
    a = np.full((600, 800, 3), 255, np.uint8)
    for y in (100, 250, 400): a[y:y + 3, 100:700] = 0
    for x in (100, 400, 700): a[100:403, x:x + 3] = 0
    xs, ys = O._detect_grid(Image.fromarray(a))
    assert len(xs) == 3 and len(ys) == 3 and all(abs(v - e) < 6 for v, e in zip(xs, (101, 401, 701))) and all(abs(v - e) < 6 for v, e in zip(ys, (101, 251, 401)))
    assert O._detect_grid(Image.fromarray(np.full((300, 300, 3), 255, np.uint8))) == ([], [])


def test_ocr_image_and_page_to_pil(O):
    eng = lambda arr: Out([(box(1, 2, 3, 4), "12,00 ·", 0.9)])
    r = O._ocr_image(eng, __import__("PIL.Image", fromlist=["Image"]).new("RGB", (4, 4)))
    assert r == [{"text": "12,00 €", "score": 0.9, "bbox": [[1.0, 2.0], [3.0, 2.0], [3.0, 4.0], [1.0, 4.0]]}]
    class N: boxes = None; txts = None; scores = None
    assert O._ocr_image(lambda a: None, __import__("PIL.Image", fromlist=["Image"]).new("RGB", (4, 4))) == []
    assert O._ocr_image(lambda a: N(), __import__("PIL.Image", fromlist=["Image"]).new("RGB", (4, 4))) == []
    d = scanned_doc(1); O.st["dpi"] = 144; img = O._page_to_pil(d[0]); assert abs(img.width - d[0].rect.width * 2) <= 1
    assert O._ocr_zoom() == 2.0


@pytest.mark.parametrize("dpi", [300, 600])
def test_apply_ocr_text_position_matches_dpi(O, monkeypatch, dpi):
    O.st["dpi"] = dpi; z = dpi / 72.0
    monkeypatch.setattr(O, "_get_ocr_engine", lambda: (lambda a: Out([(box(100 * z, 200 * z, 300 * z, 230 * z), "Hello", 0.9)])))
    d = scanned_doc(2, text_pages=(1,)); prog = []
    n = O.apply_ocr_to_pdf(d, lambda *a: prog.append(a))
    assert n == 1 and prog[0][:2] == (0, 2) and prog[-1][:2] == (2, 2) and "1 page" in prog[-1][2] and any("moteur" in p[2] for p in prog)
    w = d[0].get_text("words"); assert [x[4] for x in w] == ["Hello"]
    x0, y0, x1, y1 = w[0][:4]
    assert abs(x0 - 100) < 3 and 195 < y0 < 235 and y1 < 240                      # η θέση ταιριάζει στο ΣΩΣΤΟ DPI
    assert d[1].get_text().startswith("Text page")


def test_apply_ocr_cancel_leaves_document_untouched(O, monkeypatch):
    monkeypatch.setattr(O, "_get_ocr_engine", lambda: (lambda a: Out([(box(1, 1, 50, 20), "X", 0.9)])))
    d = scanned_doc(3); snap = lambda: [(pg.get_text(), pg.get_fonts(), pg.get_contents()) for pg in d]; before = snap(); calls = {"n": 0}
    def cancel(): calls["n"] += 1; return calls["n"] >= 4
    with pytest.raises(O.OcrCancelled): O.apply_ocr_to_pdf(d, None, cancel)
    assert snap() == before


def test_apply_ocr_no_scanned_pages_loads_no_engine(O, monkeypatch):
    monkeypatch.setattr(O, "_get_ocr_engine", lambda: (_ for _ in ()).throw(AssertionError("engine")))
    assert O.apply_ocr_to_pdf(scanned_doc(1, text_pages=(0,))) == 0


def test_markdown(O, monkeypatch, tmp_path):
    items = [(box(100, 300, 200, 320), "second", 0.9), (box(10, 10, 80, 30), "first", 0.9)]
    monkeypatch.setattr(O, "_get_ocr_engine", lambda: (lambda a: Out(items)))
    d = scanned_doc(3, text_pages=(1,)); out = tmp_path / "o.md"
    r = O.ocr_to_markdown(d, out); assert r == out
    assert out.read_text(encoding="utf-8").split("\n") == ["first", "second", "", "---", "", "Text page 1", "", "---", "", "first", "second"]
    monkeypatch.setattr(O, "_get_ocr_engine", lambda: (lambda a: None))
    d2 = scanned_doc(1); o2 = tmp_path / "e.md"; O.ocr_to_markdown(d2, o2); assert o2.read_text(encoding="utf-8") == "*(page image — aucun texte reconnu)*"
    e = pymupdf.open(); e.new_page(); o3 = tmp_path / "v.md"; O.ocr_to_markdown(e, o3); assert o3.read_text(encoding="utf-8") == "*(page vide)*"
    out4 = tmp_path / "c.md"
    with pytest.raises(O.OcrCancelled): O.ocr_to_markdown(d, out4, None, lambda: True)
    assert not out4.exists()


def test_excel(O, monkeypatch, tmp_path):
    monkeypatch.setattr(O, "_get_ocr_engine", lambda: (lambda a: Out([(box(10, 10, 80, 30), "Cell", 0.9)])))
    monkeypatch.setattr(O, "_detect_grid", lambda img: ([], []))
    d = scanned_doc(2, text_pages=(1,)); out = tmp_path / "t.xlsx"; msgs = []
    assert O.ocr_to_excel(d, out, lambda *a: msgs.append(a)) == out
    doc, o, kw = O.st["excel"][0]; assert doc is d and o == out and kw == {"ocr_tables": {0: [["Cell"]]}} and msgs[-1][2] == "Export Excel terminé."
    with pytest.raises(O.OcrCancelled): O.ocr_to_excel(d, out, None, lambda: True)
    assert len(O.st["excel"]) == 1


def test_fontfile(O, monkeypatch, tmp_path):
    f = tmp_path / "Fonts"; f.mkdir(); (f / "tahoma.ttf").write_bytes(b"x")
    monkeypatch.setenv("WINDIR", str(tmp_path)); monkeypatch.delattr(sys, "_MEIPASS", raising=False)
    real = O.__dict__["os"] if "os" in O.__dict__ else None
    assert O._ocr_fontfile() == str(f / "tahoma.ttf")


def test_selftest_writes_report(O, monkeypatch, tmp_path):
    import socket
    sc, sce, sga = socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo
    try:
        monkeypatch.setattr(O, "_models_dir", lambda: tmp_path)
        z = O._OCR_ZOOM
        monkeypatch.setattr(O, "apply_ocr_to_pdf", lambda doc, *a, **k: (doc[0].insert_text((10, 30), "Société Équilibre déjà", fontsize=10), 1)[1])
        rep = tmp_path / "r.txt"; assert O.selftest(str(rep)) == 0
        t = rep.read_text(encoding="utf-8"); assert t.rstrip().endswith("OK") and "pages=1" in t and "models_dir=" in t
        with pytest.raises(RuntimeError): socket.getaddrinfo("example.com", 80)                 # το δίκτυο απαγορεύτηκε
        monkeypatch.setattr(O, "apply_ocr_to_pdf", lambda doc, *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
        assert O.selftest(str(rep)) == 1 and "ERREUR: RuntimeError: boom" in rep.read_text(encoding="utf-8") and rep.read_text(encoding="utf-8").rstrip().endswith("ECHEC")
    finally:
        socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo = sc, sce, sga
