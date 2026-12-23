# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Κρυπτογράφηση και αποκρυπτογράφηση PDF. Προδιαγραφή: docs/specs/operations_protect.md"""
from __future__ import annotations

from pathlib import Path

import pymupdf


def decrypt(doc: pymupdf.Document, password: str) -> bool:
    """Ξεκλειδώνει το έγγραφο στη μνήμη. True αν ο κωδικός είναι σωστός (ή δεν χρειάζεται)."""
    try:
        if doc.is_encrypted or doc.needs_pass:
            return doc.authenticate(password or "") > 0
        # Χωρίς κωδικό ανοίγματος αλλά με περιορισμούς: ο κωδικός ιδιοκτήτη τους άρει.
        if password:
            return doc.authenticate(password) > 0
        return True
    except Exception:  # noqa: BLE001
        return False


def encrypt(doc: pymupdf.Document, path: str | Path, user_password: str,
            owner_password: str | None = None) -> None:
    """Γράφει αντίγραφο με AES-256 στο `path`. Το `doc` δεν αλλάζει."""
    if not user_password and not owner_password:
        raise ValueError("no password")
    doc.save(
        str(path),
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw=user_password or "",
        owner_pw=owner_password or user_password,
    )
