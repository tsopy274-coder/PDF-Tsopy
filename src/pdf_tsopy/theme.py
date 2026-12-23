# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Θέματα χρωμάτων του PDF-Tsopy.

Η εφαρμογή ορίζει τα χρώματά της ως hex μέσα σε stylesheets. Εδώ κάθε θέμα είναι ένας
πίνακας «βασικό χρώμα → χρώμα θέματος». Το `install()` τυλίγει τα `setStyleSheet` του Qt ώστε
κάθε hex να αντικαθίσταται, χωρίς να αλλάξει ο κώδικας των παραθύρων.
Η επιλογή αποθηκεύεται στα QSettings («PDF-Tsopy»/«theme») και εφαρμόζεται στην επόμενη εκκίνηση.
"""
from __future__ import annotations

import re

from PyQt6.QtCore import QSettings

DEFAULT = "purple"

# Ονόματα για το μενού (el, en, de, fr)
NAMES = {
    "classic":  ("Κλασικό (σκούρο μπλε)", "Classic (dark blue)", "Klassisch (dunkelblau)", "Classique (bleu foncé)"),
    "midnight": ("Μεσάνυχτα (μπλε + γαλάζιο)", "Midnight (blue + cyan)", "Mitternacht (blau + cyan)", "Minuit (bleu + cyan)"),
    "graphite": ("Γραφίτης (γκρι + πορτοκαλί)", "Graphite (grey + orange)", "Graphit (grau + orange)", "Graphite (gris + orange)"),
    "purple":   ("Μωβ νύχτα (μωβ + τιρκουάζ)", "Purple night (purple + teal)", "Lila Nacht (lila + türkis)", "Nuit violette (violet + turquoise)"),
    "forest":   ("Δάσος (πράσινο + λαχανί)", "Forest (green + lime)", "Wald (grün + limette)", "Forêt (vert + citron vert)"),
    "wine":     ("Κρασί (μπορντό + ροζ)", "Wine (burgundy + rose)", "Wein (bordeaux + rosé)", "Vin (bordeaux + rose)"),
}
TITLE = {"el": "Θέμα χρωμάτων", "en": "Colour theme", "de": "Farbschema", "fr": "Thème de couleurs"}
RESTART = {
    "el": "Το θέμα θα εφαρμοστεί στην επόμενη εκκίνηση.",
    "en": "The theme will be applied the next time you start the program.",
    "de": "Das Farbschema wird beim nächsten Start angewendet.",
    "fr": "Le thème sera appliqué au prochain démarrage.",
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


def install(theme_id: str | None = None) -> str:
    """Ενεργοποιεί το θέμα (καλείται μία φορά, πριν δημιουργηθούν τα παράθυρα). Επιστρέφει το id."""
    global _installed, _map
    tid = theme_id if theme_id in THEMES else current()
    _map = dict(THEMES[tid])
    if _installed or not _map:
        return tid
    from PyQt6.QtWidgets import QApplication, QWidget

    w_orig, a_orig = QWidget.setStyleSheet, QApplication.setStyleSheet

    def w_set(self, sheet):
        return w_orig(self, remap(sheet))

    def a_set(self, sheet):
        return a_orig(self, remap(sheet))

    QWidget.setStyleSheet = w_set
    QApplication.setStyleSheet = a_set
    _installed = True
    return tid
