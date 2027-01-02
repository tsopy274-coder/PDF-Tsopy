# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
"""ui/reader.py — Ανάγνωση εγγράφου με φωνή: PageReader (ελεγκτής) και παράθυρο ρυθμίσεων φωνής.
Δύο μηχανές: online (φωνές Microsoft Edge, EL/EN/DE/FR/IT/ES) και offline (φωνές των Windows)."""
from PyQt6.QtCore import QObject, QTimer, QSettings, Qt, pyqtSignal
from PyQt6.QtWidgets import (QApplication, QDialog, QVBoxLayout, QFormLayout, QComboBox, QSpinBox, QPushButton,
                             QDialogButtonBox, QMessageBox, QLabel)
from pdf_tsopy.i18n import tr_fb
from pdf_tsopy.operations import speech as sp

_FB = {
    "Lecture": {"el": "Ανάγνωση", "en": "Reading", "de": "Vorlesen", "it": "Lettura", "es": "Lectura"},
    "Ouvrez d'abord un PDF.": {"el": "Άνοιξε πρώτα ένα PDF.", "en": "Open a PDF first.", "de": "Öffnen Sie zuerst ein PDF.", "it": "Apri prima un PDF.", "es": "Abre primero un PDF."},
    "Voix et vitesse": {"el": "Φωνή και ταχύτητα", "en": "Voice and speed", "de": "Stimme und Tempo", "it": "Voce e velocità", "es": "Voz y velocidad"},
    "Moteur :": {"el": "Μηχανή:", "en": "Engine:", "de": "Engine:", "it": "Motore:", "es": "Motor:"},
    "Automatique (online, sinon Windows)": {"el": "Αυτόματη (online, αλλιώς Windows)",
                                            "en": "Automatic (online, else Windows)",
                                            "de": "Automatisch (online, sonst Windows)",
                                            "it": "Automatico (online, altrimenti Windows)",
                                            "es": "Automático (en línea; si no, Windows)"},
    "En ligne (voix Microsoft Edge)": {"el": "Online (φωνές Microsoft Edge)",
                                       "en": "Online (Microsoft Edge voices)", "de": "Online (Microsoft-Edge-Stimmen)",
                                       "it": "Online (voci Microsoft Edge)",
                                       "es": "En línea (voces de Microsoft Edge)"},
    "Hors ligne (voix Windows)": {"el": "Offline (φωνές Windows)", "en": "Offline (Windows voices)",
                                  "de": "Offline (Windows-Stimmen)",
                                                                        "it": "Offline (voci di Windows)",
                                                                        "es": "Sin conexión (voces de Windows)"},
    "Voix en ligne :": {"el": "Φωνή online:", "en": "Online voice:", "de": "Online-Stimme:", "it": "Voce online:", "es": "Voz en línea:"},
    "Voix Windows :": {"el": "Φωνή Windows:", "en": "Windows voice:", "de": "Windows-Stimme:", "it": "Voce di Windows:", "es": "Voz de Windows:"},
    "Automatique (selon la langue du texte)": {"el": "Αυτόματη (ανά γλώσσα κειμένου)",
                                               "en": "Automatic (by text language)",
                                               "de": "Automatisch (nach Textsprache)",
                                               "it": "Automatica (in base alla lingua del testo)",
                                               "es": "Automática (según el idioma del texto)"},
    "Vitesse :": {"el": "Ταχύτητα:", "en": "Speed:", "de": "Tempo:", "it": "Velocità:", "es": "Velocidad:"},
    "Tester": {"el": "Δοκιμή", "en": "Test", "de": "Testen", "it": "Prova", "es": "Probar"},
    "Les voix en ligne utilisent internet. Hors ligne, il faut installer les voix dans les paramètres de Windows.": {
        "el": "Οι φωνές online χρειάζονται internet. Για offline πρέπει να εγκατασταθούν φωνές από τις Ρυθμίσεις των Windows.",
        "en": "Online voices need internet. For offline use, install voices in Windows Settings.",
        "de": "Online-Stimmen benötigen Internet. Offline müssen Stimmen in den Windows-Einstellungen installiert werden.",
        "it": "Le voci online richiedono Internet. Per l’uso offline, installa le voci nelle Impostazioni di Windows.",
        "es": "Las voces en línea necesitan Internet. Para usarlas sin conexión, instala voces en la Configuración de Windows."},
    "La synthèse vocale n'est pas disponible :\n{0}": {
        "el": "Η ανάγνωση με φωνή δεν είναι διαθέσιμη:\n{0}",
        "en": "Speech is not available:\n{0}", "de": "Die Sprachausgabe ist nicht verfügbar:\n{0}",
        "it": "La lettura vocale non è disponibile:\n{0}",
        "es": "La lectura en voz alta no está disponible:\n{0}"},
    "Aucun texte à lire. Si le document est scanné, faites d'abord « OCR — Rendre cherchable ».": {
        "el": "Δεν υπάρχει κείμενο για ανάγνωση. Αν το έγγραφο είναι σκαναρισμένο, κάνε πρώτα «OCR — Αναζητήσιμο».",
        "en": "There is no text to read. If the document is scanned, run \"OCR — Searchable\" first.",
        "de": "Kein Text zum Vorlesen. Bei gescannten Dokumenten zuerst „OCR — Durchsuchbar“ ausführen.",
        "it": "Non c’è testo da leggere. Se il documento è una scansione, esegui prima «OCR — Ricercabile».",
        "es": "No hay texto para leer. Si el documento es un escaneo, ejecuta primero «OCR — Con búsqueda»."},
    "Pas de connexion : lecture avec la voix Windows.": {
        "el": "Δεν υπάρχει σύνδεση: συνεχίζω με τη φωνή των Windows.",
        "en": "No connection: continuing with the Windows voice.",
        "de": "Keine Verbindung: weiter mit der Windows-Stimme.",
        "it": "Nessuna connessione: si continua con la voce di Windows.",
        "es": "Sin conexión: se continúa con la voz de Windows."},
    "Windows n'a pas de voix pour cette langue ({0}) : le texte sera mal prononcé. "
    "Ajoutez la voix dans les paramètres de Windows (Heure et langue → Voix), ou utilisez les voix en ligne.": {
        "el": "Τα Windows δεν έχουν φωνή για τη γλώσσα αυτή ({0}), οπότε θα διαβαστεί λάθος. "
              "Πρόσθεσε φωνή από τις Ρυθμίσεις των Windows (Ώρα και γλώσσα → Ομιλία) ή χρησιμοποίησε τις online φωνές.",
        "en": "Windows has no voice for this language ({0}); the text will be mispronounced. "
              "Add a voice in Windows Settings (Time & language → Speech) or use the online voices.",
        "de": "Windows hat keine Stimme für diese Sprache ({0}); der Text wird falsch gesprochen. "
              "Fügen Sie eine Stimme in den Windows-Einstellungen hinzu oder nutzen Sie die Online-Stimmen.",
        "it": "Windows non ha una voce per questa lingua ({0}); il testo verrà pronunciato male. Aggiungi una voce nelle Impostazioni di Windows (Data/ora e lingua → Voce) oppure usa le voci online.",
        "es": "Windows no tiene una voz para este idioma ({0}); el texto se pronunciará mal. Añade una voz en la Configuración de Windows (Hora e idioma → Voz) o usa las voces en línea."},
}

_SAMPLES = {
    "el": "Αυτή είναι μια δοκιμή της φωνής.",
    "en": "This is a test of the voice.",
    "de": "Dies ist ein Test der Stimme.",
    "fr": "Ceci est un test de la voix.",
    "it": "Questa è una prova della voce.",
    "es": "Esta es una prueba de la voz.",
}


def _t(k):
    return tr_fb("Reader", k, _FB)


def _settings():
    return QSettings("Bit-Scripts", "PDF-Tsopy")


def _rate():
    try:
        return int(_settings().value("speech/rate", 0))
    except Exception:                                       # noqa: BLE001
        return 0


class PageReader(QObject):
    """Διαβάζει το έγγραφο σελίδα-σελίδα από την τρέχουσα σελίδα. Καταστάσεις: idle | playing | paused."""
    state_changed = pyqtSignal(str)

    def __init__(self, document, viewer, parent=None, speech=None, online=None, owner=None, onecore=None):
        super().__init__(parent)
        self._doc0 = document
        self._owner = owner            # η καρτέλα: το .document της αλλάζει όταν ανοίγει/αλλάζει PDF
        self._bound = None
        self.viewer = viewer
        self.sapi = speech or sp.Speech()
        self.online = online if online is not None else (None if speech is not None else sp.OnlineSpeech())
        self.onecore = onecore if onecore is not None else (None if speech is not None else sp.OneCoreSpeech())
        self.offline_mode = False
        self.speech = self.sapi            # ενεργή μηχανή
        self.state = "idle"
        self._page = 0
        self._text = ""
        self._parent_w = None
        self._warned = set()
        self._last_code = None         # γλώσσα της προηγούμενης σελίδας (για σελίδες με λίγο κείμενο/μόνο αριθμούς)
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._tick)

    @property
    def document(self):
        return self._owner.document if self._owner is not None else self._doc0

    def _bind_doc(self):
        d = self.document
        if d is not self._bound:
            self._bound = d
            try:
                d.changed.connect(self.stop)
            except Exception:                               # noqa: BLE001
                pass

    # ── επιλογή μηχανής ───────────────────────────────────────
    def _offline_for(self, code):
        """Offline: νέο σύστημα Windows (OneCore) αν έχει φωνή για τη γλώσσα, αλλιώς SAPI."""
        oc = self.onecore
        if oc is not None and oc.available():
            if sp.onecore_has_voice(code) or oc._synth is not sp._onecore_synth:
                return oc
        return self.sapi if self.sapi.available() else (oc if oc is not None and oc.available() else None)

    def _pick_engine(self):
        pref = str(_settings().value("speech/engine", "auto"))
        on_ok = self.online is not None and self.online.available()
        self.offline_mode = False
        if pref == "online":
            return self.online if on_ok else None
        self.offline_mode = True
        if pref == "offline":
            return self._offline_for("el")
        if on_ok:
            self.offline_mode = False
            return self.online
        return self._offline_for("el")

    # ── έλεγχος ────────────────────────────────────────────────
    def start(self, parent_widget=None):
        if not self.document.is_open:
            QMessageBox.information(parent_widget, _t("Lecture"), _t("Ouvrez d'abord un PDF."))
            return
        self._parent_w = parent_widget
        self.stop()
        self._bind_doc()
        eng = self._pick_engine()
        if eng is None:
            err = (self.online.error if self.online is not None and self.online.error else self.sapi.error) or ""
            QMessageBox.information(parent_widget, _t("Lecture"), _t("La synthèse vocale n'est pas disponible :\n{0}").format(err))
            return
        self.speech = eng
        try:
            self._page = int(self.viewer.current_page_index)
        except Exception:                                   # noqa: BLE001
            self._page = 0
        eng.set_rate(_rate())
        if not self._speak_from(self._page):
            QMessageBox.information(parent_widget, _t("Lecture"),
                                    _t("Aucun texte à lire. Si le document est scanné, faites d'abord « OCR — Rendre cherchable »."))
            return
        self._set_state("loading")
        self._busy(True)
        self._timer.start()

    def _busy(self, on):
        """Κέρσορας αναμονής όσο περιμένουμε να ξεκινήσει η φωνή."""
        if on and not getattr(self, "_busy_on", False):
            QApplication.setOverrideCursor(Qt.CursorShape.BusyCursor)
            self._busy_on = True
        elif not on and getattr(self, "_busy_on", False):
            QApplication.restoreOverrideCursor()
            self._busy_on = False

    def toggle_pause(self):
        if self.state == "playing":
            self.speech.pause()
            self._set_state("paused")
        elif self.state == "paused":
            self.speech.resume()
            self._set_state("playing")

    def stop(self, *_):
        if self.state != "idle":
            self._timer.stop()
            self._busy(False)
            self.speech.stop()
            self._set_state("idle")

    def preview(self, engine, online_voice, win_voice, rate):
        """Δοκιμή από το παράθυρο ρυθμίσεων (χωρίς να αλλάξει τις αποθηκευμένες ρυθμίσεις)."""
        self.stop()
        try:
            if engine == "offline" or (engine == "auto" and (self.online is None or not self.online.available())):
                oc = self.onecore
                oc_names = [n for n, _l in sp.onecore_voices()]
                if oc is not None and oc.available() and sp.onecore_has_voice("el") and win_voice in ["auto"] + oc_names:
                    oc.set_voice_name(win_voice if win_voice != "auto" else "el")
                    oc.set_rate(rate)
                    oc.speak(_SAMPLES["el"])
                    self.speech = oc
                    self._set_state("loading")
                    self._busy(True)
                    self._timer.start()
                    return
                s = self.sapi
                if not s.available():
                    return
                code = "el"
                if win_voice != "auto":
                    for i, name, lang in s.voices():
                        if name == win_voice:
                            s.set_voice(i)
                            code = next((c for c in _SAMPLES if s.lang_matches(lang, c)), "en")
                else:
                    gi = s.voice_index_for_lang("el")
                    if gi is not None:
                        s.set_voice(gi)
                s.set_rate(rate)
                s.speak(_SAMPLES[code])
            else:
                o = self.online
                code = "el"
                if online_voice != "auto":
                    o.set_voice_name(online_voice)
                    code = next((c for n, _l, c in sp.ONLINE_VOICES if n == online_voice), "el")
                else:
                    o.set_voice_name(sp.DEFAULT_ONLINE["el"])
                o.set_rate(rate)
                o.speak(_SAMPLES[code])
                self.speech = o
                self._set_state("loading")
                self._busy(True)
                self._timer.start()
        except Exception:                                   # noqa: BLE001
            pass

    # ── εσωτερικά ──────────────────────────────────────────────
    def _set_state(self, s):
        if s != self.state:
            self.state = s
            self.state_changed.emit(s)

    def _warn_once(self, key, text):
        if key not in self._warned:
            self._warned.add(key)
            QMessageBox.information(self._parent_w, _t("Lecture"), text)

    def _choose_voice(self, text):
        code = sp.detect_lang(text, fallback=self._last_code or "en")
        if sum(1 for c in text if c.isalpha()) >= 20:
            self._last_code = code
        s = _settings()
        if self.offline_mode:
            self.speech = self._offline_for(code)
            if self.speech is None:
                return
            self.speech.set_rate(_rate())
        if self.speech is self.online:
            pref = str(s.value("speech/voice_online", "auto"))
            self.online.set_voice_name(pref if pref != "auto" else sp.DEFAULT_ONLINE[code])
            return
        pref = str(s.value("speech/voice", "auto"))
        if self.speech is self.onecore:
            names = [n for n, _l in sp.onecore_voices()]
            self.onecore.set_voice_name(pref if pref in names else code)
            if not sp.onecore_has_voice(code) and self.onecore._synth is sp._onecore_synth and code != "en":
                self._warn_no_voice(code)
            return
        try:
            voices = self.sapi.voices()
        except Exception:                                   # noqa: BLE001
            return
        if pref != "auto":
            for i, name, _l in voices:
                if name == pref:
                    self.sapi.set_voice(i)
                    return
        gi = self.sapi.voice_index_for_lang(code)
        if gi is not None:
            self.sapi.set_voice(gi)
        elif code != "en":
            self._warn_no_voice(code)

    def _warn_no_voice(self, code):
        self._warn_once(code, _t(
            "Windows n'a pas de voix pour cette langue ({0}) : le texte sera mal prononcé. "
            "Ajoutez la voix dans les paramètres de Windows (Heure et langue → Voix), ou utilisez les voix en ligne.").format(
                sp.lang_name(code)))

    def _speak_from(self, first):
        """Βρίσκει την πρώτη σελίδα με κείμενο από τη `first` και την ξεκινά. False αν δεν υπάρχει."""
        doc = self.document.fitz_doc
        for i in range(first, len(doc)):
            text = sp.page_text(doc[i])
            if text.strip():
                self._page = i
                self._text = text
                try:
                    self.viewer._scroll_to_page(i)
                except Exception:                           # noqa: BLE001
                    pass
                self._choose_voice(text)
                self.speech.speak(sp.prepare_for_speech(text, sp.detect_lang(text, fallback=self._last_code or "en")))
                return True
        return False

    def _tick(self):
        if self.state not in ("playing", "loading"):
            return
        if self.state == "loading" and getattr(self.speech, "is_playing", lambda: True)():
            self._busy(False)
            self._set_state("playing")
        if self._bound is not None and self.document is not self._bound:
            self.stop()          # άλλαξε καρτέλα/έγγραφο
            return
        if not self.speech.is_done():
            return
        if getattr(self.speech, "failed", False):
            failed = self.speech
            err = failed.error or ""
            pref = str(_settings().value("speech/engine", "auto"))
            alt = None
            if failed is self.online and pref == "auto":
                alt = self._offline_for(sp.detect_lang(self._text))
                if alt is not None:
                    self.offline_mode = True
                    self._warn_once("offline", _t("Pas de connexion : lecture avec la voix Windows."))
            elif failed is self.onecore and self.sapi.available():
                alt = self.sapi
                self.offline_mode = False
            if alt is not None and alt is not failed:
                self.speech = alt
                alt.set_rate(_rate())
                self._choose_voice(self._text)
                self.speech.speak(self._text)
                self._busy(False)
                self._set_state("playing")
                return
            self.stop()
            QMessageBox.information(self._parent_w, _t("Lecture"),
                                    _t("La synthèse vocale n'est pas disponible :\n{0}").format(err))
            return
        if not (self.document.is_open and self._speak_from(self._page + 1)):
            self.stop()


class VoiceDialog(QDialog):
    """Μηχανή, φωνές και ταχύτητα, με δοκιμή."""

    def __init__(self, reader, parent=None):
        super().__init__(parent)
        self.reader = reader
        self.setWindowTitle(_t("Voix et vitesse"))
        s = _settings()
        lay = QVBoxLayout(self)
        form = QFormLayout()

        self._eng = QComboBox()
        self._eng.addItem(_t("Automatique (online, sinon Windows)"), "auto")
        self._eng.addItem(_t("En ligne (voix Microsoft Edge)"), "online")
        self._eng.addItem(_t("Hors ligne (voix Windows)"), "offline")
        k = self._eng.findData(str(s.value("speech/engine", "auto")))
        self._eng.setCurrentIndex(k if k >= 0 else 0)

        self._von = QComboBox()
        self._von.addItem(_t("Automatique (selon la langue du texte)"), "auto")
        for name, label, _c in sp.ONLINE_VOICES:
            self._von.addItem(label, name)
        k = self._von.findData(str(s.value("speech/voice_online", "auto")))
        self._von.setCurrentIndex(k if k >= 0 else 0)

        self._vwin = QComboBox()
        self._vwin.addItem(_t("Automatique (selon la langue du texte)"), "auto")
        for name, _lang in sp.onecore_voices():
            self._vwin.addItem(name, name)
        try:
            if reader.sapi.available():
                for _i, name, _l in reader.sapi.voices():
                    self._vwin.addItem(name, name)
        except Exception:                                   # noqa: BLE001
            pass
        k = self._vwin.findData(str(s.value("speech/voice", "auto")))
        self._vwin.setCurrentIndex(k if k >= 0 else 0)

        self._rate = QSpinBox()
        self._rate.setRange(-10, 10)
        self._rate.setValue(_rate())

        form.addRow(_t("Moteur :"), self._eng)
        form.addRow(_t("Voix en ligne :"), self._von)
        form.addRow(_t("Voix Windows :"), self._vwin)
        form.addRow(_t("Vitesse :"), self._rate)
        lay.addLayout(form)
        note = QLabel(_t("Les voix en ligne utilisent internet. Hors ligne, il faut installer les voix dans les paramètres de Windows."))
        note.setWordWrap(True)
        lay.addWidget(note)
        b_test = QPushButton(_t("Tester"))
        b_test.clicked.connect(self._test)
        lay.addWidget(b_test)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _test(self):
        self.reader.preview(self._eng.currentData(), self._von.currentData(),
                            self._vwin.currentData(), self._rate.value())

    def _ok(self):
        s = _settings()
        s.setValue("speech/engine", self._eng.currentData())
        s.setValue("speech/voice_online", self._von.currentData())
        s.setValue("speech/voice", self._vwin.currentData())
        s.setValue("speech/rate", self._rate.value())
        self.reader.stop()
        self.accept()

    def reject(self):
        self.reader.stop()
        super().reject()
