# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
"""operations/page_numbers.py — Αρίθμηση σελίδων."""
import pymupdf

POSITIONS = ("bottom_center", "bottom_right", "bottom_left",
             "top_center", "top_right", "top_left")
FORMATS = ("{n}", "{n} / {total}", "- {n} -")


def add_page_numbers(doc, position="bottom_center", fmt="{n}", start=1,
                     size=10, skip_first=False, margin=28, color=(0, 0, 0)):
    """Γράφει αριθμό σελίδας σε κάθε σελίδα (σε χώρο οθόνης, με σωστή
    φορά και σε περιστραμμένες σελίδες). Επιστρέφει πόσες σελίδες αριθμήθηκαν."""
    if position not in POSITIONS:
        position = "bottom_center"
    total_pages = len(doc)
    first = 1 if skip_first else 0
    last_num = start + (total_pages - first) - 1
    count = 0
    for i in range(first, total_pages):
        page = doc[i]
        text = fmt.format(n=start + (i - first), total=last_num)
        w = pymupdf.get_text_length(text, fontname="helv", fontsize=size)
        r = page.rect
        if position.endswith("left"):
            x = r.x0 + margin
        elif position.endswith("right"):
            x = r.x1 - margin - w
        else:
            x = (r.x0 + r.x1 - w) / 2
        y = (r.y1 - margin) if position.startswith("bottom") else (r.y0 + margin + size)
        pt = pymupdf.Point(x, y) * page.derotation_matrix
        page.insert_text(pt, text, fontname="helv", fontsize=size,
                         rotate=page.rotation, color=color)
        count += 1
    return count
