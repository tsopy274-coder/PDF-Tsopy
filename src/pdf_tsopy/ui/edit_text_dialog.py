# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
ui/edit_text_dialog.py — Διάλογος Edit Text (Adobe Edit PDF) — 4 γλώσσες
====================================================================
Διαλέγεις σελίδα → βλέπεις λίστα με τα κείμενα της σελίδας
→ πατάς ένα → το διορθώνεις → Εφαρμογή
API:
  EditTextDialog(fitz_doc, parent, page_count=..., current_page=0)
  .get_result() -> dict ή None
  Αν του δώσεις fitz_doc, εφαρμόζει ΑΜΕΣΩΣ στο ανοιχτό έγγραφο.
"""
from __future__ import annotations
from pathlib import Path

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QWidget, QMessageBox, QListWidget, QListWidgetItem, QComboBox,
    QSpinBox, QDoubleSpinBox, QFileDialog, QTabWidget, QScrollArea, QGridLayout,
    QLineEdit, QTextEdit, QCheckBox
)
from PyQt6.QtCore import Qt

try:
    from pdf_tsopy.operations.edit_text import list_text_blocks, replace_block_text
except ImportError:
    try:
        from operations.edit_text import list_text_blocks, replace_block_text
    except ImportError:
        list_text_blocks = replace_block_text = None


def _get_lang():
    try:
        from pdf_tsopy import i18n as _i18n
        for fn in ("get_lang", "get_language", "current_language", "get_locale", "lang"):
            if hasattr(_i18n, fn):
                v = getattr(_i18n, fn)
                try: v = v() if callable(v) else v
                except Exception: continue
                if isinstance(v, str) and v[:2].lower() in ("el","fr","en","de","it","es"):
                    return v[:2].lower()
    except Exception:
        pass
    try:
        from PyQt6.QtCore import QSettings
        s = QSettings("PDF-Tsopy", "PDF-Tsopy")
        for k in ("language","lang","locale","Language","Lang"):
            v = s.value(k, "")
            if isinstance(v, str) and v[:2].lower() in ("el","fr","en","de","it","es","gr"):
                return "el" if v[:2].lower()=="gr" else v[:2].lower()
    except Exception:
        pass
    return "el"

TR = {
    "title": {"el":"Edit Text — Διόρθωση Κειμένου στο PDF","fr":"Modifier le texte — Corriger le texte du PDF","en":"Edit Text — Fix Text in the PDF","de":"Text bearbeiten — Text im PDF korrigieren", "it": "Modifica testo — Correggi il testo nel PDF", "es": "Editar texto — Corregir texto en el PDF"},
    "page": {"el":"Σελίδα:","fr":"Page :","en":"Page:","de":"Seite:", "it": "Pagina:", "es": "Página:"},
    "load": {"el":"Φόρτωση κειμένων σελίδας","fr":"Charger les textes de la page","en":"Load page texts","de":"Texte der Seite laden", "it": "Carica i testi della pagina", "es": "Cargar los textos de la página"},
    "blocks": {"el":"Κείμενα σελίδας (πάτα ένα για διόρθωση):","fr":"Textes de la page (cliquez pour corriger) :","en":"Page texts (click one to fix):","de":"Texte der Seite (klicken zum Korrigieren):", "it": "Testi della pagina (fai clic su uno per correggerlo):", "es": "Textos de la página (haz clic en uno para corregirlo):"},
    "old": {"el":"Παλιό κείμενο:","fr":"Ancien texte :","en":"Old text:","de":"Alter Text:", "it": "Testo vecchio:", "es": "Texto antiguo:"},
    "new": {"el":"Νέο κείμενο:","fr":"Nouveau texte :","en":"New text:","de":"Neuer Text:", "it": "Testo nuovo:", "es": "Texto nuevo:"},
    "fontsize": {"el":"Μέγεθος:","fr":"Taille :","en":"Size:","de":"Größe:", "it": "Dimensione:", "es": "Tamaño:"},
    "apply": {"el":"Εφαρμογή διόρθωσης","fr":"Appliquer la correction","en":"Apply fix","de":"Korrektur anwenden", "it": "Applica correzione", "es": "Aplicar corrección"},
    "close": {"el":"Κλείσιμο","fr":"Fermer","en":"Close","de":"Schließen", "it": "Chiudi", "es": "Cerrar"},
    "no_blocks": {"el":"Δεν βρέθηκαν κείμενα σε αυτή τη σελίδα (μπορεί να είναι σκαναρισμένη εικόνα — χρειάζεται OCR).","fr":"Aucun texte sur cette page (peut-être une image scannée — il faut l'OCR).","en":"No texts on this page (maybe a scanned image — needs OCR).","de":"Keine Texte auf dieser Seite (vielleicht ein gescanntes Bild — braucht OCR).", "it": "Nessun testo in questa pagina (forse è una scansione — serve l’OCR).", "es": "No hay texto en esta página (quizá es una imagen escaneada — necesita OCR)."},
    "pick": {"el":"Διάλεξε πρώτα ένα κείμενο από τη λίστα.","fr":"Choisissez d'abord un texte dans la liste.","en":"Pick a text from the list first.","de":"Wählen Sie zuerst einen Text aus der Liste.", "it": "Scegli prima un testo dall’elenco.", "es": "Elige primero un texto de la lista."},
    "done": {"el":"Διορθώθηκε. Κάνε Save για να μείνει μόνιμο.","fr":"Corrigé. Enregistrez pour que ce soit permanent.","en":"Fixed. Save to make it permanent.","de":"Korrigiert. Speichern Sie, um es dauerhaft zu machen.", "it": "Corretto. Salva per renderlo definitivo.", "es": "Corregido. Guarda para que sea definitivo."},
    "tip": {"el":"Συμβουλή: κάθε γραμμή εδώ είναι μια γραμμή του PDF. Αν δεν χωράει, οι λέξεις περνούν στην επόμενη.","fr":"Conseil : chaque ligne ici est une ligne du PDF. Si elle ne tient pas, les mots passent à la suivante.","en":"Tip: each line here is a line of the PDF. If it doesn't fit, words move to the next one.","de":"Tipp: Jede Zeile hier ist eine Zeile im PDF. Passt sie nicht, rutschen Wörter in die nächste.", "it": "Suggerimento: ogni riga qui è una riga del PDF. Se non ci sta, le parole passano alla riga successiva.", "es": "Consejo: cada línea de aquí es una línea del PDF. Si no cabe, las palabras pasan a la siguiente."},
}

class EditTextDialog(QDialog):
    def __init__(self, fitz_doc=None, parent=None, page_count=None, current_page=0, lang=None, **kw):
        super().__init__(parent)
        # lang από το tab_modifier = αξιόπιστο. Αλλιώς _get_lang().
        self._lang = lang if lang in ("el","fr","en","de","it","es") else _get_lang()
        self._t = lambda k: TR.get(k, {}).get(self._lang, TR.get(k, {}).get("el", k))
        self.doc = fitz_doc if fitz_doc is not None else kw.get("doc")
        self.page_count = page_count if page_count is not None else (len(self.doc) if self.doc is not None else 1)
        self._blocks = []
        self._selected = None
        self._result = None
        self.setWindowTitle(self._t("title"))
        self.resize(620, 560)
        self._build(current_page)

    def _build(self, current_page):
        main = QVBoxLayout(self)
        # Σελίδα
        prow = QHBoxLayout(); prow.addWidget(QLabel(self._t("page")))
        self.spin_page = QSpinBox(); self.spin_page.setRange(1, max(1, self.page_count)); self.spin_page.setValue(min(max(1, current_page + 1), max(1, self.page_count)))
        prow.addWidget(self.spin_page)
        self.btn_load = QPushButton(self._t("load")); self.btn_load.clicked.connect(self._on_load)
        prow.addWidget(self.btn_load); prow.addStretch()
        main.addLayout(prow)
        main.addWidget(QLabel(self._t("blocks")))
        self.list_blocks = QListWidget(); self.list_blocks.itemClicked.connect(self._on_pick)
        main.addWidget(self.list_blocks)
        main.addWidget(QLabel(self._t("old")))
        self.txt_old = QTextEdit(); self.txt_old.setReadOnly(True); self.txt_old.setMaximumHeight(80); self.txt_old.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        main.addWidget(self.txt_old)
        main.addWidget(QLabel(self._t("new")))
        self.txt_new = QTextEdit(); self.txt_new.setMaximumHeight(100); self.txt_new.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        main.addWidget(self.txt_new)
        frow = QHBoxLayout(); frow.addWidget(QLabel(self._t("fontsize")))
        self.spin_font = QDoubleSpinBox(); self.spin_font.setDecimals(1); self.spin_font.setSingleStep(0.5); self.spin_font.setRange(1, 300); self.spin_font.setValue(11)
        frow.addWidget(self.spin_font); frow.addStretch()
        main.addLayout(frow)
        tip = QLabel(self._t("tip")); tip.setWordWrap(True); main.addWidget(tip)
        brow = QHBoxLayout()
        self.btn_apply = QPushButton(self._t("apply")); self.btn_apply.clicked.connect(self._on_apply)
        self.btn_apply.setStyleSheet("background:#1F2733; color:white; font-weight:bold; padding:10px;")
        self.btn_close = QPushButton(self._t("close")); self.btn_close.clicked.connect(self.reject)
        brow.addWidget(self.btn_apply); brow.addStretch(); brow.addWidget(self.btn_close)
        main.addLayout(brow)
        # Αυτόματη φόρτωση
        self._on_load()

    def _on_load(self):
        if self.doc is None or list_text_blocks is None:
            return
        pi = self.spin_page.value() - 1
        try:
            self._blocks = list_text_blocks(self.doc, pi)
        except Exception as e:
            QMessageBox.critical(self, self._t("title"), str(e)); return
        self.list_blocks.clear(); self.txt_old.clear(); self.txt_new.clear(); self._selected = None
        if not self._blocks:
            QMessageBox.information(self, self._t("title"), self._t("no_blocks")); return
        for b in self._blocks:
            preview = b["text"].replace("\n", " ")[:110]
            self.list_blocks.addItem(QListWidgetItem(f"[{b['index']}] {preview}"))

    def _on_pick(self, item):
        row = self.list_blocks.row(item)
        if not (0 <= row < len(self._blocks)):
            return
        self._selected = self._blocks[row]
        self.txt_old.setPlainText(self._selected["text"])
        self.txt_new.setPlainText(self._selected["text"])
        self.spin_font.setValue(float(self._selected.get("fontsize", 11)))

    def _on_apply(self):
        if self._selected is None:
            QMessageBox.information(self, self._t("title"), self._t("pick")); return
        new_text = self.txt_new.toPlainText()
        if not new_text.strip():
            return
        pi = self.spin_page.value() - 1
        if self.doc is None:
            self._result = {"page": pi, "block": self._selected, "new_text": new_text, "fontsize": self.spin_font.value()}
            self.accept(); return
        try:
            replace_block_text(self.doc, pi, self._selected, new_text, fontsize=self.spin_font.value())
        except Exception as e:
            QMessageBox.critical(self, self._t("title"), str(e)); return
        self._result = {"page": pi, "new_text": new_text}
        QMessageBox.information(self, self._t("title"), self._t("done"))
        self.accept()

    def get_result(self):
        return self._result
