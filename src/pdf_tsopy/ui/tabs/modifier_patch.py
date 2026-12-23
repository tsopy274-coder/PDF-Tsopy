# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Αναβαθμίζει τη «Προσθήκη κειμένου» της καρτέλας Επεξεργασία (TabModifier) ώστε να
αναγνωρίζει αυτόματα τη γραμματοσειρά του εγγράφου και να δίνει επιλογή γραμματοσειράς.

Η TabModifier είναι ήδη μεταγλωττισμένη (.pyc)· αντικαθιστούμε δύο μεθόδους της χωρίς να την αγγίξουμε:
  _add_text            → νέος διάλογος (κείμενο, γραμματοσειρά, μέγεθος, χρώμα)
  _on_item_committed   → πριν την τοποθέτηση ισχύει η γραμματοσειρά του πλαισίου· μετά καθαρίζεται η προσωρινή επιλογή
"""
from __future__ import annotations

from PyQt6.QtWidgets import QMessageBox

from pdf_tsopy.operations import fonts


def install(tab_cls) -> None:
    if getattr(tab_cls, "_font_patch_installed", False):
        return
    orig_commit = tab_cls._on_item_committed

    def _add_text(self):
        doc = self._get_doc()
        if not doc.is_open:
            QMessageBox.warning(self, self._t("Attention"), self._t("Ouvrez d'abord un PDF."))
            return
        page_index = int(getattr(self.viewer, "current_page_index", 0) or 0)
        try:
            page = doc.fitz_doc[page_index]
        except Exception:
            page = None
        from pdf_tsopy.ui.add_text_dialog import ask_new_text
        data = ask_new_text(self, page)
        if not data:
            return
        fonts.set_text_font_override(data["text"], data["font_kwargs"])
        item_data = {"type": "text", "text": data["text"], "fontsize": data["fontsize"], "color": data["color"],
                     "font_family": data.get("font_family"), "font_kwargs": data.get("font_kwargs") or {},
                     "bold": bool(data.get("bold")), "italic": bool(data.get("italic"))}
        try:
            self._start_placing(item_data, page_index)
        except Exception:
            fonts.clear_text_font_override()
            raise
        item = getattr(self, "_floating", None)
        cancelled = getattr(item, "cancelled", None)
        if cancelled is not None:
            cancelled.connect(fonts.clear_text_font_override)

    def _on_item_committed(self, result, page_index):
        try:
            # ο χρήστης μπορεί να άλλαξε γραμματοσειρά/έντονα/πλάγια μέσα στο πλαίσιο
            if isinstance(result, dict) and result.get("type") == "text" and result.get("font_kwargs"):
                fonts.set_text_font_override(str(result.get("text", "")), result["font_kwargs"])
            return orig_commit(self, result, page_index)
        finally:
            fonts.clear_text_font_override()

    tab_cls._add_text = _add_text
    tab_cls._on_item_committed = _on_item_committed
    tab_cls._font_patch_installed = True
