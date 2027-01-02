# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
ui/scan_tools_dialogs.py — «Καθάρισμα σάρωσης» και «Ισοπέδωση φόρμας».

Και τα δύο αποθηκεύουν ΝΕΟ αρχείο· το ανοιχτό έγγραφο δεν αλλάζει.
"""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QHBoxLayout,
    QLabel, QMessageBox, QProgressBar, QPushButton, QVBoxLayout,
)

from pdf_tsopy.operations import flatten as FL
from pdf_tsopy.operations import scan_cleanup as SC
from pdf_tsopy.ui.forms_dialog import forms_lang

_T = {
    "el": {
        "c_title": "Καθάρισμα σάρωσης",
        "c_blank": "Αφαίρεση κενών σελίδων",
        "c_sens": "Ευαισθησία κενών σελίδων",
        "c_s1": "Συντηρητική (μόνο εντελώς κενές)",
        "c_s2": "Κανονική",
        "c_s3": "Επιθετική (και σελίδες με ελάχιστο περιεχόμενο)",
        "c_deskew": "Ίσιωμα στραβών σελίδων",
        "c_crop": "Αυτόματο κόψιμο λευκών περιθωρίων",
        "c_margin": "Περιθώριο που μένει (mm)",
        "c_dpi": "Ανάλυση επεξεργασίας (DPI)",
        "c_note": ("Επεξεργάζονται μόνο σελίδες χωρίς κείμενο (σαρωμένες). Σελίδες με κείμενο μένουν ως έχουν. "
                   "Κάνε πρώτα καθάρισμα και μετά OCR. Το αρχικό αρχείο δεν αλλάζει."),
        "c_run": "Εκτέλεση και αποθήκευση ως…",
        "c_save": "Αποθήκευση καθαρισμένου PDF",
        "c_busy": "Επεξεργασία… σελίδα {0} από {1}",
        "c_allblank": "Όλες οι σελίδες θεωρήθηκαν κενές. Δοκίμασε πιο χαμηλή ευαισθησία.",
        "c_report": ("Έτοιμο!\n\n• Κενές σελίδες που αφαιρέθηκαν: {0}{1}\n• Σελίδες που ισιώθηκαν: {2}\n"
                     "• Σελίδες που κόπηκαν: {3}\n• Σελίδες με κείμενο (αμετάβλητες): {4}\n\nΑποθηκεύτηκε:\n{5}"),
        "f_title": "Ισοπέδωση φόρμας",
        "f_widgets": "Πεδία φόρμας (κείμενα, checkbox, λίστες)",
        "f_annots": "Σχόλια, επισημάνσεις και σημειώσεις",
        "f_note": ("Τα πεδία γίνονται σταθερό περιεχόμενο και δεν συμπληρώνονται ξανά. Οι ψηφιακές υπογραφές "
                   "με πιστοποιητικό ακυρώνονται. Το αρχικό αρχείο δεν αλλάζει."),
        "f_found": "Βρέθηκαν: {0} πεδία φόρμας, {1} σχόλια.",
        "f_run": "Ισοπέδωση και αποθήκευση ως…",
        "f_save": "Αποθήκευση ισοπεδωμένου PDF",
        "f_none": "Δεν βρέθηκε τίποτα για ισοπέδωση με αυτές τις επιλογές.",
        "f_report": "Έτοιμο! Ισοπεδώθηκαν {0} πεδία και {1} σχόλια.\n\nΑποθηκεύτηκε:\n{2}",
        "cancel": "Ακύρωση", "err": "Σφάλμα",
        "same": "Διάλεξε διαφορετικό όνομα από το αρχικό αρχείο.",
        "pages": "σελ.",
    },
    "en": {
        "c_title": "Clean up scan",
        "c_blank": "Remove blank pages",
        "c_sens": "Blank page sensitivity",
        "c_s1": "Conservative (completely blank only)",
        "c_s2": "Normal",
        "c_s3": "Aggressive (also pages with minimal content)",
        "c_deskew": "Straighten skewed pages",
        "c_crop": "Auto-crop white margins",
        "c_margin": "Margin to keep (mm)",
        "c_dpi": "Processing resolution (DPI)",
        "c_note": ("Only pages without text (scanned) are processed. Pages with text stay unchanged. "
                   "Clean up first, then run OCR. The original file is not changed."),
        "c_run": "Run and save as…",
        "c_save": "Save cleaned PDF",
        "c_busy": "Processing… page {0} of {1}",
        "c_allblank": "All pages were considered blank. Try a lower sensitivity.",
        "c_report": ("Done!\n\n• Blank pages removed: {0}{1}\n• Pages straightened: {2}\n"
                     "• Pages cropped: {3}\n• Pages with text (unchanged): {4}\n\nSaved:\n{5}"),
        "f_title": "Flatten form",
        "f_widgets": "Form fields (text, checkboxes, lists)",
        "f_annots": "Comments, highlights and notes",
        "f_note": ("Fields become fixed content and cannot be filled in again. Certificate-based digital "
                   "signatures are invalidated. The original file is not changed."),
        "f_found": "Found: {0} form fields, {1} comments.",
        "f_run": "Flatten and save as…",
        "f_save": "Save flattened PDF",
        "f_none": "Nothing found to flatten with these options.",
        "f_report": "Done! Flattened {0} fields and {1} comments.\n\nSaved:\n{2}",
        "cancel": "Cancel", "err": "Error",
        "same": "Choose a different name than the original file.",
        "pages": "p.",
    },
    "fr": {
        "c_title": "Nettoyer le scan",
        "c_blank": "Supprimer les pages blanches",
        "c_sens": "Sensibilité des pages blanches",
        "c_s1": "Prudente (pages totalement blanches)",
        "c_s2": "Normale",
        "c_s3": "Agressive (aussi les pages presque vides)",
        "c_deskew": "Redresser les pages inclinées",
        "c_crop": "Rogner automatiquement les marges blanches",
        "c_margin": "Marge conservée (mm)",
        "c_dpi": "Résolution de traitement (DPI)",
        "c_note": ("Seules les pages sans texte (numérisées) sont traitées. Les pages avec texte restent inchangées. "
                   "Nettoyez d'abord, puis lancez l'OCR. Le fichier d'origine n'est pas modifié."),
        "c_run": "Exécuter et enregistrer sous…",
        "c_save": "Enregistrer le PDF nettoyé",
        "c_busy": "Traitement… page {0} sur {1}",
        "c_allblank": "Toutes les pages ont été considérées comme blanches. Essayez une sensibilité plus basse.",
        "c_report": ("Terminé !\n\n• Pages blanches supprimées : {0}{1}\n• Pages redressées : {2}\n"
                     "• Pages rognées : {3}\n• Pages avec texte (inchangées) : {4}\n\nEnregistré :\n{5}"),
        "f_title": "Aplatir le formulaire",
        "f_widgets": "Champs de formulaire (texte, cases, listes)",
        "f_annots": "Commentaires, surlignages et notes",
        "f_note": ("Les champs deviennent du contenu fixe et ne peuvent plus être remplis. Les signatures "
                   "numériques à certificat sont invalidées. Le fichier d'origine n'est pas modifié."),
        "f_found": "Trouvé : {0} champs de formulaire, {1} commentaires.",
        "f_run": "Aplatir et enregistrer sous…",
        "f_save": "Enregistrer le PDF aplati",
        "f_none": "Rien à aplatir avec ces options.",
        "f_report": "Terminé ! {0} champs et {1} commentaires aplatis.\n\nEnregistré :\n{2}",
        "cancel": "Annuler", "err": "Erreur",
        "same": "Choisissez un nom différent du fichier d'origine.",
        "pages": "p.",
    },
    "de": {
        "c_title": "Scan bereinigen",
        "c_blank": "Leerseiten entfernen",
        "c_sens": "Empfindlichkeit für Leerseiten",
        "c_s1": "Konservativ (nur völlig leere)",
        "c_s2": "Normal",
        "c_s3": "Aggressiv (auch fast leere Seiten)",
        "c_deskew": "Schiefe Seiten begradigen",
        "c_crop": "Weiße Ränder automatisch zuschneiden",
        "c_margin": "Verbleibender Rand (mm)",
        "c_dpi": "Verarbeitungsauflösung (DPI)",
        "c_note": ("Nur Seiten ohne Text (gescannt) werden bearbeitet. Seiten mit Text bleiben unverändert. "
                   "Erst bereinigen, dann OCR ausführen. Die Originaldatei bleibt unverändert."),
        "c_run": "Ausführen und speichern unter…",
        "c_save": "Bereinigtes PDF speichern",
        "c_busy": "Verarbeitung… Seite {0} von {1}",
        "c_allblank": "Alle Seiten wurden als leer erkannt. Versuchen Sie eine niedrigere Empfindlichkeit.",
        "c_report": ("Fertig!\n\n• Entfernte Leerseiten: {0}{1}\n• Begradigte Seiten: {2}\n"
                     "• Zugeschnittene Seiten: {3}\n• Seiten mit Text (unverändert): {4}\n\nGespeichert:\n{5}"),
        "f_title": "Formular reduzieren",
        "f_widgets": "Formularfelder (Text, Kontrollkästchen, Listen)",
        "f_annots": "Kommentare, Markierungen und Notizen",
        "f_note": ("Felder werden zu festem Inhalt und können nicht mehr ausgefüllt werden. Zertifikatsbasierte "
                   "digitale Signaturen werden ungültig. Die Originaldatei bleibt unverändert."),
        "f_found": "Gefunden: {0} Formularfelder, {1} Kommentare.",
        "f_run": "Reduzieren und speichern unter…",
        "f_save": "Reduziertes PDF speichern",
        "f_none": "Mit diesen Optionen gibt es nichts zu reduzieren.",
        "f_report": "Fertig! {0} Felder und {1} Kommentare reduziert.\n\nGespeichert:\n{2}",
        "cancel": "Abbrechen", "err": "Fehler",
        "same": "Wählen Sie einen anderen Namen als die Originaldatei.",
        "pages": "S.",
    },
    "it": {
        'c_title': "Pulisci scansione",
        'c_blank': "Rimuovi pagine vuote",
        'c_sens': "Sensibilità pagine vuote",
        'c_s1': "Prudente (solo completamente vuote)",
        'c_s2': "Normale",
        'c_s3': "Aggressiva (anche pagine con contenuto minimo)",
        'c_deskew': "Raddrizza le pagine storte",
        'c_crop': "Ritaglia automaticamente i margini bianchi",
        'c_margin': "Margine da mantenere (mm)",
        'c_dpi': "Risoluzione di elaborazione (DPI)",
        'c_note': "Vengono elaborate solo le pagine senza testo (scansioni). Le pagine con testo restano invariate. Prima pulisci, poi esegui l’OCR. Il file originale non viene modificato.",
        'c_run': "Esegui e salva con nome…",
        'c_save': "Salva il PDF pulito",
        'c_busy': "Elaborazione… pagina {0} di {1}",
        'c_allblank': "Tutte le pagine sono state considerate vuote. Prova una sensibilità più bassa.",
        'c_report': "Fatto!\n\n• Pagine vuote rimosse: {0}{1}\n• Pagine raddrizzate: {2}\n• Pagine ritagliate: {3}\n• Pagine con testo (invariate): {4}\n\nSalvato:\n{5}",
        'f_title': "Appiattisci modulo",
        'f_widgets': "Campi modulo (testo, caselle, elenchi)",
        'f_annots': "Commenti, evidenziazioni e note",
        'f_note': "I campi diventano contenuto fisso e non si possono più compilare. Le firme digitali con certificato perdono validità. Il file originale non viene modificato.",
        'f_found': "Trovati: {0} campi modulo, {1} commenti.",
        'f_run': "Appiattisci e salva con nome…",
        'f_save': "Salva il PDF appiattito",
        'f_none': "Con queste opzioni non c’è nulla da appiattire.",
        'f_report': "Fatto! Appiattiti {0} campi e {1} commenti.\n\nSalvato:\n{2}",
        'cancel': "Annulla",
        'err': "Errore",
        'same': "Scegli un nome diverso dal file originale.",
        'pages': "p.",
    },
    "es": {
        'c_title': "Limpiar escaneo",
        'c_blank': "Quitar páginas en blanco",
        'c_sens': "Sensibilidad de página en blanco",
        'c_s1': "Conservadora (solo totalmente en blanco)",
        'c_s2': "Normal",
        'c_s3': "Agresiva (también páginas con contenido mínimo)",
        'c_deskew': "Enderezar páginas torcidas",
        'c_crop': "Recortar automáticamente los márgenes blancos",
        'c_margin': "Margen que conservar (mm)",
        'c_dpi': "Resolución de procesamiento (DPI)",
        'c_note': "Solo se procesan las páginas sin texto (escaneadas). Las páginas con texto no cambian. Limpia primero y luego ejecuta el OCR. El archivo original no se modifica.",
        'c_run': "Ejecutar y guardar como…",
        'c_save': "Guardar el PDF limpio",
        'c_busy': "Procesando… página {0} de {1}",
        'c_allblank': "Todas las páginas se han considerado en blanco. Prueba con una sensibilidad menor.",
        'c_report': "¡Listo!\n\n• Páginas en blanco quitadas: {0}{1}\n• Páginas enderezadas: {2}\n• Páginas recortadas: {3}\n• Páginas con texto (sin cambios): {4}\n\nGuardado:\n{5}",
        'f_title': "Aplanar formulario",
        'f_widgets': "Campos de formulario (texto, casillas, listas)",
        'f_annots': "Comentarios, resaltados y notas",
        'f_note': "Los campos pasan a ser contenido fijo y ya no se pueden rellenar. Las firmas digitales con certificado dejan de ser válidas. El archivo original no se modifica.",
        'f_found': "Encontrados: {0} campos de formulario, {1} comentarios.",
        'f_run': "Aplanar y guardar como…",
        'f_save': "Guardar el PDF aplanado",
        'f_none': "Con estas opciones no hay nada que aplanar.",
        'f_report': "¡Listo! Aplanados {0} campos y {1} comentarios.\n\nGuardado:\n{2}",
        'cancel': "Cancelar",
        'err': "Error",
        'same': "Elige un nombre distinto del archivo original.",
        'pages': "p.",
    },
}


def _t(key: str) -> str:
    return _T[forms_lang()].get(key) or _T["en"][key]


def _pick_save_path(parent, title: str, src: Path | None, suffix: str) -> str | None:
    stem = src.stem if src else "document"
    folder = str(src.parent) if src else ""
    default = str(Path(folder) / f"{stem}_{suffix}.pdf") if folder else f"{stem}_{suffix}.pdf"
    path, _ = QFileDialog.getSaveFileName(parent, title, default, "PDF (*.pdf)")
    if not path:
        return None
    if not path.lower().endswith(".pdf"):
        path += ".pdf"
    if src and Path(path).resolve() == src.resolve():
        QMessageBox.warning(parent, title, _t("same"))
        return None
    return path


class _CleanupWorker(QThread):
    progress = pyqtSignal(int, int)
    finished_ok = pyqtSignal(bytes, object)
    failed = pyqtSignal(str)

    def __init__(self, data: bytes, opts: SC.CleanupOptions, parent=None):
        super().__init__(parent)
        self._data, self._opts = data, opts
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        try:
            out, rep = SC.cleanup_pdf(self._data, self._opts,
                                      progress=lambda i, n: self.progress.emit(i, n),
                                      cancelled=lambda: self._cancel)
            self.finished_ok.emit(out, rep)
        except SC.CleanupCancelled:
            self.failed.emit("")
        except SC.NoPagesLeft:
            self.failed.emit("__blank__")
        except Exception as e:                       # noqa: BLE001
            self.failed.emit(str(e))


class ScanCleanupDialog(QDialog):
    def __init__(self, parent, pdf_bytes: bytes, source_path=None):
        super().__init__(parent)
        self._bytes = pdf_bytes
        self._src = Path(source_path) if source_path else None
        self._worker: _CleanupWorker | None = None
        self._out_path: str | None = None
        self.result_path: str | None = None
        self.setWindowTitle(_t("c_title"))
        self.resize(520, 430)

        lay = QVBoxLayout(self)
        self.chk_blank = QCheckBox(_t("c_blank")); self.chk_blank.setChecked(True)
        lay.addWidget(self.chk_blank)
        lay.addWidget(QLabel(_t("c_sens")))
        self.cmb_sens = QComboBox()
        for i, k in ((1, "c_s1"), (2, "c_s2"), (3, "c_s3")):
            self.cmb_sens.addItem(_t(k), i)
        self.cmb_sens.setCurrentIndex(1)
        lay.addWidget(self.cmb_sens)
        self.chk_deskew = QCheckBox(_t("c_deskew")); self.chk_deskew.setChecked(True)
        lay.addWidget(self.chk_deskew)
        self.chk_crop = QCheckBox(_t("c_crop")); self.chk_crop.setChecked(False)
        lay.addWidget(self.chk_crop)
        lay.addWidget(QLabel(_t("c_margin")))
        self.spin_margin = QDoubleSpinBox(); self.spin_margin.setRange(0, 40); self.spin_margin.setValue(8)
        lay.addWidget(self.spin_margin)
        lay.addWidget(QLabel(_t("c_dpi")))
        self.cmb_dpi = QComboBox()
        for d in (200, 300):
            self.cmb_dpi.addItem(str(d), d)
        self.cmb_dpi.setCurrentIndex(1)
        lay.addWidget(self.cmb_dpi)

        note = QLabel(_t("c_note")); note.setWordWrap(True); note.setStyleSheet("color:#2E7D32;")
        lay.addWidget(note)
        self.progress = QProgressBar(); self.progress.setVisible(False)
        lay.addWidget(self.progress)
        self.lbl_busy = QLabel(""); lay.addWidget(self.lbl_busy)
        lay.addStretch()

        row = QHBoxLayout(); row.addStretch()
        self.btn_cancel = QPushButton(_t("cancel")); self.btn_cancel.clicked.connect(self.reject)
        self.btn_run = QPushButton(_t("c_run"))
        self.btn_run.setStyleSheet("background:#2E7D32; color:white; font-weight:bold; padding:8px;")
        self.btn_run.clicked.connect(self._run)
        row.addWidget(self.btn_cancel); row.addWidget(self.btn_run)
        lay.addLayout(row)

    def _set_busy(self, busy: bool):
        for w in (self.chk_blank, self.cmb_sens, self.chk_deskew, self.chk_crop,
                  self.spin_margin, self.cmb_dpi, self.btn_run):
            w.setEnabled(not busy)
        self.progress.setVisible(busy)

    def _run(self):
        path = _pick_save_path(self, _t("c_save"), self._src, "clean")
        if not path:
            return
        self._out_path = path
        opts = SC.CleanupOptions(
            remove_blank=self.chk_blank.isChecked(),
            blank_sensitivity=self.cmb_sens.currentData(),
            deskew=self.chk_deskew.isChecked(),
            autocrop=self.chk_crop.isChecked(),
            crop_margin_mm=self.spin_margin.value(),
            dpi=self.cmb_dpi.currentData(),
        )
        self._set_busy(True)
        self.progress.setRange(0, 0)
        self._worker = _CleanupWorker(self._bytes, opts, self)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished_ok.connect(self._on_done)
        self._worker.failed.connect(self._on_failed)
        self._worker.start()

    def _on_progress(self, i: int, n: int):
        self.progress.setRange(0, n)
        self.progress.setValue(i)
        self.lbl_busy.setText(_t("c_busy").format(i, n))

    def _on_failed(self, msg: str):
        self._set_busy(False)
        self.lbl_busy.setText("")
        if msg == "":
            return
        if msg == "__blank__":
            QMessageBox.information(self, _t("c_title"), _t("c_allblank"))
        else:
            QMessageBox.critical(self, _t("err"), msg)

    def _on_done(self, data: bytes, rep: SC.CleanupReport):
        try:
            Path(self._out_path).write_bytes(data)
        except Exception as e:                       # noqa: BLE001
            self._on_failed(str(e))
            return
        self.result_path = self._out_path
        blanks = ("  (" + ", ".join(str(p) for p in rep.removed_blank[:20]) +
                  ("…" if len(rep.removed_blank) > 20 else "") + ")") if rep.removed_blank else ""
        QMessageBox.information(self, _t("c_title"), _t("c_report").format(
            len(rep.removed_blank), blanks, len(rep.deskewed), len(rep.cropped),
            len(rep.skipped_text), self._out_path))
        self.accept()

    def done(self, r):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(5000)
        super().done(r)


class FlattenDialog(QDialog):
    def __init__(self, parent, pdf_bytes: bytes, source_path=None):
        super().__init__(parent)
        self._bytes = pdf_bytes
        self._src = Path(source_path) if source_path else None
        self.result_path: str | None = None
        self.setWindowTitle(_t("f_title"))
        self.resize(480, 300)
        n_w, n_a = FL.count_items(pdf_bytes)

        lay = QVBoxLayout(self)
        found = QLabel(_t("f_found").format(n_w, n_a)); found.setStyleSheet("font-weight:bold;")
        lay.addWidget(found)
        self.chk_w = QCheckBox(_t("f_widgets")); self.chk_w.setChecked(True); self.chk_w.setEnabled(n_w > 0)
        self.chk_a = QCheckBox(_t("f_annots")); self.chk_a.setChecked(False); self.chk_a.setEnabled(n_a > 0)
        lay.addWidget(self.chk_w); lay.addWidget(self.chk_a)
        note = QLabel(_t("f_note")); note.setWordWrap(True); note.setStyleSheet("color:#2E7D32;")
        lay.addWidget(note)
        lay.addStretch()
        row = QHBoxLayout(); row.addStretch()
        btn_cancel = QPushButton(_t("cancel")); btn_cancel.clicked.connect(self.reject)
        self.btn_run = QPushButton(_t("f_run"))
        self.btn_run.setStyleSheet("background:#2E7D32; color:white; font-weight:bold; padding:8px;")
        self.btn_run.clicked.connect(self._run)
        row.addWidget(btn_cancel); row.addWidget(self.btn_run)
        lay.addLayout(row)

    def _run(self):
        w, a = self.chk_w.isChecked() and self.chk_w.isEnabled(), self.chk_a.isChecked() and self.chk_a.isEnabled()
        if not (w or a):
            QMessageBox.information(self, _t("f_title"), _t("f_none"))
            return
        path = _pick_save_path(self, _t("f_save"), self._src, "flat")
        if not path:
            return
        try:
            data, nw, na = FL.flatten_pdf(self._bytes, widgets=w, annots=a)
            Path(path).write_bytes(data)
        except Exception as e:                       # noqa: BLE001
            QMessageBox.critical(self, _t("err"), str(e))
            return
        self.result_path = path
        QMessageBox.information(self, _t("f_title"), _t("f_report").format(nw, na, path))
        self.accept()
