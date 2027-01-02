# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
ui/compare_dialog.py — Διάλογος Compare PDF (Adobe Compare Files) — 4 γλώσσες
====================================================================
Διαλέγεις 2 PDF → Σύγκριση → βλέπεις αλλαγές σελίδα-σελίδα
→ Εξαγωγή αναφοράς .txt → Δημιουργία Diff PDF με highlights
API:
  CompareDialog(parent, file1=None, file2=None)
  .get_result() -> dict ή None
"""
from __future__ import annotations
from pathlib import Path

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QWidget, QMessageBox, QListWidget, QListWidgetItem, QComboBox,
    QSpinBox, QFileDialog, QTabWidget, QScrollArea, QGridLayout,
    QLineEdit, QTextEdit, QCheckBox, QGroupBox
)
from PyQt6.QtCore import Qt
from pdf_tsopy.messages import msg as _msg

try:
    from pdf_tsopy.operations.compare import compare_pdfs, create_diff_pdf, diff_to_text
except ImportError:
    try:
        from operations.compare import compare_pdfs, create_diff_pdf, diff_to_text
    except ImportError:
        compare_pdfs = create_diff_pdf = diff_to_text = None


def _get_lang():
    try:
        from pdf_tsopy import i18n as _i18n
        for fn in ("get_lang", "get_language", "current_language", "get_locale", "lang"):
            if hasattr(_i18n, fn):
                v = getattr(_i18n, fn)
                try: v = v() if callable(v) else v
                except Exception: continue
                if isinstance(v, str) and v[:2].lower() in ("el","fr","en","de","it","es"):
                    return v[:2].lower()
    except Exception:
        pass
    try:
        from PyQt6.QtCore import QSettings
        s = QSettings("PDF-Tsopy", "PDF-Tsopy")
        for k in ("language","lang","locale","Language","Lang"):
            v = s.value(k, "")
            if isinstance(v, str) and v[:2].lower() in ("el","fr","en","de","it","es","gr"):
                return "el" if v[:2].lower()=="gr" else v[:2].lower()
    except Exception:
        pass
    return "el"

TR = {
    "title": {"el":"Compare PDF — Σύγκριση 2 PDF","fr":"Comparer PDF — Comparaison de 2 PDF","en":"Compare PDF — Compare 2 PDFs","de":"PDF vergleichen — 2 PDFs vergleichen", "it": "Confronta PDF — Confronto tra 2 PDF", "es": "Comparar PDF — Comparación de 2 PDF"},
    "file1": {"el":"PDF 1 (παλιό):","fr":"PDF 1 (ancien) :","en":"PDF 1 (old):","de":"PDF 1 (alt):", "it": "PDF 1 (vecchio):", "es": "PDF 1 (antiguo):"},
    "file2": {"el":"PDF 2 (νέο):","fr":"PDF 2 (nouveau) :","en":"PDF 2 (new):","de":"PDF 2 (neu):", "it": "PDF 2 (nuovo):", "es": "PDF 2 (nuevo):"},
    "browse": {"el":"Αναζήτηση…","fr":"Parcourir…","en":"Browse…","de":"Durchsuchen…", "it": "Sfoglia…", "es": "Examinar…"},
    "compare": {"el":"Σύγκριση","fr":"Comparer","en":"Compare","de":"Vergleichen", "it": "Confronta", "es": "Comparar"},
    "summary": {"el":"Σύνοψη","fr":"Résumé","en":"Summary","de":"Zusammenfassung", "it": "Riassunto", "es": "Resumen"},
    "details": {"el":"Λεπτομέρειες (σελίδα-σελίδα)","fr":"Détails (page par page)","en":"Details (page by page)","de":"Details (Seite für Seite)", "it": "Dettagli (pagina per pagina)", "es": "Detalles (página por página)"},
    "export_txt": {"el":"Εξαγωγή αναφοράς .txt","fr":"Exporter le rapport .txt","en":"Export .txt report","de":"Bericht als .txt exportieren", "it": "Esporta rapporto .txt", "es": "Exportar informe .txt"},
    "make_diff": {"el":"Δημιουργία Diff PDF (με highlights)","fr":"Créer le PDF Diff (avec surlignages)","en":"Create Diff PDF (with highlights)","de":"Diff-PDF erstellen (mit Markierungen)", "it": "Crea PDF delle differenze (evidenziate)", "es": "Crear PDF de diferencias (resaltadas)"},
    "close": {"el":"Κλείσιμο","fr":"Fermer","en":"Close","de":"Schließen", "it": "Chiudi", "es": "Cerrar"},
    "no_files": {"el":"Διάλεξε και τα 2 PDF.","fr":"Choisissez les 2 PDF.","en":"Choose both PDFs.","de":"Wählen Sie beide PDFs.", "it": "Scegli entrambi i PDF.", "es": "Elige los dos PDF."},
    "same": {"el":"Τα 2 PDF είναι ΙΔΙΑ (κανένα κείμενο δεν άλλαξε).","fr":"Les 2 PDF sont IDENTIQUES.","en":"The 2 PDFs are IDENTICAL.","de":"Die 2 PDFs sind IDENTISCH.", "it": "I 2 PDF sono IDENTICI.", "es": "Los 2 PDF son IDÉNTICOS."},
    "found": {"el":"Βρέθηκαν αλλαγές σε {c} σελίδες. Προστέθηκαν {a} γραμμές, διαγράφηκαν {r} γραμμές.","fr":"Modifications sur {c} pages. {a} lignes ajoutées, {r} lignes supprimées.","en":"Changes on {c} pages. {a} lines added, {r} lines removed.","de":"Änderungen auf {c} Seiten. {a} Zeilen hinzugefügt, {r} Zeilen entfernt.", "it": "Modifiche in {c} pagine. {a} righe aggiunte, {r} righe rimosse.", "es": "Cambios en {c} páginas. {a} líneas añadidas, {r} líneas eliminadas."},
    "page_line": {"el":"Σελίδα {p} — +{a} / -{r}","fr":"Page {p} — +{a} / -{r}","en":"Page {p} — +{a} / -{r}","de":"Seite {p} — +{a} / -{r}", "it": "Pagina {p} — +{a} / -{r}", "es": "Página {p} — +{a} / -{r}"},
    "pick_pdf": {"el":"Διάλεξε PDF","fr":"Choisissez un PDF","en":"Choose PDF","de":"PDF wählen", "it": "Scegli un PDF", "es": "Elegir PDF"},
    "save_diff": {"el":"Αποθήκευση Diff PDF","fr":"Enregistrer le PDF Diff","en":"Save Diff PDF","de":"Diff-PDF speichern", "it": "Salva il PDF delle differenze", "es": "Guardar PDF de diferencias"},
    "saved": {"el":"Αποθηκεύτηκε: {f}","fr":"Enregistré : {f}","en":"Saved: {f}","de":"Gespeichert: {f}", "it": "Salvato: {f}", "es": "Guardado: {f}"},
    "save_txt": {"el":"Αποθήκευση αναφοράς","fr":"Enregistrer le rapport","en":"Save report","de":"Bericht speichern", "it": "Salva rapporto", "es": "Guardar informe"},
    "legend": {"el":"Κόκκινο = διαγράφηκε  |  Πράσινο / + = προστέθηκε","fr":"Rouge = supprimé  |  Vert / + = ajouté","en":"Red = removed  |  Green / + = added","de":"Rot = entfernt  |  Grün / + = hinzugefügt", "it": "Rosso = rimosso  |  Verde / + = aggiunto", "es": "Rojo = eliminado  |  Verde / + = añadido"},
}

class CompareDialog(QDialog):
    def __init__(self, parent=None, file1=None, file2=None, **kw):
        super().__init__(parent)
        self._lang = _get_lang()
        self._t = lambda k: TR.get(k, {}).get(self._lang, TR.get(k, {}).get("el", k))
        self._result = None
        self.setWindowTitle(self._t("title"))
        self.resize(640, 560)
        self._build(file1, file2)

    def _build(self, file1, file2):
        main = QVBoxLayout(self)
        # File 1
        r1 = QHBoxLayout(); r1.addWidget(QLabel(self._t("file1")))
        self.edit1 = QLineEdit(file1 or ""); r1.addWidget(self.edit1)
        b1 = QPushButton(self._t("browse")); b1.clicked.connect(lambda: self._pick(self.edit1)); r1.addWidget(b1)
        main.addLayout(r1)
        # File 2
        r2 = QHBoxLayout(); r2.addWidget(QLabel(self._t("file2")))
        self.edit2 = QLineEdit(file2 or ""); r2.addWidget(self.edit2)
        b2 = QPushButton(self._t("browse")); b2.clicked.connect(lambda: self._pick(self.edit2)); r2.addWidget(b2)
        main.addLayout(r2)
        # Compare button
        self.btn_compare = QPushButton(self._t("compare")); self.btn_compare.clicked.connect(self._on_compare)
        self.btn_compare.setStyleSheet("background:#1F2733; color:white; font-weight:bold; padding:10px;")
        main.addWidget(self.btn_compare)
        self.lbl_summary = QLabel(""); self.lbl_summary.setWordWrap(True)
        main.addWidget(self.lbl_summary)
        main.addWidget(QLabel(self._t("legend")))
        # Details list
        main.addWidget(QLabel(self._t("details")))
        self.list_pages = QListWidget(); self.list_pages.itemClicked.connect(self._on_page_clicked)
        main.addWidget(self.list_pages)
        # Detail text
        self.txt_detail = QTextEdit(); self.txt_detail.setReadOnly(True); self.txt_detail.setMaximumHeight(180)
        main.addWidget(self.txt_detail)
        # Bottom buttons
        brow = QHBoxLayout()
        self.btn_txt = QPushButton(self._t("export_txt")); self.btn_txt.clicked.connect(self._on_export_txt); self.btn_txt.setEnabled(False)
        self.btn_diff = QPushButton(self._t("make_diff")); self.btn_diff.clicked.connect(self._on_make_diff); self.btn_diff.setEnabled(False)
        self.btn_close = QPushButton(self._t("close")); self.btn_close.clicked.connect(self.reject)
        brow.addWidget(self.btn_txt); brow.addWidget(self.btn_diff); brow.addStretch(); brow.addWidget(self.btn_close)
        main.addLayout(brow)

    def _pick(self, edit):
        f, _ = QFileDialog.getOpenFileName(self, self._t("pick_pdf"), "", "PDF (*.pdf)")
        if f:
            edit.setText(f)

    def _on_compare(self):
        f1, f2 = self.edit1.text().strip(), self.edit2.text().strip()
        if not f1 or not f2:
            QMessageBox.information(self, self._t("title"), self._t("no_files")); return
        if compare_pdfs is None:
            QMessageBox.warning(self, self._t("title"), "compare module missing"); return
        try:
            res = compare_pdfs(f1, f2)
        except Exception as e:
            QMessageBox.critical(self, self._t("title"), str(e)); return
        self._result = res
        self._f1, self._f2 = f1, f2
        if res["total_changed_pages"] == 0:
            self.lbl_summary.setText(self._t("same"))
        else:
            self.lbl_summary.setText(self._t("found").format(c=res["total_changed_pages"], a=res["total_added"], r=res["total_removed"]))
        self.list_pages.clear()
        for p in res["pages"]:
            if not p["changed"]:
                continue
            item = QListWidgetItem(self._t("page_line").format(p=p["page"], a=len(p["added"]), r=len(p["removed"])))
            item.setData(Qt.ItemDataRole.UserRole, p)
            self.list_pages.addItem(item)
        self.btn_txt.setEnabled(True); self.btn_diff.setEnabled(True)

    def _on_page_clicked(self, item):
        p = item.data(Qt.ItemDataRole.UserRole)
        if not p: return
        lines = [_msg("--- Σελίδα {0}").format(p["page"]) + " ---"]
        for r in p["removed"]:
            lines.append(f"- {r}")
        for a in p["added"]:
            lines.append(f"+ {a}")
        self.txt_detail.setPlainText("\n".join(lines))

    def _on_export_txt(self):
        if not self._result: return
        f, _ = QFileDialog.getSaveFileName(self, self._t("save_txt"), "compare_report.txt", "Text (*.txt)")
        if not f: return
        txt = diff_to_text(self._result, Path(self._f1).name, Path(self._f2).name)
        Path(f).write_text(txt, encoding="utf-8")
        QMessageBox.information(self, self._t("title"), self._t("saved").format(f=f))

    def _on_make_diff(self):
        if not self._result: return
        f, _ = QFileDialog.getSaveFileName(self, self._t("save_diff"), "diff.pdf", "PDF (*.pdf)")
        if not f: return
        try:
            out = create_diff_pdf(self._f1, self._f2, f, self._result)
        except Exception as e:
            QMessageBox.critical(self, self._t("title"), str(e)); return
        QMessageBox.information(self, self._t("title"), self._t("saved").format(f=out))

    def get_result(self):
        return self._result
