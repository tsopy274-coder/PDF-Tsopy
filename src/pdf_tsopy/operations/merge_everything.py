# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
"""operations/merge_everything.py — Συγχώνευση πολλών αρχείων σε ένα PDF.

Δέχεται PDF, Word, Excel, PowerPoint, εικόνες και τα ενώνει σε ένα PDF,
με σελιδοδείκτη ανά αρχείο. (Αντικαθιστά το παλιό merge_everything.pyc.)
"""
import tempfile
from pathlib import Path
import pymupdf

from pdf_tsopy.operations.merge_toc import merge_with_bookmarks
from pdf_tsopy.messages import msg as _msg

PDF_EXTS = {".pdf"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
OFFICE_EXTS = {".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt", ".odt", ".ods", ".odp"}


def merge_everything(file_paths, output_path):
    if not file_paths:
        raise ValueError(_msg("Δεν δόθηκαν αρχεία."))
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        sources = []
        for i, p in enumerate(file_paths):
            p = Path(p)
            ext = p.suffix.lower()
            if ext in PDF_EXTS:
                pdf = p
            elif ext in IMAGE_EXTS:
                img = pymupdf.open(str(p))
                data = img.convert_to_pdf()
                img.close()
                pdf = tmp / f"{i}_{p.stem}.pdf"
                tmpdoc = pymupdf.open("pdf", data)
                tmpdoc.save(str(pdf))
                tmpdoc.close()
            elif ext in OFFICE_EXTS:
                from pdf_tsopy.operations.convert import office_to_pdf
                pdf = tmp / f"{i}_{p.stem}.pdf"
                office_to_pdf(p, pdf)
            else:
                raise ValueError(_msg("Μη υποστηριζόμενος τύπος: ") + ext)
            sources.append((p.stem, pdf))
        merged = merge_with_bookmarks(sources)
        try:
            merged.save(str(output_path))
        finally:
            merged.close()
    return Path(output_path)
