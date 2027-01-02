# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# -*- coding: utf-8 -*-
"""operations/speech.py — Ανάγνωση κειμένου με φωνή (Windows SAPI, χωρίς internet και χωρίς νέες βιβλιοθήκες)."""
import re

_GREEK = re.compile(r"[\u0370-\u03FF\u1F00-\u1FFF]")


_LCID = {"el": "08", "en": "09", "de": "07", "fr": "0c", "it": "10", "es": "0a"}   # χαμηλό byte του LCID (408, 409/809, 407, 40c, 410, 40a/c0a)
LANG_NAMES = {"el": "ελληνική", "en": "αγγλική", "de": "γερμανική", "fr": "γαλλική", "it": "ιταλική", "es": "ισπανική"}

_NATIVE = {"el": "Ελληνικά", "en": "English", "de": "Deutsch", "fr": "Français", "it": "Italiano", "es": "Español"}


def lang_name(code):
    """Όνομα γλώσσας για μηνύματα: στα ελληνικά «γερμανική», στις άλλες γλώσσες το δικό της όνομα."""
    try:
        from pdf_tsopy.i18n import get_language
        ui = get_language()
    except Exception:                                  # noqa: BLE001
        ui = "el"
    return LANG_NAMES[code] if ui == "el" else _NATIVE[code]


_STOP = {
    "en": "the and of to is in that for with are was this it as on be at by not have from or".split(),
    "de": "der die und das ist nicht mit ein eine für auf den dem zu von sich auch als wird sind im".split(),
    "fr": "le la les des et est une pour dans que qui pas sur au avec ce par plus sont du un".split(),
    "it": "il lo gli di che è per una con non sono del della nel alla dei anche come questo più si le".split(),
    "es": "el los las de que y es para una con no son del por se al como este más su lo en".split(),
}


def detect_lang(text, fallback="en"):
    """el / en / de / fr / it / es. Ελληνικά αν υπάρχει αρκετό ελληνικό κείμενο, ακόμη κι αν η σελίδα έχει πολλούς
    λατινικούς κωδικούς/ονόματα· αλλιώς συχνές λέξεις. Σελίδα χωρίς αρκετό κείμενο → `fallback`
    (η γλώσσα της προηγούμενης σελίδας)."""
    letters = [c for c in text if c.isalpha()]
    n_gr = sum(1 for c in letters if _GREEK.match(c))
    if n_gr >= 8 and n_gr / max(1, len(letters)) > 0.15:
        return "el"
    words = re.findall(r"[^\W\d_]+", text.lower())
    if not words:
        return fallback
    score = {k: sum(1 for w in words if w in set(v)) for k, v in _STOP.items()}
    best = max(score, key=score.get)
    return best if score[best] >= 2 else fallback


def prepare_for_speech(text, code):
    """Μικροκαθαρισμοί ώστε οι αριθμοί να διαβάζονται σωστά και χωρίς περιττές παύσεις."""
    t = text
    t = re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", t)              # 1.234.567 → 1234567
    t = re.sub(r"(?m)^(\d{1,3})[.)]\s+", r"\1 ", t)               # «1. Τίτλος» → «1 Τίτλος» (χωρίς παύση)
    if code == "el":
        t = re.sub(r"\s*€", " ευρώ", t)
        t = re.sub(r"\s*%", " τοις εκατό", t)
    return t


def split_chunks(text, limit=900):
    """Σπάει σε κομμάτια ≤ limit χαρακτήρων στα όρια προτάσεων."""
    parts = re.split(r"(?<=[.!?;·:])\s+|\n+", text)
    out, cur = [], ""
    for p in parts:
        p = p.strip()
        if not p:
            continue
        while len(p) > limit:
            cut = p.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            if cur:
                out.append(cur); cur = ""
            out.append(p[:cut].strip()); p = p[cut:].strip()
        if len(cur) + len(p) + 1 > limit and cur:
            out.append(cur); cur = p
        else:
            cur = (cur + " " + p).strip()
    if cur:
        out.append(cur)
    return out


def greek_ratio(text):
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for c in letters if _GREEK.match(c)) / len(letters)


def page_text(page):
    """Κείμενο σελίδας σε σειρά ανάγνωσης, καθαρισμένο για φωνή."""
    raw = page.get_text("text", sort=True) or ""
    raw = raw.replace("\r", " ").replace("\u00ad", "")
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", raw)]
    return "\n".join(p for p in paras if p)


class Speech:
    """Λεπτό περιτύλιγμα του SAPI.SpVoice. Αν δεν υπάρχει SAPI, available() επιστρέφει False."""
    SVS_ASYNC = 1
    SVS_PURGE = 2
    RUN_DONE = 1          # SpeechRunState: SRSEDone

    def __init__(self, backend=None):
        self._backend = backend
        self._v = None
        self.error = None

    def _voice(self):
        if self._v is None:
            if self._backend is not None:
                self._v = self._backend()
            else:
                import win32com.client
                self._v = win32com.client.Dispatch("SAPI.SpVoice")
        return self._v

    def available(self):
        try:
            self._voice()
            return True
        except Exception as e:                         # noqa: BLE001
            self.error = str(e)
            return False

    def voices(self):
        """[(index, περιγραφή, γλώσσα-hex)]"""
        v = self._voice()
        toks = v.GetVoices()
        out = []
        for i in range(toks.Count):
            t = toks.Item(i)
            try:
                lang = str(t.GetAttribute("Language"))
            except Exception:                          # noqa: BLE001
                lang = ""
            out.append((i, str(t.GetDescription()), lang))
        return out

    @staticmethod
    def lang_matches(lang_attr, code):
        """Το SAPI δίνει π.χ. '409;9' (hex LCID). Ταιριάζει με el/en/de/fr."""
        want = _LCID[code]
        for p in str(lang_attr).split(";"):
            p = p.strip().lower().lstrip("0")
            if p and p[-2:] == want:
                return True
        return False

    def voice_index_for_lang(self, code):
        for i, _name, lang in self.voices():
            if self.lang_matches(lang, code):
                return i
        return None

    def greek_voice_index(self):
        return self.voice_index_for_lang("el")

    def set_voice(self, index):
        v = self._voice()
        v.Voice = v.GetVoices().Item(int(index))

    def set_rate(self, rate):
        self._voice().Rate = max(-10, min(10, int(rate)))

    def speak(self, text):
        self._voice().Speak(text, self.SVS_ASYNC | self.SVS_PURGE)

    def is_done(self):
        try:
            return self._voice().Status.RunningState == self.RUN_DONE
        except Exception:                              # noqa: BLE001
            return True

    def is_playing(self):
        return True

    def pause(self):
        self._voice().Pause()

    def resume(self):
        self._voice().Resume()

    def stop(self):
        try:
            v = self._voice()
            v.Resume()
            v.Speak("", self.SVS_ASYNC | self.SVS_PURGE)
        except Exception:                              # noqa: BLE001
            pass


# ───────────────────────── Online φωνές (Microsoft Edge, μέσω edge-tts) ─────────────────────────
ONLINE_VOICES = [
    ("el-GR-AthinaNeural", "Ελληνικά — Αθηνά (γυναίκα)", "el"),
    ("el-GR-NestorasNeural", "Ελληνικά — Νέστορας (άνδρας)", "el"),
    ("en-US-AriaNeural", "English — Aria", "en"),
    ("en-GB-SoniaNeural", "English (UK) — Sonia", "en"),
    ("de-DE-KatjaNeural", "Deutsch — Katja", "de"),
    ("de-DE-ConradNeural", "Deutsch — Conrad", "de"),
    ("fr-FR-DeniseNeural", "Français — Denise", "fr"),
    ("fr-FR-HenriNeural", "Français — Henri", "fr"),
    ("it-IT-ElsaNeural", "Italiano — Elsa", "it"),
    ("it-IT-DiegoNeural", "Italiano — Diego", "it"),
    ("es-ES-ElviraNeural", "Español — Elvira", "es"),
    ("es-ES-AlvaroNeural", "Español — Álvaro", "es"),
]
DEFAULT_ONLINE = {"el": "el-GR-AthinaNeural", "en": "en-US-AriaNeural",
                  "de": "de-DE-KatjaNeural", "fr": "fr-FR-DeniseNeural",
                  "it": "it-IT-ElsaNeural", "es": "es-ES-ElviraNeural"}


class MciPlayer:
    """Αναπαραγωγή mp3 μέσω Windows MCI (winmm) — καμία επιπλέον βιβλιοθήκη."""

    def __init__(self):
        import ctypes
        self._mci = ctypes.windll.winmm.mciSendStringW
        self._ctypes = ctypes
        self._open = False

    def _cmd(self, c):
        buf = self._ctypes.create_unicode_buffer(256)
        err = self._mci(c, buf, 255, 0)
        return err, buf.value

    def play(self, path):
        self.close()
        kind = "waveaudio" if path.lower().endswith(".wav") else "mpegvideo"
        err, _ = self._cmd('open "%s" type %s alias tsp' % (path, kind))
        if err:
            raise RuntimeError("MCI open error %d" % err)
        self._open = True
        self._cmd("play tsp")

    def mode(self):
        if not self._open:
            return "stopped"
        return self._cmd("status tsp mode")[1] or "stopped"

    def pause(self):
        if self._open:
            self._cmd("pause tsp")

    def resume(self):
        if self._open:
            self._cmd("resume tsp")

    def close(self):
        if self._open:
            self._cmd("stop tsp")
            self._cmd("close tsp")
            self._open = False


def _edge_synth(text, voice, rate_pct, path):
    from pdf_tsopy import network
    if network.is_blocked():
        raise network.NetworkBlockedError("speech.platform.bing.com")
    import asyncio
    import edge_tts

    async def go():
        await edge_tts.Communicate(text, voice, rate="%+d%%" % rate_pct).save(path)
    asyncio.run(go())


class OnlineSpeech:
    """Ίδιο interface με το Speech. Συνθέτει κομμάτι-κομμάτι (προφόρτωση) και παίζει διαδοχικά.
    Όλες οι κλήσεις αναπαραγωγής γίνονται από το κύριο νήμα (μέσω is_done())."""
    MAX_AHEAD = 3
    SUFFIX = ".mp3"

    def __init__(self, synth=None, player=None):
        self._synth = synth or _edge_synth
        self._player_factory = player
        self._player = None
        self._voice = DEFAULT_ONLINE["el"]
        self._rate = 0
        self._gen = 0
        self._ready = []
        self._lock = None
        self._worker = None
        self._paused = False
        self._playing = None
        self.failed = False
        self.error = None
        import threading
        self._lock = threading.Lock()

    def available(self):
        if self._synth is not _edge_synth:
            return True
        from pdf_tsopy import network
        if network.is_blocked():
            from pdf_tsopy.messages import msg
            self.error = msg("Οι συνδέσεις στο Internet είναι μπλοκαρισμένες (Βοήθεια › Συνδέσεις Internet).")
            return False
        self.error = None
        try:
            import edge_tts  # noqa: F401
            return True
        except Exception as e:                         # noqa: BLE001
            self.error = str(e)
            return False

    def set_voice_name(self, name):
        self._voice = name

    def set_rate(self, rate):
        self._rate = max(-10, min(10, int(rate))) * 10

    def _pl(self):
        if self._player is None:
            self._player = self._player_factory() if self._player_factory else MciPlayer()
        return self._player

    def speak(self, text):
        self.stop()
        import threading
        self._gen += 1
        gen = self._gen
        self.failed = False
        self.error = None
        chunks = split_chunks(text, 500)
        if chunks and len(chunks[0]) > 260:          # μικρό πρώτο κομμάτι → ξεκινά γρηγορότερα
            chunks = split_chunks(chunks[0], 220) + chunks[1:]
        voice, rate = self._voice, self._rate
        t = threading.Thread(target=self._run, args=(gen, chunks, voice, rate), daemon=True)
        self._worker = t
        t.start()

    def _run(self, gen, chunks, voice, rate):
        import os, tempfile, time
        produced = 0
        bad_in_row = 0
        for c in chunks:
            while gen == self._gen and len(self._ready) >= self.MAX_AHEAD:
                time.sleep(0.05)
            if gen != self._gen:
                return
            if not re.search(r"\w", c):
                continue                               # μόνο σύμβολα (•, —, ···): δεν υπάρχει τι να ειπωθεί
            ok = False
            last_err = None
            # Αν η φωνή αποτύχει στο πρώτο κομμάτι (π.χ. σφάλμα 1006 της υπηρεσίας), δοκιμάζουμε
            # την άλλη φωνή της ίδιας γλώσσας πριν πέσουμε στη φωνή των Windows.
            cands = [voice]
            if produced == 0:
                lang = next((l for n, _d, l in ONLINE_VOICES if n == voice), None)
                cands += [n for n, _d, l in ONLINE_VOICES if l == lang and n != voice]
            for cand in cands:
                for attempt in range(3):               # 1 κανονική + 2 επαναλήψεις (δίκτυο/Edge)
                    if gen != self._gen:
                        return
                    fd, path = tempfile.mkstemp(suffix=self.SUFFIX, prefix="tsopy_")
                    os.close(fd)
                    try:
                        self._synth(c, cand, rate, path)
                        ok = True
                        break
                    except Exception as e:             # noqa: BLE001
                        last_err = "%s: %s" % (type(e).__name__, e)
                        self._rm(path)
                        time.sleep(0.4 * (attempt + 1))
                if ok:
                    voice = cand                       # οι επόμενες προτάσεις με τη φωνή που δούλεψε
                    break
            if not ok:
                bad_in_row += 1
                if produced == 0 or bad_in_row >= 3:   # τίποτα δεν δουλεύει: αφήνουμε τον έλεγχο να πάει σε offline
                    if gen == self._gen:
                        self.error = last_err
                        self.failed = True
                    return
                continue                               # μεμονωμένο κομμάτι που απέτυχε: το προσπερνάμε και συνεχίζουμε
            bad_in_row = 0
            produced += 1
            with self._lock:
                if gen != self._gen:
                    self._rm(path)
                    return
                self._ready.append(path)

    @staticmethod
    def _rm(path):
        import os
        try:
            os.remove(path)
        except OSError:
            pass

    def is_done(self):
        if self._paused:
            return False
        if self._playing:
            if self._pl().mode() == "playing":
                return False
            self._pl().close()
            self._rm(self._playing)
            self._playing = None
        with self._lock:
            nxt = self._ready.pop(0) if self._ready else None
        if nxt:
            try:
                self._pl().play(nxt)
                self._playing = nxt
            except Exception as e:                     # noqa: BLE001
                self.error = str(e)
                self.failed = True
                self._rm(nxt)
                return True
            return False
        if self.failed:
            return True
        return not (self._worker and self._worker.is_alive())

    def is_playing(self):
        return self._playing is not None

    def pause(self):
        if self._playing:
            self._pl().pause()
        self._paused = True

    def resume(self):
        self._paused = False
        if self._playing:
            self._pl().resume()

    def stop(self):
        self._gen += 1
        self._paused = False
        try:
            if self._player is not None:
                self._player.close()
        except Exception:                              # noqa: BLE001
            pass
        if self._playing:
            self._rm(self._playing)
            self._playing = None
        with self._lock:
            left, self._ready = self._ready, []
        for p in left:
            self._rm(p)


# ───────────────────── Offline φωνές «νέου συστήματος» Windows (OneCore) μέσω WinRT ─────────────────────
# Εδώ βρίσκονται π.χ. η ελληνική «Microsoft Stefanos». Χρειάζεται:  pip install winsdk
_OC_CACHE = None


def onecore_voices():
    """[(όνομα, γλώσσα π.χ. 'el-GR')] — κενή λίστα αν δεν υπάρχει winsdk."""
    global _OC_CACHE
    if _OC_CACHE is None:
        try:
            from winsdk.windows.media.speechsynthesis import SpeechSynthesizer
            _OC_CACHE = [(str(v.display_name), str(v.language)) for v in SpeechSynthesizer.all_voices]
        except Exception:                              # noqa: BLE001
            _OC_CACHE = []
    return _OC_CACHE


def onecore_has_voice(code):
    return any(lang.lower().split("-")[0] == code for _n, lang in onecore_voices())


def _onecore_synth(text, voice, rate_pct, path):
    import asyncio
    from winsdk.windows.media.speechsynthesis import SpeechSynthesizer
    from winsdk.windows.storage.streams import DataReader

    def pick():
        for v in SpeechSynthesizer.all_voices:
            if str(v.display_name) == voice:
                return v
        for v in SpeechSynthesizer.all_voices:
            if str(v.language).lower().split("-")[0] == voice:
                return v
        return None

    async def go():
        syn = SpeechSynthesizer()
        v = pick()
        if v is not None:
            syn.voice = v
        try:
            syn.options.speaking_rate = max(0.5, min(3.0, 1.0 + rate_pct / 100.0))
        except Exception:                              # noqa: BLE001
            pass
        stream = await syn.synthesize_text_to_stream_async(text)
        size = int(stream.size)
        reader = DataReader(stream.get_input_stream_at(0))
        await reader.load_async(size)
        data = bytearray(size)
        reader.read_bytes(data)
        with open(path, "wb") as f:
            f.write(bytes(data))
    asyncio.run(go())


class OneCoreSpeech(OnlineSpeech):
    """Ίδια λογική με το OnlineSpeech (σύνθεση σε αρχεία wav + αναπαραγωγή), αλλά offline."""
    SUFFIX = ".wav"

    def __init__(self, synth=None, player=None):
        super().__init__(synth=synth or _onecore_synth, player=player)
        self._voice = "el"

    def available(self):
        if self._synth is not _onecore_synth:
            return True
        return bool(onecore_voices())
