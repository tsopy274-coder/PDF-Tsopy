# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""ui/page_size_dialog.py — Παράθυρο «Μέγεθος σελίδας» (κουμπί Taille της καρτέλας Page)."""
from __future__ import annotations
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox,
                             QDoubleSpinBox, QLabel, QPushButton)

from pdf_tsopy.i18n import tr_fb
from pdf_tsopy.ui.dialogs import DIALOG_STYLE

MM_TO_PT = 72.0 / 25.4

# (όνομα, πλάτος mm, ύψος mm) σε κατακόρυφη θέση
FORMATS = [
    ("A3", 297.0, 420.0),
    ("A4", 210.0, 297.0),
    ("A5", 148.0, 210.0),
    ("Letter", 215.9, 279.4),
    ("Legal", 215.9, 355.6),
]

_FB = {
    'Taille de page': {
        "el": 'Μέγεθος σελίδας',
        "en": 'Page size',
        "de": 'Seitengröße',
        "it": "Formato pagina",
        "es": "Tamaño de página"},
    'Format du papier :': {
        "el": 'Μέγεθος χαρτιού:',
        "en": 'Paper size:',
        "de": 'Papierformat:',
        "it": "Formato carta:",
        "es": "Tamaño de papel:"},
    'Personnalisé': {
        "el": 'Προσαρμοσμένο',
        "en": 'Custom',
        "de": 'Benutzerdefiniert',
        "it": "Personalizzato",
        "es": "Personalizado"},
    'Largeur :': {
        "el": 'Πλάτος:',
        "en": 'Width:',
        "de": 'Breite:',
        "it": "Larghezza:",
        "es": "Ancho:"},
    'Hauteur :': {
        "el": 'Ύψος:',
        "en": 'Height:',
        "de": 'Höhe:',
        "it": "Altezza:",
        "es": "Alto:"},
    'Orientation :': {
        "el": 'Προσανατολισμός:',
        "en": 'Orientation:',
        "de": 'Ausrichtung:',
        "it": "Orientamento:",
        "es": "Orientación:"},
    'Automatique (selon chaque page)': {
        "el": 'Αυτόματα (ανά σελίδα)',
        "en": 'Automatic (per page)',
        "de": 'Automatisch (je Seite)',
        "it": "Automatico (per ogni pagina)",
        "es": "Automática (por página)"},
    'Portrait': {
        "el": 'Κατακόρυφα',
        "en": 'Portrait',
        "de": 'Hochformat',
        "it": "Verticale",
        "es": "Vertical"},
    'Paysage': {
        "el": 'Οριζόντια',
        "en": 'Landscape',
        "de": 'Querformat',
        "it": "Orizzontale",
        "es": "Horizontal"},
    'Appliquer à :': {
        "el": 'Εφαρμογή σε:',
        "en": 'Apply to:',
        "de": 'Anwenden auf:',
        "it": "Applica a:",
        "es": "Aplicar a:"},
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
    'Contenu :': {
        "el": 'Περιεχόμενο:',
        "en": 'Content:',
        "de": 'Inhalt:',
        "it": "Contenuto:",
        "es": "Contenido:"},
    "Mettre à l'échelle pour remplir le nouveau format": {
        "el": 'Κλιμάκωση του περιεχομένου στο νέο μέγεθος',
        "en": 'Scale content to fit the new size',
        "de": 'Inhalt an die neue Größe anpassen',
        "it": "Ridimensiona il contenuto al nuovo formato",
        "es": "Ajustar el contenido al nuevo tamaño"},
    'Changer seulement le cadre de la page (contenu inchangé)': {
        "el": 'Αλλαγή μόνο του πλαισίου σελίδας (το περιεχόμενο δεν αλλάζει)',
        "en": 'Change only the page frame (content unchanged)',
        "de": 'Nur den Seitenrahmen ändern (Inhalt unverändert)',
        "it": "Cambia solo la cornice della pagina (contenuto invariato)",
        "es": "Cambiar solo el marco de la página (el contenido no cambia)"},
    'Taille actuelle : {0} × {1} mm': {
        "el": 'Τρέχον μέγεθος: {0} × {1} mm',
        "en": 'Current size: {0} × {1} mm',
        "de": 'Aktuelle Größe: {0} × {1} mm',
        "it": "Dimensioni attuali: {0} × {1} mm",
        "es": "Tamaño actual: {0} × {1} mm"},
    "Mise à l'échelle : les commentaires sont intégrés au contenu (non modifiables) ; les liens sont conservés.": {
        "el": 'Κλιμάκωση: τα σχόλια ενσωματώνονται στο περιεχόμενο (δεν επεξεργάζονται πια)· οι σύνδεσμοι διατηρούνται.',
        "en": 'Scaling: annotations are merged into the page content (no longer editable); links are kept.',
        "de": 'Skalierung: Anmerkungen werden in den Seiteninhalt eingebettet (nicht mehr bearbeitbar); Links bleiben erhalten.',
        "it": "Ridimensionamento: le annotazioni vengono unite al contenuto della pagina (non più modificabili); i link restano.",
        "es": "Al ajustar el tamaño, las anotaciones se integran en el contenido de la página (ya no se pueden editar); los enlaces se conservan."},
    'Appliquer': {
        "el": 'Εφαρμογή',
        "en": 'Apply',
        "de": 'Anwenden',
        "it": "Applica",
        "es": "Aplicar"},
    'Annuler': {
        "el": 'Ακύρωση',
        "en": 'Cancel',
        "de": 'Abbrechen',
        "it": "Annulla",
        "es": "Cancelar"},
}


class PageSizeDialog(QDialog):
    """Επιλογή μεγέθους (A4, Letter… ή δικό σου), προσανατολισμού, σελίδων και τρόπου εφαρμογής."""

    def __init__(self, doc, current_page: int, parent=None):
        super().__init__(parent)
        self._n = len(doc)
        self._current = max(0, min(current_page, self._n - 1))
        self.setStyleSheet(DIALOG_STYLE)
        self.setWindowTitle(self._t("Taille de page"))
        self.setMinimumWidth(460)
        self._result = None

        layout = QVBoxLayout(self)
        r = doc[self._current].rect
        info = QLabel(self._t("Taille actuelle : {0} × {1} mm").format(
            round(r.width / MM_TO_PT), round(r.height / MM_TO_PT)))
        layout.addWidget(info)

        form = QFormLayout()
        self._fmt = QComboBox()
        for name, _, _ in FORMATS:
            self._fmt.addItem(name)
        self._fmt.addItem(self._t("Personnalisé"))
        self._fmt.setCurrentIndex(1)   # A4
        form.addRow(self._t("Format du papier :"), self._fmt)

        dims = QHBoxLayout()
        self._w = QDoubleSpinBox(); self._h = QDoubleSpinBox()
        for sp in (self._w, self._h):
            sp.setRange(20.0, 5000.0); sp.setDecimals(1); sp.setSuffix(" mm")
        dims.addWidget(QLabel(self._t("Largeur :"))); dims.addWidget(self._w)
        dims.addWidget(QLabel(self._t("Hauteur :"))); dims.addWidget(self._h)
        form.addRow(dims)

        self._orient = QComboBox()
        self._orient.addItem(self._t("Automatique (selon chaque page)"), "auto")
        self._orient.addItem(self._t("Portrait"), "portrait")
        self._orient.addItem(self._t("Paysage"), "landscape")
        form.addRow(self._t("Orientation :"), self._orient)

        self._scope = QComboBox()
        self._scope.addItem(self._t("Toutes les pages"), "all")
        self._scope.addItem(self._t("Page courante (page {0})").format(self._current + 1), "current")
        form.addRow(self._t("Appliquer à :"), self._scope)

        self._mode = QComboBox()
        self._mode.addItem(self._t("Mettre à l'échelle pour remplir le nouveau format"), "scale")
        self._mode.addItem(self._t("Changer seulement le cadre de la page (contenu inchangé)"), "frame")
        form.addRow(self._t("Contenu :"), self._mode)
        layout.addLayout(form)

        self._note = QLabel(self._t(
            "Mise à l'échelle : les commentaires sont intégrés au contenu (non modifiables) ; les liens sont conservés."))
        self._note.setWordWrap(True)
        self._note.setStyleSheet("color: #999999; font-size: 11px;")
        layout.addWidget(self._note)

        row = QHBoxLayout()
        row.addStretch()
        cancel = QPushButton(self._t("Annuler"))
        cancel.clicked.connect(self.reject)
        ok = QPushButton(self._t("Appliquer"))
        ok.setObjectName("primary")
        ok.setDefault(True)
        ok.clicked.connect(self._accept)
        row.addWidget(cancel)
        row.addWidget(ok)
        layout.addLayout(row)

        self._fmt.currentIndexChanged.connect(self._format_changed)
        self._mode.currentIndexChanged.connect(
            lambda: self._note.setVisible(self._mode.currentData() == "scale"))
        self._format_changed()

    def _t(self, key: str) -> str:
        return tr_fb("PageSizeDialog", key, _FB)

    def _format_changed(self):
        idx = self._fmt.currentIndex()
        custom = idx >= len(FORMATS)
        self._w.setEnabled(custom)
        self._h.setEnabled(custom)
        if not custom:
            _, w, h = FORMATS[idx]
            self._w.setValue(w)
            self._h.setValue(h)

    def _accept(self):
        w_mm, h_mm = self._w.value(), self._h.value()
        pages = (list(range(self._n)) if self._scope.currentData() == "all"
                 else [self._current])
        self._result = {
            "w": w_mm * MM_TO_PT,          # σημεία PDF
            "h": h_mm * MM_TO_PT,
            "orientation": self._orient.currentData(),
            "pages": pages,
            "scale": self._mode.currentData() == "scale",
        }
        self.accept()

    def get_result(self):
        return self._result
