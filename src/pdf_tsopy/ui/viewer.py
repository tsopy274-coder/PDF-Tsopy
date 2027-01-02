# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Προβολέας PDF: κύλιση σελίδων, επιλογή κειμένου, σχεδίαση, περιοχές, ζουμ."""

from __future__ import annotations

import math
import os
import webbrowser
from pathlib import Path

import pymupdf
from PyQt6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QCursor,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)
from PyQt6.QtWidgets import (
    QApplication,
    QLabel,
    QMenu,
    QMessageBox,
    QScrollArea,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from pdf_tsopy.core.document import Document

ACCENT = "#6BBF4E"
PAGE_MARGIN = 24
PAGE_SPACING = 12
_ZOOM_LEVELS = [0.25, 0.33, 0.50, 0.67, 0.75, 1.00, 1.25, 1.50, 2.00, 3.00, 4.00]

_PAGE_STYLE = "background: white; border: 1px solid #3A3A3A; border-radius: 2px;"


class _PageLabel(QLabel):
    """Μία σελίδα PDF: εμφάνιση, επιλογή κειμένου, σύνδεσμοι, σχεδίαση, περιοχές."""

    goto_page = pyqtSignal(int)
    open_pdf = pyqtSignal(str)
    text_selected = pyqtSignal(int, list)
    draw_finished = pyqtSignal(int, str, list)
    image_action = pyqtSignal(int, int, str)
    text_action = pyqtSignal(int, list, str)
    region_selected = pyqtSignal(int, str, tuple)

    # Στυλ του μενού δεξιού κλικ
    _MENU_STYLE = (
        "QMenu { background-color: #1F2733; color: #F0F0F0; border: 1px solid #3A3A3A; }"
        "QMenu::item { padding: 4px 24px; }"
        "QMenu::item:selected { background-color: #3A5A8C; }"
        "QMenu::item:disabled { color: #777777; }"
        "QMenu::separator { height: 1px; background: #3A3A3A; margin: 4px 8px; }"
    )

    # Κείμενα του μενού κειμένου ανά γλώσσα
    _TEXT_MENU = {
        "el": {
            "copy": "Αντιγραφή",
            "all": "Επιλογή όλου του κειμένου της σελίδας",
            "highlight": "Επισήμανση",
            "underline": "Υπογράμμιση",
            "strikeout": "Διαγραφή (γραμμή)",
            "erase": "Απαλοιφή (σβήσιμο κειμένου)",
            "blackout": "Μαύρισμα κειμένου",
        },
        "en": {
            "copy": "Copy",
            "all": "Select all text on this page",
            "highlight": "Highlight",
            "underline": "Underline",
            "strikeout": "Strike out",
            "erase": "Erase text",
            "blackout": "Black out text",
        },
        "fr": {
            "copy": "Copier",
            "all": "Sélectionner tout le texte de la page",
            "highlight": "Surligner",
            "underline": "Souligner",
            "strikeout": "Barrer",
            "erase": "Effacer le texte",
            "blackout": "Noircir le texte",
        },
        "de": {
            "copy": "Kopieren",
            "all": "Gesamten Text der Seite auswählen",
            "highlight": "Hervorheben",
            "underline": "Unterstreichen",
            "strikeout": "Durchstreichen",
            "erase": "Text löschen",
            "blackout": "Text schwärzen",
        },
        "it": {
            'copy': "Copia",
            'all': "Seleziona tutto il testo di questa pagina",
            'highlight': "Evidenzia",
            'underline': "Sottolinea",
            'strikeout': "Barra",
            'erase': "Cancella testo",
            'blackout': "Copri il testo di nero",
        },
        "es": {
            'copy': "Copiar",
            'all': "Seleccionar todo el texto de esta página",
            'highlight': "Resaltar",
            'underline': "Subrayar",
            'strikeout': "Tachar",
            'erase': "Borrar texto",
            'blackout': "Tapar el texto en negro",
        },
    }

    def __init__(self, fitz_page, zoom, pixmap, doc_path=None, page_index=0):
        super().__init__()
        self._fitz_page = fitz_page
        self._zoom = zoom
        self._doc_path = doc_path
        self._page_index = page_index
        # Επιλογή κειμένου
        self._sel_start = None
        self._sel_rect = None
        self._dragging = False
        self._search_rects = []
        # Σχεδίαση
        self._draw_kind = None
        self._draw_color = (0.9, 0.1, 0.1)
        self._draw_width = 2.0
        self._draw_pts = []
        self._draw_active = False
        # Επισήμανση εικόνας και περιοχή
        self._img_hl = None
        self._region_action = None
        self._region_start = None
        self._region_rect = None

        self.setPixmap(pixmap)
        self.setFixedSize(pixmap.size())
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.ArrowCursor)

    # ---------- βοηθητικά ----------

    def _z(self) -> float:
        """Ζουμ με κάτω όριο ώστε να μην γίνεται διαίρεση με το μηδέν."""
        return max(self._zoom, 0.01)

    def _focus_scroll_area(self):
        """Δίνει focus στον πλησιέστερο πρόγονο QScrollArea (για το Esc)."""
        w = self.parentWidget()
        while w is not None:
            if isinstance(w, QScrollArea):
                w.setFocus()
                return
            w = w.parentWidget()

    # ---------- ποντίκι ----------

    def mousePressEvent(self, event):
        pos = event.position().toPoint()
        left = event.button() == Qt.MouseButton.LeftButton
        if self._region_action:
            if left:
                self._region_start = pos
                self._region_rect = QRect(pos, QSize(0, 0))
                self.update()
            else:
                self.cancel_region()
            return
        if self._draw_kind and left:
            self._draw_begin(event)
            return
        if not left:
            super().mousePressEvent(event)
            return
        self._sel_start = pos
        self._sel_rect = None
        self._dragging = False
        self._focus_scroll_area()

    def mouseMoveEvent(self, event):
        pos = event.position().toPoint()
        if self._region_action:
            if self._region_start is not None:
                self._region_rect = QRect(self._region_start, pos).normalized()
                self.update()
            return
        if self._draw_kind:
            self._draw_move(event)
            return
        if (event.buttons() & Qt.MouseButton.LeftButton) and self._sel_start is not None:
            if (pos - self._sel_start).manhattanLength() > 5:
                self._dragging = True
                self._sel_rect = QRect(self._sel_start, pos).normalized()
                self.setCursor(Qt.CursorShape.IBeamCursor)
                self.update()
                return
        if self._link_at(pos) is not None:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)

    def mouseReleaseEvent(self, event):
        left = event.button() == Qt.MouseButton.LeftButton
        if self._region_action:
            if left and self._region_rect is not None:
                action = self._region_action
                rect = self._region_rect
                self.cancel_region()
                if rect.width() > 6 and rect.height() > 6:
                    z = self._z()
                    self.region_selected.emit(
                        self._page_index,
                        action,
                        (rect.left() / z, rect.top() / z, rect.right() / z, rect.bottom() / z),
                    )
            return
        if self._draw_kind and left:
            self._draw_end(event)
            return
        if not left:
            return
        if self._dragging and self._sel_rect is not None:
            self._emit_selection(self._sel_rect)
        else:
            link = self._link_at(event.position().toPoint())
            if link is not None:
                self._handle_link(link)
            else:
                self._sel_rect = None
                self.update()
        self._sel_start = None
        self._dragging = False

    # ---------- περιοχή ----------

    def start_region(self, action):
        """Ξεκινά την επιλογή ορθογωνίου περιοχής για την ενέργεια."""
        self._region_action = action
        self._region_start = None
        self._region_rect = None
        self.setCursor(Qt.CursorShape.CrossCursor)
        try:
            from pdf_tsopy.ui import images_dialog as _imd

            QToolTip.showText(
                QCursor.pos(),
                _imd._t("Tracez un rectangle autour de la zone (Échap pour annuler)"),
            )
        except Exception:
            pass

    def cancel_region(self):
        """Ακυρώνει την επιλογή περιοχής."""
        self._region_action = None
        self._region_start = None
        self._region_rect = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()

    # ---------- σύνδεσμοι ----------

    def _link_at(self, pos):
        """Ο πρώτος σύνδεσμος της σελίδας κάτω από το σημείο (px), αλλιώς None."""
        z = self._z()
        pt = pymupdf.Point(pos.x() / z, pos.y() / z)
        for link in self._fitz_page.get_links():
            if pymupdf.Rect(link["from"]).contains(pt):
                return link
        return None

    def _handle_link(self, link):
        kind = link.get("kind")
        if kind == pymupdf.LINK_URI:
            uri = link.get("uri")
            if uri:
                self._confirm_and_open_uri(uri)
        elif kind == pymupdf.LINK_GOTOR:
            file = link.get("file")
            if not file:
                return
            if self._doc_path:
                target = Path(self._doc_path).parent / file
            else:
                target = Path(file).resolve()
            if target.exists():
                self.open_pdf.emit(str(target))
            else:
                self._open_with_system(str(target))
        elif kind == pymupdf.LINK_GOTO:
            self.goto_page.emit(int(link.get("page", 0)))
        elif kind == pymupdf.LINK_LAUNCH:
            file = link.get("file")
            if file:
                self._confirm_and_launch(file)

    def _confirm_and_launch(self, path):
        """Ζητά επιβεβαίωση πριν ανοίξει εξωτερικό αρχείο."""
        answer = QMessageBox.warning(
            self,
            self.tr("Ouverture d'un fichier externe"),
            self.tr(
                "Ce document PDF demande à ouvrir :\n\n{0}\n\n"
                "N'acceptez que si vous faites confiance à ce document."
            ).format(path),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._open_with_system(path)

    def _confirm_and_open_uri(self, uri):
        """Ζητά επιβεβαίωση πριν ανοίξει σύνδεσμο στον browser."""
        answer = QMessageBox.question(
            self,
            self.tr("Ouverture d'un lien Internet"),
            self.tr(
                "Ce document PDF contient un lien vers :\n\n{0}\n\nL'ouvrir dans votre navigateur ?"
            ).format(uri),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            webbrowser.open(uri)

    @staticmethod
    def _open_with_system(path):
        """Άνοιγμα με την προεπιλεγμένη εφαρμογή (μόνο Windows)."""
        try:
            os.startfile(path)  # type: ignore[attr-defined]
        except Exception:
            pass

    # ---------- επιλογή κειμένου ----------

    def _emit_selection(self, rect):
        z = self._z()
        pr = pymupdf.Rect(
            rect.x() / z,
            rect.y() / z,
            (rect.x() + rect.width()) / z,
            (rect.y() + rect.height()) / z,
        )
        words = [w for w in self._fitz_page.get_text("words") if pymupdf.Rect(w[:4]).intersects(pr)]
        if words:
            self.text_selected.emit(self._page_index, [pymupdf.Rect(w[:4]).quad for w in words])

    def _words_sorted(self):
        return self._fitz_page.get_text("words", sort=True)

    def _selected_words(self, pos):
        """Λέξεις της επιλογής, αλλιώς η λέξη κάτω από τον δείκτη."""
        z = self._z()
        words = self._words_sorted()
        if self._sel_rect is not None and not self._sel_rect.isNull():
            r = self._sel_rect
            pr = pymupdf.Rect(
                r.x() / z, r.y() / z, (r.x() + r.width()) / z, (r.y() + r.height()) / z
            )
            found = [w for w in words if pymupdf.Rect(w[:4]).intersects(pr)]
            if found:
                return found
        pt = pymupdf.Point(pos.x() / z, pos.y() / z)
        for w in words:
            if pymupdf.Rect(w[:4]).contains(pt):
                return [w]
        return []

    # ---------- μενού δεξιού κλικ κειμένου ----------

    def contextMenuEvent(self, event):
        if self._draw_kind or self._region_action:
            return
        try:
            words = self._selected_words(event.pos())
        except Exception:
            words = []
        if not words:
            self._image_context_menu(event)
            return
        try:
            from pdf_tsopy.i18n import get_language

            lang = get_language()
        except Exception:
            lang = "en"
        txt = self._TEXT_MENU.get(lang, self._TEXT_MENU["en"])

        menu = QMenu(self)
        menu.setStyleSheet(self._MENU_STYLE)
        a_copy = menu.addAction(txt["copy"])
        menu.addSeparator()
        a_hl = menu.addAction(txt["highlight"])
        a_ul = menu.addAction(txt["underline"])
        a_so = menu.addAction(txt["strikeout"])
        menu.addSeparator()
        a_er = menu.addAction(txt["erase"])
        a_bo = menu.addAction(txt["blackout"])
        menu.addSeparator()
        a_all = menu.addAction(txt["all"])

        chosen = menu.exec(event.globalPos())
        if chosen is None:
            return
        kinds = {a_hl: "highlight", a_ul: "underline", a_so: "strikeout", a_er: "erase", a_bo: "blackout"}
        if chosen == a_copy:
            text = ""
            prev = None
            for i, w in enumerate(words):
                key = (w[5], w[6])
                if i > 0:
                    text += " " if key == prev else "\n"
                text += w[4]
                prev = key
            QApplication.clipboard().setText(text)
        elif chosen == a_all:
            self._sel_rect = self.rect()
            self.update()
            self._emit_selection(self._sel_rect)
        elif chosen in kinds:
            self.text_action.emit(
                self._page_index, [pymupdf.Rect(w[:4]).quad for w in words], kinds[chosen]
            )
        else:
            return
        event.accept()

    # ---------- μενού εικόνας ----------

    def _image_context_menu(self, event):
        try:
            if self._draw_kind:
                return
            from pdf_tsopy.operations.image_edit import list_page_images
            from pdf_tsopy.ui import images_dialog as _imd

            z = self._z()
            page = self._fitz_page
            pt = pymupdf.Point(event.pos().x() / z, event.pos().y() / z)
            hits = []
            for im in list_page_images(page.parent, self._page_index):
                r = (pymupdf.Rect(im["bbox"]) * page.rotation_matrix).normalize()
                if r.contains(pt):
                    hits.append((r, im))
            if not hits:
                return
            r, im = min(hits, key=lambda h: h[0].get_area())
            self._img_hl = QRect(int(r.x0 * z), int(r.y0 * z), int(r.width * z), int(r.height * z))
            self.update()

            menu = QMenu(self)
            menu.setStyleSheet(self._MENU_STYLE)
            zone = {}
            if r.get_area() >= 0.8 * page.rect.get_area():
                zone[menu.addAction(_imd._t("Exporter une zone…"))] = "export"
                zone[menu.addAction(_imd._t("Effacer une zone"))] = "erase"
                zone[menu.addAction(_imd._t("Placer une image dans la zone…"))] = "place"
                menu.addSeparator()
            a_rep = menu.addAction(_imd._t("Remplacer…"))
            a_del = menu.addAction(_imd._t("Supprimer"))
            a_exp = menu.addAction(_imd._t("Exporter…"))

            chosen = menu.exec(event.globalPos())
            self._img_hl = None
            self.update()
            if chosen is not None:
                xref = im["xref"]
                if chosen in zone:
                    self.start_region(zone[chosen])
                elif chosen == a_rep:
                    self.image_action.emit(self._page_index, xref, "replace")
                elif chosen == a_del:
                    self.image_action.emit(self._page_index, xref, "delete")
                elif chosen == a_exp:
                    self.image_action.emit(self._page_index, xref, "export")
            event.accept()
        except Exception:
            self._img_hl = None

    # ---------- σχεδίαση ----------

    def set_draw_mode(self, kind, color=(0.9, 0.1, 0.1), width=2.0):
        """Ορίζει το είδος σχεδίασης (None = απενεργοποίηση)."""
        self._draw_kind = kind
        self._draw_color = tuple(color)
        self._draw_width = float(width)
        self._draw_pts = []
        self._draw_active = False
        self.setCursor(Qt.CursorShape.CrossCursor if kind else Qt.CursorShape.ArrowCursor)
        self.update()

    def _draw_point(self, event):
        """Θέση του event κομμένη στα όρια του widget."""
        p = event.position()
        x = min(max(p.x(), 0.0), float(self.width()))
        y = min(max(p.y(), 0.0), float(self.height()))
        return (float(x), float(y))

    def _draw_constrain(self, start, pt, event):
        """Περιορισμός με Shift: τετράγωνο ή γωνίες 45°."""
        if not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            return pt
        sx, sy = start
        dx, dy = pt[0] - sx, pt[1] - sy
        if self._draw_kind in ("rect", "ellipse", "triangle", "star"):
            d = max(abs(dx), abs(dy))
            return (sx + math.copysign(d, dx or 1), sy + math.copysign(d, dy or 1))
        if self._draw_kind in ("line", "arrow"):
            length = math.hypot(dx, dy)
            step = math.pi / 4
            ang = round(math.atan2(dy, dx) / step) * step
            return (sx + length * math.cos(ang), sy + length * math.sin(ang))
        return pt

    def _draw_begin(self, event):
        self._draw_active = True
        self._draw_pts = [self._draw_point(event)]
        self._focus_scroll_area()
        self.update()

    def _draw_move(self, event):
        if not self._draw_active:
            return
        pt = self._draw_point(event)
        if self._draw_kind == "pencil":
            if self._draw_pts:
                lx, ly = self._draw_pts[-1]
                if (pt[0] - lx) ** 2 + (pt[1] - ly) ** 2 >= 4:
                    self._draw_pts.append(pt)
            else:
                self._draw_pts.append(pt)
        elif self._draw_pts:
            start = self._draw_pts[0]
            self._draw_pts = [start, self._draw_constrain(start, pt, event)]
        self.update()

    def _draw_end(self, event):
        if not self._draw_active:
            return
        self._draw_move(event)
        self._draw_active = False
        kind = self._draw_kind
        pts = self._draw_pts
        self._draw_pts = []
        self.update()
        if not kind or not pts:
            return
        if kind != "pencil":
            if len(pts) < 2:
                return
            (x0, y0), (x1, y1) = pts[0], pts[-1]
            if (x1 - x0) ** 2 + (y1 - y0) ** 2 < 9:
                return
        z = self._z()
        self.draw_finished.emit(self._page_index, kind, [(x / z, y / z) for x, y in pts])

    # ---------- αναζήτηση / ζωγραφική ----------

    def set_search_rects(self, rects):
        """Αποτελέσματα αναζήτησης (pymupdf.Rect σε συντεταγμένες PDF)."""
        self._search_rects = list(rects)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        z = self._z()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        try:
            # (1) αποτελέσματα αναζήτησης
            for r in self._search_rects:
                qr = QRect(int(r.x0 * z), int(r.y0 * z), int((r.x1 - r.x0) * z), int((r.y1 - r.y0) * z))
                p.setPen(QPen(QColor(255, 160, 0), 1))
                p.setBrush(QColor(255, 200, 0, 120))
                p.drawRect(qr)
            # (2) επιλογή κειμένου
            if self._sel_rect is not None:
                p.setPen(QPen(QColor(107, 191, 78), 1))
                p.setBrush(QColor(107, 191, 78, 60))
                p.drawRect(self._sel_rect)
            # (3) περιοχή
            if self._region_action and self._region_rect is not None:
                pen = QPen(QColor(255, 120, 0), 2)
                pen.setStyle(Qt.PenStyle.DashLine)
                p.setPen(pen)
                p.setBrush(QColor(255, 120, 0, 40))
                p.drawRect(self._region_rect)
            # (4) επισήμανση εικόνας
            if self._img_hl is not None:
                p.setPen(QPen(QColor(30, 144, 255), 2))
                p.setBrush(QColor(30, 144, 255, 40))
                p.drawRect(self._img_hl)
            # (5) προεπισκόπηση σχεδίασης
            if self._draw_kind and self._draw_pts:
                self._paint_draw_preview(p, z)
        finally:
            p.end()

    def _paint_draw_preview(self, p, z):
        pen = QPen(QColor.fromRgbF(*self._draw_color))
        pen.setWidthF(max(1.0, self._draw_width * z))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        kind = self._draw_kind
        pts = [QPointF(x, y) for x, y in self._draw_pts]
        if kind == "pencil":
            if len(pts) == 1:
                p.drawPoint(pts[0])
            else:
                path = QPainterPath(pts[0])
                for q in pts[1:]:
                    path.lineTo(q)
                p.drawPath(path)
            return
        if len(pts) < 2:
            return
        a, b = pts[0], pts[-1]
        if kind in ("line", "arrow"):
            p.drawLine(a, b)
            if kind == "arrow":
                length = max(8.0, 4 * self._draw_width * z)
                back = math.atan2(a.y() - b.y(), a.x() - b.x())
                for off in (0.45, -0.45):
                    ang = back + off
                    p.drawLine(b, QPointF(b.x() + length * math.cos(ang), b.y() + length * math.sin(ang)))
        elif kind == "rect":
            p.drawRect(QRectF(a, b).normalized())
        elif kind == "ellipse":
            p.drawEllipse(QRectF(a, b).normalized())
        elif kind in ("triangle", "star"):
            from pdf_tsopy.operations.draw_ext import view_polygon

            try:
                poly = view_polygon(kind, (a.x(), a.y()), (b.x(), b.y()))
                p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in poly]))
            except ValueError:
                pass


class _WelcomePage(QWidget):
    """Αρχική σελίδα όταν δεν υπάρχει ανοιχτό έγγραφο."""

    open_requested = pyqtSignal()

    def paintEvent(self, event):
        from PyQt6.QtGui import QFont

        p = QPainter(self)
        p.fillRect(self.rect(), QColor(__import__("pdf_tsopy.theme", fromlist=["color"]).color("#1E1E1E")))
        cx = self.width() // 2
        cy = self.height() // 2 - 40
        try:
            from pdf_tsopy.utils import resource_path

            logo = QPixmap(str(resource_path("assets/logo/PDF-by-tsopy.png")))
            if not logo.isNull():
                logo = logo.scaled(
                    160,
                    160,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                p.drawPixmap(cx - logo.width() // 2, cy - logo.height() // 2, logo)
        except Exception:
            pass
        p.setPen(QColor("#AAAAAA"))
        p.setFont(QFont("Segoe UI", 13))
        p.drawText(
            self.rect().adjusted(0, cy + 90, 0, 0),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
            self.tr("Glissez un PDF ici ou utilisez  Fichier › Ouvrir"),
        )
        p.end()

    def mousePressEvent(self, event):
        self.open_requested.emit()


class PdfViewer(QScrollArea):
    """Κύλιση όλων των σελίδων του εγγράφου με ζουμ και λειτουργίες επεξεργασίας."""

    zoom_changed = pyqtSignal(float)
    open_pdf_requested = pyqtSignal(str)
    text_selected = pyqtSignal(int, list)
    text_action = pyqtSignal(int, list, str)
    draw_finished = pyqtSignal(int, str, list)
    draw_mode_changed = pyqtSignal(object)

    def __init__(self, document: Document):
        super().__init__()
        self.document = document
        self.zoom = 1.0
        self._edit_mode = False
        self._page_widgets = []
        self._draw_kind = None
        self._draw_color = (0.9, 0.1, 0.1)
        self._draw_width = 2.0

        self._welcome = _WelcomePage()
        self._pages_widget = QWidget()
        self._pages_layout = QVBoxLayout(self._pages_widget)
        self._pages_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._pages_layout.setSpacing(PAGE_SPACING)
        self._pages_layout.setContentsMargins(PAGE_MARGIN, PAGE_MARGIN, PAGE_MARGIN, PAGE_MARGIN)

        self._stack = QWidget()
        stack_layout = QVBoxLayout(self._stack)
        stack_layout.setContentsMargins(0, 0, 0, 0)
        stack_layout.addWidget(self._welcome)
        stack_layout.addWidget(self._pages_widget)

        self.setWidget(self._stack)
        self.setWidgetResizable(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("QScrollArea { border: none; background: #1E1E1E; }")
        self.viewport().setCursor(Qt.CursorShape.ArrowCursor)

        document.changed.connect(self._on_doc_changed)
        self.refresh()

    def _on_doc_changed(self):
        self._edit_mode = False
        self.refresh()

    def _labels(self):
        return [w for w in self._page_widgets if isinstance(w, _PageLabel)]

    def refresh(self):
        """Ξαναχτίζει όλες τις σελίδες με το τρέχον ζουμ."""
        self._page_widgets.clear()
        while self._pages_layout.count():
            item = self._pages_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.deleteLater()
        if not self.document.is_open:
            self._welcome.show()
            self._pages_widget.hide()
            return
        self._welcome.hide()
        self._pages_widget.show()
        fdoc = self.document.fitz_doc
        for n in range(fdoc.page_count):
            label = _PageLabel(
                fdoc[n], self.zoom, self.document.render_page(n, self.zoom), self.document.path, n
            )
            label.setStyleSheet(_PAGE_STYLE)
            label.goto_page.connect(self._scroll_to_page)
            label.open_pdf.connect(self._request_open_pdf)
            label.text_selected.connect(self.text_selected)
            label.text_action.connect(self.text_action)
            label.draw_finished.connect(self.draw_finished)
            label.image_action.connect(self._on_image_action)
            label.region_selected.connect(self._on_region_selected)
            label.set_draw_mode(self._draw_kind, self._draw_color, self._draw_width)
            self._pages_layout.addWidget(label, 0, Qt.AlignmentFlag.AlignHCenter)
            self._page_widgets.append(label)

    # ---------- λειτουργία επεξεργασίας ----------

    def enter_edit_mode(self, blocks_by_page) -> bool:
        """Αντικαθιστά τις σελίδες με blocks από PageEditWidget."""
        if not self.document.is_open or not any(blocks_by_page.values()):
            return False
        from pdf_tsopy.ui.page_edit_widget import PageEditWidget

        for n, blocks in blocks_by_page.items():
            if not blocks:
                continue
            if n >= len(self._page_widgets):
                break
            old = self._page_widgets[n]
            idx = self._pages_layout.indexOf(old)
            new = PageEditWidget(
                pixmap=self.document.render_page(n, self.zoom),
                blocks=blocks,
                zoom=self.zoom,
                doc=self.document.fitz_doc,
                page_index=n,
                page_origin=(0, 0),
            )
            new.setStyleSheet(_PAGE_STYLE)
            self._pages_layout.removeWidget(old)
            old.hide()
            old.deleteLater()
            self._pages_layout.insertWidget(idx, new, 0, Qt.AlignmentFlag.AlignHCenter)
            self._page_widgets[n] = new
        self._edit_mode = True
        return True

    def exit_edit_mode(self):
        self._edit_mode = False
        self.refresh()

    @property
    def is_edit_mode(self) -> bool:
        return bool(self._edit_mode)

    def show_floating_item(self, data, page_index, on_commit, on_cancel):
        """Εμφανίζει πλωτό στοιχείο πάνω στη σελίδα."""
        if page_index >= len(self._page_widgets):
            return None
        from pdf_tsopy.ui.floating_item import FloatingItem

        item = FloatingItem(data, self.zoom, self._page_widgets[page_index])
        item.show()
        item.raise_()
        item.start_following()      # ακολουθεί τον δείκτη μέχρι το κλικ στη σελίδα

        def _committed(result):
            item.deleteLater()
            on_commit(result, page_index)

        def _cancelled():
            item.deleteLater()
            if on_cancel:
                on_cancel()

        item.committed.connect(_committed)
        item.cancelled.connect(_cancelled)
        return item

    @property
    def current_page_index(self) -> int:
        """Η σελίδα με το μεγαλύτερο ορατό ύψος στο viewport."""
        if not self._page_widgets:
            return 0
        top_v = self.verticalScrollBar().value()
        bottom_v = top_v + self.viewport().height()
        container = self.widget()
        best, best_vis = 0, None
        for i, w in enumerate(self._page_widgets):
            y = w.mapTo(container, QPoint(0, 0)).y()
            vis = min(y + w.height(), bottom_v) - max(y, top_v)
            if best_vis is None or vis > best_vis:
                best, best_vis = i, vis
        return best

    # ---------- ενέργειες περιοχής / εικόνας ----------

    def _restore_scroll(self, value):
        QTimer.singleShot(0, lambda: self.verticalScrollBar().setValue(value))

    def _on_region_selected(self, page_index, action, rect):
        if not self.document.is_open:
            return
        v = self.verticalScrollBar().value()
        if action in ("export", "erase", "place"):
            from pdf_tsopy.ui import images_dialog as _imd

            func = {
                "export": _imd.do_region_export,
                "erase": _imd.do_region_erase,
                "place": _imd.do_region_place,
            }[action]
            func(self, self.document, page_index, rect)
        # Άλλες ενέργειες (π.χ. "crop") τις διαχειρίζεται η καρτέλα που τις ζήτησε
        self._restore_scroll(v)

    def _on_image_action(self, page_index, xref, action):
        if not self.document.is_open:
            return
        v = self.verticalScrollBar().value()
        from pdf_tsopy.ui import images_dialog as _imd

        if action == "replace":
            _imd.do_replace(self, self.document, page_index, xref)
        elif action == "delete":
            _imd.do_delete(self, self.document, page_index, xref)
        elif action == "export":
            _imd.do_export(self, self.document, xref)
        self._restore_scroll(v)

    # ---------- σχεδίαση ----------

    def set_draw_mode(self, kind, color=None, width=None):
        self._draw_kind = kind
        if color is not None:
            self._draw_color = tuple(color)
        if width is not None:
            self._draw_width = float(width)
        for w in self._labels():
            w.set_draw_mode(kind, self._draw_color, self._draw_width)
        self.draw_mode_changed.emit(kind)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            for w in self._page_widgets:
                if getattr(w, "_region_action", None):
                    w.cancel_region()
            if self._draw_kind:
                self.set_draw_mode(None)
                return
        super().keyPressEvent(event)

    # ---------- επιλογή / αναζήτηση ----------

    def clear_selection(self):
        for w in self._labels():
            w._sel_rect = None
            w.update()

    def search_in_doc(self, text):
        """Αναζήτηση κειμένου σε όλες τις σελίδες: [(page_index, [Rect])]."""
        if not self.document.is_open or not text:
            self.clear_search()
            return []
        results = []
        for w in self._labels():
            rects = w._fitz_page.search_for(text)
            w.set_search_rects(rects)
            if rects:
                results.append((w._page_index, rects))
        return results

    def clear_search(self):
        for w in self._labels():
            w.set_search_rects([])

    def scroll_to_search_result(self, page_index):
        if 0 <= page_index < len(self._page_widgets):
            self.ensureWidgetVisible(self._page_widgets[page_index], 0, 50)

    def _scroll_to_page(self, page_index):
        if 0 <= page_index < len(self._page_widgets):
            self.ensureWidgetVisible(self._page_widgets[page_index], 0, 20)

    def _request_open_pdf(self, path):
        self.open_pdf_requested.emit(path)

    # ---------- ζουμ ----------

    def set_zoom(self, zoom):
        self.zoom = max(0.25, min(zoom, 4.0))
        if not self._edit_mode:
            self.refresh()

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta == 0:
                super().wheelEvent(event)
                return
            idx = min(range(len(_ZOOM_LEVELS)), key=lambda i: abs(_ZOOM_LEVELS[i] - self.zoom))
            idx += 1 if delta > 0 else -1
            idx = max(0, min(idx, len(_ZOOM_LEVELS) - 1))
            new = _ZOOM_LEVELS[idx]
            if new != self.zoom:
                self.zoom = new
                if not self._edit_mode:
                    self.refresh()
                self.zoom_changed.emit(self.zoom)
            event.accept()
        else:
            super().wheelEvent(event)
