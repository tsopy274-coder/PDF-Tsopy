# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Έλεγχος ευπαθειών: SCA μέσω OSV.dev και προαιρετικά SAST μέσω bandit.

Checks the installed Python packages against the OSV.dev database and
optionally scans the application's own source code with bandit.
"""
from __future__ import annotations

import importlib.metadata
import json
import logging
import sys
import sysconfig
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pdf_tsopy import network

OSV_API_URL = "https://api.osv.dev/v1/query"
PACKAGE_ECOSYSTEM = "PyPI"
_MAX_WORKERS = 8
_SYSTEM_ONLY_DEPENDENCIES = ("PyQt6",)
_SEVERITY_RANK = {"HIGH": 3, "MEDIUM": 2, "LOW": 1, "UNDEFINED": 0}


def _is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False)) or hasattr(sys, "_MEIPASS")


def get_installed_packages() -> dict[str, str]:
    """Return {name: version} of the packages belonging to this application."""
    if _is_frozen():
        dists = importlib.metadata.distributions()
    else:
        purelib = sysconfig.get_paths()["purelib"]
        dists = importlib.metadata.distributions(path=[purelib])

    packages: dict[str, str] = {}
    for dist in dists:
        name = dist.metadata["Name"]
        version = dist.metadata["Version"]
        if not name or not version:
            continue
        packages[name] = version

    for name in _SYSTEM_ONLY_DEPENDENCIES:
        if name in packages:
            continue
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            pass
    return packages


def _fetch_json(url: str, data: bytes, timeout: int = 15) -> dict:
    """POST `data` to an https URL and return the decoded JSON."""
    if not url.startswith("https://"):
        raise ValueError(f"Schéma d'URL non autorisé : {url}")
    req = urllib.request.Request(  # noqa: S310 - scheme validated above
        url,
        data=data,
        method="POST",
        headers={
            "User-Agent": "PDF-Tsopy-CVE-Checker/0.1",
            "Content-Type": "application/json",
        },
    )
    with network.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _format_severity(entry: dict) -> str:
    sev_type = entry.get("type") or ""
    score = entry.get("score") or ""
    if not sev_type and not score:
        return "N/A"
    return f"{sev_type}={score}"


def query_package_vulnerabilities(package_name: str, version: str) -> list[dict]:
    """Query OSV for one package version. 404 -> []; other errors propagate."""
    body = json.dumps(
        {
            "package": {"name": package_name, "ecosystem": PACKAGE_ECOSYSTEM},
            "version": version,
        }
    ).encode("utf-8")
    try:
        response = _fetch_json(OSV_API_URL, body)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return []
        raise

    results: list[dict] = []
    for item in response.get("vulns") or []:
        aliases = item.get("aliases") or []
        results.append(
            {
                "id": item.get("id") or "",
                "cve_ids": [
                    a for a in aliases
                    if isinstance(a, str) and a.upper().startswith("CVE-")
                ],
                "summary": item.get("summary") or "",
                "severity": [_format_severity(s) for s in item.get("severity") or []],
                "references": item.get("references") or [],
            }
        )
    return results


def scan_dependencies(packages: dict[str, str] | None = None) -> list[dict]:
    """Scan packages in parallel; results follow the case-insensitive name order."""
    if packages is None:
        packages = get_installed_packages()
    items = sorted(packages.items(), key=lambda kv: kv[0].lower())
    if not items:
        return []
    with ThreadPoolExecutor(max_workers=_MAX_WORKERS) as pool:
        futures = [
            pool.submit(query_package_vulnerabilities, name, version)
            for name, version in items
        ]
        vulns = [f.result() for f in futures]
    return [
        {"package": name, "version": version, "vulnerabilities": v}
        for (name, version), v in zip(items, vulns)
    ]


def _project_source_root() -> Path | None:
    if _is_frozen():
        from pdf_tsopy.utils import resource_path

        root = Path(resource_path("pdf_tsopy"))
        return root if root.exists() else None
    return Path(__file__).resolve().parent


def scan_source_code(source_dir: Path | str | None = None) -> dict:
    """Run bandit over the application source (SAST)."""
    if source_dir is None:
        source_dir = _project_source_root()
    if source_dir is None:
        return {
            "available": False,
            "reason": "Analyse du code source indisponible : code source introuvable (installation corrompue ou incomplète).",
            "issues": [],
        }
    source_dir = Path(source_dir)

    logging.getLogger("stevedore.extension").setLevel(logging.CRITICAL)
    try:
        from bandit.core.config import BanditConfig
        from bandit.core.manager import BanditManager
    except ImportError:
        return {
            "available": False,
            "reason": "Le paquet 'bandit' n'est pas installé (pip install bandit) : analyse du code source ignorée.",
            "issues": [],
        }

    try:
        manager = BanditManager(BanditConfig(), "file")
        manager.discover_files([str(source_dir)], recursive=True)
        manager.run_tests()
        base = source_dir.parent
        issues: list[dict] = []
        for issue in manager.get_issue_list():
            try:
                rel = str(Path(issue.fname).relative_to(base))
            except ValueError:
                rel = issue.fname
            issues.append(
                {
                    "file": rel,
                    "line": issue.lineno,
                    "severity": str(issue.severity),
                    "confidence": str(issue.confidence),
                    "test_id": issue.test_id,
                    "test_name": issue.test,
                    "issue_text": issue.text,
                }
            )
        issues.sort(
            key=lambda i: (
                -_SEVERITY_RANK.get(i["severity"].upper(), 0),
                i["file"],
                i["line"],
            )
        )
    except Exception as exc:  # noqa: BLE001
        return {
            "available": False,
            "reason": f"Erreur pendant l'analyse bandit : {exc}",
            "issues": [],
        }
    return {"available": True, "reason": "", "issues": issues}
