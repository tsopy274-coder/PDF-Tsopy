# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
ocr_fix.py — Συνδέει το παράθυρο «OCR — Αναζητήσιμο» με το ενσωματωμένο OCR.

Το παράθυρο (ui/ocr_dialog) έψαχνε μόνο ocrmypdf / pytesseract, που δεν
υπάρχουν στο build, και έβγαζε «Δεν βρέθηκε μηχανή OCR». Το PDF-Tsopy όμως
έχει δικό του OCR (operations/ocr.py: RapidOCR + ONNX, ελληνικό μοντέλο,
χωρίς internet). Εδώ αντικαθιστούμε τη μέθοδο _try_run_ocr του παραθύρου
ώστε να χρησιμοποιεί αυτό, μόνο για το εύρος σελίδων που διάλεξε ο χρήστης.

- Η αναγνώριση τρέχει σε δεύτερο νήμα, ώστε το παράθυρο να μην «παγώνει»
  («Δεν αποκρίνεται»). Το PDF το αγγίζει μόνο το κύριο νήμα.
- Οι θέσεις του κειμένου υπολογίζονται από το πραγματικό μέγεθος της εικόνας,
  όποιο DPI κι αν έχει επιλεγεί (300–600).
- Το κείμενο μπαίνει αόρατο (render_mode=3) με γραμματοσειρά που έχει ελληνικά.
"""
from __future__ import annotations

import os
from pathlib import Path
from pdf_tsopy.messages import msg as _msg

_FONT_NAME = "tsopyocr"
_engine = None  # φορτώνεται μία φορά ανά εκκίνηση της εφαρμογής


def _unicode_font() -> str | None:
    """Γραμματοσειρά με ελληνικά: πρώτα των Windows, μετά του φακέλου fonts της εφαρμογής."""
    windir = os.environ.get("WINDIR", r"C:\Windows")
    for name in ("arial.ttf", "segoeui.ttf", "tahoma.ttf", "calibri.ttf"):
        p = Path(windir) / "Fonts" / name
        if p.is_file():
            return str(p)
    try:
        import sys
        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
        for p in sorted((base / "fonts").glob("*.ttf")):
            return str(p)
    except Exception:
        pass
    return None


def _in_background(fn):
    """Τρέχει fn() σε QThread και περιμένει χωρίς να παγώνει το παράθυρο."""
    from PyQt6.QtCore import QEventLoop, QThread

    class _Worker(QThread):
        def __init__(self):
            super().__init__()
            self.result = None
            self.error = None

        def run(self):
            try:
                self.result = fn()
            except BaseException as e:  # περνάει στο κύριο νήμα
                self.error = e

    w = _Worker()
    loop = QEventLoop()
    w.finished.connect(loop.quit)
    w.start()
    loop.exec()
    w.wait()
    if w.error is not None:
        raise w.error
    return w.result


def ocr_pages(doc, page_from: int, page_to: int, progress=None) -> int:
    """OCR στις σελίδες page_from..page_to (1-based). Επιστρέφει πόσες σελίδες πέρασαν OCR."""
    global _engine
    import pymupdf
    from pdf_tsopy.operations import ocr as _ocr

    n = len(doc)
    first = max(1, int(page_from or 1))
    last = min(n, int(page_to or n))
    total = last - first + 1
    fontfile = _unicode_font()
    done = 0
    for k, pno in enumerate(range(first - 1, last)):
        if progress:
            progress(k, total)
        page = doc[pno]
        try:
            if page.get_text().strip():
                continue  # έχει ήδη κείμενο
        except Exception:
            pass
        if _engine is None:
            _engine = _in_background(_ocr._get_ocr_engine)  # σηκώνει OcrModelsMissingError αν λείπουν μοντέλα
        img = _ocr._page_to_pil(page)                      # κύριο νήμα: μόνο εδώ διαβάζεται το PDF
        zoom = img.width / float(page.rect.width or 1)     # σωστή κλίμακα για κάθε DPI
        engine = _engine
        items = _in_background(lambda: _ocr._ocr_image(engine, img))
        for item in items or []:
            text = (item.get("text") or "").strip()
            if not text:
                continue
            rect = _ocr._bbox_to_pdf_rect(item["bbox"], zoom)
            fontsize = max(6.0, rect.height * 0.7)
            point = pymupdf.Point(rect.x0, rect.y1 - rect.height * 0.2)
            try:
                if fontfile:
                    page.insert_text(point, text, fontsize=fontsize, fontname=_FONT_NAME,
                                     fontfile=fontfile, render_mode=3, overlay=True)
                else:
                    page.insert_text(point, text, fontsize=fontsize, render_mode=3, overlay=True)
            except Exception:
                continue
        done += 1
    if progress:
        progress(total, total)
    return done


def _try_run_ocr(self, opts):
    """Αντικατάσταση της OCRDialog._try_run_ocr. Τα σφάλματα φτάνουν στο _on_run και εμφανίζονται."""
    from PyQt6.QtWidgets import QApplication, QPushButton

    if getattr(self, "_tsopy_ocr_busy", False):
        raise RuntimeError(_msg("Το OCR τρέχει ήδη."))
    self._tsopy_ocr_busy = True
    buttons = self.findChildren(QPushButton)
    for b in buttons:
        b.setEnabled(False)

    def _progress(i, total):
        try:
            bar = getattr(self, "progress", None)
            if bar is not None and hasattr(bar, "setRange"):
                bar.setRange(0, max(1, total))
                bar.setValue(i)
            QApplication.processEvents()
        except Exception:
            pass

    try:
        n = len(self.doc)
        count = ocr_pages(self.doc, opts.get("page_from", 1), opts.get("page_to", n), _progress)
        self.result = count
        return True
    finally:
        self._tsopy_ocr_busy = False
        for b in buttons:
            try:
                b.setEnabled(True)
            except Exception:
                pass


# --- Εμφάνιση: χρώμα στο «Όλες οι σελίδες» και γκρι στα κλειδωμένα «Από – Έως» ---
_CHECK_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 18 18">'
    '<path d="M4 9.5l3.2 3.2L14 5.8" fill="none" stroke="#ffffff" stroke-width="2.6" '
    'stroke-linecap="round" stroke-linejoin="round"/></svg>'
)


def _check_icon_path() -> str | None:
    try:
        import tempfile
        p = Path(tempfile.gettempdir()) / "pdf_tsopy_check.svg"
        if not p.is_file():
            p.write_text(_CHECK_SVG, encoding="utf-8")
        return str(p).replace("\\", "/")
    except Exception:
        return None


def _dialog_style() -> str:
    icon = _check_icon_path()
    checked_img = f"image: url({icon});" if icon else ""
    return f"""
QCheckBox {{ color: #5ef2ff; font-weight: 600; spacing: 8px; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border: 2px solid #22c55e;
    border-radius: 4px; background: #0c0a22; }}
QCheckBox::indicator:hover {{ border-color: #4ade80; }}
QCheckBox::indicator:checked {{ background: #22c55e; border-color: #22c55e; {checked_img} }}
QSpinBox:disabled {{ color: #6b6b7a; background: #24232e; border: 1px solid #33323d; }}
QSpinBox::up-button:disabled, QSpinBox::down-button:disabled {{ background: #24232e; }}
"""


def _style_dialog(dlg) -> None:
    """Το στυλ μπαίνει πάνω σε κάθε checkbox / spinbox, ώστε να υπερισχύει του θέματος."""
    try:
        from PyQt6.QtWidgets import QCheckBox, QSpinBox
        css = _dialog_style()
        for w in dlg.findChildren(QCheckBox) + dlg.findChildren(QSpinBox):
            w.setStyleSheet((w.styleSheet() or "") + css)
            w.style().unpolish(w)
            w.style().polish(w)
            w.update()
    except Exception:
        pass


def install() -> None:
    try:
        from pdf_tsopy.ui import ocr_dialog
        ocr_dialog.OCRDialog._try_run_ocr = _try_run_ocr
        _orig_init = ocr_dialog.OCRDialog.__init__

        def _init(self, *a, **kw):
            _orig_init(self, *a, **kw)
            _style_dialog(self)

        ocr_dialog.OCRDialog.__init__ = _init
    except Exception:
        return
    # Τυπογραφικό λάθος του παλιού κώδικα: «ΟOCR ολοκληρώθηκε.»
    try:
        def _fix(obj, depth=0):
            if depth > 3 or not isinstance(obj, dict):
                return
            for k, v in list(obj.items()):
                if v == "ΟOCR ολοκληρώθηκε.":
                    obj[k] = "Το OCR ολοκληρώθηκε."
                elif isinstance(v, dict):
                    _fix(v, depth + 1)
        for v in list(vars(ocr_dialog).values()):
            _fix(v)
    except Exception:
        pass
