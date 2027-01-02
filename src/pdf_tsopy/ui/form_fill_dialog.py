"""ui/form_fill_dialog.py — Συμπλήρωση πεδίων φόρμας PDF (text, checkbox, radio, combo/list)."""
from __future__ import annotations
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QScrollArea, QWidget,
                             QLabel, QLineEdit, QPlainTextEdit, QCheckBox, QComboBox, QPushButton)

from pdf_tsopy.i18n import tr_fb
from pdf_tsopy.ui.dialogs import DIALOG_STYLE

_FB = {   # κλειδί (γαλλικά) → (el, en, de)
    "Remplir le formulaire": ("Συμπλήρωση φόρμας", "Fill in the form", "Formular ausfüllen", "Compila il modulo", "Rellenar el formulario"),
    "Page {0}": ("Σελίδα {0}", "Page {0}", "Seite {0}", "Pagina {0}", "Página {0}"),
    "Appliquer": ("Εφαρμογή", "Apply", "Anwenden", "Applica", "Aplicar"),
    "Annuler": ("Ακύρωση", "Cancel", "Abbrechen", "Annulla", "Cancelar"),
    "(lecture seule)": ("(μόνο για ανάγνωση)", "(read only)", "(schreibgeschützt)", "(sola lettura)", "(solo lectura)"),
    "Aucune sélection": ("Καμία επιλογή", "No selection", "Keine Auswahl", "Nessuna selezione", "Sin selección"),
    "{0} champ(s) dans ce document. Seules vos modifications sont appliquées.": (
        "{0} πεδίο(α) σε αυτό το έγγραφο. Εφαρμόζονται μόνο οι αλλαγές σου.",
        "{0} field(s) in this document. Only your changes are applied.",
        "{0} Feld(er) in diesem Dokument. Nur Ihre Änderungen werden übernommen.",
        "{0} campo/i in questo documento. Vengono applicate solo le tue modifiche.",
        "{0} campo(s) en este documento. Solo se aplican tus cambios."),
}


class FormFillDialog(QDialog):
    def __init__(self, fields: list[dict], parent=None):
        super().__init__(parent)
        self.setStyleSheet(DIALOG_STYLE)
        self.setWindowTitle(self._t("Remplir le formulaire"))
        self.setMinimumSize(520, 460)
        self._editors: dict[str, tuple[str, QWidget, object, bool]] = {}   # nom → (kind, widget, initial, readonly)

        root = QVBoxLayout(self)
        info = QLabel(self._t("{0} champ(s) dans ce document. Seules vos modifications sont appliquées.").format(len(fields)))
        info.setWordWrap(True)
        info.setStyleSheet("color: #999999; font-size: 11px;")
        root.addWidget(info)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        host = QWidget()
        form = QFormLayout(host)
        last_page = None
        for f in fields:
            page = f["pages"][0] if f["pages"] else 0
            if page != last_page:
                head = QLabel(self._t("Page {0}").format(page + 1))
                head.setStyleSheet("color: #6BBF4E; font-weight: bold; padding-top: 8px;")
                form.addRow(head)
                last_page = page
            label = f["name"] + (" " + self._t("(lecture seule)") if f["readonly"] else "")
            editor = self._make_editor(f)
            editor.setEnabled(not f["readonly"])
            form.addRow(label, editor)
            self._editors[f["name"]] = (f["kind"], editor, f["value"], f["readonly"])
        scroll.setWidget(host)
        root.addWidget(scroll, 1)

        row = QHBoxLayout()
        row.addStretch()
        cancel = QPushButton(self._t("Annuler"))
        cancel.clicked.connect(self.reject)
        ok = QPushButton(self._t("Appliquer"))
        ok.setObjectName("primary")
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(ok)
        root.addLayout(row)

    def _t(self, key: str) -> str:
        return tr_fb("FormFillDialog", key, _FB)

    def _make_editor(self, f: dict) -> QWidget:
        kind, value = f["kind"], f["value"]
        if kind == "text":
            if f["multiline"]:
                w = QPlainTextEdit(str(value))
                w.setFixedHeight(72)
                return w
            return QLineEdit(str(value))
        if kind == "checkbox":
            return QCheckBox(checked=bool(value))
        combo = QComboBox()
        if kind == "radio":
            combo.addItem(self._t("Aucune sélection"), "")
            for o in f["options"]:
                combo.addItem(o, o)
            combo.setCurrentIndex(max(0, combo.findData(value)))
        else:   # combo / list
            options = list(f["options"])
            if value not in options:      # κενή ή εκτός λίστας τιμή: την κρατάμε ώστε να μην αλλάξει αθόρυβα
                combo.addItem(str(value), str(value))
            for o in options:
                combo.addItem(o, o)
            combo.setCurrentIndex(max(0, combo.findData(value)))
            if kind == "combo" and f.get("editable"):
                combo.setEditable(True)
                combo.setCurrentText(str(value))
                combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        return combo

    def get_changes(self) -> dict:
        """Μόνο όσα πεδία άλλαξε ο χρήστης: {όνομα: νέα τιμή}."""
        changes: dict = {}
        for name, (kind, w, initial, readonly) in self._editors.items():
            if readonly:
                continue
            if kind == "text":
                cur = w.toPlainText() if isinstance(w, QPlainTextEdit) else w.text()
            elif kind == "checkbox":
                cur = w.isChecked()
            else:
                if isinstance(w, QComboBox) and w.isEditable():
                    cur = w.currentText()
                else:
                    cur = w.currentData()
                    cur = "" if cur is None else str(cur)
            if cur != initial and not (kind == "checkbox" and bool(cur) == bool(initial)):
                changes[name] = cur
        return changes
