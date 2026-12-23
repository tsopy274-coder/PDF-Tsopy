# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Απαλοιφή: πραγματική διαγραφή (ή μαύρισμα) επιλεγμένου κειμένου από τη σελίδα.

Το κείμενο αφαιρείται από το περιεχόμενο της σελίδας (δεν μπορεί να αντιγραφεί μετά).
"""
from __future__ import annotations

import pymupdf


def _mostly_image(page) -> bool:
    """True όταν μια εικόνα καλύπτει σχεδόν όλη τη σελίδα (σκανάρισμα)."""
    page_area = page.rect.get_area() or 1.0
    try:
        for img in page.get_image_info():
            if pymupdf.Rect(img["bbox"]).get_area() >= 0.8 * page_area:
                return True
    except Exception:  # noqa: BLE001
        pass
    return False


def erase_text(page, quads, blackout: bool = False) -> int:
    """Αφαιρεί το κείμενο στις περιοχές `quads`.

    blackout=False: το κείμενο σβήνεται και μένει κενό (χωρίς κουτί).
    blackout=True : το κείμενο σβήνεται και μπαίνει μαύρο ορθογώνιο.
    Σε σκαναρισμένη σελίδα καθαρίζονται και τα pixels της εικόνας στην περιοχή.
    Επιστρέφει το πλήθος των περιοχών.
    """
    count = 0
    for q in quads:
        rect = q.rect if hasattr(q, "rect") else pymupdf.Rect(q)
        if rect.is_empty:
            continue
        if blackout:
            page.add_redact_annot(rect, fill=(0, 0, 0))
        else:
            page.add_redact_annot(rect, fill=False)
        count += 1
    if count:
        images = pymupdf.PDF_REDACT_IMAGE_PIXELS if _mostly_image(page) else pymupdf.PDF_REDACT_IMAGE_NONE
        kwargs = {"images": images}
        if hasattr(pymupdf, "PDF_REDACT_LINE_ART_NONE"):
            kwargs["graphics"] = pymupdf.PDF_REDACT_LINE_ART_NONE
        page.apply_redactions(**kwargs)
    return count
