# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""ui/image_export_dialog.py — Παράθυρο «PDF → Εικόνες» (καρτέλα Convertir)."""
from __future__ import annotations
from pathlib import Path

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox,
                             QSpinBox, QLabel, QLineEdit, QPushButton, QCheckBox,
                             QFileDialog, QMessageBox)

from pdf_tsopy.i18n import tr_fb
from pdf_tsopy.operations.convert import parse_page_ranges
from pdf_tsopy.ui.dialogs import DIALOG_STYLE

_FB = {
    'Exporter en images': {
        "el": 'Εξαγωγή σε εικόνες',
        "en": 'Export as images',
        "de": 'Als Bilder exportieren',
        "it": "Esporta come immagini",
        "es": "Exportar como imágenes"},
    'Format :': {
        "el": 'Μορφή:',
        "en": 'Format:',
        "de": 'Format:',
        "it": "Formato:",
        "es": "Formato:"},
    'Résolution :': {
        "el": 'Ανάλυση:',
        "en": 'Resolution:',
        "de": 'Auflösung:',
        "it": "Risoluzione:",
        "es": "Resolución:"},
    'Taille de la page courante : {0} × {1} px': {
        "el": 'Μέγεθος τρέχουσας σελίδας: {0} × {1} px',
        "en": 'Current page size: {0} × {1} px',
        "de": 'Größe der aktuellen Seite: {0} × {1} px',
        "it": "Dimensioni pagina corrente: {0} × {1} px",
        "es": "Tamaño de la página actual: {0} × {1} px"},
    'Pages :': {
        "el": 'Σελίδες:',
        "en": 'Pages:',
        "de": 'Seiten:',
        "it": "Pagine:",
        "es": "Páginas:"},
    'Toutes les pages': {
        "el": 'Όλες οι σελίδες',
        "en": 'All pages',
        "de": 'Alle Seiten',
        "it": "Tutte le pagine",
        "es": "Todas las páginas"},
    'Page courante (page {0})': {
        "el": 'Τρέχουσα σελίδα (σελίδα {0})',
        "en": 'Current page (page {0})',
        "de": 'Aktuelle Seite (Seite {0})',
        "it": "Pagina corrente (pagina {0})",
        "es": "Página actual (página {0})"},
    'Plage de pages': {
        "el": 'Εύρος σελίδων',
        "en": 'Page range',
        "de": 'Seitenbereich',
        "it": "Intervallo di pagine",
        "es": "Intervalo de páginas"},
    'ex. 1-3, 5, 8-10': {
        "el": 'π.χ. 1-3, 5, 8-10',
        "en": 'e.g. 1-3, 5, 8-10',
        "de": 'z. B. 1-3, 5, 8-10',
        "it": "ad es. 1-3, 5, 8-10",
        "es": "p. ej. 1-3, 5, 8-10"},
    'Qualité (JPG / WEBP) :': {
        "el": 'Ποιότητα (JPG / WEBP):',
        "en": 'Quality (JPG / WEBP):',
        "de": 'Qualität (JPG / WEBP):',
        "it": "Qualità (JPG / WEBP):",
        "es": "Calidad (JPG / WEBP):"},
    'Niveaux de gris': {
        "el": 'Αποχρώσεις του γκρι',
        "en": 'Grayscale',
        "de": 'Graustufen',
        "it": "Scala di grigi",
        "es": "Escala de grises"},
    'Dossier de sortie :': {
        "el": 'Φάκελος εξόδου:',
        "en": 'Output folder:',
        "de": 'Ausgabeordner:',
        "it": "Cartella di destinazione:",
        "es": "Carpeta de destino:"},
    'Parcourir…': {
        "el": 'Αναζήτηση…',
        "en": 'Browse…',
        "de": 'Durchsuchen…',
        "it": "Sfoglia…",
        "es": "Examinar…"},
    'Choisir le dossier de sortie': {
        "el": 'Επιλογή φακέλου εξόδου',
        "en": 'Choose the output folder',
        "de": 'Ausgabeordner wählen',
        "it": "Scegli la cartella di destinazione",
        "es": "Elegir la carpeta de destino"},
    'Préfixe des fichiers :': {
        "el": 'Πρόθεμα ονομάτων αρχείων:',
        "en": 'File name prefix:',
        "de": 'Dateinamen-Präfix:',
        "it": "Prefisso del nome file:",
        "es": "Prefijo del nombre de archivo:"},
    'Exporter': {
        "el": 'Εξαγωγή',
        "en": 'Export',
        "de": 'Exportieren',
        "it": "Esporta",
        "es": "Exportar"},
    'Annuler': {
        "el": 'Ακύρωση',
        "en": 'Cancel',
        "de": 'Abbrechen',
        "it": "Annulla",
        "es": "Cancelar"},
    'Plage de pages invalide. Exemple : 1-3, 5, 8-10 (le document compte {0} pages).': {
        "el": 'Μη έγκυρο εύρος σελίδων. Παράδειγμα: 1-3, 5, 8-10 (το έγγραφο έχει {0} σελίδες).',
        "en": 'Invalid page range. Example: 1-3, 5, 8-10 (the document has {0} pages).',
        "de": 'Ungültiger Seitenbereich. Beispiel: 1-3, 5, 8-10 (das Dokument hat {0} Seiten).',
        "it": "Intervallo di pagine non valido. Esempio: 1-3, 5, 8-10 (il documento ha {0} pagine).",
        "es": "Intervalo de páginas no válido. Ejemplo: 1-3, 5, 8-10 (el documento tiene {0} páginas)."},
    'Choisissez un dossier de sortie.': {
        "el": 'Επίλεξε φάκελο εξόδου.',
        "en": 'Choose an output folder.',
        "de": 'Wählen Sie einen Ausgabeordner.',
        "it": "Scegli una cartella di destinazione.",
        "es": "Elige una carpeta de destino."},
    "Les images sont créées sur votre ordinateur ; aucune donnée n'est envoyée.": {
        "el": 'Οι εικόνες δημιουργούνται στον υπολογιστή σου· δεν αποστέλλονται δεδομένα.',
        "en": 'Images are created on your computer; no data is sent anywhere.',
        "de": 'Die Bilder werden auf Ihrem Computer erstellt; es werden keine Daten gesendet.',
        "it": "Le immagini vengono create sul tuo computer; nessun dato viene inviato.",
        "es": "Las imágenes se crean en tu ordenador; no se envía ningún dato."},
    'Erreur': {
        "el": 'Σφάλμα',
        "en": 'Error',
        "de": 'Fehler',
        "it": "Errore",
        "es": "Error"},
}


FORMATS = ("png", "jpg", "webp", "tiff", "bmp")


class ImageExportDialog(QDialog):
    """Μορφή, ανάλυση (DPI), σελίδες, ποιότητα, φάκελος εξόδου και πρόθεμα ονομάτων."""

    def __init__(self, doc, current_page: int, default_dir: str, default_prefix: str, parent=None):
        super().__init__(parent)
        self._n = len(doc)
        self._current = max(0, min(current_page, self._n - 1))
        self._page_rect = doc[self._current].rect
        self._result = None
        self.setStyleSheet(DIALOG_STYLE)
        self.setWindowTitle(self._t("Exporter en images"))
        self.setMinimumWidth(480)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self._fmt = QComboBox()
        for f in FORMATS:
            self._fmt.addItem(f.upper(), f)
        form.addRow(self._t("Format :"), self._fmt)

        self._dpi = QSpinBox()
        self._dpi.setRange(36, 1200)
        self._dpi.setSingleStep(25)
        self._dpi.setValue(150)
        self._dpi.setSuffix(" DPI")
        form.addRow(self._t("Résolution :"), self._dpi)
        self._size_lbl = QLabel("")
        self._size_lbl.setStyleSheet("color: #999999; font-size: 11px;")
        form.addRow("", self._size_lbl)

        self._scope = QComboBox()
        self._scope.addItem(self._t("Toutes les pages"), "all")
        self._scope.addItem(self._t("Page courante (page {0})").format(self._current + 1), "current")
        self._scope.addItem(self._t("Plage de pages"), "range")
        form.addRow(self._t("Pages :"), self._scope)
        self._range = QLineEdit()
        self._range.setPlaceholderText(self._t("ex. 1-3, 5, 8-10"))
        self._range.setEnabled(False)
        form.addRow("", self._range)

        self._q_lbl = QLabel(self._t("Qualité (JPG / WEBP) :"))
        self._quality = QSpinBox()
        self._quality.setRange(1, 100)
        self._quality.setValue(90)
        form.addRow(self._q_lbl, self._quality)

        self._gray = QCheckBox(self._t("Niveaux de gris"))
        form.addRow("", self._gray)

        row = QHBoxLayout()
        self._folder = QLineEdit(default_dir)
        browse = QPushButton(self._t("Parcourir…"))
        browse.clicked.connect(self._browse)
        row.addWidget(self._folder)
        row.addWidget(browse)
        form.addRow(self._t("Dossier de sortie :"), row)

        self._prefix = QLineEdit(default_prefix)
        form.addRow(self._t("Préfixe des fichiers :"), self._prefix)
        layout.addLayout(form)

        note = QLabel(self._t("Les images sont créées sur votre ordinateur ; aucune donnée n'est envoyée."))
        note.setWordWrap(True)
        note.setStyleSheet("color: #999999; font-size: 11px;")
        layout.addWidget(note)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel = QPushButton(self._t("Annuler"))
        cancel.clicked.connect(self.reject)
        ok = QPushButton(self._t("Exporter"))
        ok.setObjectName("primary")
        ok.setDefault(True)
        ok.clicked.connect(self._accept)
        btns.addWidget(cancel)
        btns.addWidget(ok)
        layout.addLayout(btns)

        self._dpi.valueChanged.connect(self._update_size)
        self._fmt.currentIndexChanged.connect(self._update_fmt)
        self._scope.currentIndexChanged.connect(
            lambda: self._range.setEnabled(self._scope.currentData() == "range"))
        self._update_size()
        self._update_fmt()

    def _t(self, key: str) -> str:
        return tr_fb("ImageExportDialog", key, _FB)

    def _update_size(self):
        z = self._dpi.value() / 72.0
        self._size_lbl.setText(self._t("Taille de la page courante : {0} × {1} px").format(
            int(self._page_rect.width * z), int(self._page_rect.height * z)))

    def _update_fmt(self):
        lossy = self._fmt.currentData() in ("jpg", "webp")
        self._q_lbl.setVisible(lossy)
        self._quality.setVisible(lossy)

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, self._t("Choisir le dossier de sortie"),
                                             self._folder.text() or "")
        if d:
            self._folder.setText(d)

    def _accept(self):
        folder = self._folder.text().strip()
        if not folder:
            QMessageBox.warning(self, self._t("Erreur"), self._t("Choisissez un dossier de sortie."))
            return
        scope = self._scope.currentData()
        try:
            if scope == "all":
                pages = list(range(self._n))
            elif scope == "current":
                pages = [self._current]
            else:
                pages = parse_page_ranges(self._range.text(), self._n)
        except ValueError:
            QMessageBox.warning(
                self, self._t("Erreur"),
                self._t("Plage de pages invalide. Exemple : 1-3, 5, 8-10 (le document compte {0} pages).").format(self._n))
            return
        prefix = self._prefix.text().strip() or "page"
        for ch in '<>:"/\\|?*':   # χαρακτήρες που δεν επιτρέπονται σε ονόματα αρχείων των Windows
            prefix = prefix.replace(ch, "_")
        self._result = {
            "fmt": self._fmt.currentData(),
            "dpi": self._dpi.value(),
            "pages": pages,
            "quality": self._quality.value(),
            "grayscale": self._gray.isChecked(),
            "folder": folder,
            "prefix": prefix,
        }
        self.accept()

    def get_result(self):
        return self._result
