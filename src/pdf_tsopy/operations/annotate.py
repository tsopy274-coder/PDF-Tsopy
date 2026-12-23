"""annotate.py — PDF-Tsopy 1.6 — FULL
Σχολιασμός: Πεδίο κειμένου, Σχόλιο, Επισήμανση
"""
import pymupdf

def add_textfield(page, text, rect=None, fontsize=11, color=(0, 0, 0)):
    """Πεδίο κειμένου — με κίτρινο φόντο + χρυσό πλαίσιο."""
    if rect is None:
        r = page.rect
    else:
        r = rect
    # Κουτί στο πάνω μέρος της σελίδας
    box = pymupdf.Rect(
        r.width / 2 - 150,
        100,
        r.width / 2 + 150,
        140,
    )
    annot = page.add_freetext_annot(
        box,
        text,
        fontsize=fontsize,
        text_color=color,
        fill_color=(1, 1, 0.8),       # fond jaune pâle
        border_color=(0.8, 0.8, 0),   # bordure dorée
        rich_text=True,              # <-- ΑΥΤΟ ΦΤΙΑΧΝΕΙ ΤΟ ΛΑΘΟΣ
                                      # χωρίς αυτό: cannot set border_color if rich_text is False
        align=0,
    )
    annot.update()
    return annot

def add_comment(page, text, point=None):
    """Σχόλιο — κίτρινο εικονίδιο σημείωσης."""
    if point is None:
        r = page.rect
        point = pymupdf.Point(r.width / 2, 100)
    annot = page.add_text_annot(point, text)
    annot.set_info(title="PDF-Tsopy", content=text)
    annot.update()
    return annot

def add_highlight(page, rect, color=(1, 1, 0)):
    """Επισήμανση — κίτρινο highlight."""
    annot = page.add_highlight_annot(rect)
    annot.set_colors(stroke=color)
    annot.set_opacity(0.4)
    annot.update()
    return annot

def add_underline(page, rect, color=(1, 0, 0)):
    """Υπογράμμιση."""
    annot = page.add_underline_annot(rect)
    annot.set_colors(stroke=color)
    annot.update()
    return annot

def add_strikeout(page, rect, color=(1, 0, 0)):
    """Διαγραφή — γραμμή μέσα από το κείμενο."""
    annot = page.add_strikeout_annot(rect)
    annot.set_colors(stroke=color)
    annot.update()
    return annot


# ── Προσαρμογείς για το tab_annoter (πάνω σε quads της επιλογής κειμένου) ─────
# Το tab_annoter καλεί highlight / strikeout / underline(page, quads) και
# add_text_box(page, rect, text). Οι παρακάτω συναρτήσεις τις παρέχουν χωρίς να
# αλλάζουν τις υπάρχουσες add_highlight / add_strikeout / add_underline.

def highlight(page, quads, color=(1, 1, 0)):
    """Επισήμανση πάνω στα quads της επιλογής κειμένου."""
    return add_highlight(page, quads, color)


def strikeout(page, quads, color=(1, 0, 0)):
    """Διαγραφή (γραμμή μέσα από το κείμενο) πάνω στα quads της επιλογής."""
    return add_strikeout(page, quads, color)


def underline(page, quads, color=(1, 0, 0)):
    """Υπογράμμιση πάνω στα quads της επιλογής κειμένου."""
    return add_underline(page, quads, color)


def add_text_box(page, rect, text, fontsize=11, color=(0, 0, 0)):
    """Πλαίσιο κειμένου με αναδίπλωση και υποστήριξη ελληνικών.

    Το πλαίσιο μεγαλώνει προς τα κάτω αν το κείμενο δεν χωράει (μέχρι το κάτω
    όριο της σελίδας). Το περιεχόμενο γράφεται στη σελίδα (όχι ως FreeText),
    ώστε να φαίνονται σωστά οι ελληνικοί χαρακτήρες.
    """
    from pdf_tsopy.operations.fonts import text_font_kwargs
    from pdf_tsopy.operations.layout import wrap_lines

    box = pymupdf.Rect(rect)
    pad = 3.0
    kw = text_font_kwargs(text)
    if "fontfile" in kw:
        font = pymupdf.Font(fontfile=kw["fontfile"])
    else:
        font = pymupdf.Font("helv")
    ascender = float(getattr(font, "ascender", 0.9) or 0.9)

    lines = wrap_lines(text, lambda t: font.text_length(t, fontsize=fontsize),
                       max(10.0, box.width - 2 * pad))
    line_h = fontsize * 1.2
    needed = len(lines) * line_h + 2 * pad
    if needed > box.height:
        box.y1 = min(box.y0 + needed, page.rect.y1 - 8)

    rot = page.rotation
    draw_box = box.transform(page.derotation_matrix) if rot else box
    page.draw_rect(draw_box, color=(0.8, 0.8, 0), fill=(1, 1, 0.8),
                   width=0.8, overlay=True)
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        origin = pymupdf.Point(box.x0 + pad,
                               box.y0 + pad + fontsize * ascender + i * line_h)
        if rot:
            origin = origin * page.derotation_matrix
        page.insert_text(origin, line, fontsize=fontsize, color=color,
                         rotate=rot, overlay=True, **kw)

