# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Διάλογος και εκτύπωση PDF (νέος κώδικας, βλ. docs/specs/ui_print_dialog.md)."""
from __future__ import annotations

from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtCore import Qt

_T = {
    "el": dict(title="Εκτύπωση", printer="Εκτυπωτής:", copies="Αντίγραφα:", pages="Σελίδες",
               all="Όλες", sel="Επιλεγμένες ({n})", custom="Προσαρμοσμένο:", ph="π.χ. 1-3, 5, 8-",
               fit="Προσαρμογή στη σελίδα", actual="Πραγματικό μέγεθος", gray="Ασπρόμαυρη εκτύπωση",
               ok="Εκτύπωση", cancel="Άκυρο", noprinter="Δεν βρέθηκε εκτυπωτής.",
               bad="Μη έγκυρο εύρος σελίδων.", err="Σφάλμα εκτύπωσης", prog="Εκτύπωση σελίδας {i} από {n}…"),
    "en": dict(title="Print", printer="Printer:", copies="Copies:", pages="Pages",
               all="All", sel="Selected ({n})", custom="Custom:", ph="e.g. 1-3, 5, 8-",
               fit="Fit to page", actual="Actual size", gray="Print in grayscale",
               ok="Print", cancel="Cancel", noprinter="No printer found.",
               bad="Invalid page range.", err="Print error", prog="Printing page {i} of {n}…"),
    "de": dict(title="Drucken", printer="Drucker:", copies="Kopien:", pages="Seiten",
               all="Alle", sel="Ausgewählte ({n})", custom="Benutzerdefiniert:", ph="z. B. 1-3, 5, 8-",
               fit="An Seite anpassen", actual="Tatsächliche Größe", gray="In Graustufen drucken",
               ok="Drucken", cancel="Abbrechen", noprinter="Kein Drucker gefunden.",
               bad="Ungültiger Seitenbereich.", err="Druckfehler", prog="Drucke Seite {i} von {n}…"),
    "fr": dict(title="Imprimer", printer="Imprimante :", copies="Copies :", pages="Pages",
               all="Toutes", sel="Sélectionnées ({n})", custom="Personnalisé :", ph="ex. 1-3, 5, 8-",
               fit="Ajuster à la page", actual="Taille réelle", gray="Imprimer en niveaux de gris",
               ok="Imprimer", cancel="Annuler", noprinter="Aucune imprimante trouvée.",
               bad="Plage de pages invalide.", err="Erreur d'impression", prog="Impression de la page {i} sur {n}…"),
    "it": dict(title="Stampa",
         printer="Stampante:",
         copies="Copie:",
         pages="Pagine",
         all="Tutte",
         sel="Selezionate ({n})",
         custom="Personalizzato:",
         ph="ad es. 1-3, 5, 8-",
         fit="Adatta alla pagina",
         actual="Dimensioni reali",
         gray="Stampa in scala di grigi",
         ok="Stampa",
         cancel="Annulla",
         noprinter="Nessuna stampante trovata.",
         bad="Intervallo di pagine non valido.",
         err="Errore di stampa",
         prog="Stampa della pagina {i} di {n}…"),
    "es": dict(title="Imprimir",
         printer="Impresora:",
         copies="Copias:",
         pages="Páginas",
         all="Todas",
         sel="Seleccionadas ({n})",
         custom="Personalizado:",
         ph="p. ej. 1-3, 5, 8-",
         fit="Ajustar a la página",
         actual="Tamaño real",
         gray="Imprimir en escala de grises",
         ok="Imprimir",
         cancel="Cancelar",
         noprinter="No se ha encontrado ninguna impresora.",
         bad="Intervalo de páginas no válido.",
         err="Error de impresión",
         prog="Imprimiendo la página {i} de {n}…"),
}


def _tr(lang: str | None) -> dict:
    if not lang:
        try:
            from pdf_tsopy.i18n import get_language
            lang = get_language()
        except Exception:
            lang = "el"
    return _T.get((lang or "el")[:2], _T["el"])


def parse_page_range(text: str, count: int) -> list[int]:
    """«1-3, 5, 8-» → [0,1,2,4,7,…]. Κενό = όλες. ValueError αν άκυρο."""
    text = (text or "").strip()
    if not text:
        return list(range(count))
    out: list[int] = []
    seen: set[int] = set()
    for part in text.replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, _, b = part.partition("-")
            a, b = a.strip(), b.strip()
            lo = int(a) if a else 1
            hi = int(b) if b else count
        else:
            lo = hi = int(part)
        if lo < 1 or hi > count or lo > hi:
            raise ValueError(part)
        for p in range(lo - 1, hi):
            if p not in seen:
                seen.add(p)
                out.append(p)
    if not out:
        raise ValueError(text)
    return out


def render_to_printer(fitz_doc, pages, printer, fit=True, grayscale=False,
                      progress=None, cancelled=None) -> int:
    """Ζωγραφίζει τις σελίδες στον printer. Επιστρέφει πόσες τυπώθηκαν."""
    import fitz
    painter = QtGui.QPainter()
    if not painter.begin(printer):
        raise RuntimeError("printer.begin() failed")
    done = 0
    try:
        dpi = max(72, min(printer.resolution(), 300))
        for n, idx in enumerate(pages):
            if cancelled and cancelled():
                break
            if n:
                printer.newPage()
            page = fitz_doc[idx]
            pix = page.get_pixmap(matrix=fitz.Matrix(dpi / 72, dpi / 72),
                                  colorspace=fitz.csGRAY if grayscale else fitz.csRGB, alpha=False)
            fmt = (QtGui.QImage.Format.Format_Grayscale8 if grayscale
                   else QtGui.QImage.Format.Format_RGB888)
            img = QtGui.QImage(pix.samples, pix.width, pix.height, pix.stride, fmt).copy()
            area = painter.viewport()
            if fit:
                size = img.size().scaled(area.size(), Qt.AspectRatioMode.KeepAspectRatio)
            else:
                # πραγματικό μέγεθος: 1 pt σελίδας = 1/72 in
                size = QtCore.QSize(int(pix.width * printer.resolution() / dpi),
                                    int(pix.height * printer.resolution() / dpi))
            x = area.x() + (area.width() - size.width()) // 2 if fit else area.x()
            y = area.y() + (area.height() - size.height()) // 2 if fit else area.y()
            painter.drawImage(QtCore.QRect(x, y, size.width(), size.height()), img)
            done += 1
            if progress:
                progress(done, len(pages))
    finally:
        painter.end()
    return done


class PrintDialog(QtWidgets.QDialog):
    def __init__(self, parent=None, document=None, initial_pages=None, lang=None):
        super().__init__(parent)
        self._t = _tr(lang)
        self._doc = document
        self._count = document.fitz_doc.page_count if document is not None and document.is_open else 0
        self._initial = sorted(set(initial_pages)) if initial_pages else []
        self.setWindowTitle(self._t["title"])
        self.setMinimumWidth(400)
        self.setStyleSheet("QLabel, QRadioButton, QCheckBox { background: transparent; border: none; }")
        from pdf_tsopy.ui.print_dialog_win32 import default_printer, list_printers
        t = self._t
        lay = QtWidgets.QVBoxLayout(self)
        form = QtWidgets.QFormLayout()
        self._printer = QtWidgets.QComboBox()
        self._printer.addItems(list_printers())
        d = default_printer()
        if d and self._printer.findText(d) >= 0:
            self._printer.setCurrentText(d)
        form.addRow(t["printer"], self._printer)
        self._copies = QtWidgets.QSpinBox()
        self._copies.setRange(1, 999)
        form.addRow(t["copies"], self._copies)
        lay.addLayout(form)

        box = QtWidgets.QGroupBox(t["pages"])
        bl = QtWidgets.QVBoxLayout(box)
        self._r_all = QtWidgets.QRadioButton(t["all"])
        self._r_sel = QtWidgets.QRadioButton(t["sel"].format(n=len(self._initial)))
        self._r_custom = QtWidgets.QRadioButton(t["custom"])
        self._range = QtWidgets.QLineEdit()
        self._range.setPlaceholderText(t["ph"])
        bl.addWidget(self._r_all)
        bl.addWidget(self._r_sel)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self._r_custom)
        row.addWidget(self._range)
        bl.addLayout(row)
        self._r_sel.setVisible(bool(self._initial))
        (self._r_sel if self._initial else self._r_all).setChecked(True)
        self._range.textEdited.connect(lambda _=None: self._r_custom.setChecked(True))
        lay.addWidget(box)

        self._fit = QtWidgets.QRadioButton(t["fit"])
        self._actual = QtWidgets.QRadioButton(t["actual"])
        self._fit.setChecked(True)
        self._gray = QtWidgets.QCheckBox(t["gray"])
        for w in (self._fit, self._actual, self._gray):
            lay.addWidget(w)

        bb = QtWidgets.QDialogButtonBox()
        self._ok = bb.addButton(t["ok"], QtWidgets.QDialogButtonBox.ButtonRole.AcceptRole)
        bb.addButton(t["cancel"], QtWidgets.QDialogButtonBox.ButtonRole.RejectRole)
        bb.accepted.connect(self._accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self._ok.setEnabled(self._printer.count() > 0 and self._count > 0)
        if self._printer.count() == 0:
            self._printer.setPlaceholderText(t["noprinter"])

    # ── αποτελέσματα ────────────────────────────────────────────────
    def selected_pages(self) -> list[int]:
        if self._r_custom.isChecked():
            return parse_page_range(self._range.text(), self._count)
        if self._r_sel.isChecked() and self._initial:
            return [p for p in self._initial if 0 <= p < self._count]
        return list(range(self._count))

    def copies(self) -> int:
        return self._copies.value()

    def fit_to_page(self) -> bool:
        return self._fit.isChecked()

    def grayscale(self) -> bool:
        return self._gray.isChecked()

    def printer_name(self) -> str:
        return self._printer.currentText()

    def _accept(self):
        try:
            self.selected_pages()
        except ValueError:
            QtWidgets.QMessageBox.warning(self, self._t["title"], self._t["bad"])
            return
        self.accept()


def print_document(document, parent=None, initial_pages=None):
    """Ανοίγει τον διάλογο και τυπώνει. Δεν κάνει τίποτα για κλειστό έγγραφο."""
    if document is None or not document.is_open:
        return
    dlg = PrintDialog(parent, document, initial_pages)
    if dlg.exec() != QtWidgets.QDialog.DialogCode.Accepted:
        return
    t = dlg._t
    pages = dlg.selected_pages()
    from PyQt6.QtPrintSupport import QPrinter, QPrinterInfo
    info = next((p for p in QPrinterInfo.availablePrinters() if p.printerName() == dlg.printer_name()), None)
    printer = QPrinter(info, QPrinter.PrinterMode.HighResolution) if info else QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setCopyCount(dlg.copies())
    first = document.fitz_doc[pages[0]].rect
    printer.setPageOrientation(QtGui.QPageLayout.Orientation.Landscape if first.width > first.height
                               else QtGui.QPageLayout.Orientation.Portrait)
    prog = QtWidgets.QProgressDialog("", t["cancel"], 0, len(pages), parent)
    prog.setWindowTitle(t["title"])
    prog.setMinimumDuration(0)
    prog.setWindowModality(Qt.WindowModality.WindowModal)

    def step(i, n):
        prog.setLabelText(t["prog"].format(i=i, n=n))
        prog.setValue(i)
        QtWidgets.QApplication.processEvents()
    try:
        render_to_printer(document.fitz_doc, pages, printer, dlg.fit_to_page(), dlg.grayscale(),
                          progress=step, cancelled=prog.wasCanceled)
    except Exception as e:
        QtWidgets.QMessageBox.critical(parent, t["err"], str(e))
    finally:
        prog.close()
