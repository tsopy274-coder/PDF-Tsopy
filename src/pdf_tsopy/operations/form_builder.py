# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
operations/forms.py — Δημιουργία φορμών (AcroForm) + προετοιμασία αποστολής για υπογραφή.

Όλες οι συναρτήσεις δουλεύουν πάνω σε bytes PDF και επιστρέφουν νέα bytes.
Το ανοιχτό έγγραφο ΔΕΝ αλλάζει — ο χρήστης αποθηκεύει ως νέο αρχείο.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

import pymupdf

KIND_TEXT = "text"
KIND_MULTILINE = "multiline"
KIND_CHECKBOX = "checkbox"
KIND_DROPDOWN = "dropdown"
KIND_SIGNATURE = "signature"
KINDS = (KIND_TEXT, KIND_MULTILINE, KIND_CHECKBOX, KIND_DROPDOWN, KIND_SIGNATURE)

_BORDER = (0.20, 0.30, 0.60)
_FILL = (0.93, 0.96, 1.00)
_FILL_SIGN = (1.00, 0.97, 0.85)


@dataclass
class FieldSpec:
    kind: str
    name: str
    page: int                                   # 0-based
    rect: tuple[float, float, float, float]     # συντεταγμένες όπως φαίνεται η σελίδα (x0, y0, x1, y1)
    label: str = ""
    options: list[str] = field(default_factory=list)
    required: bool = False
    fontsize: float = 11.0


def default_size(kind: str) -> tuple[float, float]:
    """Προεπιλεγμένο (πλάτος, ύψος) σε points όταν ο χρήστης κάνει απλό κλικ."""
    return {
        KIND_TEXT: (160.0, 20.0),
        KIND_MULTILINE: (240.0, 70.0),
        KIND_CHECKBOX: (14.0, 14.0),
        KIND_DROPDOWN: (160.0, 20.0),
        KIND_SIGNATURE: (180.0, 50.0),
    }.get(kind, (160.0, 20.0))


def find_font() -> str | None:
    """Γραμματοσειρά με ελληνικά για τις ετικέτες (η 'helv' δεν έχει ελληνικά)."""
    cands: list[Path] = []
    windir = os.environ.get("WINDIR", r"C:\Windows")
    for n in ("arial.ttf", "segoeui.ttf", "calibri.ttf", "tahoma.ttf"):
        cands.append(Path(windir) / "Fonts" / n)
    bases = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bases.append(Path(meipass) / "fonts")
    bases.append(Path(__file__).resolve().parents[3] / "fonts")
    bases.append(Path.cwd() / "fonts")
    for b in bases:
        if b.is_dir():
            ttfs = sorted(b.glob("*.ttf"))
            ttfs.sort(key=lambda p: (0 if any(k in p.name.lower() for k in ("dejavu", "noto", "arial", "liberation")) else 1, p.name))
            cands.extend(ttfs)
    cands += [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/dejavu/DejaVuSans.ttf"),
    ]
    for c in cands:
        try:
            if c.is_file():
                return str(c)
        except OSError:
            continue
    return None


def _unique_names(specs: list[FieldSpec], existing: set[str]) -> list[str]:
    used = set(existing)
    out = []
    for s in specs:
        base = (s.name or "field").strip() or "field"
        name, i = base, 2
        while name in used:
            name = f"{base}_{i}"
            i += 1
        used.add(name)
        out.append(name)
    return out


def _norm_rect(r) -> pymupdf.Rect:
    rr = pymupdf.Rect(r)
    rr.normalize()
    return rr


def existing_field_names(doc: pymupdf.Document) -> set[str]:
    names: set[str] = set()
    for page in doc:
        for w in page.widgets() or []:
            if w.field_name:
                names.add(w.field_name)
    return names


def has_signature_field(pdf_bytes: bytes) -> bool:
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        for page in doc:
            for w in page.widgets() or []:
                if w.field_type == pymupdf.PDF_WIDGET_TYPE_SIGNATURE:
                    return True
        return False
    finally:
        doc.close()


def apply_fields(pdf_bytes: bytes, specs: list[FieldSpec]) -> bytes:
    """Προσθέτει τα πεδία στο PDF και επιστρέφει τα νέα bytes."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        names = _unique_names(specs, existing_field_names(doc))
        font_path = find_font()
        for spec, name in zip(specs, names):
            if spec.page < 0 or spec.page >= len(doc):
                continue
            page = doc[spec.page]
            vis = _norm_rect(spec.rect)
            raw = _norm_rect(vis * page.derotation_matrix)

            w = pymupdf.Widget()
            w.field_name = name
            w.rect = raw
            w.border_color = _BORDER
            w.fill_color = _FILL_SIGN if spec.kind == KIND_SIGNATURE else _FILL
            w.border_width = 1
            flags = 0
            if spec.required:
                flags |= pymupdf.PDF_FIELD_IS_REQUIRED

            if spec.kind == KIND_TEXT:
                w.field_type = pymupdf.PDF_WIDGET_TYPE_TEXT
                w.text_fontsize = spec.fontsize
            elif spec.kind == KIND_MULTILINE:
                w.field_type = pymupdf.PDF_WIDGET_TYPE_TEXT
                w.text_fontsize = spec.fontsize
                flags |= pymupdf.PDF_TX_FIELD_IS_MULTILINE
            elif spec.kind == KIND_CHECKBOX:
                w.field_type = pymupdf.PDF_WIDGET_TYPE_CHECKBOX
                w.field_value = False
            elif spec.kind == KIND_DROPDOWN:
                w.field_type = pymupdf.PDF_WIDGET_TYPE_COMBOBOX
                w.choice_values = [o for o in spec.options if o] or [""]
                w.text_fontsize = spec.fontsize
            elif spec.kind == KIND_SIGNATURE:
                w.field_type = pymupdf.PDF_WIDGET_TYPE_SIGNATURE
            else:
                continue
            if flags:
                w.field_flags = flags
            page.add_widget(w)

            if spec.label and page.rotation == 0:
                _draw_label(page, vis, spec.label, font_path)
        return doc.tobytes(garbage=3, deflate=True)
    finally:
        doc.close()


def _draw_label(page: pymupdf.Page, vis: pymupdf.Rect, text: str, font_path: str | None) -> None:
    size = 9
    x = vis.x0
    y = vis.y0 - 3
    if y < size + 2:                      # δεν χωράει πάνω → βάλε το κάτω από το πεδίο
        y = vis.y1 + size + 2
    kwargs = dict(fontsize=size, color=(0, 0, 0))
    if font_path:
        kwargs.update(fontname="TsopyLbl", fontfile=font_path)
    else:
        kwargs.update(fontname="helv")
    page.insert_text((x, y), text, **kwargs)


def signature_spec_for_last_page(pdf_bytes: bytes, label: str) -> FieldSpec:
    """Πεδίο υπογραφής κάτω δεξιά στην τελευταία σελίδα (στις συντεταγμένες που φαίνεται η σελίδα)."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        idx = len(doc) - 1
        r = doc[idx].rect
        w, h = default_size(KIND_SIGNATURE)
        x1 = r.x1 - 40
        y1 = r.y1 - 40
        return FieldSpec(KIND_SIGNATURE, "signature", idx, (x1 - w, y1 - h, x1, y1), label=label)
    finally:
        doc.close()


# ── Αποστολή για υπογραφή ─────────────────────────────────────────────────

def build_mailto(to: str, subject: str, body: str) -> str:
    return "mailto:%s?subject=%s&body=%s" % (
        quote(to.strip(), safe="@,;"), quote(subject, safe=""), quote(body, safe=""))


def try_outlook(to: str, subject: str, body: str, attachment: str) -> bool:
    """Ανοίγει νέο μήνυμα στο Outlook (classic) με το PDF συνημμένο. ΔΕΝ το στέλνει."""
    if sys.platform != "win32":
        return False
    try:
        import win32com.client  # type: ignore
        outlook = win32com.client.Dispatch("Outlook.Application")
        mail = outlook.CreateItem(0)
        mail.To = to
        mail.Subject = subject
        mail.Body = body
        mail.Attachments.Add(str(attachment))
        mail.Display(True)
        return True
    except Exception:
        return False


def reveal_in_explorer(path: str) -> None:
    if sys.platform == "win32":
        import subprocess
        try:
            subprocess.Popen(["explorer", "/select,", str(Path(path))])
        except Exception:
            pass
