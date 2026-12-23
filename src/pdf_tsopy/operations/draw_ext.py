# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
operations/draw_ext.py — Επιπλέον σχήματα (τρίγωνο, αστέρι) ως τυπικές annotations PDF (Polygon).

Συμπληρώνει το operations/draw.pyc χωρίς να το αλλάζει. Οι συντεταγμένες είναι της «θέας»
της σελίδας (όπως εμφανίζεται, με την περιστροφή της), όπως και στο draw.add_shape.
"""
from __future__ import annotations

import math

import pymupdf

EXTRA_SHAPES = ("triangle", "star")


def _xy(p) -> tuple[float, float]:
    """tuple/list/pymupdf.Point/QPointF → (float, float)."""
    try:
        x, y = p.x, p.y
        x = x() if callable(x) else x
        y = y() if callable(y) else y
        return float(x), float(y)
    except AttributeError:
        return float(p[0]), float(p[1])


def view_polygon(kind: str, p1, p2) -> list[tuple[float, float]]:
    """Κορυφές του σχήματος μέσα στο ορθογώνιο p1–p2 (συντεταγμένες θέας)."""
    (ax, ay), (bx, by) = _xy(p1), _xy(p2)
    x0, x1 = sorted((ax, bx))
    y0, y1 = sorted((ay, by))
    w, h = x1 - x0, y1 - y0
    if not (math.isfinite(w) and math.isfinite(h)) or w < 0.5 or h < 0.5:
        raise ValueError(f"Invalid shape points: {p1}, {p2}")
    if kind == "triangle":
        return [((x0 + x1) / 2, y0), (x1, y1), (x0, y1)]
    if kind == "star":
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = w / 2, h / 2
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            k = 1.0 if i % 2 == 0 else 0.4
            pts.append((cx + rx * k * math.cos(ang), cy + ry * k * math.sin(ang)))
        return pts
    raise ValueError("unknown shape: " + str(kind))


def add_extra_shape(page, kind: str, p1, p2, color=(0.9, 0.1, 0.1), width: float = 2.0):
    """Προσθέτει τρίγωνο ή αστέρι ως Polygon annotation."""
    pts = view_polygon(kind, p1, p2)
    m = page.derotation_matrix
    page_pts = [pymupdf.Point(x, y) * m for x, y in pts]
    annot = page.add_polygon_annot(page_pts)
    annot.set_colors(stroke=tuple(color))
    annot.set_border(width=float(width))
    annot.update()
    return annot
