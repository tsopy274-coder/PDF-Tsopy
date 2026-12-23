# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
operations/scan_cleanup.py — Καθάρισμα σαρωμένων PDF.

- Αφαίρεση κενών σελίδων
- Ίσιωμα στραβών σελίδων (deskew)
- Αυτόματο κόψιμο λευκών περιθωρίων

Επεξεργάζονται ΜΟΝΟ σελίδες χωρίς κείμενο (σαρωμένες). Οι σελίδες με κείμενο
αντιγράφονται αυτούσιες, ώστε να μη χαθεί το επιλέξιμο κείμενο / το OCR.
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field

import numpy as np
import pymupdf
from PIL import Image


class CleanupCancelled(Exception):
    pass


class NoPagesLeft(Exception):
    pass


@dataclass
class CleanupOptions:
    remove_blank: bool = True
    blank_sensitivity: int = 2          # 1 συντηρητική, 2 κανονική, 3 επιθετική
    deskew: bool = True
    autocrop: bool = False
    crop_margin_mm: float = 8.0
    dpi: int = 300
    jpeg_quality: int = 85


@dataclass
class CleanupReport:
    total: int = 0
    removed_blank: list[int] = field(default_factory=list)       # 1-based
    deskewed: dict[int, float] = field(default_factory=dict)     # σελίδα -> γωνία (μοίρες)
    cropped: list[int] = field(default_factory=list)
    skipped_text: list[int] = field(default_factory=list)


_BLANK_LIMIT = {1: 0.0003, 2: 0.0010, 3: 0.0030}


def _small_gray(img: Image.Image, max_side: int = 900) -> np.ndarray:
    g = img.convert("L")
    g.thumbnail((max_side, max_side))
    return np.asarray(g, dtype=np.uint8)


def _background(gray: np.ndarray) -> float:
    return float(np.percentile(gray, 90))


def _ink_mask(gray: np.ndarray) -> np.ndarray:
    bg = _background(gray)
    thr = min(bg - 45.0, 200.0)
    return gray < thr


def is_blank(gray: np.ndarray, sensitivity: int = 2) -> bool:
    h, w = gray.shape
    my, mx = int(h * 0.04), int(w * 0.04)           # αγνόηση άκρων (σκιές σαρωτή)
    core = gray[my:h - my, mx:w - mx] if h > 20 and w > 20 else gray
    ink = _ink_mask(core)
    return float(ink.mean()) < _BLANK_LIMIT.get(sensitivity, 0.001)


def _score(ink_img: Image.Image, angle: float) -> float:
    r = ink_img.rotate(angle, resample=Image.Resampling.NEAREST, fillcolor=0)
    proj = np.asarray(r, dtype=np.float32).sum(axis=1)
    d = np.diff(proj)
    return float(np.sum(d * d))


def estimate_skew(gray: np.ndarray, max_angle: float = 6.0) -> float:
    """Γωνία (μοίρες, αντίθετα από τους δείκτες) που ισιώνει τη σελίδα· 0 αν δεν είναι βέβαιο."""
    ink = _ink_mask(gray)
    if ink.sum() < 200:
        return 0.0
    ink_img = Image.fromarray((ink * 255).astype(np.uint8))
    base = _score(ink_img, 0.0)
    if base <= 0:
        return 0.0
    best_a, best_s = 0.0, base
    for a in np.arange(-max_angle, max_angle + 1e-9, 0.25):          # χονδρική αναζήτηση
        s = _score(ink_img, float(a))
        if s > best_s:
            best_a, best_s = float(a), s
    centre = best_a
    for a in np.arange(centre - 0.25, centre + 0.25 + 1e-9, 0.05):    # λεπτομερής αναζήτηση
        s = _score(ink_img, float(a))
        if s > best_s:
            best_a, best_s = float(a), s
    if abs(best_a) < 0.3 or best_s < base * 1.05:
        return 0.0
    return round(best_a, 2)


def _content_bbox(gray: np.ndarray):
    """Περιοχή περιεχομένου (x0,y0,x1,y1) σε κλίμακα της μικρής εικόνας, ή None."""
    h, w = gray.shape
    ink = _ink_mask(gray)
    my, mx = int(h * 0.015), int(w * 0.015)
    ink[:my, :] = False; ink[h - my:, :] = False
    ink[:, :mx] = False; ink[:, w - mx:] = False
    cols = np.where(ink.sum(axis=0) >= 2)[0]
    rows = np.where(ink.sum(axis=1) >= 2)[0]
    if len(cols) == 0 or len(rows) == 0:
        return None
    return int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1


def cleanup_pdf(pdf_bytes: bytes, opts: CleanupOptions, progress=None, cancelled=None):
    """Επιστρέφει (νέα_bytes, CleanupReport)."""
    src = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    out = pymupdf.open()
    rep = CleanupReport(total=len(src))
    try:
        n = len(src)
        for i in range(n):
            if cancelled and cancelled():
                raise CleanupCancelled()
            if progress:
                progress(i + 1, n)
            page = src[i]

            # Σελίδα με κείμενο = όχι σάρωση → αμετάβλητη
            if page.get_text("text").strip():
                out.insert_pdf(src, from_page=i, to_page=i)
                rep.skipped_text.append(i + 1)
                continue

            pix = page.get_pixmap(dpi=opts.dpi, alpha=False)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            gray = _small_gray(img, 1200)

            if opts.remove_blank and is_blank(gray, opts.blank_sensitivity):
                rep.removed_blank.append(i + 1)
                continue

            changed = False
            if opts.deskew:
                angle = estimate_skew(gray)
                if angle:
                    bg = int(_background(gray))
                    img = img.rotate(angle, resample=Image.Resampling.BICUBIC,
                                     fillcolor=(bg, bg, bg))
                    gray = _small_gray(img, 1200)
                    rep.deskewed[i + 1] = angle
                    changed = True

            if opts.autocrop:
                bbox = _content_bbox(gray)
                if bbox:
                    gh, gw = gray.shape
                    sx, sy = img.width / gw, img.height / gh
                    m = int(opts.crop_margin_mm / 25.4 * opts.dpi)
                    x0 = max(0, int(bbox[0] * sx) - m)
                    y0 = max(0, int(bbox[1] * sy) - m)
                    x1 = min(img.width, int(bbox[2] * sx) + m)
                    y1 = min(img.height, int(bbox[3] * sy) + m)
                    area = (x1 - x0) * (y1 - y0)
                    if area > 0.10 * img.width * img.height and area < 0.98 * img.width * img.height:
                        img = img.crop((x0, y0, x1, y1))
                        rep.cropped.append(i + 1)
                        changed = True

            if not changed:
                out.insert_pdf(src, from_page=i, to_page=i)       # καμία αλλαγή → κράτα το αυθεντικό
                continue

            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=opts.jpeg_quality, dpi=(opts.dpi, opts.dpi))
            w_pt = img.width * 72.0 / opts.dpi
            h_pt = img.height * 72.0 / opts.dpi
            newp = out.new_page(width=w_pt, height=h_pt)
            newp.insert_image(newp.rect, stream=buf.getvalue())

        if len(out) == 0:
            raise NoPagesLeft()
        try:
            out.set_metadata(src.metadata or {})
        except Exception:
            pass
        return out.tobytes(garbage=3, deflate=True), rep
    finally:
        src.close()
        out.close()
