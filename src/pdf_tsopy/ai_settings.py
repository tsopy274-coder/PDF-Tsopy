# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Ρυθμίσεις της προαιρετικής λειτουργίας AI («Ρώτα το PDF»), μέσω QSettings.

Η λειτουργία είναι ΚΛΕΙΣΤΗ από προεπιλογή. Ο χρήστης διαλέγει ο ίδιος αν θα δουλεύει
τοπικά (Ollama, LM Studio…) ή με υπηρεσία στο cloud με δικό του κλειδί API.
"""
from __future__ import annotations

from dataclasses import dataclass

from PyQt6.QtCore import QSettings

PROVIDER_LOCAL = "local"
PROVIDER_CLOUD = "cloud"
STYLE_OPENAI = "openai"        # «OpenAI-συμβατό»: OpenAI, Ollama, LM Studio, OpenRouter, Groq…
STYLE_ANTHROPIC = "anthropic"  # Claude

# Έτοιμες επιλογές για το παράθυρο ρύθμισης: (id, ετικέτα, provider, style, base_url, μοντέλο)
PRESETS = [
    ("ollama", "Ollama", PROVIDER_LOCAL, STYLE_OPENAI, "http://localhost:11434/v1", ""),
    ("lmstudio", "LM Studio", PROVIDER_LOCAL, STYLE_OPENAI, "http://localhost:1234/v1", ""),
    ("local_other", "Local (OpenAI-compatible)", PROVIDER_LOCAL, STYLE_OPENAI, "http://localhost:8080/v1", ""),
    ("openai", "OpenAI", PROVIDER_CLOUD, STYLE_OPENAI, "https://api.openai.com/v1", "gpt-4o-mini"),
    ("anthropic", "Claude (Anthropic)", PROVIDER_CLOUD, STYLE_ANTHROPIC, "https://api.anthropic.com", "claude-haiku-4-5"),
    ("cloud_other", "Cloud (OpenAI-compatible)", PROVIDER_CLOUD, STYLE_OPENAI, "", ""),
]


@dataclass
class AIConfig:
    provider: str = PROVIDER_LOCAL
    style: str = STYLE_OPENAI
    base_url: str = ""
    model: str = ""
    api_key: str = ""
    consent: bool = False      # μόνο για cloud: ο χρήστης κατάλαβε ότι το κείμενο στέλνεται έξω

    @property
    def configured(self) -> bool:
        if not (self.base_url and self.model):
            return False
        if self.provider == PROVIDER_CLOUD:
            return bool(self.api_key) and self.consent
        return True


def _s() -> QSettings:
    return QSettings("Bit-Scripts", "PDF-Tsopy")


def is_enabled() -> bool:
    """Ενεργοποιημένη λειτουργία AI (προεπιλογή: όχι)."""
    return _s().value("ai/enabled", False, type=bool)


def set_enabled(on: bool) -> None:
    _s().setValue("ai/enabled", bool(on))


def load() -> AIConfig:
    s = _s()
    prov = str(s.value("ai/provider", PROVIDER_LOCAL))
    style = str(s.value("ai/style", STYLE_OPENAI))
    return AIConfig(
        provider=prov if prov in (PROVIDER_LOCAL, PROVIDER_CLOUD) else PROVIDER_LOCAL,
        style=style if style in (STYLE_OPENAI, STYLE_ANTHROPIC) else STYLE_OPENAI,
        base_url=str(s.value("ai/base_url", "")),
        model=str(s.value("ai/model", "")),
        api_key=str(s.value("ai/api_key", "")),
        consent=s.value("ai/consent", False, type=bool),
    )


def save(cfg: AIConfig) -> None:
    s = _s()
    s.setValue("ai/provider", cfg.provider)
    s.setValue("ai/style", cfg.style)
    s.setValue("ai/base_url", cfg.base_url.strip())
    s.setValue("ai/model", cfg.model.strip())
    s.setValue("ai/api_key", cfg.api_key.strip())
    s.setValue("ai/consent", bool(cfg.consent))


def clear() -> None:
    """Σβήνει όλες τις ρυθμίσεις AI (και το κλειδί) και κλείνει τη λειτουργία."""
    s = _s()
    for k in ("enabled", "provider", "style", "base_url", "model", "api_key", "consent"):
        s.remove(f"ai/{k}")
