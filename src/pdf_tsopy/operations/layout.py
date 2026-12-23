# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""operations/layout.py — Αναδίπλωση κειμένου (word wrap) για εγγραφή στο PDF."""
from __future__ import annotations
from typing import Callable


def wrap_lines(text: str, measure: Callable[[str], float], max_width: float) -> list[str]:
    """Σπάει το `text` σε γραμμές πλάτους ≤ `max_width`.

    - Σέβεται τις αλλαγές γραμμής ``\\n`` (κενή γραμμή → κενή γραμμή στο αποτέλεσμα).
    - Σπάει στα κενά· λέξη μεγαλύτερη από το πλάτος σπάει ανά χαρακτήρα.
    - `measure(s)` επιστρέφει το πλάτος του `s` στις ίδιες μονάδες με το `max_width`.
    """
    lines: list[str] = []
    for para in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        cur = ""
        for word in para.split(" "):
            cand = word if not cur else cur + " " + word
            if measure(cand) <= max_width:
                cur = cand
                continue
            if cur:
                lines.append(cur)
                cur = ""
            # λέξη που δεν χωράει ούτε μόνη της → σπάσιμο ανά χαρακτήρα
            while len(word) > 1 and measure(word) > max_width:
                k = 1
                while k < len(word) and measure(word[:k + 1]) <= max_width:
                    k += 1
                lines.append(word[:k])
                word = word[k:]
            cur = word
        lines.append(cur)
    return lines
