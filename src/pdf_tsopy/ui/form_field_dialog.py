"""ui/form_field_dialog.py — Ορισμός νέου πεδίου φόρμας (text, checkbox, dropdown, list box)."""
from __future__ import annotations
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox, QLineEdit,
                             QPlainTextEdit, QCheckBox, QSpinBox, QLabel, QPushButton, QMessageBox)

from pdf_tsopy.i18n import tr_fb
from pdf_tsopy.ui.dialogs import DIALOG_STYLE

_FB = {
    "Créer un champ de formulaire": ("Δημιουργία πεδίου φόρμας", "Create a form field", "Formularfeld erstellen", "Crea un campo modulo", "Crear un campo de formulario"),
    "Type de champ :": ("Τύπος πεδίου:", "Field type:", "Feldtyp:", "Tipo di campo:", "Tipo de campo:"),
    "Champ de texte": ("Πεδίο κειμένου", "Text field", "Textfeld", "Campo di testo", "Campo de texto"),
    "Case à cocher": ("Πλαίσιο επιλογής (checkbox)", "Checkbox", "Kontrollkästchen", "Casella di controllo", "Casilla de verificación"),
    "Liste déroulante": ("Αναπτυσσόμενη λίστα", "Drop-down list", "Dropdown-Liste", "Elenco a discesa", "Lista desplegable"),
    "Zone de liste": ("Λίστα επιλογής", "List box", "Listenfeld", "Casella di riepilogo", "Cuadro de lista"),
    "Nom du champ :": ("Όνομα πεδίου:", "Field name:", "Feldname:", "Nome del campo:", "Nombre del campo:"),
    "Valeur initiale :": ("Αρχική τιμή:", "Initial value:", "Anfangswert:", "Valore iniziale:", "Valor inicial:"),
    "Coché au départ": ("Επιλεγμένο αρχικά", "Checked initially", "Anfangs angekreuzt", "Selezionata all’inizio", "Marcada al inicio"),
    "Options (une par ligne) :": ("Επιλογές (μία ανά γραμμή):", "Options (one per line):", "Optionen (eine pro Zeile):", "Opzioni (una per riga):", "Opciones (una por línea):"),
    "Taille du texte (pt) :": ("Μέγεθος γραμμάτων (pt):", "Font size (pt):", "Schriftgröße (pt):", "Dimensione carattere (pt):", "Tamaño de letra (pt):"),
    "Lecture seule": ("Μόνο για ανάγνωση", "Read only", "Schreibgeschützt", "Sola lettura", "Solo lectura"),
    "Texte sur plusieurs lignes": ("Κείμενο πολλών γραμμών", "Multi-line text", "Mehrzeiliger Text", "Testo su più righe", "Texto de varias líneas"),
    "Créer sur une nouvelle page vierge (après la page courante)": (
        "Δημιουργία σε νέα κενή σελίδα (μετά την τρέχουσα)",
        "Create on a new blank page (after the current page)",
        "Auf einer neuen leeren Seite erstellen (nach der aktuellen Seite)",
        "Crea su una nuova pagina vuota (dopo questa)",
        "Crear en una página en blanco nueva"),
    "Après validation, faites glisser le cadre à l'endroit voulu puis cliquez sur « Placer ».": (
        "Μετά την επιβεβαίωση, σύρε το πλαίσιο στο σημείο που θέλεις και πάτησε «Τοποθέτηση».",
        "After confirming, drag the frame to the place you want and click “Place”.",
        "Ziehen Sie nach der Bestätigung den Rahmen an die gewünschte Stelle und klicken Sie auf „Platzieren“.",
        "Dopo la conferma, trascina il riquadro dove vuoi e fai clic su «Posiziona».",
        "Después de confirmar, arrastra el marco al lugar que quieras y haz clic en «Colocar»."),
    "Continuer": ("Συνέχεια", "Continue", "Weiter", "Continua", "Continuar"),
    "Annuler": ("Ακύρωση", "Cancel", "Abbrechen", "Annulla", "Cancelar"),
    "Erreur": ("Σφάλμα", "Error", "Fehler", "Errore", "Error"),
    "Indiquez un nom de champ.": ("Δώσε όνομα πεδίου.", "Enter a field name.", "Geben Sie einen Feldnamen ein.", "Inserisci un nome per il campo.", "Escribe un nombre para el campo."),
    "Indiquez au moins une option.": ("Δώσε τουλάχιστον μία επιλογή.", "Enter at least one option.", "Geben Sie mindestens eine Option an.", "Inserisci almeno un’opzione.", "Escribe al menos una opción."),
    "Autoriser la saisie libre": ("Να επιτρέπεται και πληκτρολόγηση", "Allow typing a custom value", "Eigene Eingabe erlauben", "Consenti di scrivere un valore libero", "Permitir escribir un valor propio"),
    "champ": ("πεδίο", "field", "feld", "campo", "campo"),
}


class FormFieldDialog(QDialog):
    def __init__(self, default_name: str = "", parent=None):
        super().__init__(parent)
        self.setStyleSheet(DIALOG_STYLE)
        self.setWindowTitle(self._t("Créer un champ de formulaire"))
        self.setMinimumWidth(460)
        self._result = None

        root = QVBoxLayout(self)
        form = QFormLayout()
        self._kind = QComboBox()
        for key, label in (("text", "Champ de texte"), ("checkbox", "Case à cocher"),
                           ("combo", "Liste déroulante"), ("list", "Zone de liste")):
            self._kind.addItem(self._t(label), key)
        form.addRow(self._t("Type de champ :"), self._kind)

        self._name = QLineEdit(default_name or self._t("champ") + "1")
        form.addRow(self._t("Nom du champ :"), self._name)

        self._value_lbl = QLabel(self._t("Valeur initiale :"))
        self._value = QLineEdit()
        form.addRow(self._value_lbl, self._value)
        self._value_multi = QPlainTextEdit()
        self._value_multi.setFixedHeight(70)
        form.addRow("", self._value_multi)
        self._checked = QCheckBox(self._t("Coché au départ"))
        form.addRow("", self._checked)

        self._opt_lbl = QLabel(self._t("Options (une par ligne) :"))
        self._options = QPlainTextEdit()
        self._options.setFixedHeight(80)
        form.addRow(self._opt_lbl, self._options)

        self._size = QSpinBox()
        self._size.setRange(6, 48)
        self._size.setValue(11)
        form.addRow(self._t("Taille du texte (pt) :"), self._size)
        self._readonly = QCheckBox(self._t("Lecture seule"))
        self._editable = QCheckBox(self._t("Autoriser la saisie libre"))
        self._editable.setChecked(True)
        self._multiline = QCheckBox(self._t("Texte sur plusieurs lignes"))
        self._newpage = QCheckBox(self._t("Créer sur une nouvelle page vierge (après la page courante)"))
        form.addRow("", self._readonly)
        form.addRow("", self._editable)
        form.addRow("", self._multiline)
        form.addRow("", self._newpage)
        root.addLayout(form)

        hint = QLabel(self._t("Après validation, faites glisser le cadre à l'endroit voulu puis cliquez sur « Placer »."))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #999999; font-size: 11px;")
        root.addWidget(hint)

        row = QHBoxLayout()
        row.addStretch()
        cancel = QPushButton(self._t("Annuler"))
        cancel.clicked.connect(self.reject)
        ok = QPushButton(self._t("Continuer"))
        ok.setObjectName("primary")
        ok.setDefault(True)
        ok.clicked.connect(self._accept)
        row.addWidget(cancel)
        row.addWidget(ok)
        root.addLayout(row)

        self._multiline.toggled.connect(lambda _c: self._update_visibility())
        self._kind.currentIndexChanged.connect(self._update_visibility)
        self._update_visibility()

    def _t(self, key: str) -> str:
        return tr_fb("FormFieldDialog", key, _FB)

    def _update_visibility(self):
        k = self._kind.currentData()
        text, check, choice = k == "text", k == "checkbox", k in ("combo", "list")
        multi = text and self._multiline.isChecked()
        self._value_lbl.setVisible(text or choice)
        self._value.setVisible(choice or (text and not multi))
        self._value_multi.setVisible(multi)
        self._checked.setVisible(check)
        self._opt_lbl.setVisible(choice)
        self._options.setVisible(choice)
        self._multiline.setVisible(text)
        self._editable.setVisible(k == "combo")

    def _accept(self):
        name = self._name.text().strip()
        if not name:
            QMessageBox.warning(self, self._t("Erreur"), self._t("Indiquez un nom de champ."))
            return
        kind = self._kind.currentData()
        options = [o.strip() for o in self._options.toPlainText().splitlines() if o.strip()]
        if kind in ("combo", "list") and not options:
            QMessageBox.warning(self, self._t("Erreur"), self._t("Indiquez au moins une option."))
            return
        if kind == "checkbox":
            value = self._checked.isChecked()
        elif kind == "text" and self._multiline.isChecked():
            value = self._value_multi.toPlainText()
        else:
            value = self._value.text()
        self._result = {
            "kind": kind, "name": name, "value": value, "options": options,
            "fontsize": float(self._size.value()), "readonly": self._readonly.isChecked(),
            "multiline": self._multiline.isChecked() and kind == "text",
            "editable": self._editable.isChecked() and kind == "combo",
            "new_page": self._newpage.isChecked(),
        }
        self.accept()

    def get_result(self):
        return self._result
