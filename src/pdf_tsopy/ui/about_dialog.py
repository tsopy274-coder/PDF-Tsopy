# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
ui/about_dialog.py — Παράθυρο «Σχετικά με το PDF-Tsopy»
=======================================================
Εμφανίζει πληροφορίες για την εφαρμογή σε 4 γλώσσες (el, en, fr, de).
"""
from __future__ import annotations

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QFont


# ── Κείμενα σε 4 γλώσσες (το {v} αντικαθίσταται με την έκδοση της εφαρμογής) ────────────────────────────────────────────────
TEXTS = {
    "el": {
        "title": "PDF-Tsopy — Έκδοση {v}",
        "author": "Ανάπτυξη / Δημιουργία: Χάρης Τσόπελας",
        "desc": "Ελαφρύ και ισχυρό εργαλείο για την επεξεργασία\nκαι οργάνωση των PDF εγγράφων σας.",
        "copyright": "Copyright © 2026 By Tsopy — Άδεια: GNU GPL v3\nΒασίζεται στο PDF-Equilibrist (BitScripts, GPL v3).\nΤροποποιήσεις και νέες λειτουργίες: Haris Tsopelas.",
        "close": "Κλείσιμο",
    },
    "en": {
        "title": "PDF-Tsopy — Version {v}",
        "author": "Development / Created by: Haris Tsopelas",
        "desc": "Lightweight and powerful tool for editing\nand organizing your PDF documents.",
        "copyright": "Copyright © 2026 By Tsopy — License: GNU GPL v3\nBased on PDF-Equilibrist (BitScripts, GPL v3).\nModifications and new features: Haris Tsopelas.",
        "close": "Close",
    },
    "fr": {
        "title": "PDF-Tsopy — Version {v}",
        "author": "Développement / Créé par : Haris Tsopelas",
        "desc": "Outil léger et puissant pour éditer\net organiser vos documents PDF.",
        "copyright": "Copyright © 2026 By Tsopy — Licence : GNU GPL v3\nBasé sur PDF-Equilibrist (BitScripts, GPL v3).\nModifications et nouvelles fonctions : Haris Tsopelas.",
        "close": "Fermer",
    },
    "de": {
        "title": "PDF-Tsopy — Version {v}",
        "author": "Entwicklung / Erstellt von: Haris Tsopelas",
        "desc": "Leichtes und leistungsstarkes Werkzeug zum Bearbeiten\nund Organisieren Ihrer PDF-Dokumente.",
        "copyright": "Copyright © 2026 By Tsopy — Lizenz: GNU GPL v3\nBasiert auf PDF-Equilibrist (BitScripts, GPL v3).\nÄnderungen und neue Funktionen: Haris Tsopelas.",
        "close": "Schließen",
    },
    "it": {
        'title': "PDF-Tsopy — Versione {v}",
        'author': "Sviluppo / Creato da: Haris Tsopelas",
        'desc': "Uno strumento leggero e potente per modificare\ne organizzare i tuoi documenti PDF.",
        'copyright': "Copyright © 2026 By Tsopy — Licenza: GNU GPL v3\nBasato su PDF-Equilibrist (BitScripts, GPL v3).\nModifiche e nuove funzioni: Haris Tsopelas.",
        'close': "Chiudi",
    },
    "es": {
        'title': "PDF-Tsopy — Versión {v}",
        'author': "Desarrollo / Creado por: Haris Tsopelas",
        'desc': "Una herramienta ligera y potente para editar\ny organizar tus documentos PDF.",
        'copyright': "Copyright © 2026 By Tsopy — Licencia: GNU GPL v3\nBasado en PDF-Equilibrist (BitScripts, GPL v3).\nModificaciones y nuevas funciones: Haris Tsopelas.",
        'close': "Cerrar",
    },
}


def _app_version() -> str:
    """Έκδοση της εφαρμογής από το pdf_tsopy.__version__ (εφεδρικά 1.6)."""
    try:
        from pdf_tsopy import __version__
        v = str(__version__).strip()
        if v:
            return v
    except Exception:    # nosec
        pass
    return "1.6"


def _get_lang() -> str:
    """Επιστρέφει την τρέχουσα γλώσσα (el, en, fr, de)."""
    try:
        from pdf_tsopy.i18n import current_lang
        lang = current_lang()
        if lang in TEXTS:
            return lang
    except Exception:    # nosec
            pass
    return "el"  # προεπιλογή


class AboutDialog(QDialog):
    """Παράθυρο «Σχετικά με το PDF-Tsopy»."""

    def __init__(self, parent=None):
        super().__init__(parent)

        # ── Γλώσσα ───────────────────────────────────────────────────────
        self.lang = _get_lang()
        txt = dict(TEXTS[self.lang])
        txt["title"] = txt["title"].format(v=_app_version())

        self.setWindowTitle(txt["title"])
        self.setMinimumWidth(480)
        self.setStyleSheet("""
            QDialog { background: #2D2D2D; }
            QLabel { color: #F0F0F0; background: transparent; }
            QPushButton {
                background: #6BBF4E;
                color: #FFFFFF;
                border: none;
                border-radius: 4px;
                padding: 8px 20px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #7FCF5E;
            }
        """)

        # ── Layout ───────────────────────────────────────────────────────
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        # ── Logo ─────────────────────────────────────────────────────────
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        try:
            from pdf_tsopy.utils import resource_path
            for rel in ("assets/logo/PDF-by-tsopy.png",
            "assets/logo/PDF-Equilibrist-custom.png",
            "assets/logo/PDF-Equilibrist-logo.png"):
                path = resource_path(rel)
                if path.exists():
                    pix = QPixmap(str(path))
                    if not pix.isNull():
                        pix = pix.scaled(
                            96, 96,
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation,
                        )
                        logo_label.setPixmap(pix)
                    break
        except Exception:  # nosec
            pass

        layout.addWidget(logo_label)

        # ── Τίτλος ───────────────────────────────────────────────────────
        title_label = QLabel(txt["title"])
        title_font = QFont("Segoe UI", 16, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: #6BBF4E;")
        layout.addWidget(title_label)

        # ── Συγγραφέας ───────────────────────────────────────────────────
        author_label = QLabel(txt["author"])
        author_font = QFont("Segoe UI", 11)
        author_label.setFont(author_font)
        author_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        author_label.setStyleSheet("color: #CCCCCC;")
        layout.addWidget(author_label)

        # ── Διαχωριστικό ─────────────────────────────────────────────────
        sep = QLabel("─" * 40)
        sep.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sep.setStyleSheet("color: #3A3A3A;")
        layout.addWidget(sep)

        # ── Περιγραφή ────────────────────────────────────────────────────
        desc_label = QLabel(txt["desc"])
        desc_font = QFont("Segoe UI", 10)
        desc_label.setFont(desc_font)
        desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_label.setStyleSheet("color: #E0E0E0; line-height: 140%;")
        layout.addWidget(desc_label)

        # ── Κενό ─────────────────────────────────────────────────────────
        layout.addSpacing(10)

        # ── Copyright ────────────────────────────────────────────────────
        copy_label = QLabel(txt["copyright"])
        copy_font = QFont("Segoe UI", 9)
        copy_label.setFont(copy_font)
        copy_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        copy_label.setStyleSheet("color: #888888; font-style: italic;")
        layout.addWidget(copy_label)

        # ── Κουμπί κλεισίματος ───────────────────────────────────────────
        layout.addSpacing(10)
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_close = QPushButton(txt["close"])
        btn_close.setDefault(True)
        btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(btn_close)

        btn_layout.addStretch()
        layout.addLayout(btn_layout)