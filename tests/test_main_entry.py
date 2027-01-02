# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Αποδοχή για main.py (σημείο εισόδου) με ψεύτικα modules."""
import importlib.util, os, sys, types
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6 import QtWidgets

ROOT = Path(__file__).resolve().parents[1] / "src/pdf_tsopy"


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    rec = {"ev": [], "box": [], "progress": [], "exit": None}
    def mod(name, **kw):
        m = types.ModuleType(name); m.__dict__.update(kw); monkeypatch.setitem(sys.modules, name, m); return m
    class FakeApp:
        _inst = None
        def __init__(self, argv): rec["ev"].append("app"); FakeApp._inst = self; self._main_window = None
        @staticmethod
        def instance(): return FakeApp._inst
        def processEvents(self): rec["ev"].append("proc")
        def exec(self): rec["ev"].append("exec"); return 7
    class FakeBox:
        class Icon: Critical = 1
        def __init__(self, *a): rec["box"].append(self)
        def setIcon(self, i): self.icon = i
        def setWindowTitle(self, t): self.title = t
        def setText(self, t): self.text = t
        def setDetailedText(self, t): self.detail = t
        def exec(self): rec["ev"].append("box")
    monkeypatch.setattr(QtWidgets, "QApplication", FakeApp); monkeypatch.setattr(QtWidgets, "QMessageBox", FakeBox)
    class W:
        def __init__(self): self.opened = []; self.checked = 0
        def check_updates_on_startup(self): self.checked += 1; rec["ev"].append("upd")
        def _open_document(self, p): self.opened.append(p)
    win = W(); rec["win"] = win
    mod("pdf_tsopy"); mod("pdf_tsopy.ui"); mod("pdf_tsopy.operations")
    mod("pdf_tsopy.ocr_fix", install=lambda: rec["ev"].append("ocrfix"))
    mod("pdf_tsopy.donation", run_startup_prompt=lambda: rec["ev"].append("donation"))
    mod("pdf_tsopy.i18n", install_translator=lambda a: rec["ev"].append("translator"), set_first_language=lambda: None)
    mod("pdf_tsopy.messages", msg=lambda t: t)
    mod("pdf_tsopy.settings", apply_network_policy=lambda: rec["ev"].append("netpol"))
    class Splash:
        def show(self): rec["ev"].append("splash")
        def set_progress(self, p, t): rec["progress"].append((p, t))
        def hide(self): rec["ev"].append("hide")
        def close(self): rec["ev"].append("close")
        def deleteLater(self): rec["ev"].append("del")
    mod("pdf_tsopy.ui.launch_screen", LaunchScreen=Splash)
    def create_app(app): rec["ev"].append("create"); app._main_window = win; return app
    mod("pdf_tsopy.app", create_app=create_app)
    mod("pdf_tsopy.registration", auto_register=lambda: rec["ev"].append("register"))
    for n in ("pymupdf", "pdf2docx", "pdfplumber", "openpyxl", "pptx"): mod(n)
    mod("pdf_tsopy.operations.ocr", selftest=lambda p: rec.setdefault("self", []).append(p) or 3)
    monkeypatch.setattr(sys, "argv", ["prog"])
    monkeypatch.setattr(sys, "excepthook", sys.__excepthook__)
    sp = importlib.util.spec_from_file_location("main_under_test", ROOT / "main.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    m.rec = rec; m.FakeApp = FakeApp; m.tmp = tmp_path; m.mod = mod
    yield m
    try:
        m._crash_fh.close()
    except Exception:
        pass
    import faulthandler; faulthandler.disable()


def run(m):
    with pytest.raises(SystemExit) as e:
        m.main()
    return e.value.code


def test_normal_startup_order(env):
    assert run(env) == 7
    ev = env.rec["ev"]
    order = [x for x in ev if x in ("app", "ocrfix", "donation", "translator", "netpol", "splash", "create", "close", "del", "register", "upd", "exec")]
    assert order == ["app", "ocrfix", "donation", "translator", "netpol", "splash", "create", "close", "del", "register", "upd", "exec"]
    assert [p for p, _ in env.rec["progress"]] == [5, 20, 35, 55, 75, 95]
    assert [t for _, t in env.rec["progress"]][-1] == "Prêt !" and env.rec["win"].checked == 1 and env.rec["win"].opened == []
    assert (env.tmp / "PDF-Tsopy").is_dir() and (env.tmp / "PDF-Tsopy" / "crash.log").exists()
    assert sys.excepthook is not sys.__excepthook__


def test_open_pdf_argument(env, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["prog", "C:/x/Doc.PDF"]); run(env); assert env.rec["win"].opened == ["C:/x/Doc.PDF"]
    env.rec["win"].opened.clear(); monkeypatch.setattr(sys, "argv", ["prog", "notes.txt"]); run(env); assert env.rec["win"].opened == []


def test_ocr_selftest(env, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["prog", "--ocr-selftest", "img.png"])
    assert run(env) == 3 and env.rec["self"] == ["img.png"] and "app" not in env.rec["ev"]
    monkeypatch.setattr(sys, "argv", ["prog", "--ocr-selftest"]); env.rec["self"].clear(); run(env); assert env.rec["self"] == [None]


def test_startup_failure_shows_box_and_exits(env):
    def boom(app): raise RuntimeError("kaput")
    env.mod("pdf_tsopy.app", create_app=boom)
    assert run(env) == 1
    box = env.rec["box"][0]
    assert "hide" in env.rec["ev"] and "kaput" in box.detail and "δεν μπόρεσε" in box.text and "register" not in env.rec["ev"] and "exec" not in env.rec["ev"]


def test_ocrfix_failure_is_ignored(env):
    env.mod("pdf_tsopy.ocr_fix", install=lambda: (_ for _ in ()).throw(RuntimeError("x")))
    assert run(env) == 7


def test_no_window_still_runs(env):
    env.mod("pdf_tsopy.app", create_app=lambda app: app); assert run(env) == 7


def test_excepthook_logs_and_shows_box(env):
    env._install_crash_log(); env.FakeApp._inst = env.FakeApp(["x"])
    try: raise ValueError("oops")
    except ValueError: info = sys.exc_info()
    sys.excepthook(*info)
    log = (env.tmp / "PDF-Tsopy" / "crash.log").read_text(encoding="utf-8")
    assert "ValueError: oops" in log and env.rec["box"] and "oops" in env.rec["box"][-1].detail and "crash.log" in env.rec["box"][-1].text


def test_excepthook_without_app_falls_back(env, monkeypatch):
    env._install_crash_log(); env.FakeApp._inst = None; seen = []
    monkeypatch.setattr(sys, "__excepthook__", lambda *a: seen.append(a))
    try: raise KeyError("k")
    except KeyError: info = sys.exc_info()
    sys.excepthook(*info); assert seen and not env.rec["box"]
    assert "KeyError" in (env.tmp / "PDF-Tsopy" / "crash.log").read_text(encoding="utf-8")


def test_excepthook_box_error_falls_back(env, monkeypatch):
    env._install_crash_log(); env.FakeApp._inst = env.FakeApp(["x"]); seen = []
    monkeypatch.setattr(QtWidgets.QMessageBox, "exec", lambda self: (_ for _ in ()).throw(RuntimeError("gui")))
    monkeypatch.setattr(sys, "__excepthook__", lambda *a: seen.append(a))
    try: raise ValueError("v")
    except ValueError: info = sys.exc_info()
    sys.excepthook(*info); assert seen
