# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Παράθυρο ελέγχου ευπαθειών (CVE). Προδιαγραφή: docs/specs/ui_cve_dialog.md"""
from __future__ import annotations

from PyQt6.QtCore import QThread, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QTabWidget, QVBoxLayout,
)

from pdf_tsopy import cve_checker, network
from pdf_tsopy.cve_messages import cve_none_message
from pdf_tsopy.i18n import get_language

_T = {
    "el": {"title": "Έλεγχος ευπαθειών (CVE)", "scanning": "Σάρωση σε εξέλιξη…",
           "tab_deps": "Βιβλιοθήκες", "tab_code": "Κώδικας",
           "pkg": "Πακέτο", "ver": "Έκδοση", "vulns": "Ευπάθειες",
           "file": "Αρχείο", "line": "Γραμμή", "sev": "Σοβαρότητα", "issue": "Πρόβλημα",
           "rescan": "Νέα σάρωση", "close": "Κλείσιμο",
           "ignore": "Αγνόηση επιλεγμένου", "reset": "Επαναφορά αγνοημένων",
           "ignored": "Αγνοήθηκαν {n} εύρημα/τα που έχετε αξιολογήσει.",
           "blocked": "Οι συνδέσεις στο Internet είναι μπλοκαρισμένες (Βοήθεια › Συνδέσεις Internet). "
                      "Ο έλεγχος των βιβλιοθηκών χρειάζεται σύνδεση.",
           "found": "Βρέθηκαν ευπάθειες σε {n} πακέτο/α.", "error": "Σφάλμα σάρωσης: {e}",
           "code_none": "Δεν βρέθηκαν προβλήματα στον κώδικα.", "code_na": "Ο έλεγχος κώδικα δεν είναι διαθέσιμος: {r}"},
    "en": {"title": "Vulnerability check (CVE)", "scanning": "Scanning…",
           "tab_deps": "Libraries", "tab_code": "Source code",
           "pkg": "Package", "ver": "Version", "vulns": "Vulnerabilities",
           "file": "File", "line": "Line", "sev": "Severity", "issue": "Issue",
           "rescan": "Scan again", "close": "Close",
           "ignore": "Ignore selected", "reset": "Restore ignored",
           "ignored": "{n} finding(s) you have reviewed are ignored.",
           "blocked": "Internet connections are blocked (Help › Internet connections). "
                      "Checking libraries needs a connection.",
           "found": "Vulnerabilities found in {n} package(s).", "error": "Scan error: {e}",
           "code_none": "No issues found in the source code.", "code_na": "Source scan unavailable: {r}"},
    "fr": {"title": "Vérification des vulnérabilités (CVE)", "scanning": "Analyse en cours…",
           "tab_deps": "Bibliothèques", "tab_code": "Code source",
           "pkg": "Paquet", "ver": "Version", "vulns": "Vulnérabilités",
           "file": "Fichier", "line": "Ligne", "sev": "Gravité", "issue": "Problème",
           "rescan": "Relancer l'analyse", "close": "Fermer",
           "ignore": "Ignorer la sélection", "reset": "Rétablir les éléments ignorés",
           "ignored": "{n} résultat(s) que vous avez examiné(s) sont ignoré(s).",
           "blocked": "Les connexions Internet sont bloquées (Aide › Connexions Internet). "
                      "L'analyse des bibliothèques nécessite une connexion.",
           "found": "Vulnérabilités trouvées dans {n} paquet(s).", "error": "Erreur d'analyse : {e}",
           "code_none": "Aucun problème trouvé dans le code source.", "code_na": "Analyse du code indisponible : {r}"},
    "de": {"title": "Schwachstellenprüfung (CVE)", "scanning": "Prüfung läuft…",
           "tab_deps": "Bibliotheken", "tab_code": "Quellcode",
           "pkg": "Paket", "ver": "Version", "vulns": "Schwachstellen",
           "file": "Datei", "line": "Zeile", "sev": "Schweregrad", "issue": "Problem",
           "rescan": "Erneut prüfen", "close": "Schließen",
           "ignore": "Auswahl ignorieren", "reset": "Ignorierte wiederherstellen",
           "ignored": "{n} von Ihnen geprüfte Meldung(en) werden ignoriert.",
           "blocked": "Internetverbindungen sind gesperrt (Hilfe › Internetverbindungen). "
                      "Die Prüfung der Bibliotheken braucht eine Verbindung.",
           "found": "Schwachstellen in {n} Paket(en) gefunden.", "error": "Prüffehler: {e}",
           "code_none": "Keine Probleme im Quellcode gefunden.", "code_na": "Quellcode-Prüfung nicht verfügbar: {r}"},
    "it": {
        'title': "Controllo vulnerabilità (CVE)",
        'scanning': "Analisi in corso…",
        'tab_deps': "Librerie",
        'tab_code': "Codice sorgente",
        'pkg': "Pacchetto",
        'ver': "Versione",
        'vulns': "Vulnerabilità",
        'file': "File",
        'line': "Riga",
        'sev': "Gravità",
        'issue': "Problema",
        'rescan': "Analizza di nuovo",
        'close': "Chiudi",
        'ignore': "Ignora selezionati",
        'reset': "Ripristina ignorati",
        'ignored': "{n} risultato/i già valutato/i da te viene ignorato.",
        'blocked': "Le connessioni a Internet sono bloccate (Aiuto › Connessioni Internet). Il controllo delle librerie richiede una connessione.",
        'found': "Vulnerabilità trovate in {n} pacchetto/i.",
        'error': "Errore di analisi: {e}",
        'code_none': "Nessun problema trovato nel codice sorgente.",
        'code_na': "Analisi del codice non disponibile: {r}",
    },
    "es": {
        'title': "Comprobación de vulnerabilidades (CVE)",
        'scanning': "Analizando…",
        'tab_deps': "Bibliotecas",
        'tab_code': "Código fuente",
        'pkg': "Paquete",
        'ver': "Versión",
        'vulns': "Vulnerabilidades",
        'file': "Archivo",
        'line': "Línea",
        'sev': "Gravedad",
        'issue': "Problema",
        'rescan': "Analizar de nuevo",
        'close': "Cerrar",
        'ignore': "Ignorar seleccionados",
        'reset': "Restaurar ignorados",
        'ignored': "Se ignoran {n} resultado(s) que ya has revisado.",
        'blocked': "Las conexiones a Internet están bloqueadas (Ayuda › Conexiones a Internet). Para comprobar las bibliotecas hace falta conexión.",
        'found': "Vulnerabilidades encontradas en {n} paquete(s).",
        'error': "Error de análisis: {e}",
        'code_none': "No se han encontrado problemas en el código fuente.",
        'code_na': "Análisis del código no disponible: {r}",
    },
}

_STYLE = """
QDialog { background: #2D2D2D; }
QLabel { color: #F0F0F0; background: transparent; border: none; }
QTabWidget::pane { border: 1px solid #3A3A3A; }
QTabBar::tab { background: #252B36; color: #CCCCCC; padding: 6px 14px; }
QTabBar::tab:selected { background: #3A5A8C; color: #FFFFFF; }
QTableWidget { background: #1F2733; color: #F0F0F0; gridline-color: #333; border: none; }
QHeaderView::section { background: #252B36; color: #CCCCCC; border: none; padding: 4px; }
QPushButton { background: #3A3A3A; color: #F0F0F0; border: none; border-radius: 4px; padding: 6px 16px; }
QPushButton:hover { background: #4A4A4A; }
QPushButton:disabled { color: #777777; }
"""


def _tx(key: str) -> str:
    return _T.get(get_language(), _T["en"])[key]


def run_scan() -> dict:
    """Εκτελεί τη σάρωση. Επιστρέφει {"blocked","deps","code","error"} — δεν σηκώνει εξαιρέσεις."""
    out: dict = {"blocked": False, "deps": [], "code": None, "error": None}
    try:
        if network.is_blocked():
            out["blocked"] = True
        else:
            pkgs = cve_checker.get_installed_packages()
            out["deps"] = cve_checker.scan_dependencies(pkgs)
    except network.NetworkBlockedError:
        out["blocked"] = True
    except Exception as exc:  # noqa: BLE001
        out["error"] = str(exc)
    # Ο έλεγχος του πηγαίου κώδικα (bandit) δεν εμφανίζεται πλέον: αφορά τους προγραμματιστές,
    # όχι τον χρήστη. Εμφανίζονται μόνο οι βιβλιοθήκες.
    return out


def vuln_label(v) -> str:
    """Σύντομη περιγραφή μιας ευπάθειας OSV (id + περίληψη)."""
    if not isinstance(v, dict):
        return str(v)
    vid = v.get("id") or (v.get("aliases") or ["?"])[0]
    summary = v.get("summary") or ""
    return f"{vid}: {summary}" if summary else str(vid)


_ignored_mem: set = set()          # εφεδρική αποθήκευση αν δεν υπάρχει το settings


def _load_ignored() -> set:
    try:
        from pdf_tsopy import settings as _st
        return set(_st.cve_ignored())
    except Exception:  # noqa: BLE001
        return set(_ignored_mem)


def _save_ignored(items) -> None:
    global _ignored_mem
    _ignored_mem = set(items)
    try:
        from pdf_tsopy import settings as _st
        _st.set_cve_ignored(items)
    except Exception:  # noqa: BLE001
        pass


def ignore_key(pkg: str, ver: str, vuln) -> str:
    vid = vuln.get("id") if isinstance(vuln, dict) else str(vuln)
    return f"{pkg}=={ver}:{vid}"


class _Worker(QThread):
    done = pyqtSignal(dict)

    def run(self) -> None:
        self.done.emit(run_scan())


class CVEDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(_STYLE)
        self.resize(780, 520)
        self._worker: _Worker | None = None

        self._status = QLabel("")
        self._status.setWordWrap(True)
        self._deps = QTableWidget(0, 3)
        for t in (self._deps,):
            t.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            t.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
            t.verticalHeader().setVisible(False)
            t.horizontalHeader().setStretchLastSection(True)
        self._tabs = QTabWidget()
        self._tabs.addTab(self._deps, "")
        self._btn_rescan = QPushButton()
        self._btn_close = QPushButton()
        self._btn_ignore = QPushButton()
        self._btn_reset = QPushButton()
        self._btn_ignore.setEnabled(False)
        self._last: dict | None = None
        self._shown_deps: list = []
        row = QHBoxLayout()
        row.addWidget(self._btn_ignore)
        row.addWidget(self._btn_reset)
        row.addStretch(1)
        row.addWidget(self._btn_rescan)
        row.addWidget(self._btn_close)
        lay = QVBoxLayout(self)
        lay.addWidget(self._status)
        lay.addWidget(self._tabs, 1)
        lay.addLayout(row)

        self._btn_close.clicked.connect(self.accept)
        self._btn_rescan.clicked.connect(self.start_scan)
        self._btn_ignore.clicked.connect(self._ignore_selected)
        self._btn_reset.clicked.connect(self._reset_ignored)
        self._deps.itemSelectionChanged.connect(self._update_ignore_enabled)
        self._retranslate()
        self.start_scan()

    def _retranslate(self) -> None:
        self.setWindowTitle(_tx("title"))
        self._tabs.setTabText(0, _tx("tab_deps"))
        self._deps.setHorizontalHeaderLabels([_tx("pkg"), _tx("ver"), _tx("vulns")])
        self._btn_rescan.setText(_tx("rescan"))
        self._btn_close.setText(_tx("close"))
        self._btn_ignore.setText(_tx("ignore"))
        self._btn_reset.setText(_tx("reset"))

    def start_scan(self) -> None:
        self._btn_rescan.setEnabled(False)
        self._status.setText(_tx("scanning"))
        self._worker = _Worker(self)
        self._worker.done.connect(self._on_result)
        self._worker.start()

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._worker is not None and self._worker.isRunning():
            from pdf_tsopy.ui.thread_guard import settle
            settle(self._worker, 3000)
        super().closeEvent(event)

    def done_scanning(self) -> bool:
        return self._worker is None or not self._worker.isRunning()

    def _on_result(self, res: dict) -> None:
        self._btn_rescan.setEnabled(True)
        self._last = res
        self._render(res)

    def _update_ignore_enabled(self) -> None:
        r = self._deps.currentRow()
        ok = 0 <= r < len(self._shown_deps) and bool(self._shown_deps[r].get("vulnerabilities"))
        self._btn_ignore.setEnabled(ok)

    def _ignore_selected(self) -> None:
        r = self._deps.currentRow()
        if not (0 <= r < len(self._shown_deps)):
            return
        d = self._shown_deps[r]
        keys = {ignore_key(d.get("package", ""), d.get("version", ""), v) for v in d.get("vulnerabilities") or []}
        if keys:
            _save_ignored(_load_ignored() | keys)
            if self._last is not None:
                self._render(self._last)

    def _reset_ignored(self) -> None:
        _save_ignored(set())
        if self._last is not None:
            self._render(self._last)

    def _render(self, res: dict) -> None:
        ignored = _load_ignored()
        n_ignored = 0
        deps = []
        for d in (res.get("deps") or []):
            vs = []
            for v in d.get("vulnerabilities") or []:
                if ignore_key(d.get("package", ""), d.get("version", ""), v) in ignored:
                    n_ignored += 1
                else:
                    vs.append(v)
            deps.append({**d, "vulnerabilities": vs})
        self._shown_deps = deps
        self._btn_ignore.setEnabled(False)
        self._deps.setRowCount(len(deps))
        vulnerable = 0
        for r, d in enumerate(deps):
            vs = d.get("vulnerabilities") or []
            vulnerable += 1 if vs else 0
            cells = (d.get("package", ""), d.get("version", ""), "; ".join(vuln_label(v) for v in vs) or "—")
            for c, text in enumerate(cells):
                self._deps.setItem(r, c, QTableWidgetItem(str(text)))
        self._deps.resizeColumnToContents(0)
        self._deps.resizeColumnToContents(1)

        lang = get_language()
        if res.get("blocked"):
            msg = _tx("blocked")
        elif res.get("error"):
            msg = _tx("error").format(e=res["error"])
        elif vulnerable:
            msg = _tx("found").format(n=vulnerable)
        else:
            msg = cve_none_message(lang, len(deps))
        if n_ignored:
            msg += "\n" + _tx("ignored").format(n=n_ignored)
        self._status.setText(msg)
