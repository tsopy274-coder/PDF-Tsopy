# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Θέματα χρωμάτων του PDF-Tsopy.

Η εφαρμογή ορίζει τα χρώματά της ως hex μέσα σε stylesheets. Εδώ κάθε θέμα είναι ένας
πίνακας «βασικό χρώμα → χρώμα θέματος». Το `install()` τυλίγει τα `setStyleSheet` του Qt ώστε
κάθε hex να αντικαθίσταται, χωρίς να αλλάξει ο κώδικας των παραθύρων.
Η επιλογή αποθηκεύεται στα QSettings («PDF-Tsopy»/«theme») και εφαρμόζεται αμέσως (χωρίς επανεκκίνηση).
"""
from __future__ import annotations

import re

from PyQt6.QtCore import QSettings

DEFAULT = "purple"

# Ονόματα για το μενού (el, en, de, fr, it, es)
NAMES = {
    "classic":  ("Κλασικό (σκούρο μπλε)", "Classic (dark blue)", "Klassisch (dunkelblau)", "Classique (bleu foncé)", "Classico (blu scuro)", "Clásico (azul oscuro)"),
    "midnight": ("Μεσάνυχτα (μπλε + γαλάζιο)", "Midnight (blue + cyan)", "Mitternacht (blau + cyan)", "Minuit (bleu + cyan)", "Mezzanotte (blu + ciano)", "Medianoche (azul + cian)"),
    "graphite": ("Γραφίτης (γκρι + πορτοκαλί)", "Graphite (grey + orange)", "Graphit (grau + orange)", "Graphite (gris + orange)", "Grafite (grigio + arancione)", "Grafito (gris + naranja)"),
    "purple":   ("Μωβ νύχτα (μωβ + τιρκουάζ)", "Purple night (purple + teal)", "Lila Nacht (lila + türkis)", "Nuit violette (violet + turquoise)", "Notte viola (viola + turchese)", "Noche violeta (violeta + turquesa)"),
    "forest":   ("Δάσος (πράσινο + λαχανί)", "Forest (green + lime)", "Wald (grün + limette)", "Forêt (vert + citron vert)", "Foresta (verde + lime)", "Bosque (verde + lima)"),
    "wine":     ("Κρασί (μπορντό + ροζ)", "Wine (burgundy + rose)", "Wein (bordeaux + rosé)", "Vin (bordeaux + rose)", "Vino (bordeaux + rosa)", "Vino (burdeos + rosa)"),
}
TITLE = {"el": "Θέμα χρωμάτων", "en": "Colour theme", "de": "Farbschema", "fr": "Thème de couleurs", "it": "Tema dei colori", "es": "Tema de colores"}
RESTART = {
    "el": "Το θέμα θα εφαρμοστεί στην επόμενη εκκίνηση.",
    "en": "The theme will be applied the next time you start the program.",
    "de": "Das Farbschema wird beim nächsten Start angewendet.",
    "fr": "Le thème sera appliqué au prochain démarrage.",
    "it": "Il tema verrà applicato al prossimo avvio del programma.",
    "es": "El tema se aplicará la próxima vez que inicies el programa.",
}


def _theme(chrome, alt, panel2, border, select, accent, dialog, button, hover, viewer, line):
    return {
        "#1F2733": chrome, "#252B36": alt,
        "#2A3342": panel2, "#2B3444": panel2, "#2E3747": panel2,
        "#374257": border, "#3A4457": border, "#44516A": border,
        "#3A5A8C": select, "#1A5CAA": select,
        "#6BBF4E": accent,
        "#2D2D2D": dialog, "#3A3A3A": button, "#4A4A4A": hover, "#1E1E1E": viewer, "#333333": line,
        "#2A2A2A": line,
    }


THEMES: dict[str, dict[str, str]] = {
    "classic": {},
    "midnight": _theme("#0F1B2D", "#14243B", "#1A2E4A", "#2C4668", "#2F6FB5", "#38BDF8",
                       "#16233A", "#22395A", "#2C4668", "#0B1422", "#1F3350"),
    "graphite": _theme("#262626", "#2D2D2D", "#353535", "#4A4A4A", "#B45309", "#F59E0B",
                       "#2B2B2B", "#3C3C3C", "#4A4A4A", "#1A1A1A", "#3A3A3A"),
    "purple":   _theme("#1A1230", "#221842", "#2A1F52", "#3D2F6B", "#6D3FB5", "#2DD4BF",
                       "#20173A", "#34285C", "#43357A", "#120C22", "#2C2150"),
    "forest":   _theme("#14231C", "#1A2E24", "#20382C", "#2F5240", "#2F7D4F", "#A3E635",
                       "#182A21", "#25402F", "#2F5240", "#0E1A14", "#1F3A2B"),
    "wine":     _theme("#2A1519", "#351B20", "#402329", "#5C323A", "#A33A4B", "#FB7185",
                       "#2E181D", "#4A2A31", "#5C323A", "#1C0E11", "#3C2025"),
}

_HEX = re.compile(r"#[0-9A-Fa-f]{6}\b")
_installed = False
_map: dict[str, str] = {}


def current() -> str:
    try:
        t = str(QSettings("PDF-Tsopy", "PDF-Tsopy").value("theme", DEFAULT))
    except Exception:
        return DEFAULT
    return t if t in THEMES else DEFAULT


def set_current(theme_id: str) -> None:
    if theme_id in THEMES:
        QSettings("PDF-Tsopy", "PDF-Tsopy").setValue("theme", theme_id)


def remap(text: str, mapping: dict[str, str] | None = None) -> str:
    """Αντικαθιστά τα hex χρώματα ενός stylesheet με αυτά του ενεργού θέματος."""
    m = _map if mapping is None else mapping
    if not m or not isinstance(text, str):
        return text
    return _HEX.sub(lambda g: m.get(g.group(0).upper(), g.group(0)), text)


def color(hex_color: str) -> str:
    """Το χρώμα του θέματος για ένα βασικό hex (για χρώματα που ζωγραφίζονται με QPainter)."""
    return _map.get(str(hex_color).upper(), hex_color)


_ORIG_ATTR = "_sp_orig_sheet"
_app_orig_sheet: str | None = None


def install(theme_id: str | None = None) -> str:
    """Ενεργοποιεί το θέμα (καλείται μία φορά, πριν δημιουργηθούν τα παράθυρα). Επιστρέφει το id.

    Κάθε stylesheet που ορίζεται κρατά και το αρχικό (βασικά χρώματα) κείμενο, ώστε το θέμα να
    μπορεί να αλλάξει αμέσως με το `apply_live()`."""
    global _installed, _map
    tid = theme_id if theme_id in THEMES else current()
    _map = dict(THEMES[tid])
    if _installed:
        return tid
    from PyQt6.QtWidgets import QApplication, QWidget

    w_orig, a_orig = QWidget.setStyleSheet, QApplication.setStyleSheet
    QWidget._sp_w_orig, QApplication._sp_a_orig = w_orig, a_orig

    def w_set(self, sheet):
        if isinstance(sheet, str):
            try:
                setattr(self, _ORIG_ATTR, sheet)
            except Exception:  # noqa: BLE001
                pass
        return w_orig(self, remap(sheet))

    def a_set(self, sheet):
        global _app_orig_sheet
        if isinstance(sheet, str):
            _app_orig_sheet = sheet
        return a_orig(self, remap(sheet))

    QWidget.setStyleSheet = w_set
    QApplication.setStyleSheet = a_set
    _installed = True
    return tid


def apply_live(theme_id: str) -> bool:
    """Αλλάζει το θέμα στα ήδη ανοιχτά παράθυρα, χωρίς επανεκκίνηση. Αποθηκεύει την επιλογή."""
    global _map
    if theme_id not in THEMES:
        return False
    set_current(theme_id)
    from PyQt6.QtWidgets import QApplication, QWidget
    app = QApplication.instance()
    if not _installed:
        install(theme_id)
    _map = dict(THEMES[theme_id])
    if app is None:
        return True
    w_orig = QWidget._sp_w_orig
    if _app_orig_sheet is not None:
        QApplication._sp_a_orig(app, remap(_app_orig_sheet))
    widgets = app.allWidgets()
    for w in widgets:
        orig = getattr(w, _ORIG_ATTR, None)
        if isinstance(orig, str):
            w_orig(w, remap(orig))
    for w in widgets:
        w.update()
    return True
