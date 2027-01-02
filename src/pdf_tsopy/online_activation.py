# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""online_activation.py — Ενεργοποίηση με server (Cloudflare Worker) για κωδικούς TSOPY-3-…

• Ο κωδικός δένεται με 1 υπολογιστή (device id = hash του MachineGuid, ΟΧΙ προσωπικά δεδομένα).
• Ο server επιστρέφει υπογραφή Ed25519. Η εφαρμογή την αποθηκεύει και την επαληθεύει offline,
  άρα ο internet χρειάζεται ΜΟΝΟ τη στιγμή της ενεργοποίησης.
• Οι παλιοί κωδικοί (TSOPY-2-…) συνεχίζουν να δουλεύουν offline όπως πριν (δες donation.py).
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import ssl
import urllib.error
import urllib.request

# ── Ρυθμίσεις (συμπλήρωσέ τες μετά το deploy του Worker) ──────────────────────────
ACTIVATION_URL = "https://pdf-tsopy-activation.tsopy274.workers.dev/activate"      # π.χ. "https://pdf-tsopy-activation.ONOMA.workers.dev/activate"
PUBLIC_KEY_B64 = "bmLC2OZweB1Helgv9XwKkPryknrOhnEpO7vDkUfLsJ8="      # από το tools/make_keys.py
CONTACT_EMAIL = "tsopy274@gmail.com"       # το email υποστήριξης που θα φαίνεται στο μήνυμα «έχει ήδη ενεργοποιηθεί»
TIMEOUT = 12

_CODE_RE = re.compile(r"^TSOPY-3-[A-Z2-9]{4}-[A-Z2-9]{4}-[A-Z2-9]{4}$")


def normalize(code: str) -> str:
    import unicodedata
    c = unicodedata.normalize("NFKC", str(code or ""))
    c = re.sub(r"[‐-―−]", "-", c)
    return re.sub(r"\s+", "", c).upper()


def is_online_code(code: str) -> bool:
    return bool(_CODE_RE.match(normalize(code)))


def device_id() -> str:
    """Σταθερό, ανώνυμο αναγνωριστικό υπολογιστή (sha256 του MachineGuid των Windows)."""
    raw = ""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography",
                            0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            raw = str(winreg.QueryValueEx(k, "MachineGuid")[0])
    except Exception:
        pass
    if not raw:
        import uuid
        raw = f"mac-{uuid.getnode():012x}"
    return hashlib.sha256(("PDF-Tsopy|" + raw).encode("utf-8")).hexdigest()[:32]


def _message(code: str, device: str) -> bytes:
    return f"TSOPY3|{code}|{device}".encode("utf-8")


def verify_saved(code: str, sig_b64: str, device: str) -> bool:
    """Offline έλεγχος της υπογραφής του server + ότι ανήκει σε ΑΥΤΟΝ τον υπολογιστή."""
    try:
        code = normalize(code)
        if not (PUBLIC_KEY_B64 and sig_b64 and device and is_online_code(code)):
            return False
        if device != device_id():
            return False
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(PUBLIC_KEY_B64))
        pub.verify(base64.b64decode(sig_b64), _message(code, device))
        return True
    except Exception:
        return False


def _tls_context() -> ssl.SSLContext:
    """Ασφαλές TLS context: τα πιστοποιητικά των Windows ΜΑΖΙ με το πακέτο certifi.
    Έτσι δουλεύει και σε υπολογιστές όπου λείπει κάποια ρίζα από το κατάστημα των Windows.
    (Ο έλεγχος του πιστοποιητικού παραμένει πλήρης — δεν απενεργοποιείται τίποτα.)"""
    ctx = ssl.create_default_context()
    try:
        import certifi
        ctx.load_verify_locations(cafile=certifi.where())
    except Exception:
        pass
    return ctx


def _is_tls_error(exc: BaseException) -> bool:
    if isinstance(exc, ssl.SSLError):
        return True
    reason = getattr(exc, "reason", None)
    return isinstance(reason, ssl.SSLError)


def _post(url: str, payload: dict) -> tuple[int, dict]:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"content-type": "application/json", "user-agent": "PDF-Tsopy-Activation/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=_tls_context()) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")
        except Exception:
            return e.code, {}


def activate_online(code: str) -> tuple[str, str, str]:
    """Επιστρέφει (status, sig, device). status: ok | invalid | used | offline | tls | blocked | unconfigured"""
    code = normalize(code)
    if not (ACTIVATION_URL and PUBLIC_KEY_B64):
        return "unconfigured", "", ""
    try:
        from pdf_tsopy import settings
        if settings.network_blocked():
            return "blocked", "", ""
    except Exception:
        pass
    dev = device_id()
    try:
        status, data = _post(ACTIVATION_URL, {"code": code, "device": dev})
    except Exception as exc:
        return ("tls" if _is_tls_error(exc) else "offline"), "", ""
    if status == 200 and data.get("ok") and data.get("sig"):
        if verify_saved(code, data["sig"], dev):
            return "ok", data["sig"], dev
        return "invalid", "", ""
    if status == 409:
        return "used", "", ""
    if status in (400, 404):
        return "invalid", "", ""
    return "offline", "", ""


_WHO = {"el": "τον προγραμματιστή", "en": "the developer", "fr": "le développeur", "de": "den Entwickler", "it": "lo sviluppatore", "es": "el desarrollador"}

MESSAGES = {
    "used": {
        "el": "Ο κωδικός αυτός έχει ήδη ενεργοποιηθεί σε άλλον υπολογιστή.\nΑν άλλαξες υπολογιστή, επικοινώνησε με {who} ({email}) για να τον ελευθερώσουμε.",
        "en": "This code has already been activated on another computer.\nIf you changed computers, contact {who} ({email}) and we will release it.",
        "fr": "Ce code est déjà activé sur un autre ordinateur.\nSi vous avez changé d'ordinateur, contactez {who} ({email}).",
        "de": "Dieser Code wurde bereits auf einem anderen Computer aktiviert.\nBei Computerwechsel kontaktieren Sie {who} ({email}).",
        "it": "Questo codice è già stato attivato su un altro computer.\nSe hai cambiato computer, contatta {who} ({email}) e lo sbloccheremo.",
        "es": "Este código ya se ha activado en otro ordenador.\nSi has cambiado de ordenador, contacta con {who} ({email}) y lo liberaremos.",
    },
    "offline": {
        "el": "Δεν ήταν δυνατή η σύνδεση με τον server ενεργοποίησης.\nΈλεγξε το internet και δοκίμασε ξανά (χρειάζεται μόνο μία φορά).",
        "en": "Could not reach the activation server.\nCheck your internet connection and try again (needed only once).",
        "fr": "Impossible de joindre le serveur d'activation.\nVérifiez votre connexion et réessayez (nécessaire une seule fois).",
        "de": "Aktivierungsserver nicht erreichbar.\nPrüfen Sie Ihre Internetverbindung und versuchen Sie es erneut (nur einmal nötig).",
        "it": "Impossibile raggiungere il server di attivazione.\nControlla la connessione a Internet e riprova (serve una sola volta).",
        "es": "No se ha podido conectar con el servidor de activación.\nComprueba tu conexión a Internet e inténtalo de nuevo (solo hace falta una vez).",
    },
    "tls": {
        "el": "Δεν ήταν δυνατή η ασφαλής σύνδεση με τον server (πιστοποιητικό).\nΈλεγξε ότι η ώρα και η ημερομηνία των Windows είναι σωστές και ότι το antivirus δεν σαρώνει τις HTTPS συνδέσεις, και δοκίμασε ξανά.",
        "en": "A secure connection to the server could not be established (certificate).\nCheck that the Windows date and time are correct and that your antivirus is not scanning HTTPS connections, then try again.",
        "fr": "Impossible d'établir une connexion sécurisée avec le serveur (certificat).\nVérifiez la date et l'heure de Windows et que l'antivirus n'analyse pas les connexions HTTPS, puis réessayez.",
        "de": "Eine sichere Verbindung zum Server konnte nicht hergestellt werden (Zertifikat).\nPrüfen Sie Datum und Uhrzeit von Windows und ob Ihr Antivirus HTTPS-Verbindungen scannt, und versuchen Sie es erneut.",
        "it": "Non è stato possibile stabilire una connessione sicura con il server (certificato).\nControlla che la data e l’ora di Windows siano corrette e che l’antivirus non analizzi le connessioni HTTPS, poi riprova.",
        "es": "No se ha podido establecer una conexión segura con el servidor (certificado).\nComprueba que la fecha y la hora de Windows son correctas y que el antivirus no analiza las conexiones HTTPS, y vuelve a intentarlo.",
    },
    "blocked": {
        "el": "Η δικτυακή πρόσβαση της εφαρμογής είναι αποκλεισμένη στις ρυθμίσεις.\nΆρε τον αποκλεισμό για να ενεργοποιήσεις (μόνο μία φορά).",
        "en": "Network access is blocked in the app settings.\nUnblock it to activate (only once).",
        "fr": "L'accès réseau est bloqué dans les paramètres.\nDébloquez-le pour activer (une seule fois).",
        "de": "Der Netzwerkzugriff ist in den Einstellungen blockiert.\nHeben Sie die Sperre auf, um zu aktivieren (nur einmal).",
        "it": "L’accesso alla rete è bloccato nelle impostazioni dell’applicazione.\nSbloccalo per attivare (solo una volta).",
        "es": "El acceso a la red está bloqueado en los ajustes de la aplicación.\nDesbloquéalo para activar (solo una vez).",
    },
    "unconfigured": {
        "el": "Η ενεργοποίηση με server δεν έχει ρυθμιστεί σε αυτή την έκδοση.",
        "en": "Server activation is not configured in this version.",
        "fr": "L'activation par serveur n'est pas configurée dans cette version.",
        "de": "Die Server-Aktivierung ist in dieser Version nicht konfiguriert.",
        "it": "L’attivazione dal server non è configurata in questa versione.",
        "es": "La activación por servidor no está configurada en esta versión.",
    },
}


def message_for(status: str, lang: str) -> str:
    d = MESSAGES.get(status)
    if not d:
        return ""
    text = d.get(lang) or d["el"]
    who = _WHO.get(lang) or _WHO["el"]
    email = CONTACT_EMAIL or "—"
    return text.format(who=who, email=email) if "{" in text else text
