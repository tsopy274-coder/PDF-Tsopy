# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Online ανάγνωση: αν η πρώτη φωνή αποτύχει, δοκιμάζεται η άλλη φωνή της ίδιας γλώσσας."""
import time

from pdf_tsopy.operations import speech as sp


def _run(synth, voice):
    o = sp.OnlineSpeech(synth=synth, player=lambda: None)
    o._gen = 1
    o._run(1, ["Γεια σου Χάρη"], voice, 0)
    return o


def test_falls_back_to_other_voice_of_same_language(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda *_: None)
    used = []

    def synth(text, voice, rate, path):
        used.append(voice)
        if voice == "el-GR-AthinaNeural":
            raise RuntimeError("close code 1006")
        open(path, "wb").write(b"x")

    o = _run(synth, "el-GR-AthinaNeural")
    assert not o.failed and len(o._ready) == 1
    assert used == ["el-GR-AthinaNeural"] * 3 + ["el-GR-NestorasNeural"]


def test_all_voices_failing_marks_failed(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda *_: None)

    def synth(text, voice, rate, path):
        raise RuntimeError("down")

    o = _run(synth, "el-GR-AthinaNeural")
    assert o.failed and "down" in o.error and o._ready == []
