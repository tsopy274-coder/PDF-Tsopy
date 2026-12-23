import sys
from pathlib import Path
from PyQt6.QtCore import QCoreApplication, QSettings, QTranslator

SUPPORTED = {
    "fr": "pdf_tsopy_fr.qm",
    "en": "pdf_tsopy_en.qm",
    "de": "pdf_tsopy_de.qm",
    "el": "pdf_tsopy_el.qm",
}
SUPPORTED_LANGS = {"el": "Ελληνικά", "en": "English", "fr": "Français", "de": "Deutsch"}
DEFAULT_LANG = "el"
_translator = None

def _settings():
    return QSettings("PDF-Tsopy", "PDF-Tsopy")

def get_language():
    lang = str(_settings().value("language", DEFAULT_LANG))
    return lang if lang in SUPPORTED else DEFAULT_LANG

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
    table: {"γαλλικό κείμενο": {"el": "...", "en": "...", "de": "..."}}  ή  {"γαλλικό κείμενο": ("el", "en", "de")}
    """
    text = QCoreApplication.translate(context, source)
    if text != source or not table:
        return text
    entry = table.get(source)
    if entry is None:
        return source
    lang = get_language()
    if isinstance(entry, (tuple, list)):          # (el, en, de)
        idx = {"el": 0, "en": 1, "de": 2}.get(lang)
        return entry[idx] if idx is not None and idx < len(entry) else source
    return entry.get(lang, source)                # {"el": ..., "en": ..., "de": ...}
