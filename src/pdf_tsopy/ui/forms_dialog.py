# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
ui/forms_dialog.py — Δημιουργία φόρμας (πεδία κειμένου, checkbox, λίστα, υπογραφή).

Σύρεις με το ποντίκι πάνω στη σελίδα εκεί που θέλεις το πεδίο.
Το ανοιχτό έγγραφο δεν αλλάζει: το αποτέλεσμα αποθηκεύεται ως ΝΕΟ αρχείο.
"""
from __future__ import annotations

from pathlib import Path

import pymupdf
from PyQt6.QtCore import Qt, QPointF, QRectF, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QMessageBox, QPushButton, QScrollArea,
    QSpinBox, QVBoxLayout, QWidget,
)

from pdf_tsopy.operations import form_builder as F

_T = {
    "el": {
        "title": "Δημιουργία φόρμας",
        "type": "Τύπος πεδίου",
        "name": "Όνομα πεδίου",
        "label": "Ετικέτα (προαιρετικά, τυπώνεται πάνω από το πεδίο)",
        "options": "Επιλογές λίστας (χωρισμένες με ;)",
        "required": "Υποχρεωτικό πεδίο",
        "fontsize": "Μέγεθος γραμματοσειράς",
        "hint": "Σύρε με το ποντίκι πάνω στη σελίδα για να σχεδιάσεις το πεδίο. Απλό κλικ βάζει προεπιλεγμένο μέγεθος.",
        "page": "Σελίδα",
        "of": "από",
        "fields": "Πεδία που προστέθηκαν",
        "delete": "Διαγραφή επιλεγμένου",
        "save": "Δημιουργία φόρμας (Αποθήκευση ως…)",
        "close": "Κλείσιμο",
        "k_text": "Πεδίο κειμένου",
        "k_multiline": "Πεδίο κειμένου (πολλές γραμμές)",
        "k_checkbox": "Checkbox",
        "k_dropdown": "Λίστα επιλογής (dropdown)",
        "k_signature": "Πεδίο υπογραφής",
        "none": "Δεν έχεις προσθέσει κανένα πεδίο.",
        "save_title": "Αποθήκευση φόρμας",
        "done": "Η φόρμα δημιουργήθηκε:\n{0}",
        "err": "Σφάλμα",
        "need_opts": "Γράψε τις επιλογές της λίστας, χωρισμένες με ;",
        "page_label": "Σελίδα {0} — {1} πεδία σε αυτή τη σελίδα",
    },
    "en": {
        "title": "Create form",
        "type": "Field type",
        "name": "Field name",
        "label": "Label (optional, printed above the field)",
        "options": "List options (separated by ;)",
        "required": "Required field",
        "fontsize": "Font size",
        "hint": "Drag on the page to draw the field. A simple click uses a default size.",
        "page": "Page",
        "of": "of",
        "fields": "Added fields",
        "delete": "Delete selected",
        "save": "Create form (Save as…)",
        "close": "Close",
        "k_text": "Text field",
        "k_multiline": "Text field (multi-line)",
        "k_checkbox": "Checkbox",
        "k_dropdown": "Dropdown list",
        "k_signature": "Signature field",
        "none": "No fields added yet.",
        "save_title": "Save form",
        "done": "Form created:\n{0}",
        "err": "Error",
        "need_opts": "Enter the list options, separated by ;",
        "page_label": "Page {0} — {1} fields on this page",
    },
    "fr": {
        "title": "Créer un formulaire",
        "type": "Type de champ",
        "name": "Nom du champ",
        "label": "Libellé (facultatif, imprimé au-dessus du champ)",
        "options": "Options de la liste (séparées par ;)",
        "required": "Champ obligatoire",
        "fontsize": "Taille de police",
        "hint": "Faites glisser sur la page pour dessiner le champ. Un simple clic utilise une taille par défaut.",
        "page": "Page",
        "of": "sur",
        "fields": "Champs ajoutés",
        "delete": "Supprimer la sélection",
        "save": "Créer le formulaire (Enregistrer sous…)",
        "close": "Fermer",
        "k_text": "Champ texte",
        "k_multiline": "Champ texte (plusieurs lignes)",
        "k_checkbox": "Case à cocher",
        "k_dropdown": "Liste déroulante",
        "k_signature": "Champ de signature",
        "none": "Aucun champ ajouté.",
        "save_title": "Enregistrer le formulaire",
        "done": "Formulaire créé :\n{0}",
        "err": "Erreur",
        "need_opts": "Saisissez les options de la liste, séparées par ;",
        "page_label": "Page {0} — {1} champs sur cette page",
    },
    "de": {
        "title": "Formular erstellen",
        "type": "Feldtyp",
        "name": "Feldname",
        "label": "Beschriftung (optional, über dem Feld gedruckt)",
        "options": "Listenoptionen (getrennt durch ;)",
        "required": "Pflichtfeld",
        "fontsize": "Schriftgröße",
        "hint": "Ziehen Sie auf der Seite, um das Feld zu zeichnen. Ein einfacher Klick nutzt eine Standardgröße.",
        "page": "Seite",
        "of": "von",
        "fields": "Hinzugefügte Felder",
        "delete": "Auswahl löschen",
        "save": "Formular erstellen (Speichern unter…)",
        "close": "Schließen",
        "k_text": "Textfeld",
        "k_multiline": "Textfeld (mehrzeilig)",
        "k_checkbox": "Kontrollkästchen",
        "k_dropdown": "Dropdown-Liste",
        "k_signature": "Signaturfeld",
        "none": "Noch keine Felder hinzugefügt.",
        "save_title": "Formular speichern",
        "done": "Formular erstellt:\n{0}",
        "err": "Fehler",
        "need_opts": "Geben Sie die Listenoptionen ein, getrennt durch ;",
        "page_label": "Seite {0} — {1} Felder auf dieser Seite",
    },
    "it": {
        'title': "Crea modulo",
        'type': "Tipo di campo",
        'name': "Nome del campo",
        'label': "Etichetta (facoltativa, scritta sopra il campo)",
        'options': "Opzioni dell’elenco (separate da ;)",
        'required': "Campo obbligatorio",
        'fontsize': "Dimensione carattere",
        'hint': "Trascina sulla pagina per disegnare il campo. Un semplice clic usa una dimensione predefinita.",
        'page': "Pagina",
        'of': "di",
        'fields': "Campi aggiunti",
        'delete': "Elimina selezionato",
        'save': "Crea modulo (Salva con nome…)",
        'close': "Chiudi",
        'k_text': "Campo di testo",
        'k_multiline': "Campo di testo (più righe)",
        'k_checkbox': "Casella di controllo",
        'k_dropdown': "Elenco a discesa",
        'k_signature': "Campo firma",
        'none': "Nessun campo aggiunto.",
        'save_title': "Salva modulo",
        'done': "Modulo creato:\n{0}",
        'err': "Errore",
        'need_opts': "Scrivi le opzioni dell’elenco, separate da ;",
        'page_label': "Pagina {0} — {1} campi in questa pagina",
    },
    "es": {
        'title': "Crear formulario",
        'type': "Tipo de campo",
        'name': "Nombre del campo",
        'label': "Etiqueta (opcional, aparece encima del campo)",
        'options': "Opciones de la lista (separadas por ;)",
        'required': "Campo obligatorio",
        'fontsize': "Tamaño de letra",
        'hint': "Arrastra sobre la página para dibujar el campo. Un simple clic usa un tamaño predeterminado.",
        'page': "Página",
        'of': "de",
        'fields': "Campos añadidos",
        'delete': "Eliminar seleccionado",
        'save': "Crear formulario (Guardar como…)",
        'close': "Cerrar",
        'k_text': "Campo de texto",
        'k_multiline': "Campo de texto (varias líneas)",
        'k_checkbox': "Casilla de verificación",
        'k_dropdown': "Lista desplegable",
        'k_signature': "Campo de firma",
        'none': "Aún no hay campos.",
        'save_title': "Guardar formulario",
        'done': "Formulario creado:\n{0}",
        'err': "Error",
        'need_opts': "Escribe las opciones de la lista, separadas por ;",
        'page_label': "Página {0} — {1} campos en esta página",
    },
}


def forms_lang() -> str:
    lang = "el"
    try:
        from pdf_tsopy.i18n import get_language
        lang = (get_language() or "el")[:2]
    except Exception:
        try:
            from pdf_tsopy.i18n import current_lang
            lang = (current_lang() or "el")[:2]
        except Exception:
            pass
    return lang if lang in _T else "el"


def tr_forms(key: str) -> str:
    return _T[forms_lang()].get(key) or _T["en"].get(key, key)


_PREVIEW_W = 620


class _PageCanvas(QWidget):
    """Προεπισκόπηση σελίδας· ο χρήστης σχεδιάζει ορθογώνιο για κάθε πεδίο."""
    rect_drawn = pyqtSignal(float, float, float, float)   # PDF points (x0, y0, x1, y1), όπως φαίνεται η σελίδα

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pix: QPixmap | None = None
        self._zoom = 1.0
        self._start: QPointF | None = None
        self._cur: QPointF | None = None
        self._overlays: list[tuple[QRectF, str]] = []   # σε PDF points
        self.setCursor(Qt.CursorShape.CrossCursor)

    def set_page(self, pix: QPixmap, zoom: float):
        self._pix = pix
        self._zoom = zoom
        self.setFixedSize(pix.size())
        self.update()

    def set_overlays(self, items: list[tuple[QRectF, str]]):
        self._overlays = items
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        if self._pix:
            p.drawPixmap(0, 0, self._pix)
        z = self._zoom
        for r, text in self._overlays:
            rr = QRectF(r.x() * z, r.y() * z, r.width() * z, r.height() * z)
            p.fillRect(rr, QColor(40, 120, 220, 70))
            p.setPen(QPen(QColor(30, 90, 190), 1))
            p.drawRect(rr)
            p.drawText(rr.adjusted(2, 0, 0, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
        if self._start is not None and self._cur is not None:
            pen = QPen(QColor(30, 160, 60), 2, Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.drawRect(QRectF(self._start, self._cur).normalized())
        p.end()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._start = e.position()
            self._cur = e.position()
            self.update()

    def mouseMoveEvent(self, e):
        if self._start is not None:
            self._cur = e.position()
            self.update()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton or self._start is None:
            return
        a, b = self._start, e.position()
        self._start = self._cur = None
        self.update()
        z = self._zoom
        x0, x1 = sorted((a.x() / z, b.x() / z))
        y0, y1 = sorted((a.y() / z, b.y() / z))
        self.rect_drawn.emit(x0, y0, x1, y1)


class FormsBuilderDialog(QDialog):
    def __init__(self, parent, pdf_bytes: bytes, source_path=None):
        super().__init__(parent)
        self._bytes = pdf_bytes
        self._src = Path(source_path) if source_path else None
        self._doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        self._specs: list[F.FieldSpec] = []
        self._counter = 1
        self.result_path: str | None = None
        self.setWindowTitle(tr_forms("title"))
        self.resize(1080, 760)
        self._build_ui()
        self._render_page()

    # ── UI ────────────────────────────────────────────────────────────
    def _build_ui(self):
        root = QHBoxLayout(self)

        # αριστερά: σελίδα
        left = QVBoxLayout()
        nav = QHBoxLayout()
        nav.addWidget(QLabel(tr_forms("page")))
        self.spin_page = QSpinBox()
        self.spin_page.setRange(1, max(1, len(self._doc)))
        self.spin_page.valueChanged.connect(self._render_page)
        nav.addWidget(self.spin_page)
        nav.addWidget(QLabel(f"{tr_forms('of')} {len(self._doc)}"))
        nav.addStretch()
        self.lbl_page = QLabel("")
        nav.addWidget(self.lbl_page)
        left.addLayout(nav)
        self.canvas = _PageCanvas()
        self.canvas.rect_drawn.connect(self._on_rect)
        scroll = QScrollArea()
        scroll.setWidget(self.canvas)
        scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left.addWidget(scroll, 1)
        root.addLayout(left, 3)

        # δεξιά: ρυθμίσεις
        right = QVBoxLayout()
        right.addWidget(QLabel(tr_forms("type")))
        self.cmb_kind = QComboBox()
        for k in F.KINDS:
            self.cmb_kind.addItem(tr_forms("k_" + k), k)
        self.cmb_kind.currentIndexChanged.connect(self._on_kind_changed)
        right.addWidget(self.cmb_kind)

        right.addWidget(QLabel(tr_forms("name")))
        self.ed_name = QLineEdit(self._next_name())
        right.addWidget(self.ed_name)

        right.addWidget(QLabel(tr_forms("label")))
        self.ed_label = QLineEdit()
        right.addWidget(self.ed_label)

        self.lbl_opts = QLabel(tr_forms("options"))
        self.ed_opts = QLineEdit()
        right.addWidget(self.lbl_opts)
        right.addWidget(self.ed_opts)

        self.chk_req = QCheckBox(tr_forms("required"))
        right.addWidget(self.chk_req)

        self.lbl_fs = QLabel(tr_forms("fontsize"))
        self.spin_fs = QDoubleSpinBox()
        self.spin_fs.setRange(6, 36)
        self.spin_fs.setValue(11)
        right.addWidget(self.lbl_fs)
        right.addWidget(self.spin_fs)

        hint = QLabel(tr_forms("hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#2E7D32;")
        right.addWidget(hint)

        right.addWidget(QLabel(tr_forms("fields")))
        self.lst = QListWidget()
        right.addWidget(self.lst, 1)
        btn_del = QPushButton(tr_forms("delete"))
        btn_del.clicked.connect(self._delete_selected)
        right.addWidget(btn_del)

        self.btn_save = QPushButton(tr_forms("save"))
        self.btn_save.setStyleSheet("background:#2E7D32; color:white; font-weight:bold; padding:8px;")
        self.btn_save.clicked.connect(self._save)
        right.addWidget(self.btn_save)
        btn_close = QPushButton(tr_forms("close"))
        btn_close.clicked.connect(self.reject)
        right.addWidget(btn_close)
        root.addLayout(right, 1)
        self._on_kind_changed()

    def _kind(self) -> str:
        return self.cmb_kind.currentData()

    def _on_kind_changed(self):
        k = self._kind()
        is_dd = k == F.KIND_DROPDOWN
        self.lbl_opts.setVisible(is_dd)
        self.ed_opts.setVisible(is_dd)
        has_font = k in (F.KIND_TEXT, F.KIND_MULTILINE, F.KIND_DROPDOWN)
        self.lbl_fs.setVisible(has_font)
        self.spin_fs.setVisible(has_font)

    def _next_name(self) -> str:
        names = {s.name for s in self._specs}
        while f"field_{self._counter}" in names:
            self._counter += 1
        return f"field_{self._counter}"

    # ── σελίδα ────────────────────────────────────────────────────────
    def _cur_page(self) -> int:
        return self.spin_page.value() - 1

    def _render_page(self):
        page = self._doc[self._cur_page()]
        zoom = _PREVIEW_W / page.rect.width
        pm = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        img = QImage(pm.samples, pm.width, pm.height, pm.stride, QImage.Format.Format_RGB888).copy()
        self.canvas.set_page(QPixmap.fromImage(img), zoom)
        self._refresh_overlays()

    def _refresh_overlays(self):
        pg = self._cur_page()
        items = [(QRectF(s.rect[0], s.rect[1], s.rect[2] - s.rect[0], s.rect[3] - s.rect[1]), s.name)
                 for s in self._specs if s.page == pg]
        self.canvas.set_overlays(items)
        self.lbl_page.setText(tr_forms("page_label").format(pg + 1, len(items)))

    # ── προσθήκη πεδίου ───────────────────────────────────────────────
    def _on_rect(self, x0: float, y0: float, x1: float, y1: float):
        kind = self._kind()
        opts: list[str] = []
        if kind == F.KIND_DROPDOWN:
            opts = [o.strip() for o in self.ed_opts.text().split(";") if o.strip()]
            if not opts:
                QMessageBox.warning(self, tr_forms("title"), tr_forms("need_opts"))
                return
        page = self._doc[self._cur_page()]
        w, h = x1 - x0, y1 - y0
        dw, dh = F.default_size(kind)
        if w < 6 and h < 6:                       # απλό κλικ → προεπιλεγμένο μέγεθος
            x1, y1 = x0 + dw, y0 + dh
        elif kind == F.KIND_CHECKBOX:             # checkbox πάντα τετράγωνο
            side = max(10.0, min(w, h) if min(w, h) > 6 else max(w, h))
            x1, y1 = x0 + side, y0 + side
        else:
            if w < 14:
                x1 = x0 + max(dw, 14)
            if h < 10:
                y1 = y0 + max(dh, 10)
        pr = page.rect
        x1 = min(x1, pr.x1); y1 = min(y1, pr.y1)
        x0 = max(x0, pr.x0); y0 = max(y0, pr.y0)

        name = self.ed_name.text().strip() or self._next_name()
        spec = F.FieldSpec(
            kind=kind, name=name, page=self._cur_page(), rect=(x0, y0, x1, y1),
            label=self.ed_label.text().strip(), options=opts,
            required=self.chk_req.isChecked(), fontsize=self.spin_fs.value())
        self._specs.append(spec)
        self.lst.addItem(f"{self._cur_page() + 1}: {name} — {tr_forms('k_' + kind)}")
        self._counter += 1
        self.ed_name.setText(self._next_name())
        self.ed_label.clear()
        self._refresh_overlays()

    def _delete_selected(self):
        row = self.lst.currentRow()
        if row < 0:
            return
        self.lst.takeItem(row)
        self._specs.pop(row)
        self._refresh_overlays()

    # ── αποθήκευση ────────────────────────────────────────────────────
    def _save(self):
        if not self._specs:
            QMessageBox.information(self, tr_forms("title"), tr_forms("none"))
            return
        stem = self._src.stem if self._src else "form"
        start_dir = str(self._src.parent) if self._src else ""
        default = str(Path(start_dir) / f"{stem}_form.pdf") if start_dir else f"{stem}_form.pdf"
        path, _ = QFileDialog.getSaveFileName(self, tr_forms("save_title"), default, "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            if self._src and Path(path).resolve() == self._src.resolve():
                raise ValueError({"el": "Διάλεξε διαφορετικό όνομα από το αρχικό αρχείο.",
                                  "fr": "Choisissez un nom différent du fichier d'origine.",
                                  "de": "Wählen Sie einen anderen Namen als die Originaldatei.",
                                  "it": "Scegli un nome diverso dal file originale.",
                                  "es": "Elige un nombre distinto del archivo original."}.get(
                                      forms_lang(), "Choose a different name than the original file."))
            data = F.apply_fields(self._bytes, self._specs)
            Path(path).write_bytes(data)
        except Exception as e:
            QMessageBox.critical(self, tr_forms("err"), str(e))
            return
        self.result_path = path
        QMessageBox.information(self, tr_forms("title"), tr_forms("done").format(path))
        self.accept()

    def done(self, r):
        try:
            self._doc.close()
        except Exception:
            pass
        super().done(r)
