import sys
from pathlib import Path
from PyQt6.QtCore import QCoreApplication, QSettings, QTranslator

SUPPORTED = {
    "fr": "pdf_tsopy_fr.qm",
    "en": "pdf_tsopy_en.qm",
    "de": "pdf_tsopy_de.qm",
    "el": "pdf_tsopy_el.qm",
    "it": "pdf_tsopy_it.qm",
    "es": "pdf_tsopy_es.qm",
}
SUPPORTED_LANGS = {"el": "Ελληνικά", "en": "English", "fr": "Français", "de": "Deutsch",
                   "it": "Italiano", "es": "Español"}
DEFAULT_LANG = "el"
_translator = None
_qt_translator = None

def _settings():
    return QSettings("PDF-Tsopy", "PDF-Tsopy")

def get_language():
    lang = str(_settings().value("language", DEFAULT_LANG))
    return lang if lang in SUPPORTED else DEFAULT_LANG

def set_first_language():
    """Μόνο στην πρώτη εκκίνηση σε καινούριο υπολογιστή: γλώσσα από τα Windows.

    Ελληνικά αν το ζητούν τα Windows ή αν ο υπολογιστής είναι σε ώρα Ελλάδας/Κύπρου,
    μία από τις άλλες γλώσσες αν υπάρχει, αλλιώς αγγλικά. Όποιος έχει ήδη το πρόγραμμα δεν αλλάζει τίποτα."""
    s = _settings()
    if s.contains("language"):
        return
    try:
        from pdf_tsopy import donation
        if int(donation._settings().value(donation._KEY_COUNT, 0, type=int)) > 0:
            return
        from PyQt6.QtCore import QLocale, QTimeZone
        zone = bytes(QTimeZone.systemTimeZoneId()).decode("ascii", "ignore")
        if zone in ("Europe/Athens", "Asia/Nicosia", "Europe/Nicosia", "Asia/Famagusta"):
            lang = "el"
        else:
            lang = QLocale.system().name()[:2]
        s.setValue("language", lang if lang in SUPPORTED else "en")
    except Exception:
        pass

def get_translations_dir():
    candidates = [
        Path(__file__).resolve().parent / "translations",
        Path(sys.executable).resolve().parent / "_internal" / "pdf_tsopy" / "translations",
        Path(sys.executable).resolve().parent / "translations",
        Path.cwd() / "src" / "pdf_tsopy" / "translations",
    ]
    for c in candidates:
        if c.is_dir():
            return c
    return candidates[0]

def _install_qt_buttons(lang, app):
    """Τα έτοιμα κουμπιά του Qt (Yes / No / Cancel…) στη γλώσσα του προγράμματος, όπου υπάρχουν."""
    global _qt_translator
    try:
        if _qt_translator is not None:
            app.removeTranslator(_qt_translator)
            _qt_translator = None
        if lang in ("de", "fr", "it", "es"):
            from PyQt6.QtCore import QLibraryInfo
            t = QTranslator()
            if t.load(f"qtbase_{lang}", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
                app.installTranslator(t)
                _qt_translator = t
    except Exception:
        pass

def set_language(lang, app=None):
    global _translator
    if lang not in SUPPORTED:
        lang = DEFAULT_LANG
    _settings().setValue("language", lang)
    if app is None:
        app = QCoreApplication.instance()
    if app is None:
        return False
    if _translator is not None:
        app.removeTranslator(_translator)
    _install_qt_buttons(lang, app)
    _translator = QTranslator()
    if lang == "fr":
        return True
    qm_path = get_translations_dir() / SUPPORTED[lang]
    if qm_path.exists() and _translator.load(str(qm_path)):
        app.installTranslator(_translator)
        return True
    print(f"WARNING: .qm not found: {qm_path}")
    return False

def install_saved_language(app):
    return set_language(get_language(), app)

# --- Παλιά ονόματα, για συμβατότητα ---
current_lang = get_language
set_lang = set_language
install_translator = install_saved_language


def tr_fb(context, source, table=None):
    """Μετάφραση από το .qm· αν το κλειδί λείπει από το .qm, χρησιμοποιεί τον πίνακα `table`.

    Η γλώσσα-πηγή του project είναι τα γαλλικά (όπως στα .ts), οπότε αν δεν
    υπάρχει μετάφραση επιστρέφεται το ίδιο το γαλλικό κείμενο.
    table: {"γαλλικό κείμενο": {"el": "...", "en": "...", "de": "..."}}  ή  {"γαλλικό κείμενο": ("el", "en", "de", "it", "es")}
    Αν λείπουν τα ιταλικά ή τα ισπανικά, δείχνει το αγγλικό κείμενο.
    """
    text = QCoreApplication.translate(context, source)
    if text != source or not table:
        return text
    entry = table.get(source)
    if entry is None:
        return source
    lang = get_language()
    if isinstance(entry, (tuple, list)):          # (el, en, de, it, es)
        idx = {"el": 0, "en": 1, "de": 2, "it": 3, "es": 4}.get(lang)
        if idx is None:
            return source
        return entry[idx] if idx < len(entry) else entry[1]
    if lang in ("it", "es") and lang not in entry:
        return entry.get("en", source)
    return entry.get(lang, source)                # {"el": ..., "en": ..., "de": ...}
