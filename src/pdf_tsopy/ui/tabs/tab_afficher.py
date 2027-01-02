# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""The "View" ribbon tab: zoom, rotation, print, version comparison, read aloud."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pymupdf
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QWidget

from pdf_tsopy.operations import compare
from pdf_tsopy.operations.pages import rotate_pages
from pdf_tsopy.ui.dialogs import ask_password, show_error, show_info
from pdf_tsopy.ui.reader import PageReader, VoiceDialog
from pdf_tsopy.ui.widgets import RibbonButton, RibbonGroup

ZOOM_LEVELS: list[tuple[str, float]] = [
    ("25 %", 0.25), ("33 %", 0.33), ("50 %", 0.50), ("67 %", 0.67),
    ("75 %", 0.75), ("100 %", 1.00), ("125 %", 1.25), ("150 %", 1.50),
    ("200 %", 2.00), ("300 %", 3.00), ("400 %", 4.00),
]
_ZOOM_VALUES: list[float] = [v for _, v in ZOOM_LEVELS]
_DEFAULT_IDX = 5

_COMBO_STYLE = (
    "QComboBox { background:#2D2D2D; color:#F0F0F0; border:1px solid #3A3A3A;"
    " border-radius:4px; padding:2px 6px; }"
    " QComboBox::drop-down { border:none; }"
    " QComboBox QAbstractItemView { background:#2D2D2D; color:#F0F0F0; }"
)

# Translations keyed by the French source text: key -> (el, en, de, fr, it, es).
_TR: dict[str, tuple[str, ...]] = {
    "Agrandissement": ("Μεγέθυνση", "Zoom", "Zoom", "Agrandissement", "Zoom", "Zoom"),
    "Rotation": ("Περιστροφή", "Rotation", "Drehung", "Rotation", "Rotazione", "Rotación"),
    "Gauche": ("Αριστερά", "Left", "Links", "Gauche", "Sinistra", "Izquierda"),
    "Droite": ("Δεξιά", "Right", "Rechts", "Droite", "Destra", "Derecha"),
    "Impression": ("Εκτύπωση", "Print", "Drucken", "Impression", "Stampa", "Imprimir"),
    "Comparaison": ("Σύγκριση", "Comparison", "Vergleich", "Comparaison", "Confronto", "Comparación"),
    "Comparer\nles versions": (
        "Σύγκριση\nεκδόσεων", "Compare\nversions", "Versionen\nvergleichen",
        "Comparer\nles versions",
        "Confronta\nversioni",
        "Comparar\nversiones"),
    "Lecture vocale": ("Ανάγνωση φωνής", "Read aloud", "Vorlesen", "Lecture vocale", "Lettura vocale", "Lectura en voz alta"),
    "Lire": ("Ανάγνωση", "Read", "Lesen", "Lire", "Leggi", "Leer"),
    "Pause": ("Παύση", "Pause", "Pause", "Pause", "Pausa", "Pausa"),
    "Arrêter": ("Διακοπή", "Stop", "Stopp", "Arrêter", "Ferma", "Detener"),
    "Voix": ("Φωνή", "Voice", "Stimme", "Voix", "Voce", "Voz"),
    "Comparer": ("Σύγκριση", "Compare", "Vergleichen", "Comparer", "Confronta", "Comparar"),
    "Ouvrez d'abord un PDF.": (
        "Άνοιξε πρώτα ένα PDF.", "Open a PDF first.",
        "Öffnen Sie zuerst ein PDF.", "Ouvrez d'abord un PDF.",
        "Apri prima un PDF.",
        "Abre primero un PDF."),
    "Une comparaison est déjà en cours.": (
        "Μια σύγκριση βρίσκεται ήδη σε εξέλιξη.", "A comparison is already in progress.",
        "Ein Vergleich läuft bereits.", "Une comparaison est déjà en cours.",
        "Un confronto è già in corso.",
        "Ya hay una comparación en curso."),
    "Choisir la seconde version (PDF)": (
        "Επιλογή δεύτερης έκδοσης (PDF)", "Select the second version (PDF)",
        "Zweite Version auswählen (PDF)", "Choisir la seconde version (PDF)",
        "Seleziona la seconda versione (PDF)",
        "Seleccionar la segunda versión (PDF)"),
    "Document protégé": (
        "Προστατευμένο έγγραφο", "Protected document",
        "Geschütztes Dokument", "Document protégé",
        "Documento protetto",
        "Documento protegido"),
    "Erreur": ("Σφάλμα", "Error", "Fehler", "Erreur", "Errore", "Error"),
    "Mot de passe incorrect.": (
        "Λάθος κωδικός.", "Wrong password.", "Falsches Passwort.",
        "Mot de passe incorrect.",
        "Password errata.",
        "Contraseña incorrecta."),
    "Le second fichier doit être un PDF.": (
        "Το δεύτερο αρχείο πρέπει να είναι PDF.", "The second file must be a PDF.",
        "Die zweite Datei muss ein PDF sein.", "Le second fichier doit être un PDF.",
        "Il secondo file deve essere un PDF.",
        "El segundo archivo debe ser un PDF."),
    "Impossible d'ouvrir le fichier :\n{0}": (
        "Δεν άνοιξε το αρχείο:\n{0}", "Could not open the file:\n{0}",
        "Die Datei konnte nicht geöffnet werden:\n{0}",
        "Impossible d'ouvrir le fichier :\n{0}",
        "Impossibile aprire il file:\n{0}",
        "No se ha podido abrir el archivo:\n{0}"),
    "La comparaison a échoué :\n{0}": (
        "Η σύγκριση δεν ήταν δυνατή:\n{0}", "The comparison failed:\n{0}",
        "Der Vergleich ist fehlgeschlagen:\n{0}", "La comparaison a échoué :\n{0}",
        "Il confronto non è riuscito:\n{0}",
        "La comparación ha fallado:\n{0}"),
    "Comparaison des documents…": (
        "Σύγκριση εγγράφων…", "Comparing documents…",
        "Dokumente werden verglichen …", "Comparaison des documents…",
        "Confronto dei documenti…",
        "Comparando documentos…"),
    "Annuler": ("Ακύρωση", "Cancel", "Abbrechen", "Annuler", "Annulla", "Cancelar"),
    "Annulation en cours…": (
        "Ακύρωση σε εξέλιξη…", "Cancelling…", "Abbruch läuft …", "Annulation en cours…", "Annullamento…", "Cancelando…"),
}
_LANGS = {"el": 0, "en": 1, "de": 2, "fr": 3, "it": 4, "es": 5}


class TabAfficher(QWidget):
    """Ribbon tab with zoom, rotation, print, compare and read-aloud controls."""

    ai_requested = pyqtSignal()

    def __init__(self, document: Any, viewer: Any) -> None:
        super().__init__()
        self.document = document
        self.viewer = viewer
        self._updating = False
        self._cmp_worker_ref: Any = None
        self._cmp_dialog: Any = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 0, 6, 0)
        layout.setSpacing(0)

        # Zoom
        g = RibbonGroup(self._t("Agrandissement"))
        self._btn_out = RibbonButton("−", "")
        self._btn_out.setFixedWidth(30)
        self._combo = QComboBox()
        self._combo.setFixedWidth(74)
        self._combo.addItems([label for label, _ in ZOOM_LEVELS])
        self._combo.setCurrentIndex(_DEFAULT_IDX)
        self._combo.setStyleSheet(_COMBO_STYLE)
        self._btn_in = RibbonButton("+", "")
        self._btn_in.setFixedWidth(30)
        g.add(self._btn_out, self._combo, self._btn_in)
        layout.addWidget(g)

        # Rotation
        g = RibbonGroup(self._t("Rotation"))
        self._btn_rot_l = RibbonButton("↺", self._t("Gauche"))
        self._btn_rot_r = RibbonButton("↻", self._t("Droite"))
        g.add(self._btn_rot_l, self._btn_rot_r)
        layout.addWidget(g)

        # Print
        g = RibbonGroup(self._t("Impression"))
        self._btn_print = RibbonButton("🖨", self._t("Impression"))
        g.add(self._btn_print)
        layout.addWidget(g)

        # Comparison
        g = RibbonGroup(self._t("Comparaison"))
        self._btn_compare = RibbonButton("⇄", self._t("Comparer\nles versions"))
        g.add(self._btn_compare)
        layout.addWidget(g)

        # Read aloud
        self._reader = PageReader(self.document, self.viewer, self, owner=self)
        g = RibbonGroup(self._t("Lecture vocale"))
        self._btn_read = RibbonButton("🔊", self._t("Lire"))
        self._btn_rpause = RibbonButton("⏸", self._t("Pause"))
        self._btn_rstop = RibbonButton("⏹", self._t("Arrêter"))
        self._btn_rvoice = RibbonButton("🗣", self._t("Voix"))
        self._btn_rpause.setEnabled(False)
        self._btn_rstop.setEnabled(False)
        g.add(self._btn_read, self._btn_rpause, self._btn_rstop, self._btn_rvoice)
        layout.addWidget(g)

        # AI (πειραματικό, προαιρετικό)
        from pdf_tsopy.ui.ai_panel import tx as _aitx
        g = RibbonGroup(_aitx("title").split(" (")[0])
        self._btn_ai = RibbonButton("✨", _aitx("title").split(" (")[0])
        g.add(self._btn_ai)
        layout.addWidget(g)
        layout.addStretch()
        self._btn_ai.clicked.connect(self.ai_requested.emit)

        self._btn_out.clicked.connect(self._zoom_out)
        self._btn_in.clicked.connect(self._zoom_in)
        self._combo.currentIndexChanged.connect(self._on_combo)
        self._btn_rot_l.clicked.connect(lambda: self._rotate(-90))
        self._btn_rot_r.clicked.connect(lambda: self._rotate(90))
        self._btn_print.clicked.connect(self._print)
        self._btn_compare.clicked.connect(self._compare)
        self._btn_read.clicked.connect(lambda: self._reader.start(self))
        self._btn_rpause.clicked.connect(self._reader.toggle_pause)
        self._btn_rstop.clicked.connect(self._reader.stop)
        self._btn_rvoice.clicked.connect(self._read_voice)
        self._reader.state_changed.connect(self._on_read_state)
        self.viewer.zoom_changed.connect(self._on_viewer_zoom)

    # ------------------------------------------------------------ i18n
    def _t(self, key: str) -> str:
        """Translate a French source key into the current UI language."""
        try:
            from pdf_tsopy.i18n import get_language
            lang = get_language()
        except Exception:
            lang = "el"
        entry = _TR.get(key)
        if entry is None:
            return key
        return entry[_LANGS.get(lang, 0)]

    # ------------------------------------------------------------ zoom
    def _zoom_out(self) -> None:
        """Select the next smaller zoom level."""
        i = self._combo.currentIndex()
        if i > 0:
            self._combo.setCurrentIndex(i - 1)

    def _zoom_in(self) -> None:
        """Select the next larger zoom level."""
        i = self._combo.currentIndex()
        if i < self._combo.count() - 1:
            self._combo.setCurrentIndex(i + 1)

    def _on_combo(self, idx: int) -> None:
        """Apply the chosen zoom level to the viewer."""
        if self._updating or not 0 <= idx < len(ZOOM_LEVELS):
            return
        self.viewer.set_zoom(ZOOM_LEVELS[idx][1])

    def _on_viewer_zoom(self, zoom: float) -> None:
        """Mirror the viewer zoom in the combo without echoing back."""
        idx = min(range(len(_ZOOM_VALUES)), key=lambda i: abs(_ZOOM_VALUES[i] - zoom))
        self._updating = True
        try:
            self._combo.setCurrentIndex(idx)
        finally:
            self._updating = False

    # ------------------------------------------------- print / rotate
    def _print(self) -> None:
        """Open the print dialog for the current document."""
        from pdf_tsopy.ui.print_dialog import print_document
        print_document(self.document, self)

    def _rotate(self, angle: int) -> None:
        """Rotate all pages by ``angle`` degrees."""
        doc = self.document
        if not doc.is_open:
            return
        doc.checkpoint()
        rotate_pages(doc.fitz_doc, angle)
        doc.changed.emit()

    # ------------------------------------------------------ read aloud
    def _on_read_state(self, s: str) -> None:
        """Enable pause/stop while the reader is active."""
        active = s != "idle"
        self._btn_rpause.setEnabled(active)
        self._btn_rstop.setEnabled(active)

    def _read_voice(self) -> None:
        """Show the voice selection dialog."""
        VoiceDialog(self._reader, self).exec()

    # --------------------------------------------------------- compare
    def _compare(self) -> None:
        """Compare the open document with a second PDF chosen by the user."""
        title = self._t("Comparer")
        document = self.document
        if not document.is_open:
            show_info(self, title, self._t("Ouvrez d'abord un PDF."))
            return

        from pdf_tsopy.ui.compare_result_dialog import CompareResultDialog as CompareDialog
        from pdf_tsopy.ui.ocr_job import is_running, start_ocr_job

        if is_running(getattr(self, "_cmp_worker_ref", None)):
            show_info(self, title, self._t("Une comparaison est déjà en cours."))
            return

        start_dir = str(document.path.parent) if document.path else ""
        path, _ = QFileDialog.getOpenFileName(
            self, self._t("Choisir la seconde version (PDF)"), start_dir, "PDF (*.pdf)")
        if not path:
            return

        doc_b = None
        try:
            doc_b = pymupdf.open(path)
            if doc_b.needs_pass:
                pw = ask_password(self, self._t("Document protégé"))
                if pw is None or not doc_b.authenticate(pw):
                    doc_b.close()
                    show_error(self, self._t("Erreur"), self._t("Mot de passe incorrect."))
                    return
            if not doc_b.is_pdf:
                doc_b.close()
                show_error(self, self._t("Erreur"),
                           self._t("Le second fichier doit être un PDF."))
                return
        except Exception as exc:
            if doc_b is not None:
                try:
                    doc_b.close()
                except Exception:
                    pass
            show_error(self, self._t("Erreur"),
                       self._t("Impossible d'ouvrir le fichier :\n{0}").format(exc))
            return

        # Snapshot so later edits/undo do not affect the comparison.
        failed_msg = self._t("La comparaison a échoué :\n{0}")
        try:
            try:
                data = document.fitz_doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_NONE)
            except Exception:
                data = document.fitz_doc.tobytes()
            doc_a = pymupdf.open(stream=data, filetype="pdf")
        except Exception as exc:
            doc_b.close()
            show_error(self, self._t("Erreur"), failed_msg.format(exc))
            return

        name_a = document.path.name if document.path else "A"
        name_b = Path(path).name
        total = len(doc_a) + len(doc_b) + max(len(doc_a), len(doc_b))

        def _work(progress_cb: Any, cancel_cb: Any) -> Any:
            try:
                return compare.compare_documents(doc_a, doc_b, progress_cb, cancel_cb)
            except BaseException:
                doc_a.close()
                doc_b.close()
                raise

        def _done(diffs: Any) -> None:
            self._cmp_dialog = CompareDialog(
                doc_a, doc_b, name_a, name_b, diffs, self.viewer, self.window())
            self._cmp_dialog.show()

        def _failed(msg: Any) -> None:
            show_error(self, self._t("Erreur"), failed_msg.format(msg))

        self._cmp_worker_ref = start_ocr_job(
            self, title, total, _work, _done, _failed,
            init_text=self._t("Comparaison des documents…"),
            cancel_text=self._t("Annuler"),
            cancelling_text=self._t("Annulation en cours…"),
        )
