# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Προαιρετική λειτουργία AI: παράθυρο ρύθμισης και πάνελ «Ρώτα το PDF» / «Περίληψη».

Κλειστή από προεπιλογή. Το κείμενο του εγγράφου φεύγει από τον υπολογιστή μόνο αν ο
χρήστης διάλεξε cloud υπηρεσία, συναίνεσε ρητά και πάτησε «Ρώτα» ή «Περίληψη».
"""
from __future__ import annotations

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFormLayout,
                             QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
                             QPushButton, QRadioButton, QTextEdit, QVBoxLayout, QWidget)

from pdf_tsopy import ai_client, ai_settings
from pdf_tsopy.ai_settings import (PRESETS, PROVIDER_CLOUD, PROVIDER_LOCAL, STYLE_ANTHROPIC,
                                   AIConfig)
from pdf_tsopy.i18n import get_language

_T = {
    "el": {
        "models_found": "Μοντέλα που βρέθηκαν: {n}. Διάλεξε από τη λίστα.",
        "models_none": "Ο διακομιστής απάντησε, αλλά δεν έχει μοντέλα. Στο Ollama κατέβασε ένα (π.χ. ollama pull llama3.2).",
        "title": "AI (πειραματικό)", "setup": "Ρύθμιση AI",
        "intro": "Η λειτουργία AI είναι προαιρετική και κλειστή από προεπιλογή. Διάλεξε πώς θα δουλεύει:",
        "local": "Τοπικά στον υπολογιστή μου (Ollama, LM Studio) — χωρίς internet, το κείμενο δεν φεύγει",
        "cloud": "Μέσω υπηρεσίας cloud με δικό μου κλειδί API (OpenAI, Claude ή άλλη)",
        "service": "Υπηρεσία", "url": "Διεύθυνση", "model": "Μοντέλο", "key": "Κλειδί API",
        "key_hint": "Το κλειδί αποθηκεύεται μόνο σε αυτόν τον υπολογιστή, ποτέ μέσα στο PDF. Η χρήση χρεώνεται από τον πάροχο στον λογαριασμό σου, όχι από το PDF-Tsopy.",
        "warn": "Προσοχή: με cloud, το κείμενο των σελίδων που ρωτάς στέλνεται στον πάροχο που διάλεξες "
                "και ισχύουν οι όροι και η τιμολόγησή του.",
        "consent": "Κατανοώ ότι το κείμενο του εγγράφου θα σταλεί στην υπηρεσία cloud και ότι η χρήση ΧΡΕΩΝΕΤΑΙ στον δικό μου λογαριασμό από τον πάροχο.",
        "test": "Δοκιμή σύνδεσης", "models": "Λίστα μοντέλων", "save": "Αποθήκευση", "cancel": "Άκυρο",
        "reset": "Διαγραφή ρυθμίσεων", "ok": "Η σύνδεση λειτουργεί.", "err": "Σφάλμα",
        "need_consent": "Για cloud χρειάζεται να επιβεβαιώσεις τη συναίνεση.",
        "ask_ph": "Γράψε μια ερώτηση για το PDF…", "ask": "Ρώτα", "sum": "Περίληψη",
        "copy": "Αντιγραφή", "settings": "Ρυθμίσεις…", "close": "Κλείσιμο",
        "nodoc": "Άνοιξε πρώτα ένα PDF.", "working": "Η AI επεξεργάζεται…",
        "where_local": "Τοπικά", "where_cloud": "Cloud",
        "q": "Ερώτηση", "a": "Απάντηση", "check": "Έλεγξε τις απαντήσεις: η AI μπορεί να κάνει λάθη.",
        "menu": "Ρυθμίσεις AI…",
    },
    "en": {
        "models_found": "Models found: {n}. Pick one from the list.",
        "models_none": "The server answered but has no models. In Ollama, download one (e.g. ollama pull llama3.2).",
        "title": "AI (experimental)", "setup": "AI setup",
        "intro": "The AI feature is optional and off by default. Choose how it works:",
        "local": "Locally on my computer (Ollama, LM Studio) — no internet, text stays here",
        "cloud": "Via a cloud service with my own API key (OpenAI, Claude or other)",
        "service": "Service", "url": "Address", "model": "Model", "key": "API key",
        "key_hint": "The key is stored only on this computer, never inside the PDF. Usage is billed to your account by the provider, not by PDF-Tsopy.",
        "warn": "Note: with cloud, the text of the pages you ask about is sent to the provider you chose; "
                "their terms and pricing apply.",
        "consent": "I understand the document text will be sent to the cloud service and that usage is BILLED to my own account by the provider.",
        "test": "Test connection", "models": "List models", "save": "Save", "cancel": "Cancel",
        "reset": "Delete settings", "ok": "Connection works.", "err": "Error",
        "need_consent": "For cloud you must confirm your consent.",
        "ask_ph": "Ask a question about the PDF…", "ask": "Ask", "sum": "Summary",
        "copy": "Copy", "settings": "Settings…", "close": "Close",
        "nodoc": "Open a PDF first.", "working": "The AI is working…",
        "where_local": "Local", "where_cloud": "Cloud",
        "q": "Question", "a": "Answer", "check": "Check the answers: AI can make mistakes.",
        "menu": "AI settings…",
    },
    "fr": {
        "models_found": "Modèles trouvés : {n}. Choisissez-en un dans la liste.",
        "models_none": "Le serveur répond mais n'a aucun modèle. Dans Ollama, téléchargez-en un (ex. ollama pull llama3.2).",
        "title": "IA (expérimental)", "setup": "Configuration de l'IA",
        "intro": "La fonction IA est facultative et désactivée par défaut. Choisissez son fonctionnement :",
        "local": "En local sur mon ordinateur (Ollama, LM Studio) — sans internet, le texte reste ici",
        "cloud": "Via un service cloud avec ma propre clé API (OpenAI, Claude ou autre)",
        "service": "Service", "url": "Adresse", "model": "Modèle", "key": "Clé API",
        "key_hint": "La clé est stockée uniquement sur cet ordinateur, jamais dans le PDF. L'utilisation est facturée sur votre compte par le fournisseur, pas par PDF-Tsopy.",
        "warn": "Attention : avec le cloud, le texte des pages interrogées est envoyé au fournisseur choisi ; "
                "ses conditions et tarifs s'appliquent.",
        "consent": "Je comprends que le texte du document sera envoyé au service cloud et que l'utilisation est FACTURÉE sur mon propre compte par le fournisseur.",
        "test": "Tester la connexion", "models": "Liste des modèles", "save": "Enregistrer", "cancel": "Annuler",
        "reset": "Supprimer les réglages", "ok": "La connexion fonctionne.", "err": "Erreur",
        "need_consent": "Pour le cloud, confirmez votre consentement.",
        "ask_ph": "Posez une question sur le PDF…", "ask": "Demander", "sum": "Résumé",
        "copy": "Copier", "settings": "Réglages…", "close": "Fermer",
        "nodoc": "Ouvrez d'abord un PDF.", "working": "L'IA travaille…",
        "where_local": "Local", "where_cloud": "Cloud",
        "q": "Question", "a": "Réponse", "check": "Vérifiez les réponses : l'IA peut se tromper.",
        "menu": "Réglages IA…",
    },
    "de": {
        "models_found": "Gefundene Modelle: {n}. Wählen Sie eines aus der Liste.",
        "models_none": "Der Server antwortet, hat aber keine Modelle. Laden Sie in Ollama eines herunter (z. B. ollama pull llama3.2).",
        "title": "KI (experimentell)", "setup": "KI einrichten",
        "intro": "Die KI-Funktion ist optional und standardmäßig aus. Wählen Sie, wie sie arbeitet:",
        "local": "Lokal auf meinem Computer (Ollama, LM Studio) — ohne Internet, der Text bleibt hier",
        "cloud": "Über einen Cloud-Dienst mit eigenem API-Schlüssel (OpenAI, Claude oder andere)",
        "service": "Dienst", "url": "Adresse", "model": "Modell", "key": "API-Schlüssel",
        "key_hint": "Der Schlüssel wird nur auf diesem Computer gespeichert, nie im PDF. Die Nutzung wird Ihrem Konto vom Anbieter berechnet, nicht von PDF-Tsopy.",
        "warn": "Hinweis: Bei Cloud wird der Text der abgefragten Seiten an den gewählten Anbieter gesendet; "
                "dessen Bedingungen und Preise gelten.",
        "consent": "Ich verstehe, dass der Dokumenttext an den Cloud-Dienst gesendet wird und die Nutzung meinem eigenen Konto vom Anbieter BERECHNET wird.",
        "test": "Verbindung testen", "models": "Modelle auflisten", "save": "Speichern", "cancel": "Abbrechen",
        "reset": "Einstellungen löschen", "ok": "Verbindung funktioniert.", "err": "Fehler",
        "need_consent": "Für Cloud müssen Sie Ihre Zustimmung bestätigen.",
        "ask_ph": "Frage zum PDF stellen…", "ask": "Fragen", "sum": "Zusammenfassung",
        "copy": "Kopieren", "settings": "Einstellungen…", "close": "Schließen",
        "nodoc": "Öffnen Sie zuerst ein PDF.", "working": "Die KI arbeitet…",
        "where_local": "Lokal", "where_cloud": "Cloud",
        "q": "Frage", "a": "Antwort", "check": "Antworten prüfen: KI kann Fehler machen.",
        "menu": "KI-Einstellungen…",
    },
    "it": {
        'models_found': "Modelli trovati: {n}. Scegline uno dall’elenco.",
        'models_none': "Il server ha risposto ma non ha modelli. In Ollama, scaricane uno (ad es. ollama pull llama3.2).",
        'title': "IA (sperimentale)",
        'setup': "Configurazione IA",
        'intro': "La funzione IA è facoltativa e disattivata per impostazione predefinita. Scegli come usarla:",
        'local': "In locale sul mio computer (Ollama, LM Studio) — senza Internet, il testo resta qui",
        'cloud': "Tramite un servizio cloud con la mia chiave API (OpenAI, Claude o altro)",
        'service': "Servizio",
        'url': "Indirizzo",
        'model': "Modello",
        'key': "Chiave API",
        'key_hint': "La chiave è salvata solo su questo computer, mai dentro il PDF. L’uso viene addebitato sul tuo account dal fornitore, non da PDF-Tsopy.",
        'warn': "Nota: con il cloud, il testo delle pagine su cui fai domande viene inviato al fornitore che hai scelto; valgono le sue condizioni e i suoi prezzi.",
        'consent': "Ho capito che il testo del documento sarà inviato al servizio cloud e che l’uso viene ADDEBITATO sul mio account dal fornitore.",
        'test': "Prova la connessione",
        'models': "Elenco modelli",
        'save': "Salva",
        'cancel': "Annulla",
        'reset': "Elimina impostazioni",
        'ok': "La connessione funziona.",
        'err': "Errore",
        'need_consent': "Per il cloud devi confermare il consenso.",
        'ask_ph': "Fai una domanda sul PDF…",
        'ask': "Chiedi",
        'sum': "Riassunto",
        'copy': "Copia",
        'settings': "Impostazioni…",
        'close': "Chiudi",
        'nodoc': "Apri prima un PDF.",
        'working': "L’IA sta lavorando…",
        'where_local': "Locale",
        'where_cloud': "Cloud",
        'q': "Domanda",
        'a': "Risposta",
        'check': "Controlla le risposte: l’IA può sbagliare.",
        'menu': "Impostazioni IA…",
    },
    "es": {
        'models_found': "Modelos encontrados: {n}. Elige uno de la lista.",
        'models_none': "El servidor ha respondido, pero no tiene modelos. En Ollama, descarga uno (p. ej. ollama pull llama3.2).",
        'title': "IA (experimental)",
        'setup': "Configuración de la IA",
        'intro': "La función de IA es opcional y está desactivada de forma predeterminada. Elige cómo usarla:",
        'local': "En mi propio ordenador (Ollama, LM Studio) — sin Internet, el texto se queda aquí",
        'cloud': "Con un servicio en la nube y mi propia clave API (OpenAI, Claude u otro)",
        'service': "Servicio",
        'url': "Dirección",
        'model': "Modelo",
        'key': "Clave API",
        'key_hint': "La clave se guarda solo en este ordenador, nunca dentro del PDF. El proveedor cobra el uso a tu cuenta, no PDF-Tsopy.",
        'warn': "Nota: con la nube, el texto de las páginas sobre las que preguntas se envía al proveedor que has elegido; se aplican sus condiciones y precios.",
        'consent': "Entiendo que el texto del documento se enviará al servicio en la nube y que el proveedor COBRA el uso a mi propia cuenta.",
        'test': "Probar conexión",
        'models': "Ver modelos",
        'save': "Guardar",
        'cancel': "Cancelar",
        'reset': "Eliminar ajustes",
        'ok': "La conexión funciona.",
        'err': "Error",
        'need_consent': "Para la nube debes confirmar tu consentimiento.",
        'ask_ph': "Haz una pregunta sobre el PDF…",
        'ask': "Preguntar",
        'sum': "Resumen",
        'copy': "Copiar",
        'settings': "Ajustes…",
        'close': "Cerrar",
        'nodoc': "Abre primero un PDF.",
        'working': "La IA está trabajando…",
        'where_local': "Local",
        'where_cloud': "Nube",
        'q': "Pregunta",
        'a': "Respuesta",
        'check': "Revisa las respuestas: la IA puede equivocarse.",
        'menu': "Ajustes de IA…",
    },
}


def tx(key: str) -> str:
    return _T.get(get_language(), _T["en"]).get(key, _T["en"].get(key, key))


_STYLE = """
QDialog, QWidget#aiPanel { background: #2D2D2D; }
QLabel, QRadioButton, QCheckBox { color: #F0F0F0; background: transparent; }
QLineEdit, QComboBox, QPlainTextEdit, QTextEdit { background: #1F2733; color: #F0F0F0;
    border: 1px solid #3A3A3A; border-radius: 4px; padding: 4px; }
QPushButton { background: #3A3A3A; color: #F0F0F0; border: none; border-radius: 4px; padding: 6px 14px; }
QPushButton:hover { background: #4A4A4A; }
QPushButton:disabled { color: #777777; }
QRadioButton#aiCloudRadio { color: #4ADE80; font-weight: bold; }
QRadioButton::indicator { width: 16px; height: 16px; border: 2px solid #EF4444; border-radius: 10px; background: #1F2733; }
QRadioButton::indicator:checked { background: qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5,
    stop:0 #EF4444, stop:0.55 #EF4444, stop:0.6 #1F2733, stop:1 #1F2733); }
QLabel#aiConsentText { color: #FFD166; font-weight: bold; font-size: 13px; }
QCheckBox#aiConsent::indicator { width: 20px; height: 20px; border: 2px solid #FFD166;
    border-radius: 4px; background: #1F2733; }
QCheckBox#aiConsent::indicator:checked { background: #2DD4BF; border-color: #2DD4BF; }
"""


class AISetupDialog(QDialog):
    """Πρώτη ρύθμιση: τοπικά ή cloud."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(_STYLE)
        self.setWindowTitle(tx("setup"))
        self.setMinimumWidth(820)   # χωρούν και τα πέντε κουμπιά σε όλες τις γλώσσες
        cfg = ai_settings.load()
        lay = QVBoxLayout(self)
        intro = QLabel(tx("intro")); intro.setWordWrap(True); lay.addWidget(intro)
        self.r_local = QRadioButton(tx("local")); self.r_cloud = QRadioButton(tx("cloud")); self.r_cloud.setObjectName("aiCloudRadio")
        lay.addWidget(self.r_local); lay.addWidget(self.r_cloud)
        form = QFormLayout()
        self.preset = QComboBox()
        self.url = QLineEdit(); self.model = QComboBox(); self.model.setEditable(True)
        self.key = QLineEdit(); self.key.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow(tx("service"), self.preset); form.addRow(tx("url"), self.url)
        form.addRow(tx("model"), self.model); form.addRow(tx("key"), self.key)
        self._form = form
        lay.addLayout(form)
        self.key_hint = QLabel(tx("key_hint")); self.key_hint.setWordWrap(True); lay.addWidget(self.key_hint)
        self.warn = QLabel(tx("warn")); self.warn.setWordWrap(True)
        self.warn.setStyleSheet("color:#E8B84A;"); lay.addWidget(self.warn)
        self.consent = QCheckBox(); self.consent.setObjectName("aiConsent")
        self.consent_text = QLabel(tx("consent")); self.consent_text.setObjectName("aiConsentText")
        self.consent_text.setWordWrap(True)
        self.consent_text.mousePressEvent = lambda e: self.consent.toggle()   # κλικ στο κείμενο = τσεκ
        self.consent_row = QWidget(); cr = QHBoxLayout(self.consent_row); cr.setContentsMargins(0, 0, 0, 0)
        cr.addWidget(self.consent, 0, Qt.AlignmentFlag.AlignTop); cr.addWidget(self.consent_text, 1)
        lay.addWidget(self.consent_row)
        self.status = QLabel(""); self.status.setWordWrap(True); lay.addWidget(self.status)
        row = QHBoxLayout()
        self.b_test = QPushButton(tx("test")); self.b_models = QPushButton(tx("models"))
        self.b_reset = QPushButton(tx("reset"))
        self.b_save = QPushButton(tx("save")); self.b_cancel = QPushButton(tx("cancel"))
        for b in (self.b_test, self.b_models, self.b_reset):
            row.addWidget(b)
        row.addStretch(); row.addWidget(self.b_save); row.addWidget(self.b_cancel)
        lay.addLayout(row)

        self.r_local.toggled.connect(self._fill_presets)
        self.preset.currentIndexChanged.connect(self._on_preset)
        self.b_test.clicked.connect(self._test); self.b_models.clicked.connect(lambda: self._list_models())
        self.b_reset.clicked.connect(self._reset)
        self.b_save.clicked.connect(self._save); self.b_cancel.clicked.connect(self.reject)
        self._preset_ids: list = []
        (self.r_cloud if cfg.provider == PROVIDER_CLOUD else self.r_local).setChecked(True)
        self._fill_presets()
        if cfg.base_url:
            self.url.setText(cfg.base_url)
            self.model.setEditText(cfg.model)
            self._select_preset_for(cfg)
        self.key.setText(cfg.api_key); self.consent.setChecked(cfg.consent)
        self._sync_visibility()
        if self._provider() == PROVIDER_LOCAL and not self.model.currentText():
            self._list_models(silent=True)      # αν τρέχει ήδη το Ollama, γεμίζει μόνη της η λίστα

    def _provider(self) -> str:
        return PROVIDER_CLOUD if self.r_cloud.isChecked() else PROVIDER_LOCAL

    def _fill_presets(self) -> None:
        prov = self._provider()
        self.preset.blockSignals(True); self.preset.clear(); self._preset_ids = []
        for pid, label, p, _st, _url, _m in PRESETS:
            if p == prov:
                self.preset.addItem(label); self._preset_ids.append(pid)
        self.preset.blockSignals(False)
        self._on_preset(0)
        self._sync_visibility()

    def _preset(self):
        i = self.preset.currentIndex()
        if 0 <= i < len(self._preset_ids):
            return next(p for p in PRESETS if p[0] == self._preset_ids[i])
        return None

    def _select_preset_for(self, cfg: AIConfig) -> None:
        for i, pid in enumerate(self._preset_ids):
            p = next(x for x in PRESETS if x[0] == pid)
            if p[3] == cfg.style and p[4] == cfg.base_url:
                self.preset.blockSignals(True); self.preset.setCurrentIndex(i); self.preset.blockSignals(False)
                return

    def _on_preset(self, _i) -> None:
        p = self._preset()
        if p:
            self.url.setText(p[4]); self.model.setEditText(p[5])

    def _sync_visibility(self) -> None:
        cloud = self._provider() == PROVIDER_CLOUD
        for w in (self.key_hint, self.warn, self.consent_row):
            w.setVisible(cloud)
        self._form.setRowVisible(self.key, cloud)

    def config(self) -> AIConfig:
        p = self._preset()
        return AIConfig(provider=self._provider(), style=p[3] if p else "openai",
                        base_url=self.url.text().strip(), model=self.model.currentText().strip(),
                        api_key=self.key.text().strip() if self._provider() == PROVIDER_CLOUD else "",
                        consent=self.consent.isChecked() and self._provider() == PROVIDER_CLOUD)

    def _run(self, fn):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            return fn()
        finally:
            QApplication.restoreOverrideCursor()

    def _test(self) -> None:
        cfg = self.config()
        if cfg.provider == PROVIDER_CLOUD and not cfg.consent:
            self.status.setText(tx("need_consent")); return
        try:
            self._run(lambda: ai_client.test_connection(cfg))
            self.status.setText("✔ " + tx("ok"))
        except ai_client.AIError as exc:
            self.status.setText(f"✖ {tx('err')}: {exc}")

    def _list_models(self, silent: bool = False) -> None:
        cfg = self.config()
        if cfg.provider == PROVIDER_CLOUD and not cfg.consent:
            self.status.setText(tx("need_consent")); return
        try:
            names = self._run(lambda: ai_client.list_models(cfg, raise_errors=True))
        except ai_client.AIError as exc:
            if not silent:
                self.status.setText(f"✖ {tx('err')}: {exc}")
            return
        cur = self.model.currentText()
        self.model.clear(); self.model.addItems(names)
        if names:
            self.model.setEditText(cur if cur in names else names[0])
            self.status.setText("✔ " + tx("models_found").format(n=len(names)))
            if not silent:
                self.model.showPopup()
        elif not silent:
            self.status.setText("✖ " + tx("models_none"))

    def _reset(self) -> None:
        ai_settings.clear(); self.key.clear(); self.consent.setChecked(False)
        self.status.setText("")
        self.done(2)          # 2 = διαγράφηκαν

    def _save(self) -> None:
        cfg = self.config()
        if cfg.provider == PROVIDER_CLOUD and not cfg.consent:
            self.status.setText(tx("need_consent")); return
        try:
            ai_client.validate_config(cfg)
        except ai_client.AIError as exc:
            self.status.setText(f"✖ {exc}"); return
        ai_settings.save(cfg)
        ai_settings.set_enabled(True)
        self.accept()


class _Worker(QThread):
    done = pyqtSignal(str, str)       # (κείμενο, σφάλμα)
    step = pyqtSignal(int, int)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self) -> None:
        try:
            self.done.emit(self._fn(lambda i, n: self.step.emit(i, n)), "")
        except ai_client.AIError as exc:
            self.done.emit("", str(exc))
        except Exception as exc:  # noqa: BLE001
            self.done.emit("", f"{type(exc).__name__}: {exc}")


class AIPanel(QWidget):
    """Πάνελ δίπλα στο PDF: «Ρώτα το PDF» και «Περίληψη»."""

    closed = pyqtSignal()

    def __init__(self, get_doc, parent=None):
        super().__init__(parent)
        self.setObjectName("aiPanel"); self.setStyleSheet(_STYLE)
        self.setMinimumWidth(280)
        self._get_doc = get_doc
        self._worker = None
        self._history: list = []
        self._pages_cache: tuple = (None, None)
        lay = QVBoxLayout(self); lay.setContentsMargins(8, 8, 8, 8)
        head = QHBoxLayout()
        self.title = QLabel(f"<b>{tx('title')}</b>"); self.where = QLabel("")
        self.b_settings = QPushButton("⚙"); self.b_settings.setFixedWidth(34)
        self.b_close = QPushButton("✕"); self.b_close.setFixedWidth(34)
        head.addWidget(self.title); head.addWidget(self.where); head.addStretch()
        head.addWidget(self.b_settings); head.addWidget(self.b_close)
        lay.addLayout(head)
        self.out = QTextEdit(); self.out.setReadOnly(True); lay.addWidget(self.out, 1)
        self.note = QLabel(tx("check")); self.note.setWordWrap(True)
        self.note.setStyleSheet("color:#999;font-size:11px;"); lay.addWidget(self.note)
        self.q = QPlainTextEdit(); self.q.setPlaceholderText(tx("ask_ph")); self.q.setFixedHeight(64)
        lay.addWidget(self.q)
        row = QHBoxLayout()
        self.b_ask = QPushButton(tx("ask")); self.b_sum = QPushButton(tx("sum")); self.b_copy = QPushButton(tx("copy"))
        row.addWidget(self.b_ask); row.addWidget(self.b_sum); row.addStretch(); row.addWidget(self.b_copy)
        lay.addLayout(row)
        self.b_ask.clicked.connect(self.on_ask); self.b_sum.clicked.connect(self.on_summary)
        self.b_copy.clicked.connect(lambda: QApplication.clipboard().setText(self.out.toPlainText()))
        self.b_settings.clicked.connect(self.open_settings); self.b_close.clicked.connect(self._close)
        self.refresh_header()

    # ── κατάσταση ──
    def refresh_header(self) -> None:
        cfg = ai_settings.load()
        self.where.setText("· " + (tx("where_cloud") if cfg.provider == PROVIDER_CLOUD else tx("where_local")))

    def _close(self) -> None:
        self.hide(); self.closed.emit()

    def open_settings(self) -> bool:
        ok = AISetupDialog(self).exec() == QDialog.DialogCode.Accepted
        self.refresh_header()
        return ok

    def ensure_configured(self) -> bool:
        if ai_settings.is_enabled() and ai_settings.load().configured:
            return True
        return self.open_settings()

    def _busy(self, on: bool) -> None:
        for b in (self.b_ask, self.b_sum):
            b.setEnabled(not on)
        if on:
            self.out.append(f"<i>{tx('working')}</i>")

    def _pages(self):
        doc = self._get_doc()
        if doc is None or not doc.is_open:
            return None
        key = (id(doc.fitz_doc), len(doc.fitz_doc))
        if self._pages_cache[0] != key:
            self._pages_cache = (key, ai_client.page_texts(doc.fitz_doc))
        return self._pages_cache[1]

    def _start(self, fn, on_ok) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        self._busy(True)
        w = _Worker(fn, self); self._worker = w

        def finish(text, err):
            self._busy(False)
            if err:
                self.out.append(f"<span style='color:#E57373'>✖ {err}</span>")
            else:
                on_ok(text)
        w.done.connect(finish); w.start()

    # ── ενέργειες ──
    def on_ask(self) -> None:
        question = self.q.toPlainText().strip()
        if not question or not self.ensure_configured():
            return
        pages = self._pages()
        if pages is None:
            QMessageBox.information(self, tx("title"), tx("nodoc")); return
        cfg, lang, hist = ai_settings.load(), get_language(), list(self._history)

        def done(text):
            self._history.append((question, text))
            self.out.append(f"<b>{tx('q')}:</b> {_esc(question)}<br><b>{tx('a')}:</b><br>{_esc(text)}<hr>")
            self.q.clear()
        self._start(lambda cb: ai_client.ask(cfg, pages, question, lang, hist), done)

    def on_summary(self) -> None:
        if not self.ensure_configured():
            return
        pages = self._pages()
        if pages is None:
            QMessageBox.information(self, tx("title"), tx("nodoc")); return
        cfg, lang = ai_settings.load(), get_language()

        def done(text):
            self.out.append(f"<b>{tx('sum')}:</b><br>{_esc(text)}<hr>")
        self._start(lambda cb: ai_client.summarize(cfg, pages, lang, cb), done)

    def reset_document(self) -> None:
        """Καλείται όταν αλλάζει το έγγραφο: καθαρίζει ιστορικό και cache."""
        self._history.clear(); self._pages_cache = (None, None)


def _esc(s: str) -> str:
    import html
    return html.escape(s).replace("\n", "<br>")
