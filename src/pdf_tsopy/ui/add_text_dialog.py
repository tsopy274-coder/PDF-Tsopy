# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Διάλογος «Προσθήκη κειμένου»: κείμενο, μέγεθος, χρώμα και γραμματοσειρά.
Η γραμματοσειρά αναγνωρίζεται αυτόματα από το κείμενο της σελίδας· ο χρήστης μπορεί να διαλέξει άλλη."""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QFontDatabase
from PyQt6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
                             QFormLayout, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout)

from pdf_tsopy.operations import font_match as fm

_T = {
    "el": dict(title="Προσθήκη κειμένου", text="Κείμενο:", font="Γραμματοσειρά:", size="Μέγεθος (pt):",
               bold="Έντονα", italic="Πλάγια", color="Χρώμα:", auto="Αυτόματη (όπως το έγγραφο)",
               detected="Αναγνωρίστηκε: {name}, {size} pt", nodetect="Δεν βρέθηκε κείμενο στη σελίδα — χρησιμοποιείται προεπιλογή.",
               using="Θα χρησιμοποιηθεί: {name}", missing="⚠ Η γραμματοσειρά δεν έχει όλους τους χαρακτήρες· θα χρησιμοποιηθεί: {name}",
               ok="OK", cancel="Άκυρο", sample="Δείγμα"),
    "en": dict(title="Add text", text="Text:", font="Font:", size="Size (pt):",
               bold="Bold", italic="Italic", color="Colour:", auto="Automatic (match the document)",
               detected="Detected: {name}, {size} pt", nodetect="No text found on the page — using the default font.",
               using="Will use: {name}", missing="⚠ This font lacks some characters; will use: {name}",
               ok="OK", cancel="Cancel", sample="Sample"),
    "de": dict(title="Text hinzufügen", text="Text:", font="Schriftart:", size="Größe (pt):",
               bold="Fett", italic="Kursiv", color="Farbe:", auto="Automatisch (wie das Dokument)",
               detected="Erkannt: {name}, {size} pt", nodetect="Kein Text auf der Seite — Standardschrift wird verwendet.",
               using="Verwendet wird: {name}", missing="⚠ Dieser Schrift fehlen Zeichen; verwendet wird: {name}",
               ok="OK", cancel="Abbrechen", sample="Vorschau"),
    "fr": dict(title="Ajouter du texte", text="Texte :", font="Police :", size="Taille (pt) :",
               bold="Gras", italic="Italique", color="Couleur :", auto="Automatique (comme le document)",
               detected="Détectée : {name}, {size} pt", nodetect="Aucun texte sur la page — police par défaut.",
               using="Police utilisée : {name}", missing="⚠ Cette police manque de caractères ; utilisée : {name}",
               ok="OK", cancel="Annuler", sample="Aperçu"),
    "it": dict(title="Aggiungi testo",
         text="Testo:",
         font="Carattere:",
         size="Dimensione (pt):",
         bold="Grassetto",
         italic="Corsivo",
         color="Colore:",
         auto="Automatico (come il documento)",
         detected="Rilevato: {name}, {size} pt",
         nodetect="Nessun testo trovato nella pagina — si usa il carattere predefinito.",
         using="Verrà usato: {name}",
         missing="⚠ A questo carattere mancano alcuni simboli; verrà usato: {name}",
         ok="OK",
         cancel="Annulla",
         sample="Esempio"),
    "es": dict(title="Añadir texto",
         text="Texto:",
         font="Fuente:",
         size="Tamaño (pt):",
         bold="Negrita",
         italic="Cursiva",
         color="Color:",
         auto="Automático (como el documento)",
         detected="Detectado: {name}, {size} pt",
         nodetect="No hay texto en la página — se usa la fuente predeterminada.",
         using="Se usará: {name}",
         missing="⚠ A esta fuente le faltan algunos caracteres; se usará: {name}",
         ok="Aceptar",
         cancel="Cancelar",
         sample="Muestra"),
}

_STYLE = """
QDialog { background: #1F2733; }
QLabel, QCheckBox { color: #E8EAED; background: transparent; border: none; }
QPlainTextEdit, QComboBox, QDoubleSpinBox { background: #2A3342; color: #F0F0F0; border: 1px solid #3A4457;
    border-radius: 4px; padding: 4px 6px; selection-background-color: #3A5A8C; }
QComboBox QAbstractItemView { background: #2A3342; color: #F0F0F0; selection-background-color: #3A5A8C; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #6B7385; border-radius: 3px; background: #2A3342; }
QCheckBox::indicator:checked { background: #6BBF4E; border: 1px solid #6BBF4E; }
QPushButton { background: #2E3747; color: #F0F0F0; border: 1px solid #3A4457; border-radius: 5px; padding: 6px 16px; }
QPushButton:hover { background: #374257; }
"""


def _lang() -> dict:
    try:
        from pdf_tsopy.i18n import get_language
        return _T.get((get_language() or "el")[:2], _T["el"])
    except Exception:
        return _T["el"]


class AddTextDialog(QDialog):
    def __init__(self, parent=None, page=None, default_size: float = 11.0):
        super().__init__(parent)
        self._t = t = _lang()
        self.setWindowTitle(t["title"])
        self.setStyleSheet(_STYLE)
        self.setMinimumWidth(460)
        self._det = fm.detect_page_font(page) if page is not None else None
        self._color = self._det.color if self._det else (0.0, 0.0, 0.0)

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(t["text"]))
        self._edit = QPlainTextEdit()
        self._edit.setMinimumHeight(70)
        self._edit.setMaximumHeight(110)
        lay.addWidget(self._edit)

        form = QFormLayout()
        self._font = QComboBox()
        self._font.addItem(t["auto"], None)
        for fam in fm.families():
            self._font.addItem(fam, fam)
        form.addRow(t["font"], self._font)
        self._size = QDoubleSpinBox()
        self._size.setRange(4, 300)
        self._size.setDecimals(1)
        self._size.setValue(self._det.size if self._det else default_size)
        form.addRow(t["size"], self._size)
        self._bold = QCheckBox(t["bold"])
        self._italic = QCheckBox(t["italic"])
        self._bold.setChecked(bool(self._det and self._det.bold))
        self._italic.setChecked(bool(self._det and self._det.italic))
        form.addRow("", self._bold)
        form.addRow("", self._italic)
        self._btn_color = QPushButton()
        self._btn_color.clicked.connect(self._pick_color)
        form.addRow(t["color"], self._btn_color)
        lay.addLayout(form)

        self._info = QLabel("")
        self._info.setWordWrap(True)
        self._info.setStyleSheet("color: #8A94A6; background: transparent;")
        lay.addWidget(self._info)
        self._preview = QLabel(t["sample"])
        self._preview.setMinimumHeight(44)
        self._preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview.setStyleSheet("background: #FFFFFF; color: #000000; border-radius: 4px;")
        lay.addWidget(self._preview)

        bb = QDialogButtonBox()
        self._ok = bb.addButton(t["ok"], QDialogButtonBox.ButtonRole.AcceptRole)
        bb.addButton(t["cancel"], QDialogButtonBox.ButtonRole.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

        for sig in (self._edit.textChanged, self._font.currentIndexChanged, self._bold.toggled, self._italic.toggled):
            sig.connect(self._refresh)
        self._set_color(self._color)
        self._refresh()

    # ── χρώμα ───────────────────────────────────────────────────────
    def _set_color(self, rgb: tuple) -> None:
        self._color = tuple(float(c) for c in rgb)
        c = QColor.fromRgbF(*self._color)
        self._btn_color.setStyleSheet(f"QPushButton {{ background: {c.name()}; min-width: 60px; border: 1px solid #3A4457; }}")
        self._refresh_preview()

    def _pick_color(self) -> None:
        c = QColorDialog.getColor(QColor.fromRgbF(*self._color), self)
        if c.isValid():
            self._set_color((c.redF(), c.greenF(), c.blueF()))

    # ── γραμματοσειρά ───────────────────────────────────────────────
    def resolved_font(self):
        """(FontEntry | None, προειδοποίηση: bool) για το τρέχον κείμενο και τις επιλογές."""
        text = self._edit.toPlainText()
        fam = self._font.currentData()
        if fam is None:                                           # αυτόματη
            if self._det is None:
                return None, False
            wanted = fm.DetectedFont(**{**self._det.__dict__, "bold": self._bold.isChecked(),
                                        "italic": self._italic.isChecked()})
            return fm.match_font(wanted, text), False
        return fm.resolve_family(fam, self._bold.isChecked(), self._italic.isChecked(), text)

    def _refresh(self) -> None:
        t = self._t
        entry, warn = self.resolved_font()
        lines = []
        if self._det:
            lines.append(t["detected"].format(name=self._det.name or "?", size=self._det.size))
        else:
            lines.append(t["nodetect"])
        if entry is not None:
            lines.append((t["missing"] if warn else t["using"]).format(name=entry.family))
        self._info.setText("\n".join(lines))
        self._refresh_preview(entry)

    def _refresh_preview(self, entry=None) -> None:
        if entry is None:
            entry, _ = self.resolved_font()
        font = QFont()
        if entry is not None:
            fid = QFontDatabase.addApplicationFont(entry.path)
            fams = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
            if fams:
                font = QFont(fams[0])
        font.setPointSizeF(min(max(self._size.value(), 8), 22))
        font.setBold(self._bold.isChecked() and (entry is None or not entry.bold))
        font.setItalic(self._italic.isChecked() and (entry is None or not entry.italic))
        c = QColor.fromRgbF(*self._color)
        self._preview.setFont(font)
        self._preview.setText((self._edit.toPlainText().strip().split("\n")[0] or self._t["sample"])[:60])
        self._preview.setStyleSheet(f"background: #FFFFFF; color: {c.name()}; border-radius: 4px;")

    # ── αποτέλεσμα ──────────────────────────────────────────────────
    def result_data(self) -> dict | None:
        text = self._edit.toPlainText().strip()
        if not text:
            return None
        entry, _ = self.resolved_font()
        return {"text": text, "fontsize": float(self._size.value()), "color": self._color,
                "font_kwargs": fm.font_kwargs(entry), "font_family": entry.family if entry else None,
                "bold": bool(self._bold.isChecked()), "italic": bool(self._italic.isChecked())}


def ask_new_text(parent, page=None, default_size: float = 11.0) -> dict | None:
    dlg = AddTextDialog(parent, page, default_size)
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return None
    return dlg.result_data()
