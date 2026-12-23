# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Το κουμπί «Περικοπή» (Rogner) της καρτέλας Σελίδα: σύρσιμο ορθογωνίου → κοπή της τρέχουσας σελίδας."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pymupdf
from PyQt6 import QtWidgets
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest

_app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_crop_button_crops_dragged_region_and_undo(tmp_path):
    from pdf_tsopy.core.document import Document
    from pdf_tsopy.ui.tabs.tab_page import TabPage
    from pdf_tsopy.ui.viewer import PdfViewer
    d = pymupdf.open()
    for i in range(2):
        d.new_page().insert_text((72, 100), f"Hello {i}")
    f = tmp_path / "c.pdf"; d.save(str(f))
    doc = Document(); doc.open(str(f))
    v = PdfViewer(doc); v.resize(900, 700); v.show(); v.refresh(); _app.processEvents()
    tab = TabPage(doc, v)
    tab._btn_crop.click(); _app.processEvents()
    w = v._page_widgets[0]; assert w._region_action == "crop"
    z = w._zoom
    p0, p1 = QPoint(int(100 * z), int(100 * z)), QPoint(int(300 * z), int(400 * z))
    QTest.mousePress(w, Qt.MouseButton.LeftButton, pos=p0)
    QTest.mouseMove(w, p1)
    QTest.mouseRelease(w, Qt.MouseButton.LeftButton, pos=p1)
    _app.processEvents()
    r = doc.fitz_doc[0].rect
    assert abs(r.width - 200) < 2 and abs(r.height - 300) < 2
    assert doc.fitz_doc[1].rect.width == 595                      # οι άλλες σελίδες ανέγγιχτες
    assert doc.undo() and doc.fitz_doc[0].rect.width == 595


def test_crop_without_document_does_nothing():
    from pdf_tsopy.core.document import Document
    from pdf_tsopy.ui.tabs.tab_page import TabPage
    from pdf_tsopy.ui.viewer import PdfViewer
    doc = Document(); v = PdfViewer(doc); tab = TabPage(doc, v)
    tab._crop()                                                    # δεν πρέπει να σηκώσει εξαίρεση


def test_undo_button_in_page_tab(tmp_path):
    from pdf_tsopy.core.document import Document
    from pdf_tsopy.ui.tabs.tab_page import TabPage
    from pdf_tsopy.ui.viewer import PdfViewer
    d = pymupdf.open(); d.new_page(); d.new_page(); f = tmp_path / "u.pdf"; d.save(str(f))
    doc = Document(); doc.open(str(f))
    v = PdfViewer(doc); v.show(); v.refresh()
    tab = TabPage(doc, v)
    assert not tab._btn_undo.isEnabled()
    doc.checkpoint(); doc.fitz_doc.delete_page(1); doc.changed.emit()
    assert tab._btn_undo.isEnabled() and len(doc.fitz_doc) == 1
    tab._btn_undo.click()
    assert len(doc.fitz_doc) == 2 and not tab._btn_undo.isEnabled()
    other = Document(); other.open(str(f)); tab.document = other           # αλλαγή καρτέλας
    other.checkpoint(); other.changed.emit(); assert tab._btn_undo.isEnabled()
    doc.checkpoint(); doc.changed.emit(); assert tab.document is other      # το παλιό έγγραφο δεν επηρεάζει πια
