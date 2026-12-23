# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
operations/redaction.py — Redaction (Adobe Redact) για PDF-Tsopy 1.6.0
====================================================================
- Ψάχνει κείμενο σε όλο το PDF (ή σε επιλεγμένες σελίδες)
- Μαυρίζει / σβήνει ΠΡΑΓΜΑΤΙΚΑ το κείμενο (όχι απλό ορθογώνιο από πάνω)
- Υποστηρίζει: ακριβή φράση, case-insensitive, regex, λίστα όρων
- Χειροκίνητο redaction: λίστα από (page, rect) που δίνει ο χρήστης
- Χρώμα: μαύρο (default Adobe), λευκό, γκρι, κόκκινο
- Μετά το apply, το κείμενο ΔΕΝ μπορεί να γίνει copy/paste / select
"""
from __future__ import annotations
import re
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None


def _norm(text: str) -> str:
    return (text or "").strip()


def find_redactions(doc, terms, pages=None, case_sensitive=False, use_regex=False):
    """
    Βρίσκει όλα τα rects για redaction.
    doc: fitz Document (ανοιχτό)
    terms: list[str] — όροι ή regex patterns
    pages: None = όλες, αλλιώς list[int] 0-based
    Επιστρέφει: dict {page_index: [(rect, matched_text), ...]}
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF (fitz) is required")
    terms = [_norm(t) for t in (terms or []) if _norm(t)]
    if not terms:
        return {}
    page_idx = list(range(len(doc))) if pages is None else [p for p in pages if 0 <= p < len(doc)]
    flags = 0 if case_sensitive else re.IGNORECASE
    patterns = []
    for t in terms:
        if use_regex:
            try:
                patterns.append(re.compile(t, flags))
            except re.error:
                patterns.append(re.compile(re.escape(t), flags))
        else:
            patterns.append(re.compile(re.escape(t), flags))
    out = {}
    for pi in page_idx:
        page = doc[pi]
        # Παίρνουμε όλο το κείμενο με blocks για να βρούμε θέσεις
        # Χρησιμοποιούμε search_for για κάθε όρο (γρήγορο + ακριβές)
        found = []
        if use_regex:
            # Regex: ψάχνουμε σε words
            words = page.get_text("words")  # x0,y0,x1,y1,word,block,line,word_no
            full = page.get_text()
            for pat in patterns:
                for m in pat.finditer(full):
                    txt = m.group(0)
                    # Βρες rects για αυτό το κείμενο (μπορεί να είναι σε πολλές γραμμές)
                    for r in page.search_for(txt):
                        found.append((r, txt))
        else:
            for t in terms:
                for r in page.search_for(t):
                    found.append((r, t))
        if found:
            # Αφαίρεση διπλότυπων (ίδιο rect + ίδιο κείμενο)
            seen = set()
            uniq = []
            for r, t in found:
                key = (round(r.x0,1), round(r.y0,1), round(r.x1,1), round(r.y1,1), t)
                if key not in seen:
                    seen.add(key)
                    uniq.append((r, t))
            out[pi] = uniq
    return out


def apply_redactions(doc, redactions, fill=(0,0,0), apply_text_removal=True):
    """
    Εφαρμόζει redaction.
    redactions: dict {page_index: [(fitz.Rect, text), ...]}  ή  {page_index: [fitz.Rect, ...]}
    fill: (r,g,b) 0-1 — (0,0,0)=μαύρο, (1,1,1)=λευκό, (0.5,0.5,0.5)=γκρι
    Επιστρέφει: (total_count, per_page_dict)
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF (fitz) is required")
    total = 0
    per_page = {}
    for pi, items in (redactions or {}).items():
        if not (0 <= pi < len(doc)):
            continue
        page = doc[pi]
        rects = []
        for it in items:
            if isinstance(it, tuple) and len(it) >= 1:
                rects.append(it[0])
            else:
                rects.append(it)
        if not rects:
            continue
        for r in rects:
            # Μικρό padding για να μην μείνει μισό γράμμα
            rr = fitz.Rect(r.x0 - 1, r.y0 - 1, r.x1 + 1, r.y1 + 1)
            page.add_redact_annot(rr, fill=fill)
        if apply_text_removal:
            page.apply_redactions()
        else:
            # Χωρίς apply, οι annots μένουν — δεν το θέλουμε, κάνουμε apply πάντα
            page.apply_redactions()
        per_page[pi] = len(rects)
        total += len(rects)
    return total, per_page


def redact_terms(doc, terms, pages=None, case_sensitive=False, use_regex=False, fill=(0,0,0)):
    """Ψάχνει + εφαρμόζει σε ένα βήμα. Επιστρέφει (total, per_page, found_dict)."""
    found = find_redactions(doc, terms, pages=pages, case_sensitive=case_sensitive, use_regex=use_regex)
    total, per_page = apply_redactions(doc, found, fill=fill)
    return total, per_page, found


def count_matches(doc, terms, pages=None, case_sensitive=False, use_regex=False):
    """Μόνο μέτρημα, χωρίς αλλαγή. Χρήσιμο για preview πριν το Apply."""
    found = find_redactions(doc, terms, pages=pages, case_sensitive=case_sensitive, use_regex=use_regex)
    total = sum(len(v) for v in found.values())
    return total, found
