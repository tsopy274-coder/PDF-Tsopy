# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Προσθέτει κουμπιά «Διαγραφή σελίδας» και «Μετακίνηση σελίδας» στην καρτέλα Σελίδα (PDF-Tsopy 1.7).
Χρήση:  python patch_pages.py <φάκελος src\\pdf_tsopy>
Αλλάζει: ui/tabs/tab_page.py (κάνει .bak). Μπορεί να τρέξει δεύτερη φορά χωρίς πρόβλημα."""
import os, shutil, sys

root = sys.argv[1]
rel = os.path.join("ui", "tabs", "tab_page.py")
p = os.path.join(root, rel)
with open(p, "rb") as f:
    raw = f.read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
if "_btn_del" in s:
    print("ΗΔΗ ΕΦΑΡΜΟΣΜΕΝΟ:", rel)
    sys.exit(0)

NEW_FB = '''_FB = {
    "Gérer les pages": {"el": "Σελίδες", "en": "Pages", "de": "Seiten"},
    "Supprimer\\npage": {"el": "Διαγραφή\\nσελίδας", "en": "Delete\\npage", "de": "Seite\\nlöschen"},
    "Déplacer\\npage": {"el": "Μετακίνηση\\nσελίδας", "en": "Move\\npage", "de": "Seite\\nverschieben"},
    "Supprimer la page {0} ?": {
        "el": "Να διαγραφεί η σελίδα {0};", "en": "Delete page {0}?", "de": "Seite {0} löschen?"},
    "Le document doit garder au moins une page.": {
        "el": "Το έγγραφο πρέπει να έχει τουλάχιστον μία σελίδα.",
        "en": "The document must keep at least one page.",
        "de": "Das Dokument muss mindestens eine Seite behalten."},
    "Déplacer la page {0} vers la position (1–{1}) :": {
        "el": "Μετακίνηση της σελίδας {0} στη θέση (1–{1}):",
        "en": "Move page {0} to position (1–{1}):",
        "de": "Seite {0} an Position (1–{1}) verschieben:"},
    "Impossible de modifier les pages :\\n{0}": {
        "el": "Δεν έγινε η αλλαγή στις σελίδες:\\n{0}",
        "en": "Could not change the pages:\\n{0}",
        "de": "Die Seiten konnten nicht geändert werden:\\n{0}"},
'''

METHODS = '''    def _t(self, key: str) -> str:
        return tr_fb("TabPage", key, _FB)

    def _delete_page(self):
        """Διαγράφει την τρέχουσα σελίδα (με επιβεβαίωση και δυνατότητα Αναίρεσης)."""
        if not self.document.is_open:
            return
        n = len(self.document.fitz_doc)
        idx = self.viewer.current_page_index
        if n <= 1:
            show_info(self, self._t("Gérer les pages"), self._t("Le document doit garder au moins une page."))
            return
        if not (0 <= idx < n):
            return
        ans = QMessageBox.question(self, self._t("Gérer les pages"),
                                   self._t("Supprimer la page {0} ?").format(idx + 1))
        if ans != QMessageBox.StandardButton.Yes:
            return
        try:
            self.document.checkpoint()
            self.document.fitz_doc.delete_page(idx)
            self.document.changed.emit()
        except Exception as e:
            show_error(self, self._t("Gérer les pages"),
                       self._t("Impossible de modifier les pages :\\n{0}").format(e))

    def _move_page(self):
        """Μετακινεί την τρέχουσα σελίδα σε νέα θέση."""
        if not self.document.is_open:
            return
        n = len(self.document.fitz_doc)
        idx = self.viewer.current_page_index
        if n <= 1 or not (0 <= idx < n):
            return
        target, ok = QInputDialog.getInt(
            self, self._t("Gérer les pages"),
            self._t("Déplacer la page {0} vers la position (1–{1}) :").format(idx + 1, n),
            idx + 1, 1, n)
        if not ok or target - 1 == idx:
            return
        t = target - 1
        # PyMuPDF move_page(pno, to): η σελίδα μπαίνει ΠΡΙΝ από τη σελίδα «to» (-1 = στο τέλος)
        to = -1 if t >= n - 1 else (t + 1 if t > idx else t)
        try:
            self.document.checkpoint()
            self.document.fitz_doc.move_page(idx, to)
            self.document.changed.emit()
        except Exception as e:
            show_error(self, self._t("Gérer les pages"),
                       self._t("Impossible de modifier les pages :\\n{0}").format(e))

'''

edits = [
    ("from PyQt6.QtWidgets import QWidget, QHBoxLayout, QFileDialog, QDialog\n",
     "from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QFileDialog, QDialog,\n"
     "                             QMessageBox, QInputDialog)\n"),
    ("_FB = {\n", NEW_FB),
    ("        layout.addWidget(grp_layout)\n",
     "        layout.addWidget(grp_layout)\n\n"
     "        # ── Groupe Pages (διαγραφή / μετακίνηση) ────────────────────────────\n"
     "        grp_pages = RibbonGroup(tr_fb(\"TabPage\", \"Gérer les pages\", _FB))\n"
     "        self._btn_del  = RibbonButton(\"🗑\", tr_fb(\"TabPage\", \"Supprimer\\npage\", _FB))\n"
     "        self._btn_move = RibbonButton(\"↕\", tr_fb(\"TabPage\", \"Déplacer\\npage\", _FB))\n"
     "        grp_pages.add(self._btn_del, self._btn_move)\n"
     "        layout.addWidget(grp_pages)\n"),
    ("        self._btn_size.clicked.connect(self._resize)\n",
     "        self._btn_size.clicked.connect(self._resize)\n"
     "        self._btn_del.clicked.connect(self._delete_page)\n"
     "        self._btn_move.clicked.connect(self._move_page)\n"),
    ("    def _resize(self):\n", METHODS + "    def _resize(self):\n"),
]
for old, new in edits:
    if s.count(old) != 1:
        sys.exit("ΣΤΟΠ: δεν βρέθηκε μία φορά το κομμάτι:\n" + old)
    s = s.replace(old, new)
compile(s, p, "exec")
shutil.copy2(p, p + ".bak")
if crlf:
    s = s.replace("\n", "\r\n")
with open(p, "wb") as f:
    f.write(s.encode("utf-8"))
print("OK:", rel)
