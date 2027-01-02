# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
ui/send_sign_dialog.py — Αποστολή εγγράφου για υπογραφή.

Προετοιμάζει ένα αντίγραφο (με πεδίο υπογραφής αν λείπει) και ανοίγει νέο email
με το PDF συνημμένο. Το email ΔΕΝ στέλνεται αυτόματα — το στέλνεις εσύ.
"""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QCheckBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPlainTextEdit, QPushButton, QVBoxLayout,
)

from pdf_tsopy.operations import form_builder as F
from pdf_tsopy.ui.forms_dialog import forms_lang

_T = {
    "el": {
        "title": "Αποστολή για υπογραφή",
        "to": "Email παραλήπτη",
        "subject": "Θέμα",
        "subject_def": "Έγγραφο προς υπογραφή: {0}",
        "body": "Μήνυμα",
        "body_def": ("Γεια σας,\n\nσας στέλνω το συνημμένο έγγραφο για υπογραφή.\n"
                     "Παρακαλώ υπογράψτε το και στείλτε το μου πίσω.\n\nΕυχαριστώ"),
        "add_sig": "Πρόσθεσε πεδίο υπογραφής στην τελευταία σελίδα",
        "has_sig": "Το έγγραφο έχει ήδη πεδίο υπογραφής.",
        "sig_label": "Υπογραφή:",
        "go": "Προετοιμασία και άνοιγμα email",
        "cancel": "Ακύρωση",
        "file": "Θα σταλεί το αρχείο: {0}",
        "err": "Σφάλμα",
        "ok_outlook": "Άνοιξε νέο μήνυμα στο Outlook με το PDF συνημμένο.\nΕλέγξτε το και πατήστε Αποστολή.",
        "ok_mailto": ("Άνοιξε το προγράμμα email σας με το μήνυμα έτοιμο.\n"
                      "Το PDF δεν μπορεί να μπει αυτόματα συνημμένο — έχει επιλεγεί στον Explorer:\n{0}\n"
                      "Σύρτο μέσα στο μήνυμα και πατήστε Αποστολή."),
        "invalid": "Γράψε μια έγκυρη διεύθυνση email.",
    },
    "en": {
        "title": "Send for signature",
        "to": "Recipient email",
        "subject": "Subject",
        "subject_def": "Document for signature: {0}",
        "body": "Message",
        "body_def": ("Hello,\n\nI am sending you the attached document for signature.\n"
                     "Please sign it and send it back to me.\n\nThank you"),
        "add_sig": "Add a signature field on the last page",
        "has_sig": "The document already has a signature field.",
        "sig_label": "Signature:",
        "go": "Prepare and open email",
        "cancel": "Cancel",
        "file": "File to be sent: {0}",
        "err": "Error",
        "ok_outlook": "A new message opened in Outlook with the PDF attached.\nReview it and press Send.",
        "ok_mailto": ("Your email program opened with the message ready.\n"
                      "The PDF cannot be attached automatically — it is selected in Explorer:\n{0}\n"
                      "Drag it into the message and press Send."),
        "invalid": "Enter a valid email address.",
    },
    "fr": {
        "title": "Envoyer pour signature",
        "to": "Email du destinataire",
        "subject": "Objet",
        "subject_def": "Document à signer : {0}",
        "body": "Message",
        "body_def": ("Bonjour,\n\nje vous envoie le document ci-joint pour signature.\n"
                     "Merci de le signer et de me le renvoyer.\n\nCordialement"),
        "add_sig": "Ajouter un champ de signature à la dernière page",
        "has_sig": "Le document contient déjà un champ de signature.",
        "sig_label": "Signature :",
        "go": "Préparer et ouvrir l'email",
        "cancel": "Annuler",
        "file": "Fichier à envoyer : {0}",
        "err": "Erreur",
        "ok_outlook": "Un nouveau message s'est ouvert dans Outlook avec le PDF en pièce jointe.\nVérifiez-le et cliquez sur Envoyer.",
        "ok_mailto": ("Votre logiciel de messagerie s'est ouvert avec le message prêt.\n"
                      "Le PDF ne peut pas être joint automatiquement — il est sélectionné dans l'Explorateur :\n{0}\n"
                      "Glissez-le dans le message et cliquez sur Envoyer."),
        "invalid": "Saisissez une adresse email valide.",
    },
    "de": {
        "title": "Zur Unterschrift senden",
        "to": "E-Mail des Empfängers",
        "subject": "Betreff",
        "subject_def": "Dokument zur Unterschrift: {0}",
        "body": "Nachricht",
        "body_def": ("Guten Tag,\n\nich sende Ihnen das angehängte Dokument zur Unterschrift.\n"
                     "Bitte unterschreiben Sie es und senden Sie es mir zurück.\n\nVielen Dank"),
        "add_sig": "Signaturfeld auf der letzten Seite hinzufügen",
        "has_sig": "Das Dokument enthält bereits ein Signaturfeld.",
        "sig_label": "Unterschrift:",
        "go": "Vorbereiten und E-Mail öffnen",
        "cancel": "Abbrechen",
        "file": "Zu sendende Datei: {0}",
        "err": "Fehler",
        "ok_outlook": "In Outlook wurde eine neue Nachricht mit angehängtem PDF geöffnet.\nPrüfen Sie sie und klicken Sie auf Senden.",
        "ok_mailto": ("Ihr E-Mail-Programm wurde mit der vorbereiteten Nachricht geöffnet.\n"
                      "Das PDF kann nicht automatisch angehängt werden — es ist im Explorer markiert:\n{0}\n"
                      "Ziehen Sie es in die Nachricht und klicken Sie auf Senden."),
        "invalid": "Geben Sie eine gültige E-Mail-Adresse ein.",
    },
    "it": {
        'title': "Invia per la firma",
        'to': "Email del destinatario",
        'subject': "Oggetto",
        'subject_def': "Documento da firmare: {0}",
        'body': "Messaggio",
        'body_def': "Buongiorno,\n\nLe invio in allegato il documento da firmare.\nLa prego di firmarlo e di rinviarmelo.\n\nGrazie",
        'add_sig': "Aggiungi un campo firma nell’ultima pagina",
        'has_sig': "Il documento ha già un campo firma.",
        'sig_label': "Firma:",
        'go': "Prepara e apri l’email",
        'cancel': "Annulla",
        'file': "File da inviare: {0}",
        'err': "Errore",
        'ok_outlook': "Si è aperto un nuovo messaggio in Outlook con il PDF allegato.\nControllalo e premi Invia.",
        'ok_mailto': "Il programma di posta si è aperto con il messaggio pronto.\nIl PDF non può essere allegato automaticamente — è selezionato in Esplora file:\n{0}\nTrascinalo nel messaggio e premi Invia.",
        'invalid': "Inserisci un indirizzo email valido.",
    },
    "es": {
        'title': "Enviar para firmar",
        'to': "Correo del destinatario",
        'subject': "Asunto",
        'subject_def': "Documento para firmar: {0}",
        'body': "Mensaje",
        'body_def': "Hola:\n\nTe envío adjunto el documento para firmar.\nPor favor, fírmalo y devuélvemelo.\n\nGracias",
        'add_sig': "Añadir un campo de firma en la última página",
        'has_sig': "El documento ya tiene un campo de firma.",
        'sig_label': "Firma:",
        'go': "Preparar y abrir el correo",
        'cancel': "Cancelar",
        'file': "Archivo que se enviará: {0}",
        'err': "Error",
        'ok_outlook': "Se ha abierto un mensaje nuevo en Outlook con el PDF adjunto.\nRevísalo y pulsa Enviar.",
        'ok_mailto': "Tu programa de correo se ha abierto con el mensaje preparado.\nEl PDF no se puede adjuntar automáticamente — está seleccionado en el Explorador:\n{0}\nArrástralo al mensaje y pulsa Enviar.",
        'invalid': "Escribe una dirección de correo válida.",
    },
}


def _t(key: str) -> str:
    return _T[forms_lang()].get(key) or _T["en"][key]


class SendForSignatureDialog(QDialog):
    def __init__(self, parent, pdf_bytes: bytes, source_path=None):
        super().__init__(parent)
        self._bytes = pdf_bytes
        self._src = Path(source_path) if source_path else None
        self._stem = self._src.stem if self._src else "document"
        self.out_path: str | None = None
        self.setWindowTitle(_t("title"))
        self.resize(520, 480)

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(_t("to")))
        self.ed_to = QLineEdit()
        lay.addWidget(self.ed_to)
        lay.addWidget(QLabel(_t("subject")))
        self.ed_subject = QLineEdit(_t("subject_def").format(self._stem))
        lay.addWidget(self.ed_subject)
        lay.addWidget(QLabel(_t("body")))
        self.ed_body = QPlainTextEdit(_t("body_def"))
        lay.addWidget(self.ed_body, 1)

        self._has_sig = F.has_signature_field(pdf_bytes)
        self.chk_sig = QCheckBox(_t("add_sig") if not self._has_sig else _t("has_sig"))
        self.chk_sig.setChecked(not self._has_sig)
        self.chk_sig.setEnabled(not self._has_sig)
        lay.addWidget(self.chk_sig)

        self.lbl_file = QLabel(_t("file").format(self._out_name()))
        self.lbl_file.setWordWrap(True)
        self.lbl_file.setStyleSheet("color:#666;")
        lay.addWidget(self.lbl_file)

        row = QHBoxLayout()
        row.addStretch()
        btn_cancel = QPushButton(_t("cancel"))
        btn_cancel.clicked.connect(self.reject)
        self.btn_go = QPushButton(_t("go"))
        self.btn_go.setStyleSheet("background:#2E7D32; color:white; font-weight:bold; padding:8px;")
        self.btn_go.clicked.connect(self._go)
        row.addWidget(btn_cancel)
        row.addWidget(self.btn_go)
        lay.addLayout(row)

    def _out_name(self) -> str:
        suffix = {"el": "προς_υπογραφή", "en": "to_sign", "fr": "a_signer", "de": "zur_unterschrift", "it": "da_firmare", "es": "para_firmar"}[forms_lang()]
        return f"{self._stem}_{suffix}.pdf"

    def _out_dir(self) -> Path:
        if self._src and self._src.parent.exists():
            try:
                test = self._src.parent / ".pdf_tsopy_write_test"
                test.write_text("x")
                test.unlink()
                return self._src.parent
            except OSError:
                pass
        import tempfile
        return Path(tempfile.gettempdir())

    def _go(self):
        to = self.ed_to.text().strip()
        if "@" not in to or "." not in to.split("@")[-1]:
            QMessageBox.warning(self, _t("title"), _t("invalid"))
            return
        try:
            data = self._bytes
            if self.chk_sig.isChecked() and self.chk_sig.isEnabled():
                spec = F.signature_spec_for_last_page(data, _t("sig_label"))
                data = F.apply_fields(data, [spec])
            out = self._out_dir() / self._out_name()
            out.write_bytes(data)
            self.out_path = str(out)

            subject = self.ed_subject.text().strip()
            body = self.ed_body.toPlainText()
            if F.try_outlook(to, subject, body, self.out_path):
                QMessageBox.information(self, _t("title"), _t("ok_outlook"))
            else:
                QDesktopServices.openUrl(QUrl(F.build_mailto(to, subject, body)))
                F.reveal_in_explorer(self.out_path)
                QMessageBox.information(self, _t("title"), _t("ok_mailto").format(self.out_path))
        except Exception as e:
            QMessageBox.critical(self, _t("err"), str(e))
            return
        self.accept()
