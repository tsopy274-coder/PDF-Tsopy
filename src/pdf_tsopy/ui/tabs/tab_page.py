# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Ribbon tab "Page": structural page operations (insert, split, merge, crop, ...).

Every action that modifies the document calls ``document.checkpoint()`` first
(undo history), performs the change and finally emits ``document.changed``.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pymupdf
from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QMessageBox,
    QWidget,
)

from pdf_tsopy.operations.pages import (
    crop_page,
    insert_page,
    invert_pages,
    resize_pages_scaled,
    set_page_sizes,
    split_pdf,
)
from pdf_tsopy.operations.page_numbers import add_page_numbers
from pdf_tsopy.ui.dialogs import (
    ask_page_index,
    ensure_suffix,
    show_error,
    show_info,
)
from pdf_tsopy.ui.images_dialog import ImagesDialog
from pdf_tsopy.ui.page_number_dialog import PageNumberDialog
from pdf_tsopy.ui.page_size_dialog import PageSizeDialog
from pdf_tsopy.ui.widgets import RibbonButton, RibbonGroup

# Keys are French source strings; values are (el, en, de, it, es); French is the key itself.
_S: dict[str, tuple[str, ...]] = {
    "Organisation": ("Οργάνωση", "Organise", "Organisieren", "Organizza", "Organizar"),
    "Mise en page": ("Διάταξη σελίδας", "Page layout", "Seitenlayout", "Layout pagina", "Diseño de página"),
    "Pages": ("Σελίδες", "Pages", "Seiten", "Pagine", "Páginas"),
    "Historique": ("Ιστορικό", "History", "Verlauf", "Cronologia", "Historial"),
    "Insérer": ("Εισαγωγή", "Insert", "Einfügen", "Inserisci", "Insertar"),
    "Diviser": ("Διαίρεση", "Split", "Teilen", "Dividi", "Dividir"),
    "Fusion": ("Συγ-\nχώνευση", "Merge", "Zusammen-\nführen", "Unisci", "Unir"),
    "Inverser": ("Αντιστροφή", "Reverse", "Umkehren", "Inverti", "Invertir"),
    "Rogner": ("Περικοπή", "Crop", "Zuschneiden", "Ritaglia", "Recortar"),
    "Taille": ("Μέγεθος", "Size", "Größe", "Formato", "Tamaño"),
    "Supprimer\nla page": ("Διαγραφή\nσελίδας", "Delete\npage", "Seite\nlöschen", "Elimina\npagina", "Eliminar\npágina"),
    "Déplacer\nla page": ("Μετακίνηση\nσελίδας", "Move\npage", "Seite\nverschieben", "Sposta\npagina", "Mover\npágina"),
    "Numéroter\nles pages": ("Αρίθμηση\nσελίδων", "Number\npages", "Seiten\nnummerieren", "Numera\npagine", "Numerar\npáginas"),
    "Images\nde la page": ("Εικόνες\nσελίδας", "Page\nimages", "Seiten-\nbilder", "Immagini\npagina", "Imágenes\npágina"),
    "Annuler": ("Αναίρεση", "Undo", "Rückgängig", "Annulla", "Deshacer"),
    "Insérer après la page (1–{n}) :": (
        "Εισαγωγή μετά τη σελίδα (1–{n}):",
        "Insert after page (1–{n}):",
        "Einfügen nach Seite (1–{n}):",
        "Inserisci dopo la pagina (1–{n}):",
        "Insertar después de la página (1–{n}):",
    ),
    "PDF source (vide = page blanche)": (
        "PDF πηγής (κενό = λευκή σελίδα)",
        "Source PDF (empty = blank page)",
        "Quell-PDF (leer = leere Seite)",
        "PDF di origine (vuoto = pagina bianca)",
        "PDF de origen (vacío = página en blanco)",
    ),
    "Dossier de sortie": ("Φάκελος εξόδου", "Output folder", "Ausgabeordner", "Cartella di destinazione", "Carpeta de destino"),
    "Erreur": ("Σφάλμα", "Error", "Fehler", "Errore", "Error"),
    "{n} fichier(s) dans :\n{out}": (
        "{n} αρχείο(α) στο:\n{out}",
        "{n} file(s) in:\n{out}",
        "{n} Datei(en) in:\n{out}",
        "{n} file in:\n{out}",
        "{n} archivo(s) en:\n{out}",
    ),
    "PDF à fusionner": ("PDF προς συγχώνευση", "PDFs to merge", "Zu verbindende PDFs", "PDF da unire", "PDF para unir"),
    "PDF fusionné": ("Συγχωνευμένο PDF", "Merged PDF", "Zusammengeführtes PDF", "PDF unito", "PDF unido"),
    "Fusionner": ("Συγχώνευση", "Merge", "Zusammenführen", "Unisci", "Unir"),
    "PDF fusionné :\n{out}": (
        "Συγχωνευμένο PDF:\n{out}",
        "Merged PDF:\n{out}",
        "Zusammengeführtes PDF:\n{out}",
        "PDF unito:\n{out}",
        "PDF unido:\n{out}",
    ),
    "Impossible de changer la taille des pages :\n{e}": (
        "Δεν άλλαξε το μέγεθος των σελίδων:\n{e}",
        "Could not change the page size:\n{e}",
        "Die Seitengröße konnte nicht geändert werden:\n{e}",
        "Impossibile cambiare il formato della pagina:\n{e}",
        "No se ha podido cambiar el tamaño de la página:\n{e}",
    ),
    "Le document doit avoir au moins une page.": (
        "Το έγγραφο πρέπει να έχει τουλάχιστον μία σελίδα.",
        "The document must have at least one page.",
        "Das Dokument muss mindestens eine Seite haben.",
        "Il documento deve avere almeno una pagina.",
        "El documento debe tener al menos una página.",
    ),
    "Supprimer la page {p} ?": (
        "Να διαγραφεί η σελίδα {p};",
        "Delete page {p}?",
        "Seite {p} löschen?",
        "Eliminare la pagina {p}?",
        "¿Eliminar la página {p}?",
    ),
    "Déplacer la page {p} à la position (1–{n}) :": (
        "Μετακίνηση της σελίδας {p} στη θέση (1–{n}):",
        "Move page {p} to position (1–{n}):",
        "Seite {p} an Position (1–{n}) verschieben:",
        "Sposta la pagina {p} alla posizione (1–{n}):",
        "Mover la página {p} a la posición (1–{n}):",
    ),
    "Modification des pages impossible :\n{e}": (
        "Δεν έγινε η αλλαγή στις σελίδες:\n{e}",
        "The page change could not be made:\n{e}",
        "Die Seitenänderung konnte nicht durchgeführt werden:\n{e}",
        "Impossibile modificare le pagine:\n{e}",
        "No se han podido cambiar las páginas:\n{e}",
    ),
    "Numérotation impossible :\n{e}": (
        "Δεν έγινε η αρίθμηση των σελίδων:\n{e}",
        "Page numbering failed:\n{e}",
        "Die Seitennummerierung ist fehlgeschlagen:\n{e}",
        "Numerazione delle pagine non riuscita:\n{e}",
        "No se han podido numerar las páginas:\n{e}",
    ),
}
_LANGS = {"el": 0, "en": 1, "de": 2, "it": 3, "es": 4}


class TabPage(QWidget):
    """Ribbon tab with structural page operations."""

    def __init__(self, document: Any, viewer: Any) -> None:
        super().__init__()
        self.viewer = viewer
        self._document: Any = None
        self._crop_widget: Any = None
        self.document = document

        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 0, 6, 0)
        lay.setSpacing(0)

        def btn(icon: str, label: str, slot: Any) -> RibbonButton:
            b = RibbonButton(icon, self._t(label))
            b.clicked.connect(slot)
            return b

        self._btn_insert = btn("⊕", "Insérer", self._insert)
        self._btn_split = btn("⊣⊢", "Diviser", self._split)
        self._btn_merge = btn("⊢⊣", "Fusion", self._merge)
        self._btn_inv = btn("⇅", "Inverser", self._invert)
        g = RibbonGroup(self._t("Organisation"))
        g.add(self._btn_insert, self._btn_split, self._btn_merge, self._btn_inv)
        lay.addWidget(g)

        self._btn_crop = btn("⊡", "Rogner", self._crop)
        self._btn_size = btn("⬜", "Taille", self._resize)
        g = RibbonGroup(self._t("Mise en page"))
        g.add(self._btn_crop, self._btn_size)
        lay.addWidget(g)

        self._btn_del = btn("🗑", "Supprimer\nla page", self._delete_page)
        self._btn_move = btn("↕", "Déplacer\nla page", self._move_page)
        self._btn_num = btn("#", "Numéroter\nles pages", self._number_pages)
        self._btn_img = btn("🖼", "Images\nde la page", self._page_images)
        g = RibbonGroup(self._t("Pages"))
        g.add(self._btn_del, self._btn_move, self._btn_num, self._btn_img)
        lay.addWidget(g)

        self._btn_undo = btn("↶", "Annuler", self._undo)
        self._btn_undo.setToolTip(self._t("Annuler") + " (Ctrl+Z)")
        g = RibbonGroup(self._t("Historique"))
        g.add(self._btn_undo)
        lay.addWidget(g)
        lay.addStretch()
        self._refresh_undo()

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _lang() -> str:
        try:
            from pdf_tsopy.i18n import get_language as _gl

            return str(_gl())
        except Exception:
            return "el"

    def _t(self, key: str) -> str:
        """Translate a French source string into the current UI language."""
        row = _S.get(key)
        idx = _LANGS.get(self._lang())
        if row is None or idx is None:
            return key
        return row[idx]

    def _open(self) -> bool:
        return bool(self._document is not None and self._document.is_open)

    def _emit(self) -> None:
        self._document.changed.emit()

    # ----------------------------------------------------------- document
    @property
    def document(self) -> Any:
        return self._document

    @document.setter
    def document(self, doc: Any) -> None:
        old = self._document
        if old is not None and old is not doc:
            try:
                old.changed.disconnect(self._refresh_undo)
            except (TypeError, RuntimeError):
                pass
        is_new = doc is not old
        self._document = doc
        if doc is not None and is_new:
            doc.changed.connect(self._refresh_undo)
        self._refresh_undo()

    def _refresh_undo(self, *_: Any) -> None:
        btn = getattr(self, "_btn_undo", None)
        doc = self._document
        if btn is None:
            return
        btn.setEnabled(bool(doc is not None and doc.is_open and doc.can_undo))

    def _undo(self) -> None:
        if self._document is None:
            return
        if self._document.undo() and hasattr(self.viewer, "clear_search"):
            self.viewer.clear_search()

    # ------------------------------------------------------------ actions
    def _insert(self) -> None:
        if not self._open():
            return
        doc = self._document
        n = len(doc.fitz_doc)
        after = ask_page_index(self, n, self._t("Insérer après la page (1–{n}) :").format(n=n))
        if after is None:
            return
        src, _ = QFileDialog.getOpenFileName(
            self, self._t("PDF source (vide = page blanche)"), "", "PDF (*.pdf)"
        )
        doc.checkpoint()
        insert_page(doc.fitz_doc, after, Path(src) if src else None)
        self._emit()

    def _split(self) -> None:
        if not self._open():
            return
        out = QFileDialog.getExistingDirectory(self, self._t("Dossier de sortie"))
        if not out:
            return
        try:
            paths = split_pdf(self._document.fitz_doc, Path(out))
            show_info(
                self,
                self._t("Diviser"),
                self._t("{n} fichier(s) dans :\n{out}").format(n=len(paths), out=out),
            )
        except Exception as e:
            show_error(self, self._t("Erreur"), str(e))

    def _merge(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self, self._t("PDF à fusionner"), "", "PDF (*.pdf)"
        )
        if not files:
            return
        out, _ = QFileDialog.getSaveFileName(self, self._t("PDF fusionné"), "", "PDF (*.pdf)")
        if not out:
            return
        try:
            out = ensure_suffix(out, ".pdf")
            from pdf_tsopy.operations.merge_toc import merge_with_bookmarks

            sources: list[tuple[str, Any]] = []
            own: Path | None = None
            doc = self._document
            if doc is not None and doc.is_open:
                dpath = doc.path
                if dpath:
                    own = Path(dpath).resolve()
                    name = Path(dpath).stem or "PDF"
                else:
                    name = "PDF"
                sources.append((name, doc.fitz_doc))
            for f in files:
                p = Path(f)
                if own is not None and p.resolve() == own:
                    continue
                sources.append((p.stem, p))
            merged = merge_with_bookmarks(sources)
            merged.save(out)
            merged.close()
            show_info(
                self,
                self._t("Fusionner"),
                self._t("PDF fusionné :\n{out}").format(out=out),
            )
        except Exception as e:
            show_error(self, self._t("Erreur"), str(e))

    def _invert(self) -> None:
        if not self._open():
            return
        doc = self._document
        doc.checkpoint()
        new_doc = invert_pages(doc.fitz_doc)
        doc.fitz_doc.close()
        doc.fitz_doc = new_doc
        self._emit()

    # --------------------------------------------------------------- crop
    def _crop(self) -> None:
        if not self._open():
            return
        widgets = getattr(self.viewer, "_page_widgets", [])
        idx = self.viewer.current_page_index
        if not widgets or idx < 0 or idx >= len(widgets):
            return
        self._crop_cancel()
        w = widgets[idx]
        self._crop_widget = w
        w.region_selected.connect(self._on_crop_region)
        w.start_region("crop")

    def _crop_cancel(self) -> None:
        w = self._crop_widget
        self._crop_widget = None
        if w is None:
            return
        try:
            w.region_selected.disconnect(self._on_crop_region)
        except (TypeError, RuntimeError):
            pass

    def _on_crop_region(self, page_index: int, action: str, rect: tuple) -> None:
        if action != "crop":
            return
        self._crop_cancel()
        if not self._open():
            return
        doc = self._document
        if page_index < 0 or page_index >= len(doc.fitz_doc):
            return
        try:
            page = doc.fitz_doc[page_index]
            r = pymupdf.Rect(*rect) & page.rect
            if r.is_empty or r.width < 4 or r.height < 4:
                return
            doc.checkpoint()
            crop_page(doc.fitz_doc, page_index, r)
            self._emit()
        except Exception as e:
            show_error(self, self._t("Erreur"), str(e))

    # ------------------------------------------------------------- resize
    def _resize(self) -> None:
        if not self._open():
            return
        doc = self._document
        dlg = PageSizeDialog(doc.fitz_doc, self.viewer.current_page_index, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        r = dlg.get_result()
        if not r:
            return
        checkpointed = False
        try:
            doc.checkpoint()
            checkpointed = True
            if r["scale"]:
                new_doc = resize_pages_scaled(
                    doc.fitz_doc, r["pages"], r["w"], r["h"], r["orientation"]
                )
                doc.fitz_doc.close()
                doc.fitz_doc = new_doc
            else:
                set_page_sizes(doc.fitz_doc, r["pages"], r["w"], r["h"], r["orientation"])
            self._emit()
        except Exception as e:
            self._rollback(checkpointed)
            show_error(
                self,
                self._t("Erreur"),
                self._t("Impossible de changer la taille des pages :\n{e}").format(e=e),
            )

    def _rollback(self, checkpointed: bool) -> None:
        if not checkpointed:
            return
        try:
            self._document.undo()
        except Exception:
            pass

    # -------------------------------------------------------------- pages
    def _delete_page(self) -> None:
        if not self._open():
            return
        doc = self._document
        n = len(doc.fitz_doc)
        idx = self.viewer.current_page_index
        if n <= 1:
            show_info(
                self,
                self._t("Pages"),
                self._t("Le document doit avoir au moins une page."),
            )
            return
        if idx < 0 or idx >= n:
            return
        answer = QMessageBox.question(
            self, self._t("Pages"), self._t("Supprimer la page {p} ?").format(p=idx + 1)
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            doc.checkpoint()
            doc.fitz_doc.delete_page(idx)
            self._emit()
        except Exception as e:
            show_error(
                self,
                self._t("Erreur"),
                self._t("Modification des pages impossible :\n{e}").format(e=e),
            )

    def _move_page(self) -> None:
        if not self._open():
            return
        doc = self._document
        n = len(doc.fitz_doc)
        idx = self.viewer.current_page_index
        if n <= 1 or idx < 0 or idx >= n:
            return
        target, ok = QInputDialog.getInt(
            self,
            self._t("Pages"),
            self._t("Déplacer la page {p} à la position (1–{n}) :").format(p=idx + 1, n=n),
            idx + 1,
            1,
            n,
        )
        if not ok or target - 1 == idx:
            return
        t = target - 1
        # PyMuPDF move_page(pno, to) inserts BEFORE page `to` (-1 = at the end).
        to = -1 if t >= n - 1 else (t + 1 if t > idx else t)
        try:
            doc.checkpoint()
            doc.fitz_doc.move_page(idx, to)
            self._emit()
        except Exception as e:
            show_error(
                self,
                self._t("Erreur"),
                self._t("Modification des pages impossible :\n{e}").format(e=e),
            )

    def _number_pages(self) -> None:
        if not self._open():
            return
        doc = self._document
        dlg = PageNumberDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        r = dlg.get_result()
        checkpointed = False
        try:
            doc.checkpoint()
            checkpointed = True
            add_page_numbers(
                doc.fitz_doc, r["position"], r["fmt"], r["start"], r["size"], r["skip_first"]
            )
            self._emit()
        except Exception as e:
            self._rollback(checkpointed)
            show_error(
                self,
                self._t("Erreur"),
                self._t("Numérotation impossible :\n{e}").format(e=e),
            )

    def _page_images(self) -> None:
        if not self._open():
            return
        idx = self.viewer.current_page_index
        if idx < 0 or idx >= len(self._document.fitz_doc):
            return
        ImagesDialog(self._document, idx, self).exec()
