# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, os, sys, types
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])
ROOT = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


@pytest.fixture
def P(monkeypatch, tmp_path):
    pkg = types.ModuleType("pdf_tsopy")
    net = types.ModuleType("pdf_tsopy.network"); net.NetworkBlockedError = RuntimeError
    net.urlopen = lambda r, t: (_ for _ in ()).throw(RuntimeError("no net"))
    i18 = types.ModuleType("pdf_tsopy.i18n"); i18.lang = "el"; i18.get_language = lambda: i18.lang
    for k, m in (("pdf_tsopy", pkg), ("pdf_tsopy.network", net), ("pdf_tsopy.i18n", i18)):
        monkeypatch.setitem(sys.modules, k, m)
    pkg.network = net; pkg.i18n = i18
    def load(name, path):
        sp = importlib.util.spec_from_file_location(f"pdf_tsopy.{name}", ROOT / path)
        m = importlib.util.module_from_spec(sp); sys.modules[f"pdf_tsopy.{name}"] = m
        sp.loader.exec_module(m); return m
    load("messages", "messages.py")
    st = load("ai_settings", "ai_settings.py"); pkg.ai_settings = st
    # Ποτέ τα πραγματικά QSettings του χρήστη: μόνο αρχείο ini μέσα στον προσωρινό φάκελο.
    st._s = lambda: QSettings(str(tmp_path / "ai_test.ini"), QSettings.Format.IniFormat)
    cl = load("ai_client", "ai_client.py"); pkg.ai_client = cl
    ui = load("ui_ai_panel", "ui/ai_panel.py")
    return types.SimpleNamespace(st=st, ui=ui, i18=i18)


def test_texts_all_langs(P):
    keys = set(P.ui._T["el"])
    for lg in ("en", "fr", "de", "it", "es"):
        assert set(P.ui._T[lg]) == keys
    P.i18.lang = "de"; assert P.ui.tx("save") == "Speichern"


def test_dialog_local_default_and_save(P):
    d = P.ui.AISetupDialog()
    assert d.r_local.isChecked() and d.url.text().startswith("http://localhost")
    d.model.setEditText("llama3"); d._save()
    assert P.st.is_enabled() and P.st.load().model == "llama3" and P.st.load().provider == "local"


def test_dialog_cloud_requires_consent(P):
    d = P.ui.AISetupDialog(); d.r_cloud.setChecked(True)
    d.preset.setCurrentIndex(0); d.key.setText("K"); d._save()
    assert not P.st.is_enabled()                 # χωρίς συναίνεση δεν αποθηκεύεται
    d.consent.setChecked(True); d._save()
    c = P.st.load(); assert P.st.is_enabled() and c.api_key == "K" and c.consent and c.provider == "cloud"


def test_panel_not_enabled_without_config_and_nodoc(P, monkeypatch):
    p = P.ui.AIPanel(lambda: None)
    monkeypatch.setattr(P.ui.AISetupDialog, "exec", lambda self: 0)
    assert p.ensure_configured() is False
    P.st.save(P.st.AIConfig("local", "openai", "http://localhost:1/v1", "m")); P.st.set_enabled(True)
    assert p.ensure_configured() is True and p._pages() is None


def test_list_models_fills_combo_and_consent_style(P, monkeypatch):
    monkeypatch.setattr(P.ui.ai_client, "list_models", lambda cfg, raise_errors=False: ["a", "b"])
    d = P.ui.AISetupDialog()                      # τοπικό, χωρίς μοντέλο → γεμίζει μόνη της
    assert [d.model.itemText(i) for i in range(d.model.count())] == ["a", "b"]
    assert d.model.currentText() == "a" and "2" in d.status.text()
    assert d.consent.objectName() == "aiConsent" and "bold" in P.ui._STYLE
    monkeypatch.setattr(P.ui.ai_client, "list_models", lambda cfg, raise_errors=False: [])
    d._list_models(); assert "✖" in d.status.text()
