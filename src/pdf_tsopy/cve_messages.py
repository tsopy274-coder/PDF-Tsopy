# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""pdf_tsopy/cve_messages.py — Μηνύματα «καμία ευπάθεια» σε 4 γλώσσες (el, en, fr, de)."""
from __future__ import annotations

DEFAULT_LANG = "fr"   # γλώσσα-πηγή του project

# Πλήρες μήνυμα. "one": ενικός (count == 1), "other": όλες οι υπόλοιπες τιμές.
CVE_NONE_MESSAGES: dict[str, dict[str, str]] = {
    "el": {
        "one":   "Δεν εντοπίστηκαν ευπάθειες CVE (αναλύθηκε {count} πακέτο).",
        "other": "Δεν εντοπίστηκαν ευπάθειες CVE (αναλύθηκαν {count} πακέτα).",
    },
    "en": {
        "one":   "No CVE vulnerabilities detected ({count} package scanned).",
        "other": "No CVE vulnerabilities detected ({count} packages scanned).",
    },
    "fr": {
        "one":   "Aucune vulnérabilité CVE détectée ({count} paquet analysé).",
        "other": "Aucune vulnérabilité CVE détectée ({count} paquets analysés).",
    },
    "de": {
        "one":   "Keine CVE-Schwachstellen erkannt ({count} Paket analysiert).",
        "other": "Keine CVE-Schwachstellen erkannt ({count} Pakete analysiert).",
    },
    "it": {
        'one': "Nessuna vulnerabilità CVE rilevata ({count} pacchetto analizzato).",
        'other': "Nessuna vulnerabilità CVE rilevata ({count} pacchetti analizzati).",
    },
    "es": {
        'one': "No se ha detectado ninguna vulnerabilidad CVE ({count} paquete analizado).",
        'other': "No se ha detectado ninguna vulnerabilidad CVE ({count} paquetes analizados).",
    },
}

# Σύντομη εκδοχή για στενό πινακάκι / γραμμή κατάστασης (~30 χαρακτήρες).
CVE_NONE_SHORT: dict[str, dict[str, str]] = {
    "el": {"one": "Καμία ευπάθεια CVE ({count} πακέτο)",
           "other": "Καμία ευπάθεια CVE ({count} πακέτα)"},
    "en": {"one": "No CVEs found ({count} package)",
           "other": "No CVEs found ({count} packages)"},
    "fr": {"one": "Aucune CVE ({count} paquet)",
           "other": "Aucune CVE ({count} paquets)"},
    "de": {"one": "Keine CVEs ({count} Paket)",
           "other": "Keine CVEs ({count} Pakete)"},
    "it": {'one': "Nessuna CVE ({count} pacchetto)", 'other': "Nessuna CVE ({count} pacchetti)"},
    "es": {'one': "Sin CVE ({count} paquete)", 'other': "Sin CVE ({count} paquetes)"},
}


def cve_none_message(lang: str, count: int, short: bool = False) -> str:
    """Μήνυμα «καμία ευπάθεια» για τη γλώσσα `lang` και `count` πακέτα.

    Άγνωστη γλώσσα → γαλλικά (γλώσσα-πηγή). short=True → σύντομη εκδοχή.
    """
    table = CVE_NONE_SHORT if short else CVE_NONE_MESSAGES
    forms = table.get(lang) or table[DEFAULT_LANG]
    form = forms["one"] if count == 1 else forms["other"]
    return form.format(count=count)


if __name__ == "__main__":
    for lg in ("el", "en", "fr", "de", "xx"):
        print(lg, "|", cve_none_message(lg, 30))
        print(lg, "|", cve_none_message(lg, 30, short=True),
              f"({len(cve_none_message(lg, 30, short=True))} χαρ.)")
