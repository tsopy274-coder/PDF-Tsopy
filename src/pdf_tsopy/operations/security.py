# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
operations/security.py — Προστασία PDF με κωδικό, όπως το Acrobat Pro.

Τι κάνει:
- Κωδικός ανοίγματος (user password): χωρίς αυτόν το PDF δεν ανοίγει καθόλου.
- Κωδικός δικαιωμάτων (owner password): ανοίγει για ανάγνωση, αλλά
  απαγορεύει εκτύπωση / αντιγραφή / επεξεργασία / προσθήκη σχολίων,
  ανάλογα με τις επιλογές.
- Αφαίρεση προστασίας (αν ξέρεις τον κωδικό).
- Έλεγχος αν ένα PDF είναι κλειδωμένο και με τι δικαιώματα.

Πώς δουλεύει στο PyMuPDF:
- doc.authenticate(password) -> True αν ο κωδικός είναι σωστός.
- doc.save(..., encryption=PDF_ENCRYPT_AES_256, user_pw=..., owner_pw=...,
  permissions=...) -> αποθήκευση με κρυπτογράφηση AES-256.
- doc.permissions -> bitmask με τα δικαιώματα του τρέχοντος χρήστη.

ΔΕΝ αποθηκεύουμε ποτέ κωδικούς μέσα στον κώδικα. Ο χρήστης τον
πληκτρολογεί κάθε φορά στο παράθυρο διαλόγου.
"""
from __future__ import annotations

from pathlib import Path

import pymupdf
from pdf_tsopy.messages import msg as _msg

# --- Δικαιώματα PyMuPDF (bitmask) ---
# Τα ονόματα είναι όπως τα δίνει το PyMuPDF / PDF spec.
PERM_PRINT = pymupdf.PDF_PERM_PRINT            # Εκτύπωση
PERM_MODIFY = pymupdf.PDF_PERM_MODIFY           # Επεξεργασία
PERM_COPY = pymupdf.PDF_PERM_COPY               # Αντιγραφή κειμένου / εικόνων
PERM_ANNOTATE = pymupdf.PDF_PERM_ANNOTATE      # Σχόλια / σημειώσεις
PERM_FILL_FORM = pymupdf.PDF_PERM_FILL_FORM    # Συμπλήρωση φορμών
PERM_ACCESSIBILITY = pymupdf.PDF_PERM_ACCESSIBILITY  # Προσβασιμότητα (screen reader)
PERM_ASSEMBLE = pymupdf.PDF_PERM_ASSEMBLE      # Συναρμολόγηση (σελίδες)
PERM_PRINT_HIGH = pymupdf.PDF_PERM_PRINT_HIGH  # Εκτύπωση υψηλής ποιότητας

PERM_ALL = (
    PERM_PRINT | PERM_MODIFY | PERM_COPY | PERM_ANNOTATE
    | PERM_FILL_FORM | PERM_ACCESSIBILITY | PERM_ASSEMBLE | PERM_PRINT_HIGH
)

# Προεπιλογές σαν το Acrobat:
# "Να επιτρέπεται η εκτύπωση" / "Να επιτρέπεται η αντιγραφή" κτλ.
PRESETS = {
    # Μόνο ανάγνωση: τίποτα άλλο δεν επιτρέπεται
    "read_only": 0,
    # Ανάγνωση + εκτύπωση
    "print_only": PERM_PRINT | PERM_PRINT_HIGH | PERM_ACCESSIBILITY,
    # Ανάγνωση + εκτύπωση + αντιγραφή
    "print_copy": PERM_PRINT | PERM_PRINT_HIGH | PERM_COPY | PERM_ACCESSIBILITY,
    # Ανάγνωση + εκτύπωση + αντιγραφή + σχόλια + φόρμες
    "comment_fill": (
        PERM_PRINT | PERM_PRINT_HIGH | PERM_COPY | PERM_ANNOTATE
        | PERM_FILL_FORM | PERM_ACCESSIBILITY
    ),
    # Όλα επιτρέπονται (ίδιο με χωρίς owner password)
    "all": PERM_ALL,
}


def is_encrypted(doc: pymupdf.Document) -> bool:
    """True αν το έγγραφο είναι κρυπτογραφημένο."""
    try:
        return bool(doc.is_encrypted)
    except AttributeError:
        return bool(getattr(doc, "needs_pass", False))


def needs_password(doc: pymupdf.Document) -> bool:
    """True αν χρειάζεται κωδικό για να ανοίξει."""
    return bool(getattr(doc, "needs_pass", False))


def try_password(doc: pymupdf.Document, password: str) -> bool:
    """Δοκιμάζει έναν κωδικό. Επιστρέφει True αν είναι σωστός."""
    if not password:
        return False
    try:
        return bool(doc.authenticate(password))
    except Exception:
        return False


def get_permissions(doc: pymupdf.Document) -> int:
    """Επιστρέφει το bitmask δικαιωμάτων του τρέχοντος χρήστη."""
    try:
        return int(doc.permissions)
    except Exception:
        return 0


def has_permission(doc: pymupdf.Document, perm: int) -> bool:
    return bool(get_permissions(doc) & perm)


def permission_summary(doc: pymupdf.Document) -> dict:
    """Λεξικό με τα δικαιώματα σε μορφή True/False, για το UI."""
    p = get_permissions(doc)
    return {
        "print": bool(p & PERM_PRINT),
        "print_high": bool(p & PERM_PRINT_HIGH),
        "modify": bool(p & PERM_MODIFY),
        "copy": bool(p & PERM_COPY),
        "annotate": bool(p & PERM_ANNOTATE),
        "fill_form": bool(p & PERM_FILL_FORM),
        "accessibility": bool(p & PERM_ACCESSIBILITY),
        "assemble": bool(p & PERM_ASSEMBLE),
    }


def build_permissions(
    allow_print: bool = True,
    allow_copy: bool = False,
    allow_modify: bool = False,
    allow_annotate: bool = False,
    allow_fill_form: bool = True,
    allow_assemble: bool = False,
) -> int:
    """Φτιάχνει το bitmask από τα checkboxes του παραθύρου."""
    perms = PERM_ACCESSIBILITY  # η προσβασιμότητα μένει πάντα ανοιχτή
    if allow_print:
        perms |= PERM_PRINT | PERM_PRINT_HIGH
    if allow_copy:
        perms |= PERM_COPY
    if allow_modify:
        perms |= PERM_MODIFY
    if allow_annotate:
        perms |= PERM_ANNOTATE
    if allow_fill_form:
        perms |= PERM_FILL_FORM
    if allow_assemble:
        perms |= PERM_ASSEMBLE
    return perms


def _validate_passwords(user_pw: str, owner_pw: str) -> None:
    if user_pw is not None and len(user_pw) < 1:
        raise ValueError(_msg("Ο κωδικός ανοίγματος δεν μπορεί να είναι κενός."))
    # Αν δοθεί μόνο owner_pw, το PyMuPDF τον χρησιμοποιεί και για άνοιγμα
    # σε μερικές εκδόσεις — γι' αυτό απαιτούμε ρητά user_pw αν θέλουμε κλείδωμα.
    if owner_pw and user_pw and owner_pw == user_pw:
        # Επιτρέπεται (όπως στο Acrobat), αλλά το σημειώνουμε:
        # τότε όποιος ξέρει τον κωδικό ανοίγματος έχει και πλήρη δικαιώματα.
        pass


def encrypt_pdf(
    src: Path | str,
    dst: Path | str,
    user_pw: str,
    owner_pw: str | None = None,
    permissions: int = PERM_ALL,
) -> Path:
    """Κλειδώνει ένα PDF και το αποθηκεύει στο dst. Το src δεν αλλάζει.

    user_pw: κωδικός ανοίγματος (υποχρεωτικός για κλείδωμα).
    owner_pw: κωδικός δικαιωμάτων (αν δεν δοθεί, = user_pw).
    permissions: bitmask από build_permissions() ή PRESETS.

    Επιστρέφει το Path του dst.
    """
    src = Path(src)
    dst = Path(dst)
    if not user_pw:
        raise ValueError(_msg("Χρειάζεται κωδικός ανοίγματος για να κλειδώσει το PDF."))
    _validate_passwords(user_pw, owner_pw or "")

    doc = pymupdf.open(str(src))
    try:
        # Αν το src είναι ήδη κλειδωμένο και δεν έχει γίνει authenticate,
        # το save θα αποτύχει — το πιάνουμε με καθαρό μήνυμα.
        if getattr(doc, "needs_pass", False):
            raise ValueError(
                _msg("Το αρχείο είναι ήδη κλειδωμένο. Άνοιξέ το πρώτα με τον κωδικό του.")
            )
        doc.save(
            str(dst),
            encryption=pymupdf.PDF_ENCRYPT_AES_256,  # AES-256, όπως το Acrobat
            user_pw=user_pw,
            owner_pw=owner_pw or user_pw,
            permissions=permissions,
            garbage=4,
            deflate=True,
        )
    finally:
        doc.close()
    return dst


def decrypt_pdf(
    src: Path | str,
    dst: Path | str,
    password: str,
) -> Path:
    """Ξεκλειδώνει ένα PDF (αφαιρεί κάθε προστασία) και το αποθηκεύει στο dst.

    password: ο κωδικός ανοίγματος ή ο κωδικός δικαιωμάτων.
    Αν ο κωδικός είναι λάθος -> ValueError.
    """
    src = Path(src)
    dst = Path(dst)
    doc = pymupdf.open(str(src))
    try:
        if getattr(doc, "needs_pass", False):
            if not doc.authenticate(password):
                raise ValueError(_msg("Λάθος κωδικός. Το PDF δεν ξεκλειδώθηκε."))
        # Αποθήκευση χωρίς encryption = αφαίρεση προστασίας
        doc.save(str(dst), garbage=4, deflate=True)
    finally:
        doc.close()
    return dst


def change_passwords(
    src: Path | str,
    dst: Path | str,
    old_password: str,
    new_user_pw: str,
    new_owner_pw: str | None = None,
    permissions: int = PERM_ALL,
) -> Path:
    """Αλλάζει κωδικούς σε ήδη κλειδωμένο PDF."""
    src = Path(src)
    dst = Path(dst)
    doc = pymupdf.open(str(src))
    try:
        if getattr(doc, "needs_pass", False):
            if not doc.authenticate(old_password):
                raise ValueError(_msg("Λάθος παλιός κωδικός."))
        if not new_user_pw:
            raise ValueError(_msg("Ο νέος κωδικός ανοίγματος δεν μπορεί να είναι κενός."))
        doc.save(
            str(dst),
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw=new_user_pw,
            owner_pw=new_owner_pw or new_user_pw,
            permissions=permissions,
            garbage=4,
            deflate=True,
        )
    finally:
        doc.close()
    return dst
