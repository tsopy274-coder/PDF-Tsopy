# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Conversion operations: PDF to images/Word/Excel/PowerPoint/Markdown,
images to PDF, and Office documents to PDF.

Page indices are 0-based in code; user-facing page ranges are 1-based.
No function modifies the ``doc`` it receives.
"""
from __future__ import annotations

import logging
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    import pymupdf

IMAGE_FORMATS: dict[str, tuple[str, str]] = {
    "png": ("PNG", ".png"),
    "jpg": ("JPEG", ".jpg"),
    "webp": ("WEBP", ".webp"),
    "tiff": ("TIFF", ".tiff"),
    "bmp": ("BMP", ".bmp"),
}
_FORMAT_ALIASES = {"jpeg": "jpg", "tif": "tiff"}
MAX_EXPORT_PIXELS: int = 250_000_000


def _image_format(fmt: str) -> tuple[str, str]:
    """Resolve a format key/alias (case-insensitive) to (PIL name, extension)."""
    key = str(fmt).strip().lower().lstrip(".")
    key = _FORMAT_ALIASES.get(key, key)
    if key not in IMAGE_FORMATS:
        raise ValueError(f"Unknown image format: {fmt!r}")
    return IMAGE_FORMATS[key]


def _ensure_parent(path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------
# Office -> PDF
# --------------------------------------------------------------------------

def detect_office_engine() -> str | None:
    """Return "word", "libreoffice" or None depending on what is installed."""
    if sys.platform == "win32":
        try:
            import winreg  # type: ignore

            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "Word.Application"):
                return "word"
        except Exception:
            pass
    return "libreoffice" if _find_soffice() else None


def _find_soffice() -> str | None:
    for name in ("soffice", "libreoffice"):
        found = shutil.which(name)
        if found:
            return found
    candidates: list[Path] = []
    if sys.platform == "win32":
        for var in ("ProgramFiles", "ProgramFiles(x86)"):
            base = os.environ.get(var)
            if base:
                candidates.append(Path(base) / "LibreOffice" / "program" / "soffice.exe")
        candidates.append(Path("C:/Program Files/LibreOffice/program/soffice.exe"))
        candidates.append(Path("C:/Program Files (x86)/LibreOffice/program/soffice.exe"))
    else:
        candidates += [
            Path("/usr/bin/soffice"),
            Path("/usr/local/bin/soffice"),
            Path("/opt/libreoffice/program/soffice"),
            Path("/Applications/LibreOffice.app/Contents/MacOS/soffice"),
        ]
    for c in candidates:
        if c.exists():
            return str(c)
    return None


def office_to_pdf(input_path: Path, output_path: Path) -> Path:
    """Convert an Office document to PDF using Word or LibreOffice."""
    input_path, output_path = Path(input_path), Path(output_path)
    if not input_path.exists():
        raise FileNotFoundError(str(input_path))
    engine = detect_office_engine()
    if engine is None:
        raise RuntimeError("No office engine found (install Microsoft Word or LibreOffice)")
    _ensure_parent(output_path)
    if engine == "word":
        import docx2pdf  # type: ignore

        docx2pdf.convert(str(input_path), str(output_path))
        return output_path
    soffice = _find_soffice()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", tmp, str(input_path)],
            check=True, timeout=180, capture_output=True,
        )
        produced = Path(tmp) / (input_path.stem + ".pdf")
        if not produced.exists():
            pdfs = list(Path(tmp).glob("*.pdf"))
            if not pdfs:
                raise RuntimeError("LibreOffice did not produce a PDF")
            produced = pdfs[0]
        if output_path.exists():
            output_path.unlink()
        shutil.move(str(produced), str(output_path))
    return output_path


# --------------------------------------------------------------------------
# Images
# --------------------------------------------------------------------------

def _pix_to_image(pix, grayscale: bool = False):
    from PIL import Image

    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    return img.convert("L") if grayscale else img


def _save_image(img, path: Path, pil_fmt: str, quality: int = 90, dpi: int | None = None) -> None:
    kwargs: dict = {}
    if dpi:
        kwargs["dpi"] = (dpi, dpi)
    if pil_fmt == "JPEG":
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        kwargs.update(quality=int(quality), optimize=True)
    elif pil_fmt == "PNG":
        kwargs.update(optimize=True)
    elif pil_fmt == "TIFF":
        kwargs.update(compression="tiff_lzw")
    elif pil_fmt == "WEBP":
        kwargs.update(quality=int(quality), method=4)
        kwargs.pop("dpi", None)
    elif pil_fmt == "BMP":
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
    img.save(path, format=pil_fmt, **kwargs)


def to_images(doc: "pymupdf.Document", output_dir: Path, zoom: float = 2.0,
              fmt: str = "png") -> list[Path]:
    """Render every page at ``zoom`` into ``output_dir/page_N.ext``."""
    import pymupdf

    pil_fmt, ext = _image_format(fmt)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    mat = pymupdf.Matrix(zoom, zoom)
    paths: list[Path] = []
    for i in range(doc.page_count):
        pix = doc[i].get_pixmap(matrix=mat, alpha=False)
        path = output_dir / f"page_{i + 1}{ext}"
        _save_image(_pix_to_image(pix), path, pil_fmt, dpi=int(round(72 * zoom)))
        paths.append(path)
    return paths


def planned_image_paths(page_count: int, indices, output_dir: Path, prefix: str,
                        fmt: str) -> list[Path]:
    """File paths ``export_images`` would write for the given 0-based indices."""
    _, ext = _image_format(fmt)
    idx = range(page_count) if indices is None else indices
    return [Path(output_dir) / f"{prefix}_{int(i) + 1:03d}{ext}" for i in idx]


def export_images(doc, output_dir: Path, fmt: str = "png", dpi: int = 150, pages=None,
                  quality: int = 90, prefix: str = "page", grayscale: bool = False,
                  progress_cb=None, cancel_cb=None) -> list[Path]:
    """Export selected pages (0-based ``pages``, None = all) as images."""
    import pymupdf

    pil_fmt, _ = _image_format(fmt)
    indices = list(range(doc.page_count)) if pages is None else [int(p) for p in pages]
    for i in indices:
        if i < 0 or i >= doc.page_count:
            raise IndexError(f"page {i + 1} not in document")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    targets = planned_image_paths(doc.page_count, indices, output_dir, prefix, fmt)
    scale = dpi / 72
    mat = pymupdf.Matrix(scale, scale)
    total = len(indices)
    written: list[Path] = []
    for done, (i, path) in enumerate(zip(indices, targets), start=1):
        if cancel_cb is not None and cancel_cb():
            from pdf_tsopy.operations.ocr import OcrCancelled

            raise OcrCancelled()
        page = doc[i]
        w = math.ceil(page.rect.width * scale - 1e-6)
        h = math.ceil(page.rect.height * scale - 1e-6)
        if w * h > MAX_EXPORT_PIXELS:
            raise ValueError(f"Page {i + 1}: {w} × {h} px — too large. Lower the resolution (DPI).")
        pix = page.get_pixmap(matrix=mat, alpha=False)
        _save_image(_pix_to_image(pix, grayscale), path, pil_fmt, quality=quality, dpi=int(round(dpi)))
        del pix
        written.append(path)
        if progress_cb is not None:
            progress_cb(done, total, f"{done} / {total}")
    return written


def image_to_pdf(image_paths: list[Path], output_path: Path) -> Path:
    """Build a PDF with one A4 portrait page per image (fit, centred)."""
    import pymupdf
    from PIL import Image, ImageOps

    if not image_paths:
        raise ValueError("No images given")
    pw, ph = 595, 842
    out = pymupdf.open()
    try:
        for p in image_paths:
            with Image.open(p) as im:
                im = ImageOps.exif_transpose(im)
                has_alpha = im.mode in ("RGBA", "LA", "PA") or (
                    im.mode == "P" and "transparency" in im.info)
                if has_alpha:
                    rgba = im.convert("RGBA")
                    bg = Image.new("RGB", rgba.size, (255, 255, 255))
                    bg.paste(rgba, mask=rgba.getchannel("A"))
                    im = bg
                else:
                    im = im.convert("RGB")
                buf = BytesIO()
                im.save(buf, format="PNG")
                w, h = im.size
            s = min(pw / w, ph / h)
            iw, ih = w * s, h * s
            x0, y0 = (pw - iw) / 2, (ph - ih) / 2
            page = out.new_page(width=pw, height=ph)
            page.insert_image(pymupdf.Rect(x0, y0, x0 + iw, y0 + ih), stream=buf.getvalue())
        output_path = Path(output_path)
        _ensure_parent(output_path)
        out.save(str(output_path), garbage=4, deflate=True)
    finally:
        out.close()
    return output_path


# --------------------------------------------------------------------------
# Page ranges
# --------------------------------------------------------------------------

def parse_page_ranges(text: str, page_count: int) -> list[int]:
    """Parse "1-3,5,7-" style 1-based ranges into sorted 0-based indices."""
    cleaned = re.sub(r"\s+", "", text or "")
    if not cleaned:
        raise ValueError("Empty page range")
    result: set[int] = set()
    for item in cleaned.split(","):
        m = re.fullmatch(r"(\d+)(?:(-)(\d*))?", item) or re.fullmatch(r"()(-)(\d+)", item)
        if not item or not m:
            raise ValueError(f"Invalid page range: {item!r}")
        a_s, dash, b_s = m.group(1), m.group(2), m.group(3)
        if not dash:
            a = b = int(a_s)
        else:
            a = int(a_s) if a_s else 1
            b = int(b_s) if b_s else page_count
        if a < 1 or b < 1:
            raise ValueError("Page numbers start at 1")
        if a > page_count or b > page_count:
            raise ValueError(f"Page out of range (document has {page_count} pages)")
        if a > b:
            raise ValueError(f"Invalid range: {item!r}")
        result.update(range(a - 1, b))
    return sorted(result)


# --------------------------------------------------------------------------
# OCR text helpers
# --------------------------------------------------------------------------

_INVISIBLE_TR = re.compile(rb"(?<![\w.])3\s+Tr(?![\w])")


def _page_streams(page) -> list[int]:
    try:
        return list(page.get_contents())
    except Exception:
        return []


def _has_ocr_text(page: "pymupdf.Page") -> bool:
    """True if the page draws text in invisible mode (render mode 3)."""
    doc = page.parent
    for xref in _page_streams(page):
        try:
            data = doc.xref_stream(xref) or b""
        except Exception:
            continue
        if _INVISIBLE_TR.search(data):
            return True
    return False


def _reveal_ocr_text(doc: "pymupdf.Document") -> int:
    """Make invisible (mode 3) text visible (mode 0); return pages changed."""
    changed = 0
    for page in doc:
        page_changed = False
        for xref in _page_streams(page):
            try:
                data = doc.xref_stream(xref) or b""
            except Exception:
                continue
            new, n = _INVISIBLE_TR.subn(b"0 Tr", data)
            if n:
                doc.update_stream(xref, new)
                page_changed = True
        changed += page_changed
    return changed


# --------------------------------------------------------------------------
# Word
# --------------------------------------------------------------------------

def to_word(doc: "pymupdf.Document", src_path: Path, output_path: Path) -> Path:
    """Convert to .docx via pdf2docx on a temporary copy (``src_path`` unused)."""
    import pymupdf
    from pdf2docx import Converter

    output_path = Path(output_path)
    _ensure_parent(output_path)
    tmp = Path(tempfile.mkdtemp(prefix="pdftsopy_word_"))
    loggers = [logging.getLogger("pdf2docx"), logging.getLogger()]
    old_levels = [lg.level for lg in loggers]
    try:
        tmp_pdf = tmp / "copy.pdf"
        doc.save(str(tmp_pdf))
        with pymupdf.open(str(tmp_pdf)) as copy:
            if any(_has_ocr_text(p) for p in copy):
                _reveal_ocr_text(copy)
                revealed = tmp / "revealed.pdf"
                copy.save(str(revealed))
                tmp_pdf = revealed
        for lg in loggers:
            lg.setLevel(logging.WARNING)
        cv = Converter(str(tmp_pdf))
        try:
            cv.convert(str(output_path))
        finally:
            cv.close()
    finally:
        for lg, lvl in zip(loggers, old_levels):
            lg.setLevel(lvl)
        shutil.rmtree(tmp, ignore_errors=True)
    return output_path


# --------------------------------------------------------------------------
# Excel
# --------------------------------------------------------------------------

def _clean_rows(rows) -> list[list[str]]:
    return [["" if c is None else str(c) for c in row] for row in rows]


class NoTextError(ValueError):
    """Όλες οι σελίδες είναι εικόνες: δεν υπάρχει κείμενο για το Excel."""


def _write_ocr_rows(ws, rows) -> int:
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    from pdf_tsopy.operations.excel_layout import clean, decimal_mark, to_number

    rows = [[clean(c) for c in row] for row in _clean_rows(rows)]
    mark = decimal_mark(c for row in rows for c in row)
    widths: dict[int, int] = {}
    filled = 0
    for r, row in enumerate(rows, start=1):
        for c, val in enumerate(row, start=1):
            if not val:
                continue
            cell = ws.cell(row=r, column=c)
            num = to_number(val, mark)
            if num:
                cell.value, cell.number_format = num
            else:
                cell.value = val
                cell.data_type = "s"
            filled += 1
            if r == 1:
                cell.font = Font(bold=True)
            widths[c] = max(widths.get(c, 0), max(len(x) for x in val.split("\n")))
    for c, w in widths.items():
        ws.column_dimensions[get_column_letter(c)].width = min(w + 2, 60)
    return filled


def to_excel(doc: "pymupdf.Document", output_path: Path,
             ocr_tables: dict[int, list[list[str]]] | None = None) -> Path:
    """Όλο το κείμενο σε κελιά, ένα φύλλο «Page N» ανά σελίδα. Οι αριθμοί γράφονται ως αριθμοί."""
    import pdfplumber
    import pymupdf
    from openpyxl import Workbook

    from pdf_tsopy.operations.excel_layout import write_sheet

    ocr_tables = ocr_tables or {}
    wb = Workbook()
    default = wb.active
    filled = 0
    with pymupdf.open("pdf", doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_NONE)) as copy:
        for p in copy:
            if p.rotation:
                p.remove_rotation()
        with pdfplumber.open(BytesIO(copy.tobytes())) as pdf:
            for i in range(copy.page_count):
                ws = wb.create_sheet(f"Page {i + 1}")
                if i in ocr_tables:
                    filled += _write_ocr_rows(ws, ocr_tables[i])
                else:
                    filled += write_sheet(ws, copy[i], pdf.pages[i])
    if not filled:
        raise NoTextError("Οι σελίδες είναι εικόνες, χωρίς κείμενο. Χρησιμοποιήστε το «OCR → Excel».\n"
                          "The pages are images, without text. Use “OCR → Excel”.")
    wb.remove(default)
    output_path = Path(output_path)
    _ensure_parent(output_path)
    wb.save(str(output_path))
    return output_path


# --------------------------------------------------------------------------
# PowerPoint
# --------------------------------------------------------------------------

def to_powerpoint(doc: "pymupdf.Document", output_path: Path, zoom: float = 1.5) -> Path:
    """One slide per page, each holding the rendered page as a picture."""
    import pymupdf
    from pptx import Presentation
    from pptx.util import Emu

    prs = Presentation()
    first = doc[0].rect if doc.page_count else pymupdf.Rect(0, 0, 595, 842)
    sw, sh = int(round(first.width * 12700)), int(round(first.height * 12700))
    prs.slide_width, prs.slide_height = Emu(sw), Emu(sh)
    layout = prs.slide_layouts[6]
    mat = pymupdf.Matrix(zoom, zoom)
    for page in doc:
        slide = prs.slides.add_slide(layout)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        pw, ph = page.rect.width * 12700, page.rect.height * 12700
        s = min(sw / pw, sh / ph)
        w, h = int(round(pw * s)), int(round(ph * s))
        if abs(w - sw) <= 1 and abs(h - sh) <= 1:
            w, h = sw, sh
        left, top = (sw - w) // 2, (sh - h) // 2
        slide.shapes.add_picture(BytesIO(pix.tobytes("png")), Emu(left), Emu(top),
                                 Emu(w), Emu(h))
    output_path = Path(output_path)
    _ensure_parent(output_path)
    prs.save(str(output_path))
    return output_path


# --------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------

def _is_bold(char) -> bool:
    name = char.get("fontname", "").lower()
    return "bold" in name or "black" in name or "heavy" in name


def _is_italic(char) -> bool:
    name = char.get("fontname", "").lower()
    return "italic" in name or "oblique" in name


def _line_text(chars: list[dict]) -> str:
    """Render one line of chars with **bold** / *italic* markers."""
    chars = sorted(chars, key=lambda c: c["x0"])
    pieces: list[tuple[str, bool, bool]] = []
    prev = None
    for ch in chars:
        t = ch["text"]
        if prev is not None and ch["x0"] - prev["x1"] > 0.25 * max(ch["size"], 1) \
                and not t.isspace() and not prev["text"].isspace():
            pieces.append((" ", False, False))
        pieces.append((t, _is_bold(ch), _is_italic(ch)))
        prev = ch
    # group by style
    runs: list[list] = []
    for t, b, i in pieces:
        if t.isspace():
            if runs and runs[-1][0] == "space":
                continue
            runs.append(["space", " ", False, False])
            continue
        if runs and runs[-1][0] == "text" and (runs[-1][2], runs[-1][3]) == (b, i):
            runs[-1][1] += t
        elif runs and runs[-1][0] == "space" and len(runs) > 1 and runs[-2][0] == "text" \
                and (runs[-2][2], runs[-2][3]) == (b, i) and runs[-1][1] == " ":
            # same style across a single space: merge so markers wrap whole phrase
            runs.pop()
            runs[-1][1] += " " + t
        else:
            runs.append(["text", t, b, i])
    out = []
    for kind, text, b, i in runs:
        if kind == "space":
            out.append(" ")
            continue
        if i:
            text = f"*{text}*"
        if b:
            text = f"**{text}**"
        out.append(text)
    return "".join(out).strip()


def _md_table(rows) -> str:
    rows = _clean_rows(rows)
    rows = [r for r in rows if any(c.strip() for c in r)] or rows
    if not rows:
        return ""
    n = max(len(r) for r in rows)

    def cell(c: str) -> str:
        return re.sub(r"\s*\n\s*", " ", c).replace("|", "\\|").strip()

    def fmt(r) -> str:
        r = list(r) + [""] * (n - len(r))
        return "| " + " | ".join(cell(c) for c in r) + " |"

    lines = [fmt(rows[0]), "| " + " | ".join(["---"] * n) + " |"]
    lines += [fmt(r) for r in rows[1:]]
    return "\n".join(lines)


_BULLET_RE = re.compile(r"^(?:\*{0,2})\s*(?:[•·●▪‣◦\-–*]|\d+[.)])\s")


def _page_blocks(page, body: float) -> list[str]:
    tables = page.find_tables()
    boxes = [t.bbox for t in tables]

    def in_table(ch) -> bool:
        cx, cy = (ch["x0"] + ch["x1"]) / 2, (ch["top"] + ch["bottom"]) / 2
        return any(b[0] - 1 <= cx <= b[2] + 1 and b[1] - 1 <= cy <= b[3] + 1 for b in boxes)

    chars = [c for c in page.chars if not in_table(c)]
    chars.sort(key=lambda c: (c["top"], c["x0"]))
    lines: list[list[dict]] = []
    for ch in chars:
        if lines:
            ref = lines[-1]
            mid = sum((c["top"] + c["bottom"]) / 2 for c in ref) / len(ref)
            if abs((ch["top"] + ch["bottom"]) / 2 - mid) < 0.5 * max(ch["size"], 1):
                ref.append(ch)
                continue
        lines.append([ch])

    items: list[tuple[float, str, str, float, float]] = []  # top, kind, text, size, bottom
    for ln in lines:
        text = _line_text(ln)
        if not text.strip("* "):
            continue
        size = max(c["size"] for c in ln)
        top = min(c["top"] for c in ln)
        bottom = max(c["bottom"] for c in ln)
        if size >= 1.7 * body:
            kind, text = "h1", "# " + text
        elif size >= 1.35 * body:
            kind, text = "h2", "## " + text
        elif size >= 1.15 * body:
            kind, text = "h3", "### " + text
        elif _BULLET_RE.match(text):
            kind = "bullet"
        else:
            kind = "p"
        items.append((top, kind, text, size, bottom))
    for t in tables:
        md = _md_table(t.extract())
        if md:
            items.append((t.bbox[1], "table", md, body, t.bbox[3]))
    items.sort(key=lambda x: x[0])

    blocks: list[str] = []
    cur: list[str] = []
    prev = None
    for top, kind, text, size, bottom in items:
        new_block = prev is None or kind != prev[1] or kind in ("h1", "h2", "h3", "table") \
            or top - prev[4] > 0.8 * size
        if new_block and cur:
            blocks.append("\n".join(cur))
            cur = []
        cur.append(text)
        prev = (top, kind, text, size, bottom)
    if cur:
        blocks.append("\n".join(cur))
    return blocks


def to_markdown(doc: "pymupdf.Document", output_path: Path) -> Path:
    """Export text, headings, emphasis and ruled tables as Markdown."""
    import pdfplumber

    with pdfplumber.open(BytesIO(doc.tobytes())) as pdf:
        counts: Counter = Counter()
        for page in pdf.pages:
            for ch in page.chars:
                if not ch["text"].isspace():
                    counts[round(ch["size"], 1)] += 1
        body = counts.most_common(1)[0][0] if counts else 12.0
        pages_md = ["\n\n".join(_page_blocks(page, body)) for page in pdf.pages]
    text = "\n\n---\n\n".join(pages_md).strip("\n") + "\n"
    output_path = Path(output_path)
    _ensure_parent(output_path)
    output_path.write_text(text, encoding="utf-8")
    return output_path
