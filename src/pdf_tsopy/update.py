# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Vérification des mises à jour de PDF-Tsopy via l'API GitHub Releases."""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from pdf_tsopy import network

DEFAULT_GITHUB_REPO = os.environ.get("pdf_tsopy_UPDATE_REPO", "tsopy274-coder/PDF-Tsopy")
USER_AGENT = "PDF-Tsopy-Updater/0.1"
GITHUB_API_URL = "https://api.github.com/repos"

_LINUX_UPDATE_COMMANDS = {
    "arch": "yay -Syu",
    "ubuntu": "sudo apt update && sudo apt install --only-upgrade pdf-tsopy",
    "fedora": "sudo dnf update pdf-tsopy",
}


def is_flatpak() -> bool:
    """Indique si l'application s'exécute dans un sandbox Flatpak."""
    return Path("/.flatpak-info").exists() or bool(os.environ.get("FLATPAK_ID"))


def linux_update_command() -> str | None:
    """Retourne la commande de mise à jour adaptée à la distribution Linux."""
    if sys.platform == "win32" or is_flatpak():
        return None
    try:
        text = Path("/etc/os-release").read_text(encoding="utf-8")
    except OSError:
        return None
    words: set[str] = set()
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("ID=") or line.startswith("ID_LIKE="):
            value = line.split("=", 1)[1].strip().strip('"').strip("'")
            words.update(value.split())
    for key in ("arch", "ubuntu", "fedora"):
        if key in words:
            return _LINUX_UPDATE_COMMANDS[key]
    return None


def _normalize_repo(repo: str) -> tuple[str, str]:
    """Découpe « owner/repo » en tuple."""
    owner, sep, name = repo.strip().partition("/")
    if not sep:
        raise ValueError("Le dépôt GitHub doit être au format owner/repo")
    return owner.strip(), name.strip()


def _fetch_json(url: str, timeout: int = 10):
    """Télécharge et décode un document JSON via HTTPS."""
    if not url.startswith("https://"):
        raise ValueError(f"Schéma d'URL non autorisé : {url}")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"},
    )
    with network.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _normalize_version(version: str) -> tuple[int, ...]:
    """Extrait la première séquence numérique pointée d'une version."""
    match = re.search(r"\d+(?:\.\d+)+", version or "")
    if not match:
        return ()
    return tuple(int(part) for part in match.group(0).split("."))


def latest_release(repo: str | None = None) -> dict | None:
    """Retourne la dernière release publiée, ou None si elle n'existe pas (404)."""
    owner, name = _normalize_repo(repo or DEFAULT_GITHUB_REPO)
    url = f"{GITHUB_API_URL}/{owner}/{name}/releases/latest"
    try:
        return _fetch_json(url)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def is_newer_release(current_version: str, release: dict) -> bool:
    """Indique si la release est plus récente que la version courante."""
    current = _normalize_version(current_version)
    tag = release.get("tag_name") or release.get("name") or ""
    latest = _normalize_version(tag)
    if not current or not latest:
        return False
    return latest > current


def get_latest_release_info(current_version: str, repo: str | None = None) -> dict | None:
    """Retourne la dernière release si elle est plus récente, sinon None."""
    release = latest_release(repo)
    if release and is_newer_release(current_version, release):
        return release
    return None


def find_installer_asset(release: dict) -> dict | None:
    """Trouve le premier asset d'installation .exe de la release."""
    for asset in release.get("assets") or []:
        if str(asset.get("name", "")).lower().endswith(".exe"):
            return asset
    return None


def download_release_asset(asset: dict, target_path: Path, timeout: int = 120) -> Path:
    """Télécharge un asset vers target_path et retourne ce chemin."""
    url = asset.get("browser_download_url")
    if not url:
        raise ValueError("L'asset ne contient pas d'URL de téléchargement valide.")
    if not url.startswith("https://"):
        raise ValueError(f"Schéma d'URL de téléchargement non autorisé : {url}")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/octet-stream"},
    )
    target_path = Path(target_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    with network.urlopen(request, timeout=timeout) as response:
        data = response.read()
    target_path.write_bytes(data)
    return target_path


def get_release_page_url(release: dict) -> str | None:
    """Retourne l'URL de la page de la release."""
    return release.get("html_url") or None


def get_download_target(asset: dict) -> Path:
    """Chemin temporaire de destination pour l'asset."""
    name = os.path.basename(asset.get("name") or "")
    if not name:
        name = "PDF-Tsopy-Update.exe"
    return Path(tempfile.gettempdir()) / name


def all_releases(repo: str | None = None) -> list[dict]:
    """Liste toutes les releases ; liste vide en cas d'erreur réseau HTTP/URL."""
    owner, name = _normalize_repo(repo or DEFAULT_GITHUB_REPO)
    url = f"{GITHUB_API_URL}/{owner}/{name}/releases?per_page=100"
    try:
        data = _fetch_json(url)
    except urllib.error.URLError:
        return []
    return data if isinstance(data, list) else []


def get_download_stats(repo: str | None = None, current_version: str | None = None) -> dict:
    """Calcule le nombre de téléchargements total et pour la version courante."""
    releases = all_releases(repo)
    total = 0
    current = 0
    tags = {current_version, f"v{current_version}"} if current_version else set()
    for release in releases:
        count = sum((a.get("download_count") or 0) for a in release.get("assets") or [])
        total += count
        if release.get("tag_name") in tags:
            current += count
    return {"total": total, "current": current, "releases": len(releases)}
