# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
ui/redaction_dialog.py — Διάλογος Redaction (Adobe Redact) — 4 γλώσσες
====================================================================
Καρτέλες:
  1) Αναζήτηση & Μαύρισμα — γράφεις όρους (έναν ανά γραμμή), preview, Apply
  2) Χειροκίνητο — δίνεις σελίδα + συντεταγμένες (x0,y0,x1,y1) ή χρησιμοποιείς
     το "Επιλογή στο PDF" (αν το καλέσει το tab_modifier με callback)
API:
  RedactionDialog(fitz_doc, parent, page_count=...)
  .get_result() -> dict ή None
  Αν του δώσεις fitz_doc, εφαρμόζει ΑΜΕΣΩΣ στο ανοιχτό έγγραφο (όπως η υπογραφή).
"""
from __future__ import annotations
from pathlib import Path

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QWidget, QMessageBox, QListWidget, QListWidgetItem, QComboBox,
    QSpinBox, QFileDialog, QTabWidget, QScrollArea, QGridLayout,
    QLineEdit, QTextEdit, QCheckBox, QGroupBox
)
from PyQt6.QtCore import Qt

try:
    from pdf_tsopy.operations.redaction import find_redactions, apply_redactions, count_matches
except ImportError:
    try:
        from operations.redaction import find_redactions, apply_redactions, count_matches
    except ImportError:
        find_redactions = apply_redactions = count_matches = None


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
    "title": {"el":"Redaction — Μαύρισμα Ευαίσθητων Στοιχείων","fr":"Caviardage — Masquer les données sensibles","en":"Redaction — Hide Sensitive Data","de":"Schwärzung — Sensible Daten ausblenden", "it": "Oscuramento — Nascondi dati sensibili", "es": "Censura — Ocultar datos sensibles"},
    "tab_search": {"el":"Αναζήτηση & Μαύρισμα","fr":"Recherche & Caviardage","en":"Search & Redact","de":"Suchen & Schwärzen", "it": "Cerca e oscura", "es": "Buscar y censurar"},
    "tab_manual": {"el":"Χειροκίνητο","fr":"Manuel","en":"Manual","de":"Manuell", "it": "Manuale", "es": "Manual"},
    "terms_label": {"el":"Όροι προς μαύρισμα — ένας ανά γραμμή (π.χ. ΑΦΜ, τηλέφωνο, όνομα):","fr":"Termes à caviarder — un par ligne :","en":"Terms to redact — one per line:","de":"Zu schwärzende Begriffe — einer pro Zeile:", "it": "Termini da oscurare — uno per riga:", "es": "Términos que censurar — uno por línea:"},
    "terms_ph": {"el":"π.χ.\n123456789\n2101234567\nΧάρης Τσοπέλας","fr":"p. ex.\n123456789\n01 23 45 67 89\nHaris Tsopelas","en":"e.g.\n123456789\n2101234567\nHaris Tsopelas","de":"z. B.\n123456789\n030 123456\nHaris Tsopelas", "it": "ad es.\n123456789\n0612345678\nMario Rossi", "es": "p. ej.\n123456789\n912345678\nJuan Pérez"},
    "regex": {"el":"Regex (προχωρημένο)","fr":"Regex (avancé)","en":"Regex (advanced)","de":"Regex (erweitert)", "it": "Regex (avanzato)", "es": "Regex (avanzado)"},
    "case": {"el":"Διάκριση πεζών / κεφαλαίων","fr":"Respecter la casse","en":"Case sensitive","de":"Groß-/Kleinschreibung beachten", "it": "Distingui maiuscole/minuscole", "es": "Distinguir mayúsculas y minúsculas"},
    "pages": {"el":"Σελίδες:","fr":"Pages :","en":"Pages:","de":"Seiten:", "it": "Pagine:", "es": "Páginas:"},
    "pages_all": {"el":"Όλες","fr":"Toutes","en":"All","de":"Alle", "it": "Tutte", "es": "Todas"},
    "pages_one": {"el":"Μόνο αυτή:","fr":"Seulement celle-ci :","en":"Only this:","de":"Nur diese:", "it": "Solo questa:", "es": "Solo esta:"},
    "preview": {"el":"Προεπισκόπηση (μέτρημα)","fr":"Aperçu (compter)","en":"Preview (count)","de":"Vorschau (zählen)", "it": "Conta i risultati", "es": "Contar resultados"},
    "apply": {"el":"Εφαρμογή Redaction — ΣΒΗΝΕΙ ΜΟΝΙΜΑ","fr":"Appliquer — SUPPRIME DÉFINITIVEMENT","en":"Apply Redaction — DELETES PERMANENTLY","de":"Anwenden — LÖSCHT DAUERHAFT", "it": "Applica — ELIMINA DEFINITIVAMENTE", "es": "Aplicar — ELIMINA DEFINITIVAMENTE"},
    "color": {"el":"Χρώμα:","fr":"Couleur :","en":"Color:","de":"Farbe:", "it": "Colore:", "es": "Color:"},
    "color_black": {"el":"Μαύρο (Adobe)","fr":"Noir (Adobe)","en":"Black (Adobe)","de":"Schwarz (Adobe)", "it": "Nero (Adobe)", "es": "Negro (Adobe)"},
    "color_white": {"el":"Λευκό","fr":"Blanc","en":"White","de":"Weiß", "it": "Bianco", "es": "Blanco"},
    "color_gray": {"el":"Γκρι","fr":"Gris","en":"Gray","de":"Grau", "it": "Grigio", "es": "Gris"},
    "color_red": {"el":"Κόκκινο","fr":"Rouge","en":"Red","de":"Rot", "it": "Rosso", "es": "Rojo"},
    "manual_label": {"el":"Χειροκίνητο: δώσε σελίδα + συντεταγμένες (σε points, 0 = πάνω αριστερά):","fr":"Manuel : donnez la page + coordonnées (en points) :","en":"Manual: enter page + coordinates (in points):","de":"Manuell: Seite + Koordinaten eingeben (in Punkten):", "it": "Manuale: inserisci pagina + coordinate (in punti):", "es": "Manual: escribe página + coordenadas (en puntos):"},
    "add_rect": {"el":"Προσθήκη περιοχής","fr":"Ajouter la zone","en":"Add area","de":"Bereich hinzufügen", "it": "Aggiungi area", "es": "Añadir área"},
    "clear_list": {"el":"Καθαρισμός λίστας","fr":"Effacer la liste","en":"Clear list","de":"Liste leeren", "it": "Svuota elenco", "es": "Vaciar lista"},
    "apply_manual": {"el":"Εφαρμογή χειροκίνητου Redaction","fr":"Appliquer le caviardage manuel","en":"Apply manual redaction","de":"Manuelles Schwärzen anwenden", "it": "Applica oscuramento manuale", "es": "Aplicar censura manual"},
    "close": {"el":"Κλείσιμο","fr":"Fermer","en":"Close","de":"Schließen", "it": "Chiudi", "es": "Cerrar"},
    "warn": {"el":"Το Redaction ΣΒΗΝΕΙ ΜΟΝΙΜΑ το κείμενο. Δεν γίνεται undo μετά το Save.\nΘέλεις να συνεχίσεις;","fr":"Le caviardage SUPPRIME DÉFINITIVEMENT le texte. Pas d'annulation après Enregistrer.\nContinuer ?","en":"Redaction DELETES the text PERMANENTLY. No undo after Save.\nContinue?","de":"Schwärzung LÖSCHT den Text DAUERHAFT. Kein Undo nach Speichern.\nWeiter?", "it": "L’oscuramento ELIMINA il testo DEFINITIVAMENTE. Dopo il salvataggio non si può annullare.\nContinuare?", "es": "La censura ELIMINA el texto DEFINITIVAMENTE. No se puede deshacer después de guardar.\n¿Continuar?"},
    "done": {"el":"Έγινε Redaction σε {n} σημεία.","fr":"Caviardage appliqué à {n} endroits.","en":"Redacted {n} spots.","de":"{n} Stellen geschwärzt.", "it": "Oscurati {n} punti.", "es": "{n} lugares censurados."},
    "no_terms": {"el":"Γράψε τουλάχιστον έναν όρο.","fr":"Écrivez au moins un terme.","en":"Write at least one term.","de":"Geben Sie mindestens einen Begriff ein.", "it": "Scrivi almeno un termine.", "es": "Escribe al menos un término."},
    "no_found": {"el":"Δεν βρέθηκε τίποτα.","fr":"Rien trouvé.","en":"Nothing found.","de":"Nichts gefunden.", "it": "Nessun risultato.", "es": "No se ha encontrado nada."},
    "found": {"el":"Βρέθηκαν {n} σημεία. Πάτα «Εφαρμογή» για να τα σβήσεις.","fr":"{n} endroits trouvés. Cliquez sur « Appliquer » pour les supprimer.","en":"Found {n} spots. Click Apply to delete them.","de":"{n} Stellen gefunden. Klicken Sie auf Anwenden, um sie zu löschen.", "it": "Trovati {n} punti. Fai clic su Applica per eliminarli.", "es": "Se han encontrado {n} lugares. Haz clic en Aplicar para eliminarlos."},
    "save_first": {"el":"Κάνε Save το PDF μετά για να μείνει μόνιμο.","fr":"Enregistrez le PDF ensuite pour que ce soit permanent.","en":"Save the PDF afterwards to make it permanent.","de":"Speichern Sie das PDF danach, um es dauerhaft zu machen.", "it": "Poi salva il PDF per renderlo definitivo.", "es": "Después guarda el PDF para que sea definitivo."},
}

FILLS = {"black": (0,0,0), "white": (1,1,1), "gray": (0.5,0.5,0.5), "red": (0.85,0.1,0.1)}

class RedactionDialog(QDialog):
    def __init__(self, fitz_doc=None, parent=None, page_count=None, current_pdf=None, with_position=False, **kw):
        super().__init__(parent)
        self._lang = _get_lang()
        self._t = lambda k: TR.get(k, {}).get(self._lang, TR.get(k, {}).get("el", k))
        self.doc = fitz_doc if fitz_doc is not None else kw.get("doc")
        self.current_pdf = current_pdf or kw.get("current_pdf")
        self.page_count = page_count if page_count is not None else (len(self.doc) if self.doc is not None else 1)
        self._result = None
        self._last_found = {}  # {page: [(rect, text), ...]}
        self.setWindowTitle(self._t("title"))
        self.resize(560, 520)
        self._build()

    # ---------- UI ----------
    def _build(self):
        main = QVBoxLayout(self)
        self.tabs = QTabWidget()
        # --- Tab 1: Search ---
        tab1 = QWidget(); l1 = QVBoxLayout(tab1)
        l1.addWidget(QLabel(self._t("terms_label")))
        self.terms_edit = QTextEdit(); self.terms_edit.setPlaceholderText(self._t("terms_ph")); self.terms_edit.setMaximumHeight(140)
        l1.addWidget(self.terms_edit)
        opts = QHBoxLayout()
        self.chk_regex = QCheckBox(self._t("regex")); self.chk_case = QCheckBox(self._t("case"))
        opts.addWidget(self.chk_regex); opts.addWidget(self.chk_case); opts.addStretch()
        l1.addLayout(opts)
        prow = QHBoxLayout(); prow.addWidget(QLabel(self._t("pages")))
        self.combo_pages = QComboBox(); self.combo_pages.addItems([self._t("pages_all"), self._t("pages_one")])
        self.spin_page = QSpinBox(); self.spin_page.setRange(1, max(1, self.page_count)); self.spin_page.setEnabled(False)
        self.combo_pages.currentIndexChanged.connect(lambda i: self.spin_page.setEnabled(i == 1))
        prow.addWidget(self.combo_pages); prow.addWidget(self.spin_page); prow.addStretch()
        l1.addLayout(prow)
        crow = QHBoxLayout(); crow.addWidget(QLabel(self._t("color")))
        self.combo_color = QComboBox(); self.combo_color.addItems([self._t("color_black"), self._t("color_white"), self._t("color_gray"), self._t("color_red")])
        crow.addWidget(self.combo_color); crow.addStretch()
        l1.addLayout(crow)
        brow = QHBoxLayout()
        self.btn_preview = QPushButton(self._t("preview")); self.btn_preview.clicked.connect(self._on_preview)
        self.btn_apply = QPushButton(self._t("apply")); self.btn_apply.clicked.connect(self._on_apply_search)
        self.btn_apply.setStyleSheet("background:#b00020; color:white; font-weight:bold; padding:8px;")
        brow.addWidget(self.btn_preview); brow.addWidget(self.btn_apply)
        l1.addLayout(brow)
        self.lbl_status = QLabel(""); self.lbl_status.setWordWrap(True)
        l1.addWidget(self.lbl_status); l1.addStretch()
        self.tabs.addTab(tab1, self._t("tab_search"))
        # --- Tab 2: Manual ---
        tab2 = QWidget(); l2 = QVBoxLayout(tab2)
        l2.addWidget(QLabel(self._t("manual_label")))
        grid = QGridLayout()
        self.spin_mpage = QSpinBox(); self.spin_mpage.setRange(1, max(1, self.page_count))
        self.spin_x0 = QSpinBox(); self.spin_x0.setRange(0, 5000); self.spin_x0.setValue(50)
        self.spin_y0 = QSpinBox(); self.spin_y0.setRange(0, 5000); self.spin_y0.setValue(50)
        self.spin_x1 = QSpinBox(); self.spin_x1.setRange(0, 5000); self.spin_x1.setValue(300)
        self.spin_y1 = QSpinBox(); self.spin_y1.setRange(0, 5000); self.spin_y1.setValue(80)
        grid.addWidget(QLabel(self._t("pages")), 0, 0); grid.addWidget(self.spin_mpage, 0, 1)
        grid.addWidget(QLabel("x0:"), 1, 0); grid.addWidget(self.spin_x0, 1, 1)
        grid.addWidget(QLabel("y0:"), 1, 2); grid.addWidget(self.spin_y0, 1, 3)
        grid.addWidget(QLabel("x1:"), 2, 0); grid.addWidget(self.spin_x1, 2, 1)
        grid.addWidget(QLabel("y1:"), 2, 2); grid.addWidget(self.spin_y1, 2, 3)
        l2.addLayout(grid)
        mrow = QHBoxLayout()
        self.btn_add = QPushButton(self._t("add_rect")); self.btn_add.clicked.connect(self._on_add_rect)
        self.btn_clear = QPushButton(self._t("clear_list")); self.btn_clear.clicked.connect(lambda: self.list_manual.clear())
        mrow.addWidget(self.btn_add); mrow.addWidget(self.btn_clear)
        l2.addLayout(mrow)
        self.list_manual = QListWidget()
        l2.addWidget(self.list_manual)
        self.btn_apply_manual = QPushButton(self._t("apply_manual")); self.btn_apply_manual.clicked.connect(self._on_apply_manual)
        self.btn_apply_manual.setStyleSheet("background:#b00020; color:white; font-weight:bold; padding:8px;")
        l2.addWidget(self.btn_apply_manual); l2.addStretch()
        self.tabs.addTab(tab2, self._t("tab_manual"))
        main.addWidget(self.tabs)
        brow2 = QHBoxLayout(); brow2.addStretch()
        self.btn_close = QPushButton(self._t("close")); self.btn_close.clicked.connect(self.reject)
        brow2.addWidget(self.btn_close)
        main.addLayout(brow2)

    # ---------- Helpers ----------
    def _terms(self):
        return [t.strip() for t in self.terms_edit.toPlainText().splitlines() if t.strip()]
    def _pages(self):
        if self.combo_pages.currentIndex() == 1:
            return [self.spin_page.value() - 1]
        return None
    def _fill(self):
        return FILLS[["black","white","gray","red"][self.combo_color.currentIndex()]]
    def _confirm(self):
        return QMessageBox.question(self, self._t("title"), self._t("warn"), QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes

    # ---------- Actions ----------
    def _on_preview(self):
        terms = self._terms()
        if not terms:
            QMessageBox.information(self, self._t("title"), self._t("no_terms")); return
        if self.doc is None or count_matches is None:
            QMessageBox.warning(self, self._t("title"), "PyMuPDF / redaction module missing"); return
        total, found = count_matches(self.doc, terms, pages=self._pages(), case_sensitive=self.chk_case.isChecked(), use_regex=self.chk_regex.isChecked())
        self._last_found = found
        if total == 0:
            self.lbl_status.setText(self._t("no_found"))
        else:
            self.lbl_status.setText(self._t("found").format(n=total))

    def _on_apply_search(self):
        terms = self._terms()
        if not terms:
            QMessageBox.information(self, self._t("title"), self._t("no_terms")); return
        if not self._confirm(): return
        if self.doc is None:
            # Χωρίς ανοιχτό doc -> επιστρέφει result για να το εφαρμόσει ο caller
            self._result = {"terms": terms, "pages": self._pages(), "regex": self.chk_regex.isChecked(), "case": self.chk_case.isChecked(), "fill": self._fill()}
            self.accept(); return
        total, per_page, found = 0, {}, {}
        try:
            from pdf_tsopy.operations.redaction import redact_terms
        except ImportError:
            from operations.redaction import redact_terms
        total, per_page, found = redact_terms(self.doc, terms, pages=self._pages(), case_sensitive=self.chk_case.isChecked(), use_regex=self.chk_regex.isChecked(), fill=self._fill())
        self._result = {"total": total, "per_page": per_page}
        QMessageBox.information(self, self._t("title"), self._t("done").format(n=total) + "\n" + self._t("save_first"))
        self.accept()

    def _on_add_rect(self):
        item = f"p.{self.spin_mpage.value()}  ({self.spin_x0.value()},{self.spin_y0.value()})-({self.spin_x1.value()},{self.spin_y1.value()})"
        self.list_manual.addItem(QListWidgetItem(item))

    def _on_apply_manual(self):
        if self.list_manual.count() == 0:
            QMessageBox.information(self, self._t("title"), self._t("no_terms")); return
        if not self._confirm(): return
        import fitz
        redactions = {}
        for i in range(self.list_manual.count()):
            txt = self.list_manual.item(i).text()
            # "p.2  (50,50)-(300,80)"
            try:
                p_part, r_part = txt.split("  ", 1)
                pi = int(p_part.replace("p.", "")) - 1
                r_part = r_part.replace("(", "").replace(")", "")
                a, b = r_part.split(")-(") if ")-(" in r_part else r_part.split("-")
                # Απλή ανάλυση: (x0,y0)-(x1,y1)
                coords = txt.split("(")[1].replace(")", "").split(",") + txt.split("(")[2].replace(")", "").split(",")
                x0, y0, x1, y1 = [float(c) for c in coords]
                redactions.setdefault(pi, []).append((fitz.Rect(x0, y0, x1, y1), "manual"))
            except Exception:
                continue
        if self.doc is None:
            self._result = {"manual": redactions, "fill": self._fill()}
            self.accept(); return
        total, per_page = apply_redactions(self.doc, redactions, fill=self._fill())
        self._result = {"total": total, "per_page": per_page}
        QMessageBox.information(self, self._t("title"), self._t("done").format(n=total) + "\n" + self._t("save_first"))
        self.accept()

    def get_result(self):
        return self._result
