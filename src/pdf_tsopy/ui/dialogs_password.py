# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
ui/dialogs_password.py — Παράθυρο "Προστασία με κωδικό", όπως το Acrobat Pro.

Ροή (όπως το Acrobat):
1. "Απαιτείται κωδικός για άνοιγμα" -> user password
2. "Περιορισμός επεξεργασίας / εκτύπωσης" -> owner password + checkboxes
3. Αν δεν βάλεις owner password, χρησιμοποιείται ο ίδιος με τον κωδικό ανοίγματος.
4. "Αφαίρεση προστασίας" -> καλείται με mode="remove".

Το παράθυρο ΔΕΝ αποθηκεύει κωδικούς πουθενά. Τους επιστρέφει μόνο
στον καλούντα, ο οποίος τους περνάει αμέσως στο security.encrypt_pdf()
και μετά τους ξεχνάει.

Χρήση:
    result = ask_password_protection(parent, is_encrypted=False)
    # result = None (ακύρωση) ή dict:
    #   {"mode": "encrypt", "user_pw": "...", "owner_pw": "...", "permissions": int}
    #   {"mode": "remove", "password": "..."}
"""
from __future__ import annotations

from PyQt6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QGroupBox,
    QLabel, QLineEdit, QMessageBox, QVBoxLayout,
)

from pdf_tsopy.operations.security import build_permissions, PERM_ALL, PRESETS
from pdf_tsopy.messages import msg as _msg


def _password_field(placeholder: str = "") -> QLineEdit:
    w = QLineEdit()
    w.setEchoMode(QLineEdit.EchoMode.Password)
    w.setPlaceholderText(placeholder)
    return w


def ask_password_protection(parent, is_encrypted: bool = False):
    """Δείχνει το παράθυρο προστασίας. Επιστρέφει dict ή None."""
    dlg = QDialog(parent)
    dlg.setWindowTitle(_msg("Προστασία με κωδικό"))
    dlg.setMinimumWidth(420)

    layout = QVBoxLayout(dlg)

    info = QLabel(
        _msg("Όπως στο Acrobat: ο κωδικός ανοίγματος κλειδώνει το PDF.\n"
        "Ο κωδικός δικαιωμάτων επιτρέπει το άνοιγμα, αλλά περιορίζει\n"
        "εκτύπωση, αντιγραφή και επεξεργασία.")
    )
    info.setWordWrap(True)
    layout.addWidget(info)

    # --- Κωδικός ανοίγματος ---
    grp_open = QGroupBox(_msg("Κωδικός ανοίγματος"))
    grp_open.setCheckable(True)
    grp_open.setChecked(not is_encrypted)  # αν είναι ήδη κλειδωμένο, default = αλλαγή δικαιωμάτων
    fl_open = QFormLayout(grp_open)
    user_pw = _password_field(_msg("Κωδικός για να ανοίγει το PDF"))
    user_pw2 = _password_field(_msg("Επανάληψη κωδικού"))
    fl_open.addRow(_msg("Κωδικός:"), user_pw)
    fl_open.addRow(_msg("Επανάληψη:"), user_pw2)
    layout.addWidget(grp_open)

    # --- Περιορισμοί ---
    grp_perm = QGroupBox(_msg("Περιορισμός επεξεργασίας / εκτύπωσης"))
    grp_perm.setCheckable(True)
    grp_perm.setChecked(False)
    fl_perm = QFormLayout(grp_perm)
    owner_pw = _password_field(_msg("Κωδικός δικαιωμάτων (αν κενό = ίδιος με πάνω)"))
    owner_pw2 = _password_field(_msg("Επανάληψη κωδικού δικαιωμάτων"))
    fl_perm.addRow(_msg("Κωδικός:"), owner_pw)
    fl_perm.addRow(_msg("Επανάληψη:"), owner_pw2)
    layout.addWidget(grp_perm)

    # Checkboxes δικαιωμάτων (μέσα στο group περιορισμών)
    cb_print = QCheckBox(_msg("Να επιτρέπεται η εκτύπωση"))
    cb_print.setChecked(True)
    cb_copy = QCheckBox(_msg("Να επιτρέπεται η αντιγραφή κειμένου / εικόνων"))
    cb_copy.setChecked(False)
    cb_modify = QCheckBox(_msg("Να επιτρέπεται η επεξεργασία"))
    cb_modify.setChecked(False)
    cb_annot = QCheckBox(_msg("Να επιτρέπεται ο σχολιασμός"))
    cb_annot.setChecked(False)
    cb_form = QCheckBox(_msg("Να επιτρέπεται η συμπλήρωση φορμών"))
    cb_form.setChecked(True)
    for cb in (cb_print, cb_copy, cb_modify, cb_annot, cb_form):
        fl_perm.addRow(cb)

    # --- Αφαίρεση ---
    btn_remove = None
    remove_pw = None
    if is_encrypted:
        grp_remove = QGroupBox(_msg("Αφαίρεση προστασίας"))
        fl_rem = QFormLayout(grp_remove)
        remove_pw = _password_field(_msg("Τρέχων κωδικός"))
        fl_rem.addRow(_msg("Κωδικός:"), remove_pw)
        layout.addWidget(grp_remove)

    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
    )
    buttons.button(QDialogButtonBox.StandardButton.Ok).setText(_msg("Εφαρμογή"))
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(_msg("Άκυρο"))
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    layout.addWidget(buttons)

    if dlg.exec() != QDialog.DialogCode.Accepted:
        return None

    # Αν ο χρήστης συμπλήρωσε κωδικό αφαίρεσης, προτεραιότητα έχει η αφαίρεση
    if is_encrypted and remove_pw is not None and remove_pw.text():
        return {"mode": "remove", "password": remove_pw.text()}

    if not grp_open.isChecked() and not grp_perm.isChecked():
        QMessageBox.warning(parent, _msg("Προστασία"), _msg("Διάλεξε τουλάχιστον μία επιλογή."))
        return None

    user = user_pw.text() if grp_open.isChecked() else ""
    if grp_open.isChecked():
        if not user:
            QMessageBox.warning(parent, _msg("Προστασία"), _msg("Βάλε κωδικό ανοίγματος."))
            return None
        if user != user_pw2.text():
            QMessageBox.warning(parent, _msg("Προστασία"), _msg("Οι κωδικοί ανοίγματος δεν ταιριάζουν."))
            return None
        if len(user) < 4:
            QMessageBox.warning(parent, _msg("Προστασία"), _msg("Ο κωδικός πρέπει να έχει τουλάχιστον 4 χαρακτήρες."))
            return None

    owner = owner_pw.text() if grp_perm.isChecked() else ""
    if grp_perm.isChecked() and owner and owner != owner_pw2.text():
        QMessageBox.warning(parent, _msg("Προστασία"), _msg("Οι κωδικοί δικαιωμάτων δεν ταιριάζουν."))
        return None

    # Αν δεν δόθηκε owner, = user (όπως το Acrobat)
    if grp_perm.isChecked() and not owner:
        owner = user

    if grp_perm.isChecked():
        perms = build_permissions(
            allow_print=cb_print.isChecked(),
            allow_copy=cb_copy.isChecked(),
            allow_modify=cb_modify.isChecked(),
            allow_annotate=cb_annot.isChecked(),
            allow_fill_form=cb_form.isChecked(),
        )
    else:
        perms = PERM_ALL

    return {
        "mode": "encrypt",
        "user_pw": user or owner,  # αν μόνο περιορισμοί, κλειδώνει με τον owner
        "owner_pw": owner or user,
        "permissions": perms,
    }


def ask_open_password(parent, filename: str = "") -> str | None:
    """Παράθυρο «Το PDF είναι κλειδωμένο — βάλε κωδικό» όταν ανοίγει αρχείο."""
    dlg = QDialog(parent)
    dlg.setWindowTitle(_msg("Κλειδωμένο PDF"))
    layout = QVBoxLayout(dlg)
    layout.addWidget(QLabel(_msg("Το αρχείο «{0}» είναι προστατευμένο.\nΒάλε τον κωδικό για να το ανοίξεις:").format(filename)))
    pw = _password_field(_msg("Κωδικός"))
    layout.addWidget(pw)
    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
    )
    buttons.button(QDialogButtonBox.StandardButton.Ok).setText(_msg("Άνοιγμα"))
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(_msg("Άκυρο"))
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    layout.addWidget(buttons)
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return None
    return pw.text() or None
