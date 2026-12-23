# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Page-level PDF operations: rotate, reorder, split, extract, merge, insert, crop, resize."""

from __future__ import annotations

from pathlib import Path

import pymupdf

_A4_WIDTH, _A4_HEIGHT = 595, 842
_BOXES = ("TrimBox", "ArtBox", "BleedBox")


def rotate_pages(doc: pymupdf.Document, angle: int, page_indices: list[int] | None = None) -> None:
    """Add ``angle`` degrees (multiple of 90) to the rotation of the given pages (None = all)."""
    if angle % 90 != 0:
        raise ValueError("angle must be a multiple of 90")
    indices = range(len(doc)) if page_indices is None else page_indices
    for i in indices:
        page = doc[i]
        page.set_rotation((page.rotation + angle) % 360)


def invert_pages(doc: pymupdf.Document) -> pymupdf.Document:
    """Return a new document with the pages in reverse order."""
    new = pymupdf.open()
    if len(doc):
        new.insert_pdf(doc, from_page=len(doc) - 1, to_page=0)
    return new


def split_pdf(doc: pymupdf.Document, output_dir: Path) -> list[Path]:
    """Write each page as ``page_N.pdf`` (1-based) into ``output_dir``; return the paths."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for i in range(len(doc)):
        single = pymupdf.open()
        single.insert_pdf(doc, from_page=i, to_page=i)
        path = output_dir / f"page_{i + 1}.pdf"
        single.save(path)
        single.close()
        paths.append(path)
    return paths


def extract_pages(doc: pymupdf.Document, page_indices: list[int]) -> pymupdf.Document:
    """Return a new document with the selected pages, in original document order."""
    wanted = sorted({i for i in page_indices if 0 <= i < len(doc)})
    new = pymupdf.open()
    for i in wanted:
        new.insert_pdf(doc, from_page=i, to_page=i)
    return new


def merge_pdfs(paths: list[Path]) -> pymupdf.Document:
    """Return a new document containing all pages of the given PDFs, in order."""
    new = pymupdf.open()
    for path in paths:
        with pymupdf.open(path) as src:
            new.insert_pdf(src)
    return new


def insert_page(doc: pymupdf.Document, after_index: int, src_path: Path | None = None) -> None:
    """Insert a blank A4 page, or all pages of ``src_path``, after ``after_index`` (-1 = start)."""
    position = max(0, min(after_index + 1, len(doc)))
    if src_path is None:
        doc.new_page(pno=position, width=_A4_WIDTH, height=_A4_HEIGHT)
        return
    with pymupdf.open(src_path) as src:
        doc.insert_pdf(src, start_at=position)


def crop_page(doc: pymupdf.Document, page_index: int, rect: pymupdf.Rect) -> None:
    """Set the crop box to ``rect`` (page.rect coordinates); the media box is unchanged."""
    page = doc[page_index]
    page.set_cropbox(pymupdf.Rect(rect) * page.derotation_matrix)


def _target_size(page: pymupdf.Page, width: float, height: float, orientation: str) -> tuple[float, float]:
    """Return (w, h) honouring ``orientation``; "auto" follows the page's visual orientation."""
    short, long_ = min(width, height), max(width, height)
    if orientation == "portrait":
        landscape = False
    elif orientation == "landscape":
        landscape = True
    else:
        landscape = page.rect.width > page.rect.height
    return (long_, short) if landscape else (short, long_)


def _fmt(v: float) -> str:
    return f"{v:.4f}".rstrip("0").rstrip(".") or "0"


def _pdf_box(doc: pymupdf.Document, page: pymupdf.Page, key: str) -> pymupdf.Rect | None:
    """Return a raw (bottom-left origin) box of the page, or None if it has none."""
    kind, value = doc.xref_get_key(page.xref, key)
    if kind != "array":
        return None
    nums = [float(n) for n in value.strip("[]").split()]
    if len(nums) != 4:
        return None
    rect = pymupdf.Rect(nums)
    rect.normalize()
    return rect


def set_page_size(doc: pymupdf.Document, page_index: int, width: float, height: float) -> None:
    """Resize the page to width x height without scaling; keeps the visual top-left fixed."""
    page = doc[page_index]
    media = _pdf_box(doc, page, "MediaBox") or pymupdf.Rect(page.mediabox)
    crop = _pdf_box(doc, page, "CropBox")
    vis = pymupdf.Rect(media) if crop is None else (crop & media)
    if vis.is_empty:
        vis = media
    rot = page.rotation % 360
    # Map visual offsets (measured from the visual top-left) to raw PDF coordinates.
    if rot == 0:
        origin, ux, uy = (vis.x0, vis.y1), (1, 0), (0, -1)
    elif rot == 90:
        origin, ux, uy = (vis.x0, vis.y0), (0, 1), (1, 0)
    elif rot == 180:
        origin, ux, uy = (vis.x1, vis.y0), (-1, 0), (0, 1)
    else:
        origin, ux, uy = (vis.x1, vis.y1), (0, -1), (-1, 0)

    def to_pdf(vx: float, vy: float) -> tuple[float, float]:
        return (origin[0] + ux[0] * vx + uy[0] * vy, origin[1] + ux[1] * vx + uy[1] * vy)

    (xa, ya), (xb, yb) = to_pdf(0, 0), to_pdf(width, height)
    arr = f"[{_fmt(min(xa, xb))} {_fmt(min(ya, yb))} {_fmt(max(xa, xb))} {_fmt(max(ya, yb))}]"
    xref = page.xref
    doc.xref_set_key(xref, "MediaBox", arr)
    doc.xref_set_key(xref, "CropBox", arr)
    for key in _BOXES:
        doc.xref_set_key(xref, key, "null")


def set_page_sizes(doc: pymupdf.Document, page_indices, width: float, height: float,
                   orientation: str = "auto") -> None:
    """Apply :func:`set_page_size` to each page with orientation-adjusted dimensions."""
    indices = range(len(doc)) if page_indices is None else page_indices
    for i in indices:
        w, h = _target_size(doc[i], width, height, orientation)
        set_page_size(doc, i, w, h)


def _remap_links(src_page: pymupdf.Page, dst_page: pymupdf.Page, scale: float, dx: float, dy: float) -> None:
    """Re-create the links of ``src_page`` on ``dst_page`` with transformed rectangles."""
    matrix = pymupdf.Matrix(scale, 0, 0, scale, dx, dy)
    for link in src_page.get_links():
        new = dict(link)
        new["from"] = pymupdf.Rect(link["from"]) * matrix
        new.pop("xref", None)
        new.pop("id", None)
        if link.get("kind") == pymupdf.LINK_GOTO and "to" in link:
            new["to"] = pymupdf.Point(link["to"])
        try:
            dst_page.insert_link(new)
        except Exception:
            continue


def resize_pages_scaled(doc: pymupdf.Document, page_indices, width: float, height: float,
                        orientation: str = "auto") -> pymupdf.Document:
    """Return a new document where the chosen pages are scaled to fit and centred on a new size."""
    selected = set(range(len(doc))) if page_indices is None else set(page_indices)
    new = pymupdf.open()
    placed: list[tuple[int, float, float, float]] = []
    for i in range(len(doc)):
        src_page = doc[i]
        if i not in selected:
            new.insert_pdf(doc, from_page=i, to_page=i)
            continue
        src = src_page.rect
        tw, th = _target_size(src_page, width, height, orientation)
        scale = min(tw / src.width, th / src.height)
        sw, sh = src.width * scale, src.height * scale
        dx, dy = (tw - sw) / 2, (th - sh) / 2
        dst = new.new_page(width=tw, height=th)
        dst.show_pdf_page(pymupdf.Rect(dx, dy, dx + sw, dy + sh), doc, i)
        placed.append((i, scale, dx - src.x0 * scale, dy - src.y0 * scale))
    # Links are added last so internal GOTO targets (other pages) already exist.
    for i, scale, dx, dy in placed:
        _remap_links(doc[i], new[i], scale, dx, dy)
    return new
