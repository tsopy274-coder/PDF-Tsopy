# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Μαζική επεξεργασία PDF. Προδιαγραφή: docs/specs/ui_batch_dialog.md"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

import pymupdf
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QProgressBar, QPushButton, QVBoxLayout,
)

from pdf_tsopy.i18n import get_language

# κλειδί -> (κατάληξη/τύπος εξόδου)
OPERATIONS = ("word", "excel", "powerpoint", "markdown", "images", "ocr", "compress")

_T = {
    "el": {"title": "Μαζική επεξεργασία", "files": "Αρχεία PDF", "add": "Προσθήκη…", "remove": "Αφαίρεση",
           "clear": "Καθαρισμός", "op": "Λειτουργία", "out": "Φάκελος εξόδου", "browse": "Επιλογή…",
           "start": "Έναρξη", "cancel": "Ακύρωση", "close": "Κλείσιμο", "pick": "Επιλογή PDF",
           "pick_dir": "Φάκελος εξόδου", "same": "(δίπλα στα αρχικά, φάκελος PDF-Tsopy-output)",
           "done": "Τελείωσε: {ok} επιτυχία, {bad} σφάλμα.", "cancelled": "Ακυρώθηκε.", "none": "Δεν έχεις επιλέξει αρχεία.",
           "enc": "Κρυπτογραφημένο PDF", "ops": {
               "word": "PDF → Word", "excel": "PDF → Excel", "powerpoint": "PDF → PowerPoint",
               "markdown": "PDF → Markdown", "images": "Σελίδες → εικόνες", "ocr": "OCR (PDF με αναζήτηση)",
               "compress": "Συμπίεση"}},
    "en": {"title": "Batch processing", "files": "PDF files", "add": "Add…", "remove": "Remove",
           "clear": "Clear", "op": "Operation", "out": "Output folder", "browse": "Browse…",
           "start": "Start", "cancel": "Cancel", "close": "Close", "pick": "Select PDFs",
           "pick_dir": "Output folder", "same": "(next to the originals, PDF-Tsopy-output folder)",
           "done": "Finished: {ok} succeeded, {bad} failed.", "cancelled": "Cancelled.", "none": "No files selected.",
           "enc": "Encrypted PDF", "ops": {
               "word": "PDF → Word", "excel": "PDF → Excel", "powerpoint": "PDF → PowerPoint",
               "markdown": "PDF → Markdown", "images": "Pages → images", "ocr": "OCR (searchable PDF)",
               "compress": "Compress"}},
    "fr": {"title": "Traitement par lot", "files": "Fichiers PDF", "add": "Ajouter…", "remove": "Retirer",
           "clear": "Vider", "op": "Opération", "out": "Dossier de sortie", "browse": "Parcourir…",
           "start": "Démarrer", "cancel": "Annuler", "close": "Fermer", "pick": "Choisir des PDF",
           "pick_dir": "Dossier de sortie", "same": "(à côté des originaux, dossier PDF-Tsopy-output)",
           "done": "Terminé : {ok} réussi(s), {bad} en erreur.", "cancelled": "Annulé.", "none": "Aucun fichier choisi.",
           "enc": "PDF chiffré", "ops": {
               "word": "PDF → Word", "excel": "PDF → Excel", "powerpoint": "PDF → PowerPoint",
               "markdown": "PDF → Markdown", "images": "Pages → images", "ocr": "OCR (PDF recherchable)",
               "compress": "Compresser"}},
    "de": {"title": "Stapelverarbeitung", "files": "PDF-Dateien", "add": "Hinzufügen…", "remove": "Entfernen",
           "clear": "Leeren", "op": "Vorgang", "out": "Ausgabeordner", "browse": "Durchsuchen…",
           "start": "Start", "cancel": "Abbrechen", "close": "Schließen", "pick": "PDFs wählen",
           "pick_dir": "Ausgabeordner", "same": "(neben den Originalen, Ordner PDF-Tsopy-output)",
           "done": "Fertig: {ok} erfolgreich, {bad} fehlgeschlagen.", "cancelled": "Abgebrochen.", "none": "Keine Dateien gewählt.",
           "enc": "Verschlüsseltes PDF", "ops": {
               "word": "PDF → Word", "excel": "PDF → Excel", "powerpoint": "PDF → PowerPoint",
               "markdown": "PDF → Markdown", "images": "Seiten → Bilder", "ocr": "OCR (durchsuchbares PDF)",
               "compress": "Komprimieren"}},
    "it": {
        'title': "Elaborazione in serie",
        'files': "File PDF",
        'add': "Aggiungi…",
        'remove': "Rimuovi",
        'clear': "Svuota",
        'op': "Operazione",
        'out': "Cartella di destinazione",
        'browse': "Sfoglia…",
        'start': "Avvia",
        'cancel': "Annulla",
        'close': "Chiudi",
        'pick': "Seleziona i PDF",
        'pick_dir': "Cartella di destinazione",
        'same': "(accanto agli originali, cartella PDF-Tsopy-output)",
        'done': "Terminato: {ok} riusciti, {bad} non riusciti.",
        'cancelled': "Annullato.",
        'none': "Nessun file selezionato.",
        'enc': "PDF crittografato",
        'ops': {
            'word': "PDF → Word",
            'excel': "PDF → Excel",
            'powerpoint': "PDF → PowerPoint",
            'markdown': "PDF → Markdown",
            'images': "Pagine → immagini",
            'ocr': "OCR (PDF ricercabile)",
            'compress': "Comprimi",
        },
    },
    "es": {
        'title': "Procesamiento por lotes",
        'files': "Archivos PDF",
        'add': "Añadir…",
        'remove': "Quitar",
        'clear': "Vaciar",
        'op': "Operación",
        'out': "Carpeta de destino",
        'browse': "Examinar…",
        'start': "Iniciar",
        'cancel': "Cancelar",
        'close': "Cerrar",
        'pick': "Seleccionar PDF",
        'pick_dir': "Carpeta de destino",
        'same': "(junto a los originales, carpeta PDF-Tsopy-output)",
        'done': "Terminado: {ok} correctos, {bad} con error.",
        'cancelled': "Cancelado.",
        'none': "No hay archivos seleccionados.",
        'enc': "PDF cifrado",
        'ops': {
            'word': "PDF → Word",
            'excel': "PDF → Excel",
            'powerpoint': "PDF → PowerPoint",
            'markdown': "PDF → Markdown",
            'images': "Páginas → imágenes",
            'ocr': "OCR (PDF con búsqueda)",
            'compress': "Comprimir",
        },
    },
}

_STYLE = """
QDialog { background: #2D2D2D; }
QLabel { color: #F0F0F0; background: transparent; border: none; }
QListWidget, QLineEdit, QComboBox { background: #1F2733; color: #F0F0F0; border: 1px solid #3A3A3A; border-radius: 4px; padding: 3px; }
QPushButton { background: #3A3A3A; color: #F0F0F0; border: none; border-radius: 4px; padding: 6px 14px; }
QPushButton:hover { background: #4A4A4A; }
QPushButton:disabled { color: #777777; }
QPushButton#primary { background: #6BBF4E; color: #FFFFFF; font-weight: bold; }
QProgressBar { background: #1F2733; border: 1px solid #3A3A3A; border-radius: 4px; text-align: center; color: #F0F0F0; }
QProgressBar::chunk { background: #6BBF4E; }
"""


def _tx(key: str) -> str:
    return _T.get(get_language(), _T["en"])[key]


def unique_path(path: Path) -> Path:
    """Επιστρέφει path που δεν υπάρχει ακόμα (προσθέτει _2, _3…)."""
    if not path.exists():
        return path
    n = 2
    while True:
        cand = path.with_name(f"{path.stem}_{n}{path.suffix}")
        if not cand.exists():
            return cand
        n += 1


def default_out_dir(sources: list[Path]) -> Path:
    base = sources[0].parent if sources else Path.cwd()
    return base / "PDF-Tsopy-output"


def process_file(op: str, src: Path, out_dir: Path, cancel: Callable[[], bool] | None = None) -> list[Path]:
    """Εκτελεί μία λειτουργία σε ένα PDF και επιστρέφει τα αρχεία που δημιουργήθηκαν."""
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(str(src))
    try:
        if doc.needs_pass or doc.is_encrypted:
            raise ValueError(_tx("enc"))
        stem = src.stem
        if op == "word":
            from pdf_tsopy.operations import convert
            return [convert.to_word(doc, src, unique_path(out_dir / f"{stem}.docx"))]
        if op == "excel":
            from pdf_tsopy.operations import convert
            return [convert.to_excel(doc, unique_path(out_dir / f"{stem}.xlsx"))]
        if op == "powerpoint":
            from pdf_tsopy.operations import convert
            return [convert.to_powerpoint(doc, unique_path(out_dir / f"{stem}.pptx"))]
        if op == "markdown":
            from pdf_tsopy.operations import convert
            return [convert.to_markdown(doc, unique_path(out_dir / f"{stem}.md"))]
        if op == "images":
            from pdf_tsopy.operations import convert
            folder = out_dir / stem
            return list(convert.export_images(doc, folder, cancel_cb=cancel))
        if op == "ocr":
            from pdf_tsopy.operations import ocr
            ocr.apply_ocr_to_pdf(doc, cancel_cb=cancel)
            out = unique_path(out_dir / f"{stem}_ocr.pdf")
            doc.save(str(out), garbage=3, deflate=True)
            return [out]
        if op == "compress":
            out = unique_path(out_dir / f"{stem}_compressed.pdf")
            doc.save(str(out), garbage=4, deflate=True, clean=True)
            return [out]
        raise ValueError(f"unknown operation: {op}")
    finally:
        doc.close()


class _Worker(QThread):
    progress = pyqtSignal(int, int, str)          # (τρέχον, σύνολο, όνομα)
    file_done = pyqtSignal(str, bool, str)        # (όνομα, επιτυχία, μήνυμα)
    finished_all = pyqtSignal(int, int, bool)     # (ok, bad, cancelled)

    def __init__(self, op: str, files: list[Path], out_dir: Path | None, parent=None):
        super().__init__(parent)
        self._op, self._files, self._out_dir = op, files, out_dir
        self._cancel = False

    def cancel(self) -> None:
        self._cancel = True

    def run(self) -> None:
        ok = bad = 0
        for i, src in enumerate(self._files):
            if self._cancel:
                break
            self.progress.emit(i, len(self._files), src.name)
            try:
                out_dir = self._out_dir or default_out_dir([src])
                made = process_file(self._op, src, out_dir, cancel=lambda: self._cancel)
                ok += 1
                self.file_done.emit(src.name, True, ", ".join(p.name for p in made[:3]))
            except Exception as exc:  # noqa: BLE001 — κάθε αρχείο αναφέρεται χωριστά
                if self._cancel:
                    break
                bad += 1
                self.file_done.emit(src.name, False, str(exc))
        self.progress.emit(len(self._files), len(self._files), "")
        self.finished_all.emit(ok, bad, self._cancel)


class BatchDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(_STYLE)
        self.resize(640, 560)
        self._worker: _Worker | None = None
        self._lbl_files = QLabel(); self._list = QListWidget()
        self._list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self._btn_add = QPushButton(); self._btn_remove = QPushButton(); self._btn_clear = QPushButton()
        self._lbl_op = QLabel(); self._combo = QComboBox()
        self._lbl_out = QLabel(); self._out = QLineEdit(); self._btn_browse = QPushButton()
        self._bar = QProgressBar(); self._bar.setValue(0)
        self._log = QListWidget()
        self._btn_start = QPushButton(); self._btn_start.setObjectName("primary")
        self._btn_close = QPushButton()

        row1 = QHBoxLayout()
        for b in (self._btn_add, self._btn_remove, self._btn_clear):
            row1.addWidget(b)
        row1.addStretch(1)
        row2 = QHBoxLayout(); row2.addWidget(self._lbl_op); row2.addWidget(self._combo, 1)
        row3 = QHBoxLayout(); row3.addWidget(self._lbl_out); row3.addWidget(self._out, 1); row3.addWidget(self._btn_browse)
        row4 = QHBoxLayout(); row4.addStretch(1); row4.addWidget(self._btn_start); row4.addWidget(self._btn_close)
        lay = QVBoxLayout(self)
        for w in (self._lbl_files, self._list):
            lay.addWidget(w, 1 if w is self._list else 0)
        lay.addLayout(row1); lay.addLayout(row2); lay.addLayout(row3)
        lay.addWidget(self._bar); lay.addWidget(self._log, 1); lay.addLayout(row4)

        self._btn_add.clicked.connect(self._add_files)
        self._btn_remove.clicked.connect(self._remove_selected)
        self._btn_clear.clicked.connect(self._list.clear)
        self._btn_browse.clicked.connect(self._pick_dir)
        self._btn_start.clicked.connect(self._start_or_cancel)
        self._btn_close.clicked.connect(self.close)
        self._retranslate()

    # ── κείμενα ─────────────────────────────────────────────────────────────
    def _retranslate(self) -> None:
        self.setWindowTitle(_tx("title"))
        self._lbl_files.setText(_tx("files")); self._lbl_op.setText(_tx("op")); self._lbl_out.setText(_tx("out"))
        for b, k in ((self._btn_add, "add"), (self._btn_remove, "remove"), (self._btn_clear, "clear"),
                     (self._btn_browse, "browse"), (self._btn_close, "close")):
            b.setText(_tx(k))
        self._btn_start.setText(_tx("start"))
        self._out.setPlaceholderText(_tx("same"))
        current = self._combo.currentData()
        self._combo.clear()
        ops = _T.get(get_language(), _T["en"])["ops"]
        for key in OPERATIONS:
            self._combo.addItem(ops[key], key)
        if current:
            self._combo.setCurrentIndex(max(0, self._combo.findData(current)))

    # ── αρχεία ──────────────────────────────────────────────────────────────
    def files(self) -> list[Path]:
        return [Path(self._list.item(i).text()) for i in range(self._list.count())]

    def add_paths(self, paths) -> None:
        have = {str(p) for p in self.files()}
        for p in paths:
            if str(p) not in have and str(p).lower().endswith(".pdf"):
                self._list.addItem(str(p)); have.add(str(p))

    def _add_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, _tx("pick"), "", "PDF (*.pdf)")
        self.add_paths(paths)

    def _remove_selected(self) -> None:
        for item in self._list.selectedItems():
            self._list.takeItem(self._list.row(item))

    def _pick_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, _tx("pick_dir"), self._out.text())
        if d:
            self._out.setText(d)

    # ── εκτέλεση ────────────────────────────────────────────────────────────
    def _busy(self) -> bool:
        return self._worker is not None and self._worker.isRunning()

    def _start_or_cancel(self) -> None:
        if self._busy():
            self._worker.cancel()
            return
        files = self.files()
        if not files:
            self._log.addItem(_tx("none")); return
        out = Path(self._out.text()) if self._out.text().strip() else None
        self._log.clear(); self._bar.setValue(0)
        self._worker = _Worker(self._combo.currentData(), files, out, self)
        self._worker.progress.connect(self._on_progress)
        self._worker.file_done.connect(self._on_file_done)
        self._worker.finished_all.connect(self._on_finished)
        self._btn_start.setText(_tx("cancel"))
        self._worker.start()

    def _on_progress(self, i: int, n: int, name: str) -> None:
        self._bar.setMaximum(max(n, 1)); self._bar.setValue(i)
        self._bar.setFormat(f"{i}/{n}  {name}" if name else f"{i}/{n}")

    def _on_file_done(self, name: str, ok: bool, msg: str) -> None:
        self._log.addItem(f"{'✔' if ok else '✘'} {name}" + (f" — {msg}" if msg else ""))

    def _on_finished(self, ok: int, bad: int, cancelled: bool) -> None:
        self._btn_start.setText(_tx("start"))
        self._log.addItem(_tx("cancelled") if cancelled else _tx("done").format(ok=ok, bad=bad))

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._busy():
            from pdf_tsopy.ui.thread_guard import settle
            self._worker.cancel(); settle(self._worker, 5000)
        super().closeEvent(event)
