# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Ribbon tab "Convert": PDF -> Office/images/Markdown, OCR exports,
Office/images -> PDF and the batch dialog.

Conversions never modify the open document, except that OCR -> PDF/Markdown/Word
first lets the OCR helper add an invisible text layer to it.
"""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Any, Callable

from PyQt6.QtWidgets import QFileDialog, QHBoxLayout, QWidget

from pdf_tsopy.operations import convert
from pdf_tsopy.operations.convert import detect_office_engine, office_to_pdf
from pdf_tsopy.ui.dialogs import ensure_suffix, show_error, show_info
from pdf_tsopy.ui.widgets import RibbonButton, RibbonGroup

# Greek source strings are the keys; missing entries fall back to the key.
_TR: dict[str, dict[str, str]] = {
    "en": {
        "Εικόνα": "Image", "PDF → Εικόνα": "PDF → Image",
        "PDF → Κείμενο": "PDF → Text", "OCR → ...": "OCR → ...",
        "Office\nσε PDF": "Office\nto PDF", "Εικόνα\nσε PDF": "Image\nto PDF",
        "Μαζικά": "Batch", "Μαζική\nεπεξεργασία": "Batch\nprocessing",
        "Μετατροπή": "Conversion", "Σφάλμα": "Error", "OCR — Σφάλμα": "OCR — Error",
        "Η μετατροπή δεν είναι δυνατή": "Conversion is not possible",
        "Αποθήκευση Word": "Save Word", "Αποθήκευση Excel": "Save Excel",
        "Αποθήκευση PowerPoint": "Save PowerPoint", "Αποθήκευση Markdown": "Save Markdown",
        "Το Word αποθηκεύτηκε:\n{out}": "Word saved:\n{out}",
        "Το Excel αποθηκεύτηκε:\n{out}": "Excel saved:\n{out}",
        "Το PowerPoint αποθηκεύτηκε:\n{out}": "PowerPoint saved:\n{out}",
        "Το Markdown αποθηκεύτηκε:\n{out}": "Markdown saved:\n{out}",
        "Εκτελείται ήδη OCR (ή ακύρωσή του).": "OCR is already running (or being cancelled).",
        "Προετοιμασία OCR…": "Preparing OCR…", "Ακύρωση": "Cancel",
        "Ακύρωση σε εξέλιξη…": "Cancelling…",
        "OCR → PDF με δυνατότητα αναζήτησης": "OCR → searchable PDF",
        "Το PDF με δυνατότητα αναζήτησης αποθηκεύτηκε:\n{out}": "Searchable PDF saved:\n{out}",
        "Εξαγωγή σε εικόνες": "Export to images",
        "Εκτελείται ήδη εξαγωγή.": "An export is already running.",
        "Υπάρχουν ήδη {n} αρχείο(α) στον φάκελο. Να αντικατασταθούν;":
            "{n} file(s) already exist in the folder. Replace them?",
        "Αντικατάσταση": "Replace", "Εξαγωγή σελίδων…": "Exporting pages…",
        "{n} εικόνα(ες) στο:\n{out_dir}": "{n} image(s) in:\n{out_dir}",
        "Δεν έγινε η εξαγωγή των εικόνων:\n{msg}": "Image export failed:\n{msg}",
        "Office σε PDF": "Office to PDF",
        "Δεν βρέθηκε μηχανή μετατροπής.\nΕγκατάστησε Microsoft Office ή LibreOffice.":
            "No conversion engine found.\nInstall Microsoft Office or LibreOffice.",
        "Αρχεία Office προς μετατροπή": "Office files to convert",
        "Φάκελος εξόδου": "Output folder",
        "Μηχανή: {label}\n{ok} αρχείο(α) μετατράπηκαν.": "Engine: {label}\n{ok} file(s) converted.",
        "\n\nΣφάλματα:\n": "\n\nErrors:\n",
        "Επιλογή εικόνων": "Select images", "Εικόνες (*.png *.jpg *.jpeg *.bmp *.tiff)":
            "Images (*.png *.jpg *.jpeg *.bmp *.tiff)",
        "Αποθήκευση PDF": "Save PDF", "Το PDF δημιουργήθηκε:\n{out}": "PDF created:\n{out}",
    },
    "de": {
        "Εικόνα": "Bild", "PDF → Εικόνα": "PDF → Bild",
        "PDF → Κείμενο": "PDF → Text", "OCR → ...": "OCR → ...",
        "Office\nσε PDF": "Office\nin PDF", "Εικόνα\nσε PDF": "Bild\nin PDF",
        "Μαζικά": "Stapel", "Μαζική\nεπεξεργασία": "Stapel-\nverarbeitung",
        "Μετατροπή": "Konvertierung", "Σφάλμα": "Fehler", "OCR — Σφάλμα": "OCR — Fehler",
        "Η μετατροπή δεν είναι δυνατή": "Konvertierung nicht möglich",
        "Αποθήκευση Word": "Word speichern", "Αποθήκευση Excel": "Excel speichern",
        "Αποθήκευση PowerPoint": "PowerPoint speichern", "Αποθήκευση Markdown": "Markdown speichern",
        "Το Word αποθηκεύτηκε:\n{out}": "Word gespeichert:\n{out}",
        "Το Excel αποθηκεύτηκε:\n{out}": "Excel gespeichert:\n{out}",
        "Το PowerPoint αποθηκεύτηκε:\n{out}": "PowerPoint gespeichert:\n{out}",
        "Το Markdown αποθηκεύτηκε:\n{out}": "Markdown gespeichert:\n{out}",
        "Εκτελείται ήδη OCR (ή ακύρωσή του).": "OCR läuft bereits (oder wird abgebrochen).",
        "Προετοιμασία OCR…": "OCR wird vorbereitet…", "Ακύρωση": "Abbrechen",
        "Ακύρωση σε εξέλιξη…": "Abbruch läuft…",
        "OCR → PDF με δυνατότητα αναζήτησης": "OCR → durchsuchbares PDF",
        "Το PDF με δυνατότητα αναζήτησης αποθηκεύτηκε:\n{out}": "Durchsuchbares PDF gespeichert:\n{out}",
        "Εξαγωγή σε εικόνες": "In Bilder exportieren",
        "Εκτελείται ήδη εξαγωγή.": "Ein Export läuft bereits.",
        "Υπάρχουν ήδη {n} αρχείο(α) στον φάκελο. Να αντικατασταθούν;":
            "Im Ordner existieren bereits {n} Datei(en). Ersetzen?",
        "Αντικατάσταση": "Ersetzen", "Εξαγωγή σελίδων…": "Seiten werden exportiert…",
        "{n} εικόνα(ες) στο:\n{out_dir}": "{n} Bild(er) in:\n{out_dir}",
        "Δεν έγινε η εξαγωγή των εικόνων:\n{msg}": "Bildexport fehlgeschlagen:\n{msg}",
        "Office σε PDF": "Office in PDF",
        "Δεν βρέθηκε μηχανή μετατροπής.\nΕγκατάστησε Microsoft Office ή LibreOffice.":
            "Keine Konvertierungs-Engine gefunden.\nInstalliere Microsoft Office oder LibreOffice.",
        "Αρχεία Office προς μετατροπή": "Zu konvertierende Office-Dateien",
        "Φάκελος εξόδου": "Ausgabeordner",
        "Μηχανή: {label}\n{ok} αρχείο(α) μετατράπηκαν.": "Engine: {label}\n{ok} Datei(en) konvertiert.",
        "\n\nΣφάλματα:\n": "\n\nFehler:\n",
        "Επιλογή εικόνων": "Bilder auswählen", "Εικόνες (*.png *.jpg *.jpeg *.bmp *.tiff)":
            "Bilder (*.png *.jpg *.jpeg *.bmp *.tiff)",
        "Αποθήκευση PDF": "PDF speichern", "Το PDF δημιουργήθηκε:\n{out}": "PDF erstellt:\n{out}",
    },
    "fr": {
        "Εικόνα": "Image", "PDF → Εικόνα": "PDF → Image",
        "PDF → Κείμενο": "PDF → Texte", "OCR → ...": "OCR → ...",
        "Office\nσε PDF": "Office\nvers PDF", "Εικόνα\nσε PDF": "Image\nvers PDF",
        "Μαζικά": "Lot", "Μαζική\nεπεξεργασία": "Traitement\npar lot",
        "Μετατροπή": "Conversion", "Σφάλμα": "Erreur", "OCR — Σφάλμα": "OCR — Erreur",
        "Η μετατροπή δεν είναι δυνατή": "Conversion impossible",
        "Αποθήκευση Word": "Enregistrer Word", "Αποθήκευση Excel": "Enregistrer Excel",
        "Αποθήκευση PowerPoint": "Enregistrer PowerPoint", "Αποθήκευση Markdown": "Enregistrer Markdown",
        "Το Word αποθηκεύτηκε:\n{out}": "Word enregistré :\n{out}",
        "Το Excel αποθηκεύτηκε:\n{out}": "Excel enregistré :\n{out}",
        "Το PowerPoint αποθηκεύτηκε:\n{out}": "PowerPoint enregistré :\n{out}",
        "Το Markdown αποθηκεύτηκε:\n{out}": "Markdown enregistré :\n{out}",
        "Εκτελείται ήδη OCR (ή ακύρωσή του).": "Un OCR est déjà en cours (ou en cours d'annulation).",
        "Προετοιμασία OCR…": "Préparation de l'OCR…", "Ακύρωση": "Annuler",
        "Ακύρωση σε εξέλιξη…": "Annulation en cours…",
        "OCR → PDF με δυνατότητα αναζήτησης": "OCR → PDF consultable",
        "Το PDF με δυνατότητα αναζήτησης αποθηκεύτηκε:\n{out}": "PDF consultable enregistré :\n{out}",
        "Εξαγωγή σε εικόνες": "Exporter en images",
        "Εκτελείται ήδη εξαγωγή.": "Une exportation est déjà en cours.",
        "Υπάρχουν ήδη {n} αρχείο(α) στον φάκελο. Να αντικατασταθούν;":
            "{n} fichier(s) existent déjà dans le dossier. Les remplacer ?",
        "Αντικατάσταση": "Remplacer", "Εξαγωγή σελίδων…": "Exportation des pages…",
        "{n} εικόνα(ες) στο:\n{out_dir}": "{n} image(s) dans :\n{out_dir}",
        "Δεν έγινε η εξαγωγή των εικόνων:\n{msg}": "L'exportation des images a échoué :\n{msg}",
        "Office σε PDF": "Office vers PDF",
        "Δεν βρέθηκε μηχανή μετατροπής.\nΕγκατάστησε Microsoft Office ή LibreOffice.":
            "Aucun moteur de conversion trouvé.\nInstallez Microsoft Office ou LibreOffice.",
        "Αρχεία Office προς μετατροπή": "Fichiers Office à convertir",
        "Φάκελος εξόδου": "Dossier de sortie",
        "Μηχανή: {label}\n{ok} αρχείο(α) μετατράπηκαν.": "Moteur : {label}\n{ok} fichier(s) converti(s).",
        "\n\nΣφάλματα:\n": "\n\nErreurs :\n",
        "Επιλογή εικόνων": "Choisir des images", "Εικόνες (*.png *.jpg *.jpeg *.bmp *.tiff)":
            "Images (*.png *.jpg *.jpeg *.bmp *.tiff)",
        "Αποθήκευση PDF": "Enregistrer le PDF", "Το PDF δημιουργήθηκε:\n{out}": "PDF créé :\n{out}",
    },
    "it": {
        'Εικόνα': "Immagine",
        'PDF → Εικόνα': "PDF → Immagine",
        'PDF → Κείμενο': "PDF → Testo",
        'OCR → ...': "OCR → ...",
        'Office\nσε PDF': "Office\nin PDF",
        'Εικόνα\nσε PDF': "Immagine\nin PDF",
        'Μαζικά': "In serie",
        'Μαζική\nεπεξεργασία': "Elaborazione\nin serie",
        'Μετατροπή': "Conversione",
        'Σφάλμα': "Errore",
        'OCR — Σφάλμα': "OCR — Errore",
        'Η μετατροπή δεν είναι δυνατή': "La conversione non è possibile",
        'Αποθήκευση Word': "Salva Word",
        'Αποθήκευση Excel': "Salva Excel",
        'Αποθήκευση PowerPoint': "Salva PowerPoint",
        'Αποθήκευση Markdown': "Salva Markdown",
        'Το Word αποθηκεύτηκε:\n{out}': "Word salvato:\n{out}",
        'Το Excel αποθηκεύτηκε:\n{out}': "Excel salvato:\n{out}",
        'Το PowerPoint αποθηκεύτηκε:\n{out}': "PowerPoint salvato:\n{out}",
        'Το Markdown αποθηκεύτηκε:\n{out}': "Markdown salvato:\n{out}",
        'Εκτελείται ήδη OCR (ή ακύρωσή του).': "L’OCR è già in esecuzione (o in fase di annullamento).",
        'Προετοιμασία OCR…': "Preparazione OCR…",
        'Ακύρωση': "Annulla",
        'Ακύρωση σε εξέλιξη…': "Annullamento…",
        'OCR → PDF με δυνατότητα αναζήτησης': "OCR → PDF ricercabile",
        'Το PDF με δυνατότητα αναζήτησης αποθηκεύτηκε:\n{out}': "PDF ricercabile salvato:\n{out}",
        'Εξαγωγή σε εικόνες': "Esporta in immagini",
        'Εκτελείται ήδη εξαγωγή.': "Un’esportazione è già in corso.",
        'Υπάρχουν ήδη {n} αρχείο(α) στον φάκελο. Να αντικατασταθούν;': "Nella cartella ci sono già {n} file. Sostituirli?",
        'Αντικατάσταση': "Sostituisci",
        'Εξαγωγή σελίδων…': "Esportazione pagine…",
        '{n} εικόνα(ες) στο:\n{out_dir}': "{n} immagine/i in:\n{out_dir}",
        'Δεν έγινε η εξαγωγή των εικόνων:\n{msg}': "Esportazione delle immagini non riuscita:\n{msg}",
        'Office σε PDF': "Office in PDF",
        'Δεν βρέθηκε μηχανή μετατροπής.\nΕγκατάστησε Microsoft Office ή LibreOffice.': "Nessun motore di conversione trovato.\nInstalla Microsoft Office o LibreOffice.",
        'Αρχεία Office προς μετατροπή': "File Office da convertire",
        'Φάκελος εξόδου': "Cartella di destinazione",
        'Μηχανή: {label}\n{ok} αρχείο(α) μετατράπηκαν.': "Motore: {label}\n{ok} file convertiti.",
        '\n\nΣφάλματα:\n': "\n\nErrori:\n",
        'Επιλογή εικόνων': "Seleziona immagini",
        'Εικόνες (*.png *.jpg *.jpeg *.bmp *.tiff)': "Immagini (*.png *.jpg *.jpeg *.bmp *.tiff)",
        'Αποθήκευση PDF': "Salva PDF",
        'Το PDF δημιουργήθηκε:\n{out}': "PDF creato:\n{out}",
    },
    "es": {
        'Εικόνα': "Imagen",
        'PDF → Εικόνα': "PDF → Imagen",
        'PDF → Κείμενο': "PDF → Texto",
        'OCR → ...': "OCR → ...",
        'Office\nσε PDF': "Office\na PDF",
        'Εικόνα\nσε PDF': "Imagen\na PDF",
        'Μαζικά': "Por lotes",
        'Μαζική\nεπεξεργασία': "Procesar\npor lotes",
        'Μετατροπή': "Conversión",
        'Σφάλμα': "Error",
        'OCR — Σφάλμα': "OCR — Error",
        'Η μετατροπή δεν είναι δυνατή': "No es posible convertir",
        'Αποθήκευση Word': "Guardar Word",
        'Αποθήκευση Excel': "Guardar Excel",
        'Αποθήκευση PowerPoint': "Guardar PowerPoint",
        'Αποθήκευση Markdown': "Guardar Markdown",
        'Το Word αποθηκεύτηκε:\n{out}': "Word guardado:\n{out}",
        'Το Excel αποθηκεύτηκε:\n{out}': "Excel guardado:\n{out}",
        'Το PowerPoint αποθηκεύτηκε:\n{out}': "PowerPoint guardado:\n{out}",
        'Το Markdown αποθηκεύτηκε:\n{out}': "Markdown guardado:\n{out}",
        'Εκτελείται ήδη OCR (ή ακύρωσή του).': "El OCR ya está en marcha (o cancelándose).",
        'Προετοιμασία OCR…': "Preparando OCR…",
        'Ακύρωση': "Cancelar",
        'Ακύρωση σε εξέλιξη…': "Cancelando…",
        'OCR → PDF με δυνατότητα αναζήτησης': "OCR → PDF con búsqueda",
        'Το PDF με δυνατότητα αναζήτησης αποθηκεύτηκε:\n{out}': "PDF con búsqueda guardado:\n{out}",
        'Εξαγωγή σε εικόνες': "Exportar a imágenes",
        'Εκτελείται ήδη εξαγωγή.': "Ya hay una exportación en curso.",
        'Υπάρχουν ήδη {n} αρχείο(α) στον φάκελο. Να αντικατασταθούν;': "Ya hay {n} archivo(s) en la carpeta. ¿Reemplazarlos?",
        'Αντικατάσταση': "Reemplazar",
        'Εξαγωγή σελίδων…': "Exportando páginas…",
        '{n} εικόνα(ες) στο:\n{out_dir}': "{n} imagen(es) en:\n{out_dir}",
        'Δεν έγινε η εξαγωγή των εικόνων:\n{msg}': "No se han podido exportar las imágenes:\n{msg}",
        'Office σε PDF': "Office a PDF",
        'Δεν βρέθηκε μηχανή μετατροπής.\nΕγκατάστησε Microsoft Office ή LibreOffice.': "No se ha encontrado ningún motor de conversión.\nInstala Microsoft Office o LibreOffice.",
        'Αρχεία Office προς μετατροπή': "Archivos de Office para convertir",
        'Φάκελος εξόδου': "Carpeta de destino",
        'Μηχανή: {label}\n{ok} αρχείο(α) μετατράπηκαν.': "Motor: {label}\n{ok} archivo(s) convertido(s).",
        '\n\nΣφάλματα:\n': "\n\nErrores:\n",
        'Επιλογή εικόνων': "Seleccionar imágenes",
        'Εικόνες (*.png *.jpg *.jpeg *.bmp *.tiff)': "Imágenes (*.png *.jpg *.jpeg *.bmp *.tiff)",
        'Αποθήκευση PDF': "Guardar PDF",
        'Το PDF δημιουργήθηκε:\n{out}': "PDF creado:\n{out}",
    },
}
# Labels shared by all non-Greek languages (brand names / symbols).
_TR["en"]["Μαζικά"] = "Batch"
_TR["it"]["Μαζικά"] = "In serie"
_TR["es"]["Μαζικά"] = "Por lotes"

_OCR_RUNNING = "Εκτελείται ήδη OCR (ή ακύρωσή του)."


class TabConvertir(QWidget):
    """Ribbon tab with all conversion actions."""

    def __init__(self, document: Any, viewer: Any = None) -> None:
        super().__init__()
        self.document = document
        self.viewer = viewer
        self._ocr_worker_ref: Any = None
        self._img_worker_ref: Any = None
        self._build()

    # ------------------------------------------------------------------ i18n
    def _t(self, key: str) -> str:
        """Translate a Greek source string; fall back to the key itself."""
        try:
            from pdf_tsopy.i18n import get_language
            lang = get_language()
        except Exception:
            lang = "el"
        return _TR.get(lang, {}).get(key, key)

    # ---------------------------------------------------------------- layout
    def _button(self, icon: str, label: str, slot: Callable[[], None]) -> RibbonButton:
        btn = RibbonButton(icon, self._t(label))
        btn.clicked.connect(lambda _checked=False: slot())
        return btn

    def _build(self) -> None:
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 0, 6, 0)
        lay.setSpacing(0)

        self._btn_word = self._button("W", "Word", self._to_word)
        self._btn_xl = self._button("X", "Excel", self._to_excel)
        self._btn_ppt = self._button("P", "Power\nPoint", self._to_ppt)
        g = RibbonGroup("PDF → Office")
        g.add(self._btn_word, self._btn_xl, self._btn_ppt)
        lay.addWidget(g)

        self._btn_img = self._button("🖼", "Εικόνα", self._to_images)
        g = RibbonGroup(self._t("PDF → Εικόνα"))
        g.add(self._btn_img)
        lay.addWidget(g)

        self._btn_md = self._button("M↓", "Markdown", self._to_markdown)
        g = RibbonGroup(self._t("PDF → Κείμενο"))
        g.add(self._btn_md)
        lay.addWidget(g)

        self._btn_ocr_pdf = self._button("🔍📄", "OCR →\nPDF", self._ocr_to_pdf)
        self._btn_ocr_md = self._button("🔍M↓", "OCR →\nMarkdown", self._ocr_to_markdown)
        self._btn_ocr_word = self._button("🔍W", "OCR →\nWord", self._ocr_to_word)
        self._btn_ocr_xl = self._button("🔍X", "OCR →\nExcel", self._ocr_to_excel)
        g = RibbonGroup(self._t("OCR → ..."))
        g.add(self._btn_ocr_pdf, self._btn_ocr_md, self._btn_ocr_word, self._btn_ocr_xl)
        lay.addWidget(g)

        self._btn_office2pdf = self._button("🏢", "Office\nσε PDF", self._office_to_pdf)
        self._btn_img2pdf = self._button("📄", "Εικόνα\nσε PDF", self._image_to_pdf)
        g = RibbonGroup("→ PDF")
        g.add(self._btn_office2pdf, self._btn_img2pdf)
        lay.addWidget(g)

        self._btn_batch = self._button("⚙", "Μαζική\nεπεξεργασία", self._batch)
        g = RibbonGroup(self._t("Μαζικά"))
        g.add(self._btn_batch)
        lay.addWidget(g)

        lay.addStretch()

    # --------------------------------------------------------------- helpers
    def _is_open(self) -> bool:
        return bool(getattr(self.document, "is_open", False))

    def _ask_save(self, title: str, default: str, flt: str) -> str:
        """Show a save dialog; return the path with suffix, or '' if cancelled."""
        path, _ = QFileDialog.getSaveFileName(self, self._t(title), default, flt)
        if not path:
            return ""
        suffix = flt[flt.rfind("*") + 1:].rstrip(")").split(" ")[0] if "*" in flt else ""
        return ensure_suffix(path, suffix) if suffix else path

    def _export_simple(self, kind: str, suffix: str, flt: str, saved: str,
                       action: Callable[[Path], None]) -> None:
        """Common flow: save dialog -> action(out) -> info/error."""
        if not self._is_open():
            return
        default = str(self.document.path.with_suffix(suffix))
        out = self._ask_save("Αποθήκευση " + kind, default, flt)
        if not out:
            return
        try:
            action(Path(out))
        except Exception as e:  # noqa: BLE001 - reported to the user
            show_error(self, self._t("Σφάλμα"), str(e))
            return
        show_info(self, self._t("Μετατροπή"), self._t(saved).format(out=out))

    # --------------------------------------------------------- PDF -> Office
    def _to_word(self) -> None:
        self._export_simple(
            "Word", ".docx", "Word (*.docx)", "Το Word αποθηκεύτηκε:\n{out}",
            lambda p: convert.to_word(self.document.fitz_doc, self.document.path, p))

    def _to_excel(self) -> None:
        self._export_simple(
            "Excel", ".xlsx", "Excel (*.xlsx)", "Το Excel αποθηκεύτηκε:\n{out}",
            lambda p: convert.to_excel(self.document.fitz_doc, p))

    def _to_ppt(self) -> None:
        self._export_simple(
            "PowerPoint", ".pptx", "PowerPoint (*.pptx)", "Το PowerPoint αποθηκεύτηκε:\n{out}",
            lambda p: convert.to_powerpoint(self.document.fitz_doc, p))

    def _to_markdown(self) -> None:
        if not self._is_open():
            return
        out = self._ask_save("Αποθήκευση Markdown",
                             str(self.document.path.with_suffix(".md")), "Markdown (*.md)")
        if not out:
            return
        try:
            convert.to_markdown(self.document.fitz_doc, Path(out))
        except ValueError as e:
            show_error(self, self._t("Η μετατροπή δεν είναι δυνατή"), str(e))
            return
        except Exception as e:  # noqa: BLE001
            show_error(self, self._t("Σφάλμα"), str(e))
            return
        show_info(self, self._t("Μετατροπή"),
                  self._t("Το Markdown αποθηκεύτηκε:\n{out}").format(out=out))

    # ------------------------------------------------------------ PDF -> img
    def _confirm_replace(self, title: str, n: int) -> bool:
        """Ask whether existing files may be overwritten."""
        from PyQt6.QtWidgets import QMessageBox
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(title)
        box.setText(self._t("Υπάρχουν ήδη {n} αρχείο(α) στον φάκελο. Να αντικατασταθούν;")
                    .format(n=n))
        replace = box.addButton(self._t("Αντικατάσταση"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(self._t("Ακύρωση"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is replace

    def _to_images(self) -> None:
        if not self._is_open():
            return
        from PyQt6.QtWidgets import QDialog
        from pdf_tsopy.ui.image_export_dialog import ImageExportDialog
        from pdf_tsopy.ui.ocr_job import is_running, start_ocr_job

        title = self._t("Εξαγωγή σε εικόνες")
        if is_running(getattr(self, "_img_worker_ref", None)):
            show_info(self, title, self._t("Εκτελείται ήδη εξαγωγή."))
            return
        fitz_doc = self.document.fitz_doc
        stem = self.document.path.stem
        current = getattr(self.viewer, "current_page_index", 0) if self.viewer is not None else 0
        dlg = ImageExportDialog(fitz_doc, current,
                                str(self.document.path.parent / (stem + "_images")), stem, self)
        if dlg.exec() not in (QDialog.DialogCode.Accepted, 1):
            return
        r = dlg.get_result()
        if not r:
            return
        out_dir = Path(r["folder"])
        existing = [p for p in convert.planned_image_paths(
            len(fitz_doc), r["pages"], out_dir, r["prefix"], r["fmt"]) if p.exists()]
        if existing and not self._confirm_replace(title, len(existing)):
            return

        def _work(progress_cb: Any, cancel_cb: Any) -> list[Path]:
            return convert.export_images(fitz_doc, out_dir, r["fmt"], r["dpi"], r["pages"],
                                         r["quality"], r["prefix"], r["grayscale"],
                                         progress_cb, cancel_cb)

        self._img_worker_ref = start_ocr_job(
            self, title, len(r["pages"]), _work,
            lambda paths: show_info(
                self, self._t("Μετατροπή"),
                self._t("{n} εικόνα(ες) στο:\n{out_dir}").format(n=len(paths), out_dir=out_dir)),
            lambda msg: show_error(
                self, self._t("Σφάλμα"),
                self._t("Δεν έγινε η εξαγωγή των εικόνων:\n{msg}").format(msg=msg)),
            init_text=self._t("Εξαγωγή σελίδων…"),
            cancel_text=self._t("Ακύρωση"),
            cancelling_text=self._t("Ακύρωση σε εξέλιξη…"))

    # ------------------------------------------------------------------- OCR
    def _ocr_texts(self) -> dict[str, str]:
        return {"init_text": self._t("Προετοιμασία OCR…"),
                "cancel_text": self._t("Ακύρωση"),
                "cancelling_text": self._t("Ακύρωση σε εξέλιξη…")}

    def _run_ocr_then(self, title: str, on_done_cb: Callable[[Any], None]) -> None:
        """Add a text layer to the open document in a worker, then call on_done_cb(fitz_doc)."""
        if not self._is_open():
            return
        from pdf_tsopy.ui.ocr_job import is_running, start_ocr_job
        if is_running(getattr(self, "_ocr_worker_ref", None)):
            show_info(self, title, self._t(_OCR_RUNNING))
            return
        fitz_doc = self.document.fitz_doc

        def _work(progress_cb: Any, cancel_cb: Any) -> Any:
            from pdf_tsopy.operations.ocr import apply_ocr_to_pdf
            return apply_ocr_to_pdf(fitz_doc, progress_cb, cancel_cb)

        self._ocr_worker_ref = start_ocr_job(
            self, title, len(fitz_doc), _work,
            lambda _n: on_done_cb(self.document.fitz_doc),
            lambda msg: show_error(self, self._t("OCR — Σφάλμα"), msg),
            **self._ocr_texts())

    def _ocr_to_pdf(self) -> None:
        if not self._is_open():
            return
        path = self.document.path
        out = self._ask_save("OCR → PDF με δυνατότητα αναζήτησης",
                             str(path.with_stem(path.stem + "_OCR")), "PDF (*.pdf)")
        if not out:
            return

        def _convert(fitz_doc: Any) -> None:
            tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
            tmp.close()
            tmp_path = Path(tmp.name)
            try:
                fitz_doc.save(str(tmp_path))
                shutil.copy2(tmp_path, out)
            except Exception as e:  # noqa: BLE001
                show_error(self, self._t("Σφάλμα"), str(e))
                return
            finally:
                tmp_path.unlink(missing_ok=True)
            show_info(self, "OCR → PDF",
                      self._t("Το PDF με δυνατότητα αναζήτησης αποθηκεύτηκε:\n{out}").format(out=out))

        self._run_ocr_then("OCR → PDF", _convert)

    def _ocr_to_markdown(self) -> None:
        if not self._is_open():
            return
        out = self._ask_save("OCR → Markdown",
                             str(self.document.path.with_suffix(".md")), "Markdown (*.md)")
        if not out:
            return

        def _convert(fitz_doc: Any) -> None:
            try:
                from pdf_tsopy.operations.ocr import ocr_to_markdown
                ocr_to_markdown(fitz_doc, Path(out))
            except Exception as e:  # noqa: BLE001
                show_error(self, self._t("Σφάλμα"), str(e))
                return
            show_info(self, "OCR → Markdown",
                      self._t("Το Markdown αποθηκεύτηκε:\n{out}").format(out=out))

        self._run_ocr_then("OCR → Markdown", _convert)

    def _ocr_to_word(self) -> None:
        if not self._is_open():
            return
        out = self._ask_save("OCR → Word",
                             str(self.document.path.with_suffix(".docx")), "Word (*.docx)")
        if not out:
            return

        def _convert(fitz_doc: Any) -> None:
            try:
                convert.to_word(fitz_doc, self.document.path, Path(out))
            except Exception as e:  # noqa: BLE001
                show_error(self, self._t("Σφάλμα"), str(e))
                return
            show_info(self, "OCR → Word", self._t("Το Word αποθηκεύτηκε:\n{out}").format(out=out))

        self._run_ocr_then("OCR → Word", _convert)

    def _ocr_to_excel(self) -> None:
        if not self._is_open():
            return
        out = self._ask_save("OCR → Excel",
                             str(self.document.path.with_suffix(".xlsx")), "Excel (*.xlsx)")
        if not out:
            return
        from pdf_tsopy.ui.ocr_job import is_running, start_ocr_job
        if is_running(getattr(self, "_ocr_worker_ref", None)):
            show_info(self, "OCR → Excel", self._t(_OCR_RUNNING))
            return
        fitz_doc = self.document.fitz_doc

        def _work(progress_cb: Any, cancel_cb: Any) -> Any:
            from pdf_tsopy.operations.ocr import ocr_to_excel
            return ocr_to_excel(fitz_doc, Path(out), progress_cb, cancel_cb)

        self._ocr_worker_ref = start_ocr_job(
            self, "OCR → Excel", len(fitz_doc), _work,
            lambda _r: show_info(self, "OCR → Excel",
                                 self._t("Το Excel αποθηκεύτηκε:\n{out}").format(out=out)),
            lambda msg: show_error(self, self._t("OCR — Σφάλμα"), msg),
            **self._ocr_texts())

    # ---------------------------------------------------------- → PDF / batch
    def _office_to_pdf(self) -> None:
        title = self._t("Office σε PDF")
        engine = detect_office_engine()
        if engine is None:
            show_error(self, title, self._t(
                "Δεν βρέθηκε μηχανή μετατροπής.\nΕγκατάστησε Microsoft Office ή LibreOffice."))
            return
        label = "Microsoft Office" if engine == "msoffice" else "LibreOffice"
        files, _ = QFileDialog.getOpenFileNames(
            self, self._t("Αρχεία Office προς μετατροπή"), "",
            "Office (*.docx *.xlsx *.pptx *.doc *.xls *.ppt *.odt *.ods *.odp)")
        if not files:
            return
        out_dir = QFileDialog.getExistingDirectory(self, self._t("Φάκελος εξόδου"))
        if not out_dir:
            return
        ok = 0
        errors: list[str] = []
        for f in files:
            src = Path(f)
            try:
                office_to_pdf(src, Path(out_dir) / (src.stem + ".pdf"))
                ok += 1
            except Exception as e:  # noqa: BLE001
                errors.append(f"{src.name} : {e}")
        msg = self._t("Μηχανή: {label}\n{ok} αρχείο(α) μετατράπηκαν.").format(label=label, ok=ok)
        if errors:
            show_error(self, title, msg + self._t("\n\nΣφάλματα:\n") + "\n".join(errors))
        else:
            show_info(self, title, msg)

    def _image_to_pdf(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self, self._t("Επιλογή εικόνων"), "",
            self._t("Εικόνες (*.png *.jpg *.jpeg *.bmp *.tiff)"))
        if not files:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, self._t("Αποθήκευση PDF"), "", "PDF (*.pdf)")
        if not path:
            return
        out = ensure_suffix(path, ".pdf")
        try:
            convert.image_to_pdf([Path(f) for f in files], Path(out))
        except Exception as e:  # noqa: BLE001
            show_error(self, self._t("Σφάλμα"), str(e))
            return
        show_info(self, self._t("Μετατροπή"), self._t("Το PDF δημιουργήθηκε:\n{out}").format(out=out))

    def _batch(self) -> None:
        from pdf_tsopy.ui.batch_dialog import BatchDialog
        BatchDialog(self).exec()
