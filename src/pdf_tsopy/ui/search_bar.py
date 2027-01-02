# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Γραμμή αναζήτησης κειμένου (Ctrl+F). Προδιαγραφή: docs/specs/ui_search_bar.md"""
from __future__ import annotations

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget

from pdf_tsopy.i18n import get_language

_TEXTS = {
    "el": {"ph": "Αναζήτηση στο έγγραφο…", "none": "Κανένα αποτέλεσμα",
           "count": "{n} αποτελέσματα · σελίδα {p} ({i}/{t} σελίδες)",
           "prev": "Προηγούμενο", "next": "Επόμενο", "close": "Κλείσιμο"},
    "en": {"ph": "Search in document…", "none": "No results",
           "count": "{n} results · page {p} ({i}/{t} pages)",
           "prev": "Previous", "next": "Next", "close": "Close"},
    "fr": {"ph": "Rechercher dans le document…", "none": "Aucun résultat",
           "count": "{n} résultats · page {p} ({i}/{t} pages)",
           "prev": "Précédent", "next": "Suivant", "close": "Fermer"},
    "de": {"ph": "Im Dokument suchen…", "none": "Keine Treffer",
           "count": "{n} Treffer · Seite {p} ({i}/{t} Seiten)",
           "prev": "Zurück", "next": "Weiter", "close": "Schließen"},
    "it": {
        'ph': "Cerca nel documento…",
        'none': "Nessun risultato",
        'count': "{n} risultati · pagina {p} ({i}/{t} pagine)",
        'prev': "Precedente",
        'next': "Successivo",
        'close': "Chiudi",
    },
    "es": {
        'ph': "Buscar en el documento…",
        'none': "Sin resultados",
        'count': "{n} resultados · página {p} ({i}/{t} páginas)",
        'prev': "Anterior",
        'next': "Siguiente",
        'close': "Cerrar",
    },
}

_STYLE = """
QWidget#searchBar { background: #252B36; border-bottom: 1px solid #333; }
QWidget#searchBar QLabel { color: #CCCCCC; background: transparent; border: none; }
QWidget#searchBar QLineEdit { background: #1B1F27; color: #F0F0F0; border: 1px solid #3A3A3A;
                              border-radius: 4px; padding: 3px 6px; }
QWidget#searchBar QPushButton { background: transparent; color: #F0F0F0; border: 1px solid transparent;
                                border-radius: 4px; padding: 2px 8px; }
QWidget#searchBar QPushButton:hover { background: #3A3A3A; border-color: #3A3A3A; }
QWidget#searchBar QPushButton:disabled { color: #707070; }
"""


class SearchBar(QWidget):
    def __init__(self, viewer, parent: QWidget | None = None):
        super().__init__(parent)
        self._viewer = viewer
        self._results: list = []   # [(σελίδα, [rects])]
        self._pos = -1             # δείκτης στη λίστα σελίδων με αποτελέσματα

        self.setObjectName("searchBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(_STYLE)

        self._edit = QLineEdit()
        self._edit.setClearButtonEnabled(True)
        self._info = QLabel("")
        self._btn_prev = QPushButton("▲")
        self._btn_next = QPushButton("▼")
        self._btn_close = QPushButton("✕")
        for b in (self._btn_prev, self._btn_next, self._btn_close):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setCursor(Qt.CursorShape.PointingHandCursor)

        row = QHBoxLayout(self)
        row.setContentsMargins(8, 4, 8, 4)
        row.setSpacing(6)
        row.addWidget(self._edit, 1)
        row.addWidget(self._btn_prev)
        row.addWidget(self._btn_next)
        row.addWidget(self._info)
        row.addStretch(1)
        row.addWidget(self._btn_close)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(300)
        self._timer.timeout.connect(self._search)

        self._edit.textChanged.connect(lambda _t: self._timer.start())
        self._edit.returnPressed.connect(self._on_enter)
        self._btn_next.clicked.connect(self.next_result)
        self._btn_prev.clicked.connect(self.prev_result)
        self._btn_close.clicked.connect(self.close_bar)
        self._retranslate()
        self._update_buttons()

    # ── δημόσιο API ──────────────────────────────────────────────────────────
    def toggle(self) -> None:
        if self.isVisible():
            self.close_bar()
        else:
            self._retranslate()
            self.show()
            self._edit.setFocus()
            self._edit.selectAll()
            if self._edit.text():
                self._search()

    def close_bar(self) -> None:
        self._timer.stop()
        self._results, self._pos = [], -1
        self._viewer.clear_search()
        self._update_buttons()
        self._info.setText("")
        self.hide()

    def next_result(self) -> None:
        self._step(1)

    def prev_result(self) -> None:
        self._step(-1)

    # ── εσωτερικά ────────────────────────────────────────────────────────────
    def _tx(self, key: str) -> str:
        table = _TEXTS.get(get_language(), _TEXTS["en"])
        return table[key]

    def _retranslate(self) -> None:
        self._edit.setPlaceholderText(self._tx("ph"))
        self._btn_prev.setToolTip(self._tx("prev"))
        self._btn_next.setToolTip(self._tx("next"))
        self._btn_close.setToolTip(self._tx("close"))

    def _search(self) -> None:
        text = self._edit.text().strip()
        self._results = self._viewer.search_in_doc(text) if text else []
        if not text:
            self._viewer.clear_search()
        self._pos = 0 if self._results else -1
        self._show_current(scroll=True)

    def _step(self, delta: int) -> None:
        if not self._results:
            return
        self._pos = (self._pos + delta) % len(self._results)
        self._show_current(scroll=True)

    def _on_enter(self) -> None:
        from PyQt6.QtWidgets import QApplication
        shift = QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier
        if self._timer.isActive():
            self._timer.stop()
            self._search()
        else:
            self.prev_result() if shift else self.next_result()

    def _show_current(self, scroll: bool) -> None:
        if not self._edit.text().strip():
            self._info.setText("")
        elif not self._results:
            self._info.setText(self._tx("none"))
        else:
            page, _rects = self._results[self._pos]
            total = sum(len(r) for _p, r in self._results)
            self._info.setText(self._tx("count").format(
                n=total, p=page + 1, i=self._pos + 1, t=len(self._results)))
            if scroll:
                self._viewer.scroll_to_search_result(page)
        self._update_buttons()

    def _update_buttons(self) -> None:
        many = len(self._results) > 1
        self._btn_prev.setEnabled(many)
        self._btn_next.setEnabled(many)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            self.close_bar()
        else:
            super().keyPressEvent(event)
