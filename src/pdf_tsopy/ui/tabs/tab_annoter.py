# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Καρτέλα «Σχολιασμός» (Annotate) του επεξεργαστή PDF.

Σήμανση επιλεγμένου κειμένου (επισήμανση / διαγράμμιση / υπογράμμιση),
πλαίσιο κειμένου, ελεύθερη σχεδίαση και σχήματα.
"""
from __future__ import annotations

from typing import Any, Optional

import pymupdf
from PyQt6.QtGui import QAction, QActionGroup, QColor
from PyQt6.QtWidgets import (
    QColorDialog,
    QHBoxLayout,
    QInputDialog,
    QMenu,
    QMessageBox,
    QWidget,
)

from pdf_tsopy.i18n import get_language  # noqa: F401  (also imported lazily in _t)
from pdf_tsopy.operations import annotate, draw, draw_ext
from pdf_tsopy.ui.dialogs import show_error, show_info
from pdf_tsopy.ui.widgets import RibbonButton, RibbonGroup

_SHAPE_KEYS: tuple[tuple[str, str], ...] = (
    ("line", "Γραμμή"),
    ("arrow", "Βέλος"),
    ("rect", "Ορθογώνιο"),
    ("ellipse", "Έλλειψη"),
    ("triangle", "Τρίγωνο"),
    ("star", "Αστέρι"),
)
_ALL_SHAPES: tuple[str, ...] = tuple(draw.SHAPES) + tuple(draw_ext.EXTRA_SHAPES)
_WIDTHS: tuple[int, ...] = (1, 2, 3, 5, 8)

_ACTIVE_TIP = "Η σχεδίαση είναι ενεργή — Esc για τέλος"
_SELECT_TIP = "Επίλεξε κείμενο σύροντας το ποντίκι πάνω στη σελίδα"

# Ελληνικό κλειδί -> (en, de, fr, it, es)
_TR: dict[str, tuple[str, ...]] = {
    "Σήμανση": ("Markup", "Markieren", "Marquage", "Marcatura", "Marcado"),
    "Σχολιασμός": ("Annotate", "Kommentieren", "Annotation", "Commenta", "Anotar"),
    "Επισήμανση": ("Highlight", "Hervorheben", "Surligner", "Evidenzia", "Resaltar"),
    "Διαγράμμιση": ("Strikethrough", "Durchstreichen", "Barrer", "Barra", "Tachar"),
    "Υπογράμμιση": ("Underline", "Unterstreichen", "Souligner", "Sottolinea", "Subrayar"),
    "Πλαίσιο\nκειμένου": ("Text\nbox", "Textfeld", "Zone de\ntexte", "Casella\ndi testo", "Cuadro\nde texto"),
    "Μολύβι": ("Pencil", "Stift", "Crayon", "Matita", "Lápiz"),
    "Σχήμα": ("Shape", "Form", "Forme", "Forma", "Forma"),
    _SELECT_TIP: (
        "Select text by dragging the mouse over the page",
        "Text auswählen, indem du die Maus über die Seite ziehst",
        "Sélectionnez du texte en faisant glisser la souris sur la page",
        "Seleziona il testo trascinando il mouse sulla pagina",
        "Selecciona texto arrastrando el ratón sobre la página",
    ),
    "Επίλεξε πρώτα κείμενο σύροντας το ποντίκι πάνω στη σελίδα.": (
        "First select text by dragging the mouse over the page.",
        "Wähle zuerst Text aus, indem du die Maus über die Seite ziehst.",
        "Sélectionnez d'abord du texte en faisant glisser la souris sur la page.",
        "Seleziona prima il testo trascinando il mouse sulla pagina.",
        "Selecciona primero el texto arrastrando el ratón sobre la página.",
    ),
    "Άνοιξε πρώτα ένα PDF.": (
        "Open a PDF first.",
        "Öffne zuerst eine PDF-Datei.",
        "Ouvrez d'abord un PDF.",
        "Apri prima un PDF.",
        "Abre primero un PDF.",
    ),
    "Τοποθέτηση": ("Placement", "Platzierung", "Placement", "Posizionamento", "Colocación"),
    "Ολοκλήρωσε ή διέγραψε πρώτα το στοιχείο που τοποθετείς τώρα.": (
        "First finish or delete the item you are placing now.",
        "Schließe das Element, das du gerade platzierst, zuerst ab oder lösche es.",
        "Terminez ou supprimez d'abord l'élément que vous placez actuellement.",
        "Completa o elimina prima l’elemento che stai posizionando.",
        "Termina o elimina primero el elemento que estás colocando.",
    ),
    "Πλαίσιο κειμένου": ("Text box", "Textfeld", "Zone de texte", "Casella di testo", "Cuadro de texto"),
    "Περιεχόμενο:": ("Content:", "Inhalt:", "Contenu :", "Contenuto:", "Contenido:"),
    "Μέγεθος γραμμάτων (pt):": (
        "Font size (pt):",
        "Schriftgröße (pt):",
        "Taille des caractères (pt) :",
        "Dimensione carattere (pt):",
        "Tamaño de letra (pt):",
    ),
    "Ο viewer δεν υποστηρίζει τοποθέτηση.": (
        "The viewer does not support placement.",
        "Der Viewer unterstützt keine Platzierung.",
        "Le visualiseur ne prend pas en charge le placement.",
        "Il visualizzatore non supporta il posizionamento.",
        "El visor no permite colocar elementos.",
    ),
    "Δεν έγινε η τοποθέτηση:\n{e}": (
        "Placement failed:\n{e}",
        "Die Platzierung ist fehlgeschlagen:\n{e}",
        "Le placement a échoué :\n{e}",
        "Posizionamento non riuscito:\n{e}",
        "No se ha podido colocar:\n{e}",
    ),
    "Να μείνει εδώ;": ("Keep it here?", "Hier belassen?", "La laisser ici ?", "Lasciarlo qui?", "¿Dejarlo aquí?"),
    "Επιβεβαίωση": ("Confirmation", "Bestätigung", "Confirmation", "Conferma", "Confirmación"),
    "Ναι": ("Yes", "Ja", "Oui", "Sì", "Sí"),
    "Όχι": ("No", "Nein", "Non", "No", "No"),
    "Σχέδιο ελεύθερου χεριού": ("Freehand drawing", "Freihandzeichnung", "Dessin à main levée", "Disegno a mano libera", "Dibujo a mano alzada"),
    "Γραμμή": ("Line", "Linie", "Ligne", "Riga", "Línea"),
    "Βέλος": ("Arrow", "Pfeil", "Flèche", "Freccia", "Flecha"),
    "Ορθογώνιο": ("Rectangle", "Rechteck", "Rectangle", "Rettangolo", "Rectángulo"),
    "Έλλειψη": ("Ellipse", "Ellipse", "Ellipse", "Ellisse", "Elipse"),
    "Τρίγωνο": ("Triangle", "Dreieck", "Triangle", "Triangolo", "Triángulo"),
    "Αστέρι": ("Star", "Stern", "Étoile", "Stella", "Estrella"),
    "Χρώμα…": ("Color…", "Farbe…", "Couleur…", "Colore…", "Color…"),
    "Πάχος": ("Width", "Stärke", "Épaisseur", "Spessore", "Grosor"),
    "Τέλος σχεδίασης": ("Finish drawing", "Zeichnen beenden", "Terminer le dessin", "Fine disegno", "Terminar dibujo"),
    "Χρώμα γραμμής": ("Line color", "Linienfarbe", "Couleur du trait", "Colore della linea", "Color de la línea"),
    _ACTIVE_TIP: (
        "Drawing is active — Esc to finish",
        "Zeichnen ist aktiv — Esc zum Beenden",
        "Le dessin est actif — Échap pour terminer",
        "Il disegno è attivo — Esc per terminare",
        "El dibujo está activo — Esc para terminar",
    ),
    "Δεν έγινε η σχεδίαση:\n{e}": (
        "Drawing failed:\n{e}",
        "Das Zeichnen ist fehlgeschlagen:\n{e}",
        "Le dessin a échoué :\n{e}",
        "Disegno non riuscito:\n{e}",
        "No se ha podido dibujar:\n{e}",
    ),
}
_LANG_INDEX = {"en": 0, "de": 1, "fr": 2, "it": 3, "es": 4}


class TabAnnoter(QWidget):
    """Ribbon tab for markup, text boxes and drawing."""

    def __init__(self, document: Any, viewer: Any) -> None:
        super().__init__()
        self.document = document
        self.viewer = viewer
        self._selection: Optional[tuple[int, list]] = None
        self._draw_kind: Optional[str] = None
        self._draw_color: tuple[float, float, float] = (0.9, 0.1, 0.1)
        self._draw_width: float = 2.0
        self._floating: Any = None

        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 0, 6, 0)
        lay.setSpacing(0)

        g1 = RibbonGroup(self._t("Σήμανση"))
        self._btn_hl = RibbonButton("▬", self._t("Επισήμανση"))
        self._btn_str = RibbonButton("S̶", self._t("Διαγράμμιση"))
        self._btn_ul = RibbonButton("U̲", self._t("Υπογράμμιση"))
        g1.add(self._btn_hl, self._btn_str, self._btn_ul)
        lay.addWidget(g1)

        g2 = RibbonGroup(self._t("Σχολιασμός"))
        self._btn_tb = RibbonButton("T", self._t("Πλαίσιο\nκειμένου"))
        self._btn_pen = RibbonButton("✏", self._t("Μολύβι"))
        self._btn_pen.setCheckable(True)
        self._btn_shape = RibbonButton("◻", self._t("Σχήμα"))
        self._btn_shape.setCheckable(True)
        g2.add(self._btn_tb, self._btn_pen, self._btn_shape)
        lay.addWidget(g2)
        lay.addStretch()

        self._btn_hl.clicked.connect(lambda *_: self._annotate("highlight"))
        self._btn_str.clicked.connect(lambda *_: self._annotate("strikeout"))
        self._btn_ul.clicked.connect(lambda *_: self._annotate("underline"))
        self._btn_tb.clicked.connect(lambda *_: self._textbox())
        self._btn_pen.clicked.connect(lambda *_: self._pen_menu())
        self._btn_shape.clicked.connect(lambda *_: self._shape_menu())

        viewer.draw_finished.connect(self._on_draw_finished)
        viewer.draw_mode_changed.connect(self._on_draw_mode_changed)
        viewer.text_selected.connect(self._on_text_selected)
        viewer.text_action.connect(self._on_text_action)

        self._update_buttons()

    # ------------------------------------------------------------ i18n
    def _t(self, key: str) -> str:
        """Translate a Greek source string; falls back to the key."""
        try:
            from pdf_tsopy.i18n import get_language as _gl

            lang = _gl()
        except Exception:
            lang = "el"
        idx = _LANG_INDEX.get(lang)
        entry = _TR.get(key)
        if idx is None or entry is None:
            return key
        return entry[idx]

    # ------------------------------------------------------------ helpers
    def _doc_open(self) -> bool:
        return bool(self.document.is_open)

    def _page_ok(self, page_index: int) -> bool:
        return 0 <= page_index < len(self.document.fitz_doc)

    # ------------------------------------------------------------ marking
    def _on_text_selected(self, page_index: int, quads: list) -> None:
        self._selection = (page_index, quads)
        self._update_buttons()

    def _on_text_action(self, page_index: int, quads: list, kind: str) -> None:
        if kind in ("erase", "blackout"):
            self._erase(page_index, quads, blackout=(kind == "blackout"))
            return
        self._selection = (page_index, quads)
        self._annotate(kind)

    def _erase(self, page_index: int, quads: list, blackout: bool) -> None:
        if not self._doc_open() or not self._page_ok(page_index):
            return
        from pdf_tsopy.operations.erase import erase_text

        self.document.checkpoint()
        erase_text(self.document.fitz_doc[page_index], quads, blackout=blackout)
        self._selection = None
        self.viewer.clear_selection()
        self._update_buttons()
        self.document.changed.emit()

    def _update_buttons(self) -> None:
        has = bool(self._selection and self._selection[1])
        tip = "" if has else self._t(_SELECT_TIP)
        for b in (self._btn_hl, self._btn_str, self._btn_ul):
            b.setEnabled(has)
            b.setToolTip(tip)

    def _annotate(self, kind: str) -> None:
        if not self._doc_open():
            return
        if not self._selection:
            show_info(
                self,
                self._t("Σχολιασμός"),
                self._t("Επίλεξε πρώτα κείμενο σύροντας το ποντίκι πάνω στη σελίδα."),
            )
            return
        page_index, quads = self._selection
        if not self._page_ok(page_index):
            return
        self.document.checkpoint()
        page = self.document.fitz_doc[page_index]
        if kind == "highlight":
            annotate.highlight(page, quads)
        elif kind == "strikeout":
            annotate.strikeout(page, quads)
        elif kind == "underline":
            annotate.underline(page, quads)
        self._selection = None
        self.viewer.clear_selection()
        self._update_buttons()
        self.document.changed.emit()

    # ------------------------------------------------------------ text box
    def _floating_alive(self) -> bool:
        if self._floating is None:
            return False
        try:
            return bool(self._floating.isVisible())
        except RuntimeError:
            self._floating = None
            return False

    def _textbox(self) -> None:
        title = self._t("Πλαίσιο κειμένου")
        if not self._doc_open():
            show_info(self, self._t("Σχολιασμός"), self._t("Άνοιξε πρώτα ένα PDF."))
            return
        if self._floating_alive():
            show_info(
                self,
                self._t("Τοποθέτηση"),
                self._t("Ολοκλήρωσε ή διέγραψε πρώτα το στοιχείο που τοποθετείς τώρα."),
            )
            return
        text, ok = QInputDialog.getMultiLineText(self, title, self._t("Περιεχόμενο:"))
        if not ok or not text.strip():
            return
        size, ok = QInputDialog.getInt(
            self, title, self._t("Μέγεθος γραμμάτων (pt):"), 11, 6, 200
        )
        if not ok:
            return
        if not hasattr(self.viewer, "show_floating_item"):
            show_error(self, title, self._t("Ο viewer δεν υποστηρίζει τοποθέτηση."))
            return
        page_index = self.viewer.current_page_index
        item = self.viewer.show_floating_item(
            {"type": "text", "text": text.strip(), "fontsize": size, "color": (0, 0, 0)},
            page_index,
            self._on_textbox_placed,
            None,
        )
        self._floating = item
        if item is not None and hasattr(self.viewer, "ensureWidgetVisible"):
            try:
                self.viewer.ensureWidgetVisible(item, 20, 20)
            except Exception:
                pass

    def _on_textbox_placed(self, result: dict, page_index: int) -> None:
        self._floating = None
        if not self._doc_open() or not self._page_ok(page_index):
            return
        try:
            self.document.checkpoint()
            stack = getattr(self.document, "_undo_stack", None)
            token = stack[-1] if stack else None
            x0, y0, x1, y1 = result["pdf_rect"]
            try:
                annotate.add_text_box(
                    self.document.fitz_doc[page_index],
                    pymupdf.Rect(x0, y0, x1, y1),
                    result.get("text", ""),
                    fontsize=float(result.get("fontsize", 11)),
                )
            except Exception:
                self._undo_if_top(token)
                raise
            self.document.changed.emit()
            if not self._ask_yes_no(self._t("Να μείνει εδώ;")):
                self._undo_if_top(token)
        except Exception as e:
            show_error(
                self,
                self._t("Πλαίσιο κειμένου"),
                self._t("Δεν έγινε η τοποθέτηση:\n{e}").format(e=e),
            )

    def _undo_if_top(self, token: Any) -> bool:
        """Undo only if `token` is still the newest snapshot."""
        stack = getattr(self.document, "_undo_stack", None)
        if token is not None and stack and stack[-1] is token:
            self.document.undo()
            return True
        return False

    def _ask_yes_no(self, question: str) -> bool:
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(self._t("Επιβεβαίωση"))
        box.setText(question)
        yes = box.addButton(self._t("Ναι"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(self._t("Όχι"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(yes)
        box.exec()
        return box.clickedButton() is yes

    def hideEvent(self, event: Any) -> None:
        if self._draw_kind:
            self.viewer.set_draw_mode(None)
        super().hideEvent(event)

    # ------------------------------------------------------------ drawing
    def _pen_menu(self) -> None:
        menu = QMenu(self)
        menu.addAction(self._t("Σχέδιο ελεύθερου χεριού")).triggered.connect(
            lambda *_: self._set_mode("pencil")
        )
        self._add_common_actions(menu)
        menu.exec(self._btn_pen.mapToGlobal(self._btn_pen.rect().bottomLeft()))
        self._sync_buttons()

    def _shape_menu(self) -> None:
        menu = QMenu(self)
        for kind, name in _SHAPE_KEYS:
            menu.addAction(self._t(name)).triggered.connect(
                lambda *_, k=kind: self._set_mode(k)
            )
        self._add_common_actions(menu)
        menu.exec(self._btn_shape.mapToGlobal(self._btn_shape.rect().bottomLeft()))
        self._sync_buttons()

    def _add_common_actions(self, menu: QMenu) -> None:
        menu.addSeparator()
        menu.addAction(self._t("Χρώμα…")).triggered.connect(lambda *_: self._choose_color())
        sub = menu.addMenu(self._t("Πάχος"))
        group = QActionGroup(sub)
        group.setExclusive(True)
        for w in _WIDTHS:
            act = QAction(f"{w} pt", sub)
            act.setCheckable(True)
            act.setChecked(abs(self._draw_width - w) < 0.01)
            act.triggered.connect(lambda *_, v=w: self._set_width(v))
            group.addAction(act)
            sub.addAction(act)
        if self._draw_kind:
            menu.addSeparator()
            menu.addAction(self._t("Τέλος σχεδίασης")).triggered.connect(
                lambda *_: self._set_mode(None)
            )

    def _choose_color(self) -> None:
        col = QColorDialog.getColor(
            QColor.fromRgbF(*self._draw_color), self, self._t("Χρώμα γραμμής")
        )
        if col.isValid():
            self._draw_color = (col.redF(), col.greenF(), col.blueF())
            self._apply_style()

    def _set_width(self, w: float) -> None:
        self._draw_width = float(w)
        self._apply_style()

    def _apply_style(self) -> None:
        if self._draw_kind:
            self.viewer.set_draw_mode(self._draw_kind, self._draw_color, self._draw_width)

    def _set_mode(self, kind: Optional[str]) -> None:
        if kind and not self._doc_open():
            show_info(self, self._t("Σχολιασμός"), self._t("Άνοιξε πρώτα ένα PDF."))
            return
        self._draw_kind = kind
        self.viewer.set_draw_mode(kind, self._draw_color, self._draw_width)

    def _on_draw_mode_changed(self, kind: Optional[str]) -> None:
        self._draw_kind = kind
        self._sync_buttons()

    def _sync_buttons(self) -> None:
        kind = self._draw_kind
        pen = kind == "pencil"
        shape = bool(kind) and kind in _ALL_SHAPES
        self._btn_pen.setChecked(pen)
        self._btn_shape.setChecked(shape)
        tip = self._t(_ACTIVE_TIP)
        self._btn_pen.setToolTip(tip if pen else "")
        self._btn_shape.setToolTip(tip if shape else "")

    def _on_draw_finished(self, page_index: int, kind: str, pts: list) -> None:
        if not self._doc_open() or not self._page_ok(page_index):
            return
        try:
            self.document.checkpoint()
            page = self.document.fitz_doc[page_index]
            if kind == "pencil":
                draw.add_ink(page, pts, self._draw_color, self._draw_width)
            elif kind in draw_ext.EXTRA_SHAPES:
                draw_ext.add_extra_shape(
                    page, kind, pts[0], pts[-1], self._draw_color, self._draw_width
                )
            else:
                draw.add_shape(
                    page, kind, pts[0], pts[-1], self._draw_color, self._draw_width
                )
            self.document.changed.emit()
        except Exception as e:
            show_error(
                self,
                self._t("Σχολιασμός"),
                self._t("Δεν έγινε η σχεδίαση:\n{e}").format(e=e),
            )
