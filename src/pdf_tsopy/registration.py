# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Registration of PDF-Tsopy as a PDF handler in Windows "Open with…".

All writes go to HKEY_CURRENT_USER, so no administrator rights are needed.
``winreg`` and ``ctypes.windll`` exist only on Windows, so they are imported
inside the functions; the module itself imports fine on any platform.
"""
from __future__ import annotations

import os
import sys

_PROG_ID = "PDFTsopy.Document"
_APP_DESC = "PDF Tsopy Document"
_EXE_NAME = "PDF-Tsopy.exe"

_CLASSES = "Software\\Classes"
_OPEN_WITH_LIST = (
    "Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\FileExts\\.pdf\\OpenWithList"
)
_OPEN_WITH_PROGIDS = _CLASSES + "\\.pdf\\OpenWithProgids"
# ProgID written by older builds (inherited from PDF-Equilibrist).
_LEGACY_PROG_ID = "PDFEquilibrist.Document"


def _get_exe_path() -> str | None:
    """Return the running executable when frozen, otherwise None."""
    if getattr(sys, "frozen", False):
        return sys.executable
    return None


def is_registered() -> bool:
    """Return True if the ProgID key exists in HKEY_CURRENT_USER."""
    try:
        import winreg

        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _CLASSES + "\\" + _PROG_ID)
        try:
            winreg.CloseKey(key)
        except Exception:
            pass
        return True
    except Exception:
        return False


def _is_registered_for(exe_path: str) -> bool:
    """Return True if the open command already points at ``exe_path``."""
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            _CLASSES + "\\" + _PROG_ID + "\\shell\\open\\command",
        )
        try:
            value, _ = winreg.QueryValueEx(key, "")
        finally:
            try:
                winreg.CloseKey(key)
            except Exception:
                pass
        if not value or not exe_path:
            return False
        return exe_path.lower() in str(value).lower()
    except Exception:
        return False


def _ensure_file_icon(exe_path: str) -> str:
    """Copy the bundled PDF icon to LOCALAPPDATA and return a DefaultIcon value."""
    fallback = '"%s",0' % exe_path
    try:
        import shutil

        from pdf_tsopy.utils import resource_path

        src = resource_path(os.path.join("assets", "logo", "fichier.ico"))
        if not src or not os.path.isfile(src):
            return fallback
        base = os.environ.get("LOCALAPPDATA")
        if not base:
            return fallback
        folder = os.path.join(base, "PDFTsopy")
        os.makedirs(folder, exist_ok=True)
        dst = os.path.join(folder, "fichier.ico")
        if not (os.path.isfile(dst) and os.path.getsize(dst) == os.path.getsize(src)):
            shutil.copyfile(src, dst)
        return '"%s",0' % dst
    except Exception:
        return fallback


def register(exe_path: str) -> bool:
    """Register PDF-Tsopy for .pdf files under HKEY_CURRENT_USER."""
    try:
        import winreg

        def _set(path: str, name: str, value: str) -> None:
            key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, path)
            try:
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
            finally:
                try:
                    winreg.CloseKey(key)
                except Exception:
                    pass

        command = '"%s" "%%1"' % exe_path
        prog = _CLASSES + "\\" + _PROG_ID
        app = _CLASSES + "\\Applications\\" + _EXE_NAME

        _set(prog, "", _APP_DESC)
        _set(prog + "\\DefaultIcon", "", _ensure_file_icon(exe_path))
        _set(prog + "\\shell\\open\\command", "", command)
        _set(_OPEN_WITH_PROGIDS, _PROG_ID, "")
        _set(app, "FriendlyAppName", "PDF Tsopy")
        _set(app + "\\shell\\open\\command", "", command)

        _clean_mru_duplicates()
        _clean_open_with_progids()
        _remove_legacy_progid()
        _notify_shell()
        return True
    except Exception:
        return False


def unregister() -> bool:
    """Remove all PDF-Tsopy registrations. Returns False on error."""
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _OPEN_WITH_PROGIDS, 0, winreg.KEY_SET_VALUE
        )
        try:
            try:
                winreg.DeleteValue(key, _PROG_ID)
            except FileNotFoundError:
                pass
        finally:
            try:
                winreg.CloseKey(key)
            except Exception:
                pass
        _delete_tree(winreg.HKEY_CURRENT_USER, _CLASSES + "\\" + _PROG_ID)
        _delete_tree(winreg.HKEY_CURRENT_USER, _CLASSES + "\\Applications\\" + _EXE_NAME)
        _notify_shell()
        return True
    except Exception:
        return False


def _delete_tree(hive, path: str) -> None:
    """Recursively delete a registry key and all its subkeys."""
    try:
        import winreg

        key = winreg.OpenKey(hive, path, 0, winreg.KEY_ALL_ACCESS)
        subs = []
        try:
            i = 0
            while True:
                try:
                    subs.append(winreg.EnumKey(key, i))
                except OSError:
                    break
                i += 1
        finally:
            try:
                winreg.CloseKey(key)
            except Exception:
                pass
        for sub in subs:
            _delete_tree(hive, path + "\\" + sub)
        winreg.DeleteKey(hive, path)
    except Exception:
        pass


def _clean_mru_duplicates() -> None:
    """Remove direct PDF-Tsopy exe entries from the .pdf OpenWithList."""
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _OPEN_WITH_LIST, 0, winreg.KEY_ALL_ACCESS
        )
        try:
            values = []
            i = 0
            while True:
                try:
                    values.append(winreg.EnumValue(key, i))
                except OSError:
                    break
                i += 1

            mru = None
            for name, data, _type in values:
                if name == "MRUList":
                    mru = data
            removed = []
            for name, data, _type in values:
                if len(name) == 1 and name.isalpha() and isinstance(data, str):
                    if "pdf-tsopy" in data.lower():
                        try:
                            winreg.DeleteValue(key, name)
                            removed.append(name)
                        except Exception:
                            pass
            if removed and isinstance(mru, str):
                new_mru = "".join(c for c in mru if c not in removed)
                winreg.SetValueEx(key, "MRUList", 0, winreg.REG_SZ, new_mru)
        finally:
            try:
                winreg.CloseKey(key)
            except Exception:
                pass
    except Exception:
        pass


def _clean_open_with_progids() -> None:
    """Remove stale PDF-Tsopy values from .pdf OpenWithProgids."""
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _OPEN_WITH_PROGIDS, 0, winreg.KEY_ALL_ACCESS
        )
        try:
            names = []
            i = 0
            while True:
                try:
                    names.append(winreg.EnumValue(key, i)[0])
                except OSError:
                    break
                i += 1
            for name in names:
                if "pdf-tsopy" in name.lower() and name != _PROG_ID:
                    try:
                        winreg.DeleteValue(key, name)
                    except Exception:
                        pass
        finally:
            try:
                winreg.CloseKey(key)
            except Exception:
                pass
    except Exception:
        pass


def _remove_legacy_progid() -> bool:
    """Remove the stale ``PDFEquilibrist.Document`` ProgID left by older builds.

    Only touches HKEY_CURRENT_USER, and only when the legacy ProgID's open
    command points at PDF-Tsopy itself (so a separately installed
    PDF-Equilibrist is never affected). Its DefaultIcon was written with
    doubled quotes, which made PDF files show a blank icon and the type
    "PDF Equilibrist Document". Returns True if something was removed.
    """
    removed = False
    try:
        import winreg

        path = _CLASSES + "\\" + _LEGACY_PROG_ID
        command = ""
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, path + "\\shell\\open\\command"
            )
            try:
                command, _ = winreg.QueryValueEx(key, "")
            finally:
                try:
                    winreg.CloseKey(key)
                except Exception:
                    pass
        except OSError:
            command = ""
        if command and "pdf-tsopy" in str(command).lower():
            _delete_tree(winreg.HKEY_CURRENT_USER, path)
            removed = True
            try:
                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    _OPEN_WITH_PROGIDS,
                    0,
                    winreg.KEY_SET_VALUE,
                )
                try:
                    winreg.DeleteValue(key, _LEGACY_PROG_ID)
                except OSError:
                    pass
                finally:
                    try:
                        winreg.CloseKey(key)
                    except Exception:
                        pass
            except OSError:
                pass
    except Exception:
        return removed
    return removed


def _notify_shell() -> None:
    """Tell Explorer that file associations changed (SHCNE_ASSOCCHANGED)."""
    try:
        import ctypes

        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)
    except Exception:
        pass


def auto_register() -> bool:
    """Register at startup when running as a frozen Windows executable."""
    try:
        if not getattr(sys, "frozen", False) or sys.platform != "win32":
            return False
        exe = _get_exe_path()
        if not exe:
            return False
        if _is_registered_for(exe):
            _clean_mru_duplicates()
            _clean_open_with_progids()
            if _remove_legacy_progid():
                _notify_shell()
            return True
        return register(exe)
    except Exception:
        return False
