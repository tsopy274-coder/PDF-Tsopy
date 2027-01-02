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


def _buy_url(lang: str) -> str:
    """Η ενότητα αγοράς στο site: εκεί είναι η πληρωμή και η φόρμα για τον κωδικό."""
    return "https://pdf-tsopy.gr/" + ("" if lang == "el" else lang + "/") + "#buy"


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
                "Μπορείτε να συνεχίσετε δωρεάν, αλλά οι λειτουργίες "
                "'Επεξεργασία' και 'Μετατροπή' θα είναι απενεργοποιημένες.\n\n"
                "Για να τις ξεκλειδώσετε, σε αυτή και σε όλες τις επόμενες εκδόσεις ({amount}€, μία φορά):\n"
                "1. Πατήστε το κουμπί παρακάτω και πληρώστε στη σελίδα μας, με PayPal ή κάρτα.\n"
                "2. Συμπληρώστε τη φόρμα της σελίδας με το email σας και τον αριθμό συναλλαγής (Transaction ID).\n"
                "3. Θα λάβετε τον κωδικό ενεργοποίησης στο email σας."),
        "paypal": "Αγορά άδειας – {amount}€",
        "contact": "<b>Email επικοινωνίας:</b> {email}",
        "have_code": "Έχετε ήδη κωδικό; Εισάγετέ τον εδώ:",
        "continue": "Συνέχεια δωρεάν",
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
                "You can continue for free, but 'Edit' and 'Convert' "
                "will be disabled.\n\n"
                "To unlock them, in this and all future versions ({amount}€, one time):\n"
                "1. Click the button below and pay on our page, by PayPal or card.\n"
                "2. Fill in the form on the page with your email and the Transaction ID.\n"
                "3. You will receive the activation code by email."),
        "paypal": "Buy license – {amount}€",
        "contact": "<b>Contact email:</b> {email}",
        "have_code": "Already have a code? Enter it here:",
        "continue": "Continue for free",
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
                "Vous pouvez continuer gratuitement, mais les fonctions "
                "« Édition » et « Conversion » seront désactivées.\n\n"
                "Pour les débloquer, dans cette version et toutes les suivantes ({amount} €, une seule fois) :\n"
                "1. Cliquez sur le bouton ci-dessous et payez sur notre page, par PayPal ou carte.\n"
                "2. Remplissez le formulaire de la page avec votre email et le Transaction ID.\n"
                "3. Vous recevrez le code d'activation par email."),
        "paypal": "Acheter la licence – {amount} €",
        "contact": "<b>Email de contact :</b> {email}",
        "have_code": "Vous avez déjà un code ? Saisissez-le ici :",
        "continue": "Continuer gratuitement",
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
                "Sie können kostenlos weiterarbeiten, aber 'Bearbeiten' und "
                "'Konvertieren' sind deaktiviert.\n\n"
                "Zum Freischalten, für diese und alle zukünftigen Versionen ({amount} €, einmalig):\n"
                "1. Klicken Sie unten auf die Schaltfläche und zahlen Sie auf unserer Seite, mit PayPal oder Karte.\n"
                "2. Füllen Sie das Formular der Seite mit Ihrer E-Mail und der Transaction ID aus.\n"
                "3. Sie erhalten den Aktivierungscode per E-Mail."),
        "paypal": "Lizenz kaufen – {amount} €",
        "contact": "<b>Kontakt-E-Mail:</b> {email}",
        "have_code": "Sie haben schon einen Code? Hier eingeben:",
        "continue": "Kostenlos fortfahren",
        "activate": "Aktivieren",
        "err_title": "Fehler",
        "err_empty": "Bitte geben Sie einen Code ein.",
        "ok_title": "Erfolg",
        "ok": "Das Programm wurde erfolgreich aktiviert!",
        "bad_title": "Fehlgeschlagen",
        "bad": "Der Code ist falsch. Bitte versuchen Sie es erneut.",
    },
    "it": {
        'title': "Attivazione di PDF-Tsopy v{v}",
        'msg': "Il periodo di prova di 20 avvii è terminato.\n\nPuoi continuare gratis, ma «Modifica» e «Converti» saranno disattivati.\n\nPer sbloccarli, in questa e in tutte le versioni future ({amount}€, una sola volta):\n1. Fai clic sul pulsante qui sotto e paga sulla nostra pagina, con PayPal o carta.\n2. Compila il modulo sulla pagina con la tua email e il Transaction ID.\n3. Riceverai il codice di attivazione per email.",
        'paypal': "Acquista la licenza – {amount}€",
        'contact': "<b>Email di contatto:</b> {email}",
        'have_code': "Hai già un codice? Inseriscilo qui:",
        'continue': "Continua gratis",
        'activate': "Attiva",
        'err_title': "Errore",
        'err_empty': "Inserisci un codice.",
        'ok_title': "Operazione riuscita",
        'ok': "Il programma è stato attivato!",
        'bad_title': "Non riuscito",
        'bad': "Il codice non è corretto. Riprova.",
    },
    "es": {
        'title': "Activación de PDF-Tsopy v{v}",
        'msg': "El periodo de prueba de 20 inicios ha terminado.\n\nPuedes seguir gratis, pero «Editar» y «Convertir» quedarán desactivados.\n\nPara desbloquearlos, en esta y en todas las versiones futuras ({amount}€, un solo pago):\n1. Haz clic en el botón de abajo y paga en nuestra página, con PayPal o tarjeta.\n2. Rellena el formulario de la página con tu correo y el Transaction ID.\n3. Recibirás el código de activación por correo electrónico.",
        'paypal': "Comprar licencia – {amount}€",
        'contact': "<b>Correo de contacto:</b> {email}",
        'have_code': "¿Ya tienes un código? Escríbelo aquí:",
        'continue': "Continuar gratis",
        'activate': "Activar",
        'err_title': "Error",
        'err_empty': "Escribe un código.",
        'ok_title': "Correcto",
        'ok': "¡El programa se ha activado correctamente!",
        'bad_title': "No se ha podido activar",
        'bad': "El código no es correcto. Inténtalo de nuevo.",
    },
}


class ActivationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._fmt = {"v": _app_version(), "amount": DONATION_EUR, "email": CONTACT_EMAIL}
        self._t = {k: v.format(**self._fmt) for k, v in TEXTS[_get_lang()].items()}
        t = self._t

        self.setWindowTitle(t["title"])
        self.setMinimumWidth(600)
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
        msg.setFixedWidth(576)
        msg.ensurePolished()
        msg.setMinimumHeight(msg.heightForWidth(576) + 4)   # να μην κόβεται το κείμενο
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
        QDesktopServices.openUrl(QUrl(_buy_url(_get_lang())))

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