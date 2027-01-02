# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Διάλογος ενημερώσεων (βλ. docs/specs/ui_update_dialog.md)."""
from __future__ import annotations

import sys

from pathlib import Path

from PyQt6.QtCore import QThread, QUrl, Qt, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QPixmap
from PyQt6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton,
                             QVBoxLayout)

_T = {
    "el": dict(wtitle="Σχετικά με το PDF-Tsopy", tagline="Επεξεργαστής PDF για υπολογιστή — Copyright © 2026 By Tsopy — Άδεια GPLv3", latest_v="v{v} — η πιο πρόσφατη έκδοση.", privacy="Σύνδεση στο api.github.com (GitHub) για την έκδοση και τα στατιστικά. Δεν αποστέλλονται έγγραφα ή προσωπικά δεδομένα.", dl_head="Λήψεις", dl_this="Αυτή η έκδοση (v{v}):", dl_total="Σύνολο όλων των εκδόσεων:", title="Ενημερώσεις", current="Τρέχουσα έκδοση: {v}", checking="Έλεγχος για ενημέρωση…",
               latest="Έχεις την τελευταία έκδοση.", new="Διαθέσιμη νέα έκδοση: {v}",
               error="Ο έλεγχος απέτυχε: {e}", blocked="Το δίκτυο είναι απενεργοποιημένο στις ρυθμίσεις.",
               install="Λήψη", page="Άνοιγμα σελίδας", recheck="Νέος έλεγχος", close="Κλείσιμο",
               downloading="Λήψη…", dl_error="Η λήψη απέτυχε: {e}", stats="Λήψεις: {c} (έκδοση), {t} (σύνολο)",
               pkg="Η ενημέρωση γίνεται από τον διαχειριστή πακέτων:\n{cmd}",
               flatpak="Η ενημέρωση γίνεται μέσω Flatpak (flatpak update)."),
    "en": dict(wtitle="About PDF-Tsopy", tagline="Desktop PDF editor — Copyright © 2026 By Tsopy — GPLv3 licence", latest_v="v{v} — this is the latest version.", privacy="Connects to api.github.com (GitHub) for the version and statistics. No documents or personal data are sent.", dl_head="Downloads", dl_this="This version (v{v}):", dl_total="All versions in total:", title="Updates", current="Current version: {v}", checking="Checking for updates…",
               latest="You have the latest version.", new="New version available: {v}",
               error="The check failed: {e}", blocked="Network access is disabled in settings.",
               install="Download", page="Open page", recheck="Check again", close="Close",
               downloading="Downloading…", dl_error="Download failed: {e}", stats="Downloads: {c} (this version), {t} (total)",
               pkg="Updates are handled by your package manager:\n{cmd}",
               flatpak="Updates are handled by Flatpak (flatpak update)."),
    "de": dict(wtitle="Über PDF-Tsopy", tagline="Desktop-PDF-Editor — Copyright © 2026 By Tsopy — GPLv3-Lizenz", latest_v="v{v} — dies ist die neueste Version.", privacy="Verbindung zu api.github.com (GitHub) für Version und Statistik. Es werden keine Dokumente oder persönlichen Daten gesendet.", dl_head="Downloads", dl_this="Diese Version (v{v}):", dl_total="Alle Versionen insgesamt:", title="Updates", current="Aktuelle Version: {v}", checking="Suche nach Updates…",
               latest="Sie haben die neueste Version.", new="Neue Version verfügbar: {v}",
               error="Die Prüfung ist fehlgeschlagen: {e}", blocked="Der Netzwerkzugriff ist in den Einstellungen deaktiviert.",
               install="Herunterladen", page="Seite öffnen", recheck="Erneut prüfen", close="Schließen",
               downloading="Wird heruntergeladen…", dl_error="Download fehlgeschlagen: {e}", stats="Downloads: {c} (diese Version), {t} (gesamt)",
               pkg="Updates erfolgen über Ihren Paketmanager:\n{cmd}",
               flatpak="Updates erfolgen über Flatpak (flatpak update)."),
    "fr": dict(wtitle="À propos de PDF-Tsopy", tagline="Éditeur PDF de bureau — Copyright © 2026 By Tsopy — Licence GPLv3", latest_v="v{v} — c'est la dernière version.", privacy="Connexion à api.github.com (GitHub) pour la version et les statistiques. Aucun document ni donnée personnelle n'est envoyé.", dl_head="Téléchargements", dl_this="Cette version (v{v}) :", dl_total="Total de toutes les versions :", title="Mises à jour", current="Version actuelle : {v}", checking="Recherche de mise à jour…",
               latest="Vous avez la dernière version.", new="Nouvelle version disponible : {v}",
               error="La vérification a échoué : {e}", blocked="L'accès réseau est désactivé dans les paramètres.",
               install="Télécharger", page="Ouvrir la page", recheck="Revérifier", close="Fermer",
               downloading="Téléchargement…", dl_error="Échec du téléchargement : {e}", stats="Téléchargements : {c} (cette version), {t} (total)",
               pkg="La mise à jour passe par votre gestionnaire de paquets :\n{cmd}",
               flatpak="La mise à jour passe par Flatpak (flatpak update)."),
    "it": dict(wtitle="Informazioni su PDF-Tsopy",
         tagline="Editor PDF per desktop — Copyright © 2026 By Tsopy — Licenza GPLv3",
         latest_v="v{v} — è la versione più recente.",
         privacy="Si collega ad api.github.com (GitHub) per la versione e le statistiche. Non vengono inviati documenti né dati personali.",
         dl_head="Download",
         dl_this="Questa versione (v{v}):",
         dl_total="Totale di tutte le versioni:",
         title="Aggiornamenti",
         current="Versione attuale: {v}",
         checking="Controllo aggiornamenti…",
         latest="Hai la versione più recente.",
         new="Nuova versione disponibile: {v}",
         error="Il controllo non è riuscito: {e}",
         blocked="L’accesso alla rete è disattivato nelle impostazioni.",
         install="Scarica",
         page="Apri pagina",
         recheck="Controlla di nuovo",
         close="Chiudi",
         downloading="Download in corso…",
         dl_error="Download non riuscito: {e}",
         stats="Download: {c} (questa versione), {t} (totale)",
         pkg="Gli aggiornamenti sono gestiti dal gestore di pacchetti:\n{cmd}",
         flatpak="Gli aggiornamenti sono gestiti da Flatpak (flatpak update)."),
    "es": dict(wtitle="Acerca de PDF-Tsopy",
         tagline="Editor de PDF de escritorio — Copyright © 2026 By Tsopy — Licencia GPLv3",
         latest_v="v{v} — es la última versión.",
         privacy="Se conecta a api.github.com (GitHub) para la versión y las estadísticas. No se envían documentos ni datos personales.",
         dl_head="Descargas",
         dl_this="Esta versión (v{v}):",
         dl_total="Total de todas las versiones:",
         title="Actualizaciones",
         current="Versión actual: {v}",
         checking="Buscando actualizaciones…",
         latest="Tienes la última versión.",
         new="Nueva versión disponible: {v}",
         error="La comprobación ha fallado: {e}",
         blocked="El acceso a la red está desactivado en los ajustes.",
         install="Descargar",
         page="Abrir página",
         recheck="Comprobar de nuevo",
         close="Cerrar",
         downloading="Descargando…",
         dl_error="La descarga ha fallado: {e}",
         stats="Descargas: {c} (esta versión), {t} (total)",
         pkg="Las actualizaciones las gestiona tu gestor de paquetes:\n{cmd}",
         flatpak="Las actualizaciones las gestiona Flatpak (flatpak update)."),
}

_STYLE = """
QDialog { background: #1F2733; }
QLabel { color: #E8EAED; background: transparent; border: none; }
QPlainTextEdit { background: #2A3342; color: #DDE1E8; border: 1px solid #3A4457; border-radius: 4px; }
QPushButton { background: transparent; color: #E8EAED; border: 1px solid transparent; border-radius: 6px; padding: 7px 18px; }
QPushButton:hover { background: #2B3444; }
QPushButton:focus { border: 1px solid #5B8DEF; }
QPushButton:disabled { color: #777; }
"""


def _find_asset(rel: str) -> Path | None:
    roots = []
    if getattr(sys, "_MEIPASS", None):
        roots.append(Path(sys._MEIPASS))
    here = Path(__file__).resolve()
    roots += [here.parents[3], here.parents[2], Path.cwd()]
    for r in roots:
        p = r / rel
        if p.is_file():
            return p
    return None


def _lang() -> dict:
    try:
        from pdf_tsopy.i18n import get_language
        return _T.get((get_language() or "el")[:2], _T["el"])
    except Exception:
        return _T["el"]


DOWNLOAD_URL = "https://pdf-tsopy.gr/"


class _CheckThread(QThread):
    done = pyqtSignal(object, object, object)       # release, stats, error

    def __init__(self, version: str, repo: str | None, parent=None):
        super().__init__(parent)
        self._version, self._repo = version, repo

    def run(self):
        from pdf_tsopy import update as up
        release = stats = err = None
        try:
            release = up.get_latest_release_info(self._version, self._repo)
        except Exception as exc:
            err = str(exc)
        if err is None:
            try:
                stats = up.get_download_stats(self._repo, self._version)
            except Exception:
                stats = None
        self.done.emit(release, stats, err)


class UpdateDialog(QDialog):
    def __init__(self, parent=None, repo: str | None = None, auto_check: bool = True):
        super().__init__(parent)
        self._t = _lang()
        self._repo = repo
        self._release: dict | None = None
        self._threads: list[QThread] = []
        try:
            from pdf_tsopy import __version__
        except Exception:
            __version__ = "?"
        self._version = __version__
        t = self._t
        self.setWindowTitle(t["wtitle"])
        self.setFixedWidth(488)
        self.setMinimumHeight(290)
        self.resize(488, 290)
        self.setStyleSheet(_STYLE)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 10)
        lay.setSpacing(4)

        head = QHBoxLayout()
        head.setSpacing(14)
        self._logo = QLabel()
        self._logo.setFixedSize(50, 50)
        logo = _find_asset("assets/logo/PDF-by-tsopy.png")
        if logo is not None:
            pm = QPixmap(str(logo))
            if not pm.isNull():
                self._logo.setPixmap(pm.scaled(50, 50, Qt.AspectRatioMode.KeepAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation))
        head.addWidget(self._logo)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        self._lbl_name = QLabel(f"<b style='font-size:15px'>PDF-Tsopy</b> "
                                f"<span style='color:#8A94A6'>v{self._version}</span>")
        self._lbl_tag = QLabel(t["tagline"])
        self._lbl_tag.setStyleSheet("color: #8A94A6; background: transparent; font-size: 10px;")
        self._lbl_tag.setWordWrap(False)
        titles.addWidget(self._lbl_name)
        titles.addWidget(self._lbl_tag)
        head.addLayout(titles, 1)
        lay.addLayout(head)

        self._lbl_status = QLabel("")
        self._lbl_status.setWordWrap(True)
        self._lbl_status.setStyleSheet("font-size: 13px; background: transparent;")
        lay.addSpacing(8)
        lay.addWidget(self._lbl_status)
        lay.addSpacing(10)
        self._notes = QPlainTextEdit()
        self._notes.setReadOnly(True)
        self._notes.setVisible(False)
        self._notes.setMaximumHeight(110)
        lay.addWidget(self._notes)
        rule = self._rule()
        rule.setMaximumWidth(420)
        lay.addWidget(rule)
        lay.addSpacing(26)
        self._lbl_privacy = QLabel(t["privacy"])
        self._lbl_privacy.setWordWrap(True)
        self._lbl_privacy.setStyleSheet("color: #8A94A6; background: transparent; font-size: 11px;")
        lay.addWidget(self._lbl_privacy)
        lay.addSpacing(8)

        self._lbl_dl_head = QLabel(t["dl_head"])
        self._lbl_dl_head.setStyleSheet("color: #8A94A6; background: transparent; font-size: 11px;")
        lay.addWidget(self._lbl_dl_head)
        lay.addSpacing(8)
        self._val_this = QLabel("—")
        self._val_total = QLabel("—")
        self._row_this = self._stat_row(t["dl_this"].format(v=self._version), self._val_this, "#6BBF4E")
        self._row_total = self._stat_row(t["dl_total"], self._val_total, "#E8EAED")
        lay.addLayout(self._row_this)
        lay.addSpacing(6)
        lay.addLayout(self._row_total)
        lay.addStretch(1)

        row = QHBoxLayout()
        row.addStretch(1)
        self._btn_page = QPushButton(t["page"])
        self._btn_install = QPushButton(t["install"])
        self._btn_close = QPushButton(t["close"])
        self._btn_recheck = QPushButton(t["recheck"])   # κρυφό: μόνο για προγραμματιστική χρήση
        self._btn_recheck.setVisible(False)
        for b in (self._btn_page, self._btn_install, self._btn_close):
            row.addWidget(b)
        lay.addLayout(row)
        self._btn_install.clicked.connect(self._download)
        self._btn_page.clicked.connect(self._open_page)
        self._btn_recheck.clicked.connect(self.check)
        self._btn_close.clicked.connect(self.close)
        self._btn_page.setFocus()
        if auto_check:
            self.check()

    @staticmethod
    def _rule() -> QFrame:
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet("background: #3A4457; border: none;")
        return line

    @staticmethod
    def _stat_row(label: str, value: QLabel, colour: str) -> QHBoxLayout:
        r = QHBoxLayout()
        lbl = QLabel(label)
        lbl.setStyleSheet("background: transparent; font-size: 12px;")
        value.setStyleSheet(f"color: {colour}; font-weight: bold; font-size: 12px; background: transparent;")
        value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        r.addWidget(lbl)
        r.addStretch(1)
        r.addWidget(value)
        return r

    # ── έλεγχος ─────────────────────────────────────────────────────
    def check(self) -> None:
        t = self._t
        self._notes.setVisible(False)
        try:
            from pdf_tsopy import update as up
            from pdf_tsopy import settings
            if up.is_flatpak():
                self._lbl_status.setText(t["flatpak"])
                return
            if settings.network_blocked():
                self._lbl_status.setText(t["blocked"])
                return
            cmd = up.linux_update_command() if sys.platform.startswith("linux") else None
            if cmd:
                self._lbl_status.setText(t["pkg"].format(cmd=cmd))
                return
            repo = self._repo or up.DEFAULT_GITHUB_REPO
        except Exception as exc:
            self._lbl_status.setText(t["error"].format(e=exc))
            return
        self._lbl_status.setText(t["checking"])
        th = _CheckThread(self._version, repo, self)
        th.done.connect(self._on_checked)
        self._threads.append(th)
        th.start()

    def _on_checked(self, release, stats, err) -> None:
        t = self._t
        if err:
            self._lbl_status.setText(t["error"].format(e=err))
            return
        if stats:
            self._val_this.setText(str(stats.get("current", 0)))
            self._val_total.setText(str(stats.get("total", 0)))
        if not release:
            self._lbl_status.setText(t["latest_v"].format(v=self._version))
            return
        self._release = release
        tag = release.get("tag_name") or release.get("name") or "?"
        self._lbl_status.setText(t["new"].format(v=tag))
        self._notes.setPlainText(release.get("body") or "")
        self._notes.setVisible(True)

    # ── ενέργειες ───────────────────────────────────────────────────
    def _open_page(self) -> None:
        url = ""
        try:
            from pdf_tsopy import update as up
            if self._release:
                url = up.get_release_page_url(self._release)
            else:
                url = f"https://github.com/{self._repo or up.DEFAULT_GITHUB_REPO}/releases"
        except Exception:
            pass
        if url.startswith("https://"):
            QDesktopServices.openUrl(QUrl(url))

    def _download(self) -> None:
        QDesktopServices.openUrl(QUrl(DOWNLOAD_URL))

    def done(self, result: int) -> None:
        from pdf_tsopy.ui.thread_guard import settle
        for th in self._threads:
            settle(th, 1500)
        super().done(result)
