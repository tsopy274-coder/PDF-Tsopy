# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
"""operations/merge_toc.py — Συγχώνευση PDF με σελιδοδείκτες ανά αρχείο.

Κάθε αρχείο γίνεται σελιδοδείκτης (με το όνομά του) στην πρώτη του σελίδα.
Οι σελιδοδείκτες που έχει ήδη το αρχείο διατηρούνται, ένα επίπεδο πιο μέσα.
"""
from pathlib import Path
import pymupdf


def merge_with_bookmarks(sources):
    """sources: λίστα από (τίτλος, διαδρομή ή ανοικτό pymupdf.Document).
    Επιστρέφει νέο (μη αποθηκευμένο) Document. Τα Document που δίνονται
    ΔΕΝ κλείνουν· όσα ανοίγονται από διαδρομή κλείνουν."""
    out = pymupdf.open()
    toc = []
    for title, src in sources:
        opened = False
        if isinstance(src, (str, Path)):
            src = pymupdf.open(str(src))
            opened = True
        try:
            if len(src) == 0:
                continue
            start = len(out)
            out.insert_pdf(src)
            toc.append([1, str(title) or "PDF", start + 1])
            prev = 1
            try:
                inner = src.get_toc()
            except Exception:
                inner = []
            for lvl, t, pg in inner:
                if pg < 1 or pg > len(src):
                    continue
                lvl = max(1, min(int(lvl) + 1, prev + 1))
                toc.append([lvl, t, pg + start])
                prev = lvl
        finally:
            if opened:
                src.close()
    if toc:
        out.set_toc(toc)
    return out
