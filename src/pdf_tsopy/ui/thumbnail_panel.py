# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Left-hand "Pages" side panel: a column of page thumbnails.

Click to jump to a page, drag to reorder, drop a PDF file to insert it, and use
the right-click menu on a (multi-)selection to move, rotate, duplicate,
extract, delete or print pages.  The ``document`` and ``viewer`` collaborators
are duck-typed (see ``ThumbnailPanel``).
"""
from __future__ import annotations

from typing import Any

import pymupdf
from PyQt6.QtCore import QItemSelectionModel, QMimeData, QPoint, QPointF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QDrag, QIcon, QImage, QMouseEvent, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QLabel,
    QListView,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QVBoxLayout,
    QWidget,
)

from pdf_tsopy.operations.pages import extract_pages, rotate_pages
from pdf_tsopy.ui.dialogs import ensure_suffix, show_error, show_info

ACCENT = "#6BBF4E"
THUMB_H = 160
THUMB_PAD = 16
THUMB_W = 110  # legacy, unused
_MIME_ROW = "application/x-pdf-tsopy-row"

_TEXTS: dict[str, dict[str, str]] = {
    "title": {"el": "Σελίδες", "en": "Pages", "de": "Seiten", "fr": "Pages", "it": "Pagine", "es": "Páginas"},
    "up": {"el": "↑  Μετακίνηση πάνω", "en": "↑  Move up", "de": "↑  Nach oben", "fr": "↑  Monter", "it": "↑  Sposta su", "es": "↑  Subir"},
    "up_one": {
        "el": "↑  Πάνω  ({0}/{2} → {1}/{2})", "en": "↑  Up  ({0}/{2} → {1}/{2})",
        "de": "↑  Hoch  ({0}/{2} → {1}/{2})", "fr": "↑  Monter  ({0}/{2} → {1}/{2})",
                                                      "it": "↑  Su  ({0}/{2} → {1}/{2})",
                                                      "es": "↑  Arriba  ({0}/{2} → {1}/{2})",
    },
    "up_many": {
        "el": "↑  Μετακίνηση της επιλογής πάνω ({0} σελίδες)",
        "en": "↑  Move selection up ({0} pages)",
        "de": "↑  Auswahl nach oben ({0} Seiten)",
        "fr": "↑  Monter la sélection ({0} pages)",
        "it": "↑  Sposta su la selezione ({0} pagine)",
        "es": "↑  Subir la selección ({0} páginas)",
    },
    "down_one": {
        "el": "↓  Κάτω  ({0}/{2} → {1}/{2})", "en": "↓  Down  ({0}/{2} → {1}/{2})",
        "de": "↓  Runter  ({0}/{2} → {1}/{2})", "fr": "↓  Descendre  ({0}/{2} → {1}/{2})",
                                                      "it": "↓  Giù  ({0}/{2} → {1}/{2})",
                                                      "es": "↓  Abajo  ({0}/{2} → {1}/{2})",
    },
    "down_many": {
        "el": "↓  Μετακίνηση της επιλογής κάτω ({0} σελίδες)",
        "en": "↓  Move selection down ({0} pages)",
        "de": "↓  Auswahl nach unten ({0} Seiten)",
        "fr": "↓  Descendre la sélection ({0} pages)",
        "it": "↓  Sposta giù la selezione ({0} pagine)",
        "es": "↓  Bajar la selección ({0} páginas)",
    },
    "rot_r": {
        "el": "↻  Περιστροφή δεξιά", "en": "↻  Rotate right",
        "de": "↻  Nach rechts drehen", "fr": "↻  Pivoter à droite",
                                                      "it": "↻  Ruota a destra",
                                                      "es": "↻  Girar a la derecha",
    },
    "rot_l": {
        "el": "↺  Περιστροφή αριστερά", "en": "↺  Rotate left",
        "de": "↺  Nach links drehen", "fr": "↺  Pivoter à gauche",
                                                            "it": "↺  Ruota a sinistra",
                                                            "es": "↺  Girar a la izquierda",
    },
    "n_pages": {"el": " ({0} σελίδες)", "en": " ({0} pages)", "de": " ({0} Seiten)", "fr": " ({0} pages)", "it": " ({0} pagine)", "es": " ({0} páginas)"},
    "dup_one": {
        "el": "⧉  Αντιγραφή της σελίδας {0}", "en": "⧉  Duplicate page {0}",
        "de": "⧉  Seite {0} duplizieren", "fr": "⧉  Dupliquer la page {0}",
                                                                   "it": "⧉  Duplica pagina {0}",
                                                                   "es": "⧉  Duplicar página {0}",
    },
    "dup_many": {
        "el": "⧉  Αντιγραφή της επιλογής ({0} σελίδες)", "en": "⧉  Duplicate selection ({0} pages)",
        "de": "⧉  Auswahl duplizieren ({0} Seiten)", "fr": "⧉  Dupliquer la sélection ({0} pages)",
                                                                                      "it": "⧉  Duplica selezione ({0} pagine)",
                                                                                      "es": "⧉  Duplicar selección ({0} páginas)",
    },
    "ext_one": {
        "el": "⇥  Εξαγωγή της σελίδας {0}…", "en": "⇥  Extract page {0}…",
        "de": "⇥  Seite {0} extrahieren…", "fr": "⇥  Extraire la page {0}…",
                                                                  "it": "⇥  Estrai pagina {0}…",
                                                                  "es": "⇥  Extraer página {0}…",
    },
    "ext_many": {
        "el": "⇥  Εξαγωγή της επιλογής ({0} σελίδες)…", "en": "⇥  Extract selection ({0} pages)…",
        "de": "⇥  Auswahl extrahieren ({0} Seiten)…", "fr": "⇥  Extraire la sélection ({0} pages)…",
                                                                                     "it": "⇥  Estrai selezione ({0} pagine)…",
                                                                                     "es": "⇥  Extraer selección ({0} páginas)…",
    },
    "del_one": {
        "el": "🗑  Διαγραφή της σελίδας {0}", "en": "🗑  Delete page {0}",
        "de": "🗑  Seite {0} löschen", "fr": "🗑  Supprimer la page {0}",
                                                                  "it": "🗑  Elimina pagina {0}",
                                                                  "es": "🗑  Eliminar página {0}",
    },
    "del_many": {
        "el": "🗑  Διαγραφή της επιλογής ({0} σελίδες)", "en": "🗑  Delete selection ({0} pages)",
        "de": "🗑  Auswahl löschen ({0} Seiten)", "fr": "🗑  Supprimer la sélection ({0} pages)",
                                                                                     "it": "🗑  Elimina selezione ({0} pagine)",
                                                                                     "es": "🗑  Eliminar selección ({0} páginas)",
    },
    "print_one": {
        "el": "🖶  Εκτύπωση της σελίδας {0}…", "en": "🖶  Print page {0}…",
        "de": "🖶  Seite {0} drucken…", "fr": "🖶  Imprimer la page {0}…",
                                                                     "it": "🖶  Stampa pagina {0}…",
                                                                     "es": "🖶  Imprimir página {0}…",
    },
    "print_many": {
        "el": "🖶  Εκτύπωση της επιλογής ({0} σελίδες)…", "en": "🖶  Print selection ({0} pages)…",
        "de": "🖶  Auswahl drucken ({0} Seiten)…", "fr": "🖶  Imprimer la sélection ({0} pages)…",
                                                                                        "it": "🖶  Stampa selezione ({0} pagine)…",
                                                                                        "es": "🖶  Imprimir selección ({0} páginas)…",
    },
    "delete_title": {"el": "Διαγραφή", "en": "Delete", "de": "Löschen", "fr": "Suppression", "it": "Elimina", "es": "Eliminar"},
    "delete_all": {
        "el": "Δεν είναι δυνατή η διαγραφή όλων των σελίδων.",
        "en": "It is not possible to delete all pages.",
        "de": "Es ist nicht möglich, alle Seiten zu löschen.",
        "fr": "Il est impossible de supprimer toutes les pages.",
        "it": "Non è possibile eliminare tutte le pagine.",
        "es": "No es posible eliminar todas las páginas.",
    },
    "extract_title": {
        "el": "Εξαγωγή σελίδων", "en": "Extract pages", "de": "Seiten extrahieren", "fr": "Extraire des pages", "it": "Estrai pagine", "es": "Extraer páginas",
    },
    "extract_done": {
        "el": "{0} σελίδα(ες) εξήχθησαν στο:\n{1}",
        "en": "{0} page(s) were extracted to:\n{1}",
        "de": "{0} Seite(n) wurden extrahiert nach:\n{1}",
        "fr": "{0} page(s) extraite(s) vers :\n{1}",
        "it": "{0} pagina/e estratte in:\n{1}",
        "es": "{0} página(s) extraída(s) en:\n{1}",
    },
    "error_title": {"el": "Σφάλμα", "en": "Error", "de": "Fehler", "fr": "Erreur", "it": "Errore", "es": "Error"},
    "open_failed": {
        "el": "Δεν ήταν δυνατό το άνοιγμα του αρχείου PDF:\n{0}",
        "en": "The PDF file could not be opened:\n{0}",
        "de": "Die PDF-Datei konnte nicht geöffnet werden:\n{0}",
        "fr": "Impossible d'ouvrir le fichier PDF :\n{0}",
        "it": "Impossibile aprire il file PDF:\n{0}",
        "es": "No se ha podido abrir el archivo PDF:\n{0}",
    },
}


def _tr(key: str, *fmt: Any) -> str:
    """Return the text for ``key`` in the current UI language, formatted with ``fmt``."""
    try:
        from pdf_tsopy.i18n import get_language

        lang = get_language()
    except Exception:
        lang = "el"
    entry = _TEXTS.get(key, {})
    text = entry.get(lang) or entry.get("el") or key
    return text.format(*fmt) if fmt else text


class _DropLine(QWidget):
    """Mouse-transparent white insertion line shown while dragging."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.hide()

    def show_at(self, y: int) -> None:
        """Place the line centred on viewport coordinate ``y`` and show it."""
        parent = self.parentWidget()
        width = parent.width() if parent is not None else self.width()
        self.setGeometry(6, y - 4, max(width - 12, 0), 8)
        self.show()
        self.raise_()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        white = QColor("white")
        pen = QPen(white, 3)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        y = self.height() // 2
        painter.drawLine(8, y, self.width() - 8, y)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(white)
        for x in (8, self.width() - 8):
            painter.drawEllipse(QPointF(x, y), 4, 4)
        painter.end()


class _ThumbList(QListWidget):
    """Thumbnail list that reports the pressed row once a drag gesture starts."""

    drag_started = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._press_pos: QPoint | None = None
        self._press_row = -1

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._press_pos = None
        self._press_row = -1
        if event.button() == Qt.MouseButton.LeftButton:
            item = self.itemAt(event.position().toPoint())
            if item is not None:
                self._press_pos = event.position().toPoint()
                self._press_row = self.row(item)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if (
            self._press_row >= 0
            and self._press_pos is not None
            and event.buttons() & Qt.MouseButton.LeftButton
            and (event.position().toPoint() - self._press_pos).manhattanLength() > 8
        ):
            row = self._press_row
            self._press_row = -1
            self._press_pos = None
            self.drag_started.emit(row)
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._press_pos = None
        self._press_row = -1
        super().mouseReleaseEvent(event)


class ThumbnailPanel(QWidget):
    """Page thumbnail column bound to a duck-typed ``document`` and ``viewer``."""

    page_selected = pyqtSignal(int)
    width_changed = pyqtSignal(int)
    open_pdf_requested = pyqtSignal(str)

    def __init__(self, document: Any, viewer: Any, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.document = document
        self.viewer = viewer
        self._insert_row = -1

        self.setFixedWidth(THUMB_H + 2 * THUMB_PAD)
        self.setAcceptDrops(True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("ThumbnailPanel { background: #181818; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 8, 4, 8)
        layout.setSpacing(4)

        self._title = QLabel(_tr("title"))
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title.setStyleSheet(
            f"color: {ACCENT}; font-size: 11px; font-weight: bold; background: transparent;"
        )
        layout.addWidget(self._title)

        self._list = _ThumbList()
        self._list.setViewMode(QListView.ViewMode.IconMode)
        self._list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._list.setResizeMode(QListView.ResizeMode.Adjust)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list.setSpacing(4)
        self._list.setMovement(QListView.Movement.Static)
        self._list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._list.setStyleSheet(
            "QListWidget { background: #181818; border: none; }"
            "QListWidget::item { background: #2D2D2D; border: 1px solid #3A3A3A;"
            " border-radius: 4px; color: #AAAAAA; font-size: 10px; padding: 2px; }"
            f"QListWidget::item:selected {{ border: 2px solid {ACCENT}; color: {ACCENT}; }}"
            f"QListWidget::item:hover {{ border-color: {ACCENT}88; }}"
        )
        layout.addWidget(self._list, 1)

        self._drop_line = _DropLine(self._list.viewport())

        self._list.itemClicked.connect(self._on_click)
        self._list.drag_started.connect(self._start_drag)
        self._list.customContextMenuRequested.connect(self._on_right_click)
        changed = getattr(document, "changed", None)
        if changed is not None:
            changed.connect(self.rebuild)

        self.rebuild()

    # ------------------------------------------------------------------ helpers
    def _is_open(self) -> bool:
        doc = self.document
        return bool(doc is not None and doc.is_open)

    def _page_count(self) -> int:
        return len(self.document.fitz_doc) if self._is_open() else 0

    # ------------------------------------------------------------------ building
    def rebuild(self) -> None:
        """Re-create all thumbnails from the current document."""
        self._list.clear()
        if not self._is_open():
            self._resize_panel(THUMB_H + 2 * THUMB_PAD)
            return
        fdoc = self.document.fitz_doc
        n = len(fdoc)
        widths = []
        for i in range(n):
            rect = fdoc[i].rect
            widths.append(max(40, int(THUMB_H * rect.width / max(rect.height, 1))))
        max_w = max(max(widths, default=40), 40)
        panel_w = max_w + 2 * THUMB_PAD
        self._resize_panel(panel_w)
        self._list.setIconSize(QSize(max_w, THUMB_H))
        self._list.setGridSize(QSize(panel_w - 4, THUMB_H + 22))
        for i in range(n):
            pix = self._render_thumb(i)
            icon = QIcon(pix)
            icon.addPixmap(pix, QIcon.Mode.Selected)      # χωρίς μπλε απόχρωση στην επιλογή
            icon.addPixmap(pix, QIcon.Mode.Active)
            item = QListWidgetItem(icon, f"  {i + 1} / {n}")
            item.setSizeHint(QSize(panel_w - 4, THUMB_H + 22))
            item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom)
            self._list.addItem(item)

    def _resize_panel(self, width: int) -> None:
        """Fix the panel width and announce a change."""
        if self.width() != width:
            self.setFixedWidth(width)
            self.updateGeometry()
            self.width_changed.emit(width)

    def _render_thumb(self, idx: int) -> QPixmap:
        """Render page ``idx`` at ``THUMB_H`` pixels high."""
        page = self.document.fitz_doc[idx]
        zoom = THUMB_H / max(page.rect.height, 1)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        image = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
        return QPixmap.fromImage(image.copy())

    # ------------------------------------------------------------------ click / drag
    def _on_click(self, item: QListWidgetItem) -> None:
        row = self._list.row(item)
        self.page_selected.emit(row)
        widgets = getattr(self.viewer, "_page_widgets", None)
        if widgets and 0 <= row < len(widgets):
            self.viewer.ensureWidgetVisible(widgets[row], 0, 20)

    def _start_drag(self, src: int) -> None:
        item = self._list.item(src)
        if item is None:
            return
        mime = QMimeData()
        mime.setData(_MIME_ROW, str(src).encode())
        drag = QDrag(self)
        drag.setMimeData(mime)
        pixmap = item.icon().pixmap(self._list.iconSize())
        if not pixmap.isNull():
            drag.setPixmap(pixmap)
            drag.setHotSpot(QPoint(pixmap.width() // 2, pixmap.height() // 2))
        drag.exec(Qt.DropAction.MoveAction)
        self._drop_line.hide()
        self._insert_row = -1

    @staticmethod
    def _is_pdf(mime: QMimeData) -> bool:
        if not mime.hasUrls():
            return False
        return any(u.isLocalFile() and u.toLocalFile().lower().endswith(".pdf") for u in mime.urls())

    @staticmethod
    def _can_accept(mime: QMimeData) -> bool:
        return mime.hasFormat(_MIME_ROW) or ThumbnailPanel._is_pdf(mime)

    def dragEnterEvent(self, event) -> None:  # noqa: N802
        if self._can_accept(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event) -> None:  # noqa: N802
        if self._can_accept(event.mimeData()):
            ins = self._ins_pos(event.position().toPoint())
            self._insert_row = ins
            self._update_line(ins)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        self._drop_line.hide()
        self._insert_row = -1
        event.accept()

    def dropEvent(self, event) -> None:  # noqa: N802
        ins = self._insert_row
        self._drop_line.hide()
        self._insert_row = -1
        mime = event.mimeData()
        if mime.hasFormat(_MIME_ROW):
            try:
                src = int(bytes(mime.data(_MIME_ROW)).decode())
            except ValueError:
                event.ignore()
                return
            event.acceptProposedAction()
            if ins >= 0 and ins != src and ins != src + 1:
                QTimer.singleShot(0, lambda: self._apply_move(src, ins))
        elif self._is_pdf(mime):
            path = next(
                (u.toLocalFile() for u in mime.urls()
                 if u.isLocalFile() and u.toLocalFile().lower().endswith(".pdf")),
                None,
            )
            if path is None:
                event.ignore()
                return
            event.acceptProposedAction()
            at = ins if ins >= 0 else self._list.count()
            QTimer.singleShot(0, lambda: self._on_pdf_insert(path, at))
        else:
            event.ignore()

    def _ins_pos(self, panel_pt: QPoint) -> int:
        """Insertion index for a point in panel coordinates."""
        in_list = self._list.mapFromParent(panel_pt)
        pt = self._list.viewport().mapFromParent(in_list)
        for i in range(self._list.count()):
            rect = self._list.visualItemRect(self._list.item(i))
            if rect.center().y() > pt.y():
                return i
        return self._list.count()

    def _update_line(self, ins: int) -> None:
        count = self._list.count()
        if count == 0:
            return
        if ins < count:
            y = self._list.visualItemRect(self._list.item(ins)).top()
        else:
            y = self._list.visualItemRect(self._list.item(count - 1)).bottom()
        self._drop_line.show_at(y)

    # ------------------------------------------------------------------ operations
    def _apply_move(self, src: int, ins: int) -> None:
        if not self._is_open():
            return
        n = self._page_count()
        # PyMuPDF: move_page(src, to) τοποθετεί τη σελίδα ΠΡΙΝ από την αρχική σελίδα `to` (-1 = στο τέλος).
        to = -1 if ins >= n else ins
        landed = n - 1 if to == -1 else (ins - 1 if ins > src else ins)
        self.document.checkpoint()
        self.document.fitz_doc.move_page(src, to)
        self.document.changed.emit()
        self._select_rows([landed])

    def _on_pdf_insert(self, path: str, insert_before: int) -> None:
        if not self._is_open():
            self.open_pdf_requested.emit(path)
            return
        try:
            src = pymupdf.open(path)
        except Exception as e:  # noqa: BLE001
            show_error(self, _tr("error_title"), _tr("open_failed", e))
            return
        n_before = self._page_count()
        self.document.checkpoint()
        at = insert_before if insert_before < n_before else -1
        try:
            self.document.fitz_doc.insert_pdf(src, start_at=at)
        finally:
            src.close()
        self.document.changed.emit()
        self._select_rows([insert_before if insert_before < n_before else n_before])

    def _selected_rows(self) -> list[int]:
        return sorted({self._list.row(i) for i in self._list.selectedItems()})

    def _select_rows(self, rows: list[int]) -> None:
        self._list.clearSelection()
        valid = [r for r in rows if 0 <= r < self._list.count()]
        for r in valid:
            self._list.item(r).setSelected(True)
        if valid:
            self._list.setCurrentItem(self._list.item(valid[0]),
                                      QItemSelectionModel.SelectionFlag.NoUpdate)

    # ------------------------------------------------------------------ context menu
    def _build_menu(self, rows: list[int]) -> QMenu:
        """Build the context menu for the selected ``rows`` (without executing it)."""
        n = self._page_count()
        many = len(rows) > 1
        k = len(rows)
        row = rows[0]
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background: #2D2D2D; color: #F0F0F0; border: 1px solid #3A3A3A; }"
            "QMenu::item { padding: 4px 20px; }"
            f"QMenu::item:selected {{ background: #3A3A3A; color: {ACCENT}; }}"
            "QMenu::item:disabled { color: #777777; }"
            "QMenu::separator { height: 1px; background: #3A3A3A; margin: 3px 0; }"
        )

        def add(text: str, slot, enabled: bool = True) -> QAction:
            act = menu.addAction(text)
            act.setEnabled(enabled)
            act.triggered.connect(lambda _checked=False: slot())
            return act

        up_text = _tr("up_many", k) if many else _tr("up_one", row + 1, row, n)
        down_text = _tr("down_many", k) if many else _tr("down_one", row + 1, row + 2, n)
        add(up_text, lambda: self._move_selection(rows, -1), rows[0] > 0)
        add(down_text, lambda: self._move_selection(rows, 1), rows[-1] < n - 1)
        menu.addSeparator()
        suffix = _tr("n_pages", k) if many else ""
        add(_tr("rot_r") + suffix, lambda: self._rotate(rows, 90))
        add(_tr("rot_l") + suffix, lambda: self._rotate(rows, -90))
        menu.addSeparator()
        add(_tr("dup_many", k) if many else _tr("dup_one", row + 1), lambda: self._duplicate(rows))
        add(_tr("ext_many", k) if many else _tr("ext_one", row + 1), lambda: self._extract(rows))
        menu.addSeparator()
        add(_tr("del_many", k) if many else _tr("del_one", row + 1),
            lambda: self._delete(rows), len(rows) < n)
        menu.addSeparator()
        add(_tr("print_many", k) if many else _tr("print_one", row + 1),
            lambda: self._print_selection(rows))
        return menu

    def _on_right_click(self, pos: QPoint) -> None:
        item = self._list.itemAt(pos)
        if item is None:
            return
        if not item.isSelected():
            self._list.clearSelection()
            item.setSelected(True)
            self._list.setCurrentItem(item, QItemSelectionModel.SelectionFlag.NoUpdate)
        rows = self._selected_rows()
        if not rows:
            return
        menu = self._build_menu(rows)
        menu.exec(self._list.viewport().mapToGlobal(pos))

    def _move_selection(self, rows: list[int], delta: int) -> None:
        rows = sorted(rows)
        n = self._page_count()
        if not rows or (delta < 0 and rows[0] <= 0) or (delta > 0 and rows[-1] >= n - 1):
            return
        self.document.checkpoint()
        fdoc = self.document.fitz_doc
        for r in (rows if delta < 0 else reversed(rows)):
            dst = r + delta
            to = dst if dst < r else (dst + 1 if dst + 1 < n else -1)
            fdoc.move_page(r, to)
        self.document.changed.emit()
        self._select_rows([r + delta for r in rows])

    def _rotate(self, rows: list[int], angle: int) -> None:
        doc = self.document
        doc.checkpoint()
        rotate_pages(doc.fitz_doc, angle, list(rows))
        doc.changed.emit()
        self._select_rows(rows)

    def _duplicate(self, rows: list[int]) -> None:
        rows = sorted(rows)
        fdoc = self.document.fitz_doc
        self.document.checkpoint()
        tmp = pymupdf.open()
        try:
            for i in rows:
                tmp.insert_pdf(fdoc, from_page=i, to_page=i)
            at = rows[-1] + 1
            fdoc.insert_pdf(tmp, start_at=at if at < len(fdoc) else -1)
        finally:
            tmp.close()
        self.document.changed.emit()
        self._select_rows(list(range(at, at + len(rows))))

    def _delete(self, rows: list[int]) -> None:
        if len(rows) >= self._page_count():
            show_error(self, _tr("delete_title"), _tr("delete_all"))
            return
        self.document.checkpoint()
        for r in sorted(rows, reverse=True):
            self.document.fitz_doc.delete_page(r)
        self.document.changed.emit()

    def _extract(self, rows: list[int]) -> None:
        path, _flt = QFileDialog.getSaveFileName(self, _tr("extract_title"), "", "PDF (*.pdf)")
        if not path:
            return
        try:
            path = ensure_suffix(path, ".pdf")
            out = extract_pages(self.document.fitz_doc, rows)
            try:
                out.save(path)
            finally:
                out.close()
            show_info(self, _tr("extract_title"), _tr("extract_done", len(rows), path))
        except Exception as e:  # noqa: BLE001
            show_error(self, _tr("error_title"), str(e))

    def _print_selection(self, rows: list[int]) -> None:
        from pdf_tsopy.ui.print_dialog import print_document

        print_document(self.document, self, initial_pages=rows)
