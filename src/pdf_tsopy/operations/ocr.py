# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Τοπικό OCR (RapidOCR/ONNX) για σελίδες PDF που είναι εικόνες.

Τρεις χρήσεις: αναζητήσιμο PDF με αόρατο κείμενο, εξαγωγή Markdown και
εξαγωγή πινάκων σε Excel. Λειτουργεί πάντα εκτός σύνδεσης.
"""

import re
from pathlib import Path
from typing import Callable

import pymupdf


# --- Εξαιρέσεις και ακύρωση -------------------------------------------------

class OcrModelsMissingError(RuntimeError):
    """Λείπουν τα ενσωματωμένα μοντέλα OCR."""


class OcrCancelled(Exception):
    """Ο χρήστης ακύρωσε τη διαδικασία."""


def _check_cancel(cancel_cb) -> None:
    """Σηκώνει OcrCancelled αν το cancel_cb υπάρχει και επιστρέφει αληθές."""
    if cancel_cb is not None and cancel_cb():
        raise OcrCancelled()


# --- Σταθερές -----------------------------------------------------------------

# Χρησιμοποιούνται μόνο από το selftest για την εικόνα δοκιμής.
_OCR_DPI = 600
_OCR_ZOOM = _OCR_DPI / 72.0

_MODEL_FILES = (
    "PP-OCRv6_det_medium.onnx",
    "el_PP-OCRv5_rec_mobile.onnx",
    "ppocrv5_el_dict.txt",
    "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
)

# Το \u00a0 είναι το μη-διασπώμενο κενό.
_AMOUNT_CELL = re.compile(r"^(-?\d[\d\s\u00a0.]*,\d{2})\s*[·•.]$")
_AMOUNT_IN_TEXT = re.compile(r"(?<=\d,\d\d)\s*[·•](?=\s|$)")
_BARE_AMOUNT = re.compile(r"^-?\d[\d\s\u00a0]*,\d{2}$")
_EURO_AMOUNT = re.compile(r"^-?\d[\d\s\u00a0]*,\d{2}\s*€$")


# --- Μοντέλα και μηχανή -------------------------------------------------------

def _is_scanned_page(page) -> bool:
    """Σελίδα χωρίς κείμενο αλλά με εικόνες."""
    return not page.get_text().strip() and bool(page.get_images())


def _models_dir() -> Path:
    """Φάκελος μοντέλων μέσα στο πακέτο rapidocr."""
    import importlib.util

    spec = importlib.util.find_spec("rapidocr")
    if spec is None or not spec.submodule_search_locations:
        raise OcrModelsMissingError("Le paquet rapidocr n'est pas installé.")
    return Path(list(spec.submodule_search_locations)[0]) / "models"


def _check_models() -> None:
    """Επιβεβαιώνει ότι υπάρχουν όλα τα μοντέλα (ώστε να μην γίνει λήψη)."""
    d = _models_dir()
    missing = [f for f in _MODEL_FILES if not (d / f).exists()]
    if missing:
        raise OcrModelsMissingError(
            "Modèles OCR embarqués introuvables : " + ", ".join(missing)
            + f" (dossier {d}). Réinstallez PDF-Tsopy."
        )


def _get_ocr_engine():
    """Δημιουργεί τη μηχανή RapidOCR, αφού ελεγχθούν τα τοπικά μοντέλα."""
    _check_models()
    from rapidocr import RapidOCR, ModelType, OCRVersion, LangRec

    return RapidOCR(params={
        "Global.log_level": "error",
        "Det.model_type": ModelType.MEDIUM,
        "Det.ocr_version": OCRVersion.PPOCRV6,
        "Rec.lang_type": LangRec.EL,
        "Rec.model_type": ModelType.MOBILE,
        "Rec.ocr_version": OCRVersion.PPOCRV5,
    })


def _ocr_zoom() -> float:
    """Συντελεστής μεγέθυνσης από το DPI των ρυθμίσεων."""
    import pdf_tsopy.settings as settings

    return settings.ocr_dpi() / 72.0


def _page_to_pil(page, zoom=None):
    """Μετατρέπει τη σελίδα σε εικόνα PIL (RGB) με το δοσμένο ή το τρέχον zoom."""
    from PIL import Image

    if zoom is None:
        zoom = _ocr_zoom()
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def _ocr_image(ocr_engine, pil_image) -> list[dict]:
    """Τρέχει το OCR και επιστρέφει λίστα {text, score, bbox}."""
    import numpy

    out = ocr_engine(numpy.array(pil_image))
    if out is None or out.boxes is None or out.txts is None:
        return []
    return [
        {
            "text": _repair_currency_in_text(text),
            "score": float(score),
            "bbox": [[float(x), float(y)] for x, y in box],
        }
        for box, text, score in zip(out.boxes, out.txts, out.scores)
    ]


def _bbox_to_pdf_rect(bbox_pts, zoom) -> pymupdf.Rect:
    """Μετατρέπει τα 4 σημεία (pixel) σε ορθογώνιο σε μονάδες PDF."""
    xs = [p[0] for p in bbox_pts]
    ys = [p[1] for p in bbox_pts]
    return pymupdf.Rect(min(xs) / zoom, min(ys) / zoom, max(xs) / zoom, max(ys) / zoom)


def _ocr_fontfile() -> str | None:
    """Πρώτη διαθέσιμη γραμματοσειρά Unicode, αλλιώς None."""
    import os
    import sys

    candidates: list[str] = []
    fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    for name in ("arial.ttf", "segoeui.ttf", "tahoma.ttf", "calibri.ttf",
                 "verdana.ttf", "times.ttf"):
        candidates.append(str(fonts / name))
    base = getattr(sys, "_MEIPASS", None)
    if base:
        for name in ("DejaVuSans.ttf", "NotoSans-Regular.ttf"):
            candidates.append(str(Path(base) / name))
            candidates.append(str(Path(base) / "assets" / name))
    candidates += [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/Library/Fonts/Arial.ttf",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


# --- Επιδιορθώσεις νομισματικού συμβόλου --------------------------------------

def _repair_currency_in_text(text: str) -> str:
    """Αντικαθιστά τελεία/«·» μετά από ποσό μέσα σε κείμενο με « €»."""
    return _AMOUNT_IN_TEXT.sub(" €", text)


def _repair_currency_in_cell(text: str) -> str:
    """Αν το κελί είναι ποσό με «·»/«•»/«.» στο τέλος, το κάνει «ποσό €»."""
    s = text.strip()
    m = _AMOUNT_CELL.match(s)
    return f"{m.group(1)} €" if m else s


def _restore_currency_by_column(table: list[list[str]]) -> None:
    """Αν μια στήλη έχει έστω ένα ποσό με €, προσθέτει € στα γυμνά ποσά της."""
    if not table:
        return
    for c in range(len(table[0])):
        if not any(c < len(row) and _EURO_AMOUNT.match(row[c]) for row in table):
            continue
        for row in table:
            if c < len(row) and _BARE_AMOUNT.match(row[c]):
                row[c] = f"{row[c]} €"


# --- Πίνακες: πλέγμα και κελιά -------------------------------------------------

def _cluster(values, tol) -> list[float]:
    """Ομαδοποιεί κοντινές τιμές (διαφορά ≤ tol) και δίνει τους μέσους όρους."""
    groups: list[list[float]] = []
    for v in sorted(values):
        if groups and v - groups[-1][-1] <= tol:
            groups[-1].append(v)
        else:
            groups.append([v])
    return [sum(g) / len(g) for g in groups]


def _detect_grid(pil_image):
    """Εντοπίζει τις γραμμές του πλέγματος· επιστρέφει (xs, ys) σε pixel."""
    import cv2
    import numpy as np

    gray = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2GRAY)
    binary = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 25, 15
    )
    h, w = binary.shape
    h_len = max(w // 25, 40)
    v_len = max(h // 25, 40)
    hmask = cv2.morphologyEx(
        binary, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (h_len, 1))
    )
    vmask = cv2.morphologyEx(
        binary, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, v_len))
    )
    ys: list[float] = []
    for cnt in cv2.findContours(hmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, bw, bh = cv2.boundingRect(cnt)
        if bw >= h_len:
            ys.append(y + bh / 2)
    xs: list[float] = []
    for cnt in cv2.findContours(vmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, bw, bh = cv2.boundingRect(cnt)
        if bh >= v_len:
            xs.append(x + bw / 2)
    xs = _cluster(xs, 12)
    ys = _cluster(ys, 12)
    if len(xs) >= 2 and len(ys) >= 2:
        return xs, ys
    return [], []


def _box_center_and_height(item):
    """Κέντρο (cx, cy) και ύψος του bbox ενός item."""
    xs = [p[0] for p in item["bbox"]]
    ys = [p[1] for p in item["bbox"]]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(ys) - min(ys)


def _slot(value, edges):
    """Δείκτης διαστήματος [edges[i], edges[i+1]) ή None αν είναι εκτός."""
    import bisect

    if value < edges[0] or value >= edges[-1]:
        return None
    return bisect.bisect_right(edges, value) - 1


def _group_lines(items) -> list[list[dict]]:
    """Ομαδοποιεί τα items σε οπτικές γραμμές με βάση το κατακόρυφο κέντρο."""
    info = []
    for it in items:
        cx, cy, h = _box_center_and_height(it)
        info.append((cy, cx, h, it))
    info.sort(key=lambda t: t[0])
    groups: list[list[dict]] = []
    last_cy = last_h = None
    for cy, cx, h, it in info:
        if last_cy is None or abs(cy - last_cy) > max(last_h, h) * 0.6:
            groups.append([it])
        else:
            groups[-1].append(it)
        last_cy, last_h = cy, h
    return groups


def _line_text(group) -> str:
    """Κείμενο γραμμής: τα στοιχεία από αριστερά προς τα δεξιά."""
    ordered = sorted(group, key=lambda it: _box_center_and_height(it)[0])
    return " ".join(it["text"] for it in ordered)


def _rows_from_boxes(items) -> list[list[str]]:
    """Γραμμές χωρίς πλέγμα: κάθε κείμενο μένει χωριστό κελί."""
    boxes = []
    for it in items:
        cx, cy, h = _box_center_and_height(it)
        boxes.append((cy, cx, h, it["text"]))
    boxes.sort(key=lambda t: t[0])
    rows: list[list[tuple[float, str]]] = []
    last_cy = last_h = None
    for cy, cx, h, text in boxes:
        if last_cy is None or abs(cy - last_cy) > max(last_h, h) * 0.6:
            rows.append([(cx, text)])
        else:
            rows[-1].append((cx, text))
        last_cy, last_h = cy, h
    return [
        [_repair_currency_in_cell(t) for _, t in sorted(r, key=lambda p: p[0])]
        for r in rows
    ]


def table_rows_from_items(items, xs, ys) -> list[list[str]]:
    """Τοποθετεί τα αποτελέσματα OCR στα κελιά του πλέγματος (xs, ys)."""
    if not xs or not ys:
        return _rows_from_boxes(items)
    n_rows = len(ys) - 1
    n_cols = len(xs) - 1
    cells: dict[tuple[int, int], list[tuple[float, float, str]]] = {}
    before: list[dict] = []
    after: list[dict] = []
    for it in items:
        cx, cy, _h = _box_center_and_height(it)
        r = _slot(cy, ys)
        c = _slot(cx, xs)
        if r is None or c is None:
            (before if cy < ys[0] else after).append(it)
        else:
            cells.setdefault((r, c), []).append((cy, cx, it["text"]))
    table = [["" for _ in range(n_cols)] for _ in range(n_rows)]
    for (r, c), vals in cells.items():
        table[r][c] = _repair_currency_in_cell(" ".join(t for _, _, t in sorted(vals)))
    _restore_currency_by_column(table)
    return (
        [[_line_text(g)] for g in _group_lines(before)]
        + table
        + [[_line_text(g)] for g in _group_lines(after)]
    )


# --- Δημόσιο API ------------------------------------------------------------------

def apply_ocr_to_pdf(
    doc,
    progress_cb: Callable[[int, int, str], None] | None = None,
    cancel_cb: Callable[[], bool] | None = None,
) -> int:
    """Προσθέτει αόρατο κείμενο στις σκαναρισμένες σελίδες· επιστρέφει πόσες."""
    n = len(doc)
    results = []
    engine = None

    def progress(cur, total, msg):
        if progress_cb:
            progress_cb(cur, total, msg)

    # Φάση 1: μόνο ανάγνωση, ακυρώσιμη — το έγγραφο δεν αλλάζει.
    for i in range(n):
        _check_cancel(cancel_cb)
        progress(i, n, f"Page {i + 1}/{n}…")
        page = doc[i]
        if not _is_scanned_page(page):
            continue
        if engine is None:
            progress(i, n, "Chargement du moteur OCR…")
            engine = _get_ocr_engine()
            _check_cancel(cancel_cb)
        zoom = _ocr_zoom()
        items = _ocr_image(engine, _page_to_pil(page, zoom))
        results.append((i, items, zoom))
    _check_cancel(cancel_cb)

    # Φάση 2: εγγραφή, ανεκτική σε σφάλματα, όχι ακυρώσιμη.
    fontfile = _ocr_fontfile()
    font_kw = {"fontname": "tsocr", "fontfile": fontfile} if fontfile else {}
    for i, items, zoom in results:
        page = doc[i]
        for item in items:
            try:
                rect = _bbox_to_pdf_rect(item["bbox"], zoom)
                fontsize = max(6.0, rect.height * 0.7)
                page.insert_text(
                    pymupdf.Point(rect.x0, rect.y1 - rect.height * 0.2),
                    item["text"],
                    fontsize=fontsize,
                    render_mode=3,
                    overlay=True,
                    **font_kw,
                )
            except Exception:
                pass
    if results and fontfile:
        try:
            doc.subset_fonts()
        except Exception:
            pass
    progress(n, n, f"OCR terminé — {len(results)} page(s) traitée(s).")
    return len(results)


def ocr_to_markdown(
    doc,
    output_path,
    progress_cb: Callable[[int, int, str], None] | None = None,
    cancel_cb: Callable[[], bool] | None = None,
) -> Path:
    """Εξάγει το έγγραφο σε Markdown (OCR στις σκαναρισμένες σελίδες)."""
    n = len(doc)
    lines: list[str] = []
    engine = None

    def progress(cur, total, msg):
        if progress_cb:
            progress_cb(cur, total, msg)

    for i in range(n):
        _check_cancel(cancel_cb)
        progress(i, n, f"Page {i + 1}/{n}…")
        page = doc[i]
        if _is_scanned_page(page):
            if engine is None:
                progress(i, n, "Chargement du moteur OCR…")
                engine = _get_ocr_engine()
                _check_cancel(cancel_cb)
            items = _ocr_image(engine, _page_to_pil(page))
            if items:
                def key(it):
                    return (min(p[1] for p in it["bbox"]), min(p[0] for p in it["bbox"]))
                lines.extend(it["text"] for it in sorted(items, key=key))
            else:
                lines.append("*(page image — aucun texte reconnu)*")
        else:
            text = page.get_text("text").strip()
            if text:
                lines.extend(text.splitlines())
            else:
                lines.append("*(page vide)*")
        if i < n - 1:
            lines.extend(["", "---", ""])
    _check_cancel(cancel_cb)
    progress(n, n, "Export Markdown terminé.")
    output_path = Path(output_path)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def ocr_to_excel(
    doc,
    output_path,
    progress_cb: Callable[[int, int, str], None] | None = None,
    cancel_cb: Callable[[], bool] | None = None,
) -> Path:
    """Εξάγει σε Excel· οι σκαναρισμένες σελίδες γίνονται πίνακες μέσω OCR."""
    n = len(doc)
    scanned_tables: dict[int, list[list[str]]] = {}
    engine = None

    def progress(cur, total, msg):
        if progress_cb:
            progress_cb(cur, total, msg)

    for i in range(n):
        _check_cancel(cancel_cb)
        progress(i, n, f"Page {i + 1}/{n}…")
        page = doc[i]
        if not _is_scanned_page(page):
            continue
        if engine is None:
            progress(i, n, "Chargement du moteur OCR…")
            engine = _get_ocr_engine()
            _check_cancel(cancel_cb)
        pil = _page_to_pil(page)
        items = _ocr_image(engine, pil)
        xs, ys = _detect_grid(pil)
        scanned_tables[i] = table_rows_from_items(items, xs, ys)
    _check_cancel(cancel_cb)
    from pdf_tsopy.operations import convert

    convert.to_excel(doc, output_path, ocr_tables=scanned_tables)
    progress(n, n, "Export Excel terminé.")
    return output_path


def selftest(report_path=None) -> int:
    """Αυτοέλεγχος χωρίς δίκτυο (για `PDF-Tsopy.exe --ocr-selftest`)."""
    import socket

    def _blocked(*_a, **_k):
        raise RuntimeError("connexion réseau tentée pendant l'OCR")

    socket.socket.connect = _blocked
    socket.socket.connect_ex = _blocked
    socket.getaddrinfo = _blocked

    lines: list[str] = []
    code = 0
    try:
        lines.append(f"models_dir={_models_dir()}")
        src = pymupdf.open()
        sp = src.new_page()
        sp.insert_text((50, 100), "Société Équilibre : réglement déjà versé", fontsize=18)
        pix = sp.get_pixmap(matrix=pymupdf.Matrix(_OCR_ZOOM, _OCR_ZOOM), alpha=False)
        doc = pymupdf.open()
        page = doc.new_page(width=sp.rect.width, height=sp.rect.height)
        page.insert_image(page.rect, pixmap=pix)
        n = apply_ocr_to_pdf(doc)
        text = doc[0].get_text().strip()
        lines.append(f"pages={n}")
        lines.append(f"text={text!r}")
        if not (n == 1 and all(w in text for w in ("Société", "Équilibre", "déjà"))):
            code = 1
    except Exception as e:
        lines.append(f"ERREUR: {type(e).__name__}: {e}")
        code = 1
    lines.append("OK" if code == 0 else "ECHEC")
    out = "\n".join(lines)
    if report_path:
        Path(report_path).write_text(out + "\n", encoding="utf-8")
    else:
        print(out)
    return code
