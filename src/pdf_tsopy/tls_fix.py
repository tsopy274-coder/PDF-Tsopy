# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""tls_fix.py — HTTPS με πιστοποιητικά Windows + certifi
=====================================================
Σε μερικούς υπολογιστές λείπει κάποια ρίζα πιστοποιητικών από το κατάστημα των Windows και οι
συνδέσεις (έλεγχος ενημερώσεων, στατιστικά) αποτυγχάνουν με «CERTIFICATE_VERIFY_FAILED».
Εδώ ΠΡΟΣΤΙΘΕΤΑΙ στο ήδη υπάρχον σύνολο εμπιστευόμενων πιστοποιητικών και το πακέτο certifi
(οι γνωστές δημόσιες αρχές πιστοποίησης). Ο έλεγχος του πιστοποιητικού ΔΕΝ απενεργοποιείται.
"""
from __future__ import annotations

import ssl


def install() -> bool:
    try:
        import certifi
        cafile = certifi.where()
    except Exception:
        return False
    original = ssl._create_default_https_context
    if getattr(original, "_tsopy_certifi", False):
        return True

    def _ctx(*args, **kwargs):
        ctx = original(*args, **kwargs)
        try:
            ctx.load_verify_locations(cafile=cafile)
        except Exception:
            pass
        return ctx

    _ctx._tsopy_certifi = True
    ssl._create_default_https_context = _ctx
    # Το κοινό opener του urllib κρατά το context από την πρώτη χρήση του: το ξαναφτιάχνουμε.
    try:
        import urllib.request
        urllib.request._opener = None
    except Exception:
        pass
    return True


install()
