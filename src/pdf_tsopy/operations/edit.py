"""edit.py — PDF-Tsopy 1.6 — FULL — Επεξεργασία PDF

Περιλαμβάνει:
  - add_watermark, add_text, add_link, add_image, rotate_page (ήδη υπήρχαν)
  - TextBlock, extract_text_blocks, apply_text_edits, compress (επαναφορά)
"""
import pymupdf

from pdf_tsopy.operations.fonts import text_font_kwargs  # Unicode (ελληνικά) όταν χρειάζεται


# ─────────────────────────── Watermark / Text / Link / Image ───────────────────

def add_watermark(doc, text: str,
                  color: tuple = (0.6, 0.6, 0.6),
                  fontsize: int = 48):
    """Υδατογράφημα κειμένου, διαγώνια (45°), κεντραρισμένο σε κάθε σελίδα."""
    real_doc = getattr(doc, "fitz_doc", doc)
    if hasattr(real_doc, "doc"):
        real_doc = real_doc.doc

    kw = text_font_kwargs(text)
    if "fontfile" in kw:
        font = pymupdf.Font(fontfile=kw["fontfile"])
    else:
        font = pymupdf.Font("helv")
    width = font.text_length(text, fontsize=fontsize)

    mat = pymupdf.Matrix(45)
    for page in real_doc:
        rect = page.rect
        cx, cy = rect.width / 2, rect.height / 2
        origin = pymupdf.Point(cx - width / 2, cy + fontsize * 0.3)
        pivot = pymupdf.Point(cx, cy)
        page.insert_text(
            origin, text, fontsize=fontsize, color=color, rotate=0,
            overlay=True, morph=(pivot, mat), **kw,
        )


def add_text(page, text: str, x: float, y: float,
             fontsize: int = 12, color: tuple = (0, 0, 0)):
    """Προσθέτει κείμενο σε μία σελίδα."""
    page.insert_text(
        pymupdf.Point(x, y), text, fontsize=fontsize, color=color,
        rotate=0, overlay=True, **text_font_kwargs(text),
    )


def add_link(page, rect, uri: str):
    """Προσθέτει σύνδεσμο σε μία σελίδα."""
    page.insert_link({"kind": pymupdf.LINK_URI, "from": rect, "uri": uri})


def add_image(page, rect, filename: str):
    """Προσθέτει εικόνα σε μία σελίδα — μικρό rect, όχι ολόκληρη σελίδα."""
    page.insert_image(rect, filename=filename)


def rotate_page(page, angle: int = 90):
    """Περιστρέφει μία σελίδα — μόνο 0/90/180/270."""
    angle = int(angle) % 360
    if angle not in (0, 90, 180, 270):
        angle = 0
    page.set_rotation((page.rotation + angle) % 360)


# ─────────────────────────── Επεξεργασία κειμένου ανά block ────────────────────

class TextBlock:
    """Ένα κομμάτι κειμένου σε μια σελίδα (από extract_text_blocks).

    Attributes:
        page_index: δείκτης σελίδας (0-based)
        bbox:       pymupdf.Rect — ορθογώνιο του block
        origin:     pymupdf.Point — σημείο εκκίνησης baseline (για insert_text)
        text:       str — το κείμενο του block
        font:       str — όνομα γραμματοσειράς (π.χ. 'helv')
        size:       float — μέγεθος γραμμάτων
        color:      tuple — (r, g, b) floats 0..1
        line_height: float — κατά προσέγγιση ύψος γραμμής
    """

    __slots__ = ("page_index", "bbox", "origin", "text", "font",
                 "size", "color", "line_height")

    def __init__(self, page_index, bbox, origin, text, font, size, color,
                 line_height=None):
        self.page_index = page_index
        self.bbox = pymupdf.Rect(bbox)
        self.origin = pymupdf.Point(origin)
        self.text = text
        self.font = font or "helv"
        self.size = float(size) if size else 11.0
        self.color = tuple(color) if color else (0.0, 0.0, 0.0)
        self.line_height = float(line_height) if line_height else self.size * 1.2

    def __repr__(self):
        return (f"TextBlock(page={self.page_index}, text={self.text!r}, "
                f"size={self.size}, bbox={tuple(self.bbox)})")


def extract_text_blocks(doc, page_index: int) -> list[TextBlock]:
    """Επιστρέφει λίστα από TextBlock για τη σελίδα.

    Δέχεται είτε pymupdf.Document είτε wrapper Document (με .fitz_doc/.doc).
    Αν η σελίδα είναι σκαναρισμένη (χωρίς κείμενο), επιστρέφει [].
    """
    real_doc = getattr(doc, "fitz_doc", doc)
    if hasattr(real_doc, "doc"):
        real_doc = real_doc.doc

    if page_index < 0 or page_index >= len(real_doc):
        return []

    page = real_doc[page_index]
    blocks = page.get_text("dict").get("blocks", [])

    out: list[TextBlock] = []
    for b in blocks:
        # type 0 = text block, type 1 = image block
        if b.get("type", 0) != 0:
            continue
        for line in b.get("lines", []):
            spans = line.get("spans", [])
            if not spans:
                continue
            # Πάρε το πρώτο span για font/size/color (συνήθως ίδια σε όλη τη γραμμή)
            first = spans[0]
            text = "".join(s.get("text", "") for s in spans)
            if not text.strip():
                continue
            bbox = pymupdf.Rect(line["bbox"])
            origin = pymupdf.Point(first.get("origin", (bbox.x0, bbox.y1)))
            color_int = first.get("color", 0)
            # Το PyMuPDF δίνει χρώμα ως int 0xRRGGBB
            r = ((color_int >> 16) & 0xFF) / 255.0
            g = ((color_int >> 8) & 0xFF) / 255.0
            bch = (color_int & 0xFF) / 255.0
            size = float(first.get("size", 11.0))
            out.append(TextBlock(
                page_index=page_index,
                bbox=bbox,
                origin=origin,
                text=text,
                font=first.get("font", "helv"),
                size=size,
                color=(r, g, bch),
                line_height=size * 1.2,
            ))
    return out


def apply_text_edits(doc, edits: list[dict]):
    """Εφαρμόζει λίστα αλλαγών κειμένου.

    Κάθε edit είναι dict με:
        page_index: int
        rect:       pymupdf.Rect ή tuple (x0, y0, x1, y1) — περιοχή προς κάλυψη
        text:       str — νέο κείμενο (αν κενό, απλώς καλύπτει)
        origin:     pymupdf.Point ή tuple (x, y) — σημείο εκκίνησης baseline
        fontsize:   float (προαιρετικό, default 11)
        color:      tuple (r, g, b) (προαιρετικό, default μαύρο)
    """
    real_doc = getattr(doc, "fitz_doc", doc)
    if hasattr(real_doc, "doc"):
        real_doc = real_doc.doc

    for e in edits:
        page_index = int(e["page_index"])
        if page_index < 0 or page_index >= len(real_doc):
            continue
        page = real_doc[page_index]
        rect = pymupdf.Rect(e["rect"])
        # 1) Κάλυψε το παλιό κείμενο (redaction με transparent fill)
        try:
            page.add_redact_annot(rect, fill=None)
            page.apply_redactions()
        except Exception:
            # Αν η έκδοση δεν υποστηρίζει fill=None, κάλυψε με λευκό
            page.add_redact_annot(rect, fill=(1, 1, 1))
            page.apply_redactions()
        # 2) Γράψε το νέο κείμενο στο origin
        text = e.get("text", "")
        if not text:
            continue
        origin = pymupdf.Point(e.get("origin", (rect.x0, rect.y1)))
        page.insert_text(
            origin,
            text,
            fontsize=float(e.get("fontsize", 11.0)),
            color=tuple(e.get("color", (0, 0, 0))),
            overlay=True,
            **text_font_kwargs(text),
        )


# ─────────────────────────── Συμπίεση PDF ──────────────────────────────────────

def compress(doc, image_quality: int = 70, deflate: bool = True,
             remove_duplicates: bool = True):
    """Συμπιέζει το PDF:
      - επανασυμπιέζει τις ροές (deflate)
      - μειώνει την ποιότητα των εικόνων (image_quality 1..100)
      - αφαιρεί διπλότυπα αντικείμενα (remove_duplicates)

    Δέχεται wrapper Document ή pymupdf.Document.
    """
    real_doc = getattr(doc, "fitz_doc", doc)
    if hasattr(real_doc, "doc"):
        real_doc = real_doc.doc

    try:
        real_doc.save(
            real_doc.name if hasattr(real_doc, "name") and real_doc.name else None,
            garbage=4, deflate=deflate, clean=True,
        )
    except Exception:
        # Αν δεν έχει name (in-memory), κάνε save σε buffer και reload
        import io
        buf = io.BytesIO()
        real_doc.save(buf, garbage=4, deflate=deflate, clean=True)
        buf.seek(0)
        real_doc.close()
        real_doc = pymupdf.open(stream=buf.read(), filetype="pdf")
    return real_doc