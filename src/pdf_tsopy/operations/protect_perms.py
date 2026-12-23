# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
"""operations/protect_perms.py — Κρυπτογράφηση AES-256 με επιλεγμένα δικαιώματα (εκτύπωση, αντιγραφή, επεξεργασία…)."""
import pymupdf

# κλειδί → (σταθερά PyMuPDF)
PERMS = {
    "print": pymupdf.PDF_PERM_PRINT,
    "print_hq": pymupdf.PDF_PERM_PRINT_HQ,
    "copy": pymupdf.PDF_PERM_COPY,
    "modify": pymupdf.PDF_PERM_MODIFY,
    "annotate": pymupdf.PDF_PERM_ANNOTATE | pymupdf.PDF_PERM_FORM,
    "assemble": pymupdf.PDF_PERM_ASSEMBLE,
}
ALL = tuple(PERMS)


def permission_mask(allowed):
    """Η πρόσβαση για προσβασιμότητα (screen readers) επιτρέπεται πάντα."""
    mask = pymupdf.PDF_PERM_ACCESSIBILITY
    for k in allowed:
        mask |= PERMS[k]
    return mask


def encrypt_with_permissions(doc, save_path, user_pw, owner_pw, allowed):
    """Αποθηκεύει αντίγραφο με AES-256. Το doc δεν αλλάζει.
    user_pw κενός = ανοίγει χωρίς κωδικό (ισχύουν μόνο οι περιορισμοί)."""
    if not user_pw and not owner_pw:
        raise ValueError("no password")
    doc.save(str(save_path), encryption=pymupdf.PDF_ENCRYPT_AES_256,
             user_pw=user_pw or "", owner_pw=owner_pw or user_pw,
             permissions=permission_mask(allowed))


def unrestricted(allowed):
    return set(allowed) >= set(ALL)
