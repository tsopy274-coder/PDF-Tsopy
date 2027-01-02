# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""ui/redact_dialog.py — Επιλογές οριστικής απαλοιφής (redaction): αναζήτηση λέξεων ή περιοχή."""
from __future__ import annotations
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QRadioButton, QPlainTextEdit,
                             QCheckBox, QComboBox, QLineEdit, QLabel, QPushButton, QMessageBox)

from pdf_tsopy.i18n import tr_fb
from pdf_tsopy.operations.convert import parse_page_ranges
from pdf_tsopy.ui.dialogs import DIALOG_STYLE

_FB = {
    "Caviarder (suppression définitive)": ("Απαλοιφή (οριστική διαγραφή)", "Redact (permanent removal)", "Schwärzen (endgültiges Entfernen)", "Oscura (rimozione definitiva)", "Censurar (eliminación definitiva)"),
    "Rechercher des mots ou phrases": ("Αναζήτηση λέξεων ή φράσεων", "Search for words or phrases", "Nach Wörtern oder Phrasen suchen", "Cerca parole o frasi", "Buscar palabras o frases"),
    "Une zone que je dessine sur la page": ("Μια περιοχή που ορίζω στη σελίδα", "An area I draw on the page", "Ein Bereich, den ich auf der Seite markiere", "Un’area che disegno sulla pagina", "Un área que dibujo en la página"),
    "Un terme par ligne :": ("Ένας όρος ανά γραμμή:", "One term per line:", "Ein Begriff pro Zeile:", "Un termine per riga:", "Un término por línea:"),
    "Respecter la casse": ("Διάκριση πεζών/κεφαλαίων", "Match case", "Groß-/Kleinschreibung beachten", "Maiuscole/minuscole", "Distinguir mayúsculas y minúsculas"),
    "Pages :": ("Σελίδες:", "Pages:", "Seiten:", "Pagine:", "Páginas:"),
    "Toutes les pages": ("Όλες οι σελίδες", "All pages", "Alle Seiten", "Tutte le pagine", "Todas las páginas"),
    "Page courante (page {0})": ("Τρέχουσα σελίδα (σελίδα {0})", "Current page (page {0})", "Aktuelle Seite (Seite {0})", "Pagina corrente (pagina {0})", "Página actual (página {0})"),
    "Plage de pages": ("Εύρος σελίδων", "Page range", "Seitenbereich", "Intervallo di pagine", "Intervalo de páginas"),
    "ex. 1-3, 5, 8-10": ("π.χ. 1-3, 5, 8-10", "e.g. 1-3, 5, 8-10", "z. B. 1-3, 5, 8-10", "ad es. 1-3, 5, 8-10", "p. ej. 1-3, 5, 8-10"),
    "Apparence :": ("Εμφάνιση:", "Appearance:", "Darstellung:", "Aspetto:", "Apariencia:"),
    "Cadre noir": ("Μαύρο πλαίσιο", "Black box", "Schwarzer Balken", "Riquadro nero", "Recuadro negro"),
    "Cadre blanc": ("Λευκό πλαίσιο", "White box", "Weißer Balken", "Riquadro bianco", "Recuadro blanco"),
    "Étiquette :": ("Ετικέτα:", "Label:", "Beschriftung:", "Etichetta:", "Etiqueta:"),
    "Aucune": ("Καμία", "None", "Keine", "Nessuna", "Ninguna"),
    "CAVIARDÉ": ("ΑΠΑΛΟΙΦΗ", "REDACTED", "GESCHWÄRZT", "OSCURATO", "CENSURADO"),
    "Texte personnalisé…": ("Προσαρμοσμένο κείμενο…", "Custom text…", "Eigener Text…", "Testo personalizzato…", "Texto personalizado…"),
    "Votre étiquette": ("Η ετικέτα σου", "Your label", "Ihre Beschriftung", "La tua etichetta", "Tu etiqueta"),
    "Les zones seront d'abord marquées pour vérification ; la suppression n'est appliquée qu'après votre confirmation.": (
        "Οι περιοχές θα σημειωθούν πρώτα για έλεγχο· η διαγραφή εφαρμόζεται μόνο μετά την επιβεβαίωσή σου.",
        "Areas are first marked for review; removal is applied only after you confirm.",
        "Die Bereiche werden zuerst zur Prüfung markiert; das Entfernen erfolgt erst nach Ihrer Bestätigung.",
        "Le aree vengono prima evidenziate per il controllo; la rimozione si applica solo dopo la tua conferma.",
        "Las áreas se marcan primero para que las revises; la eliminación solo se aplica cuando confirmas."),
    "Continuer": ("Συνέχεια", "Continue", "Weiter", "Continua", "Continuar"),
    "Annuler": ("Ακύρωση", "Cancel", "Abbrechen", "Annulla", "Cancelar"),
    "Erreur": ("Σφάλμα", "Error", "Fehler", "Errore", "Error"),
    "Saisissez au moins un terme.": ("Γράψε τουλάχιστον έναν όρο.", "Enter at least one term.", "Geben Sie mindestens einen Begriff ein.", "Inserisci almeno un termine.", "Escribe al menos un término."),
    "Plage de pages invalide. Exemple : 1-3, 5, 8-10 (le document compte {0} pages).": (
        "Μη έγκυρο εύρος σελίδων. Παράδειγμα: 1-3, 5, 8-10 (το έγγραφο έχει {0} σελίδες).",
        "Invalid page range. Example: 1-3, 5, 8-10 (the document has {0} pages).",
        "Ungültiger Seitenbereich. Beispiel: 1-3, 5, 8-10 (das Dokument hat {0} Seiten).",
        "Intervallo di pagine non valido. Esempio: 1-3, 5, 8-10 (il documento ha {0} pagine).",
        "Intervalo de páginas no válido. Ejemplo: 1-3, 5, 8-10 (el documento tiene {0} páginas)."),
}


class RedactDialog(QDialog):
    def __init__(self, page_count: int, current_page: int, parent=None):
        super().__init__(parent)
        self._n = page_count
        self._current = max(0, min(current_page, page_count - 1))
        self._result = None
        self.setStyleSheet(DIALOG_STYLE)
        self.setWindowTitle(self._t("Caviarder (suppression définitive)"))
        self.setMinimumWidth(480)

        root = QVBoxLayout(self)
        self._m_search = QRadioButton(self._t("Rechercher des mots ou phrases"))
        self._m_area = QRadioButton(self._t("Une zone que je dessine sur la page"))
        self._m_search.setChecked(True)
        root.addWidget(self._m_search)
        root.addWidget(self._m_area)

        form = QFormLayout()
        self._terms = QPlainTextEdit()
        self._terms.setFixedHeight(80)
        self._case = QCheckBox(self._t("Respecter la casse"))
        self._scope = QComboBox()
        self._scope.addItem(self._t("Toutes les pages"), "all")
        self._scope.addItem(self._t("Page courante (page {0})").format(self._current + 1), "current")
        self._scope.addItem(self._t("Plage de pages"), "range")
        self._range = QLineEdit()
        self._range.setPlaceholderText(self._t("ex. 1-3, 5, 8-10"))
        self._range.setEnabled(False)
        form.addRow(self._t("Un terme par ligne :"), self._terms)
        form.addRow("", self._case)
        form.addRow(self._t("Pages :"), self._scope)
        form.addRow("", self._range)

        self._fill = QComboBox()
        self._fill.addItem(self._t("Cadre noir"), (0.0, 0.0, 0.0))
        self._fill.addItem(self._t("Cadre blanc"), (1.0, 1.0, 1.0))
        form.addRow(self._t("Apparence :"), self._fill)
        self._label = QComboBox()
        self._label.addItem(self._t("Aucune"), "none")
        self._label.addItem(self._t("CAVIARDÉ"), "default")
        self._label.addItem(self._t("Texte personnalisé…"), "custom")
        self._custom = QLineEdit()
        self._custom.setPlaceholderText(self._t("Votre étiquette"))
        self._custom.setEnabled(False)
        form.addRow(self._t("Étiquette :"), self._label)
        form.addRow("", self._custom)
        root.addLayout(form)

        note = QLabel(self._t("Les zones seront d'abord marquées pour vérification ; la suppression n'est appliquée qu'après votre confirmation."))
        note.setWordWrap(True)
        note.setStyleSheet("color: #999999; font-size: 11px;")
        root.addWidget(note)

        row = QHBoxLayout()
        row.addStretch()
        cancel = QPushButton(self._t("Annuler"))
        cancel.clicked.connect(self.reject)
        ok = QPushButton(self._t("Continuer"))
        ok.setObjectName("primary")
        ok.setDefault(True)
        ok.clicked.connect(self._accept)
        row.addWidget(cancel)
        row.addWidget(ok)
        root.addLayout(row)

        self._m_search.toggled.connect(self._update_enabled)
        self._scope.currentIndexChanged.connect(self._update_enabled)
        self._label.currentIndexChanged.connect(self._update_enabled)
        self._update_enabled()

    def _t(self, key: str) -> str:
        return tr_fb("RedactDialog", key, _FB)

    def _update_enabled(self):
        search = self._m_search.isChecked()
        for w in (self._terms, self._case, self._scope):
            w.setEnabled(search)
        self._range.setEnabled(search and self._scope.currentData() == "range")
        self._custom.setEnabled(self._label.currentData() == "custom")

    def _label_text(self) -> str | None:
        mode = self._label.currentData()
        if mode == "default":
            return self._t("CAVIARDÉ")
        if mode == "custom":
            return self._custom.text().strip() or None
        return None

    def _accept(self):
        res = {"mode": "search" if self._m_search.isChecked() else "area",
               "fill": self._fill.currentData(), "label": self._label_text(),
               "terms": [], "case": self._case.isChecked(), "pages": None}
        if res["mode"] == "search":
            res["terms"] = [t.strip() for t in self._terms.toPlainText().splitlines() if t.strip()]
            if not res["terms"]:
                QMessageBox.warning(self, self._t("Erreur"), self._t("Saisissez au moins un terme."))
                return
            scope = self._scope.currentData()
            try:
                if scope == "all":
                    res["pages"] = list(range(self._n))
                elif scope == "current":
                    res["pages"] = [self._current]
                else:
                    res["pages"] = parse_page_ranges(self._range.text(), self._n)
            except ValueError:
                QMessageBox.warning(self, self._t("Erreur"), self._t(
                    "Plage de pages invalide. Exemple : 1-3, 5, 8-10 (le document compte {0} pages).").format(self._n))
                return
        self._result = res
        self.accept()

    def get_result(self):
        return self._result
