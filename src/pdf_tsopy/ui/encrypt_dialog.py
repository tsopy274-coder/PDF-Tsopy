# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
"""ui/encrypt_dialog.py — Προστασία με κωδικούς και δικαιώματα."""
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QLineEdit, QCheckBox, QLabel,
                             QDialogButtonBox, QGroupBox, QMessageBox)
from PyQt6.QtCore import Qt
from pdf_tsopy.i18n import tr_fb
from pdf_tsopy.operations.protect_perms import ALL, unrestricted

_FB = {
    "Protection par mot de passe": {"el": "Προστασία με κωδικό", "en": "Password protection", "de": "Passwortschutz"},
    "Mot de passe d'ouverture (facultatif)": {"el": "Κωδικός ανοίγματος (προαιρετικός)",
        "en": "Open password (optional)", "de": "Öffnungspasswort (optional)"},
    "Confirmer": {"el": "Επιβεβαίωση", "en": "Confirm", "de": "Bestätigen"},
    "Mot de passe propriétaire (pour les restrictions)": {"el": "Κωδικός ιδιοκτήτη (για τους περιορισμούς)",
        "en": "Owner password (for restrictions)", "de": "Besitzerpasswort (für Einschränkungen)"},
    "Afficher les mots de passe": {"el": "Εμφάνιση κωδικών", "en": "Show passwords", "de": "Passwörter anzeigen"},
    "Actions autorisées": {"el": "Τι επιτρέπεται", "en": "Allowed actions", "de": "Erlaubte Aktionen"},
    "print": {"el": "Εκτύπωση", "en": "Printing", "de": "Drucken"},
    "print_hq": {"el": "Εκτύπωση υψηλής ποιότητας", "en": "High-quality printing", "de": "Hochwertiges Drucken"},
    "copy": {"el": "Αντιγραφή κειμένου και εικόνων", "en": "Copying text and images", "de": "Text und Bilder kopieren"},
    "modify": {"el": "Επεξεργασία περιεχομένου", "en": "Editing content", "de": "Inhalt bearbeiten"},
    "annotate": {"el": "Σχόλια και συμπλήρωση φορμών", "en": "Comments and form filling", "de": "Kommentare und Formulare ausfüllen"},
    "assemble": {"el": "Οργάνωση σελίδων (εισαγωγή, διαγραφή, περιστροφή)",
                 "en": "Page organisation (insert, delete, rotate)", "de": "Seitenverwaltung (einfügen, löschen, drehen)"},
    "Note : les restrictions fonctionnent avec les lecteurs PDF courants, mais certains programmes peuvent les ignorer. "
    "Pour une vraie confidentialité, utilisez un mot de passe d'ouverture.": {
        "el": "Σημείωση: οι περιορισμοί τηρούνται από τα συνηθισμένα προγράμματα PDF, αλλά κάποια προγράμματα μπορεί να τους αγνοήσουν. "
              "Για πραγματική εμπιστευτικότητα χρησιμοποίησε κωδικό ανοίγματος.",
        "en": "Note: restrictions are honoured by common PDF readers, but some programs may ignore them. "
              "For real confidentiality, use an open password.",
        "de": "Hinweis: Einschränkungen werden von gängigen PDF-Programmen beachtet, manche Programme ignorieren sie jedoch. "
              "Für echte Vertraulichkeit verwenden Sie ein Öffnungspasswort."},
    "Les deux mots de passe sont vides.": {"el": "Δεν έβαλες κανέναν κωδικό.", "en": "No password entered.",
        "de": "Kein Passwort eingegeben."},
    "La confirmation du mot de passe d'ouverture ne correspond pas.": {
        "el": "Η επιβεβαίωση του κωδικού ανοίγματος δεν ταιριάζει.", "en": "The open password confirmation does not match.",
        "de": "Die Bestätigung des Öffnungspassworts stimmt nicht überein."},
    "La confirmation du mot de passe propriétaire ne correspond pas.": {
        "el": "Η επιβεβαίωση του κωδικού ιδιοκτήτη δεν ταιριάζει.", "en": "The owner password confirmation does not match.",
        "de": "Die Bestätigung des Besitzerpassworts stimmt nicht überein."},
    "Pour restreindre des actions, il faut un mot de passe propriétaire, différent du mot de passe d'ouverture.": {
        "el": "Για να περιορίσεις ενέργειες χρειάζεται κωδικός ιδιοκτήτη, διαφορετικός από τον κωδικό ανοίγματος.",
        "en": "To restrict actions you need an owner password that differs from the open password.",
        "de": "Zum Einschränken von Aktionen ist ein Besitzerpasswort nötig, das sich vom Öffnungspasswort unterscheidet."},
    "Erreur": {"el": "Σφάλμα", "en": "Error", "de": "Fehler"},
}


def _t(k):
    return tr_fb("EncryptDialog", k, _FB)


class EncryptDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_t("Protection par mot de passe"))
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self._u1, self._u2, self._o1, self._o2 = (QLineEdit() for _ in range(4))
        for e in (self._u1, self._u2, self._o1, self._o2):
            e.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow(_t("Mot de passe d'ouverture (facultatif)"), self._u1)
        form.addRow(_t("Confirmer"), self._u2)
        form.addRow(_t("Mot de passe propriétaire (pour les restrictions)"), self._o1)
        form.addRow(_t("Confirmer"), self._o2)
        lay.addLayout(form)
        self._show = QCheckBox(_t("Afficher les mots de passe"))
        self._show.toggled.connect(self._toggle_echo)
        lay.addWidget(self._show)

        box = QGroupBox(_t("Actions autorisées"))
        bl = QVBoxLayout(box)
        self._cb = {}
        for k in ALL:
            c = QCheckBox(_t(k))
            c.setChecked(k in ("print", "print_hq", "copy"))
            self._cb[k] = c
            bl.addWidget(c)
        lay.addWidget(box)
        note = QLabel(_t("Note : les restrictions fonctionnent avec les lecteurs PDF courants, mais certains programmes peuvent les ignorer. "
                         "Pour une vraie confidentialité, utilisez un mot de passe d'ouverture."))
        note.setWordWrap(True)
        lay.addWidget(note)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.result_data = None

    def _toggle_echo(self, on):
        m = QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password
        for e in (self._u1, self._u2, self._o1, self._o2):
            e.setEchoMode(m)

    def _err(self, key):
        QMessageBox.warning(self, _t("Erreur"), _t(key))

    def _ok(self):
        u, u2, o, o2 = self._u1.text(), self._u2.text(), self._o1.text(), self._o2.text()
        allowed = [k for k, c in self._cb.items() if c.isChecked()]
        if not u and not o:
            return self._err("Les deux mots de passe sont vides.")
        if u != u2:
            return self._err("La confirmation du mot de passe d'ouverture ne correspond pas.")
        if o != o2:
            return self._err("La confirmation du mot de passe propriétaire ne correspond pas.")
        if not unrestricted(allowed) and (not o or o == u):
            return self._err("Pour restreindre des actions, il faut un mot de passe propriétaire, différent du mot de passe d'ouverture.")
        self.result_data = (u, o, allowed)
        self.accept()


def ask_encrypt_options(parent=None):
    """→ (user_pw, owner_pw, allowed_keys) ή None."""
    d = EncryptDialog(parent)
    return d.result_data if d.exec() == QDialog.DialogCode.Accepted else None
