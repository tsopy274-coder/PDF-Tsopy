# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Ribbon tab "Protection": encrypt (with permissions) and decrypt the open PDF."""

from __future__ import annotations

from pathlib import Path

import pymupdf
from PyQt6.QtWidgets import QFileDialog, QHBoxLayout, QWidget

from pdf_tsopy.i18n import get_language
from pdf_tsopy.operations.protect import decrypt
from pdf_tsopy.operations.protect_perms import encrypt_with_permissions
from pdf_tsopy.ui.dialogs import ask_password, ensure_suffix, show_error, show_info
from pdf_tsopy.ui.encrypt_dialog import ask_encrypt_options
from pdf_tsopy.ui.widgets import RibbonButton, RibbonGroup

_T: dict[str, dict[str, str]] = {
    "group": {"el": "Προστασία", "en": "Protection", "de": "Schutz", "fr": "Protection", "it": "Protezione", "es": "Protección"},
    "encrypt": {"el": "Κρυπτογράφηση", "en": "Encrypt", "de": "Verschlüsseln", "fr": "Chiffrer", "it": "Crittografa", "es": "Cifrar"},
    "decrypt": {"el": "Αποκρυπτογράφηση", "en": "Decrypt", "de": "Entschlüsseln", "fr": "Déchiffrer", "it": "Decritta", "es": "Descifrar"},
    "suffix": {"el": "_κρυπτογραφημένο", "en": "_encrypted", "de": "_verschlüsselt", "fr": "_chiffré", "it": "_crittografato", "es": "_cifrado"},
    "save_title": {
        "el": "Αποθήκευση κρυπτογραφημένου PDF",
        "en": "Save encrypted PDF",
        "de": "Verschlüsseltes PDF speichern",
        "fr": "Enregistrer le PDF chiffré",
        "it": "Salva il PDF crittografato",
        "es": "Guardar el PDF cifrado",
    },
    "saved": {
        "el": "Το κρυπτογραφημένο αρχείο αποθηκεύτηκε:\n{path}",
        "en": "The encrypted file was saved:\n{path}",
        "de": "Die verschlüsselte Datei wurde gespeichert:\n{path}",
        "fr": "Le fichier chiffré a été enregistré :\n{path}",
        "it": "Il file crittografato è stato salvato:\n{path}",
        "es": "Se ha guardado el archivo cifrado:\n{path}",
    },
    "error": {"el": "Σφάλμα", "en": "Error", "de": "Fehler", "fr": "Erreur", "it": "Errore", "es": "Error"},
    "not_encrypted": {
        "el": "Το έγγραφο δεν είναι κρυπτογραφημένο.",
        "en": "This document is not encrypted.",
        "de": "Dieses Dokument ist nicht verschlüsselt.",
        "fr": "Ce document n'est pas chiffré.",
        "it": "Questo documento non è crittografato.",
        "es": "Este documento no está cifrado.",
    },
    "pw_title": {
        "el": "Αποκρυπτογράφηση",
        "en": "Decrypt",
        "de": "Entschlüsseln",
        "fr": "Déchiffrer",
        "it": "Decritta",
        "es": "Descifrar",
    },
    "decrypted": {
        "el": "Η κρυπτογράφηση αφαιρέθηκε.",
        "en": "Encryption was removed.",
        "de": "Die Verschlüsselung wurde entfernt.",
        "fr": "Le chiffrement a été supprimé.",
        "it": "La crittografia è stata rimossa.",
        "es": "Se ha quitado el cifrado.",
    },
    "wrong_pw": {
        "el": "Λάθος κωδικός.",
        "en": "Wrong password.",
        "de": "Falsches Passwort.",
        "fr": "Mot de passe incorrect.",
        "it": "Password errata.",
        "es": "Contraseña incorrecta.",
    },
}

_PERM_NAMES = (
    "PDF_PERM_PRINT",
    "PDF_PERM_MODIFY",
    "PDF_PERM_COPY",
    "PDF_PERM_ANNOTATE",
    "PDF_PERM_FORM",
    "PDF_PERM_ASSEMBLE",
    "PDF_PERM_PRINT_HQ",
)


def _tr(key: str) -> str:
    try:
        lang = (get_language() or "el")[:2]
    except Exception:
        lang = "el"
    entry = _T[key]
    return entry.get(lang) or entry["el"]


class TabProteger(QWidget):
    """Protection tab with Encrypt / Decrypt buttons."""

    def __init__(self, document) -> None:
        super().__init__()
        self.document = document

        self._btn_enc = RibbonButton("🔒", _tr("encrypt"))
        self._btn_dec = RibbonButton("🔓", _tr("decrypt"))
        self._btn_enc.clicked.connect(self._encrypt)
        self._btn_dec.clicked.connect(self._decrypt)

        group = RibbonGroup(_tr("group"))
        group.add(self._btn_enc, self._btn_dec)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 0, 6, 0)
        layout.setSpacing(0)
        layout.addWidget(group)
        layout.addStretch(1)

    def _encrypt(self) -> None:
        doc = self.document
        if not doc.is_open:
            return
        opts = ask_encrypt_options(self)
        if not opts:
            return
        user_pw, owner_pw, allowed = opts

        src = Path(doc.path)
        suggested = str(src.with_name(src.stem + _tr("suffix") + ".pdf"))
        out, _ = QFileDialog.getSaveFileName(self, _tr("save_title"), suggested, "PDF (*.pdf)")
        if not out:
            return
        out = ensure_suffix(out, ".pdf")
        try:
            encrypt_with_permissions(doc.fitz_doc, Path(out), user_pw, owner_pw, allowed)
        except Exception as exc:
            show_error(self, _tr("error"), str(exc))
            return
        show_info(self, _tr("encrypt"), _tr("saved").format(path=out))

    def _is_restricted(self, fitz_doc) -> bool:
        try:
            perms = int(fitz_doc.permissions)
            for name in _PERM_NAMES:
                flag = getattr(pymupdf, name, None)
                if flag is not None and not perms & flag:
                    return True
        except Exception:
            return False
        return False

    def _decrypt(self) -> None:
        doc = self.document
        if not doc.is_open:
            return
        fitz_doc = doc.fitz_doc
        if not (fitz_doc.is_encrypted or self._is_restricted(fitz_doc)):
            show_info(self, _tr("pw_title"), _tr("not_encrypted"))
            return
        pw = ask_password(self, _tr("pw_title"))
        if pw is None:
            return
        doc.checkpoint()
        if decrypt(fitz_doc, pw):
            doc.changed.emit()
            show_info(self, _tr("pw_title"), _tr("decrypted"))
        else:
            show_error(self, _tr("error"), _tr("wrong_pw"))
