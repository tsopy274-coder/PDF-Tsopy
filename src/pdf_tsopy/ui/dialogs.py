# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Κοινοί διάλογοι εισαγωγής/μηνυμάτων (βλ. docs/specs/ui_dialogs.md)."""
from __future__ import annotations

from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit,
                             QMessageBox, QSpinBox, QComboBox, QVBoxLayout)

DIALOG_STYLE = """
QDialog { background: #1F2733; color: #E8EAED; }
QLabel { color: #E8EAED; background: transparent; border: none; }
QLineEdit, QSpinBox, QComboBox {
    background: #2A3342; color: #F0F0F0; border: 1px solid #3A4457;
    border-radius: 4px; padding: 5px 8px; selection-background-color: #3A5A8C; }
QLineEdit:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #6BBF4E; }
QPushButton { background: #2E3747; color: #F0F0F0; border: 1px solid #3A4457;
    border-radius: 5px; padding: 6px 18px; min-width: 72px; }
QPushButton:hover { background: #374257; }
QPushButton:default { border: 1px solid #6BBF4E; }
"""

_T = {
    "el": dict(ok="OK", cancel="Άκυρο", password="Κωδικός:", user_pw="Κωδικός ανοίγματος:",
               owner_pw="Κωδικός δικαιωμάτων (προαιρετικός):", confirm="Επιβεβαίωση:",
               mismatch="Οι κωδικοί δεν ταιριάζουν.", enc_title="Κρυπτογράφηση",
               page="Σελίδα:", wm_title="Υδατογράφημα", wm_label="Κείμενο υδατογραφήματος:",
               fmt_title="Μορφή εικόνας", fmt_label="Μορφή:", need_user="Δώστε κωδικό ανοίγματος."),
    "en": dict(ok="OK", cancel="Cancel", password="Password:", user_pw="Open password:",
               owner_pw="Permissions password (optional):", confirm="Confirm:",
               mismatch="The passwords do not match.", enc_title="Encrypt",
               page="Page:", wm_title="Watermark", wm_label="Watermark text:",
               fmt_title="Image format", fmt_label="Format:", need_user="Enter an open password."),
    "de": dict(ok="OK", cancel="Abbrechen", password="Passwort:", user_pw="Öffnungspasswort:",
               owner_pw="Berechtigungspasswort (optional):", confirm="Bestätigen:",
               mismatch="Die Passwörter stimmen nicht überein.", enc_title="Verschlüsseln",
               page="Seite:", wm_title="Wasserzeichen", wm_label="Wasserzeichentext:",
               fmt_title="Bildformat", fmt_label="Format:", need_user="Öffnungspasswort eingeben."),
    "fr": dict(ok="OK", cancel="Annuler", password="Mot de passe :", user_pw="Mot de passe d'ouverture :",
               owner_pw="Mot de passe des droits (facultatif) :", confirm="Confirmation :",
               mismatch="Les mots de passe ne correspondent pas.", enc_title="Chiffrer",
               page="Page :", wm_title="Filigrane", wm_label="Texte du filigrane :",
               fmt_title="Format d'image", fmt_label="Format :", need_user="Saisissez un mot de passe d'ouverture."),
    "it": dict(ok="OK",
         cancel="Annulla",
         password="Password:",
         user_pw="Password di apertura:",
         owner_pw="Password autorizzazioni (facoltativa):",
         confirm="Conferma:",
         mismatch="Le password non coincidono.",
         enc_title="Crittografa",
         page="Pagina:",
         wm_title="Filigrana",
         wm_label="Testo della filigrana:",
         fmt_title="Formato immagine",
         fmt_label="Formato:",
         need_user="Inserisci una password di apertura."),
    "es": dict(ok="Aceptar",
         cancel="Cancelar",
         password="Contraseña:",
         user_pw="Contraseña de apertura:",
         owner_pw="Contraseña de permisos (opcional):",
         confirm="Confirmar:",
         mismatch="Las contraseñas no coinciden.",
         enc_title="Cifrar",
         page="Página:",
         wm_title="Marca de agua",
         wm_label="Texto de la marca de agua:",
         fmt_title="Formato de imagen",
         fmt_label="Formato:",
         need_user="Escribe una contraseña de apertura."),
}


def _t() -> dict:
    try:
        from pdf_tsopy.i18n import get_language
        lang = (get_language() or "el")[:2]
    except Exception:
        lang = "el"
    return _T.get(lang, _T["el"])


def _make(parent, title: str) -> tuple[QDialog, QVBoxLayout]:
    dlg = QDialog(parent)
    dlg.setWindowTitle(title)
    dlg.setMinimumWidth(360)
    dlg.setStyleSheet(DIALOG_STYLE)
    return dlg, QVBoxLayout(dlg)


def _buttons(dlg: QDialog, lay: QVBoxLayout) -> None:
    t = _t()
    bb = QDialogButtonBox()
    bb.addButton(t["ok"], QDialogButtonBox.ButtonRole.AcceptRole)
    bb.addButton(t["cancel"], QDialogButtonBox.ButtonRole.RejectRole)
    bb.accepted.connect(dlg.accept)
    bb.rejected.connect(dlg.reject)
    lay.addWidget(bb)


def _accepted(dlg: QDialog) -> bool:
    return dlg.exec() == QDialog.DialogCode.Accepted


def _line(password: bool = False) -> QLineEdit:
    e = QLineEdit()
    if password:
        e.setEchoMode(QLineEdit.EchoMode.Password)
    return e


def ask_password(parent, title: str, label: str | None = None) -> str | None:
    dlg, lay = _make(parent, title)
    lay.addWidget(QLabel(label or _t()["password"]))
    edit = _line(True)
    lay.addWidget(edit)
    _buttons(dlg, lay)
    return edit.text() if _accepted(dlg) else None


def ask_encrypt_passwords(parent) -> tuple[str, str] | None:
    t = _t()
    dlg, lay = _make(parent, t["enc_title"])
    form = QFormLayout()
    user, user2, owner = _line(True), _line(True), _line(True)
    form.addRow(t["user_pw"], user)
    form.addRow(t["confirm"], user2)
    form.addRow(t["owner_pw"], owner)
    lay.addLayout(form)
    msg = QLabel("")
    msg.setStyleSheet("color: #E57373; background: transparent;")
    lay.addWidget(msg)
    bb = QDialogButtonBox()
    bb.addButton(t["ok"], QDialogButtonBox.ButtonRole.AcceptRole)
    bb.addButton(t["cancel"], QDialogButtonBox.ButtonRole.RejectRole)

    def _check():
        if not user.text():
            msg.setText(t["need_user"])
        elif user.text() != user2.text():
            msg.setText(t["mismatch"])
        else:
            dlg.accept()
    bb.accepted.connect(_check)
    bb.rejected.connect(dlg.reject)
    lay.addWidget(bb)
    return (user.text(), owner.text()) if _accepted(dlg) else None


def ask_page_index(parent, max_page: int, label: str | None = None) -> int | None:
    t = _t()
    dlg, lay = _make(parent, t["page"].rstrip(": "))
    lay.addWidget(QLabel(label or t["page"]))
    spin = QSpinBox()
    spin.setRange(1, max(1, max_page))
    lay.addWidget(spin)
    _buttons(dlg, lay)
    return spin.value() - 1 if _accepted(dlg) else None


def ask_text_input(parent, title: str, label: str) -> str | None:
    dlg, lay = _make(parent, title)
    lay.addWidget(QLabel(label))
    edit = _line()
    lay.addWidget(edit)
    _buttons(dlg, lay)
    return edit.text() if _accepted(dlg) else None


def ask_watermark_text(parent) -> str | None:
    t = _t()
    text = ask_text_input(parent, t["wm_title"], t["wm_label"])
    text = (text or "").strip()
    return text or None


def ask_image_format(parent) -> str | None:
    t = _t()
    dlg, lay = _make(parent, t["fmt_title"])
    lay.addWidget(QLabel(t["fmt_label"]))
    combo = QComboBox()
    for code, name in (("png", "PNG"), ("jpg", "JPEG"), ("tiff", "TIFF")):
        combo.addItem(name, code)
    lay.addWidget(combo)
    _buttons(dlg, lay)
    return combo.currentData() if _accepted(dlg) else None


def show_info(parent, title: str, message: str) -> None:
    QMessageBox.information(parent, title, message)


def show_error(parent, title: str, message: str) -> None:
    QMessageBox.critical(parent, title, message)


def ensure_suffix(path: str, suffix: str) -> str:
    if not path:
        return path
    return path if path.lower().endswith(suffix.lower()) else path + suffix
