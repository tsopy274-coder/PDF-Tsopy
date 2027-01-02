# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Παράθυρο αποτελεσμάτων της «Σύγκρισης εκδόσεων»: πίνακας διαφορών ανά σελίδα, παράλληλη προεπισκόπηση
των δύο σελίδων με επισήμανση των λέξεων που άλλαξαν και αποθήκευση αναφοράς (HTML / TXT / CSV)."""
from __future__ import annotations

from pathlib import Path

import pymupdf
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (QAbstractItemView, QCheckBox, QDialog, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
                             QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from pdf_tsopy.operations import compare

_T = {
    "el": dict(title="Σύγκριση εκδόσεων: {a} ↔ {b}", only="Μόνο οι διαφορές", goto="Μετάβαση στη σελίδα",
               report="Αναφορά…", close="Κλείσιμο", summary="Ίδιες: {same} · Αλλαγές κειμένου: {changed} · Μόνο οπτικές: {visual} · Προστέθηκαν: {added} · Αφαιρέθηκαν: {removed}",
               identical="Τα δύο έγγραφα είναι ίδια.", cols=["Κατάσταση", "Σελ. A", "Σελ. B", "+ λέξεις", "− λέξεις", "Οπτική %"],
               same="Ίδια", changed="Αλλαγή κειμένου", visual="Οπτική αλλαγή", added="Προστέθηκε", removed="Αφαιρέθηκε",
               nopage="— (δεν υπάρχει)", hint="Επίλεξε μια γραμμή για προεπισκόπηση. Κόκκινο = λέξεις που αφαιρέθηκαν, πράσινο = λέξεις που προστέθηκαν.",
               save="Αποθήκευση αναφοράς", saved="Η αναφορά αποθηκεύτηκε:\n{0}", err="Σφάλμα", filt="Αναφορά HTML (*.html);;Κείμενο (*.txt);;CSV (*.csv)",
               rtitle="Αναφορά σύγκρισης: {a} ↔ {b}"),
    "en": dict(title="Compare versions: {a} ↔ {b}", only="Differences only", goto="Go to page",
               report="Report…", close="Close", summary="Same: {same} · Text changes: {changed} · Visual only: {visual} · Added: {added} · Removed: {removed}",
               identical="The two documents are identical.", cols=["Status", "Page A", "Page B", "+ words", "− words", "Visual %"],
               same="Same", changed="Text changed", visual="Visual change", added="Added", removed="Removed",
               nopage="— (missing)", hint="Select a row to preview. Red = removed words, green = added words.",
               save="Save report", saved="Report saved:\n{0}", err="Error", filt="HTML report (*.html);;Text (*.txt);;CSV (*.csv)",
               rtitle="Comparison report: {a} ↔ {b}"),
    "de": dict(title="Versionen vergleichen: {a} ↔ {b}", only="Nur Unterschiede", goto="Zur Seite",
               report="Bericht…", close="Schließen", summary="Gleich: {same} · Textänderungen: {changed} · Nur optisch: {visual} · Hinzugefügt: {added} · Entfernt: {removed}",
               identical="Die beiden Dokumente sind identisch.", cols=["Status", "Seite A", "Seite B", "+ Wörter", "− Wörter", "Optisch %"],
               same="Gleich", changed="Text geändert", visual="Optische Änderung", added="Hinzugefügt", removed="Entfernt",
               nopage="— (fehlt)", hint="Zeile wählen für die Vorschau. Rot = entfernte Wörter, grün = hinzugefügte Wörter.",
               save="Bericht speichern", saved="Bericht gespeichert:\n{0}", err="Fehler", filt="HTML-Bericht (*.html);;Text (*.txt);;CSV (*.csv)",
               rtitle="Vergleichsbericht: {a} ↔ {b}"),
    "fr": dict(title="Comparer les versions : {a} ↔ {b}", only="Différences seulement", goto="Aller à la page",
               report="Rapport…", close="Fermer", summary="Identiques : {same} · Texte modifié : {changed} · Visuel seul : {visual} · Ajoutées : {added} · Supprimées : {removed}",
               identical="Les deux documents sont identiques.", cols=["Statut", "Page A", "Page B", "+ mots", "− mots", "Visuel %"],
               same="Identique", changed="Texte modifié", visual="Changement visuel", added="Ajoutée", removed="Supprimée",
               nopage="— (absente)", hint="Sélectionnez une ligne pour l'aperçu. Rouge = mots supprimés, vert = mots ajoutés.",
               save="Enregistrer le rapport", saved="Rapport enregistré :\n{0}", err="Erreur", filt="Rapport HTML (*.html);;Texte (*.txt);;CSV (*.csv)",
               rtitle="Rapport de comparaison : {a} ↔ {b}"),
    "it": dict(title="Confronto versioni: {a} ↔ {b}",
         only="Solo differenze",
         goto="Vai alla pagina",
         report="Rapporto…",
         close="Chiudi",
         summary="Uguali: {same} · Testo modificato: {changed} · Solo aspetto: {visual} · Aggiunte: {added} · Rimosse: {removed}",
         identical="I due documenti sono identici.",
         cols=["Stato", "Pagina A", "Pagina B", "+ parole", "− parole", "Aspetto %"],
         same="Uguale",
         changed="Testo modificato",
         visual="Aspetto modificato",
         added="Aggiunta",
         removed="Rimossa",
         nopage="— (manca)",
         hint="Seleziona una riga per l’anteprima. Rosso = parole rimosse, verde = parole aggiunte.",
         save="Salva rapporto",
         saved="Rapporto salvato:\n{0}",
         err="Errore",
         filt="Rapporto HTML (*.html);;Testo (*.txt);;CSV (*.csv)",
         rtitle="Rapporto di confronto: {a} ↔ {b}"),
    "es": dict(title="Comparar versiones: {a} ↔ {b}",
         only="Solo diferencias",
         goto="Ir a la página",
         report="Informe…",
         close="Cerrar",
         summary="Iguales: {same} · Cambios de texto: {changed} · Solo visual: {visual} · Añadidas: {added} · Eliminadas: {removed}",
         identical="Los dos documentos son idénticos.",
         cols=["Estado", "Página A", "Página B", "+ palabras", "− palabras", "Visual %"],
         same="Igual",
         changed="Texto modificado",
         visual="Cambio visual",
         added="Añadida",
         removed="Eliminada",
         nopage="— (no existe)",
         hint="Selecciona una fila para ver la vista previa. Rojo = palabras eliminadas, verde = palabras añadidas.",
         save="Guardar informe",
         saved="Informe guardado:\n{0}",
         err="Error",
         filt="Informe HTML (*.html);;Texto (*.txt);;CSV (*.csv)",
         rtitle="Informe de comparación: {a} ↔ {b}"),
}
_ROW_COLORS = {compare.STATUS_CHANGED: "#4A4222", compare.STATUS_VISUAL: "#22344A", compare.STATUS_ADDED: "#24402A",
               compare.STATUS_REMOVED: "#4A2424", compare.STATUS_SAME: "#2A3342"}
_PREVIEW_W = 320
_STYLE = """
QDialog { background:#1F2733; }
QLabel, QCheckBox { color:#E8EAED; background:transparent; border:none; }
QTableWidget { background:#2A3342; color:#F0F0F0; gridline-color:#3A4457; border:1px solid #3A4457; selection-background-color:#3A5A8C; }
QHeaderView::section { background:#2E3747; color:#C9D1DE; border:none; padding:4px; }
QPushButton { background:#2E3747; color:#F0F0F0; border:1px solid #3A4457; border-radius:5px; padding:6px 16px; }
QPushButton:hover { background:#374257; } QPushButton:disabled { color:#6B7385; }
"""


def _tr_dict() -> dict:
    try:
        from pdf_tsopy.i18n import get_language
        return _T.get((get_language() or "el")[:2], _T["el"])
    except Exception:
        return _T["el"]


def render_page(doc: pymupdf.Document, index: int | None, rects: list, color: str, width: int = _PREVIEW_W) -> QPixmap:
    """Σελίδα `index` σε πλάτος `width` px· τα `rects` (σε σημεία σελίδας) σημειώνονται με το χρώμα `color`."""
    if index is None or not (0 <= index < len(doc)):
        return QPixmap()
    page = doc[index]
    z = width / max(page.rect.width, 1.0)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False)
    img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888).copy()
    out = QPixmap.fromImage(img)
    if rects:
        p = QPainter(out)
        c = QColor(color); fill = QColor(color); fill.setAlpha(70)
        p.setPen(QPen(c, 1)); p.setBrush(fill)
        for r in rects:
            x0, y0, x1, y1 = (float(v) * z for v in r[:4])
            p.drawRect(int(x0) - 1, int(y0) - 1, int(x1 - x0) + 2, int(y1 - y0) + 2)
        p.end()
    return out


class CompareResultDialog(QDialog):
    """Μη-modal παράθυρο με τα αποτελέσματα της σύγκρισης δύο εγγράφων."""

    def __init__(self, doc_a, doc_b, name_a: str, name_b: str, diffs: list, viewer=None, parent=None):
        super().__init__(parent)
        self._t = t = _tr_dict()
        self.doc_a, self.doc_b, self.name_a, self.name_b = doc_a, doc_b, name_a, name_b
        self.diffs, self.viewer = list(diffs), viewer
        self._rows: list = []                                   # PageDiff ανά γραμμή του πίνακα
        self.setWindowTitle(t["title"].format(a=name_a, b=name_b))
        self.setStyleSheet(_STYLE)
        self.resize(1180, 680)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)

        lay = QVBoxLayout(self)
        counts = compare.summarize(self.diffs)
        self._summary = QLabel(t["identical"] if not any(d.differs for d in self.diffs) else t["summary"].format(**counts))
        self._summary.setWordWrap(True)
        lay.addWidget(self._summary)
        self._only = QCheckBox(t["only"]); self._only.setChecked(True); self._only.toggled.connect(self._fill)
        lay.addWidget(self._only)

        body = QHBoxLayout()
        self._table = QTableWidget(0, len(t["cols"]))
        self._table.setHorizontalHeaderLabels(t["cols"])
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.verticalHeader().setVisible(False)
        hh = self._table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self._table.itemSelectionChanged.connect(self._on_select)
        self._table.cellDoubleClicked.connect(lambda *_: self._goto())
        body.addWidget(self._table, 1)
        self._prev_a, self._prev_b = QLabel(), QLabel()
        for lb in (self._prev_a, self._prev_b):
            lb.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
            lb.setFixedWidth(_PREVIEW_W)
        col_a, col_b = QVBoxLayout(), QVBoxLayout()
        col_a.addWidget(QLabel(f"A: {name_a}")); col_a.addWidget(self._prev_a, 1)
        col_b.addWidget(QLabel(f"B: {name_b}")); col_b.addWidget(self._prev_b, 1)
        body.addLayout(col_a); body.addLayout(col_b)
        lay.addLayout(body, 1)
        hint = QLabel(t["hint"]); hint.setStyleSheet("color:#8A94A6; background:transparent;"); lay.addWidget(hint)

        row = QHBoxLayout()
        self._btn_goto = QPushButton(t["goto"]); self._btn_goto.clicked.connect(self._goto); self._btn_goto.setEnabled(False)
        self._btn_report = QPushButton(t["report"]); self._btn_report.clicked.connect(self._save_report)
        btn_close = QPushButton(t["close"]); btn_close.clicked.connect(self.close)
        row.addWidget(self._btn_goto); row.addWidget(self._btn_report); row.addStretch(1); row.addWidget(btn_close)
        lay.addLayout(row)
        self._fill()

    # ── πίνακας ─────────────────────────────────────────────────────────────
    def _status_text(self, status: str) -> str:
        return self._t.get(status, status)

    def _fill(self) -> None:
        only = self._only.isChecked()
        self._rows = [d for d in self.diffs if d.differs or not only]
        self._table.setRowCount(len(self._rows))
        for r, d in enumerate(self._rows):
            cells = [self._status_text(d.status), "—" if d.index_a is None else str(d.index_a + 1),
                     "—" if d.index_b is None else str(d.index_b + 1), str(d.words_added), str(d.words_removed), f"{d.visual_pct:.1f}"]
            for c, txt in enumerate(cells):
                it = QTableWidgetItem(txt)
                it.setBackground(QColor(_ROW_COLORS.get(d.status, "#2A3342")))
                if c:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self._table.setItem(r, c, it)
        self._prev_a.clear(); self._prev_b.clear(); self._btn_goto.setEnabled(False)
        if self._rows:
            self._table.selectRow(0)
            self._on_select()                 # η επιλογή μπορεί να μην άλλαξε, άρα δεν θα εκπεμφθεί σήμα

    def current_diff(self):
        r = self._table.currentRow()
        return self._rows[r] if 0 <= r < len(self._rows) else None

    def _on_select(self) -> None:
        d = self.current_diff()
        self._btn_goto.setEnabled(d is not None and (d.index_a is not None))
        if d is None:
            return
        for lbl, doc, idx, rects, color in ((self._prev_a, self.doc_a, d.index_a, d.rects_a, "#E04848"),
                                            (self._prev_b, self.doc_b, d.index_b, d.rects_b, "#3FB950")):
            pix = render_page(doc, idx, rects, color)
            if pix.isNull():
                lbl.setPixmap(QPixmap()); lbl.setText(self._t["nopage"])
            else:
                lbl.setPixmap(pix)

    def _goto(self) -> None:
        """Πηγαίνει το κύριο παράθυρο στη σελίδα του A (το ανοιχτό έγγραφο)."""
        d = self.current_diff()
        if d is None or d.index_a is None or self.viewer is None:
            return
        fn = getattr(self.viewer, "_scroll_to_page", None)
        if callable(fn):
            fn(d.index_a)

    # ── αναφορά ─────────────────────────────────────────────────────────────
    def build_report(self, kind: str) -> str:
        t = self._t
        title = t["rtitle"].format(a=self.name_a, b=self.name_b)
        labels = {s: t[s] for s in (compare.STATUS_SAME, compare.STATUS_CHANGED, compare.STATUS_VISUAL,
                                     compare.STATUS_ADDED, compare.STATUS_REMOVED)}
        headers = list(t["cols"])
        if kind == "html":
            return compare.report_html(self.diffs, title, headers, labels)
        if kind == "csv":
            return compare.report_csv(self.diffs, headers)
        return compare.report_text(self.diffs, title, headers, labels)

    def _save_report(self) -> None:
        path, flt = QFileDialog.getSaveFileName(self, self._t["save"], "", self._t["filt"])
        if not path:
            return
        ext = Path(path).suffix.lower()
        if ext not in (".html", ".txt", ".csv"):
            ext = ".csv" if "csv" in flt.lower() else (".txt" if "txt" in flt.lower() else ".html")
            path += ext
        try:
            Path(path).write_text(self.build_report(ext[1:]), encoding="utf-8-sig" if ext == ".csv" else "utf-8")
            QMessageBox.information(self, self._t["save"], self._t["saved"].format(path))
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, self._t["err"], str(e))

    def closeEvent(self, event) -> None:  # noqa: N802
        """Τα δύο έγγραφα είναι στιγμιότυπα που ανήκουν στο παράθυρο: κλείνουν μαζί του."""
        for d in (self.doc_a, self.doc_b):
            try:
                d.close()
            except Exception:  # noqa: BLE001
                pass
        super().closeEvent(event)
