"""
ui/signature_dialog.py — ΣΩΣΤΟ αρχείο που περιμένει το tab_modifier.py
====================================================================
Το tab_modifier.py κάνει:
    from pdf_tsopy.ui.signature_dialog import SignatureDialog  # singular, ΧΩΡΙΣ 's'
    dlg = SignatureDialog(doc.fitz_doc, self, with_position=False)

Αυτό το αρχείο είναι αυτό που ΠΡΕΠΕΙ να υπάρχει. Το dialogs_signature.py (με 's')
που φτιάχναμε πριν δεν το χρησιμοποιεί κανείς.

API που υποστηρίζει:
  SignatureDialog(fitz_doc, parent, with_position=False)   <- όπως το καλεί το tab_modifier
  SignatureDialog(parent, current_pdf=..., page_count=...) <- όπως το καλεί το main_window
  SignatureDialog(parent, with_position=True)              <- γενική χρήση

Αν του δώσεις fitz_doc, βάζει την υπογραφή ΑΜΕΣΩΣ μέσα στο ανοιχτό έγγραφο
(χωρίς Save As). Αν του δώσεις current_pdf, βγάζει Save As.
"""
from __future__ import annotations
from pathlib import Path

# ---------- i18n 4 γλώσσες: el / fr / en / de ----------
def _get_lang():
    """Παίρνει τη γλώσσα από την εφαρμογή. Δοκιμάζει: 1) pdf_tsopy.i18n 2) QSettings 3) el"""
    try:
        from pdf_tsopy import i18n as _i18n
        for fn in ("get_lang", "get_language", "current_language", "get_locale", "lang"):
            if hasattr(_i18n, fn):
                v = getattr(_i18n, fn)
                try: v = v() if callable(v) else v
                except Exception: continue
                if isinstance(v, str) and v[:2].lower() in ("el", "fr", "en", "de", "it", "es"):
                    return v[:2].lower()
        # Αν το i18n έχει μεταβλητή LANG / LANGUAGE
        for var in ("LANG", "LANGUAGE", "CURRENT_LANG", "current_lang"):
            if hasattr(_i18n, var):
                v = getattr(_i18n, var)
                if isinstance(v, str) and v[:2].lower() in ("el", "fr", "en", "de", "it", "es"):
                    return v[:2].lower()
    except Exception:
        pass
    try:
        from PyQt6.QtCore import QSettings
        s = QSettings("PDF-Tsopy", "PDF-Tsopy")
        for k in ("language", "lang", "locale", "Language", "Lang"):
            v = s.value(k, "")
            if isinstance(v, str) and v[:2].lower() in ("el", "fr", "en", "de", "it", "es", "gr"):
                return "el" if v[:2].lower() == "gr" else v[:2].lower()
    except Exception:
        pass
    return "el"

TR = {
    "title": {"el": "Υπογραφή & Σφραγίδες — PDF-Tsopy", "fr": "Signature & Tampons — PDF-Tsopy", "en": "Signature & Stamps — PDF-Tsopy", "de": "Unterschrift & Stempel — PDF-Tsopy", "it": "Firma e timbri — PDF-Tsopy", "es": "Firma y sellos — PDF-Tsopy"},
    "tab_sign": {"el": "Υπογραφή", "fr": "Signature", "en": "Signature", "de": "Unterschrift", "it": "Firma", "es": "Firma"},
    "tab_stamps": {"el": "Σφραγίδες (43)", "fr": "Tampons (43)", "en": "Stamps (43)", "de": "Stempel (43)", "it": "Timbri (43)", "es": "Sellos (43)"},
    "tab_mine": {"el": "Δική μου", "fr": "La mienne", "en": "My own", "de": "Eigene", "it": "I miei", "es": "Los míos"},
    "draw": {"el": "Σχεδίασε την υπογραφή σου με το ποντίκι", "fr": "Dessinez votre signature avec la souris", "en": "Draw your signature with the mouse", "de": "Zeichnen Sie Ihre Unterschrift mit der Maus", "it": "Disegna la tua firma con il mouse", "es": "Dibuja tu firma con el ratón"},
    "clear": {"el": "Καθαρισμός", "fr": "Effacer", "en": "Clear", "de": "Löschen", "it": "Svuota", "es": "Vaciar"},
    "save_sign": {"el": "Αποθήκευση υπογραφής", "fr": "Enregistrer la signature", "en": "Save signature", "de": "Unterschrift speichern", "it": "Salva firma", "es": "Guardar firma"},
    "load_file": {"el": "Φόρτωση υπογραφής από αρχείο (PNG / JPG / BMP)", "fr": "Charger une signature depuis un fichier (PNG / JPG / BMP)", "en": "Load signature from file (PNG / JPG / BMP)", "de": "Unterschrift aus Datei laden (PNG / JPG / BMP)", "it": "Carica firma da file (PNG / JPG / BMP)", "es": "Cargar firma desde archivo (PNG / JPG / BMP)"},
    "saved_signs": {"el": "Αποθηκευμένες υπογραφές:", "fr": "Signatures enregistrées :", "en": "Saved signatures:", "de": "Gespeicherte Unterschriften:", "it": "Firme salvate:", "es": "Firmas guardadas:"},
    "stamps_title": {"el": "Προκαθορισμένες Σφραγίδες — πάτα μία για να την βάλεις:", "fr": "Tampons prédéfinis — cliquez sur un pour l'utiliser :", "en": "Preset stamps — click one to use it:", "de": "Vordefinierte Stempel — klicken Sie auf einen, um ihn zu verwenden:", "it": "Timbri pronti — fai clic su uno per usarlo:", "es": "Sellos listos — haz clic en uno para usarlo:"},
    "with_date": {"el": "Με ημερομηνία: ΝΑΙ (πάτα για αλλαγή)", "fr": "Avec date : OUI (cliquez pour changer)", "en": "With date: YES (click to change)", "de": "Mit Datum: JA (klicken zum Ändern)", "it": "Con data: SÌ (clic per cambiare)", "es": "Con fecha: SÍ (clic para cambiar)"},
    "without_date": {"el": "Με ημερομηνία: ΟΧΙ (πάτα για αλλαγή)", "fr": "Avec date : NON (cliquez pour changer)", "en": "With date: NO (click to change)", "de": "Mit Datum: NEIN (klicken zum Ändern)", "it": "Con data: NO (clic per cambiare)", "es": "Con fecha: NO (clic para cambiar)"},
    "mine_title": {"el": "Δική μου Σφραγίδα — φτιάξε μία φορά, μείνει αποθηκευμένη:", "fr": "Mon tampon — créez-le une fois, il reste enregistré :", "en": "My own stamp — create once, it stays saved:", "de": "Eigener Stempel — einmal erstellen, bleibt gespeichert:", "it": "Il mio timbro — crealo una volta, resta salvato:", "es": "Mi propio sello — créalo una vez y queda guardado:"},
    "name_ph": {"el": "Όνομα π.χ. Χάρης Τσοπέλας", "fr": "Nom p. ex. Haris Tsopelas", "en": "Name e.g. Haris Tsopelas", "de": "Name z. B. Haris Tsopelas", "it": "Nome, ad es. Mario Rossi", "es": "Nombre, p. ej. Juan Pérez"},
    "company_ph": {"el": "Εταιρεία π.χ. PDF-Tsopy", "fr": "Société p. ex. PDF-Tsopy", "en": "Company e.g. PDF-Tsopy", "de": "Firma z. B. PDF-Tsopy", "it": "Azienda, ad es. PDF-Tsopy", "es": "Empresa, p. ej. PDF-Tsopy"},
    "afm_ph": {"el": "ΑΦΜ", "fr": "SIRET", "en": "Tax ID", "de": "Steuernr.", "it": "Partita IVA", "es": "NIF"},
    "phone_ph": {"el": "Τηλέφωνο", "fr": "Téléphone", "en": "Phone", "de": "Telefon", "it": "Telefono", "es": "Teléfono"},
    "addr_ph": {"el": "Διεύθυνση (προαιρετικό)", "fr": "Adresse (facultatif)", "en": "Address (optional)", "de": "Adresse (optional)", "it": "Indirizzo (facoltativo)", "es": "Dirección (opcional)"},
    "color": {"el": "Χρώμα:", "fr": "Couleur :", "en": "Color:", "de": "Farbe:", "it": "Colore:", "es": "Color:"},
    "shape": {"el": "Σχήμα:", "fr": "Forme :", "en": "Shape:", "de": "Form:", "it": "Forma:", "es": "Forma:"},
    "shape_rect": {"el": "Ορθογώνια", "fr": "Rectangulaire", "en": "Rectangular", "de": "Rechteckig", "it": "Rettangolare", "es": "Rectangular"},
    "shape_round": {"el": "Στρογγυλή", "fr": "Ronde", "en": "Round", "de": "Rund", "it": "Rotondo", "es": "Redondo"},
    "create_mine": {"el": "Δημιουργία & Αποθήκευση δικής μου σφραγίδας", "fr": "Créer & enregistrer mon tampon", "en": "Create & save my stamp", "de": "Eigenen Stempel erstellen & speichern", "it": "Crea e salva il mio timbro", "es": "Crear y guardar mi sello"},
    "my_stamps": {"el": "Οι δικές μου σφραγίδες (διπλό κλικ = επιλογή):", "fr": "Mes tampons (double-clic = choisir) :", "en": "My stamps (double-click = select):", "de": "Meine Stempel (Doppelklick = auswählen):", "it": "I miei timbri (doppio clic = scegli):", "es": "Mis sellos (doble clic = elegir):"},
    "use_selected": {"el": "Χρήση επιλεγμένης", "fr": "Utiliser la sélection", "en": "Use selected", "de": "Auswahl verwenden", "it": "Usa selezionato", "es": "Usar seleccionado"},
    "delete": {"el": "Διαγραφή", "fr": "Supprimer", "en": "Delete", "de": "Löschen", "it": "Elimina", "es": "Eliminar"},
    "page": {"el": "Σελίδα:", "fr": "Page :", "en": "Page:", "de": "Seite:", "it": "Pagina:", "es": "Página:"},
    "position": {"el": "Θέση:", "fr": "Position :", "en": "Position:", "de": "Position:", "it": "Posizione:", "es": "Posición:"},
    "place": {"el": "Τοποθέτηση στο PDF", "fr": "Placer dans le PDF", "en": "Place in PDF", "de": "In PDF einsetzen", "it": "Inserisci nel PDF", "es": "Colocar en el PDF"},
    "close": {"el": "Κλείσιμο", "fr": "Fermer", "en": "Close", "de": "Schließen", "it": "Chiudi", "es": "Cerrar"},
    "pos_br": {"el": "Κάτω δεξιά", "fr": "Bas droite", "en": "Bottom right", "de": "Unten rechts", "it": "In basso a destra", "es": "Abajo a la derecha"},
    "pos_bl": {"el": "Κάτω αριστερά", "fr": "Bas gauche", "en": "Bottom left", "de": "Unten links", "it": "In basso a sinistra", "es": "Abajo a la izquierda"},
    "pos_tr": {"el": "Πάνω δεξιά", "fr": "Haut droite", "en": "Top right", "de": "Oben rechts", "it": "In alto a destra", "es": "Arriba a la derecha"},
    "pos_center": {"el": "Κέντρο", "fr": "Centre", "en": "Center", "de": "Mitte", "it": "Centro", "es": "Centro"},
    "groups": {
        "el": {"Βασικές": "Βασικές", "Οικονομικά & Λογιστικά": "Οικονομικά & Λογιστικά", "Διοικητικά & Ροή Εργασίας": "Διοικητικά & Ροή Εργασίας", "Νομικά & Ασφαλείας": "Νομικά & Ασφαλείας", "Αποστολές & Αποθήκη": "Αποστολές & Αποθήκη"},
        "fr": {"Βασικές": "De base", "Οικονομικά & Λογιστικά": "Finance & Comptabilité", "Διοικητικά & Ροή Εργασίας": "Administration & Workflow", "Νομικά & Ασφαλείας": "Juridique & Sécurité", "Αποστολές & Αποθήκη": "Expéditions & Stock"},
        "en": {"Βασικές": "Basic", "Οικονομικά & Λογιστικά": "Finance & Accounting", "Διοικητικά & Ροή Εργασίας": "Admin & Workflow", "Νομικά & Ασφαλείας": "Legal & Security", "Αποστολές & Αποθήκη": "Shipping & Warehouse"},
        "de": {"Βασικές": "Basis", "Οικονομικά & Λογιστικά": "Finanzen & Buchhaltung", "Διοικητικά & Ροή Εργασίας": "Verwaltung & Workflow", "Νομικά & Ασφαλείας": "Recht & Sicherheit", "Αποστολές & Αποθήκη": "Versand & Lager"},
        "it": {
            'Βασικές': "Di base",
            'Οικονομικά & Λογιστικά': "Finanza e contabilità",
            'Διοικητικά & Ροή Εργασίας': "Amministrazione e flusso di lavoro",
            'Νομικά & Ασφαλείας': "Legale e sicurezza",
            'Αποστολές & Αποθήκη': "Spedizioni e magazzino",
        },
        "es": {
            'Βασικές': "Básicos",
            'Οικονομικά & Λογιστικά': "Finanzas y contabilidad",
            'Διοικητικά & Ροή Εργασίας': "Administración y flujo de trabajo",
            'Νομικά & Ασφαλείας': "Legal y seguridad",
            'Αποστολές & Αποθήκη': "Envíos y almacén",
        },
    },
}

# Μετάφραση κειμένου σφραγίδας: Ελληνικά -> fr/en/de
STAMP_TR = {
    "ΕΛΗΦΘΗ": {"fr": "REÇU", "en": "RECEIVED", "de": "ERHALTEN", "it": "RICEVUTO", "es": "RECIBIDO"},
    "ΕΓΚΡΙΘΗΚΕ": {"fr": "APPROUVÉ", "en": "APPROVED", "de": "GENEHMIGT", "it": "APPROVATO", "es": "APROBADO"},
    "ΠΛΗΡΩΘΗΚΕ": {"fr": "PAYÉ", "en": "PAID", "de": "BEZAHLT", "it": "PAGATO", "es": "PAGADO"},
    "ΑΝΤΙΓΡΑΦΟ": {"fr": "COPIE", "en": "COPY", "de": "KOPIE", "it": "COPIA", "es": "COPIA"},
    "ΕΜΠΙΣΤΕΥΤΙΚΟ": {"fr": "CONFIDENTIEL", "en": "CONFIDENTIAL", "de": "VERTRAULICH", "it": "RISERVATO", "es": "CONFIDENCIAL"},
    "ΑΚΥΡΟ": {"fr": "ANNULÉ", "en": "VOID", "de": "UNGÜLTIG", "it": "ANNULLATO", "es": "ANULADO"},
    "ΔΙΕΚΠΕΡΑΙΩΘΗΚΕ": {"fr": "TRAITÉ", "en": "PROCESSED", "de": "ERLEDIGT", "it": "EVASO", "es": "TRAMITADO"},
    "ΠΡΩΤΟΤΥΠΟ": {"fr": "ORIGINAL", "en": "ORIGINAL", "de": "ORIGINAL", "it": "ORIGINALE", "es": "ORIGINAL"},
    "ΕΛΕΓΧΘΗΚΕ": {"fr": "VÉRIFIÉ", "en": "CHECKED", "de": "GEPRÜFT", "it": "CONTROLLATO", "es": "REVISADO"},
    "ΠΑΡΕΛΗΦΘΗ": {"fr": "REÇU", "en": "RECEIVED", "de": "EMPFANGEN", "it": "RICEVUTO", "es": "RECIBIDO"},
    "ΕΞΟΦΛΗΘΗΚΕ": {"fr": "SOLDÉ", "en": "SETTLED", "de": "AUSGEGLICHEN", "it": "SALDATO", "es": "LIQUIDADO"},
    "ΠΡΟΣ ΥΠΟΓΡΑΦΗ": {"fr": "À SIGNER", "en": "FOR SIGNATURE", "de": "ZUR UNTERSCHRIFT", "it": "DA FIRMARE", "es": "PARA FIRMAR"},
    "ΕΠΕΙΓΟΝ": {"fr": "URGENT", "en": "URGENT", "de": "DRINGEND", "it": "URGENTE", "es": "URGENTE"},
    "ΕΚΔΟΘΗΚΕ ΤΙΜΟΛΟΓΙΟ": {"fr": "FACTURE ÉMISE", "en": "INVOICE ISSUED", "de": "RECHNUNG AUSGESTELLT", "it": "FATTURA EMESSA", "es": "FACTURA EMITIDA"},
    "ΤΙΜΟΛΟΓΗΘΗΚΕ": {"fr": "FACTURÉ", "en": "INVOICED", "de": "FAKTURIERT", "it": "FATTURATO", "es": "FACTURADO"},
    "ΠΙΣΤΩΘΗΚΕ": {"fr": "CRÉDITÉ", "en": "CREDITED", "de": "GUTGESCHRIEBEN", "it": "ACCREDITATO", "es": "ABONADO"},
    "ΕΠΙΣΤΡΟΦΗ": {"fr": "RETOUR", "en": "RETURN", "de": "RÜCKGABE", "it": "RESO", "es": "DEVOLUCIÓN"},
    "ΠΡΟΚΑΤΑΒΟΛΗ": {"fr": "ACOMPTE", "en": "DEPOSIT", "de": "ANZAHLUNG", "it": "ACCONTO", "es": "ANTICIPO"},
    "ΥΠΟΛΟΙΠΟ": {"fr": "SOLDE", "en": "BALANCE", "de": "RESTBETRAG", "it": "SALDO", "es": "SALDO"},
    "ΚΑΤΑΧΩΡΗΘΗΚΕ": {"fr": "ENREGISTRÉ", "en": "REGISTERED", "de": "ERFASST", "it": "REGISTRATO", "es": "REGISTRADO"},
    "ΜΕΤΡΗΤΟΙΣ": {"fr": "ESPÈCES", "en": "CASH", "de": "BAR", "it": "CONTANTI", "es": "EFECTIVO"},
    "ΜΕ ΚΑΡΤΑ": {"fr": "PAR CARTE", "en": "BY CARD", "de": "PER KARTE", "it": "CON CARTA", "es": "CON TARJETA"},
    "ΕΜΒΑΣΜΑ": {"fr": "VIREMENT", "en": "TRANSFER", "de": "ÜBERWEISUNG", "it": "BONIFICO", "es": "TRANSFERENCIA"},
    "ΔΩΡΕΑΝ": {"fr": "GRATUIT", "en": "FREE", "de": "KOSTENLOS", "it": "GRATUITO", "es": "GRATIS"},
    "ΔΕΙΓΜΑ": {"fr": "ÉCHANTILLON", "en": "SAMPLE", "de": "MUSTER", "it": "CAMPIONE", "es": "MUESTRA"},
    "ΣΧΕΔΙΟ": {"fr": "BROUILLON", "en": "DRAFT", "de": "ENTWURF", "it": "BOZZA", "es": "BORRADOR"},
    "ΤΕΛΙΚΟ": {"fr": "FINAL", "en": "FINAL", "de": "ENDGÜLTIG", "it": "DEFINITIVO", "es": "DEFINITIVO"},
    "ΠΡΟΣ ΕΓΚΡΙΣΗ": {"fr": "POUR APPROBATION", "en": "FOR APPROVAL", "de": "ZUR GENEHMIGUNG", "it": "DA APPROVARE", "es": "PARA APROBAR"},
    "ΠΡΟΣ ΕΛΕΓΧΟ": {"fr": "POUR CONTRÔLE", "en": "FOR CHECK", "de": "ZUR PRÜFUNG", "it": "DA CONTROLLARE", "es": "PARA REVISAR"},
    "ΑΠΟΡΡΙΦΘΗΚΕ": {"fr": "REJETÉ", "en": "REJECTED", "de": "ABGELEHNT", "it": "RIFIUTATO", "es": "RECHAZADO"},
    "ΕΚΚΡΕΜΕΙ": {"fr": "EN ATTENTE", "en": "PENDING", "de": "AUSSTEHEND", "it": "IN SOSPESO", "es": "PENDIENTE"},
    "ΣΕ ΑΝΑΜΟΝΗ": {"fr": "EN ATTENTE", "en": "ON HOLD", "de": "IN WARTEPOSITION", "it": "IN ATTESA", "es": "EN ESPERA"},
    "ΑΡΧΕΙΟΘΕΤΗΘΗΚΕ": {"fr": "ARCHIVÉ", "en": "FILED", "de": "ARCHIVIERT", "it": "ARCHIVIATO", "es": "ARCHIVADO"},
    "ΕΠΙΣΤΡΕΠΤΕΟ": {"fr": "À RETOURNER", "en": "TO RETURN", "de": "RÜCKGABE", "it": "DA RESTITUIRE", "es": "PARA DEVOLVER"},
    "ΑΚΡΙΒΕΣ ΑΝΤΙΓΡΑΦΟ": {"fr": "COPIE CONFORME", "en": "TRUE COPY", "de": "BEGLAUBIGTE KOPIE", "it": "COPIA CONFORME", "es": "COPIA FIEL"},
    "ΑΥΣΤΗΡΩΣ ΕΜΠΙΣΤΕΥΤΙΚΟ": {"fr": "STRICTEMENT CONFIDENTIEL", "en": "STRICTLY CONFIDENTIAL", "de": "STRENG VERTRAULICH", "it": "STRETTAMENTE RISERVATO", "es": "ESTRICTAMENTE CONFIDENCIAL"},
    "ΠΡΟΣΩΠΙΚΟ": {"fr": "PERSONNEL", "en": "PERSONAL", "de": "PERSÖNLICH", "it": "PERSONALE", "es": "PERSONAL"},
    "ΑΠΑΓΟΡΕΥΕΤΑΙ Η ΑΝΑΠΑΡΑΓΩΓΗ": {"fr": "REPRODUCTION INTERDITE", "en": "REPRODUCTION PROHIBITED", "de": "VERVIELFÄLTIGUNG VERBOTEN", "it": "RIPRODUZIONE VIETATA", "es": "PROHIBIDA LA REPRODUCCIÓN"},
    "ΥΠΟΚΕΙΤΑΙ ΣΕ ΟΡΟΥΣ": {"fr": "SOUMIS À CONDITIONS", "en": "SUBJECT TO TERMS", "de": "UNTER VORBEHALT", "it": "SOGGETTO A CONDIZIONI", "es": "SUJETO A CONDICIONES"},
    "ΑΠΕΣΤΑΛΗ": {"fr": "ENVOYÉ", "en": "SENT", "de": "VERSANDT", "it": "SPEDITO", "es": "ENVIADO"},
    "ΠΑΡΑΔΟΘΗΚΕ": {"fr": "LIVRÉ", "en": "DELIVERED", "de": "GELIEFERT", "it": "CONSEGNATO", "es": "ENTREGADO"},
    "ΕΥΘΡΑΥΣΤΟ": {"fr": "FRAGILE", "en": "FRAGILE", "de": "ZERBRECHLICH", "it": "FRAGILE", "es": "FRÁGIL"},
    "ΕΛΕΓΧΘΗΚΕ ΠΟΙΟΤΙΚΑ": {"fr": "CONTRÔLE QUALITÉ", "en": "QUALITY CHECKED", "de": "QUALITÄT GEPRÜFT", "it": "QUALITÀ CONTROLLATA", "es": "CALIDAD COMPROBADA"},
}
def _stamp_text(greek_text, lang):
    if lang == "el": return greek_text
    return STAMP_TR.get(greek_text, {}).get(lang, greek_text)
def _tr(key, lang):
    v = TR.get(key, {})
    if isinstance(v, dict) and "el" in v:
        return v.get(lang, v.get("el", key))
    return key


from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QWidget, QMessageBox, QListWidget, QListWidgetItem, QComboBox,
    QSpinBox, QFileDialog, QTabWidget, QScrollArea, QGridLayout, QLineEdit
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainter, QPen, QColor, QPixmap, QIcon

from pdf_tsopy.operations import signature as sig_ops
from pdf_tsopy.messages import msg as _msg



# ---------- Προκαθορισμένες Σφραγίδες ----------
STAMP_GROUPS = {
    "Βασικές": [
        ("ΕΛΗΦΘΗ", "#1A5CAA", "rect"),
        ("ΕΓΚΡΙΘΗΚΕ", "#1A7A2E", "rect"),
        ("ΠΛΗΡΩΘΗΚΕ", "#1A7A2E", "rect"),
        ("ΑΝΤΙΓΡΑΦΟ", "#8A6D00", "rect"),
        ("ΕΜΠΙΣΤΕΥΤΙΚΟ", "#B00020", "rect"),
        ("ΑΚΥΡΟ", "#B00020", "round"),
        ("ΔΙΕΚΠΕΡΑΙΩΘΗΚΕ", "#1A5CAA", "rect"),
        ("ΠΡΩΤΟΤΥΠΟ", "#5B2E91", "round"),
        ("ΕΛΕΓΧΘΗΚΕ", "#1A5CAA", "round"),
        ("ΠΑΡΕΛΗΦΘΗ", "#1A7A2E", "rect"),
        ("ΕΞΟΦΛΗΘΗΚΕ", "#1A7A2E", "rect"),
        ("ΠΡΟΣ ΥΠΟΓΡΑΦΗ", "#8A6D00", "rect"),
        ("ΕΠΕΙΓΟΝ", "#B00020", "rect"),
    ],
    "Οικονομικά & Λογιστικά": [
        ("ΕΚΔΟΘΗΚΕ ΤΙΜΟΛΟΓΙΟ", "#1A5CAA", "rect"),
        ("ΤΙΜΟΛΟΓΗΘΗΚΕ", "#1A5CAA", "rect"),
        ("ΠΙΣΤΩΘΗΚΕ", "#1A7A2E", "rect"),
        ("ΕΠΙΣΤΡΟΦΗ", "#8A6D00", "rect"),
        ("ΠΡΟΚΑΤΑΒΟΛΗ", "#1A5CAA", "rect"),
        ("ΥΠΟΛΟΙΠΟ", "#8A6D00", "rect"),
        ("ΚΑΤΑΧΩΡΗΘΗΚΕ", "#1A5CAA", "rect"),
        ("ΜΕΤΡΗΤΟΙΣ", "#1A7A2E", "rect"),
        ("ΜΕ ΚΑΡΤΑ", "#1A5CAA", "rect"),
        ("ΕΜΒΑΣΜΑ", "#1A5CAA", "rect"),
        ("ΔΩΡΕΑΝ", "#1A7A2E", "rect"),
        ("ΔΕΙΓΜΑ", "#8A6D00", "rect"),
    ],
    "Διοικητικά & Ροή Εργασίας": [
        ("ΣΧΕΔΙΟ", "#8A6D00", "rect"),
        ("ΤΕΛΙΚΟ", "#1A7A2E", "rect"),
        ("ΠΡΟΣ ΕΓΚΡΙΣΗ", "#8A6D00", "rect"),
        ("ΠΡΟΣ ΕΛΕΓΧΟ", "#1A5CAA", "rect"),
        ("ΑΠΟΡΡΙΦΘΗΚΕ", "#B00020", "rect"),
        ("ΕΚΚΡΕΜΕΙ", "#8A6D00", "rect"),
        ("ΣΕ ΑΝΑΜΟΝΗ", "#8A6D00", "rect"),
        ("ΑΡΧΕΙΟΘΕΤΗΘΗΚΕ", "#1A5CAA", "rect"),
        ("ΕΠΙΣΤΡΕΠΤΕΟ", "#B00020", "rect"),
    ],
    "Νομικά & Ασφαλείας": [
        ("ΑΚΡΙΒΕΣ ΑΝΤΙΓΡΑΦΟ", "#1A5CAA", "rect"),
        ("ΑΥΣΤΗΡΩΣ ΕΜΠΙΣΤΕΥΤΙΚΟ", "#B00020", "rect"),
        ("ΠΡΟΣΩΠΙΚΟ", "#B00020", "round"),
        ("ΑΠΑΓΟΡΕΥΕΤΑΙ Η ΑΝΑΠΑΡΑΓΩΓΗ", "#B00020", "rect"),
        ("ΥΠΟΚΕΙΤΑΙ ΣΕ ΟΡΟΥΣ", "#8A6D00", "rect"),
    ],
    "Αποστολές & Αποθήκη": [
        ("ΑΠΕΣΤΑΛΗ", "#1A5CAA", "rect"),
        ("ΠΑΡΑΔΟΘΗΚΕ", "#1A7A2E", "rect"),
        ("ΕΥΘΡΑΥΣΤΟ", "#B00020", "rect"),
        ("ΕΛΕΓΧΘΗΚΕ ΠΟΙΟΤΙΚΑ", "#1A7A2E", "rect"),
    ],
}
# ---------- Δικές μου Σφραγίδες (Όνομα / Εταιρεία) ----------
def _custom_stamps_file():
    try:
        d = sig_ops.signatures_dir() if hasattr(sig_ops, 'signatures_dir') else Path.home() / "Documents" / "PDF-Tsopy" / "signatures"
    except Exception:
        d = Path.home() / "Documents" / "PDF-Tsopy" / "signatures"
    d.mkdir(parents=True, exist_ok=True)
    return d / "custom_stamps.json"

def load_custom_stamps():
    import json
    f = _custom_stamps_file()
    if not f.exists():
        return []
    try:
        return json.loads(f.read_text(encoding='utf-8'))
    except Exception:
        return []

def save_custom_stamps(items):
    import json
    _custom_stamps_file().write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')

def create_custom_stamp_png(lines, color, shape, out_path, include_date=False):
    """Σφραγίδα με πολλές γραμμές: Όνομα / Εταιρεία / ΑΦΜ / Τηλ / Δ/νση"""
    from PIL import Image, ImageDraw, ImageFont
    import datetime
    W, H = 640, 300
    if shape == "round":
        W, H = 520, 520
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    try:
        from pathlib import Path as _P
        fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        fp2 = "C:\\Windows\\Fonts\\arialbd.ttf"
        base = fp if _P(fp).exists() else (fp2 if _P(fp2).exists() else None)
        def _font(sz):
            return ImageFont.truetype(base, sz) if base else ImageFont.load_default()
    except Exception:
        def _font(sz):
            return ImageFont.load_default()
    c = color.lstrip("#")
    rgb = tuple(int(c[i:i+2], 16) for i in (0, 2, 4))
    if shape == "round":
        d.ellipse([8, 8, W-8, H-8], outline=rgb+(255,), width=8)
        d.ellipse([28, 28, W-28, H-28], outline=rgb+(255,), width=3)
        # Κείμενο κεντραρισμένο
        y = 110
        for idx, line in enumerate(lines):
            sz = 46 if idx == 0 else (36 if idx == 1 else 28)
            f = _font(sz)
            bbox = d.textbbox((0, 0), line, font=f)
            tw = bbox[2]-bbox[0]
            # Μίκρυνε αν δεν χωράει
            while tw > W-80 and sz > 20:
                sz -= 4
                f = _font(sz)
                bbox = d.textbbox((0, 0), line, font=f)
                tw = bbox[2]-bbox[0]
            d.text(((W-tw)//2, y), line, fill=rgb+(255,), font=f)
            y += sz + 14
        if include_date:
            today = datetime.date.today().strftime("%d/%m/%Y")
            f = _font(26)
            bbox = d.textbbox((0, 0), today, font=f)
            d.text(((W-(bbox[2]-bbox[0]))//2, y+6), today, fill=rgb+(255,), font=f)
    else:
        d.rounded_rectangle([8, 8, W-8, H-8], radius=18, outline=rgb+(255,), width=6)
        y = 26
        for idx, line in enumerate(lines):
            if not line.strip():
                continue
            sz = 48 if idx == 0 else (38 if idx == 1 else 30)
            f = _font(sz)
            bbox = d.textbbox((0, 0), line, font=f)
            tw = bbox[2]-bbox[0]
            while tw > W-40 and sz > 20:
                sz -= 4
                f = _font(sz)
                bbox = d.textbbox((0, 0), line, font=f)
                tw = bbox[2]-bbox[0]
            d.text(((W-tw)//2, y), line, fill=rgb+(255,), font=f)
            y += sz + 12
        if include_date:
            today = datetime.date.today().strftime("%d/%m/%Y")
            f = _font(28)
            bbox = d.textbbox((0, 0), today, font=f)
            d.text(((W-(bbox[2]-bbox[0]))//2, y+4), today, fill=rgb+(255,), font=f)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path

# Flat list για συμβατότητα
STAMPS = [s for group in STAMP_GROUPS.values() for s in group]
def _fit_font(draw, text, font, font_file, max_width, min_size):
    """Μικραίνει τη γραμματοσειρά (με το πραγματικό αρχείο της) μέχρι το κείμενο να χωρέσει."""
    from PIL import ImageFont
    f = font
    size = getattr(f, "size", None)
    while font_file and size and size > min_size:
        bbox = draw.textbbox((0, 0), text, font=f)
        if bbox[2] - bbox[0] <= max_width:
            break
        size -= 2
        try:
            f = ImageFont.truetype(font_file, size)
        except Exception:
            break
    return f


def create_stamp_png(text: str, color: str, shape: str, out_path: Path, include_date: bool = True):
    """Φτιάχνει PNG σφραγίδας με διαφανές φόντο."""
    from PIL import Image, ImageDraw, ImageFont
    import datetime
    W, H = (560, 220) if shape == "rect" else (400, 400)
    if shape == "round":
        W, H = 420, 420
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Font - προσπαθεί DejaVu, αλλιώς default
    try:
        from pathlib import Path as _P
        font_paths = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:\\Windows\\Fonts\\arialbd.ttf", "C:\\Windows\\Fonts\\arial.ttf"]
        font = None
        font_file = None
        for fp in font_paths:
            if _P(fp).exists():
                font_file = fp
                font = ImageFont.truetype(fp, 52 if shape == "rect" else 44)
                break
        if font is None:
            font = ImageFont.load_default()
        small = ImageFont.truetype(font_file, 28) if font_file else font
    except Exception:
        font = ImageFont.load_default()
        small = font
        font_file = None
    # Χρώμα
    c = color.lstrip("#")
    rgb = tuple(int(c[i:i+2], 16) for i in (0, 2, 4))
    if shape == "round":
        d.ellipse([8, 8, W-8, H-8], outline=rgb + (255,), width=8)
        d.ellipse([28, 28, W-28, H-28], outline=rgb + (255,), width=3)
        # Κείμενο στο κέντρο - με wrap αν είναι μεγάλο
        words = text.split()
        lines = []
        cur = ""
        for w in words:
            test = (cur + " " + w).strip()
            # απλό wrap: max 10 chars
            if len(test) > 10 and cur:
                lines.append(cur); cur = w
            else:
                cur = test
        if cur: lines.append(cur)
        y = H//2 - len(lines)*30
        for line in lines:
            lf = _fit_font(d, line, font, font_file, W - 90, 20)
            bbox = d.textbbox((0, 0), line, font=lf)
            tw = bbox[2]-bbox[0]
            d.text(((W-tw)//2 - bbox[0], y), line, fill=rgb+(255,), font=lf)
            y += 58
        if include_date:
            today = datetime.date.today().strftime("%d/%m/%Y")
            bbox = d.textbbox((0, 0), today, font=small)
            d.text(((W-(bbox[2]-bbox[0]))//2, y+8), today, fill=rgb+(255,), font=small)
    else:
        d.rounded_rectangle([8, 8, W-8, H-8], radius=18, outline=rgb+(255,), width=6)
        d.line([8, 72, W-8, 72], fill=rgb+(255,), width=3)
        d.line([8, H-58, W-8, H-58], fill=rgb+(255,), width=3)
        f = _fit_font(d, text, font, font_file, W - 40, 20)
        bbox = d.textbbox((0, 0), text, font=f)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        top, bottom = 72, H - 58            # ζώνη του κυρίως κειμένου (ανάμεσα στις δύο γραμμές)
        d.text(((W - tw) // 2 - bbox[0], top + (bottom - top - th) // 2 - bbox[1]), text, fill=rgb+(255,), font=f)
        if include_date:
            today = datetime.date.today().strftime("%d/%m/%Y")
            bbox = d.textbbox((0, 0), today, font=small)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            band_top, band_bottom = H - 58, H - 8
            d.text(((W - tw) // 2 - bbox[0], band_top + (band_bottom - band_top - th) // 2 - bbox[1]),
                   today, fill=rgb+(255,), font=small)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


class SignaturePad(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(560, 200)
        # Χωρίς αυτό το Qt δεν βάφει το λευκό φόντο και η μαύρη γραμμή χάνεται στο σκούρο θέμα
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background: white; border: 1px solid #3A3A3A; border-radius: 4px;")
        self._strokes = []
        self._current = []
        self._drawing = False
    def clear(self):
        self._strokes.clear(); self._current.clear(); self.update()
    @property
    def strokes(self):
        a = list(self._strokes)
        if self._current: a.append(list(self._current))
        return a
    @property
    def is_empty(self): return len(self.strokes) == 0
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drawing = True; self._current = [(event.position().x(), event.position().y())]; self.update()
    def mouseMoveEvent(self, event):
        if self._drawing:
            self._current.append((event.position().x(), event.position().y())); self.update()
    def mouseReleaseEvent(self, event):
        if self._drawing:
            self._drawing = False
            if len(self._current) > 1: self._strokes.append(list(self._current))
            self._current = []; self.update()
    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(20, 20, 20), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        for stroke in self.strokes:
            for i in range(len(stroke)-1):
                x1, y1 = stroke[i]; x2, y2 = stroke[i+1]
                p.drawLine(int(x1), int(y1), int(x2), int(y2))

class SignatureResult(dict):
    def __init__(self, signature_path, page_index, position, rect):
        super().__init__(signature_path=str(signature_path), path=str(signature_path), page_index=page_index, page=page_index+1, position=position, rect=rect)
        self._tuple = (str(signature_path), page_index)
    def __iter__(self): return iter(self._tuple)
    def __len__(self): return 2

class SignatureDialog(QDialog):
    def __init__(self, doc_or_parent=None, parent=None, with_position: bool = True, current_pdf=None, page_count: int = 0, **_kwargs):
        self._fitz_doc = None; self._current_pdf = None; _parent = None
        if doc_or_parent is not None and hasattr(doc_or_parent, "load_page"):
            self._fitz_doc = doc_or_parent; _parent = parent
            if page_count == 0:
                try: page_count = len(self._fitz_doc)
                except Exception: page_count = 1
        elif doc_or_parent is not None and isinstance(doc_or_parent, QWidget):
            _parent = doc_or_parent; self._current_pdf = Path(current_pdf) if current_pdf else None
        elif doc_or_parent is not None and isinstance(doc_or_parent, (str, Path)):
            self._current_pdf = Path(doc_or_parent); _parent = parent
        else:
            _parent = parent; self._current_pdf = Path(current_pdf) if current_pdf else None
        super().__init__(_parent)
        self._lang = _get_lang()
        self._t = lambda k: _tr(k, self._lang)
        self._result = None; self._selected_stamp = None; self._with_position = with_position
        self._page_count = max(1, page_count)
        self.setWindowTitle(self._t("title"))
        self.resize(720, 760)
        self.setStyleSheet("background: #1F2733; color: #F0F0F0;")
        main = QVBoxLayout(self); main.setContentsMargins(10, 10, 10, 10); main.setSpacing(8)
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("QTabBar::tab { padding: 10px 18px; font-weight: bold; font-size: 13px; } QTabBar::tab:selected { background: #6BBF4E; color: white; }")
        main.addWidget(self.tabs, 1)
        # TAB 1
        tab1 = QWidget(); l1 = QVBoxLayout(tab1); l1.setSpacing(8)
        l1.addWidget(QLabel(self._t("draw")))
        self.pad = SignaturePad(); l1.addWidget(self.pad)
        row = QHBoxLayout()
        self.btn_clear = QPushButton(self._t("clear")); self.btn_clear.clicked.connect(self.pad.clear); row.addWidget(self.btn_clear)
        self.btn_save = QPushButton(self._t("save_sign")); self.btn_save.clicked.connect(self._save_signature); row.addWidget(self.btn_save)
        l1.addLayout(row)
        self.btn_load_file = QPushButton(self._t("load_file"))
        self.btn_load_file.clicked.connect(self._load_from_file); l1.addWidget(self.btn_load_file)
        l1.addWidget(QLabel(self._t("saved_signs")))
        self.list_saved = QListWidget(); self.list_saved.setStyleSheet("background: #2A3342; color: #F0F0F0;")
        self.list_saved.setMinimumHeight(110); l1.addWidget(self.list_saved)
        self._refresh_saved()
        l1.addStretch(1)
        self.tabs.addTab(tab1, self._t("tab_sign"))
        # TAB 2
        tab2 = QWidget(); l2 = QVBoxLayout(tab2)
        l2.addWidget(QLabel(self._t("stamps_title")))
        self.stamp_check_date = QPushButton(self._t("with_date"))
        self.stamp_check_date.setCheckable(True); self.stamp_check_date.setChecked(True)
        self.stamp_check_date.clicked.connect(self._toggle_stamp_date); l2.addWidget(self.stamp_check_date)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setStyleSheet("background: #1F2733; border: 1px solid #3A3A3A;")
        container = QWidget(); cl = QVBoxLayout(container); cl.setSpacing(6)
        self._stamp_buttons = {}
        for group_name, group_stamps in STAMP_GROUPS.items():
            hdr = QLabel(f"— {TR['groups'][self._lang].get(group_name, group_name)} —"); hdr.setStyleSheet("font-weight: bold; color: #6BBF4E; margin-top: 8px; font-size: 13px;")
            cl.addWidget(hdr)
            grid = QGridLayout(); grid.setSpacing(6)
            for idx, (txt, col, shape) in enumerate(group_stamps):
                btn = QPushButton(_stamp_text(txt, self._lang))
                fs = 11 if len(txt) > 18 else (12 if len(txt) > 12 else 13)
                btn.setStyleSheet(f"border: 2px solid {col}; color: {col}; font-weight: bold; padding: 8px 4px; border-radius: 8px; background: #2A3342; font-size: {fs}px;")
                btn.setMinimumHeight(38)
                btn.clicked.connect(lambda checked=False, t=txt, c=col, s=shape: self._use_stamp(t, c, s))  # t = ελληνικό key, η μετάφραση γίνεται μέσα στη _use_stamp
                self._stamp_buttons[txt] = btn
                grid.addWidget(btn, idx // 3, idx % 3)
            cl.addLayout(grid)
        cl.addStretch(1)
        scroll.setWidget(container); l2.addWidget(scroll, 1)
        self.tabs.addTab(tab2, self._t("tab_stamps"))
        # TAB 3
        tab3 = QWidget(); l3 = QVBoxLayout(tab3); l3.setSpacing(8)
        l3.addWidget(QLabel(self._t("mine_title")))
        from PyQt6.QtWidgets import QLineEdit
        self.custom_name = QLineEdit(); self.custom_name.setPlaceholderText(self._t("name_ph")); l3.addWidget(self.custom_name)
        self.custom_company = QLineEdit(); self.custom_company.setPlaceholderText(self._t("company_ph")); l3.addWidget(self.custom_company)
        r = QHBoxLayout()
        self.custom_afm = QLineEdit(); self.custom_afm.setPlaceholderText(self._t("afm_ph")); r.addWidget(self.custom_afm)
        self.custom_phone = QLineEdit(); self.custom_phone.setPlaceholderText(self._t("phone_ph")); r.addWidget(self.custom_phone)
        l3.addLayout(r)
        self.custom_address = QLineEdit(); self.custom_address.setPlaceholderText(self._t("addr_ph")); l3.addWidget(self.custom_address)
        r2 = QHBoxLayout(); r2.addWidget(QLabel(self._t("color")))
        self.custom_color = QComboBox(); self.custom_color.addItems([_msg("Μπλε") + " #1A5CAA", _msg("Πράσινο") + " #1A7A2E", _msg("Κόκκινο") + " #B00020", _msg("Μωβ") + " #5B2E91", _msg("Μαύρο") + " #111111", _msg("Χρυσαφί") + " #8A6D00"]); r2.addWidget(self.custom_color)
        r2.addWidget(QLabel(self._t("shape")))
        self.custom_shape = QComboBox(); self.custom_shape.addItems([self._t("shape_rect"), self._t("shape_round")]); r2.addWidget(self.custom_shape)
        l3.addLayout(r2)
        self.btn_create_custom = QPushButton(self._t("create_mine"))
        self.btn_create_custom.setStyleSheet("background: #6BBF4E; color: white; font-weight: bold; padding: 10px;")
        self.btn_create_custom.clicked.connect(self._create_custom_stamp); l3.addWidget(self.btn_create_custom)
        l3.addWidget(QLabel(self._t("my_stamps")))
        self.list_custom = QListWidget(); self.list_custom.setStyleSheet("background: #2A3342; color: #F0F0F0;")
        self.list_custom.setMinimumHeight(110)
        self.list_custom.itemDoubleClicked.connect(lambda item: self._use_custom_stamp(item)); l3.addWidget(self.list_custom)
        cr = QHBoxLayout()
        self.btn_use_custom = QPushButton(self._t("use_selected")); self.btn_use_custom.clicked.connect(lambda: self._use_custom_stamp(self.list_custom.currentItem()) if self.list_custom.currentItem() else None); cr.addWidget(self.btn_use_custom)
        self.btn_del_custom = QPushButton(self._t("delete")); self.btn_del_custom.clicked.connect(self._delete_custom_stamp); cr.addWidget(self.btn_del_custom)
        l3.addLayout(cr); l3.addStretch(1)
        self._refresh_custom_stamps()
        self.tabs.addTab(tab3, self._t("tab_mine"))
        # ΚΑΤΩ ΜΠΑΡΑ - ΠΑΝΤΑ ΟΡΑΤΗ
        place = QHBoxLayout()
        place.addWidget(QLabel(self._t("page")))
        self.spin_page = QSpinBox(); self.spin_page.setMinimum(1); self.spin_page.setMaximum(max(1, self._page_count)); self.spin_page.setValue(max(1, self._page_count)); place.addWidget(self.spin_page)
        place.addWidget(QLabel(self._t("position")))
        self.combo_pos = QComboBox(); self.combo_pos.addItems([self._t("pos_br"), self._t("pos_bl"), self._t("pos_tr"), self._t("pos_center")])
        self._pos_map = {self._t("pos_br"): "BR", self._t("pos_bl"): "BL", self._t("pos_tr"): "TR", self._t("pos_center"): "C"}; self.combo_pos.setMinimumWidth(130); place.addWidget(self.combo_pos)
        self.btn_place = QPushButton(self._t("place")); self.btn_place.setStyleSheet("background: #6BBF4E; color: white; font-weight: bold; padding: 10px;")
        self.btn_place.clicked.connect(self._place_signature); place.addWidget(self.btn_place, 1)
        main.addLayout(place)
        self.btn_close = QPushButton(self._t("close")); self.btn_close.clicked.connect(self.reject); main.addWidget(self.btn_close)
    def _toggle_stamp_date(self):
        on = self.stamp_check_date.isChecked()
        self.stamp_check_date.setText(self._t("with_date") if on else self._t("without_date"))
    def _refresh_saved(self):
        self.list_saved.clear()
        for f in sig_ops.list_signatures():
            item = QListWidgetItem(f.name); item.setData(Qt.ItemDataRole.UserRole, str(f))
            pix = QPixmap(str(f))
            if not pix.isNull():
                item.setIcon(QIcon(pix.scaled(120, 44, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)))
            self.list_saved.addItem(item)
    def _refresh_custom_stamps(self):
        self.list_custom.clear()
        for item in load_custom_stamps():
            w = QListWidgetItem(item.get("title", _msg("Σφραγίδα"))); w.setData(Qt.ItemDataRole.UserRole, item)
            try:
                pix = QPixmap(item.get("file", ""))
                if not pix.isNull():
                    w.setIcon(QIcon(pix.scaled(140, 52, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)))
            except Exception: pass
            self.list_custom.addItem(w)
    def _use_stamp(self, text, color, shape):
        try:
            out_dir = sig_ops.signatures_dir() if hasattr(sig_ops, 'signatures_dir') else Path.home() / "Documents" / "PDF-Tsopy" / "signatures"
            out_dir.mkdir(parents=True, exist_ok=True)
            display_text = _stamp_text(text, self._lang)
            out = out_dir / f"stamp_{text}.png"
            create_stamp_png(display_text, color, shape, out, include_date=self.stamp_check_date.isChecked())
            self._refresh_saved()
            for row in range(self.list_saved.count()):
                item = self.list_saved.item(row)
                if item.data(Qt.ItemDataRole.UserRole) == str(out):
                    self.list_saved.setCurrentItem(item); break
            self.pad.clear(); self._selected_stamp = out
            QMessageBox.information(self, _msg("Σφραγίδα"), _msg("Διάλεξες: {0}\nΤώρα διάλεξε Σελίδα + Θέση από κάτω και πάτα «Τοποθέτηση στο PDF».").format(display_text))
        except Exception as e: QMessageBox.critical(self, _msg("Σφάλμα"), str(e))
    def _create_custom_stamp(self):
        name = self.custom_name.text().strip(); company = self.custom_company.text().strip()
        afm = self.custom_afm.text().strip(); phone = self.custom_phone.text().strip(); addr = self.custom_address.text().strip()
        if not name and not company:
            QMessageBox.warning(self, _msg("Σφραγίδα"), _msg("Γράψε τουλάχιστον Όνομα ή Εταιρεία.")); return
        color = "#" + self.custom_color.currentText().split("#")[-1].strip()
        shape = "round" if self.custom_shape.currentIndex() == 1 else "rect"
        lines = []
        if name: lines.append(name)
        if company: lines.append(company)
        if afm: lines.append(_msg("ΑΦΜ: {0}").format(afm))
        if phone: lines.append(_msg("Τηλ: {0}").format(phone))
        if addr: lines.append(addr)
        title = company or name
        try:
            out_dir = sig_ops.signatures_dir() if hasattr(sig_ops, 'signatures_dir') else Path.home() / "Documents" / "PDF-Tsopy" / "signatures"
            out_dir.mkdir(parents=True, exist_ok=True)
            safe = "".join(c for c in title if c.isalnum() or c in (" ", "-", "_")).strip().replace(" ", "_") or "custom"
            out = out_dir / f"custom_{safe}.png"; i = 1
            while out.exists():
                out = out_dir / f"custom_{safe}_{i}.png"; i += 1
            create_custom_stamp_png(lines, color, shape, out, include_date=False)
            items = load_custom_stamps(); items.append({"title": title, "file": str(out), "lines": lines, "color": color, "shape": shape}); save_custom_stamps(items)
            self._refresh_custom_stamps(); self._refresh_saved()
            QMessageBox.information(self, _msg("Σφραγίδα"), _msg("Αποθηκεύτηκε: {0}\nΤώρα πάτα «Χρήση επιλεγμένης» και μετά «Τοποθέτηση στο PDF».").format(title))
        except Exception as e: QMessageBox.critical(self, _msg("Σφάλμα"), str(e))
    def _use_custom_stamp(self, item):
        if not item: return
        data = item.data(Qt.ItemDataRole.UserRole)
        if not data: return
        f = Path(data.get("file", ""))
        if not f.exists():
            QMessageBox.warning(self, _msg("Σφραγίδα"), _msg("Το αρχείο δεν βρέθηκε.")); return
        self._selected_stamp = f; self.pad.clear()
        QMessageBox.information(self, _msg("Σφραγίδα"), _msg("Διάλεξες: {0}\nΠάτα «Τοποθέτηση στο PDF».").format(data.get("title", "")))
    def _delete_custom_stamp(self):
        item = self.list_custom.currentItem()
        if not item: return
        data = item.data(Qt.ItemDataRole.UserRole)
        items = [x for x in load_custom_stamps() if x.get("file") != data.get("file")]; save_custom_stamps(items)
        try: Path(data.get("file","")).unlink(missing_ok=True)
        except Exception: pass
        self._refresh_custom_stamps()
    def _load_from_file(self):
        path, _ = QFileDialog.getOpenFileName(self, _msg("Διάλεξε εικόνα υπογραφής"), "", _msg("Εικόνες (*.png *.jpg *.jpeg *.bmp *.webp);;Όλα τα αρχεία (*.*)"))
        if not path: return
        try:
            import shutil
            src_path = Path(path)
            dest_dir = sig_ops.signatures_dir() if hasattr(sig_ops, 'signatures_dir') else Path.home() / "Documents" / "PDF-Tsopy" / "signatures"
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / src_path.name; i = 1
            while dest.exists():
                dest = dest_dir / f"{src_path.stem}_{i}{src_path.suffix}"; i += 1
            shutil.copy2(src_path, dest); self._refresh_saved()
            for row in range(self.list_saved.count()):
                item = self.list_saved.item(row)
                if item.data(Qt.ItemDataRole.UserRole) == str(dest):
                    self.list_saved.setCurrentItem(item); break
            QMessageBox.information(self, _msg("Υπογραφή"), _msg("Φορτώθηκε: {0}").format(dest.name))
        except Exception as e: QMessageBox.critical(self, _msg("Σφάλμα"), str(e))
    def _get_selected_signature(self):
        if getattr(self, '_selected_stamp', None) and self.pad.is_empty:
            p = self._selected_stamp
            if p.exists(): return p
        if not self.pad.is_empty:
            out = sig_ops.default_signature_path("my_signature")
            sig_ops.create_signature_png(self.pad.strokes, out); self._refresh_saved(); return out
        item = self.list_saved.currentItem()
        if item: return Path(item.data(Qt.ItemDataRole.UserRole))
        files = sig_ops.list_signatures()
        if files: return files[0]
        return None
    def _save_signature(self):
        if self.pad.is_empty:
            QMessageBox.warning(self, _msg("Υπογραφή"), _msg("Σχεδίασε πρώτα την υπογραφή σου.")); return
        out = sig_ops.default_signature_path("my_signature")
        sig_ops.create_signature_png(self.pad.strokes, out); self.pad.clear(); self._refresh_saved()
        QMessageBox.information(self, _msg("Υπογραφή"), _msg("Αποθηκεύτηκε:\n{0}").format(out))
    def _calc_rect(self, pw, ph):
        w, h = 180, 66; pos = getattr(self, "_pos_map", {}).get(self.combo_pos.currentText(), self.combo_pos.currentText())
        # Μετατροπή μεταφρασμένης θέσης σε κωδικό: BR/BL/TR/C, αλλιώς ελληνικά fallback
        _greek = {"Κάτω δεξιά": "BR", "Κάτω αριστερά": "BL", "Πάνω δεξιά": "TR", "Κέντρο": "C"}
        pos = _greek.get(self.combo_pos.currentText(), pos)
        if pos == "BR": return (pw-36-w, ph-36-h, pw-36, ph-36)
        if pos == "BL": return (36, ph-36-h, 36+w, ph-36)
        if pos == "TR": return (pw-36-w, 36, pw-36, 36+h)
        return (pw/2-w/2, ph/2-h/2, pw/2+w/2, ph/2+h/2)
    def get_result(self):
        if self._result is not None: return self._result
        sig_path = self._get_selected_signature()
        if not sig_path: return None
        page_idx = self.spin_page.value()-1
        self._result = SignatureResult(sig_path, page_idx, self.combo_pos.currentText(), None)
        return self._result
    def get_signature(self):
        r = self.get_result(); return r["signature_path"] if r else None
    def result(self): return self.get_result()
    def _place_signature(self):
        sig_path = self._get_selected_signature()
        if not sig_path or not sig_path.exists():
            QMessageBox.warning(self, _msg("Υπογραφή"), _msg("Σχεδίασε ή διάλεξε πρώτα μια υπογραφή / σφραγίδα.")); return
        page_idx = self.spin_page.value()-1
        if self._fitz_doc is not None:
            try:
                import fitz
                page = self._fitz_doc[page_idx]
                rect = self._calc_rect(page.rect.width, page.rect.height)
                self._result = SignatureResult(sig_path, page_idx, self.combo_pos.currentText(), rect)
                self.accept()
            except Exception as e: QMessageBox.critical(self, _msg("Σφάλμα"), str(e))
            return
        if not self._current_pdf or not self._current_pdf.exists():
            QMessageBox.warning(self, _msg("Υπογραφή"), _msg("Άνοιξε πρώτα ένα PDF.")); return
        out, _ = QFileDialog.getSaveFileName(self, _msg("Αποθήκευση υπογεγραμμένου PDF"), str(self._current_pdf.with_name(self._current_pdf.stem + "_signed.pdf")), "PDF (*.pdf)")
        if not out: return
        try:
            import fitz
            doc = fitz.open(self._current_pdf)
            try: page = doc[page_idx]; rect = self._calc_rect(page.rect.width, page.rect.height)
            finally: doc.close()
            sig_ops.add_signature_to_pdf(self._current_pdf, out, sig_path, page_idx, rect)
            QMessageBox.information(self, _msg("Υπογραφή"), _msg("Το PDF αποθηκεύτηκε με υπογραφή:\n{0}").format(out))
            self.accept()
        except Exception as e: QMessageBox.critical(self, _msg("Σφάλμα"), str(e))

def open_signature_dialog(*args, **kwargs):
    dlg = SignatureDialog(*args, **kwargs)
    return dlg.exec()
