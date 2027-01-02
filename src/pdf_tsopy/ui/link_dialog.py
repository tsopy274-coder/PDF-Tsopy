# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Διάλογος «Σύνδεσμος»: διεύθυνση ιστοσελίδας, email ή σελίδα του ίδιου εγγράφου."""
from __future__ import annotations

import re

from PyQt6.QtWidgets import (QButtonGroup, QCheckBox, QDialog, QDialogButtonBox, QLabel, QLineEdit,
                             QRadioButton, QSpinBox, QVBoxLayout)

_EMAIL = re.compile(r"^[^@\s,;:<>()\[\]\\\"]+@[^@\s,;:<>()\[\]\\\"]+\.[^@\s,;:<>()\[\]\\\"]{2,}$")
_WEB_PREFIXES = ("http://", "https://", "mailto:")

_T = {
    "el": dict(title="Σύνδεσμος", web="Ιστοσελίδα", mail="Email", page="Σελίδα του εγγράφου",
               web_ph="https://example.com", mail_ph="όνομα@example.com", page_lbl="Σελίδα (1–{n}):",
               show="Εμφάνιση του συνδέσμου ως κειμένου στη σελίδα", ok="OK", cancel="Άκυρο",
               bad_web="Γράψε μια διεύθυνση ιστοσελίδας.", bad_mail="Η διεύθυνση email δεν είναι έγκυρη.",
               page_text="→ σελίδα {n}"),
    "en": dict(title="Link", web="Web address", mail="E-mail", page="Page of this document",
               web_ph="https://example.com", mail_ph="name@example.com", page_lbl="Page (1–{n}):",
               show="Also show the link as text on the page", ok="OK", cancel="Cancel",
               bad_web="Enter a web address.", bad_mail="The e-mail address is not valid.",
               page_text="→ page {n}"),
    "de": dict(title="Link", web="Webadresse", mail="E-Mail", page="Seite dieses Dokuments",
               web_ph="https://example.com", mail_ph="name@example.com", page_lbl="Seite (1–{n}):",
               show="Link zusätzlich als Text auf der Seite anzeigen", ok="OK", cancel="Abbrechen",
               bad_web="Geben Sie eine Webadresse ein.", bad_mail="Die E-Mail-Adresse ist ungültig.",
               page_text="→ Seite {n}"),
    "fr": dict(title="Lien", web="Adresse web", mail="E-mail", page="Page de ce document",
               web_ph="https://example.com", mail_ph="nom@example.com", page_lbl="Page (1–{n}) :",
               show="Afficher aussi le lien sous forme de texte sur la page", ok="OK", cancel="Annuler",
               bad_web="Saisissez une adresse web.", bad_mail="L’adresse e-mail n’est pas valide.",
               page_text="→ page {n}"),
    "it": dict(title="Link",
         web="Indirizzo web",
         mail="E-mail",
         page="Pagina di questo documento",
         web_ph="https://example.com",
         mail_ph="nome@example.com",
         page_lbl="Pagina (1–{n}):",
         show="Mostra anche il link come testo nella pagina",
         ok="OK",
         cancel="Annulla",
         bad_web="Inserisci un indirizzo web.",
         bad_mail="L’indirizzo e-mail non è valido.",
         page_text="→ pagina {n}"),
    "es": dict(title="Enlace",
         web="Dirección web",
         mail="Correo electrónico",
         page="Página de este documento",
         web_ph="https://example.com",
         mail_ph="nombre@example.com",
         page_lbl="Página (1–{n}):",
         show="Mostrar también el enlace como texto en la página",
         ok="Aceptar",
         cancel="Cancelar",
         bad_web="Escribe una dirección web.",
         bad_mail="La dirección de correo no es válida.",
         page_text="→ página {n}"),
}

_STYLE = """
QDialog { background: #1F2733; }
QLabel, QCheckBox, QRadioButton { color: #E8EAED; background: transparent; border: none; }
QLineEdit, QSpinBox { background: #2A3342; color: #F0F0F0; border: 1px solid #3A4457; border-radius: 4px; padding: 4px 6px; }
QCheckBox::indicator, QRadioButton::indicator { width: 16px; height: 16px; border: 1px solid #6B7385; background: #2A3342; }
QCheckBox::indicator { border-radius: 3px; }
QRadioButton::indicator { border-radius: 8px; }
QCheckBox::indicator:checked, QRadioButton::indicator:checked { background: #6BBF4E; border: 1px solid #6BBF4E; }
QPushButton { background: #2E3747; color: #F0F0F0; border: 1px solid #3A4457; border-radius: 5px; padding: 6px 16px; }
QPushButton:hover { background: #374257; }
"""


def texts(lang: str | None = None) -> dict:
    if lang is None:
        try:
            from pdf_tsopy.i18n import get_language
            lang = get_language()
        except Exception:
            lang = "el"
    return _T.get((lang or "el")[:2], _T["el"])


def is_valid_email(addr: str) -> bool:
    return bool(_EMAIL.match((addr or "").strip()))


def normalize_web(url: str) -> str:
    url = (url or "").strip()
    if url and not url.lower().startswith(_WEB_PREFIXES):
        url = "https://" + url
    return url


def link_item_data(res: dict, fontsize: float = 11, color=(0.0, 0.2, 0.8), lang: str | None = None) -> dict:
    """Δεδομένα πλωτού στοιχείου από το αποτέλεσμα του διαλόγου.

    Το ``text`` είναι αυτό που εμφανίζεται στη σελίδα (αν ζητηθεί)· το ``link_kind`` λέει πώς θα γραφτεί ο σύνδεσμος.
    """
    kind = res["kind"]
    data = {"type": "text", "fontsize": fontsize, "color": color, "purpose": "link",
            "show_text": bool(res.get("show_text")), "link_kind": kind}
    if kind == "page":
        n = int(res["target"])
        data["text"] = texts(lang)["page_text"].format(n=n)
        data["link_page"] = n - 1
    elif kind == "mail":
        addr = str(res["target"]).strip()
        data["text"] = addr
        data["link_uri"] = "mailto:" + addr
    else:
        url = normalize_web(str(res["target"]))
        data["text"] = url
        data["link_uri"] = url
    return data


class LinkDialog(QDialog):
    def __init__(self, parent=None, page_count: int = 1, current_page: int = 0, lang: str | None = None) -> None:
        super().__init__(parent)
        self._t = t = texts(lang)
        self._n = max(1, int(page_count))
        self.setWindowTitle(t["title"])
        self.setStyleSheet(_STYLE)
        self.setMinimumWidth(420)
        lay = QVBoxLayout(self)

        self._r_web = QRadioButton(t["web"])
        self._r_mail = QRadioButton(t["mail"])
        self._r_page = QRadioButton(t["page"])
        grp = QButtonGroup(self)
        for r in (self._r_web, self._r_mail, self._r_page):
            grp.addButton(r)
            lay.addWidget(r)
        self._r_web.setChecked(True)

        self._edit = QLineEdit()
        lay.addWidget(self._edit)
        self._lbl_page = QLabel(t["page_lbl"].format(n=self._n))
        self._spin = QSpinBox()
        self._spin.setRange(1, self._n)
        self._spin.setValue(min(self._n, max(1, int(current_page) + 1)))
        lay.addWidget(self._lbl_page)
        lay.addWidget(self._spin)

        self._show = QCheckBox(t["show"])
        self._show.setChecked(True)
        lay.addWidget(self._show)
        self._err = QLabel("")
        self._err.setStyleSheet("color: #FF8A80; background: transparent;")
        lay.addWidget(self._err)

        bb = QDialogButtonBox()
        bb.addButton(t["ok"], QDialogButtonBox.ButtonRole.AcceptRole)
        bb.addButton(t["cancel"], QDialogButtonBox.ButtonRole.RejectRole)
        bb.accepted.connect(self._accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

        for r in (self._r_web, self._r_mail, self._r_page):
            r.toggled.connect(self._refresh)
        self._refresh()

    def _kind(self) -> str:
        return "page" if self._r_page.isChecked() else "mail" if self._r_mail.isChecked() else "web"

    def _refresh(self, *_a) -> None:
        k = self._kind()
        self._edit.setVisible(k != "page")
        self._lbl_page.setVisible(k == "page")
        self._spin.setVisible(k == "page")
        self._edit.setPlaceholderText(self._t["mail_ph"] if k == "mail" else self._t["web_ph"])
        self._err.setText("")

    def _accept(self) -> None:
        k = self._kind()
        text = self._edit.text().strip()
        if k == "mail" and not is_valid_email(text):
            self._err.setText(self._t["bad_mail"])
            return
        if k == "web" and text.lower() in ("", "http://", "https://"):
            self._err.setText(self._t["bad_web"])
            return
        self._err.setText("")
        self.accept()

    def result_data(self) -> dict:
        k = self._kind()
        target = self._spin.value() if k == "page" else self._edit.text().strip()
        return {"kind": k, "target": target, "show_text": self._show.isChecked()}


def ask_link(parent, page_count: int = 1, current_page: int = 0) -> dict | None:
    dlg = LinkDialog(parent, page_count, current_page)
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return None
    return dlg.result_data()
