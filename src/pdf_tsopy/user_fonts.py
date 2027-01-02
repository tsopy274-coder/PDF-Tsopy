# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
user_fonts.py — Δική σου γραμματοσειρά για το κείμενο που γράφει το PDF-Tsopy (έκδοση 1.6.8)
===========================================================================================
• Μενού «Επεξεργασία → Γραμματοσειρά κειμένου» : Προσθήκη (.ttf/.otf) / Επαναφορά προεπιλογής.
• Η γραμματοσειρά αντιγράφεται στο %APPDATA%\\PDF-Tsopy\\fonts και η επιλογή θυμάται (QSettings).
• Χρησιμοποιείται σε κάθε νέο κείμενο και στη «Διόρθωση κειμένου» (operations/fonts.py και edit_text).
ΠΡΟΣΟΧΗ: η γραμματοσειρά πρέπει να έχει τους χαρακτήρες που γράφεις (π.χ. ελληνικά), αλλιώς
εμφανίζονται τελείες. Το πρόγραμμα το ελέγχει και προειδοποιεί.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sys
from pathlib import Path

from PyQt6.QtCore import QSettings

from pdf_tsopy.i18n import tr_fb

_KEY = "fonts/user_font"          # το QSettings("Bit-Scripts", "PDF-Tsopy") ΔΕΝ αλλάζει

_FB = {
    "Police du texte": {"el": "Γραμματοσειρά κειμένου", "en": "Text font", "de": "Textschriftart", "it": "Carattere del testo", "es": "Fuente del texto"},
    "Ajouter une police…": {"el": "Προσθήκη γραμματοσειράς…", "en": "Add a font…", "de": "Schriftart hinzufügen…", "it": "Aggiungi un carattere…", "es": "Añadir una fuente…"},
    "Rétablir la police par défaut": {"el": "Επαναφορά προεπιλεγμένης", "en": "Restore default font",
                                      "de": "Standardschrift wiederherstellen",
                                                                                                 "it": "Ripristina il carattere predefinito",
                                                                                                 "es": "Restaurar la fuente predeterminada"},
    "Police actuelle : {0}": {"el": "Τρέχουσα: {0}", "en": "Current: {0}", "de": "Aktuell: {0}", "it": "Attuale: {0}", "es": "Actual: {0}"},
    "Police par défaut": {"el": "προεπιλεγμένη", "en": "default", "de": "Standard", "it": "predefinito", "es": "predeterminada"},
    "Polices (*.ttf *.otf)": {"el": "Γραμματοσειρές (*.ttf *.otf)", "en": "Fonts (*.ttf *.otf)",
                              "de": "Schriftarten (*.ttf *.otf)",
                                                                                  "it": "Caratteri (*.ttf *.otf)",
                                                                                  "es": "Fuentes (*.ttf *.otf)"},
    "Choisir une police": {"el": "Επιλογή γραμματοσειράς", "en": "Choose a font", "de": "Schriftart wählen", "it": "Scegli un carattere", "es": "Elegir una fuente"},
    "Police invalide": {"el": "Η γραμματοσειρά δεν είναι έγκυρη", "en": "The font is not valid",
                        "de": "Die Schriftart ist ungültig",
                                                                                              "it": "Il carattere non è valido",
                                                                                              "es": "La fuente no es válida"},
    "Police ajoutée": {"el": "Η γραμματοσειρά προστέθηκε", "en": "Font added", "de": "Schriftart hinzugefügt", "it": "Carattere aggiunto", "es": "Fuente añadida"},
    "La police « {0} » sera utilisée pour le nouveau texte.": {
        "el": "Η γραμματοσειρά «{0}» θα χρησιμοποιείται για το νέο κείμενο.",
        "en": "The font “{0}” will be used for new text.",
        "de": "Die Schriftart „{0}“ wird für neuen Text verwendet.",
        "it": "Il carattere «{0}» verrà usato per il nuovo testo.",
        "es": "La fuente «{0}» se usará para el texto nuevo."},
    "Attention : cette police ne contient pas les lettres grecques ; elles s'afficheront comme des points.": {
        "el": "Προσοχή: αυτή η γραμματοσειρά δεν έχει ελληνικά γράμματα· θα εμφανίζονται ως τελείες.",
        "en": "Warning: this font has no Greek letters; they will show as dots.",
        "de": "Achtung: Diese Schriftart enthält keine griechischen Buchstaben; sie erscheinen als Punkte.",
        "it": "Attenzione: questo carattere non ha lettere greche; appariranno come punti.",
        "es": "Atención: esta fuente no tiene letras griegas; se verán como puntos."},
    "Polices incluses": {"el": "Ενσωματωμένες γραμματοσειρές", "en": "Built-in fonts", "de": "Mitgelieferte Schriftarten", "it": "Caratteri inclusi", "es": "Fuentes incluidas"},
    "Police par défaut rétablie": {"el": "Επανήλθε η προεπιλεγμένη γραμματοσειρά",
                                   "en": "Default font restored", "de": "Standardschrift wiederhergestellt",
                                   "it": "Carattere predefinito ripristinato",
                                   "es": "Fuente predeterminada restaurada"},
}


def _t(key: str) -> str:
    return tr_fb("UserFonts", key, _FB)


# Γραμματοσειρές που συνοδεύουν το πρόγραμμα (φάκελος fonts): αρχείο → όνομα στο μενού
BUNDLED = (
    ("DejaVuSans.ttf", "DejaVu Sans"),
    ("DejaVuSerif.ttf", "DejaVu Serif"),
    ("LiberationSans-Regular.ttf", "Liberation Sans (Arial)"),
    ("LiberationSerif-Regular.ttf", "Liberation Serif (Times)"),
    ("LiberationMono-Regular.ttf", "Liberation Mono"),
)
_BUNDLED_PREFIX = "bundled:"


def bundled_dir() -> Path:
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / "fonts"
    return Path(__file__).resolve().parents[2] / "fonts"


def _settings() -> QSettings:
    return QSettings("Bit-Scripts", "PDF-Tsopy")


def fonts_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    p = Path(base) / "PDF-Tsopy" / "fonts"
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_user_font() -> str | None:
    """Διαδρομή της επιλεγμένης γραμματοσειράς, ή None (= προεπιλογή)."""
    try:
        v = str(_settings().value(_KEY, "", type=str) or "")
    except Exception:
        return None
    if v.startswith(_BUNDLED_PREFIX):
        p = bundled_dir() / v[len(_BUNDLED_PREFIX):]
        return str(p) if p.is_file() else None
    return v if v and Path(v).is_file() else None


def pdf_font_name(path: str) -> str:
    """Μοναδικό όνομα γραμματοσειράς μέσα στο PDF (διαφορετικό ανά αρχείο)."""
    p = Path(path)
    try:
        key = f"{p.name}|{p.stat().st_size}"
    except OSError:
        key = p.name
    return "tsopy_u" + hashlib.md5(key.encode("utf-8"), usedforsecurity=False).hexdigest()[:8]


def inspect_font(path: str) -> tuple[str, bool]:
    """(όνομα οικογένειας, έχει ελληνικά;) — πετάει Exception αν το αρχείο δεν είναι γραμματοσειρά."""
    import pymupdf
    f = pymupdf.Font(fontfile=str(path))
    name = f.name or Path(path).stem
    return name, bool(f.has_glyph(ord("α")))


def add_font(src: str) -> tuple[str, bool]:
    """Ελέγχει, αντιγράφει στον φάκελο της εφαρμογής και την ορίζει ως τρέχουσα."""
    name, greek = inspect_font(src)
    srcp = Path(src)
    dest = fonts_dir() / srcp.name
    if srcp.resolve() != dest.resolve():
        shutil.copy2(srcp, dest)
    _settings().setValue(_KEY, str(dest))
    return name, greek


def set_bundled_font(filename: str) -> None:
    """Επιλέγει μία από τις γραμματοσειρές που συνοδεύουν το πρόγραμμα."""
    _settings().setValue(_KEY, _BUNDLED_PREFIX + filename)


def clear_user_font() -> None:
    _settings().setValue(_KEY, "")


def _current_label() -> str:
    p = get_user_font()
    if not p:
        return _t("Police par défaut")
    names = dict(BUNDLED)
    return names.get(Path(p).name, Path(p).stem)


def install(window, menu) -> None:
    """Προσθέτει το υπομενού στο μενού «Επεξεργασία» και συνδέει τη γραμματοσειρά και στη «Διόρθωση κειμένου»."""
    from PyQt6.QtGui import QAction
    from PyQt6.QtWidgets import QFileDialog, QMessageBox

    # Η «Διόρθωση κειμένου» (edit_text) διαλέγει μόνη της γραμματοσειρά: την υποκαθιστούμε αν υπάρχει επιλογή
    try:
        from pdf_tsopy.operations import edit_text
        if not getattr(edit_text, "_user_font_patched", False):
            _orig = edit_text._find_greek_font
            edit_text._find_greek_font = lambda: get_user_font() or _orig()
            edit_text._user_font_patched = True
    except Exception:
        pass

    sub = menu.addMenu(_t("Police du texte"))
    lbl = QAction("", window)
    lbl.setEnabled(False)
    act_add = QAction(_t("Ajouter une police…"), window)
    act_reset = QAction(_t("Rétablir la police par défaut"), window)
    sub.addAction(lbl)
    sub.addSeparator()
    from PyQt6.QtGui import QActionGroup
    group = QActionGroup(window)
    bundled_actions = []
    for fname, label in BUNDLED:
        if not (bundled_dir() / fname).is_file():
            continue
        a = QAction(label, window, checkable=True)
        group.addAction(a)
        sub.addAction(a)
        bundled_actions.append((fname, a))

        def _pick(_c=False, f=fname):
            set_bundled_font(f)
            _refresh()
        a.triggered.connect(_pick)
    if bundled_actions:
        sub.addSeparator()
    sub.addAction(act_add)
    sub.addAction(act_reset)

    def _refresh():
        lbl.setText(_t("Police actuelle : {0}").format(_current_label()))
        act_reset.setEnabled(get_user_font() is not None)
        cur = get_user_font()
        for fname, a in bundled_actions:
            a.setChecked(bool(cur) and Path(cur).name == fname and Path(cur).parent == bundled_dir())

    def _add():
        start = str(Path(os.environ.get("WINDIR", "C:\\Windows")) / "Fonts")
        path, _ = QFileDialog.getOpenFileName(window, _t("Choisir une police"), start,
                                              _t("Polices (*.ttf *.otf)"))
        if not path:
            return
        try:
            name, greek = add_font(path)
        except Exception:
            QMessageBox.warning(window, _t("Police du texte"), _t("Police invalide"))
            return
        msg = _t("La police « {0} » sera utilisée pour le nouveau texte.").format(name)
        if not greek:
            msg += "\n\n" + _t("Attention : cette police ne contient pas les lettres grecques ; elles s'afficheront comme des points.")
        QMessageBox.information(window, _t("Police ajoutée"), msg)
        _refresh()

    def _reset():
        clear_user_font()
        QMessageBox.information(window, _t("Police du texte"), _t("Police par défaut rétablie"))
        _refresh()

    act_add.triggered.connect(lambda _c=False: _add())
    act_reset.triggered.connect(lambda _c=False: _reset())
    sub.aboutToShow.connect(_refresh)
    _refresh()
