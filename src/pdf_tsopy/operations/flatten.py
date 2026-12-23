# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
operations/flatten.py — Ισοπέδωση φόρμας: τα πεδία (και προαιρετικά τα σχόλια)
γίνονται μόνιμο περιεχόμενο της σελίδας και δεν αλλάζουν πια.
"""
from __future__ import annotations

import pymupdf


def count_items(pdf_bytes: bytes) -> tuple[int, int]:
    """(πεδία φόρμας, σχόλια/annotations χωρίς τα πεδία)."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        widgets = annots = 0
        for page in doc:
            widgets += sum(1 for _ in (page.widgets() or []))
            for a in page.annots() or []:
                annots += 1
        return widgets, annots
    finally:
        doc.close()


def flatten_pdf(pdf_bytes: bytes, widgets: bool = True, annots: bool = False) -> tuple[bytes, int, int]:
    """Επιστρέφει (νέα_bytes, πεδία που ισοπεδώθηκαν, σχόλια που ισοπεδώθηκαν)."""
    n_widgets, n_annots = count_items(pdf_bytes)
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        doc.bake(annots=annots, widgets=widgets)
        return (doc.tobytes(garbage=3, deflate=True),
                n_widgets if widgets else 0,
                n_annots if annots else 0)
    finally:
        doc.close()
