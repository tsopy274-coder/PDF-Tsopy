# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Προσθέτει τρίγωνο και αστέρι στον Σχολιασμό (PDF-Tsopy 1.7).
Χρήση:  python patch_shapes.py <φάκελος src\\pdf_tsopy>
Αλλάζει: ui/viewer.py, ui/tabs/tab_annoter.py (κάνει .bak δίπλα στο καθένα).
Μπορεί να τρέξει δεύτερη φορά χωρίς πρόβλημα. Χρειάζεται και το operations/draw_ext.py στη θέση του."""
import os, shutil, sys

root = sys.argv[1]


def patch(rel, edits):
    p = os.path.join(root, rel)
    with open(p, "rb") as f:
        raw = f.read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "draw_ext" in s:
        print("ΗΔΗ ΕΦΑΡΜΟΣΜΕΝΟ:", rel)
        return
    for old, new in edits:
        if s.count(old) != 1:
            sys.exit("ΣΤΟΠ: δεν βρέθηκε μία φορά το κομμάτι στο %s:\n%s" % (rel, old))
        s = s.replace(old, new)
    compile(s, p, "exec")
    shutil.copy2(p, p + ".bak")
    if crlf:
        s = s.replace("\n", "\r\n")
    with open(p, "wb") as f:
        f.write(s.encode("utf-8"))
    print("OK:", rel)


patch(os.path.join("ui", "viewer.py"), [
    ('        if self._draw_kind in ("rect", "ellipse"):\n            d = max(abs(dx), abs(dy))',
     '        if self._draw_kind in ("rect", "ellipse", "triangle", "star"):\n            d = max(abs(dx), abs(dy))'),
    ('                elif self._draw_kind == "ellipse":\n                    p.drawEllipse(QRectF(a, b).normalized())\n',
     '                elif self._draw_kind == "ellipse":\n                    p.drawEllipse(QRectF(a, b).normalized())\n'
     '                elif self._draw_kind in ("triangle", "star"):\n'
     '                    from PyQt6.QtGui import QPolygonF\n'
     '                    from pdf_tsopy.operations.draw_ext import view_polygon\n'
     '                    try:\n'
     '                        p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in view_polygon(self._draw_kind, a, b)]))\n'
     '                    except ValueError:\n'
     '                        pass\n'),
])

patch(os.path.join("ui", "tabs", "tab_annoter.py"), [
    ("from pdf_tsopy.operations import annotate, draw\n",
     "from pdf_tsopy.operations import annotate, draw, draw_ext\n"),
    ('    "Ellipse": {"el": "Έλλειψη", "en": "Ellipse", "de": "Ellipse"},\n',
     '    "Ellipse": {"el": "Έλλειψη", "en": "Ellipse", "de": "Ellipse"},\n'
     '    "Triangle": {"el": "Τρίγωνο", "en": "Triangle", "de": "Dreieck"},\n'
     '    "Étoile": {"el": "Αστέρι", "en": "Star", "de": "Stern"},\n'),
    ('               ("rect", "Rectangle"), ("ellipse", "Ellipse"))\n',
     '               ("rect", "Rectangle"), ("ellipse", "Ellipse"),\n'
     '               ("triangle", "Triangle"), ("star", "Étoile"))\n'
     '_ALL_SHAPES = tuple(draw.SHAPES) + draw_ext.EXTRA_SHAPES\n'),
    ('        self._btn_shape.setChecked(k in draw.SHAPES)\n',
     '        self._btn_shape.setChecked(k in _ALL_SHAPES)\n'),
    ('self._btn_shape.setToolTip(tip if k in draw.SHAPES else "")',
     'self._btn_shape.setToolTip(tip if k in _ALL_SHAPES else "")'),
    ('            else:\n                draw.add_shape(page, kind, pts[0], pts[-1],\n                               self._draw_color, self._draw_width)\n',
     '            elif kind in draw_ext.EXTRA_SHAPES:\n                draw_ext.add_extra_shape(page, kind, pts[0], pts[-1],\n                                         self._draw_color, self._draw_width)\n'
     '            else:\n                draw.add_shape(page, kind, pts[0], pts[-1],\n                               self._draw_color, self._draw_width)\n'),
])
