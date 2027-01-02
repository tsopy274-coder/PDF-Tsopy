# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# stamps_manager.py
import json
from pathlib import Path
from pdf_tsopy.messages import msg as _msg

STAMPS_FILE = Path.home() / ".pdf_tsopy_stamps.json"

# Προεπιλεγμένες σφραγίδες (μεταφρασμένες σε 4 γλώσσες)
DEFAULT_STAMPS = [
    {
        "id": "validated",
        "color": [0.0, 0.55, 0.15],
        "key": "",
        "translations": {"el": "✓  Εγκρίθηκε", "en": "✓  Validated", "fr": "✓  Validé", "de": "✓  Validiert", "it": "✓  Convalidato", "es": "✓  Validado"},
        "pdf_text": {"el": "✓  ΕΓΚΡΙΘΗΚΕ", "en": "✓  VALIDATED", "fr": "✓  VALIDÉ", "de": "✓  VALIDIERT", "it": "✓  CONVALIDATO", "es": "✓  VALIDADO"}
    },
    {
        "id": "review",
        "color": [0.8, 0.5, 0.0],
        "key": "",
        "translations": {"el": "⚠  Προς έλεγχο", "en": "⚠  To review", "fr": "⚠  À revoir", "de": "⚠  Zu prüfen", "it": "⚠  Da rivedere", "es": "⚠  Por revisar"},
        "pdf_text": {"el": "⚠  ΠΡΟΣ ΕΛΕΓΧΟ", "en": "⚠  TO REVIEW", "fr": "⚠  À REVOIR", "de": "⚠  ZU PRÜFEN", "it": "⚠  DA RIVEDERE", "es": "⚠  POR REVISAR"}
    },
    {
        "id": "rejected",
        "color": [0.8, 0.0, 0.0],
        "key": "",
        "translations": {"el": "✗  Απορρίφθηκε", "en": "✗  Rejected", "fr": "✗  Rejeté", "de": "✗  Abgelehnt", "it": "✗  Rifiutato", "es": "✗  Rechazado"},
        "pdf_text": {"el": "✗  ΑΠΟΡΡΙΦΘΗΚΕ", "en": "✗  REJECTED", "fr": "✗  REJETÉ", "de": "✗  ABGELEHNT", "it": "✗  RIFIUTATO", "es": "✗  RECHAZADO"}
    },
    {
        "id": "confidential",
        "color": [0.4, 0.0, 0.6],
        "key": "",
        "translations": {"el": "🔒  Εμπιστευτικό", "en": "🔒  Confidential", "fr": "🔒  Confidentiel", "de": "🔒  Vertraulich", "it": "🔒  Riservato", "es": "🔒  Confidencial"},
        "pdf_text": {"el": "ΕΜΠΙΣΤΕΥΤΙΚΟ", "en": "CONFIDENTIAL", "fr": "CONFIDENTIEL", "de": "VERTRAULICH", "it": "RISERVATO", "es": "CONFIDENCIAL"}
    },
    {
        "id": "approved",
        "color": [0.0, 0.4, 0.7],
        "key": "",
        "translations": {"el": "✔  Εγκεκριμένο", "en": "✔  Approved", "fr": "✔  Approuvé", "de": "✔  Genehmigt", "it": "✔  Approvato", "es": "✔  Aprobado"},
        "pdf_text": {"el": "✔  ΕΓΚΕΚΡΙΜΕΝΟ", "en": "✔  APPROVED", "fr": "✔  APPROUVÉ", "de": "✔  GENEHMIGT", "it": "✔  APPROVATO", "es": "✔  APROBADO"}
    },
    {
        "id": "draft",
        "color": [0.5, 0.5, 0.5],
        "key": "",
        "translations": {"el": "📋  Πρόχειρο", "en": "📋  Draft", "fr": "📋  Brouillon", "de": "📋  Entwurf", "it": "📋  Bozza", "es": "📋  Borrador"},
        "pdf_text": {"el": "ΠΡΟΧΕΙΡΟ", "en": "DRAFT", "fr": "BROUILLON", "de": "ENTWURF", "it": "BOZZA", "es": "BORRADOR"}
    },
]

def _normalize_color(c):
    """Μετατρέπει το χρώμα σε λίστα [r, g, b] με δεκαδικά, αν είναι string."""
    if isinstance(c, str):
        c = c.lstrip("#")
        if len(c) == 6:
            return [int(c[0:2], 16) / 255.0, int(c[2:4], 16) / 255.0, int(c[4:6], 16) / 255.0]
    elif isinstance(c, list) and len(c) == 3:
        # Αν είναι ήδη λίστα με ακέραιους (π.χ. [0, 140, 38]), τα κάνουμε δεκαδικά
        if all(isinstance(x, int) for x in c):
            return [x / 255.0 for x in c]
        return c
    return [0.0, 0.0, 0.0] # Fallback

class StampsManager:
    def __init__(self):
        self.stamps = []
        self.load_stamps()

    def load_stamps(self):
        if STAMPS_FILE.exists():
            try:
                with open(STAMPS_FILE, "r", encoding="utf-8") as f:
                    self.stamps = json.load(f)
                # Κανονικοποίηση χρωμάτων
                for s in self.stamps:
                    s["color"] = _normalize_color(s.get("color", [0,0,0]))
            except Exception:
                self.stamps = DEFAULT_STAMPS.copy()
        else:
            self.stamps = DEFAULT_STAMPS.copy()

    def save_stamps(self):
        try:
            with open(STAMPS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.stamps, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(_msg("Σφάλμα κατά την αποθήκευση: {0}").format(e))

    def get_stamps(self):
        return self.stamps

    def add_stamp(self, stamp):
        self.stamps.append(stamp)
        self.save_stamps()

    def update_stamp(self, stamp_id, new_data):
        for i, stamp in enumerate(self.stamps):
            if stamp["id"] == stamp_id:
                self.stamps[i] = new_data
                break
        self.save_stamps()

    def delete_stamp(self, stamp_id):
        self.stamps = [s for s in self.stamps if s["id"] != stamp_id]
        self.save_stamps()