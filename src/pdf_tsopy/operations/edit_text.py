# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
operations/edit_text.py — Edit Text μέσα στο PDF (Adobe Edit PDF) για PDF-Tsopy 1.6.0
====================================================================
- Διαβάζει τα text blocks μιας σελίδας
- Αλλάζει το κείμενο ενός block: σβήνει το παλιό (redaction) + γράφει το νέο
  στην ίδια θέση, με ίδιο μέγεθος γραμματοσειράς / χρώμα (όσο γίνεται)
- Διατηρεί: θέση (x0,y0), μέγεθος, στοίχιση αριστερά
"""
from __future__ import annotations

try:
    import fitz
except ImportError:
    fitz = None


def list_text_blocks(doc, page_index):
    """Επιστρέφει blocks: [{index, rect, text, fontsize, font, color}]"""
    if fitz is None:
        raise RuntimeError("PyMuPDF (fitz) is required")
    page = doc[page_index]
    d = page.get_text("dict")
    out = []
    idx = 0
    for b in d.get("blocks", []):
        if b.get("type", 0) != 0:
            continue
        lines = b.get("lines", [])
        if not lines:
            continue
        texts = []
        fontsize = 11
        fontname = "helv"
        color = 0
        for ln in lines:
            for sp in ln.get("spans", []):
                t = sp.get("text", "")
                if t.strip():
                    texts.append(t)
                    fontsize = sp.get("size", fontsize)
                    fontname = sp.get("font", fontname)
                    color = sp.get("color", color)
        full = " ".join(texts).strip()
        if not full:
            continue
        x0, y0, x1, y1 = b.get("bbox", (0, 0, 0, 0))
        out.append({
            "index": idx, "rect": (x0, y0, x1, y1),
            "text": full, "fontsize": round(float(fontsize), 1),
            "font": fontname, "color": int(color),
        })
        idx += 1
    return out


def _color_to_rgb(color_int):
    r = ((color_int >> 16) & 255) / 255.0
    g = ((color_int >> 8) & 255) / 255.0
    b = (color_int & 255) / 255.0
    return (r, g, b)


def _find_greek_font():
    """Βρίσκει γραμματοσειρά με ελληνικά (Unicode TTF) στο σύστημα."""
    import os
    candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        r"C:\Windows\Fonts\DejaVuSans.ttf",
        r"C:\Windows\Fonts\LiberationSans-Regular.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


def replace_block_text(doc, page_index, block, new_text, fontsize=None, color_rgb=None):
    """
    Αντικαθιστά το κείμενο ενός block.
    ΣΗΜΑΝΤΙΚΟ: χρησιμοποιεί Unicode TTF (Arial / DejaVu) για ελληνικά,
    ΟΧΙ Helvetica — η Helvetica δεν έχει ελληνικά και βγάζει ?????.
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF (fitz) is required")
    page = doc[page_index]
    x0, y0, x1, y1 = block["rect"]
    rect = fitz.Rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1)
    page.add_redact_annot(rect, fill=(1, 1, 1))
    page.apply_redactions()
    fs = float(fontsize) if fontsize else float(block.get("fontsize", 11))
    col = color_rgb if color_rgb is not None else _color_to_rgb(block.get("color", 0))
    fontfile = _find_greek_font()
    # Καταχωρούμε τη γραμματοσειρά στη σελίδα με όνομα "greekfont"
    try:
        if fontfile:
            # PyMuPDF: insert_font για να είναι διαθέσιμη
            try:
                page.insert_font(fontname="greekfont", fontfile=fontfile)
            except Exception:
                pass
            page.insert_textbox(
                fitz.Rect(x0, y0, x1, y1 + 20),
                new_text, fontsize=fs, color=col,
                fontname="greekfont", fontfile=fontfile,
            )
        else:
            page.insert_textbox(
                fitz.Rect(x0, y0, x1, y1 + 20),
                new_text, fontsize=fs, color=col, fontname="helv",
            )
    except Exception:
        # Τελευταίο fallback: απλό insert_text με greek font
        try:
            page.insert_text((x0, y0 + fs), new_text, fontsize=fs, color=col, fontname="greekfont", fontfile=fontfile)
        except Exception:
            page.insert_text((x0, y0 + fs), new_text, fontsize=fs, color=col, fontname="helv")
    return True
