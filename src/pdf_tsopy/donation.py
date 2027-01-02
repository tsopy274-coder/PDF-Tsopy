# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
donation.py — Πρόσκληση δωρεάς και ενεργοποίηση με κωδικό
==========================================================
1. Σε κάθε εκκίνηση αυξάνεται ένας μετρητής (QSettings "Bit-Scripts"/"PDF-Tsopy").
2. Τα πρώτα FREE_LAUNCHES (20) ανοίγματα όλα δουλεύουν και δεν βγαίνει φόρμα.
3. Από το 21ο άνοιγμα εμφανίζεται η φόρμα. Αν ο χρήστης πατήσει «Συνέχεια χωρίς
   δωρεά», η εφαρμογή ανοίγει σε ΠΕΡΙΟΡΙΣΜΕΝΗ λειτουργία (Επεξεργασία και
   Μετατροπή κλειδωμένες) και η φόρμα ξαναβγαίνει μετά από REMIND_EVERY ανοίγματα.
4. Με έγκυρο κωδικό όλα ξεκλειδώνουν, μέχρι να αλλάξει το LICENSE_LINE.

Για δοκιμές: με PDF_TSOPY_NO_DONATE=1 απενεργοποιούνται όλα.
"""
from __future__ import annotations

import os

from PyQt6.QtCore import QSettings

from pdf_tsopy.licensing import LICENSE_LINE, TRIAL_LAUNCHES, verify_code
from pdf_tsopy.messages import msg as _msg

FREE_LAUNCHES = TRIAL_LAUNCHES   # ανοίγματα χωρίς πρόσκληση (μία πηγή αλήθειας: licensing.py)
REMIND_EVERY = 10      # μετά από «Συνέχεια χωρίς δωρεά», ξανά ύστερα από τόσα ανοίγματα

_KEY_COUNT = "donation/launch_count"
_KEY_CODE = "donation/code"
_KEY_NEXT = "donation/next_prompt_at"
_KEY_LINE = "donation/seen_line"
_KEY_SIG = "donation/online_sig"        # υπογραφή server για κωδικούς TSOPY-3 (online ενεργοποίηση)
_KEY_DEV = "donation/online_device"


def _settings() -> QSettings:
    return QSettings("Bit-Scripts", "PDF-Tsopy")


def _disabled() -> bool:
    return bool(os.environ.get("PDF_TSOPY_NO_DONATE"))


def is_activated() -> bool:
    """True αν υπάρχει έγκυρος κωδικός: είτε παλιός offline (TSOPY-2…), είτε online (TSOPY-3…)
    με υπογραφή του server για ΑΥΤΟΝ τον υπολογιστή."""
    s = _settings()
    code = str(s.value(_KEY_CODE, "") or "")
    if not code:
        return False
    if verify_code(code, LICENSE_LINE):
        return True
    try:
        from pdf_tsopy import online_activation as oa
        return oa.verify_saved(code, str(s.value(_KEY_SIG, "") or ""), str(s.value(_KEY_DEV, "") or ""))
    except Exception:
        return False


def _warn(status: str) -> None:
    """Μήνυμα για την online ενεργοποίηση (το παράθυρο ενεργοποίησης δείχνει μόνο «λάθος κωδικός»)."""
    try:
        from PyQt6.QtWidgets import QMessageBox
        from pdf_tsopy import online_activation as oa
        try:
            from pdf_tsopy.i18n import get_language
            lang = (get_language() or "el")[:2]
        except Exception:
            lang = "el"
        text = oa.message_for(status, lang)
        if text:
            QMessageBox.warning(None, "PDF-Tsopy", text)
    except Exception:
        pass


def _network_blocked_setting() -> bool:
    """Η ενεργοποίηση μπορεί να ανοίξει πριν εφαρμοστεί η ρύθμιση δικτύου στην εκκίνηση."""
    try:
        from pdf_tsopy import settings
        return settings.network_blocked()
    except Exception:
        return False


def activate(code: str) -> bool:
    """Ελέγχει τον κωδικό και, αν είναι έγκυρος, τον αποθηκεύει.
    TSOPY-2…: offline όπως πριν.  TSOPY-3…: ενεργοποίηση μία φορά μέσω server."""
    code = (code or "").strip().upper()
    if verify_code(code, LICENSE_LINE):
        _settings().setValue(_KEY_CODE, code)
        return True
    try:
        from pdf_tsopy import online_activation as oa
    except Exception:
        return False
    if not oa.is_online_code(code):
        return False
    from pdf_tsopy import network
    if network.is_blocked() or _network_blocked_setting():
        from PyQt6.QtWidgets import QMessageBox
        from pdf_tsopy.messages import msg
        QMessageBox.warning(None, "PDF-Tsopy", msg("Οι συνδέσεις στο Internet είναι μπλοκαρισμένες (Βοήθεια › Συνδέσεις Internet)."))
        return False
    status, sig, dev = oa.activate_online(code)
    if status == "ok":
        s = _settings()
        s.setValue(_KEY_CODE, oa.normalize(code))
        s.setValue(_KEY_SIG, sig)
        s.setValue(_KEY_DEV, dev)
        return True
    _warn(status)
    return False


def register_launch() -> int:
    """Αυξάνει τον μετρητή εκκινήσεων και επιστρέφει την τρέχουσα τιμή."""
    s = _settings()
    if str(s.value(_KEY_LINE, "") or "") != LICENSE_LINE:
        s.setValue(_KEY_LINE, LICENSE_LINE)
        s.remove(_KEY_NEXT)
    count = int(s.value(_KEY_COUNT, 0, type=int)) + 1
    s.setValue(_KEY_COUNT, count)
    return count


def should_prompt(count: int) -> bool:
    if is_activated():
        return False
    next_at = int(_settings().value(_KEY_NEXT, FREE_LAUNCHES + 1, type=int))
    return count >= next_at


def postpone(count: int) -> None:
    _settings().setValue(_KEY_NEXT, count + REMIND_EVERY)


def is_restricted() -> bool:
    """True όταν η δοκιμή έληξε και δεν υπάρχει έγκυρος κωδικός:
    τότε η Επεξεργασία και η Μετατροπή είναι απενεργοποιημένες."""
    if _disabled() or is_activated():
        return False
    count = int(_settings().value(_KEY_COUNT, 0, type=int))
    return count > FREE_LAUNCHES


def run_startup_prompt() -> None:
    """Καλείται ΜΙΑ φορά σε κάθε εκκίνηση, αμέσως μετά τη δημιουργία του QApplication."""
    if _disabled():
        return
    count = register_launch()
    if not should_prompt(count):
        return
    from pdf_tsopy.ui.activation_dialog import ActivationDialog
    ActivationDialog().exec()
    if not is_activated():
        postpone(count)


def require_activation(parent=None) -> bool:
    """Για τις κλειδωμένες λειτουργίες. Επιστρέφει True αν επιτρέπεται η συνέχεια."""
    if not is_restricted():
        return True
    from PyQt6.QtWidgets import QMessageBox
    from pdf_tsopy.ui.activation_dialog import ActivationDialog
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Information)
    box.setWindowTitle("PDF-Tsopy")
    box.setText(_msg("Η λειτουργία αυτή είναι απενεργοποιημένη χωρίς κωδικό ενεργοποίησης."))
    box.setInformativeText(_msg("Θέλετε να εισάγετε κωδικό ενεργοποίησης;"))
    box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    if box.exec() == QMessageBox.StandardButton.Yes:
        ActivationDialog(parent).exec()
    return not is_restricted()


def maybe_show(parent=None) -> None:
    """Παλιό API: δεν χρησιμοποιείται πια."""
    return