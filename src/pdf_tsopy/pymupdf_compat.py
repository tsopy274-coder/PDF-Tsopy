# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
"""pdf_tsopy/pymupdf_compat.py — ψευδώνυμα σταθερών που ζητά ο παλιός κώδικας (security) και δεν υπάρχουν στο PyMuPDF."""
import pymupdf

for _old, _new in (("PDF_PERM_FILL_FORM", "PDF_PERM_FORM"), ("PDF_PERM_PRINT_HIGH", "PDF_PERM_PRINT_HQ")):
    if not hasattr(pymupdf, _old) and hasattr(pymupdf, _new):
        setattr(pymupdf, _old, getattr(pymupdf, _new))
