# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Καρτέλα «Επεξεργασία» (Edit) της κορδέλας του PDF-Tsopy.

Περιέχει τα κουμπιά για επεξεργασία κειμένου, προσθήκη κειμένου / εικόνας /
υδατογραφήματος / υπογραφής / συνδέσμου, φόρμες, απαλοιφή (caviardage) κ.λπ.
Κάθε προσθήκη περνά από ένα checkpoint του εγγράφου ώστε η «Διαγραφή
τελευταίας προσθήκης» και η άρνηση του χρήστη να μπορούν να την αναιρέσουν.
"""
from __future__ import annotations

import io
import math

import pymupdf
from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QMenu,
    QMessageBox,
    QPushButton,
    QWidget,
)

from pdf_tsopy import donation
from pdf_tsopy.i18n import get_language, tr_fb
from pdf_tsopy.operations import fonts, forms, redact
from pdf_tsopy.operations.edit import add_watermark
from pdf_tsopy.operations.layout import wrap_lines

# Πίνακας μεταφράσεων: γαλλικό κλειδί -> (el, en, de)
_FB = {
    'Formulaire': ('Φόρμα', 'Form', 'Formular', "Modulo", "Formulario"),
    'Caviarder': ('Απαλοιφή', 'Redact', 'Schwärzen', "Oscura", "Censurar"),
    'Comparer': ('Σύγκριση PDF', 'Compare PDF', 'PDF vergleichen', "Confronta PDF", "Comparar PDF"),
    'Modifier le texte': ('Διόρθωση\nκειμένου', 'Edit\nText', 'Text\nbearbeiten', "Modifica\ntesto", "Editar\ntexto"),
    'OCR': ('OCR —\nΑναζητήσιμο', 'OCR —\nSearchable', 'OCR —\nDurchsuchbar', "OCR —\nRicercabile", "OCR —\nCon búsqueda"),
    'Scanner': ('Σάρωση', 'Scan', 'Scannen', "Scansiona", "Escanear"),
    'Imprimer': ('Εκτύπωση', 'Print', 'Drucken', "Stampa", "Imprimir"),
    'Remplir le formulaire': ('Συμπλήρωση φόρμας', 'Fill in the form', 'Formular ausfüllen', "Compila il modulo", "Rellenar el formulario"),
    'Créer un champ de formulaire': ('Δημιουργία πεδίου φόρμας', 'Create a form field', 'Formularfeld erstellen', "Crea un campo modulo", "Crear un campo de formulario"),
    'champ': ('πεδίο', 'field', 'feld', "campo", "campo"),
    'Ce document ne contient aucun champ de formulaire.': ('Αυτό το έγγραφο δεν έχει πεδία φόρμας.', 'This document contains no form fields.', 'Dieses Dokument enthält keine Formularfelder.', "Questo documento non contiene campi modulo.", "Este documento no tiene campos de formulario."),
    "Ce document n'est pas un PDF modifiable.": ('Αυτό το έγγραφο δεν είναι επεξεργάσιμο PDF.', 'This document is not an editable PDF.', 'Dieses Dokument ist kein bearbeitbares PDF.', "Questo documento non è un PDF modificabile.", "Este documento no es un PDF editable."),
    'Impossible de modifier le formulaire :\n{0}': ('Δεν άλλαξε η φόρμα:\n{0}', 'Could not change the form:\n{0}', 'Das Formular konnte nicht geändert werden:\n{0}', "Impossibile modificare il modulo:\n{0}", "No se ha podido cambiar el formulario:\n{0}"),
    'Impossible de créer la page vierge :\n{0}': ('Δεν δημιουργήθηκε η κενή σελίδα:\n{0}', 'Could not create the blank page:\n{0}', 'Die leere Seite konnte nicht erstellt werden:\n{0}', "Impossibile creare la pagina vuota:\n{0}", "No se ha podido crear la página en blanco:\n{0}"),
    'Zone à caviarder': ('Περιοχή απαλοιφής', 'Area to redact', 'Zu schwärzender Bereich', "Area da oscurare", "Área que censurar"),
    'Aucune occurrence trouvée.': ('Δεν βρέθηκε καμία εμφάνιση.', 'No occurrences found.', 'Keine Treffer gefunden.', "Nessuna corrispondenza trovata.", "No se ha encontrado ninguna coincidencia."),
    'Impossible de caviarder :\n{0}': ('Δεν έγινε η απαλοιφή:\n{0}', 'Could not redact:\n{0}', 'Schwärzen nicht möglich:\n{0}', "Impossibile oscurare:\n{0}", "No se ha podido censurar:\n{0}"),
    'Caviarder (suppression définitive)': ('Απαλοιφή (οριστική διαγραφή)', 'Redact (permanent removal)', 'Schwärzen (endgültiges Entfernen)', "Oscura (rimozione definitiva)", "Censurar (eliminación definitiva)"),
    '{0} zone(s) sur {1} page(s) seront supprimées DÉFINITIVEMENT du document.': ('{0} περιοχή(ες) σε {1} σελίδα(ες) θα διαγραφούν ΟΡΙΣΤΙΚΑ από το έγγραφο.', '{0} area(s) on {1} page(s) will be PERMANENTLY removed from the document.', '{0} Bereich(e) auf {1} Seite(n) werden ENDGÜLTIG aus dem Dokument entfernt.', "{0} area/e in {1} pagina/e saranno rimosse DEFINITIVAMENTE dal documento.", "{0} área(s) en {1} página(s) se eliminarán DEFINITIVAMENTE del documento."),
    "Les zones concernées sont marquées en rouge dans le document. Tant que vous n'avez pas enregistré, Annuler (Ctrl+Z) permet de revenir en arrière.": ('Οι περιοχές είναι σημειωμένες με κόκκινο στο έγγραφο. Όσο δεν έχεις αποθηκεύσει, η Αναίρεση (Ctrl+Z) επαναφέρει την προηγούμενη κατάσταση.', 'The areas are marked in red in the document. Until you save, Undo (Ctrl+Z) restores the previous state.', 'Die Bereiche sind im Dokument rot markiert. Solange Sie nicht gespeichert haben, stellt Rückgängig (Strg+Z) den vorherigen Zustand wieder her.', "Le aree sono segnate in rosso nel documento. Finché non salvi, Annulla (Ctrl+Z) ripristina lo stato precedente.", "Las áreas están marcadas en rojo en el documento. Mientras no guardes, Deshacer (Ctrl+Z) recupera el estado anterior."),
    'Appliquer la suppression': ('Εφαρμογή διαγραφής', 'Apply removal', 'Entfernen anwenden', "Applica la rimozione", "Aplicar la eliminación"),
    'Annuler': ('Ακύρωση', 'Cancel', 'Abbrechen', "Annulla", "Cancelar"),
    '{0} zone(s) supprimée(s). Enregistrez le document pour conserver le résultat.': ('Διαγράφηκαν {0} περιοχή(ες). Αποθήκευσε το έγγραφο για να κρατήσεις το αποτέλεσμα.', '{0} area(s) removed. Save the document to keep the result.', '{0} Bereich(e) entfernt. Speichern Sie das Dokument, um das Ergebnis zu behalten.', "{0} area/e rimosse. Salva il documento per conservare il risultato.", "{0} área(s) eliminada(s). Guarda el documento para conservar el resultado."),
    'Attention': ('Προσοχή', 'Warning', 'Achtung', "Attenzione", "Atención"),
    "Ouvrez d'abord un PDF.": ('Άνοιξε πρώτα ένα PDF.', 'Open a PDF first.', 'Öffnen Sie zuerst ein PDF.', "Apri prima un PDF.", "Abre primero un PDF."),
    'Information': ('Πληροφορία', 'Information', 'Information', "Informazione", "Información"),
    "L'édition du texte est disponible dans l'onglet « Annoter ».": ('Η επεξεργασία κειμένου είναι διαθέσιμη από την καρτέλα «Σχολιασμός».', 'Text editing is available from the “Annotate” tab.', 'Die Textbearbeitung ist im Reiter „Kommentieren“ verfügbar.', "La modifica del testo è disponibile nella scheda «Commenta».", "La edición de texto está en la pestaña «Anotar»."),
    'Taille des caractères (pt) :': ('Μέγεθος γραμμάτων (pt):', 'Font size (pt):', 'Schriftgröße (pt):', "Dimensione carattere (pt):", "Tamaño de letra (pt):"),
    'Placement': ('Τοποθέτηση', 'Placement', 'Platzierung', "Posizionamento", "Colocación"),
    "Terminez ou supprimez d'abord l'élément en cours de placement.": ('Ολοκλήρωσε ή διέγραψε πρώτα το στοιχείο που τοποθετείς τώρα.', 'Finish or delete the item you are placing first.', 'Schließen Sie das aktuelle Element zuerst ab oder löschen Sie es.', "Completa o elimina prima l’elemento che stai posizionando.", "Termina o elimina primero el elemento que estás colocando."),
    'Le visionneur ne prend pas en charge le placement.': ('Ο viewer δεν υποστηρίζει τοποθέτηση.', 'The viewer does not support placement.', 'Der Viewer unterstützt keine Platzierung.', "Il visualizzatore non supporta il posizionamento.", "El visor no permite colocar elementos."),
    "Impossible de placer l'élément :\n{0}": ('Δεν έγινε η τοποθέτηση:\n{0}', 'Could not place the item:\n{0}', 'Element konnte nicht platziert werden:\n{0}', "Impossibile posizionare l’elemento:\n{0}", "No se ha podido colocar el elemento:\n{0}"),
    'Confirmation': ('Επιβεβαίωση', 'Confirmation', 'Bestätigung', "Conferma", "Confirmación"),
    'Garder ici ?': ('Να μείνει εδώ;', 'Keep it here?', 'Hier belassen?', "Lasciarlo qui?", "¿Dejarlo aquí?"),
    'Oui': ('Ναι', 'Yes', 'Ja', "Sì", "Sí"),
    'Non': ('Όχι', 'No', 'Nein', "No", "No"),
    'Suppression': ('Διαγραφή', 'Delete', 'Löschen', "Elimina", "Eliminar"),
    'Aucun ajout récent à supprimer ici.\nPour des modifications plus anciennes, utilisez Annuler (Ctrl+Z).': ('Δεν υπάρχει πρόσφατη προσθήκη που να μπορεί να διαγραφεί από εδώ.\nΓια παλαιότερες αλλαγές χρησιμοποίησε την Αναίρεση (Ctrl+Z).', 'There is no recent addition that can be deleted from here.\nFor older changes, use Undo (Ctrl+Z).', 'Es gibt keine kürzliche Ergänzung, die hier gelöscht werden kann.\nFür ältere Änderungen verwenden Sie Rückgängig (Strg+Z).', "Non c’è un’aggiunta recente che si possa eliminare da qui.\nPer le modifiche precedenti usa Annulla (Ctrl+Z).", "No hay ningún elemento reciente que se pueda eliminar desde aquí.\nPara cambios anteriores, usa Deshacer (Ctrl+Z)."),
    'Supprimer\ndernier ajout': ('Διαγραφή\nτελευταίας', 'Delete\nlast addition', 'Letzte\nEinfügung löschen', "Elimina\nultima aggiunta", "Eliminar\nel último"),
    'Texte du filigrane :': ('Κείμενο υδατογραφήματος:', 'Watermark text:', 'Wasserzeichentext:', "Testo della filigrana:", "Texto de la marca de agua:"),
    'Le filigrane a été ajouté.': ('Το υδατογράφημα προστέθηκε.', 'The watermark was added.', 'Das Wasserzeichen wurde hinzugefügt.', "La filigrana è stata aggiunta.", "Se ha añadido la marca de agua."),
    "Impossible d'ajouter le filigrane :\n{0}": ('Δεν μπήκε το υδατογράφημα:\n{0}', 'Could not add the watermark:\n{0}', 'Wasserzeichen konnte nicht hinzugefügt werden:\n{0}', "Impossibile aggiungere la filigrana:\n{0}", "No se ha podido añadir la marca de agua:\n{0}"),
    'La compression se fait depuis le menu « Fichier ».': ('Η συμπίεση γίνεται από το μενού «Αρχείο».', 'Compression is done from the “File” menu.', 'Die Komprimierung erfolgt über das Menü „Datei“.', "La compressione si fa dal menu «File».", "La compresión se hace desde el menú «Archivo»."),
    "L'OCR se fait depuis l'onglet « Convertir ».": ('Η λειτουργία OCR γίνεται από την καρτέλα «Μετατροπή».', 'OCR is done from the “Convert” tab.', 'OCR erfolgt im Reiter „Konvertieren“.', "L’OCR si fa dalla scheda «Converti».", "El OCR se hace desde la pestaña «Convertir»."),
    "Entrez l'URL (ex. https://google.com) :": ('Δώσε URL (π.χ. https://google.com):', 'Enter the URL (e.g. https://google.com):', 'URL eingeben (z. B. https://google.com):', "Inserisci l’URL (ad es. https://google.com):", "Escribe la URL (p. ej. https://google.com):"),
    "Afficher aussi l'adresse du lien sous forme de texte sur la page ?": ('Να εμφανίζεται και η διεύθυνση του συνδέσμου ως κείμενο στη σελίδα;', 'Also show the link address as text on the page?', 'Link-Adresse auch als Text auf der Seite anzeigen?', "Mostrare anche l’indirizzo del link come testo nella pagina?", "¿Mostrar también la dirección del enlace como texto en la página?"),
    'Lien ajouté :\n{0}': ('Προστέθηκε σύνδεσμος:\n{0}', 'Link added:\n{0}', 'Link hinzugefügt:\n{0}', "Link aggiunto:\n{0}", "Enlace añadido:\n{0}"),
    "Impossible d'ajouter le lien :\n{0}": ('Δεν μπήκε ο σύνδεσμος:\n{0}', 'Could not add the link:\n{0}', 'Link konnte nicht hinzugefügt werden:\n{0}', "Impossibile aggiungere il link:\n{0}", "No se ha podido añadir el enlace:\n{0}"),
    'Erreur': ('Σφάλμα', 'Error', 'Fehler', "Errore", "Error"),
}

# Πρόσημο γωνίας: η οθόνη γυρίζει δεξιόστροφα, το PyMuPDF αριστερόστροφα.
_ROT_SIGN = -1



class TabModifier(QWidget):
    """Ribbon tab "Edit": add/modify content in the open PDF."""

    def __init__(self, document, viewer, parent=None):
        super().__init__(parent)
        self.document = document
        self.viewer = viewer
        self._floating = None
        self._last_add = None
        self._redact_opts = {}
        self._build_ui()

    # ------------------------------------------------------------------ UI
    def _t(self, key):
        return tr_fb("TabModifier", key, _FB)

    def _build_ui(self):
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 0, 6, 0)
        lay.setSpacing(5)

        def make_btn(text, callback):
            b = QPushButton(text)
            b.setFixedSize(85, 70)
            b.setStyleSheet(
                "QPushButton { background: transparent; border: 1px solid transparent;"
                " border-radius: 4px; color: #F0F0F0; font-size: 11px; }"
                "QPushButton:hover { background: rgba(255,255,255,30); }"
            )
            b.clicked.connect(lambda _checked=False: callback())
            return b

        t = self._t
        specs = [
            ("✏️\n" + t("Modifier le texte"), self._edit_text),
            ("T\n" + t("Ajouter\ntexte"), self._add_text),
            ("🖼️\n" + t("Ajouter\nimage"), self._add_image),
            ("💧\n" + t("Filigrane"), self._add_watermark),
            ("✍️\n" + t("Signature\n/ Tampon"), self._add_signature),
            ("🔀\n" + t("Comparer"), self._compare_pdfs),
            ("🔍\n" + t("OCR"), self._run_ocr),
            ("🔗\n" + t("Lien"), self._add_link),
            ("📝\n" + t("Formulaire") + " ▾", self._forms_menu),
            ("▮\n" + t("Caviarder"), self._redact),
            ("🗑\n" + t("Supprimer\ndernier ajout"), self._delete_last_add),
        ]
        for text, cb in specs:
            b = make_btn(text, cb)
            if cb == self._forms_menu:
                self.btn_forms = b
            lay.addWidget(b)
        lay.addStretch(1)

    # ------------------------------------------------------------- helpers
    def _get_doc(self):
        return self.document

    def _get_current_page(self):
        try:
            return int(self.viewer.current_page_index)
        except Exception:
            return 0

    def _save_and_refresh(self):
        self.document.changed.emit()

    def _ask_yes_no(self, question):
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(self._t("Confirmation"))
        box.setText(question)
        yes = box.addButton(self._t("Oui"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(self._t("Non"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(yes)
        box.exec()
        return box.clickedButton() is yes

    def _pro_ok(self):
        return bool(donation.require_activation(self))

    def _open_doc_or_warn(self):
        doc = self._get_doc()
        if not doc.is_open:
            QMessageBox.warning(self, self._t("Attention"), self._t("Ouvrez d'abord un PDF."))
            return None
        return doc

    def _pdf_doc_or_warn(self):
        doc = self._get_doc()
        if not doc.is_open:
            QMessageBox.warning(self, self._t("Attention"), self._t("Ouvrez d'abord un PDF."))
            return None
        if not getattr(doc, "is_pdf", True):
            QMessageBox.warning(
                self, self._t("Attention"), self._t("Ce document n'est pas un PDF modifiable.")
            )
            return None
        return doc

    def _floating_alive(self):
        if self._floating is None:
            return False
        try:
            return bool(self._floating.isVisible())
        except RuntimeError:
            return False

    def _warn_placing(self):
        QMessageBox.warning(
            self,
            self._t("Placement"),
            self._t("Terminez ou supprimez d'abord l'élément en cours de placement."),
        )

    def _on_item_cancelled(self, *_args):
        self._floating = None

    def _start_placing(self, data, page_index):
        if self._floating_alive():
            self._warn_placing()
            return False
        if not hasattr(self.viewer, "show_floating_item"):
            QMessageBox.critical(
                self,
                self._t("Erreur"),
                self._t("Le visionneur ne prend pas en charge le placement."),
            )
            return False
        try:
            self._floating = self.viewer.show_floating_item(
                data, page_index, self._on_item_committed, self._on_item_cancelled
            )
            if self._floating is None:
                return False
            self.viewer.ensureWidgetVisible(self._floating, 20, 20)
            return True
        except Exception as exc:
            QMessageBox.critical(
                self,
                self._t("Erreur"),
                self._t("Impossible de placer l'élément :\n{0}").format(exc),
            )
            return False

    def _unique_field_name(self, doc):
        try:
            names = {f["name"] for f in forms.list_fields(doc)}
        except Exception:
            names = set()
        base = self._t("champ")
        n = 1
        while f"{base}{n}" in names:
            n += 1
        return f"{base}{n}"

    # ------------------------------------------------------ undo bookkeeping
    def _checkpoint(self, doc):
        """Push a checkpoint and return its token (the bytes object pushed)."""
        doc.checkpoint()
        stack = getattr(doc, "_undo_stack", None)
        return stack[-1] if stack else None

    def _drop_checkpoint(self, doc, token):
        stack = getattr(doc, "_undo_stack", None)
        if token is not None and stack and stack[-1] is token:
            stack.pop()

    def _undo_last_add(self, doc, token):
        stack = getattr(doc, "_undo_stack", None)
        if token is not None and stack and stack[-1] is token:
            doc.undo()
            return True
        return False

    def _delete_last_add(self):
        doc = self._pdf_doc_or_warn()
        if doc is None:
            return
        if self._last_add is None or not self._undo_last_add(doc, self._last_add):
            QMessageBox.information(
                self,
                self._t("Suppression"),
                self._t(
                    "Aucun ajout récent à supprimer ici.\n"
                    "Pour des modifications plus anciennes, utilisez Annuler (Ctrl+Z)."
                ),
            )
            return
        self._last_add = None
        doc.changed.emit()

    # ------------------------------------------------------ starting actions
    def _edit_text(self):
        doc = self._open_doc_or_warn()
        if doc is None:
            return
        token = None
        try:
            from pdf_tsopy.ui.edit_text_dialog import EditTextDialog

            page = self._get_current_page()
            token = self._checkpoint(doc)
            dlg = EditTextDialog(
                doc.fitz_doc,
                self,
                page_count=len(doc.fitz_doc),
                current_page=page,
                lang=get_language(),
            )
            dlg.exec()
            applied = bool(dlg.get_result())
        except Exception as exc:
            self._drop_checkpoint(doc, token)
            QMessageBox.warning(self, self._t("Attention"), str(exc))
            return
        if applied:
            self._last_add = token
            doc.changed.emit()
        else:
            self._drop_checkpoint(doc, token)

    def _add_text(self):
        doc = self._open_doc_or_warn()
        if doc is None:
            return
        title = self._t("Ajouter du texte")
        text, ok = QInputDialog.getMultiLineText(self, title, self._t("Texte à insérer :"))
        if not ok:
            return
        text = text.strip()
        if not text:
            return
        size, ok = QInputDialog.getInt(
            self, title, self._t("Taille des caractères (pt) :"), 12, 6, 200
        )
        if not ok:
            return
        data = {"type": "text", "text": text, "fontsize": size, "color": (0, 0, 0)}
        self._start_placing(data, self._get_current_page())

    def _add_image(self):
        doc = self._open_doc_or_warn()
        if doc is None:
            return
        path, _flt = QFileDialog.getOpenFileName(
            self,
            self._t("Choisir une image"),
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.tiff)",
        )
        if not path:
            return
        self._start_placing({"type": "image", "path": path}, self._get_current_page())

    def _add_watermark(self):
        doc = self._open_doc_or_warn()
        if doc is None:
            return
        text, ok = QInputDialog.getText(
            self, self._t("Filigrane"), self._t("Texte du filigrane :")
        )
        if not ok or not text.strip():
            return
        token = self._checkpoint(doc)
        try:
            add_watermark(doc.fitz_doc, text.strip())
        except Exception as exc:
            self._undo_last_add(doc, token)
            QMessageBox.critical(
                self,
                self._t("Erreur"),
                self._t("Impossible d'ajouter le filigrane :\n{0}").format(exc),
            )
            return
        self._last_add = token
        doc.changed.emit()
        QMessageBox.information(self, "OK", self._t("Le filigrane a été ajouté."))

    def _compress(self):
        QMessageBox.information(
            self, "Compresser", self._t("La compression se fait depuis le menu « Fichier ».")
        )

    def _make_searchable(self):
        QMessageBox.information(
            self,
            "OCR — Rendre cherchable",
            self._t("L'OCR se fait depuis l'onglet « Convertir »."),
        )

    def _add_signature(self):
        doc = self._open_doc_or_warn()
        if doc is None:
            return
        if self._floating_alive():
            self._warn_placing()
            return
        from pdf_tsopy.ui.signature_dialog import SignatureDialog

        dlg = SignatureDialog(doc.fitz_doc, self, with_position=False)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        r = dlg.get_result()
        if not r:
            return
        path = r.get("path") or r.get("signature_path")
        if r.get("text") and not r.get("path"):
            data = {
                "type": "stamp",
                "text": r["text"],
                "color": r.get("color", (0.0, 0.5, 0.0)),
            }
        else:
            data = {"type": "image", "path": path}
        self._start_placing(data, self._get_current_page())

    def _compare_pdfs(self):
        from pdf_tsopy.ui.compare_dialog import CompareDialog

        CompareDialog(self).exec()

    def _run_ocr(self):
        doc = self._open_doc_or_warn()
        if doc is None:
            return
        token = None
        try:
            from pdf_tsopy.ui.ocr_dialog import OCRDialog

            dlg = OCRDialog(
                doc=doc.fitz_doc,
                parent=self,
                page_count=len(doc.fitz_doc),
                lang=get_language(),
            )
            token = self._checkpoint(doc)
            dlg.exec()
            res = dlg.get_result()
            applied = bool(res and res.get("applied"))
        except Exception as exc:
            self._drop_checkpoint(doc, token)
            QMessageBox.warning(self, self._t("Attention"), str(exc))
            return
        if applied:
            self._last_add = token
            doc.changed.emit()
        else:
            self._drop_checkpoint(doc, token)

    def _add_link(self):
        doc = self._open_doc_or_warn()
        if doc is None:
            return
        if self._floating_alive():
            self._warn_placing()
            return
        from pdf_tsopy.ui.link_dialog import ask_link, link_item_data

        res = ask_link(self, len(doc.fitz_doc), self._get_current_page())
        if not res:
            return
        data = link_item_data(res)
        self._start_placing(data, self._get_current_page())

    # ---------------------------------------------------------------- forms
    def _forms_menu(self):
        menu = QMenu(self)
        menu.addAction(self._t("Remplir le formulaire")).triggered.connect(
            lambda _checked=False: self._fill_form()
        )
        menu.addAction(self._t("Créer un champ de formulaire")).triggered.connect(
            lambda _checked=False: self._create_field()
        )
        menu.exec(self.btn_forms.mapToGlobal(self.btn_forms.rect().bottomLeft()))

    def _fill_form(self):
        if not self._pro_ok():
            return
        doc = self._pdf_doc_or_warn()
        if doc is None:
            return
        err = self._t("Impossible de modifier le formulaire :\n{0}")
        try:
            fields = forms.list_fields(doc.fitz_doc)
        except Exception as exc:
            QMessageBox.critical(self, self._t("Erreur"), err.format(exc))
            return
        if not fields:
            QMessageBox.information(
                self,
                self._t("Information"),
                self._t("Ce document ne contient aucun champ de formulaire."),
            )
            return
        from pdf_tsopy.ui.form_fill_dialog import FormFillDialog

        dlg = FormFillDialog(fields, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        changes = dlg.get_changes()
        if not changes:
            return
        token = self._checkpoint(doc)
        try:
            forms.set_field_values(doc.fitz_doc, changes)
        except Exception as exc:
            self._undo_last_add(doc, token)
            QMessageBox.critical(self, self._t("Erreur"), err.format(exc))
            return
        self._last_add = token
        doc.changed.emit()

    def _create_field(self):
        if not self._pro_ok():
            return
        doc = self._pdf_doc_or_warn()
        if doc is None:
            return
        if self._floating_alive():
            self._warn_placing()
            return
        from pdf_tsopy.ui.form_field_dialog import FormFieldDialog

        dlg = FormFieldDialog(self._unique_field_name(doc.fitz_doc), self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        field = dlg.get_result()
        if not field:
            return
        page_index = self._get_current_page()
        if len(doc.fitz_doc) == 0:
            token = self._checkpoint(doc)
            try:
                forms.add_blank_page(doc.fitz_doc, -1)
            except Exception as exc:
                self._drop_checkpoint(doc, token)
                QMessageBox.critical(
                    self,
                    self._t("Erreur"),
                    self._t("Impossible de créer la page vierge :\n{0}").format(exc),
                )
                return
            doc.changed.emit()
            page_index = 0
        data = {
            "type": "stamp",
            "text": field["name"],
            "color": (0.2, 0.35, 0.8),
            "purpose": "formfield",
            "field": field,
        }
        box = self._field_box(field)
        if box:
            data["box_pdf"] = box
            if field.get("kind") == "text":
                data["preview_lines"] = str(field.get("value") or "").split("\n")
            elif field.get("kind") == "list":
                data["preview_lines"] = [str(o) for o in field["options"] if str(o).strip()]
            else:
                data["preview_lines"] = [str(field.get("value") or field["options"][0]) + "  ▾"]
            data["fontsize"] = float(field.get("fontsize") or 11.0)
        self._start_placing(data, page_index)

    @staticmethod
    def _field_box(field):
        """Αρχικό μέγεθος (σε pt) ώστε να χωράνε όλες οι επιλογές λίστας/combo."""
        kind = field.get("kind")
        opts = [str(o) for o in (field.get("options") or ()) if str(o).strip()]
        if kind == "text" and field.get("multiline"):
            opts = str(field.get("value") or "").split("\n")
            kind = "list"
            if not any(o.strip() for o in opts):
                return None
        if kind not in ("combo", "list") or not opts:
            return None
        fs = float(field.get("fontsize") or 11.0)
        try:
            from PyQt6.QtGui import QFont, QFontMetricsF

            font = QFont()
            font.setPixelSize(max(1, int(round(fs))))
            fm = QFontMetricsF(font)
            widest = max(fm.horizontalAdvance(o) for o in opts)
        except Exception:
            widest = max(len(o) for o in opts) * fs * 0.6
        line = fs * 1.25
        width = max(120.0, widest + 12.0 + (fs + 6.0))  # + βέλος / μπάρα κύλισης
        rows = len(opts) if kind == "list" else 1
        return width, rows * line + 6.0

    # --------------------------------------------------------------- redact
    def _redact(self):
        if not self._pro_ok():
            return
        doc = self._pdf_doc_or_warn()
        if doc is None:
            return
        if self._floating_alive():
            self._warn_placing()
            return
        from pdf_tsopy.ui.redact_dialog import RedactDialog

        dlg = RedactDialog(len(doc.fitz_doc), self._get_current_page(), self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        r = dlg.get_result()
        if not r:
            return
        self._redact_opts = r
        if r.get("mode") == "area":
            data = {
                "type": "stamp",
                "text": "▮ " + self._t("Zone à caviarder"),
                "color": (0.85, 0.1, 0.1),
                "purpose": "redact",
            }
            self._start_placing(data, self._get_current_page())
            return
        token = self._checkpoint(doc)
        try:
            areas = redact.find_text_areas(
                doc.fitz_doc,
                r["terms"],
                pages=r.get("pages"),
                case_sensitive=bool(r.get("case")),
            )
            if not areas:
                self._drop_checkpoint(doc, token)
                QMessageBox.information(
                    self, self._t("Information"), self._t("Aucune occurrence trouvée.")
                )
                return
            redact.add_redactions(doc.fitz_doc, areas, fill=r.get("fill", (0, 0, 0)))
            doc.changed.emit()
            pages = sorted({a["page"] for a in areas})
        except Exception as exc:
            self._undo_last_add(doc, token)
            doc.changed.emit()
            QMessageBox.critical(
                self,
                self._t("Erreur"),
                self._t("Impossible de caviarder :\n{0}").format(exc),
            )
            return
        self._confirm_and_apply_redaction(doc, token, len(areas), pages, r)

    def _finish_redact_area(self, doc, result, page_index):
        r = getattr(self, "_redact_opts", None) or {}
        token = self._checkpoint(doc)
        try:
            x0, y0, x1, y1 = result["pdf_rect"]
            p0, p1 = self._to_page_space(doc.fitz_doc[page_index], [(x0, y0), (x1, y1)])
            rect = pymupdf.Rect(p0, p1).normalize()
            redact.add_redactions(
                doc.fitz_doc,
                [{"page": page_index, "rect": rect}],
                fill=r.get("fill", (0.0, 0.0, 0.0)),
            )
            doc.changed.emit()
        except Exception as exc:
            self._undo_last_add(doc, token)
            doc.changed.emit()
            QMessageBox.critical(
                self,
                self._t("Erreur"),
                self._t("Impossible de caviarder :\n{0}").format(exc),
            )
            return
        self._confirm_and_apply_redaction(doc, token, 1, [page_index], r)

    def _confirm_and_apply_redaction(self, doc, token, n_areas, pages, r):
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(self._t("Caviarder (suppression définitive)"))
        box.setText(
            self._t("{0} zone(s) sur {1} page(s) seront supprimées DÉFINITIVEMENT du document.").format(
                n_areas, len(pages)
            )
        )
        box.setInformativeText(
            self._t(
                "Les zones concernées sont marquées en rouge dans le document. "
                "Tant que vous n'avez pas enregistré, Annuler (Ctrl+Z) permet de revenir en arrière."
            )
        )
        apply_btn = box.addButton(
            self._t("Appliquer la suppression"), QMessageBox.ButtonRole.DestructiveRole
        )
        cancel_btn = box.addButton(self._t("Annuler"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(cancel_btn)
        box.exec()
        if box.clickedButton() is not apply_btn:
            self._undo_last_add(doc, token)
            doc.changed.emit()
            return
        r = r or {}
        fill = r.get("fill", (0, 0, 0))
        label = r.get("label")
        color = (1, 1, 1) if sum(fill[:3]) < 1.5 else (0.0, 0.0, 0.0)
        try:
            n = redact.apply_redactions(
                doc.fitz_doc, page_indices=pages, label=label, label_color=color
            )
        except Exception as exc:
            self._undo_last_add(doc, token)
            doc.changed.emit()
            QMessageBox.critical(
                self,
                self._t("Erreur"),
                self._t("Impossible de caviarder :\n{0}").format(exc),
            )
            return
        self._last_add = token
        doc.changed.emit()
        QMessageBox.information(
            self,
            self._t("Information"),
            self._t("{0} zone(s) supprimée(s). Enregistrez le document pour conserver le résultat.").format(n),
        )

    # ------------------------------------------------------ commit handler
    def _on_item_committed(self, result, page_index):
        self._floating = None
        doc = self._get_doc()
        purpose = result.get("purpose")
        kind = result.get("type")
        if purpose == "redact":
            self._finish_redact_area(doc, result, page_index)
            return
        token = self._checkpoint(doc)
        try:
            if purpose == "link":
                self._burn_link(doc, page_index, result)
            elif purpose == "formfield":
                self._burn_formfield(doc, page_index, result)
            elif kind == "text":
                self._burn_text(doc, page_index, result)
            elif kind == "image":
                self._burn_image(doc, page_index, result)
            elif kind == "stamp":
                self._burn_stamp(doc, page_index, result)
        except Exception as exc:
            self._undo_last_add(doc, token)
            doc.changed.emit()
            QMessageBox.critical(
                self,
                self._t("Erreur"),
                self._t("Impossible de placer l'élément :\n{0}").format(exc),
            )
            return
        if kind in ("image", "stamp") or purpose == "link":
            if not self._ask_yes_no(self._t("Garder ici ?")):
                self._undo_last_add(doc, token)
                doc.changed.emit()
                return
        self._last_add = token
        doc.changed.emit()

    # ------------------------------------------------------------- burning
    @staticmethod
    def _to_page_space(page, pts):
        """Displayed (rotated) coordinates -> unrotated page space."""
        if not getattr(page, "rotation", 0):
            return [pymupdf.Point(x, y) for x, y in pts]
        m = page.derotation_matrix
        return [pymupdf.Point(x, y) * m for x, y in pts]

    @staticmethod
    def _rect_to_page_space(page, rect):
        r = pymupdf.Rect(rect)
        if page.rotation:
            r = (r * page.derotation_matrix)
        return r.normalize()

    @staticmethod
    def _clamped_rect(page, rect):
        r = pymupdf.Rect(rect).normalize()
        r = r & page.rect
        if r.is_empty or r.width < 1 or r.height < 1:
            raise ValueError("The item lies outside the page.")
        return r

    @staticmethod
    def _font_for(kwargs):
        try:
            ff = kwargs.get("fontfile")
            if ff:
                return pymupdf.Font(fontfile=ff)
            return pymupdf.Font(kwargs.get("fontname", "helv"))
        except Exception:
            return pymupdf.Font("helv")

    @staticmethod
    def _ascender(font):
        try:
            a = float(font.ascender)
            return a if a > 0 else 0.9
        except Exception:
            return 0.9

    @staticmethod
    def _descender(font):
        try:
            d = float(font.descender)
            return d if d < 0 else -0.2
        except Exception:
            return -0.2

    @staticmethod
    def _morph(page, rect, angle):
        """morph argument rotating around the box centre (page space) or None."""
        if angle % 360 == 0:
            return None
        centre = pymupdf.Point((rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2)
        centre = TabModifier._to_page_space(page, [(centre.x, centre.y)])[0]
        return (centre, pymupdf.Matrix(_ROT_SIGN * angle))

    def _burn_text(self, doc, page_index, r):
        page = doc.fitz_doc[page_index]
        text = str(r["text"])
        size = float(r.get("fontsize", 12))
        rect = self._clamped_rect(page, r["pdf_rect"])
        angle = float(r.get("angle", 0.0) or 0.0)
        color = r.get("color") or (0, 0, 0)
        kwargs = dict(fonts.text_font_kwargs(text))
        font = self._font_for(kwargs)
        asc = self._ascender(font)
        avail_w = rect.width - 4
        avail_h = rect.height - 4

        def layout(sz):
            out = []
            for par in text.split("\n"):
                lines = wrap_lines(par, lambda s: font.text_length(s, fontsize=sz), avail_w)
                out.extend(lines if lines else [""])
            return out

        lines = layout(size)
        while len(lines) * size * 1.2 > avail_h and size > 6:
            size = max(6.0, size - 0.5)
            lines = layout(size)

        morph = self._morph(page, rect, angle)
        rot = int(page.rotation or 0)
        y = rect.y0 + 2 + size * asc
        for line in lines:
            if line.strip():
                p = self._to_page_space(page, [(rect.x0 + 2, y)])[0]
                page.insert_text(
                    p,
                    line,
                    fontsize=size,
                    color=color,
                    overlay=True,
                    rotate=rot,
                    morph=morph,
                    **kwargs,
                )
            y += size * 1.2

    def _burn_stamp(self, doc, page_index, r):
        page = doc.fitz_doc[page_index]
        text = str(r["text"])
        color = r.get("color") or (0.0, 0.5, 0.0)
        rect = self._clamped_rect(page, r["pdf_rect"])
        angle = float(r.get("angle", 0.0) or 0.0)
        morph = self._morph(page, rect, angle)
        rot = int(page.rotation or 0)

        prect = self._rect_to_page_space(page, rect)
        page.draw_rect(
            prect,
            color=color,
            fill=None,
            width=max(1.0, min(rect.width, rect.height) * 0.04),
            radius=0.2,
            overlay=True,
            morph=morph,
        )

        kwargs = dict(fonts.text_font_kwargs(text))
        font = self._font_for(kwargs)
        unit = font.text_length(text, fontsize=1)
        size = rect.height * 0.5
        if unit > 0:
            size = min(size, rect.width * 0.88 / unit)
        size = max(4.0, size)
        width = font.text_length(text, fontsize=size)
        asc, desc = self._ascender(font), self._descender(font)
        cx, cy = (rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2
        base_y = cy + size * (asc + desc) / 2
        p = self._to_page_space(page, [(cx - width / 2, base_y)])[0]
        page.insert_text(
            p, text, fontsize=size, color=color, overlay=True, rotate=rot, morph=morph, **kwargs
        )

    def _burn_image(self, doc, page_index, r):
        from PIL import Image

        page = doc.fitz_doc[page_index]
        path = r["path"]
        rect = pymupdf.Rect(r["pdf_rect"]).normalize()
        angle = float(r.get("angle", 0.0) or 0.0) % 360
        rot = int(page.rotation or 0)
        extra = {"rotate": rot} if rot else {}

        with Image.open(path) as im:
            img = im.convert("RGBA")
        big = max(img.size) > 4000
        if big:
            img.thumbnail((4000, 4000))

        if angle == 0 and not rot and not big:
            page.insert_image(rect, filename=path, keep_proportion=False, overlay=True)
            return

        if angle:
            # stretch to the box shape first so the rotated bitmap exactly
            # fills the bounding box of the rotated rectangle
            scale = max(img.width / rect.width, img.height / rect.height)
            img = img.resize(
                (max(1, round(rect.width * scale)), max(1, round(rect.height * scale)))
            )
            img = img.rotate(-angle, expand=True, resample=Image.Resampling.BICUBIC)
            cx, cy = (rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2
            a = math.radians(angle)
            ca, sa = math.cos(a), math.sin(a)
            xs, ys = [], []
            for px, py in ((rect.x0, rect.y0), (rect.x1, rect.y0), (rect.x1, rect.y1), (rect.x0, rect.y1)):
                dx, dy = px - cx, py - cy
                xs.append(cx + dx * ca - dy * sa)
                ys.append(cy + dx * sa + dy * ca)
            target = pymupdf.Rect(min(xs), min(ys), max(xs), max(ys))
            keep = True
        else:
            target = rect
            keep = False
        buf = io.BytesIO()
        img.save(buf, "PNG")
        page.insert_image(
            self._rect_to_page_space(page, target),
            stream=buf.getvalue(),
            keep_proportion=keep,
            overlay=True,
            **extra,
        )

    def _burn_link(self, doc, page_index, r):
        page = doc.fitz_doc[page_index]
        if r.get("show_text"):
            shown = dict(r)
            shown["color"] = r.get("color") or (0.0, 0.2, 0.8)
            self._burn_text(doc, page_index, shown)
        rect = self._rect_to_page_space(page, r["pdf_rect"])
        if r.get("link_kind") == "page":
            target = max(0, min(int(r.get("link_page", 0)), len(doc.fitz_doc) - 1))
            page.insert_link({"kind": pymupdf.LINK_GOTO, "from": rect, "page": target,
                              "to": pymupdf.Point(0, 0), "zoom": 0})
            try:                       # χωρίς ανανέωση, ο εσωτερικός σύνδεσμος δεν φαίνεται ως το επόμενο άνοιγμα
                doc.fitz_doc.reload_page(page)
            except Exception:
                pass
            return
        url = r.get("link_uri") or r["text"]
        page.insert_link({"kind": pymupdf.LINK_URI, "from": rect, "uri": url})

    def _burn_formfield(self, doc, page_index, r):
        page = doc.fitz_doc[page_index]
        field = r["field"]
        rect = self._rect_to_page_space(page, r["pdf_rect"])
        forms.create_field(
            doc.fitz_doc,
            page_index,
            field["kind"],
            tuple(rect),
            field["name"],
            value=field.get("value"),
            options=tuple(field.get("options") or ()),
            fontsize=field.get("fontsize", 11.0),
            readonly=bool(field.get("readonly")),
            multiline=bool(field.get("multiline")),
            editable=bool(field.get("editable")),
        )
