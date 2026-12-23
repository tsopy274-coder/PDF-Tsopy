# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""operations/draw.py — Σχεδίαση (μολύβι / σχήματα) ως τυπικές σημειώσεις PDF.

Τα σχέδια αποθηκεύονται ως κανονικές annotations (Ink, Line, Square, Circle),
οπότε μένουν ορατά και επεξεργάσιμα σε κάθε PDF πρόγραμμα.
Οι συντεταγμένες που δέχονται οι συναρτήσεις είναι της «θέας» της σελίδας
(όπως εμφανίζεται, με την περιστροφή της) και μετατρέπονται εδώ.
"""
from __future__ import annotations

import math

import pymupdf

SHAPES = ("line", "arrow", "rect", "ellipse")


def _num(v) -> float:
    """float() που δέχεται και callable x()/y() του QPointF."""
    if callable(v):
        v = v()
    return float(v)


def _to_point(p):
    """Δέχεται tuple, list, pymupdf.Point, QPointF / QPoint.

    Επιστρέφει (float, float). Το QPointF ΔΕΝ κάνει unpack σε PyQt6
    και το .x είναι μέθοδος (p.x()), όχι attribute — γι' αυτό πρώτα
    δοκιμάζουμε .x/.y και μετά unpack.
    """
    # QPointF / QPoint / pymupdf.Point με .x/.y (attribute ή μέθοδο)
    if hasattr(p, "x") and hasattr(p, "y"):
        try:
            return (_num(p.x), _num(p.y))
        except Exception:
            pass
    # tuple / list / άλλο iterable με 2 στοιχεία
    try:
        x, y = p
        return (float(x), float(y))
    except Exception as exc:
        raise TypeError(f"Invalid point {p!r}: expected (x, y)") from exc


def _is_finite(pt) -> bool:
    return math.isfinite(pt[0]) and math.isfinite(pt[1])


def _clean_points(pts):
    """Φιλτράρει NaN/inf και διαδοχικά διπλά σημεία (το PyMuPDF σκάει αλλιώς)."""
    out = []
    for p in pts:
        p = _to_point(p)
        if not _is_finite(p):
            continue
        if out and out[-1] == p:
            continue
        out.append(p)
    return out


def _to_page_xy(page, pts):
    """Σημεία θέας → σημεία σελίδας, ως καθαρά tuples (float, float).

    ΣΗΜΑΝΤΙΚΟ: το PyMuPDF add_ink_annot ΑΠΑΙΤΕΙ λίστες [x, y], ΟΧΙ tuples (x, y).
    Αυτή η συνάρτηση επιστρέφει tuples για ευκολία· η μετατροπή σε λίστες
    γίνεται στο add_ink λίγο πριν την κλήση του add_ink_annot.
    """
    out = _clean_points(pts)
    if page.rotation:
        m = page.derotation_matrix
        conv = []
        for x, y in out:
            q = pymupdf.Point(x, y) * m
            conv.append((float(q.x), float(q.y)))
        out = conv
    return out


def _style(annot, color, width, fill=None):
    stroke = tuple(float(c) for c in color)
    fill_t = tuple(float(c) for c in fill) if fill is not None else None
    annot.set_colors(stroke=stroke, fill=fill_t)
    annot.set_border(width=float(width))
    annot.update()


def _as_ink_list(pts):
    """Κανονικοποίηση σε list[list[list[float]]] — το ακριβές σχήμα που θέλει το PyMuPDF.

    Δέχεται και μία μόνο stroke [(x,y), ...] και και πολλές
    [[(x,y), ...], [(x,y), ...]] και επιστρέφει πάντα το σωστό nesting.
    Πετάει κενές strokes και strokes με < 2 σημεία (τις επεκτείνει κατά +0.5pt).
    """
    if not pts:
        raise ValueError("empty stroke")

    # Αν είναι λίστα από strokes: [[...], [...]] — το πρώτο στοιχείο είναι λίστα
    first = pts[0]
    if isinstance(first, (list, tuple)) and first and isinstance(first[0], (list, tuple)):
        strokes = pts
    else:
        strokes = [pts]

    ink_list = []
    for stroke in strokes:
        s = _clean_points(stroke)
        if not s:
            continue
        if len(s) < 2:
            s.append((s[0][0] + 0.5, s[0][1]))
        ink_list.append([[float(x), float(y)] for x, y in s])

    if not ink_list:
        raise ValueError("empty stroke")
    return ink_list


def add_ink(page, points, color=(0.9, 0.1, 0.1), width=2.0):
    """Ελεύθερο χέρι: `points` = [(x, y), ...] ή [[(x,y), ...], ...] σε σημεία PDF (θέα σελίδας).

    Δέχεται tuples, λίστες, pymupdf.Point, QPointF.
    Το PyMuPDF add_ink_annot απαιτεί ΛΙΣΤΕΣ [x, y], ΟΧΙ tuples (x, y) —
    αλλιώς πετάει "arg must be seq of seq of float pairs" (ValueError ή RuntimeError).
    """
    # Μετατροπή θέας -> σελίδας ΠΡΙΝ το nesting, ώστε η rotation να εφαρμοστεί σωστά
    # Αν ήρθαν πολλές strokes, τις μετατρέπουμε μία-μία
    first = points[0] if points else None
    is_multi = (
        isinstance(first, (list, tuple))
        and first
        and isinstance(first[0], (list, tuple))
        and not isinstance(first[0], (int, float))
        and len(first) > 0
        and isinstance(first[0][0], (list, tuple))
    )
    if is_multi:
        strokes_page = [_to_page_xy(page, s) for s in points]
        ink_list = _as_ink_list(strokes_page)
    else:
        pts = _to_page_xy(page, points)
        ink_list = _as_ink_list(pts)

    annot = page.add_ink_annot(ink_list)
    _style(annot, color, width)
    return annot


def add_shape(page, kind, p1, p2, color=(0.9, 0.1, 0.1), width=2.0):
    """kind: 'line' | 'arrow' | 'rect' | 'ellipse'. p1, p2 = γωνίες/άκρα σε σημεία PDF (θέα)."""
    if kind not in SHAPES:
        raise ValueError(f"unknown shape: {kind}")
    p1 = _to_point(p1)
    p2 = _to_point(p2)
    if not _is_finite(p1) or not _is_finite(p2):
        raise ValueError(f"Invalid shape points: {p1!r}, {p2!r}")

    if page.rotation:
        m = page.derotation_matrix
        a = pymupdf.Point(*p1) * m
        b = pymupdf.Point(*p2) * m
    else:
        a = pymupdf.Point(*p1)
        b = pymupdf.Point(*p2)

    fill = None
    if kind in ("line", "arrow"):
        # Μηδενικό μήκος γραμμής -> το PyMuPDF σκάει / φτιάχνει αόρατο annot
        if abs(a.x - b.x) < 0.5 and abs(a.y - b.y) < 0.5:
            b = pymupdf.Point(b.x + 0.5, b.y)
        annot = page.add_line_annot(a, b)
        if kind == "arrow":
            annot.set_line_ends(pymupdf.PDF_ANNOT_LE_NONE,
                                pymupdf.PDF_ANNOT_LE_CLOSED_ARROW)
            fill = color
    elif kind in ("rect", "ellipse"):
        rect = pymupdf.Rect(a, b)
        rect.normalize()
        # Μηδενικό εμβαδόν -> επέκταση για να μην σκάσει / να φαίνεται
        if rect.width < 1:
            rect.x1 = rect.x0 + 1
        if rect.height < 1:
            rect.y1 = rect.y0 + 1
        annot = (page.add_rect_annot(rect) if kind == "rect"
                 else page.add_circle_annot(rect))
    else:  # pragma: no cover - πιάστηκε παραπάνω
        raise ValueError(f"unknown shape: {kind}")
    _style(annot, color, width, fill)
    return annot
