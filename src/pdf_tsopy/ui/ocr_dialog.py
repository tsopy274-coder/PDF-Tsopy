# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
# src/pdf_tsopy/ui/ocr_dialog.py - created to fix:
#   ModuleNotFoundError: No module named 'pdf_tsopy.ui.ocr_dialog'
#   raised in tab_modifier.py:645 _run_ocr
# API expected by tab_modifier.py (line 645-648):
#   from pdf_tsopy.ui.ocr_dialog import OCRDialog
#   dlg = OCRDialog(doc.fitz_doc, self, page_count=len(doc.fitz_doc), lang=_lang)
# So: file MUST be named ocr_dialog.py (all lowercase), class OCRDialog,
# __init__(self, doc, parent=None, page_count=None, lang=None).
# ONLY PyQt6, no PySide6, no fallback. ASCII ONLY - Greek via \u escapes.
# Language: from pdf_tsopy.i18n.get_language() - same as scanner_dialog.py.
#   i18n stores QSettings("PDF-Tsopy","PDF-Tsopy").value("language", "el")
import os
from pathlib import Path
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QCheckBox, QComboBox, QMessageBox, QProgressBar, QSpinBox)
from PyQt6.QtCore import Qt, QLocale, QSettings
from PyQt6.QtWidgets import QDialogButtonBox

try:
    from pdf_tsopy.i18n import get_language as _i18n_get_language
except Exception:
    _i18n_get_language = None

EL = {
    "title": "\u004f\u0043\u0052 \u2014 \u0391\u03bd\u03b1\u03b6\u03b7\u03c4\u03ae\u03c3\u03b9\u03bc\u03bf",
    "lang_label": "\u0393\u03bb\u03ce\u03c3\u03c3\u03b1 \u004f\u0043\u0052:",
    "pages_label": "\u03a3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2:",
    "all_pages": "\u038c\u03bb\u03b5\u03c2 \u03bf\u03b9 \u03c3\u03b5\u03bb\u03af\u03b4\u03b5\u03c2",
    "range": "\u0391\u03c0\u03cc \u2013 \u0388\u03c9\u03c2:",
    "run": "\u0395\u03ba\u03c4\u03ad\u03bb\u03b5\u03c3\u03b7 \u004f\u0043\u0052",
    "cancel": "\u0386\u03ba\u03c5\u03c1\u03bf",
    "done": "\u039f\u004f\u0043\u0052 \u03bf\u03bb\u03bf\u03ba\u03bb\u03b7\u03c1\u03ce\u03b8\u03b7\u03ba\u03b5.",
    "no_engine": "\u0394\u03b5\u03bd \u03b2\u03c1\u03ad\u03b8\u03b7\u03ba\u03b5 \u03bc\u03b7\u03c7\u03b1\u03bd\u03ae \u004f\u0043\u0052 (ocrmypdf / pytesseract). \u0395\u03b3\u03ba\u03b1\u03c4\u03ac\u03c3\u03c4\u03b7\u03c3\u03b5 \u03c4\u03bf ocrmypdf \u03ae \u03c4\u03bf tesseract.",
    "no_doc": "\u0394\u03b5\u03bd \u03b4\u03cc\u03b8\u03b7\u03ba\u03b5 \u03ad\u03b3\u03b3\u03c1\u03b1\u03c6\u03bf.",
}

EN = {
    "title": "OCR - Searchable",
    "lang_label": "OCR language:",
    "pages_label": "Pages:",
    "all_pages": "All pages",
    "range": "From - To:",
    "run": "Run OCR",
    "cancel": "Cancel",
    "done": "OCR done.",
    "no_engine": "No OCR engine found (ocrmypdf / pytesseract). Install ocrmypdf or tesseract.",
    "no_doc": "No document given.",
}

DE = {
    "title": "OCR - Durchsuchbar",
    "lang_label": "OCR-Sprache:",
    "pages_label": "Seiten:",
    "all_pages": "Alle Seiten",
    "range": "Von - Bis:",
    "run": "OCR ausfuehren",
    "cancel": "Abbrechen",
    "done": "OCR fertig.",
    "no_engine": "Keine OCR-Engine gefunden (ocrmypdf / pytesseract).",
    "no_doc": "Kein Dokument gegeben.",
}

FR = {
    "title": "OCR - Recherchable",
    "lang_label": "Langue OCR :",
    "pages_label": "Pages :",
    "all_pages": "Toutes les pages",
    "range": "De - A :",
    "run": "Lancer OCR",
    "cancel": "Annuler",
    "done": "OCR termine.",
    "no_engine": "Aucun moteur OCR trouve (ocrmypdf / pytesseract).",
    "no_doc": "Aucun document donne.",
}

IT = {
    "title": "OCR — Ricercabile",
    "lang_label": "Lingua OCR:",
    "pages_label": "Pagine:",
    "all_pages": "Tutte le pagine",
    "range": "Da – A:",
    "run": "Esegui OCR",
    "cancel": "Annulla",
    "done": "OCR completato.",
    "no_engine": "Nessun motore OCR trovato (ocrmypdf / pytesseract). Installa ocrmypdf o tesseract.",
    "no_doc": "Nessun documento indicato.",
}

ES = {
    "title": "OCR — Con búsqueda",
    "lang_label": "Idioma del OCR:",
    "pages_label": "Páginas:",
    "all_pages": "Todas las páginas",
    "range": "Desde – Hasta:",
    "run": "Ejecutar OCR",
    "cancel": "Cancelar",
    "done": "OCR terminado.",
    "no_engine": "No se ha encontrado ningún motor OCR (ocrmypdf / pytesseract). Instala ocrmypdf o tesseract.",
    "no_doc": "No se ha indicado ningún documento.",
}

TABLES = {"el": EL, "en": EN, "de": DE, "fr": FR, "it": IT, "es": ES}
# OCR language codes for tesseract / ocrmypdf
OCR_LANGS = [
    ("ell", "el", "Greek"),
    ("eng", "en", "English"),
    ("fra", "fr", "Francais"),
    ("deu", "de", "Deutsch"),
    ("ita", "it", "Italiano"),
    ("spa", "es", "Español"),
    ("ell+eng", "el", "Greek + English"),
    ("eng+ell", "en", "English + Greek"),
]

def _detect_lang(lang):
    if lang in ("el", "en", "de", "fr", "it", "es"):
        return lang
    if _i18n_get_language is not None:
        try:
            v = _i18n_get_language()
            if isinstance(v, str) and v[:2] in ("el", "en", "de", "fr", "it", "es"):
                return v[:2]
        except Exception:
            pass
    try:
        v = QSettings("PDF-Tsopy", "PDF-Tsopy").value("language", "el")
        if isinstance(v, str) and v[:2] in ("el", "en", "de", "fr", "it", "es"):
            return v[:2]
    except Exception:
        pass
    return "el"

class OCRDialog(QDialog):
    """Dialog expected by tab_modifier._run_ocr.

    Usage in tab_modifier.py:
        dlg = OCRDialog(doc.fitz_doc, self, page_count=len(doc.fitz_doc), lang=_lang)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            opts = dlg.get_options()   # or dlg.options / dlg.selected_lang etc.
    The dialog stores options AND tries to run OCR on Accept, so both
    calling conventions work: caller can use get_options() to run OCR
    itself, or use dlg.result / dlg.applied after exec().
    """
    def __init__(self, doc=None, parent=None, page_count=None, lang=None, **kwargs):
        # tab_modifier passes lang as kwarg; also accept language= / ocr_lang=
        if lang is None:
            lang = kwargs.get("language", kwargs.get("ocr_lang"))
        super().__init__(parent)
        self.doc = doc
        self.lang = _detect_lang(lang)
        self.page_count = int(page_count) if page_count else 0
        if self.page_count == 0 and doc is not None:
            try:
                self.page_count = len(doc)
            except Exception:
                try:
                    self.page_count = doc.page_count
                except Exception:
                    self.page_count = 0
        self._table = TABLES.get(self.lang, EL)
        # Public attributes tab_modifier (or any caller) may read:
        self.selected_lang = self.lang
        self.ocr_lang = "ell" if self.lang == "el" else {"en": "eng", "de": "deu", "fr": "fra", "it": "ita", "es": "spa"}.get(self.lang, "ell")
        self.all_pages = True
        self.page_from = 1
        self.page_to = max(1, self.page_count) if self.page_count else 1
        self.options = {}
        self.result = None
        self.applied = False
        self.output_path = None
        self.setWindowTitle(self._t("title"))
        self.setMinimumWidth(420)
        self._build()

    def _t(self, key):
        return self._table.get(key, EN.get(key, key))

    def _build(self):
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(self._t("lang_label")))
        self.combo_lang = QComboBox()
        for code, ui_lang, label in OCR_LANGS:
            self.combo_lang.addItem(f"{label} ({code})", code)
        # Preselect from UI lang
        want = {"el": "ell", "en": "eng", "de": "deu", "fr": "fra", "it": "ita", "es": "spa"}.get(self.lang, "ell")
        for i in range(self.combo_lang.count()):
            if self.combo_lang.itemData(i) == want:
                self.combo_lang.setCurrentIndex(i)
                break
        lay.addWidget(self.combo_lang)
        lay.addWidget(QLabel(self._t("pages_label")))
        self.chk_all = QCheckBox(self._t("all_pages"))
        self.chk_all.setChecked(True)
        self.chk_all.toggled.connect(self._on_all_toggled)
        lay.addWidget(self.chk_all)
        row = QHBoxLayout()
        row.addWidget(QLabel(self._t("range")))
        self.spin_from = QSpinBox(); self.spin_from.setMinimum(1); self.spin_from.setMaximum(max(1, self.page_count or 1)); self.spin_from.setValue(1)
        self.spin_to = QSpinBox(); self.spin_to.setMinimum(1); self.spin_to.setMaximum(max(1, self.page_count or 1)); self.spin_to.setValue(max(1, self.page_count or 1))
        self.spin_from.setEnabled(False); self.spin_to.setEnabled(False)
        row.addWidget(self.spin_from); row.addWidget(self.spin_to)
        lay.addLayout(row)
        self.progress = QProgressBar(); self.progress.setVisible(False); lay.addWidget(self.progress)
        row2 = QHBoxLayout()
        self.btn_run = QPushButton(self._t("run")); self.btn_run.clicked.connect(self._on_run)
        self.btn_cancel = QPushButton(self._t("cancel")); self.btn_cancel.clicked.connect(self.reject)
        row2.addWidget(self.btn_run); row2.addWidget(self.btn_cancel)
        lay.addLayout(row2)

    def _on_all_toggled(self, checked):
        self.spin_from.setEnabled(not checked)
        self.spin_to.setEnabled(not checked)

    def _sync_options(self):
        code = self.combo_lang.currentData() or "ell"
        self.ocr_lang = code
        # UI lang for messages stays as self.lang; OCR code is separate
        self.all_pages = self.chk_all.isChecked()
        self.page_from = 1 if self.all_pages else int(self.spin_from.value())
        self.page_to = int(self.page_count or 1) if self.all_pages else int(self.spin_to.value())
        if self.page_to < self.page_from:
            self.page_from, self.page_to = self.page_to, self.page_from
        self.selected_lang = self.lang
        self.options = {
            "ocr_lang": code,
            "lang": self.lang,
            "selected_lang": self.lang,
            "all_pages": self.all_pages,
            "page_from": self.page_from,
            "page_to": self.page_to,
            "page_count": self.page_count,
        }
        return self.options

    def get_options(self):
        return self._sync_options()

    # Alias some callers may use
    def getOptions(self):
        return self.get_options()

    def _on_run(self):
        opts = self._sync_options()
        if self.doc is None:
            QMessageBox.warning(self, "OCR", self._t("no_doc"))
            return
        self.progress.setVisible(True)
        try:
            ok = self._try_run_ocr(opts)
        except Exception as e:
            QMessageBox.critical(self, "OCR", str(e))
            self.progress.setVisible(False)
            return
        finally:
            self.progress.setVisible(False)
        if ok:
            self.applied = True
            QMessageBox.information(self, "OCR", self._t("done"))
            self.accept()
        else:
            QMessageBox.warning(self, "OCR", self._t("no_engine"))

    def _try_run_ocr(self, opts):
        # 1. Try project's own ocr_job.py if it exposes a runner
        try:
            import pdf_tsopy.ui.ocr_job as _job
            for name in ("run_ocr", "run", "apply_ocr", "ocr_document", "do_ocr"):
                fn = getattr(_job, name, None)
                if callable(fn):
                    try:
                        r = fn(self.doc, opts)
                    except TypeError:
                        r = fn(self.doc, opts.get("ocr_lang"))
                    self.result = r
                    return True
        except Exception:
            pass
        # 2. pytesseract + fitz: word-level INVISIBLE text layer, in-place.
        # tab_modifier does: if dlg.exec(): doc.changed.emit()
        # So we MUST modify self.doc (the same fitz_doc object) in place,
        # not a copy, otherwise changed.emit() shows nothing.
        try:
            import pytesseract
            from PIL import Image as _Img
            import io as _io
            code = opts.get("ocr_lang", "ell")
            tess = code
            for pno in range(opts["page_from"] - 1, opts["page_to"]):
                try:
                    page = self.doc[pno]
                    try:
                        if page.get_text().strip():
                            continue
                    except Exception:
                        pass
                    pix = page.get_pixmap(dpi=300)
                    img = _Img.open(_io.BytesIO(pix.tobytes("png")))
                    data = pytesseract.image_to_data(img, lang=tess, output_type=pytesseract.Output.DICT)
                    n = len(data.get("text", []))
                    scale_x = page.rect.width / float(img.width) if img.width else 1
                    scale_y = page.rect.height / float(img.height) if img.height else 1
                    for i in range(n):
                        try:
                            word = (data["text"][i] or "").strip()
                            if not word:
                                continue
                            x0 = float(data["left"][i]) * scale_x
                            y0 = float(data["top"][i]) * scale_y
                            x1 = (float(data["left"][i]) + float(data["width"][i])) * scale_x
                            y1 = (float(data["top"][i]) + float(data["height"][i])) * scale_y
                            try:
                                page.insert_text((x0, y1), word, fontsize=max(4, (y1 - y0) * 0.85), color=(1, 1, 1), render_mode=3)
                            except Exception:
                                page.insert_text((x0, y1), word, fontsize=6, color=(1, 1, 1))
                        except Exception:
                            continue
                except Exception:
                    continue
            self.result = True
            return True
        except Exception:
            pass
        return False

    def get_result(self):
        self._sync_options()
        return {"applied": self.applied, "result": self.result, "options": self.options,
                "ocr_lang": self.ocr_lang, "lang": self.lang}

# Aliases - in case other code imports a different name
OcrDialog = OCRDialog
OCRDialogue = OCRDialog
