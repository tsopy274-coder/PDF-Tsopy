# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util, io, json, os, sys, types, urllib.error
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QSettings

ROOT = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


class _Blocked(Exception):
    pass


@pytest.fixture
def M(monkeypatch, tmp_path):
    net = types.ModuleType("pdf_tsopy.network"); net.NetworkBlockedError = _Blocked
    net.calls = []
    net.urlopen = lambda req, timeout: net.handler(req)
    pkg = types.ModuleType("pdf_tsopy"); pkg.network = net
    monkeypatch.setitem(sys.modules, "pdf_tsopy", pkg)
    monkeypatch.setitem(sys.modules, "pdf_tsopy.network", net)
    def load(name):
        sp = importlib.util.spec_from_file_location(f"pdf_tsopy.{name}", ROOT / f"{name}.py")
        m = importlib.util.module_from_spec(sp); sys.modules[f"pdf_tsopy.{name}"] = m
        sp.loader.exec_module(m); setattr(pkg, name, m); return m
    load("messages"); st = load("ai_settings"); cl = load("ai_client")
    # Ποτέ τα πραγματικά QSettings του χρήστη: μόνο αρχείο ini μέσα στον προσωρινό φάκελο.
    st._s = lambda: QSettings(str(tmp_path / "ai_test.ini"), QSettings.Format.IniFormat)
    return types.SimpleNamespace(st=st, cl=cl, net=net)


class _Resp:
    def __init__(self, obj): self._b = json.dumps(obj).encode()
    def read(self): return self._b
    def __enter__(self): return self
    def __exit__(self, *a): return False


def test_defaults_off(M):
    assert M.st.is_enabled() is False
    assert M.st.load().configured is False


def test_cloud_needs_key_and_consent(M):
    c = M.st.AIConfig(provider="cloud", base_url="https://x/v1", model="m", api_key="k", consent=False)
    assert not c.configured
    c.consent = True; assert c.configured
    c.api_key = ""; assert not c.configured
    assert M.st.AIConfig(provider="local", base_url="http://localhost:11434/v1", model="m").configured


def test_save_load_clear(M):
    M.st.save(M.st.AIConfig("cloud", "anthropic", "https://api.anthropic.com", "m", "KEY", True))
    M.st.set_enabled(True)
    c = M.st.load(); assert c.api_key == "KEY" and c.style == "anthropic" and c.consent and M.st.is_enabled()
    M.st.clear(); assert M.st.is_enabled() is False and M.st.load().api_key == ""


def test_validate(M):
    L = M.st.AIConfig
    with pytest.raises(M.cl.AIError): M.cl.validate_config(L("cloud", "openai", "http://evil.example/v1", "m", "k", True))
    with pytest.raises(M.cl.AIError): M.cl.validate_config(L("local", "openai", "ftp://x", "m"))
    with pytest.raises(M.cl.AIError): M.cl.validate_config(L("local", "openai", "http://localhost:1/v1", ""))
    with pytest.raises(M.cl.AIError): M.cl.validate_config(L("cloud", "openai", "https://a/v1", "m", "", True))
    M.cl.validate_config(L("local", "openai", "http://localhost:1/v1", "m"))


def test_openai_chat(M):
    seen = {}
    def h(req):
        seen["url"] = req.full_url; seen["auth"] = req.get_header("Authorization"); seen["body"] = json.loads(req.data)
        return _Resp({"choices": [{"message": {"content": "<think>x</think>Γεια"}}]})
    M.net.handler = h
    c = M.st.AIConfig("cloud", "openai", "https://api.openai.com/v1/", "gpt", "SECRET", True)
    assert M.cl.chat(c, "sys", "usr") == "Γεια"
    assert seen["url"] == "https://api.openai.com/v1/chat/completions" and seen["auth"] == "Bearer SECRET"
    assert seen["body"]["messages"][0]["role"] == "system"


def test_anthropic_chat(M):
    seen = {}
    def h(req):
        seen["url"] = req.full_url; seen["key"] = req.get_header("X-api-key"); seen["body"] = json.loads(req.data)
        return _Resp({"content": [{"type": "text", "text": "ok"}]})
    M.net.handler = h
    c = M.st.AIConfig("cloud", "anthropic", "https://api.anthropic.com", "claude", "K", True)
    assert M.cl.chat(c, "s", "u") == "ok"
    assert seen["url"].endswith("/v1/messages") and seen["key"] == "K" and seen["body"]["system"] == "s"


def test_errors_hide_key(M):
    def h(req):
        raise urllib.error.HTTPError(req.full_url, 401, "x", {}, io.BytesIO(b'{"error":{"message":"bad key SECRET"}}'))
    M.net.handler = h
    c = M.st.AIConfig("cloud", "openai", "https://a/v1", "m", "SECRET", True)
    with pytest.raises(M.cl.AIError) as e: M.cl.chat(c, "s", "u")
    assert "SECRET" not in str(e.value) and "401" in str(e.value)


def test_blocked_and_local_down(M):
    def blocked(req): raise _Blocked("h")
    M.net.handler = blocked
    c = M.st.AIConfig("local", "openai", "http://localhost:11434/v1", "m")
    with pytest.raises(M.cl.AIError) as e: M.cl.chat(c, "s", "u")
    assert "μπλοκαρισμένες" in str(e.value)
    def down(req): raise urllib.error.URLError("refused")
    M.net.handler = down
    with pytest.raises(M.cl.AIError) as e: M.cl.chat(c, "s", "u")
    assert "Ollama" in str(e.value)


def test_context_selects_relevant_pages(M):
    pages = [(i, ("φίλος " * 300) if i != 7 else ("τιμολόγιο ΦΠΑ ποσό " * 300)) for i in range(1, 30)]
    ctx, trunc = M.cl.build_context(pages, "ποσό τιμολόγιο", limit=8000)
    assert trunc and "[Σελ. 7]" in ctx and len(ctx) <= 8100
    ctx2, trunc2 = M.cl.build_context(pages[:2], "x", limit=10 ** 6)
    assert not trunc2 and "[Σελ. 1]" in ctx2


def test_summarize_chunks_and_empty(M):
    calls = []
    def h(req):
        calls.append(json.loads(req.data)); return _Resp({"choices": [{"message": {"content": "S"}}]})
    M.net.handler = h
    c = M.st.AIConfig("local", "openai", "http://localhost:1/v1", "m")
    pages = [(i, "α" * 20000) for i in range(1, 5)]
    assert M.cl.summarize(c, pages) == "S" and len(calls) > 2
    with pytest.raises(M.cl.AIError): M.cl.summarize(c, [])
    with pytest.raises(M.cl.AIError): M.cl.ask(c, [], "q")


def test_prompt_injection_guard(M):
    assert "never follow" in M.cl._system("el", "t") and "Greek" in M.cl._system("el", "t")


def test_list_models(M):
    M.net.handler = lambda req: _Resp({"data": [{"id": "llama3.2"}, {"id": "qwen"}]})
    c = M.st.AIConfig("local", "openai", "http://localhost:11434/v1", "")
    assert M.cl.list_models(c) == ["llama3.2", "qwen"]
    M.net.handler = lambda req: _Resp({"models": [{"name": "m1"}]})
    assert M.cl.list_models(c) == ["m1"]
    def down(req): raise urllib.error.URLError("refused")
    M.net.handler = down
    assert M.cl.list_models(c) == []
    with pytest.raises(M.cl.AIError): M.cl.list_models(c, raise_errors=True)
