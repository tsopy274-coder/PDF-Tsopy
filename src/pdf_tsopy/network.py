# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Unique gate for outgoing HTTP requests.

Every module must call ``network.urlopen`` instead of urllib directly, so a
user setting can block all internet access in one place.
"""
from __future__ import annotations

import urllib.request
from urllib.parse import urlparse

GITHUB_HOST = "api.github.com"
OSV_HOST = "api.osv.dev"

_blocked: bool = False


class NetworkBlockedError(RuntimeError):
    """Raised when a request is attempted while the network is blocked."""

    def __init__(self, host: str) -> None:
        self.host = host
        from pdf_tsopy.messages import msg

        super().__init__(msg("Οι συνδέσεις στο Internet είναι μπλοκαρισμένες (Βοήθεια › Συνδέσεις Internet)."))


def set_blocked(blocked: bool) -> None:
    """Enable or disable the global network block."""
    global _blocked
    _blocked = bool(blocked)


def is_blocked() -> bool:
    """Return True if internet access is currently blocked."""
    return _blocked


def _is_local(request) -> bool:
    """Διακομιστής στον ίδιο τον υπολογιστή (π.χ. Ollama): δεν είναι σύνδεση Internet."""
    try:
        return (urlparse(request.full_url).hostname or "") in ("localhost", "127.0.0.1", "::1")
    except Exception:
        return False


def urlopen(request: urllib.request.Request, timeout):
    """Open ``request`` unless blocked; the result is a context manager."""
    if _blocked and not _is_local(request):
        try:
            host = urlparse(request.full_url).hostname or "?"
        except Exception:
            host = "?"
        raise NetworkBlockedError(host)
    return urllib.request.urlopen(request, timeout=timeout)
