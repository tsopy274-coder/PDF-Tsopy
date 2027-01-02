# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
"""operations/image_edit.py — Αλλαγή, διαγραφή και εξαγωγή εικόνων που υπάρχουν στο PDF."""
from pathlib import Path
import pymupdf
from pdf_tsopy.messages import msg as _msg


def list_page_images(doc, page_index):
    """Λίστα εικόνων της σελίδας: dict(xref, bbox, width, height). Μία εγγραφή ανά xref."""
    page = doc[page_index]
    out, seen = [], set()
    for info in page.get_image_info(xrefs=True):
        xref = int(info.get("xref") or 0)
        if xref <= 0 or xref in seen:
            continue            # inline εικόνες (xref 0) δεν υποστηρίζονται
        seen.add(xref)
        if int(info.get("width", 0)) <= 1 and int(info.get("height", 0)) <= 1:
            continue            # 1x1: η «διαγραμμένη» εικόνα
        out.append({"xref": xref, "bbox": tuple(info["bbox"]),
                    "width": int(info.get("width", 0)), "height": int(info.get("height", 0))})
    return out


def thumbnail_png(doc, xref, size=96):
    """PNG bytes μικρογραφίας (RGB, max size px). None αν αποτύχει."""
    try:
        pix = pymupdf.Pixmap(doc, xref)
        if pix.alpha:
            pix = pymupdf.Pixmap(pix, 0)                  # χωρίς alpha
        if pix.colorspace is None:
            return None                                   # μάσκα, όχι εικόνα
        if pix.colorspace.n != 3:
            pix = pymupdf.Pixmap(pymupdf.csRGB, pix)      # γκρι/CMYK -> RGB
        scale = size / max(pix.width, pix.height, 1)
        if scale < 1:
            pix = pymupdf.Pixmap(pix, max(1, int(pix.width * scale)), max(1, int(pix.height * scale)))
        return pix.tobytes("png")
    except Exception:
        return None


def _fitted_pixmap(path, target_aspect, mode, scale=100, max_side=6000):
    """Pixmap με τις αναλογίες της περιοχής (target_aspect = πλάτος/ύψος).
    mode: 'fit' (χωράει ολόκληρη, λευκό στα άκρα) · 'fill' (γεμίζει, κόβει τα άκρα) ·
          'stretch' (τέντωμα). scale: % μεγέθους της εικόνας μέσα στην περιοχή
          (<100 μικραίνει με λευκά άκρα, >100 μεγαλώνει και κόβεται στα άκρα)."""
    src = pymupdf.Pixmap(str(path))
    sw, sh = float(src.width), float(src.height)
    s_aspect = sw / sh
    if s_aspect > target_aspect:
        W, H = sw, sw / target_aspect       # καμβάς που χωράει όλη την εικόνα
    else:
        W, H = sh * target_aspect, sh
    if mode == "stretch":
        iw, ih = W, H
    elif mode == "fill":
        k = max(W / sw, H / sh)
        iw, ih = sw * k, sh * k
    else:                                   # fit
        iw, ih = sw, sh
    f = max(5, min(int(scale), 500)) / 100.0
    iw, ih = iw * f, ih * f
    k = min(1.0, max_side / max(W, H))
    W, H, iw, ih = W * k, H * k, iw * k, ih * k
    tmp = pymupdf.open()
    pg = tmp.new_page(width=W, height=H)
    pg.draw_rect(pg.rect, color=None, fill=(1, 1, 1))
    cx, cy = W / 2, H / 2
    pg.insert_image(pymupdf.Rect(cx - iw / 2, cy - ih / 2, cx + iw / 2, cy + ih / 2),
                    filename=str(path), keep_proportion=False)
    pix = pg.get_pixmap(dpi=72, alpha=False)
    tmp.close()
    return pix


def replace_image(doc, page_index, xref, path, fit="stretch", scale=100):
    """Αντικαθιστά την εικόνα στην ίδια θέση. Επηρεάζει όλες τις σελίδες που τη χρησιμοποιούν."""
    page = doc[page_index]
    if fit == "stretch" and int(scale) == 100:
        page.replace_image(xref, filename=str(path))
        return
    bbox = next((pymupdf.Rect(i["bbox"]) for i in list_page_images(doc, page_index) if i["xref"] == xref), None)
    if bbox is None or bbox.width <= 0 or bbox.height <= 0:
        page.replace_image(xref, filename=str(path))
        return
    page.replace_image(xref, pixmap=_fitted_pixmap(path, bbox.width / bbox.height, fit, scale))


def place_image_in_rect(doc, page_index, view_rect, path, fit="fit", scale=100, erase_first=False):
    """Βάζει νέα εικόνα μέσα στην περιοχή που ορίστηκε (σε συντεταγμένες οθόνης)."""
    page = doc[page_index]
    r = pymupdf.Rect(view_rect).normalize() & page.rect
    if r.is_empty or r.width < 2 or r.height < 2:
        raise RuntimeError(_msg("Η περιοχή είναι κενή."))
    if erase_first:
        erase_region(doc, page_index, r)
    pix = _fitted_pixmap(path, r.width / r.height, fit, scale)
    rr = (r * page.derotation_matrix).normalize()
    page.insert_image(rr, pixmap=pix, rotate=page.rotation % 360, keep_proportion=False)


def delete_image(doc, page_index, xref):
    """Σβήνει την εικόνα (επηρεάζει όλες τις σελίδες που τη χρησιμοποιούν)."""
    doc[page_index].delete_image(xref)


def export_image(doc, xref, path):
    """Γράφει την εικόνα σε αρχείο. Επιστρέφει την τελική διαδρομή (με σωστή κατάληξη)."""
    img = doc.extract_image(xref)
    if not img:
        raise RuntimeError(_msg("Η εικόνα δεν μπορεί να εξαχθεί."))
    p = Path(path)
    ext = "." + img.get("ext", "png")
    if p.suffix.lower() != ext:
        p = p.with_suffix(ext)
    p.write_bytes(img["image"])
    return p


# ── Περιοχές (για σκαναρισμένα έγγραφα, όπου η σελίδα είναι μία εικόνα) ─────────────

def native_dpi(doc, page_index, default=150, cap=600):
    """Ανάλυση (dpi) της μεγαλύτερης εικόνας της σελίδας, ώστε η εξαγωγή να μην χάνει ποιότητα."""
    best = 0.0
    for im in list_page_images(doc, page_index):
        w = pymupdf.Rect(im["bbox"]).width
        if w > 0:
            best = max(best, im["width"] / w * 72.0)
    return int(min(max(best, default), cap)) if best else default


def export_region(doc, page_index, view_rect, path, dpi=None):
    """Αποθηκεύει την περιοχή (σε συντεταγμένες οθόνης/σελίδας όπως φαίνεται) ως PNG."""
    page = doc[page_index]
    r = pymupdf.Rect(view_rect).normalize() & page.rect
    if r.is_empty:
        raise RuntimeError(_msg("Η περιοχή είναι κενή."))
    pix = page.get_pixmap(dpi=dpi or native_dpi(doc, page_index), clip=r, alpha=False)
    p = Path(path)
    if p.suffix.lower() != ".png":
        p = p.with_suffix(".png")
    pix.save(str(p))
    return p


def erase_region(doc, page_index, view_rect):
    """Γεμίζει με λευκό την περιοχή ΜΕΣΑ στις εικόνες της σελίδας και σβήνει το κείμενο από κάτω."""
    page = doc[page_index]
    r = (pymupdf.Rect(view_rect).normalize() & page.rect)
    if r.is_empty:
        raise RuntimeError(_msg("Η περιοχή είναι κενή."))
    r = (r * page.derotation_matrix).normalize()      # οι σημειώσεις θέλουν συντεταγμένες χωρίς περιστροφή
    page.add_redact_annot(r, fill=(1, 1, 1))
    page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_PIXELS)
