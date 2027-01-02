# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
operations/signature.py — Υπογραφή, όπως το Acrobat
==================================================
- Σχεδιάζεις την υπογραφή σου με το ποντίκι (SignaturePad)
- Αποθηκεύεται σαν διαφανές PNG στο %LOCALAPPDATA%/PDF-Tsopy/signatures/
- Την ξαναχρησιμοποιείς σε οποιοδήποτε PDF, σε οποιαδήποτε σελίδα
- Τοποθετείται με 1 κλικ, σαν σφραγίδα, χωρίς να αλλάζει το υπόλοιπο PDF

Δεν χρειάζεται cloud, δεν χρειάζεται πιστοποιητικό. Τοπική υπογραφή εικόνας,
όπως το "Fill & Sign" του Acrobat (χωρίς ψηφιακό πιστοποιητικό).
"""
from __future__ import annotations
import os
from pathlib import Path
from typing import List, Tuple

import fitz  # PyMuPDF
from pdf_tsopy.messages import msg as _msg


def signatures_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "PDF-Tsopy" / "signatures"
    base.mkdir(parents=True, exist_ok=True)
    return base


def list_signatures() -> List[Path]:
    d = signatures_dir()
    files = sorted(d.glob("*.png"))
    return files


def default_signature_path(name: str = "my_signature") -> Path:
    # Καθάρισε το όνομα από επικίνδυνους χαρακτήρες
    safe = "".join(c for c in name if c.isalnum() or c in ("-", "_")).strip() or "my_signature"
    return signatures_dir() / f"{safe}.png"


def create_signature_png(points: List[Tuple[float, float]], out_path: str | Path,
                         canvas_w: int = 600, canvas_h: int = 220,
                         pen_width: int = 4, color: Tuple[int, int, int, int] = (20, 20, 20, 255)) -> Path:
    """
    Φτιάχνει διαφανές PNG από σημεία σχεδίασης.
    points: λίστα από strokes, κάθε stroke είναι λίστα από (x, y) σε συντεταγμένες καμβά.
    Αν δοθεί flat λίστα [(x,y), ...], τη θεωρεί 1 stroke.
    """
    from PIL import Image, ImageDraw

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    img = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Normalise: [[(x,y)...]] ή [(x,y)...]
    strokes: List[List[Tuple[float, float]]] = []
    if points and isinstance(points[0], (list, tuple)) and points and isinstance(points[0][0], (list, tuple)):
        strokes = [[(float(x), float(y)) for x, y in s] for s in points]  # type: ignore
    elif points:
        strokes = [[(float(x), float(y)) for x, y in points]]  # type: ignore

    for stroke in strokes:
        if len(stroke) < 2:
            continue
        # Σχεδίασε γραμμές + κύκλους στις ενώσεις για να μην φαίνονται γωνίες
        draw.line(stroke, fill=color, width=pen_width, joint="curve")
        for x, y in stroke:
            r = pen_width / 2
            draw.ellipse([x - r, y - r, x + r, y + r], fill=color)

    # Κόψε τα κενά γύρω-γύρω (trim) για να μην έχει τεράστιο διάφανο περιθώριο
    bbox = img.getbbox()
    if bbox:
        # Μικρό περιθώριο 8px
        x0, y0, x1, y1 = bbox
        x0 = max(0, x0 - 8); y0 = max(0, y0 - 8)
        x1 = min(canvas_w, x1 + 8); y1 = min(canvas_h, y1 + 8)
        img = img.crop((x0, y0, x1, y1))

    img.save(out_path, "PNG")
    return out_path


def add_signature_to_pdf(pdf_path: str | Path, out_path: str | Path,
                         signature_png: str | Path,
                         page_index: int = 0,
                         rect: Tuple[float, float, float, float] | None = None) -> Path:
    """
    Βάζει την υπογραφή σε 1 σελίδα του PDF.
    rect: (x0, y0, x1, y1) σε σημεία PDF. Αν None, μπαίνει κάτω δεξιά.
    Δεν αλλάζει τίποτα άλλο στο PDF.
    """
    pdf_path = Path(pdf_path)
    out_path = Path(out_path)
    signature_png = Path(signature_png)
    if not signature_png.exists():
        raise FileNotFoundError(_msg("Δεν βρέθηκε υπογραφή: {0}").format(signature_png))

    doc = fitz.open(pdf_path)
    try:
        if not (0 <= page_index < len(doc)):
            raise ValueError(_msg("Λάθος σελίδα: {0} (το PDF έχει {1} σελίδες)").format(page_index + 1, len(doc)))
        page = doc[page_index]
        if rect is None:
            # Κάτω δεξιά, με περιθώριο 36pt, μέγεθος 180x66pt
            w, h = 180, 66
            x1 = page.rect.width - 36
            x0 = x1 - w
            y1 = page.rect.height - 36
            y0 = y1 - h
            rect = (x0, y0, x1, y1)
        page.insert_image(fitz.Rect(*rect), filename=str(signature_png), overlay=True)
        doc.save(out_path, garbage=3, deflate=True)
    finally:
        doc.close()
    return out_path


def delete_signature(path: str | Path) -> bool:
    p = Path(path)
    if p.exists():
        p.unlink()
        return True
    return False
