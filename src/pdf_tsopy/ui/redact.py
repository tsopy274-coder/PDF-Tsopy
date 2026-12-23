# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""operations/redact.py — Οριστική απαλοιφή (redaction) ευαίσθητου περιεχομένου.

Ροή: find_text_areas / add_redactions → (προεπισκόπηση στον viewer) → apply_redactions.
Το apply_redactions αφαιρεί ΠΡΑΓΜΑΤΙΚΑ το κείμενο/τα pixels κάτω από τις περιοχές.
Όπως και στις άλλες λειτουργίες, το UI κάνει Document.checkpoint() πριν και
Document.changed.emit() μετά.
"""
from __future__ import annotations
import pymupdf


def find_text_areas(doc, terms, pages=None, case_sensitive: bool = False) -> list[dict]:
    """Βρίσκει τις περιοχές όπου εμφανίζονται οι λέξεις/φράσεις `terms`.

    Επιστρέφει [{"page": δείκτης_από_0, "rect": pymupdf.Rect, "term": str}, ...].
    """
    terms = [t.strip() for t in terms if t and t.strip()]
    indices = range(len(doc)) if pages is None else pages
    areas: list[dict] = []
    for pno in indices:
        page = doc[pno]
        seen: set[tuple] = set()
        for term in terms:
            for r in page.search_for(term):
                if case_sensitive:   # το search_for αγνοεί πεζά/κεφαλαία → φιλτράρουμε
                    try:
                        if term not in page.get_textbox(r):
                            continue
                    except Exception:
                        pass
                key = (round(r.x0, 1), round(r.y0, 1), round(r.x1, 1), round(r.y1, 1))
                if key in seen:
                    continue
                seen.add(key)
                areas.append({"page": pno, "rect": pymupdf.Rect(r), "term": term})
    return areas


def add_redactions(doc, areas, fill=(0, 0, 0)) -> int:
    """Σημαδεύει τις περιοχές ως redaction annotations (δεν σβήνει ακόμα τίποτα)."""
    n = 0
    for a in areas:
        doc[a["page"]].add_redact_annot(pymupdf.Rect(a["rect"]), fill=tuple(fill))
        n += 1
    return n


def _pending(page) -> list:
    try:
        return [a for a in (page.annots(types=[pymupdf.PDF_ANNOT_REDACT]) or [])]
    except Exception:
        return []


def pending_summary(doc) -> dict[int, int]:
    """{σελίδα: πλήθος περιοχών που περιμένουν εφαρμογή}."""
    out: dict[int, int] = {}
    for pno in range(len(doc)):
        k = len(_pending(doc[pno]))
        if k:
            out[pno] = k
    return out


def _draw_label(page, rect, text: str, color) -> None:
    """Γράφει την ετικέτα στο κέντρο της περιοχής (με γραμματοσειρά Unicode, ώστε να δουλεύουν και τα ελληνικά)."""
    from pdf_tsopy.operations.fonts import text_font_kwargs
    if rect.width < 24 or rect.height < 7:
        return
    kw = text_font_kwargs(text)
    font = pymupdf.Font(fontfile=kw["fontfile"]) if "fontfile" in kw else pymupdf.Font("helv")
    size = min(rect.height * 0.7, 14.0)
    width = font.text_length(text, fontsize=size)
    if width > rect.width - 4:
        size = max(4.0, size * (rect.width - 4) / width)
        width = font.text_length(text, fontsize=size)
    asc = float(getattr(font, "ascender", 0.9) or 0.9)
    desc = float(getattr(font, "descender", -0.2) or -0.2)
    base_y = rect.y0 + (rect.height - size * (asc - desc)) / 2 + size * asc
    page.insert_text(pymupdf.Point(rect.x0 + (rect.width - width) / 2, base_y), text,
                     fontsize=size, color=tuple(color), overlay=True, **kw)


def apply_redactions(doc, page_indices=None, label: str | None = None,
                     label_color=(1, 1, 1)) -> int:
    """Εφαρμόζει ΟΡΙΣΤΙΚΑ όλες τις εκκρεμείς απαλοιφές. Επιστρέφει πόσες περιοχές εφαρμόστηκαν.

    label: προαιρετική ετικέτα (π.χ. «REDACTED») πάνω από κάθε περιοχή.
    Οι σελίδες με περιστροφή δεν παίρνουν ετικέτα (μόνο το πλαίσιο).
    """
    indices = range(len(doc)) if page_indices is None else page_indices
    total = 0
    for pno in indices:
        page = doc[pno]
        rects = [pymupdf.Rect(a.rect) for a in _pending(page)]
        if not rects:
            continue
        page.apply_redactions()
        total += len(rects)
        if label and not page.rotation:
            for r in rects:
                _draw_label(page, r, label, label_color)
    return total
