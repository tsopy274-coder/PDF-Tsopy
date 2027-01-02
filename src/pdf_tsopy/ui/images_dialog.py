# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
"""ui/images_dialog.py — Εικόνες της σελίδας: αντικατάσταση, διαγραφή, εξαγωγή."""
from pathlib import Path
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
                             QPushButton, QLabel, QFileDialog, QMessageBox, QRadioButton,
                             QDialogButtonBox, QSpinBox, QCheckBox, QFormLayout)
from pdf_tsopy.i18n import tr_fb
from pdf_tsopy.operations import image_edit

_FB = {
    "Images de la page": {"el": "Εικόνες της σελίδας", "en": "Page images", "de": "Bilder der Seite", "it": "Immagini della pagina", "es": "Imágenes de la página"},
    "Aucune image modifiable sur cette page.": {
        "el": "Δεν υπάρχει εικόνα που να μπορεί να αλλάξει σε αυτή τη σελίδα.",
        "en": "No editable image on this page.", "de": "Kein bearbeitbares Bild auf dieser Seite.",
        "it": "Nessuna immagine modificabile in questa pagina.",
        "es": "No hay ninguna imagen editable en esta página."},
    "Remplacer…": {"el": "Αντικατάσταση…", "en": "Replace…", "de": "Ersetzen…", "it": "Sostituisci…", "es": "Reemplazar…"},
    "Supprimer": {"el": "Διαγραφή", "en": "Delete", "de": "Löschen", "it": "Elimina", "es": "Eliminar"},
    "Exporter…": {"el": "Εξαγωγή…", "en": "Export…", "de": "Exportieren…", "it": "Esporta…", "es": "Exportar…"},
    "Fermer": {"el": "Κλείσιμο", "en": "Close", "de": "Schließen", "it": "Chiudi", "es": "Cerrar"},
    "Page {0} — choisissez une image :": {
        "el": "Σελίδα {0} — διάλεξε μια εικόνα:", "en": "Page {0} — choose an image:",
        "de": "Seite {0} — Bild auswählen:",
                                                                          "it": "Pagina {0} — scegli un’immagine:",
                                                                          "es": "Página {0} — elige una imagen:"},
    "Image {0} — {1}×{2} px": {"el": "Εικόνα {0} — {1}×{2} px", "en": "Image {0} — {1}×{2} px",
                               "de": "Bild {0} — {1}×{2} px",
                                                                            "it": "Immagine {0} — {1}×{2} px",
                                                                            "es": "Imagen {0} — {1}×{2} px"},
    "Si cette image est utilisée sur plusieurs pages, elle changera partout.": {
        "el": "Αν η εικόνα χρησιμοποιείται σε περισσότερες σελίδες, θα αλλάξει παντού.",
        "en": "If this image is used on several pages, it will change everywhere.",
        "de": "Wird das Bild auf mehreren Seiten verwendet, ändert es sich überall.",
        "it": "Se questa immagine è usata in più pagine, cambierà ovunque.",
        "es": "Si esta imagen se usa en varias páginas, cambiará en todas."},
    "Supprimer cette image ?": {"el": "Να διαγραφεί αυτή η εικόνα;", "en": "Delete this image?",
                                "de": "Dieses Bild löschen?",
                                                                                           "it": "Eliminare questa immagine?",
                                                                                           "es": "¿Eliminar esta imagen?"},
    "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)": {
        "el": "Εικόνες (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)",
        "en": "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)",
        "de": "Bilder (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)",
        "it": "Immagini (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)",
        "es": "Imágenes (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)"},
    "Adapter l'image à la zone": {"el": "Προσαρμογή της εικόνας στην περιοχή", "en": "Fit the image to the area",
                                  "de": "Bild an den Bereich anpassen",
                                                                                                               "it": "Adatta l’immagine all’area",
                                                                                                               "es": "Ajustar la imagen al área"},
    "Tout l'image visible (proportions gardées, marges blanches)": {
        "el": "Να χωράει ολόκληρη (κρατά τις αναλογίες, λευκό στα άκρα)",
        "en": "Whole image visible (keeps proportions, white margins)",
        "de": "Ganzes Bild sichtbar (Proportionen bleiben, weiße Ränder)",
        "it": "Immagine intera visibile (mantiene le proporzioni, margini bianchi)",
        "es": "Imagen completa visible (mantiene las proporciones, márgenes blancos)"},
    "Remplir la zone (proportions gardées, bords coupés)": {
        "el": "Να γεμίζει την περιοχή (κρατά τις αναλογίες, κόβει τα άκρα)",
        "en": "Fill the area (keeps proportions, edges cropped)",
        "de": "Bereich füllen (Proportionen bleiben, Ränder beschnitten)",
        "it": "Riempi l’area (mantiene le proporzioni, bordi tagliati)",
        "es": "Rellenar el área (mantiene las proporciones, recorta los bordes)"},
    "Étirer (remplit la zone, proportions modifiées)": {
        "el": "Τέντωμα (γεμίζει την περιοχή, αλλάζουν οι αναλογίες)",
        "en": "Stretch (fills the area, proportions change)",
        "de": "Dehnen (füllt den Bereich, Proportionen ändern sich)",
        "it": "Allarga (riempie l’area, le proporzioni cambiano)",
        "es": "Estirar (rellena el área, cambian las proporciones)"},
    "Taille de l'image (%) :": {"el": "Μέγεθος εικόνας (%):", "en": "Image size (%):", "de": "Bildgröße (%):", "it": "Dimensione immagine (%):", "es": "Tamaño de la imagen (%):"},
    "Effacer d'abord la zone": {"el": "Να σβηστεί πρώτα η περιοχή", "en": "Erase the area first",
                                "de": "Bereich zuerst löschen",
                                                                                          "it": "Cancella prima l’area",
                                                                                          "es": "Borrar antes el área"},
    "Placer une image dans la zone…": {"el": "Τοποθέτηση εικόνας στην περιοχή…",
                                       "en": "Place an image in the area…", "de": "Bild im Bereich platzieren…",
                                       "it": "Inserisci un’immagine nell’area…",
                                       "es": "Colocar una imagen en el área…"},
    "Exporter une zone…": {"el": "Εξαγωγή περιοχής…", "en": "Export area…", "de": "Bereich exportieren…", "it": "Esporta area…", "es": "Exportar área…"},
    "Effacer une zone": {"el": "Σβήσιμο περιοχής", "en": "Erase area", "de": "Bereich löschen", "it": "Cancella area", "es": "Borrar área"},
    "Tracez un rectangle autour de la zone (Échap pour annuler)": {
        "el": "Σύρε ένα ορθογώνιο γύρω από την περιοχή (Esc για ακύρωση)",
        "en": "Drag a rectangle around the area (Esc to cancel)",
        "de": "Ziehe ein Rechteck um den Bereich (Esc zum Abbrechen)",
        "it": "Trascina un rettangolo intorno all’area (Esc per annullare)",
        "es": "Arrastra un rectángulo alrededor del área (Esc para cancelar)"},
    "Impossible de modifier l'image :\n{0}": {
        "el": "Δεν έγινε η αλλαγή στην εικόνα:\n{0}", "en": "Could not change the image:\n{0}",
        "de": "Das Bild konnte nicht geändert werden:\n{0}",
                                                                               "it": "Impossibile modificare l’immagine:\n{0}",
                                                                               "es": "No se ha podido cambiar la imagen:\n{0}"},
}


def _t(k):
    return tr_fb("ImagesDialog", k, _FB)


def apply_change(parent, document, fn):
    """Εφαρμόζει αλλαγή με checkpoint (Αναίρεση) και ανανέωση εμφάνισης. True αν πέτυχε."""
    try:
        document.checkpoint()
        fn()
        document.changed.emit()
        return True
    except Exception as e:
        try:
            document.undo()
        except Exception:
            pass
        QMessageBox.critical(parent, _t("Images de la page"),
                             _t("Impossible de modifier l'image :\n{0}").format(e))
        return False


_LAST_FIT = ["fit"]


def ask_fit(parent, with_erase=False):
    """Επιλογές προσαρμογής της νέας εικόνας στην περιοχή. Επιστρέφει dict
    {'fit': 'fit'|'fill'|'stretch', 'scale': %, 'erase': bool} ή None."""
    dlg = QDialog(parent)
    dlg.setWindowTitle(_t("Adapter l'image à la zone"))
    lay = QVBoxLayout(dlg)
    opts = (("fit", _t("Tout l'image visible (proportions gardées, marges blanches)")),
            ("fill", _t("Remplir la zone (proportions gardées, bords coupés)")),
            ("stretch", _t("Étirer (remplit la zone, proportions modifiées)")))
    btns = {}
    for key, text in opts:
        rb = QRadioButton(text)
        rb.setChecked(key == _LAST_FIT[0])
        lay.addWidget(rb)
        btns[key] = rb
    form = QFormLayout()
    spin = QSpinBox()
    spin.setRange(10, 300)
    spin.setValue(100)
    spin.setSuffix(" %")
    form.addRow(_t("Taille de l'image (%) :"), spin)
    lay.addLayout(form)
    chk = QCheckBox(_t("Effacer d'abord la zone"))
    chk.setChecked(True)
    if with_erase:
        lay.addWidget(chk)
    bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    bb.accepted.connect(dlg.accept)
    bb.rejected.connect(dlg.reject)
    lay.addWidget(bb)
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return None
    fit = next((k for k, rb in btns.items() if rb.isChecked()), "fit")
    _LAST_FIT[0] = fit
    return {"fit": fit, "scale": spin.value(), "erase": chk.isChecked() if with_erase else False}


def _pick_image(parent, title_key):
    path, _f = QFileDialog.getOpenFileName(parent, _t(title_key), "",
                                           _t("Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)"))
    return path


def do_replace(parent, document, page_index, xref):
    path = _pick_image(parent, "Remplacer…")
    if not path:
        return False
    o = ask_fit(parent)
    if o is None:
        return False
    return apply_change(parent, document,
                        lambda: image_edit.replace_image(document.fitz_doc, page_index, xref, path,
                                                         o["fit"], o["scale"]))


def do_region_place(parent, document, page_index, view_rect):
    path = _pick_image(parent, "Placer une image dans la zone…")
    if not path:
        return False
    o = ask_fit(parent, with_erase=True)
    if o is None:
        return False
    return apply_change(parent, document,
                        lambda: image_edit.place_image_in_rect(document.fitz_doc, page_index, view_rect, path,
                                                               o["fit"], o["scale"], o["erase"]))


def do_delete(parent, document, page_index, xref):
    if QMessageBox.question(parent, _t("Images de la page"),
                            _t("Supprimer cette image ?")) != QMessageBox.StandardButton.Yes:
        return False
    return apply_change(parent, document,
                        lambda: image_edit.delete_image(document.fitz_doc, page_index, xref))


def do_export(parent, document, xref):
    path, _f = QFileDialog.getSaveFileName(parent, _t("Exporter…"), "", "PNG / JPEG (*.png *.jpg *.jpeg)")
    if not path:
        return False
    try:
        image_edit.export_image(document.fitz_doc, xref, Path(path))
        return True
    except Exception as e:
        QMessageBox.critical(parent, _t("Images de la page"),
                             _t("Impossible de modifier l'image :\n{0}").format(e))
        return False


def do_region_export(parent, document, page_index, view_rect):
    path, _f = QFileDialog.getSaveFileName(parent, _t("Exporter une zone…"), "", "PNG (*.png)")
    if not path:
        return False
    try:
        image_edit.export_region(document.fitz_doc, page_index, view_rect, path)
        return True
    except Exception as e:
        QMessageBox.critical(parent, _t("Images de la page"),
                             _t("Impossible de modifier l'image :\n{0}").format(e))
        return False


def do_region_erase(parent, document, page_index, view_rect):
    return apply_change(parent, document,
                        lambda: image_edit.erase_region(document.fitz_doc, page_index, view_rect))


class ImagesDialog(QDialog):
    """document: το Document της εφαρμογής (checkpoint(), fitz_doc, changed). page_index: 0-based."""

    def __init__(self, document, page_index, parent=None):
        super().__init__(parent)
        self.document = document
        self.page_index = page_index
        self.setWindowTitle(_t("Images de la page"))
        self.resize(460, 420)
        lay = QVBoxLayout(self)
        self._head = QLabel(_t("Page {0} — choisissez une image :").format(page_index + 1))
        lay.addWidget(self._head)
        self._list = QListWidget()
        self._list.setIconSize(QSize(72, 72))
        lay.addWidget(self._list, 1)
        self._note = QLabel(_t("Si cette image est utilisée sur plusieurs pages, elle changera partout."))
        self._note.setWordWrap(True)
        lay.addWidget(self._note)
        row = QHBoxLayout()
        self._b_rep = QPushButton(_t("Remplacer…"))
        self._b_del = QPushButton(_t("Supprimer"))
        self._b_exp = QPushButton(_t("Exporter…"))
        b_close = QPushButton(_t("Fermer"))
        for b in (self._b_rep, self._b_del, self._b_exp):
            row.addWidget(b)
        row.addStretch()
        row.addWidget(b_close)
        lay.addLayout(row)
        self._b_rep.clicked.connect(self._replace)
        self._b_del.clicked.connect(self._delete)
        self._b_exp.clicked.connect(self._export)
        b_close.clicked.connect(self.accept)
        self._list.itemSelectionChanged.connect(self._sync)
        self._refresh()

    # ── βοηθητικά ──────────────────────────────────────────────
    def _doc(self):
        return self.document.fitz_doc

    def _refresh(self):
        self._list.clear()
        imgs = image_edit.list_page_images(self._doc(), self.page_index)
        if not imgs:
            self._head.setText(_t("Aucune image modifiable sur cette page."))
        for n, im in enumerate(imgs, 1):
            it = QListWidgetItem(_t("Image {0} — {1}×{2} px").format(n, im["width"], im["height"]))
            it.setData(Qt.ItemDataRole.UserRole, im["xref"])
            png = image_edit.thumbnail_png(self._doc(), im["xref"])
            if png:
                pm = QPixmap()
                pm.loadFromData(png)
                it.setIcon(QIcon(pm))
            self._list.addItem(it)
        if self._list.count():
            self._list.setCurrentRow(0)
        self._sync()

    def _xref(self):
        it = self._list.currentItem()
        return int(it.data(Qt.ItemDataRole.UserRole)) if it else None

    def _sync(self):
        on = self._xref() is not None
        for b in (self._b_rep, self._b_del, self._b_exp):
            b.setEnabled(on)

    # ── ενέργειες ──────────────────────────────────────────────
    def _replace(self):
        xref = self._xref()
        if xref is not None:
            do_replace(self, self.document, self.page_index, xref)
            self._refresh()

    def _delete(self):
        xref = self._xref()
        if xref is not None:
            do_delete(self, self.document, self.page_index, xref)
            self._refresh()

    def _export(self):
        xref = self._xref()
        if xref is not None:
            do_export(self, self.document, xref)
