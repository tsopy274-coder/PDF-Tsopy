# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
ui/activation_dialog.py — Παράθυρο ενεργοποίησης / δωρεάς PDF-Tsopy
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox, QHBoxLayout, QFrame
)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QPixmap

from pdf_tsopy import donation
from pdf_tsopy.licensing import LICENSE_LINE
from pdf_tsopy.utils import resource_path

DONATION_EUR = 15
CONTACT_EMAIL = "tsopy274@gmail.com"


def _paypal_url() -> str:
    return "https://paypal.me/Tsopy/%dEUR" % DONATION_EUR


def _app_version() -> str:
    try:
        from pdf_tsopy import __version__
        v = str(__version__).strip()
        if v:
            return v
    except Exception:
        pass
    return "1.6"


def _get_lang() -> str:
    try:
        from pdf_tsopy.i18n import current_lang
        lang = current_lang()
        if lang in TEXTS:
            return lang
    except Exception:
        pass
    return "el"


TEXTS = {
    "el": {
        "title": "Ενεργοποίηση PDF-Tsopy v{v}",
        "msg": ("Η δοκιμαστική περίοδος των 20 ανοιγμάτων έληξε.\n\n"
                "Μπορείτε να συνεχίσετε χωρίς δωρεά, αλλά οι λειτουργίες "
                "'Επεξεργασία' και 'Μετατροπή' θα είναι απενεργοποιημένες.\n\n"
                "Για να τις ξεκλειδώσετε (για την έκδοση {v}), κάντε μια δωρεά {amount}€:\n"
                "1. Πατήστε το κουμπί PayPal παρακάτω.\n"
                "2. Στην αιτιολογία πληρωμής (note), γράψτε το email σας.\n"
                "3. Θα λάβετε τον κωδικό ενεργοποίησης στο email σας."),
        "paypal": "Δωρεά {amount}€ μέσω PayPal",
        "contact": "<b>Email επικοινωνίας:</b> {email}",
        "have_code": "Έχετε ήδη κωδικό; Εισάγετέ τον εδώ:",
        "continue": "Συνέχεια χωρίς δωρεά",
        "activate": "Ενεργοποίηση",
        "err_title": "Σφάλμα",
        "err_empty": "Παρακαλώ εισάγετε έναν κωδικό.",
        "ok_title": "Επιτυχία",
        "ok": "Το πρόγραμμα ενεργοποιήθηκε με επιτυχία!",
        "bad_title": "Αποτυχία",
        "bad": "Ο κωδικός είναι λάθος. Παρακαλώ δοκιμάστε ξανά.",
    },
    "en": {
        "title": "Activate PDF-Tsopy v{v}",
        "msg": ("The 20-launch trial period has ended.\n\n"
                "You can continue without a donation, but 'Edit' and 'Convert' "
                "will be disabled.\n\n"
                "To unlock them (for version {v}), make a {amount}€ donation:\n"
                "1. Click the PayPal button below.\n"
                "2. In the payment note, write your email.\n"
                "3. You will receive the activation code by email."),
        "paypal": "Donate {amount}€ via PayPal",
        "contact": "<b>Contact email:</b> {email}",
        "have_code": "Already have a code? Enter it here:",
        "continue": "Continue without donating",
        "activate": "Activate",
        "err_title": "Error",
        "err_empty": "Please enter a code.",
        "ok_title": "Success",
        "ok": "The program was activated successfully!",
        "bad_title": "Failed",
        "bad": "The code is wrong. Please try again.",
    },
    "fr": {
        "title": "Activation de PDF-Tsopy v{v}",
        "msg": ("La période d'essai de 20 lancements est terminée.\n\n"
                "Vous pouvez continuer sans don, mais les fonctions "
                "« Édition » et « Conversion » seront désactivées.\n\n"
                "Pour les débloquer (pour la version {v}), faites un don de {amount} € :\n"
                "1. Cliquez sur le bouton PayPal ci-dessous.\n"
                "2. Dans la note du paiement, écrivez votre email.\n"
                "3. Vous recevrez le code d'activation par email."),
        "paypal": "Faire un don de {amount} € (PayPal)",
        "contact": "<b>Email de contact :</b> {email}",
        "have_code": "Vous avez déjà un code ? Saisissez-le ici :",
        "continue": "Continuer sans don",
        "activate": "Activer",
        "err_title": "Erreur",
        "err_empty": "Veuillez saisir un code.",
        "ok_title": "Succès",
        "ok": "Le programme a été activé avec succès !",
        "bad_title": "Échec",
        "bad": "Le code est incorrect. Veuillez réessayer.",
    },
    "de": {
        "title": "PDF-Tsopy v{v} aktivieren",
        "msg": ("Die 20-Starts-Testphase ist abgelaufen.\n\n"
                "Sie können ohne Spende weiterarbeiten, aber 'Bearbeiten' und "
                "'Konvertieren' sind deaktiviert.\n\n"
                "Zum Freischalten (für Version {v}) spenden Sie {amount} €:\n"
                "1. Klicken Sie unten auf die PayPal-Schaltfläche.\n"
                "2. Schreiben Sie in den Verwendungszweck (Note) Ihre E-Mail.\n"
                "3. Sie erhalten den Aktivierungscode per E-Mail."),
        "paypal": "{amount} € spenden (PayPal)",
        "contact": "<b>Kontakt-E-Mail:</b> {email}",
        "have_code": "Sie haben schon einen Code? Hier eingeben:",
        "continue": "Ohne Spende fortfahren",
        "activate": "Aktivieren",
        "err_title": "Fehler",
        "err_empty": "Bitte geben Sie einen Code ein.",
        "ok_title": "Erfolg",
        "ok": "Das Programm wurde erfolgreich aktiviert!",
        "bad_title": "Fehlgeschlagen",
        "bad": "Der Code ist falsch. Bitte versuchen Sie es erneut.",
    },
}


class ActivationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._fmt = {"v": _app_version(), "amount": DONATION_EUR, "email": CONTACT_EMAIL}
        self._t = {k: v.format(**self._fmt) for k, v in TEXTS[_get_lang()].items()}
        t = self._t

        self.setWindowTitle(t["title"])
        self.setMinimumWidth(520)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        logo_path = resource_path("assets/logo/PDF-by-tsopy.png")
        if logo_path.exists():
            logo_lbl = QLabel()
            pix = QPixmap(str(logo_path)).scaled(
                64, 64, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            logo_lbl.setPixmap(pix)
            logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(logo_lbl)

        msg = QLabel(t["msg"])
        msg.setWordWrap(True)
        msg.setStyleSheet("font-size: 13px;")
        layout.addWidget(msg)

        self._btn_paypal = QPushButton(t["paypal"])
        self._btn_paypal.setStyleSheet(
            "background-color: #0070ba; color: white; font-weight: bold; padding: 10px; border-radius: 5px;")
        self._btn_paypal.clicked.connect(self._open_paypal)
        layout.addWidget(self._btn_paypal)

        email_label = QLabel(t["contact"])
        email_label.setTextFormat(Qt.TextFormat.RichText)
        email_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        email_label.setStyleSheet("font-size: 14px; color: #5ef2ff; margin-top: 10px;")
        layout.addWidget(email_label)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #555;")
        layout.addWidget(line)

        layout.addWidget(QLabel(t["have_code"]))

        self._code_input = QLineEdit()
        self._code_input.setPlaceholderText("TSOPY-%s-XXXX-XXXX-XXXX" % LICENSE_LINE)
        self._code_input.setStyleSheet("padding: 8px; font-size: 16px;")
        self._code_input.returnPressed.connect(self._try_activate)
        layout.addWidget(self._code_input)

        btn_layout = QHBoxLayout()
        self._btn_continue = QPushButton(t["continue"])
        self._btn_continue.setStyleSheet("padding: 8px;")
        self._btn_activate = QPushButton(t["activate"])
        self._btn_activate.setStyleSheet(
            "background-color: #6BBF4E; color: white; padding: 8px; font-weight: bold;")
        self._btn_activate.setDefault(True)

        self._btn_continue.clicked.connect(self.reject)
        self._btn_activate.clicked.connect(self._try_activate)

        btn_layout.addWidget(self._btn_continue)
        btn_layout.addStretch()
        btn_layout.addWidget(self._btn_activate)
        layout.addLayout(btn_layout)

    def _open_paypal(self):
        QDesktopServices.openUrl(QUrl(_paypal_url()))

    def _try_activate(self):
        t = self._t
        code = self._code_input.text().strip()
        if not code:
            QMessageBox.warning(self, t["err_title"], t["err_empty"])
            return

        if donation.activate(code):
            QMessageBox.information(self, t["ok_title"], t["ok"])
            self.accept()
        else:
            QMessageBox.critical(self, t["bad_title"], t["bad"])