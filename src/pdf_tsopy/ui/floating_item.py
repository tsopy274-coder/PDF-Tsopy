# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Floating item overlay: a text / image / stamp the user positions on a PDF page.

The widget is a transparent overlay covering its parent (the page widget).
It works in screen pixels and converts to PDF points (px / zoom) on commit.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from PyQt6.QtCore import QEvent, QObject, QPointF, QRect, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import (
    QColor, QCursor, QFont, QFontMetrics, QKeyEvent, QMouseEvent, QPainter, QPen,
    QPixmap, QPolygonF, QRegion,
)
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

try:  # η μορφοποίηση κειμένου είναι προαιρετική (π.χ. στα απομονωμένα τεστ)
    from pdf_tsopy.ui import text_format as _tf
except Exception:  # pragma: no cover
    _tf = None

ACCENT = "#6BBF4E"
HANDLE_R = 6
ROT_DIST = 28
MIN_SIZE = 40
MIN_PDF = 2.0
HANDLE_DIR = [(-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1), (0, 1), (-1, 0), (1, 0)]

_LABELS = {
    "el": ("✔ Τοποθέτηση", "🗑 Διαγραφή"),
    "en": ("✔ Place", "🗑 Delete"),
    "de": ("✔ Platzieren", "🗑 Löschen"),
    "fr": ("✔ Placer", "🗑 Supprimer"),
    "it": ("✔ Posiziona", "🗑 Elimina"),
    "es": ("✔ Colocar", "🗑 Eliminar"),
}


def _rot(x: float, y: float, angle_deg: float) -> tuple[float, float]:
    """Rotate vector (x, y) clockwise (screen coordinates) by angle_deg."""
    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def resize_geometry(center0, w0, h0, angle_deg, sx, sy, dx, dy,
                    keep_aspect=False, bounds=None, min_size=MIN_SIZE):
    """Compute the new ((cx, cy), w, h) when dragging handle (sx, sy) by (dx, dy).

    The edge/corner opposite to the handle stays fixed in parent coordinates.
    ``bounds`` is honoured only for an unrotated item.
    """
    cx0, cy0 = float(center0[0]), float(center0[1])
    ldx, ldy = _rot(dx, dy, -angle_deg)
    new_w = w0 + sx * ldx
    new_h = h0 + sy * ldy
    if keep_aspect and sx != 0 and sy != 0:
        scale = max(new_w / w0, new_h / h0)
        new_w, new_h = w0 * scale, h0 * scale

    if bounds is not None and angle_deg == 0:
        bw, bh = bounds
        if sx != 0:
            anchor = cx0 - sx * w0 / 2.0
            edge = min(max(anchor + sx * new_w, 0.0), float(bw))
            new_w = (edge - anchor) * sx
        if sy != 0:
            anchor = cy0 - sy * h0 / 2.0
            edge = min(max(anchor + sy * new_h, 0.0), float(bh))
            new_h = (edge - anchor) * sy

    if sx != 0:
        new_w = max(new_w, min_size)
    if sy != 0:
        new_h = max(new_h, min_size)

    ox, oy = _rot(sx * (new_w - w0) / 2.0, sy * (new_h - h0) / 2.0, angle_deg)
    return (cx0 + ox, cy0 + oy), new_w, new_h


def _to_color(value: Any, default: str = "#000000") -> QColor:
    """Convert an (r, g, b) float tuple or a hex string to QColor."""
    if isinstance(value, str):
        col = QColor(value)
        return col if col.isValid() else QColor(default)
    try:
        r, g, b = (max(0.0, min(1.0, float(v))) for v in list(value)[:3])
        return QColor.fromRgbF(r, g, b)
    except (TypeError, ValueError):
        return QColor(default)


def _language() -> str:
    try:
        from pdf_tsopy.i18n import get_language
        lang = get_language()
        return lang if lang in _LABELS else "el"
    except Exception:
        return "el"


class FloatingItem(QWidget):
    """Transparent overlay with a draggable / resizable / rotatable item."""

    committed = pyqtSignal(dict)
    cancelled = pyqtSignal()

    def __init__(self, data: dict, zoom: float, parent: QWidget) -> None:
        super().__init__(parent)
        self._data: dict = data
        self._zoom = float(zoom) if zoom else 1.0
        self._angle = 0.0
        self._done = False
        self._following = False
        self._pixmap: Optional[QPixmap] = None
        self._mode: Optional[str] = None
        self._handle: tuple[int, int] = (0, 0)
        self._press = QPointF()
        self._start: tuple[float, float, float, float, float] = (0, 0, 0, 0, 0)

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAutoFillBackground(False)

        pw, ph = parent.width(), parent.height()
        if pw < 10 or ph < 10:
            pw, ph = 800, 600
        self._cx, self._cy = pw / 2.0, ph / 2.0
        self._w, self._h = self._initial_size(pw)

        self._toolbar = self._build_toolbar()
        parent.installEventFilter(self)
        self.resize(parent.size() if parent.width() >= 10 else QSize(pw, ph))
        self._sync()

    # ------------------------------------------------------------- setup
    def _font(self) -> QFont:
        px = max(1, int(round(float(self._data.get("fontsize", 12)) * self._zoom)))
        if _tf is not None and self._data.get("type") == "text":
            return _tf.qfont_for(self._data, px)
        font = QFont()
        font.setPixelSize(px)
        return font

    def _text_rect_size(self) -> tuple[float, float]:
        """Διαθέσιμο πλάτος/ύψος για το κείμενο μέσα στο πλαίσιο (όπως στο paintEvent)."""
        return max(1.0, self._w - 8), max(1.0, self._h - 8)

    def _initial_size(self, pw: int) -> tuple[float, float]:
        kind = self._data.get("type")
        z = self._zoom
        if kind == "image":
            pm = QPixmap(str(self._data.get("path", "")))
            if pm.isNull():
                return 200.0, 60.0
            self._pixmap = pm
            w, h = float(pm.width()), float(pm.height())
            f = min(1.0, (300 * z) / w, (200 * z) / h)
            return max(40.0, w * f), max(40.0, h * f)
        if kind == "text":
            text = str(self._data.get("text", ""))
            fs = float(self._data.get("fontsize", 12))
            longest = max((len(line) for line in text.split("\n")), default=0)
            w = max(120.0, longest * fs * z * 0.7)
            w = max(40.0, min(w, pw - 40.0))
            fm = QFontMetrics(self._font())
            rect = fm.boundingRect(QRect(0, 0, int(max(1, w - 8)), 100000),
                                   int(Qt.TextFlag.TextWordWrap), text)
            return w, max(40.0, rect.height() + 12.0)
        if kind == "stamp":
            box = self._data.get("box_pdf")
            if box:
                return max(20.0, float(box[0]) * z), max(14.0, float(box[1]) * z)
            return 200.0, 44.0
        return 200.0, 60.0

    def _build_toolbar(self) -> QWidget:
        tb = QWidget(self)
        tb.setObjectName("fi_toolbar")
        tb.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        tb.setStyleSheet(
            "#fi_toolbar{background:#1F2733;border:1px solid #3A4457;border-radius:8px;}"
            "#fi_toolbar QWidget{background:transparent;color:#E6EAF0;}"
            "#fi_toolbar QPushButton{color:#E6EAF0;background:transparent;border:none;padding:5px 10px;}"
            "#fi_toolbar QPushButton:hover{background:#2D3748;border-radius:5px;}"
            "#fi_toolbar QComboBox,#fi_toolbar QDoubleSpinBox{background:#2A3342;color:#E6EAF0;"
            "border:1px solid #3A4457;border-radius:4px;padding:2px 4px;}"
            "#fi_toolbar QComboBox QAbstractItemView{background:#2A3342;color:#E6EAF0;"
            "selection-background-color:#3A5A8C;}")
        ok_t, del_t = _LABELS[_language()]
        outer = QVBoxLayout(tb)
        outer.setContentsMargins(6, 4, 6, 4)
        outer.setSpacing(4)
        self._format_bar = None
        if _tf is not None and self._data.get("type") == "text":
            self._format_bar = _tf.TextFormatBar(self._data, _language(), tb)
            self._format_bar.changed.connect(self._on_format_changed)
            outer.addWidget(self._format_bar)
        row = QWidget(tb)
        lay = QHBoxLayout(row)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self._btn_ok = QPushButton(ok_t, row)
        self._btn_del = QPushButton(del_t, row)
        for b in (self._btn_ok, self._btn_del):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            lay.addWidget(b)
        outer.addWidget(row)
        self._btn_ok.clicked.connect(self._commit)
        self._btn_del.clicked.connect(self._cancel)
        tb.adjustSize()
        return tb

    # ------------------------------------------------- μορφοποίηση κειμένου
    def _needed_text_height(self) -> float:
        fm = QFontMetrics(self._font())
        w, _h = self._text_rect_size()
        rect = fm.boundingRect(QRect(0, 0, int(w), 100000), int(Qt.TextFlag.TextWordWrap),
                               str(self._data.get("text", "")))
        return rect.height() + 12.0

    def _on_format_changed(self, values: dict) -> None:
        """Αλλαγή γραμματοσειράς/μεγέθους/χρώματος από τη γραμμή μορφοποίησης."""
        if _tf is None or self._done:
            return
        _tf.apply_format(self._data, **values)
        need = self._needed_text_height()
        if need > self._h:                       # το πλαίσιο μεγαλώνει ώστε να μη «κόβεται» το κείμενο
            self._h = need
        self._sync()

    def _fit_text_to_box(self) -> None:
        """Το μέγεθος του κειμένου ακολουθεί το πλαίσιο όταν αλλάζει διαστάσεις."""
        if _tf is None or self._data.get("type") != "text":
            return
        text = str(self._data.get("text", ""))
        w, h = self._text_rect_size()
        data = self._data

        def make(px: int) -> QFont:
            return _tf.qfont_for(data, px)

        px = _tf.fit_pixel_size(text, make, w, h, lo=4, hi=int(300 * self._zoom))
        pt = max(4.0, min(300.0, px / self._zoom))
        data["fontsize"] = pt
        bar = getattr(self, "_format_bar", None)
        if bar is not None:
            bar.size.blockSignals(True)
            bar.size.setValue(pt)
            bar.size.blockSignals(False)

    # ------------------------------------------- τοποθέτηση με κλικ
    @property
    def following(self) -> bool:
        """True όσο το στοιχείο ακολουθεί τον δείκτη, μέχρι να γίνει κλικ στη σελίδα."""
        return self._following

    def start_following(self) -> None:
        """Το στοιχείο ακολουθεί τον δείκτη πάνω στη σελίδα· το κλικ το «κλειδώνει» εκεί (Esc = ακύρωση)."""
        if self._done:
            return
        self._following = True
        self.setMouseTracking(True)
        parent = self.parentWidget()
        if parent is not None:
            parent.setMouseTracking(True)
            p = parent.mapFromGlobal(QCursor.pos())
            if parent.rect().contains(p):
                self._place_at(QPointF(p))
        self.setCursor(Qt.CursorShape.CrossCursor)

    def _stop_following(self) -> None:
        self._following = False
        self.unsetCursor()

    def _place_at(self, p: QPointF) -> None:
        self._cx = min(max(float(p.x()), 0.0), float(self.width()))
        self._cy = min(max(float(p.y()), 0.0), float(self.height()))
        self._sync()

    # ------------------------------------------------------------ public
    def box_size(self) -> tuple[float, float]:
        return self._w, self._h

    def _commit(self) -> None:
        if self._done:
            return
        self._done = True
        self._following = False
        w, h = max(self._w, 0.0), max(self._h, 0.0)
        z = self._zoom
        x0, y0 = (self._cx - w / 2) / z, (self._cy - h / 2) / z
        x1, y1 = (self._cx + w / 2) / z, (self._cy + h / 2) / z
        if x1 - x0 < MIN_PDF:
            m = (x0 + x1) / 2
            x0, x1 = m - MIN_PDF / 2, m + MIN_PDF / 2
        if y1 - y0 < MIN_PDF:
            m = (y0 + y1) / 2
            y0, y1 = m - MIN_PDF / 2, m + MIN_PDF / 2
        out = dict(self._data)
        out["pdf_rect"] = (float(x0), float(y0), float(x1), float(y1))
        out["angle"] = float(self._angle)
        self.committed.emit(out)

    def _cancel(self) -> None:
        if self._done:
            return
        self._done = True
        self._following = False
        self.cancelled.emit()

    # ---------------------------------------------------------- geometry
    def _to_parent(self, lx: float, ly: float) -> QPointF:
        rx, ry = _rot(lx, ly, self._angle)
        return QPointF(self._cx + rx, self._cy + ry)

    def _to_local(self, p: QPointF) -> tuple[float, float]:
        return _rot(p.x() - self._cx, p.y() - self._cy, -self._angle)

    def _handle_points(self) -> list[QPointF]:
        return [self._to_parent(sx * self._w / 2, sy * self._h / 2) for sx, sy in HANDLE_DIR]

    def _rot_point(self) -> QPointF:
        return self._to_parent(0, -self._h / 2 - ROT_DIST)

    def _corners(self) -> list[QPointF]:
        hw, hh = self._w / 2, self._h / 2
        return [self._to_parent(x, y) for x, y in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]

    def _hit(self, p: QPointF) -> tuple[str, tuple[int, int]]:
        tol = HANDLE_R + 3
        rp = self._rot_point()
        if math.hypot(p.x() - rp.x(), p.y() - rp.y()) <= tol:
            return "rotate", (0, 0)
        for d, hp in zip(HANDLE_DIR, self._handle_points()):
            if math.hypot(p.x() - hp.x(), p.y() - hp.y()) <= tol:
                return "resize", d
        lx, ly = self._to_local(p)
        if abs(lx) <= self._w / 2 and abs(ly) <= self._h / 2:
            return "move", (0, 0)
        return "", (0, 0)

    def _bbox(self) -> QRectF:
        poly = QPolygonF(self._corners())
        return poly.boundingRect()

    def _sync(self) -> None:
        """Reposition the toolbar, refresh mask and repaint."""
        pw, ph = self.width(), self.height()
        bb = self._bbox()
        tb = self._toolbar
        tb.adjustSize()
        tw, th = tb.width(), tb.height()
        x = bb.center().x() - tw / 2
        y = bb.bottom() + HANDLE_R + 6
        if y + th > ph:
            y = bb.top() - ROT_DIST - HANDLE_R - th - 6
        x = max(0.0, min(x, pw - tw))
        y = max(0.0, min(y, ph - th))
        tb.move(int(x), int(y))

        pts = self._corners() + self._handle_points() + [self._rot_point()]
        box = QPolygonF(pts).boundingRect().adjusted(-HANDLE_R - 3, -HANDLE_R - 3,
                                                     HANDLE_R + 3, HANDLE_R + 3)
        region = QRegion(box.toAlignedRect()).united(QRegion(tb.geometry()))
        self.setMask(region)
        self.update()

    # ------------------------------------------------------------ events
    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if obj is self.parentWidget():
            et = event.type()
            if et == QEvent.Type.Resize:
                self.resize(self.parentWidget().size())
                self._sync()
            elif self._following and not self._done:
                if et == QEvent.Type.MouseMove:
                    self._place_at(event.position())
                elif (et == QEvent.Type.MouseButtonPress
                      and event.button() == Qt.MouseButton.LeftButton):
                    self._place_at(event.position())
                    self._stop_following()
                    return True          # το κλικ ανήκει στην τοποθέτηση, όχι στη σελίδα
        return False

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self.parentWidget() is not None:
            self.resize(self.parentWidget().size())
        self._sync()
        self.setFocus()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._sync()

    def mousePressEvent(self, e: QMouseEvent) -> None:
        if self._following and e.button() == Qt.MouseButton.LeftButton and not self._done:
            self._place_at(e.position())
            self._stop_following()
            self.setFocus()
            e.accept()
            return
        if e.button() != Qt.MouseButton.LeftButton or self._done:
            e.ignore()
            return
        mode, d = self._hit(e.position())
        if not mode:
            e.ignore()
            return
        self._mode, self._handle = mode, d
        self._press = e.position()
        self._start = (self._cx, self._cy, self._w, self._h, self._angle)
        self.setFocus()
        e.accept()

    def mouseMoveEvent(self, e: QMouseEvent) -> None:
        if self._following and not self._done:
            self._place_at(e.position())
            e.accept()
            return
        if self._mode is None:
            e.ignore()
            return
        shift = bool(e.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        p = e.position()
        cx0, cy0, w0, h0, a0 = self._start
        dx, dy = p.x() - self._press.x(), p.y() - self._press.y()
        if self._mode == "move":
            self._cx = min(max(cx0 + dx, 0.0), float(self.width()))
            self._cy = min(max(cy0 + dy, 0.0), float(self.height()))
        elif self._mode == "resize":
            sx, sy = self._handle
            corner = sx != 0 and sy != 0
            keep = shift or (corner and self._data.get("type") == "image")
            bounds = (self.width(), self.height()) if a0 == 0 else None
            (self._cx, self._cy), self._w, self._h = resize_geometry(
                (cx0, cy0), w0, h0, a0, sx, sy, dx, dy, keep_aspect=keep, bounds=bounds)
            self._fit_text_to_box()
        elif self._mode == "rotate":
            ang = math.degrees(math.atan2(p.y() - self._cy, p.x() - self._cx)) + 90.0
            if shift:
                ang = round(ang / 15.0) * 15.0
            ang = (ang + 180.0) % 360.0 - 180.0
            self._angle = float(ang)
        self._sync()
        e.accept()

    def mouseReleaseEvent(self, e: QMouseEvent) -> None:
        if self._mode is None:
            e.ignore()
            return
        self._mode = None
        e.accept()

    def keyPressEvent(self, e: QKeyEvent) -> None:
        if e.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Escape):
            self._cancel()
        elif e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._commit()
        else:
            super().keyPressEvent(e)

    # ------------------------------------------------------------- paint
    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing
                         | QPainter.RenderHint.TextAntialiasing
                         | QPainter.RenderHint.SmoothPixmapTransform)
        p.translate(self._cx, self._cy)
        p.rotate(self._angle)
        rect = QRectF(-self._w / 2, -self._h / 2, self._w, self._h)
        self._paint_content(p, rect)

        pen = QPen(QColor(ACCENT), 1, Qt.PenStyle.DashLine)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(rect)

        top_mid = QPointF(0, -self._h / 2)
        rot = QPointF(0, -self._h / 2 - ROT_DIST)
        p.setPen(QPen(QColor(ACCENT), 1))
        p.drawLine(top_mid, rot)
        p.setPen(QPen(QColor("white"), 1))
        p.setBrush(QColor(ACCENT))
        p.drawEllipse(rot, HANDLE_R, HANDLE_R)
        for sx, sy in HANDLE_DIR:
            p.drawEllipse(QPointF(sx * self._w / 2, sy * self._h / 2), HANDLE_R, HANDLE_R)
        p.end()

    def _paint_content(self, p: QPainter, rect: QRectF) -> None:
        kind = self._data.get("type")
        if kind == "image":
            if self._pixmap is not None:
                p.drawPixmap(rect, self._pixmap, QRectF(self._pixmap.rect()))
        elif kind == "text":
            p.setFont(self._font())
            p.setPen(_to_color(self._data.get("color", (0, 0, 0))))
            p.drawText(rect.adjusted(4, 4, -4, -4),
                       int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
                           | Qt.TextFlag.TextWordWrap),
                       str(self._data.get("text", "")))
        elif kind == "stamp" and self._data.get("preview_lines"):
            lines = [str(x) for x in self._data["preview_lines"]]
            p.setPen(QPen(QColor("#3350B3"), 1))
            p.setBrush(QColor(237, 242, 255))
            p.drawRect(rect)
            font = QFont()
            font.setPixelSize(max(1, int(round(float(self._data.get("fontsize", 11)) * self._zoom))))
            p.setFont(font)
            p.setPen(QColor("#111111"))
            p.save()
            p.setClipRect(rect)
            lh = QFontMetrics(font).lineSpacing()
            y = rect.top() + 3
            for ln in lines:
                p.drawText(QRectF(rect.left() + 4, y, rect.width() - 8, lh),
                           int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), ln)
                y += lh
            p.restore()
        elif kind == "stamp":
            col = _to_color(self._data.get("color", (0.8, 0, 0)), "#CC0000")
            p.setPen(QPen(col, 3))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(rect.adjusted(2, 2, -2, -2), 6, 6)
            font = QFont()
            font.setBold(True)
            font.setPixelSize(max(1, int(self._h * 0.55)))
            p.setFont(font)
            p.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), str(self._data.get("text", "")))
