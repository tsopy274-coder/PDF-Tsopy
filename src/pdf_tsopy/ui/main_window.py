# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Κύριο παράθυρο της εφαρμογής PDF-Tsopy."""

import sys
import tempfile
import traceback
from pathlib import Path

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTabBar, QStackedWidget,
                             QFileDialog, QMessageBox, QLabel, QSplitter, QMenuBar)
from PyQt6.QtGui import QAction, QKeySequence, QColor, QPainter, QPen, QActionGroup
from PyQt6.QtCore import Qt, QPoint, QEvent, QSettings, QThread, pyqtSignal

from pdf_tsopy import tls_fix  # noqa (παρενέργεια)
from pdf_tsopy import pymupdf_compat  # noqa (παρενέργεια)
from pdf_tsopy.ui.title_bar import TitleBar
from pdf_tsopy.ui.tabs.tab_afficher import TabAfficher
from pdf_tsopy.ui.tabs.tab_modifier import TabModifier
from pdf_tsopy.ui.legacy_buttons import restyle_legacy_buttons
from pdf_tsopy.ui.tabs import modifier_patch as _modifier_patch
_modifier_patch.install(TabModifier)
from pdf_tsopy.ui.tabs.tab_convertir import TabConvertir
from pdf_tsopy.ui.tabs.tab_annoter import TabAnnoter
from pdf_tsopy.ui.tabs.tab_page import TabPage
from pdf_tsopy.ui.tabs.tab_proteger import TabProteger
from pdf_tsopy.ui.viewer import PdfViewer
from pdf_tsopy.ui.thumbnail_panel import ThumbnailPanel
from pdf_tsopy import drag_fix  # noqa (παρενέργεια)
from pdf_tsopy.ui.dialogs import ensure_suffix
from pdf_tsopy.core.document import Document
from pdf_tsopy import donation
from pdf_tsopy.messages import msg as _msg

_RECENT_MAX = 10
ACCENT = "#6BBF4E"
BORDER_COLOR = "#2A2A2A"
RESIZE_MARGIN = 6

TABBAR_STYLE = """
QTabBar { background: #1F2733; padding: 3px 4px 0 4px; }
QTabBar::tab {
    background: transparent; color: #888888; padding: 5px 18px; border: none;
    border-radius: 5px 5px 0 0; font-size: 12px; font-family: "Segoe UI"; margin-right: 2px;
}
QTabBar::tab:selected { background: #1F2733; color: #F0F0F0; }
QTabBar::tab:hover:!selected { background: #1F2733; color: #C0C0C0; }
"""


def _sp_wrap():
    """Παρακολούθηση μη αποθηκευμένων αλλαγών (idempotent)."""
    if getattr(Document, "_sp_wrapped", False):
        return
    orig_open = Document.open
    orig_save = Document.save
    orig_checkpoint = Document.checkpoint

    def _open(self, *a, **k):
        r = orig_open(self, *a, **k)
        self._dirty = False
        return r

    def _save(self, *a, **k):
        r = orig_save(self, *a, **k)
        self._dirty = False
        return r

    def _checkpoint(self, *a, **k):
        self._dirty = True
        return orig_checkpoint(self, *a, **k)

    Document.open = _open
    Document.save = _save
    Document.checkpoint = _checkpoint
    Document._sp_wrapped = True


_sp_wrap()


_MENU_TEXTS = {
    "sign": {"el": "Υπογραφή…", "en": "Signature…", "fr": "Signature…", "de": "Signatur…", "it": "Firma…", "es": "Firma…"},
    "forms": {"el": "Δημιουργία φόρμας…", "en": "Create form…",
              "fr": "Créer un formulaire…", "de": "Formular erstellen…",
                                                            "it": "Crea modulo…",
                                                            "es": "Crear formulario…"},
    "send_sign": {"el": "Αποστολή για υπογραφή…", "en": "Send for signature…",
                  "fr": "Envoyer pour signature…", "de": "Zur Unterschrift senden…",
                                                                       "it": "Invia per la firma…",
                                                                       "es": "Enviar para firmar…"},
    "cleanup": {"el": "Καθάρισμα σάρωσης…", "en": "Clean up scan…",
                "fr": "Nettoyer le scan…", "de": "Scan bereinigen…",
                                                              "it": "Pulisci scansione…",
                                                              "es": "Limpiar escaneo…"},
    "flatten": {"el": "Ισοπέδωση φόρμας…", "en": "Flatten form…",
                "fr": "Aplatir le formulaire…", "de": "Formular reduzieren…",
                                                            "it": "Appiattisci modulo…",
                                                            "es": "Aplanar formulario…"},
    "activated": {"el": "🔓 Ενεργοποιημένο ✔", "en": "🔓 Activated ✔",
                  "fr": "🔓 Activé ✔", "de": "🔓 Aktiviert ✔",
                                                                 "it": "🔓 Attivato ✔",
                                                                 "es": "🔓 Activado ✔"},
    "act_title": {"el": "Ενεργοποίηση", "en": "Activation",
                  "fr": "Activation", "de": "Aktivierung",
                                                    "it": "Attivazione",
                                                    "es": "Activación"},
    "act_done": {
        "el": "Το PDF-Tsopy είναι ήδη ενεργοποιημένο.\nΌλες οι λειτουργίες είναι ξεκλείδωτες. Ευχαριστούμε για την υποστήριξη!",
        "en": "PDF-Tsopy is already activated.\nAll features are unlocked. Thank you for your support!",
        "fr": "PDF-Tsopy est déjà activé.\nToutes les fonctions sont déverrouillées. Merci pour votre soutien !",
        "de": "PDF-Tsopy ist bereits aktiviert.\nAlle Funktionen sind freigeschaltet. Vielen Dank für Ihre Unterstützung!",
        "it": "PDF-Tsopy è già attivato.\nTutte le funzioni sono sbloccate. Grazie per il tuo sostegno!",
        "es": "PDF-Tsopy ya está activado.\nTodas las funciones están desbloqueadas. ¡Gracias por tu apoyo!",
    },
    "ocr": {"el": "Ανάλυση OCR (DPI)", "en": "OCR resolution (DPI)",
            "fr": "Résolution OCR (DPI)", "de": "OCR-Auflösung (DPI)",
                                              "it": "Risoluzione OCR (DPI)",
                                              "es": "Resolución de OCR (DPI)"},
}


def _mt(key):
    """Μεταφρασμένο κείμενο μενού για την τρέχουσα γλώσσα."""
    try:
        from pdf_tsopy import i18n
        try:
            lang = (i18n.get_language() or "")[:2] or "el"
        except Exception:
            lang = (i18n.current_lang() or "")[:2] or "el"
    except Exception:
        lang = "el"
    d = _MENU_TEXTS[key]
    return d.get(lang) or d["el"]


_ORPHAN_THREADS: list = []


class _StartupUpdateCheckThread(QThread):
    """Έλεγχος νέας έκδοσης στην εκκίνηση (σε νήμα)."""
    found = pyqtSignal(object)

    def run(self):
        try:
            from pdf_tsopy import __version__
            from pdf_tsopy import update as updater
            release = updater.get_latest_release_info(__version__)
        except Exception:
            release = None
        self.found.emit(release)


class MainWindow(QWidget):
    """Κύριο παράθυρο: title bar, μενού, ribbon, προβολή, μικρογραφίες."""

    _EDGE_CURSORS = {
        Qt.Edge.TopEdge: Qt.CursorShape.SizeVerCursor,
        Qt.Edge.BottomEdge: Qt.CursorShape.SizeVerCursor,
        Qt.Edge.LeftEdge: Qt.CursorShape.SizeHorCursor,
        Qt.Edge.RightEdge: Qt.CursorShape.SizeHorCursor,
        Qt.Edge.TopEdge | Qt.Edge.LeftEdge: Qt.CursorShape.SizeFDiagCursor,
        Qt.Edge.BottomEdge | Qt.Edge.RightEdge: Qt.CursorShape.SizeFDiagCursor,
        Qt.Edge.TopEdge | Qt.Edge.RightEdge: Qt.CursorShape.SizeBDiagCursor,
        Qt.Edge.BottomEdge | Qt.Edge.LeftEdge: Qt.CursorShape.SizeBDiagCursor,
    }

    _LOCKED_RIBBON_TABS = (1, 2)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("By Tsopy")
        self.resize(1280, 800)
        self.setMinimumSize(800, 600)
        self.setStyleSheet("background: #1F2733;")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)

        self._documents: list[Document] = []
        self._active_idx = -1

        # --- Title bar ---
        self._title_bar = TitleBar(self)
        self._title_bar.minimize_requested.connect(self.showMinimized)
        self._title_bar.maximize_requested.connect(self._toggle_maximize)
        self._title_bar.close_requested.connect(self.close)
        self._title_bar.new_tab_requested.connect(self._open_file_dialog)
        self._title_bar.tab_close_requested.connect(self._close_tab)
        self._title_bar.tab_changed.connect(self._switch_to)
        self._title_bar.undo_requested.connect(self._undo)
        try:
            self._title_bar.language_requested.connect(self._switch_language)
        except Exception:
            pass

        # --- Έγγραφο, προβολή, μικρογραφίες ---
        self._current_doc = Document()
        self.viewer = PdfViewer(self._current_doc)
        self.viewer.setStyleSheet("background: #1F2733;")
        self._thumbs = ThumbnailPanel(self._current_doc, self.viewer)
        self._thumbs.setStyleSheet("background: #1F2733;")
        self._thumbs.width_changed.connect(self._on_thumbs_width_changed)
        self.viewer.open_pdf_requested.connect(self._open_document)
        self._thumbs.open_pdf_requested.connect(self._open_document)

        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        self._splitter.addWidget(self._thumbs)
        self._splitter.addWidget(self.viewer)
        self._splitter.setStretchFactor(0, 0)
        self._splitter.setStretchFactor(1, 1)
        self._ai_panel = None            # δημιουργείται μόνο όταν ο χρήστης πατήσει «AI»
        self._splitter.setHandleWidth(1)
        self._splitter.setStyleSheet("QSplitter::handle { background: #1F2733; }")

        # --- Ribbon ---
        self.TABBAR_H = 30
        self.STACK_H = 96
        self.RIBBON_H = 126
        self._ribbon_tabbar = QTabBar()
        self._ribbon_tabbar.setStyleSheet(TABBAR_STYLE)
        self._ribbon_tabbar.setExpanding(False)
        self._ribbon_tabbar.setDrawBase(False)
        self._ribbon_tabbar.setFixedHeight(self.TABBAR_H)
        self._ribbon_stack = QStackedWidget()
        self._ribbon_stack.setFixedHeight(self.STACK_H)
        self._ribbon_stack.setStyleSheet("background: #1F2733;")
        self._build_ribbon_tabs()
        self._ribbon_prev_idx = 0
        self._ribbon_tabbar.currentChanged.connect(self._on_ribbon_tab_changed)
        self._refresh_lock_labels()

        ribbon = QWidget()
        ribbon.setStyleSheet("background: #1F2733; border-bottom: 1px solid #333;")
        ribbon.setFixedHeight(self.RIBBON_H)
        rl = QVBoxLayout(ribbon)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        rl.addWidget(self._ribbon_tabbar)
        holder = QWidget()
        holder.setStyleSheet("background: #1F2733;")
        hl = QHBoxLayout(holder)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addWidget(self._ribbon_stack)
        rl.addWidget(holder)

        # --- Μενού ---
        self._menu_bar = self._build_menu_bar()

        # --- Status bar ---
        self._status_file = QLabel(self.tr("Aucun document ouvert"))
        self._status_page = QLabel("")
        self._status_net = QLabel("")
        self._status_copy = QLabel("")
        self._status_active = QLabel("")
        self._status_active.setStyleSheet("color: #6BBF4E; font-size: 11px; font-weight: bold;")
        status = QWidget()
        status.setFixedHeight(22)
        status.setStyleSheet("background: #1F2733; border-top: 1px solid #2A2A2A;")
        sl = QHBoxLayout(status)
        sl.setContentsMargins(8, 0, 8, 0)
        for lbl, css in ((self._status_file, "color: #666666; font-size: 11px;"),
                         (self._status_copy, "color: #666666; font-size: 11px;"),
                         (self._status_page, "color: #666666; font-size: 11px;"),
                         (self._status_net, "color: #6BBF4E; font-size: 11px;")):
            lbl.setStyleSheet(css)
        sl.addWidget(self._status_file)
        sl.addStretch()
        sl.addWidget(self._status_copy)
        sl.addStretch()
        sl.addWidget(self._status_net)
        sl.addSpacing(12)
        sl.addWidget(self._status_page)
        sl.addSpacing(12)
        sl.addWidget(self._status_active)
        self._refresh_lock_labels()

        from pdf_tsopy.ui.search_bar import SearchBar
        self._search_bar = SearchBar(self.viewer)
        self._search_bar.hide()

        # --- Κύριο layout ---
        main = QVBoxLayout(self)
        main.setContentsMargins(1, 1, 1, 1)
        main.setSpacing(0)
        main.addWidget(self._title_bar)
        main.addWidget(self._menu_bar)
        main.addWidget(ribbon)
        main.addWidget(self._search_bar)
        main.addWidget(self._splitter, 1)
        main.addWidget(status)

        self._set_ribbon_enabled(False)
        self._resize_edge = ""
        self.setAcceptDrops(True)
        self._current_doc.changed.connect(self._on_doc_changed)
        self._max_btn_rect_screen = None
        for w in (self._title_bar, self._menu_bar, ribbon, self._search_bar,
                  self._splitter, status):
            w.setCursor(Qt.CursorShape.ArrowCursor)

    # ------------------------------------------------------------------
    # Καρτέλες ribbon
    # ------------------------------------------------------------------
    def _build_ribbon_tabs(self):
        """Δημιουργεί και προσθέτει τις έξι καρτέλες του ribbon."""
        doc, viewer = self._current_doc, self.viewer
        self._tab_afficher = TabAfficher(doc, viewer)
        self._tab_afficher.ai_requested.connect(self._toggle_ai_panel)
        self._tab_modifier = TabModifier(doc, viewer)
        restyle_legacy_buttons(self._tab_modifier)
        self._tab_convertir = TabConvertir(doc, viewer)
        self._tab_annoter = TabAnnoter(doc, viewer)
        self._tab_page = TabPage(doc, viewer)
        self._tab_proteger = TabProteger(doc)
        for title, tab in (
            (self.tr("Afficher"), self._tab_afficher),
            (self.tr("Modifier"), self._tab_modifier),
            (self.tr("Convertir"), self._tab_convertir),
            (self.tr("Annoter"), self._tab_annoter),
            (self.tr("Page"), self._tab_page),
            (self.tr("Protéger"), self._tab_proteger),
        ):
            self._ribbon_tabbar.addTab(title)
            tab.setStyleSheet("background: #1F2733;")
            self._ribbon_stack.addWidget(tab)

    def _all_tabs(self):
        return (self._tab_afficher, self._tab_modifier, self._tab_annoter,
                self._tab_page, self._tab_convertir, self._tab_proteger)

    # ------------------------------------------------------------------
    # Γεγονότα παραθύρου
    # ------------------------------------------------------------------
    def showEvent(self, event):
        super().showEvent(event)
        self.setAcceptDrops(True)
        if sys.platform == "win32":
            self._apply_win32_styles()

    def _apply_win32_styles(self):
        """Στυλ Win32 ώστε το frameless παράθυρο να αλλάζει μέγεθος/ελαχιστοποιείται."""
        try:
            import ctypes
            user32 = ctypes.windll.user32
            hwnd = int(self.winId())
            style = user32.GetWindowLongW(hwnd, -16)
            style |= 0x00040000 | 0x00010000 | 0x00020000
            user32.SetWindowLongW(hwnd, -16, style)
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0027)
        except Exception:
            pass

    def keyPressEvent(self, event):
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_P:
                self._print()
                return
            if event.key() == Qt.Key.Key_Z:
                self._undo()
                return
            if event.key() == Qt.Key.Key_F:
                self._search_bar.toggle()
                return
        super().keyPressEvent(event)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self._title_bar.update_max_button(self.isMaximized())

    def paintEvent(self, event):
        p = QPainter(self)
        p.setPen(QPen(QColor(BORDER_COLOR), 1))
        p.drawRect(0, 0, self.width() - 1, self.height() - 1)
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            edge = self._edge_at(event.position().toPoint())
            if edge is not None and self.windowHandle():
                self.windowHandle().startSystemResize(edge)
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        edge = self._edge_at(event.position().toPoint())
        if edge is None:
            self.unsetCursor()
        else:
            self.setCursor(self._EDGE_CURSORS.get(edge, Qt.CursorShape.ArrowCursor))
        super().mouseMoveEvent(event)

    def _edge_at(self, pos):
        """Ποια άκρη/γωνία του παραθύρου βρίσκεται κάτω από το σημείο (ή None)."""
        m = RESIZE_MARGIN
        x, y = pos.x(), pos.y()
        top = y < m
        bottom = y > self.height() - m
        left = x < m
        right = x > self.width() - m
        E = Qt.Edge
        if top and left:
            return E.TopEdge | E.LeftEdge
        if top and right:
            return E.TopEdge | E.RightEdge
        if bottom and left:
            return E.BottomEdge | E.LeftEdge
        if bottom and right:
            return E.BottomEdge | E.RightEdge
        if top:
            return E.TopEdge
        if bottom:
            return E.BottomEdge
        if left:
            return E.LeftEdge
        if right:
            return E.RightEdge
        return None

    def dragEnterEvent(self, event):
        md = event.mimeData()
        if md.hasUrls() and any(u.toLocalFile().lower().endswith(".pdf") or
                                u.toString().lower().endswith(".pdf")
                                for u in md.urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        for u in event.mimeData().urls():
            f = u.toLocalFile()
            if f.lower().endswith(".pdf"):
                self._open_document(f)

    def _toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
            self._title_bar.update_max_button(False)
        else:
            self.showMaximized()
            self._title_bar.update_max_button(True)

    def _on_thumbs_width_changed(self, new_w):
        viewer_w = self._splitter.width() - new_w - self._splitter.handleWidth()
        self._splitter.setSizes([new_w, max(viewer_w, 400)])

    # ------------------------------------------------------------------
    # Αρχείο / εκτύπωση / αναίρεση
    # ------------------------------------------------------------------
    def _print(self):
        if not self._current_doc.is_open:
            return
        from pdf_tsopy.ui.print_dialog import print_document
        print_document(self._current_doc, self)

    def _undo(self):
        if self._current_doc.undo():
            self.viewer.clear_search()

    def _save(self):
        doc = self._current_doc
        if doc.is_open:
            doc.save()
            self._status_file.setText(self.tr("Enregistré : {0}").format(doc.path.name))

    def _save_as(self):
        doc = self._current_doc
        if not doc.is_open:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, self.tr("Enregistrer sous"), str(doc.path), self.tr("PDF (*.pdf)"))
        if path:
            doc.save(ensure_suffix(path, ".pdf"))

    def _open_file_dialog(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, self.tr("Ouvrir un PDF"), "", self.tr("Fichiers PDF (*.pdf)"))
        for p in paths:
            self._open_document(p)

    def _open_document(self, path: str):
        """Ανοίγει PDF σε νέα καρτέλα (ή μεταβαίνει σε ήδη ανοιχτό)."""
        for i, d in enumerate(self._documents):
            if d.path and str(d.path) == path:
                self._title_bar.set_current_index(i)
                return
        doc = Document()
        try:
            doc.open(path)
        except Exception as exc:  # κατεστραμμένο / άδειο / όχι πραγματικό PDF
            from pdf_tsopy.ui.dialogs import show_error
            try:
                doc.close()
            except Exception:
                pass
            show_error(
                self, _msg("Αδυναμία ανοίγματος"),
                _msg("Το αρχείο «%s» δεν μπορεί να ανοιχτεί.\n"
                "Μάλλον είναι κενό, κατεστραμμένο ή δεν είναι έγκυρο PDF.\n\n"
                "(%s)") % (Path(path).name, exc))
            return
        fitz_doc = getattr(doc, "fitz_doc", None)
        if fitz_doc is not None and getattr(fitz_doc, "needs_pass", False):
            from pdf_tsopy.ui.dialogs_password import ask_open_password
            from pdf_tsopy.ui.dialogs import show_error
            ok = False
            for _ in range(3):
                pw = ask_open_password(self, Path(path).name)
                if pw is None:
                    break
                try:
                    if fitz_doc.authenticate(pw):
                        ok = True
                        break
                except Exception:
                    ok = False
                show_error(self, _msg("Κλειδωμένο PDF"), _msg("Λάθος κωδικός. Δοκίμασε ξανά."))
            if not ok:
                try:
                    doc.close()
                except Exception:
                    pass
                return
        self._documents.append(doc)
        idx = len(self._documents) - 1
        self._add_recent(path)
        self._title_bar.add_tab(Path(path).name)
        self._switch_to(idx)

    # ------------------------------------------------------------------
    # Καρτέλες εγγράφων
    # ------------------------------------------------------------------
    def _confirm_close_doc(self, doc) -> bool:
        """Ρωτά για αποθήκευση πριν το κλείσιμο· False = ακύρωση."""
        if not (doc.is_open and getattr(doc, "_dirty", False)):
            return True
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(_msg("Μη αποθηκευμένες αλλαγές"))
        box.setText(_msg("Το έγγραφο «{0}» έχει αλλαγές που δεν αποθηκεύτηκαν.\n"
                            "Θέλεις να το αποθηκεύσεις;").format(doc.path.name))
        b_save = box.addButton(_msg("Αποθήκευση"), QMessageBox.ButtonRole.AcceptRole)
        b_no = box.addButton(_msg("Χωρίς αποθήκευση"), QMessageBox.ButtonRole.DestructiveRole)
        box.addButton(_msg("Ακύρωση"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(b_save)
        box.exec()
        clicked = box.clickedButton()
        if clicked is b_save:
            try:
                doc.save()
            except Exception as e:
                QMessageBox.critical(self, _msg("Σφάλμα"), str(e))
                return False
            return True
        return clicked is b_no

    def closeEvent(self, event):
        for d in list(self._documents):
            if not self._confirm_close_doc(d):
                event.ignore()
                return
        for d in self._documents:
            d._dirty = False
        for th in self.findChildren(QThread):
            from pdf_tsopy.ui.thread_guard import settle
            settle(th, 2000)
        super().closeEvent(event)

    def _close_tab(self, idx):
        if not (0 <= idx < len(self._documents)):
            return
        if not self._confirm_close_doc(self._documents[idx]):
            return
        self._documents[idx].close()
        self._documents.pop(idx)
        self._title_bar.remove_tab(idx)
        if not self._documents:
            self._active_idx = -1
            self._rebind_doc(Document())
            self._set_ribbon_enabled(False)
            self._update_status()
        else:
            self._title_bar.set_current_index(min(idx, len(self._documents) - 1))

    def _switch_to(self, idx):
        if not (0 <= idx < len(self._documents)):
            return
        self._active_idx = idx
        doc = self._documents[idx]
        self._rebind_doc(doc)
        self._set_ribbon_enabled(doc.is_open)
        self._update_status()

    def _rebind_doc(self, doc):
        """Δένει το νέο έγγραφο σε προβολή, μικρογραφίες και καρτέλες."""
        old = self._current_doc
        try:
            old.changed.disconnect()
        except (RuntimeError, TypeError):
            pass
        self._current_doc = doc
        doc.changed.connect(self._on_doc_changed)
        doc.changed.connect(self.viewer._on_doc_changed)
        doc.changed.connect(self._thumbs.rebuild)
        for tab in self._all_tabs():
            tab.document = doc
        self.viewer.document = doc
        self._thumbs.document = doc
        self.viewer._on_doc_changed()
        self._thumbs.rebuild()

    def _pages_text(self, n):
        return (self.tr("{0} page") if n <= 1 else self.tr("{0} pages")).format(n)

    def _on_doc_changed(self):
        doc = self._current_doc
        if doc.is_open:
            n = len(doc.fitz_doc)
            self._title_bar.set_tab_title(self._active_idx, doc.path.name)
            self._status_file.setText(str(doc.path))
            self._status_page.setText(self._pages_text(n))
            self._set_ribbon_enabled(True)
            self._act_undo.setEnabled(doc.can_undo)
        else:
            self._update_status()

    def _update_status(self):
        doc = self._current_doc
        if doc.is_open:
            self._status_file.setText(str(doc.path))
            self._status_page.setText(self._pages_text(len(doc.fitz_doc)))
        else:
            self._status_file.setText(self.tr("Aucun document ouvert"))
            self._status_page.setText("")

    def _set_ribbon_enabled(self, enabled):
        self._ribbon_stack.setEnabled(enabled)
        for a in (self._act_print, self._act_save, self._act_save_as, self._act_close_doc,
                  self._act_sign, self._act_forms, self._act_send_sign,
                  self._act_cleanup, self._act_flatten):
            a.setEnabled(enabled)
        if not enabled:
            self._act_undo.setEnabled(False)

    # ------------------------------------------------------------------
    # Ιστορικό
    # ------------------------------------------------------------------
    @staticmethod
    def _settings():
        return QSettings("Bit-Scripts", "PDF-Tsopy")

    def _read_recents(self):
        v = self._settings().value("recent_files", []) or []
        if isinstance(v, str):  # το QSettings επιστρέφει str για λίστα ενός στοιχείου
            v = [v]
        return [str(x) for x in v]

    def _add_recent(self, path):
        s = self._settings()
        recents = self._read_recents()
        norm = str(Path(path))
        if norm in recents:
            recents.remove(norm)
        recents.insert(0, norm)
        recents = recents[:_RECENT_MAX]
        s.setValue("recent_files", recents)
        self._rebuild_recent_menu()

    def _rebuild_recent_menu(self):
        self._recent_menu.clear()
        recents = [p for p in self._read_recents() if Path(p).exists()]
        if not recents:
            a = self._recent_menu.addAction(self.tr("(vide)"))
            a.setEnabled(False)
            return
        for p in recents:
            a = self._recent_menu.addAction(Path(p).name)
            a.setToolTip(p)
            a.setStatusTip(p)
            a.triggered.connect(lambda checked=False, fp=p: self._open_document(fp))
        self._recent_menu.addSeparator()
        clr = self._recent_menu.addAction(self.tr("Effacer l'historique"))
        clr.triggered.connect(lambda checked=False: self._clear_recents())

    def _clear_recents(self):
        self._settings().remove("recent_files")
        self._rebuild_recent_menu()

    # ------------------------------------------------------------------
    # Μενού
    # ------------------------------------------------------------------
    def _build_menu_bar(self) -> QWidget:
        mb = QMenuBar()
        mb.setStyleSheet(
            "QMenuBar { background:#1F2733; color:#AAAAAA; border-bottom:1px solid #2A2A2A; padding:2px 0; } "
            "QMenuBar::item:selected { background:#1F2733; color:#FFFFFF; } "
            "QMenu { background:#1F2733; color:#F0F0F0; border:1px solid #3A3A3A; } "
            "QMenu::item:selected { background:#3A3A3A; } "
            "QMenu::separator { height:1px; background:#3A3A3A; margin:3px 0; }")

        def add(menu, text, slot, shortcut=None):
            a = QAction(text, mb)
            if shortcut is not None:
                a.setShortcut(QKeySequence(shortcut))
            a.triggered.connect(lambda checked=False, s=slot: s())
            menu.addAction(a)
            return a

        SK = QKeySequence.StandardKey
        fichier = mb.addMenu(self.tr("Fichier"))
        add(fichier, self.tr("Συγχώνευση όλων σε PDF…"), self._merge_everything, "Ctrl+M")
        add(fichier, self.tr("Συγχώνευση PDF…"), self._merge_pdfs_only)
        fichier.addSeparator()
        add(fichier, self.tr("Numériser…"), self._scan_document, "Ctrl+Shift+N")
        add(fichier, self.tr("Επιλογή σαρωτή…"), self._choose_scanner)
        fichier.addSeparator()
        add(fichier, self.tr("Ouvrir…"), self._open_file_dialog, SK.Open)
        self._recent_menu = fichier.addMenu(self.tr("Ouvrir récemment"))
        self._rebuild_recent_menu()
        fichier.addSeparator()
        self._act_print = add(fichier, self.tr("Imprimer…"), self._print, SK.Print)
        fichier.addSeparator()
        self._act_save = add(fichier, self.tr("Enregistrer"), self._save, SK.Save)
        self._act_save_as = add(fichier, self.tr("Enregistrer sous…"), self._save_as, "Ctrl+Shift+S")
        self._act_sign = add(fichier, _mt("sign"), self._open_signature, "Ctrl+Shift+G")
        self._act_forms = add(fichier, _mt("forms"), self._open_forms_builder)
        self._act_send_sign = add(fichier, _mt("send_sign"), self._send_for_signature)
        self._act_cleanup = add(fichier, _mt("cleanup"), self._open_scan_cleanup)
        self._act_flatten = add(fichier, _mt("flatten"), self._open_flatten)
        fichier.addSeparator()
        self._act_close_doc = add(fichier, self.tr("Fermer l'onglet"),
                                  lambda: self._close_tab(self._active_idx), "Ctrl+W")
        fichier.addSeparator()
        add(fichier, self.tr("Quitter"), self.close, SK.Quit)

        edition = mb.addMenu(self.tr("Édition"))
        self._act_undo = add(edition, self.tr("Annuler"), self._undo, SK.Undo)
        self._act_undo.setEnabled(False)
        self._act_undo.changed.connect(
            lambda: self._title_bar.set_undo_enabled(self._act_undo.isEnabled()))
        add(edition, self.tr("Rechercher…"), lambda: self._search_bar.toggle(), SK.Find)
        from pdf_tsopy import user_fonts
        user_fonts.install(self, edition)

        aide = mb.addMenu(self.tr("Aide"))
        add(aide, self.tr("Vérifier les mises à jour…"), self._check_for_updates)
        add(aide, self.tr("Vérifier les vulnérabilités CVE…"), self._check_for_cves)
        from pdf_tsopy.ui.ai_panel import tx as _aitx
        add(aide, _aitx("menu"), self._open_ai_settings)
        from pdf_tsopy import settings
        net_menu = aide.addMenu(self.tr("Connexions Internet"))
        act_block = QAction(self.tr("Bloquer toutes les connexions Internet"), mb)
        act_block.setCheckable(True)
        act_block.setChecked(settings.network_blocked())
        act_block.toggled.connect(self._on_block_network_toggled)
        net_menu.addAction(act_block)
        self._act_startup_check = QAction(
            self.tr("Vérifier les mises à jour au démarrage (api.github.com)"), mb)
        self._act_startup_check.setCheckable(True)
        self._act_startup_check.setChecked(settings.startup_update_check())
        self._act_startup_check.setEnabled(not settings.network_blocked())
        self._act_startup_check.toggled.connect(settings.set_startup_update_check)
        net_menu.addAction(self._act_startup_check)
        ocr_menu = aide.addMenu(_mt("ocr"))
        group = QActionGroup(mb)
        group.setExclusive(True)
        cur = settings.ocr_dpi()
        for d in (300, 400, 500, 600):
            a = QAction(f"{d} DPI", mb)
            a.setCheckable(True)
            a.setChecked(d == cur)
            a.triggered.connect(lambda checked=False, dpi=d: settings.set_ocr_dpi(dpi))
            group.addAction(a)
            ocr_menu.addAction(a)

        self._add_theme_menu(aide)
        try:
            from pdf_tsopy import i18n
            lang = (i18n.current_lang() or "")[:2] or "el"
        except Exception:
            lang = "el"
        act_texts = {"el": "Ενεργοποίηση…", "en": "Activation…",
                     "fr": "Activation…", "de": "Aktivierung…",
                                                          "it": "Attivazione…",
                                                          "es": "Activación…"}
        about_texts = {"el": "Σχετικά με το PDF-Tsopy…", "en": "About PDF-Tsopy…",
                       "fr": "À propos de PDF-Tsopy…", "de": "Über PDF-Tsopy…",
                                                                      "it": "Informazioni su PDF-Tsopy…",
                                                                      "es": "Acerca de PDF-Tsopy…"}
        add(aide, act_texts.get(lang) or act_texts["el"], self._show_activation)
        aide.addSeparator()
        add(aide, about_texts.get(lang) or about_texts["el"], self._show_about)
        return mb

    def _add_theme_menu(self, menu):
        """Υπομενού «Θέμα χρωμάτων» (εφαρμόζεται αμέσως)."""
        from PyQt6.QtGui import QAction, QActionGroup
        from PyQt6.QtWidgets import QMessageBox
        from pdf_tsopy import theme
        try:
            from pdf_tsopy import i18n
            lang = (i18n.get_language() or "el")[:2]
        except Exception:
            lang = "el"
        idx = {"el": 0, "en": 1, "de": 2, "fr": 3, "it": 4, "es": 5}.get(lang, 0)
        sub = menu.addMenu(theme.TITLE.get(lang, theme.TITLE["el"]))
        group = QActionGroup(sub)
        group.setExclusive(True)
        cur = theme.current()

        def choose(tid):
            if tid == theme.current():
                return
            if not theme.apply_live(tid):
                theme.set_current(tid)
                QMessageBox.information(self, theme.TITLE.get(lang, theme.TITLE["el"]),
                                        theme.RESTART.get(lang, theme.RESTART["el"]))

        for tid, names in theme.NAMES.items():
            a = QAction(names[idx], sub)
            a.setCheckable(True)
            a.setChecked(tid == cur)
            a.triggered.connect(lambda checked=False, t=tid: choose(t))
            group.addAction(a)
            sub.addAction(a)

    # ------------------------------------------------------------------
    # Γλώσσα
    # ------------------------------------------------------------------
    def _switch_language(self, lang=None):
        from PyQt6.QtWidgets import QApplication
        from pdf_tsopy.i18n import set_language, get_language
        langs = ["el", "en", "de", "fr", "it", "es"]
        if isinstance(lang, str) and lang[:2] in langs:
            nxt = lang[:2]
        elif lang is None or isinstance(lang, bool):
            cur = (get_language() or "")[:2]
            if cur in langs:
                nxt = langs[(langs.index(cur) + 1) % len(langs)]
            else:
                nxt = "en"
        else:
            return
        if nxt == (get_language() or "")[:2]:
            return
        set_language(nxt, QApplication.instance())
        self._rebuild_ui_for_language()

    def _rebuild_ui_for_language(self):
        """Ξαναχτίζει καρτέλες/μενού μετά την αλλαγή γλώσσας (τα έγγραφα μένουν ανοιχτά)."""
        idx = self._ribbon_tabbar.currentIndex()
        sizes = self._splitter.sizes()
        was_max = self.isMaximized()

        def step(fn):
            try:
                fn()
            except Exception:
                traceback.print_exc()

        def rebuild_tabs():
            tabbar = self._ribbon_tabbar
            tabbar.blockSignals(True)
            try:
                for tab in self._all_tabs():
                    self._ribbon_stack.removeWidget(tab)
                    tab.deleteLater()
                while tabbar.count():
                    tabbar.removeTab(0)
                self._build_ribbon_tabs()
                i = max(0, min(idx, tabbar.count() - 1))
                tabbar.setCurrentIndex(i)
            finally:
                tabbar.blockSignals(False)
            self._ribbon_stack.setCurrentIndex(i)
            self._ribbon_prev_idx = i
            for tab in self._all_tabs():
                tab.document = self._current_doc

        def rebuild_menu():
            layout = self.layout()
            old = self._menu_bar
            layout.removeWidget(old)
            old.setParent(None)
            old.deleteLater()
            self._menu_bar = self._build_menu_bar()
            self._menu_bar.setCursor(Qt.CursorShape.ArrowCursor)
            layout.insertWidget(1, self._menu_bar)

        def retranslate_title():
            for name in ("retranslate", "retranslate_ui", "refresh_language", "update_language"):
                fn = getattr(self._title_bar, name, None)
                if callable(fn):
                    fn()
                    return

        def refresh():
            self._update_status()
            self._set_ribbon_enabled(self._current_doc.is_open)
            self._refresh_lock_labels()
            if self._current_doc.is_open:
                self._act_undo.setEnabled(bool(self._current_doc.can_undo))

        def restore():
            if sizes:
                self._splitter.setSizes(sizes)
            if was_max:
                self.showMaximized()

        step(rebuild_tabs)
        step(rebuild_menu)
        step(retranslate_title)
        step(refresh)
        step(restore)

    # ------------------------------------------------------------------
    # Ενεργοποίηση / περιορισμοί
    # ------------------------------------------------------------------
    def _refresh_lock_labels(self):
        restricted = donation.is_restricted()
        activated = donation.is_activated()
        copy_lbl = getattr(self, "_status_copy", None)
        if copy_lbl is not None:
            copy_lbl.setText("Copyright © 2026 By Tsopy" if activated else "")
        active_lbl = getattr(self, "_status_active", None)
        if active_lbl is not None:
            active_lbl.setText(_mt("activated") if activated else "")
        prefix = "\U0001F512 "
        for i in self._LOCKED_RIBBON_TABS:
            text = self._ribbon_tabbar.tabText(i)
            if text.startswith(prefix):
                text = text[len(prefix):]
            self._ribbon_tabbar.setTabText(i, prefix + text if restricted else text)
        self._tab_modifier.setEnabled(not restricted)
        self._tab_convertir.setEnabled(not restricted)

    def _on_ribbon_tab_changed(self, idx):
        if idx in self._LOCKED_RIBBON_TABS and donation.is_restricted():
            prev = self._ribbon_prev_idx
            self._ribbon_tabbar.blockSignals(True)
            self._ribbon_tabbar.setCurrentIndex(prev)
            self._ribbon_stack.setCurrentIndex(prev)
            self._ribbon_tabbar.blockSignals(False)
            donation.require_activation(self)
            self._refresh_lock_labels()
            if not donation.is_restricted():
                self._ribbon_tabbar.setCurrentIndex(idx)
            return
        self._ribbon_prev_idx = idx
        self._ribbon_stack.setCurrentIndex(idx)

    def _show_activation(self):
        if donation.is_activated():
            QMessageBox.information(self, _mt("act_title"), _mt("act_done"))
            return
        from pdf_tsopy.ui.activation_dialog import ActivationDialog
        ActivationDialog(self).exec()
        self._refresh_lock_labels()

    def _show_about(self):
        from pdf_tsopy.ui.about_dialog import AboutDialog
        AboutDialog(self).exec()

    # ------------------------------------------------------------------
    # Ενημερώσεις / CVE / δίκτυο
    # ------------------------------------------------------------------
    def check_updates_on_startup(self):
        from pdf_tsopy import settings
        from pdf_tsopy import update as updater
        if (updater.is_flatpak() or settings.network_blocked()
                or not settings.startup_update_check()):
            return
        self._status_net.setText(self.tr("Recherche de mise à jour (api.github.com)…"))
        self._startup_update_thread = _StartupUpdateCheckThread(self)
        self._startup_update_thread.found.connect(self._on_startup_update_found)
        self._startup_update_thread.start()

    def _on_startup_update_found(self, release):
        self._status_net.setText("")
        if release:
            self._check_for_updates()

    def _on_block_network_toggled(self, blocked):
        from pdf_tsopy import settings
        settings.set_network_blocked(blocked)
        act = getattr(self, "_act_startup_check", None)
        if act is not None:
            act.setEnabled(not blocked)

    def _check_for_updates(self):
        try:
            from pdf_tsopy.ui.update_dialog import UpdateDialog
            UpdateDialog(self).exec()
        except Exception as exc:
            QMessageBox.warning(
                self, self.tr("Vérification des mises à jour"),
                self.tr("Impossible d'ouvrir le dialogue de mise à jour :\n{0}").format(exc))

    def _toggle_ai_panel(self):
        """Ανοίγει/κλείνει το πάνελ AI. Την πρώτη φορά ζητά ρύθμιση (τοπικά ή cloud)."""
        try:
            from pdf_tsopy.ui.ai_panel import AIPanel
            if self._ai_panel is not None and self._ai_panel.isVisible():
                self._ai_panel._close()
                return
            if self._ai_panel is None:
                self._ai_panel = AIPanel(lambda: self._current_doc, self)
                self._splitter.addWidget(self._ai_panel)
                self._splitter.setStretchFactor(2, 0)
                self._current_doc.changed.connect(self._ai_panel.reset_document)
            if not self._ai_panel.ensure_configured():
                self._ai_panel.hide()
                return
            self._ai_panel.refresh_header()
            self._ai_panel.show()
            sizes = self._splitter.sizes()
            if len(sizes) == 3 and sizes[2] < 200:
                sizes[1] = max(sizes[1] - 360, 300); sizes[2] = 360
                self._splitter.setSizes(sizes)
        except Exception as exc:
            QMessageBox.warning(self, "AI", f"{exc}")

    def _open_ai_settings(self):
        try:
            from pdf_tsopy.ui.ai_panel import AISetupDialog
            AISetupDialog(self).exec()
            if self._ai_panel is not None:
                self._ai_panel.refresh_header()
        except Exception as exc:
            QMessageBox.warning(self, "AI", f"{exc}")

    def _check_for_cves(self):
        try:
            from pdf_tsopy.ui.cve_dialog import CVEDialog
            CVEDialog(self).exec()
        except Exception as exc:
            QMessageBox.warning(
                self, self.tr("Vérification CVE"),
                self.tr("Impossible d'ouvrir le dialogue CVE :\n{0}").format(exc))

    # ------------------------------------------------------------------
    # Συγχώνευση / σάρωση
    # ------------------------------------------------------------------
    def _merge_everything(self):
        if not donation.require_activation(self):
            return
        paths, _ = QFileDialog.getOpenFileNames(
            self, self.tr("Επιλέξτε αρχεία για συγχώνευση"), "",
            self.tr("Όλα τα υποστηριζόμενα (*.pdf *.docx *.doc *.xlsx *.xls *.pptx *.ppt "
                    "*.jpg *.jpeg *.png *.bmp *.tiff);;PDF (*.pdf);;Office (*.docx *.xlsx *.pptx);;"
                    "Εικόνες (*.jpg *.png)"))
        if not paths:
            return
        output, _ = QFileDialog.getSaveFileName(
            self, self.tr("Αποθήκευση συγχωνευμένου PDF"), "", self.tr("PDF (*.pdf)"))
        if not output:
            return
        try:
            from pdf_tsopy.operations.merge_everything import merge_everything
            merge_everything([Path(p) for p in paths], Path(output))
            QMessageBox.information(self, _msg("Συγχώνευση"),
                                    self.tr("Το PDF δημιουργήθηκε:\n{0}").format(output))
            self._open_document(output)
        except Exception as e:
            QMessageBox.critical(self, _msg("Σφάλμα"), str(e))

    def _merge_pdfs_only(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, self.tr("Επιλέξτε PDF για συγχώνευση"), "", self.tr("PDF (*.pdf)"))
        if not paths:
            return
        output, _ = QFileDialog.getSaveFileName(
            self, self.tr("Αποθήκευση συγχωνευμένου PDF"), "", self.tr("PDF (*.pdf)"))
        if not output:
            return
        try:
            from pdf_tsopy.operations.merge_toc import merge_with_bookmarks
            merged = merge_with_bookmarks([(Path(p).stem, p) for p in paths])
            merged.save(output)
            merged.close()
            QMessageBox.information(self, _msg("Συγχώνευση"),
                                    self.tr("Το PDF δημιουργήθηκε:\n{0}").format(output))
            self._open_document(output)
        except Exception as e:
            QMessageBox.critical(self, _msg("Σφάλμα"), str(e))

    def _choose_scanner(self):
        if sys.platform != "win32":
            from pdf_tsopy.i18n import get_language
            msg = {
                "el": "Η σάρωση από σαρωτή υποστηρίζεται προς το παρόν μόνο στα Windows.\nΜπορείτε να ανοίξετε εικόνες ή PDF που έχετε ήδη σαρώσει.",
                "en": "Scanning from a scanner is currently supported on Windows only.\nYou can open images or PDFs you have already scanned.",
                "de": "Das Scannen über einen Scanner wird derzeit nur unter Windows unterstützt.\nSie können bereits gescannte Bilder oder PDFs öffnen.",
                "fr": "La numérisation depuis un scanner n'est actuellement prise en charge que sous Windows.\nVous pouvez ouvrir des images ou des PDF déjà numérisés.",
                "it": "La scansione da scanner è al momento supportata solo su Windows.\nPuoi aprire immagini o PDF già scansionati.",
                "es": "Por ahora, escanear desde un escáner solo es posible en Windows.\nPuedes abrir imágenes o PDF que ya hayas escaneado.",
            }
            try:
                lang = get_language()
            except Exception:
                lang = "en"
            QMessageBox.information(self, "PDF-Tsopy", msg.get(lang, msg["en"]))
            return
        from pdf_tsopy.ui.scanner_dialog import ScannerDialog
        dlg = ScannerDialog(self)
        if dlg.exec() == dlg.DialogCode.Accepted:
            result = getattr(dlg, "_result", None) or {}
            pdf = result.get("pdf") or getattr(dlg, "accepted_path", None)
            if pdf and result.get("open", True):
                self._open_document(str(pdf))

    def _scan_document(self):
        self._choose_scanner()

    # ------------------------------------------------------------------
    # Διάλογοι εργαλείων
    # ------------------------------------------------------------------
    def _open_signature(self):
        doc = self._current_doc
        if not doc.is_open:
            return
        from pdf_tsopy.ui.signature_dialog import SignatureDialog
        SignatureDialog(self, current_pdf=doc.path, page_count=len(doc.fitz_doc)).exec()

    def _open_forms_builder(self):
        doc = self._current_doc
        if not doc.is_open:
            return
        try:
            if not donation.require_activation(self):
                return
            from pdf_tsopy.ui.forms_dialog import FormsBuilderDialog
            data = doc.fitz_doc.tobytes()
            dlg = FormsBuilderDialog(self, data, doc.path)
            if dlg.exec() == dlg.DialogCode.Accepted and dlg.result_path:
                self._open_document(str(dlg.result_path))
        except Exception:
            self._show_exception(_msg("Δημιουργία φόρμας"))

    def _send_for_signature(self):
        doc = self._current_doc
        if not doc.is_open:
            return
        try:
            if not donation.require_activation(self):
                return
            from pdf_tsopy.ui.send_sign_dialog import SendForSignatureDialog
            data = doc.fitz_doc.tobytes()
            SendForSignatureDialog(self, data, doc.path).exec()
        except Exception:
            self._show_exception(_msg("Αποστολή για υπογραφή"))

    def _run_scan_tool(self, cls_name, title):
        doc = self._current_doc
        if not doc.is_open:
            return
        try:
            if not donation.require_activation(self):
                return
            from pdf_tsopy.ui import scan_tools_dialogs
            cls = getattr(scan_tools_dialogs, cls_name)
            data = doc.fitz_doc.tobytes()
            dlg = cls(self, data, doc.path)
            if dlg.exec() == dlg.DialogCode.Accepted and dlg.result_path:
                self._open_document(str(dlg.result_path))
        except Exception:
            self._show_exception(title)

    def _open_scan_cleanup(self):
        self._run_scan_tool("ScanCleanupDialog", _msg("Καθάρισμα σάρωσης"))

    def _open_flatten(self):
        self._run_scan_tool("FlattenDialog", _msg("Ισοπέδωση φόρμας"))

    def _show_exception(self, title):
        """Εμφανίζει το τελευταίο σφάλμα και το γράφει σε αρχείο καταγραφής."""
        tb = traceback.format_exc()
        try:
            log = Path(tempfile.gettempdir()) / "PDF-Tsopy-error.log"
            log.write_text(tb, encoding="utf-8")
            tb += _msg("\n(Το σφάλμα αποθηκεύτηκε στο: {0})").format(log)
        except Exception:
            pass
        QMessageBox.critical(self, title, tb[-1800:])
