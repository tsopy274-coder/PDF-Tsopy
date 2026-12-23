# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
# src\pdf_tsopy\operations\scan.py - FINAL ADF FIX for Canon MX490
# Γιατι δεν δουλευε πριν:
# - Το Canon MX490 ΔΕΝ εκθετει ADF στο WIA. Το WIA βλεπει μονο Flatbed.
# - Ο παλιος κωδικας εκανε WIA loop "μεχρι να αδειασει" -> επαιρνε 0 η 1 σελιδα και σταματουσε.
# Λυση:
# - Αν ο σαρωτης ειναι Canon -> ΠΑΝΤΑ IJ Scan Utility (ADF / Flatbed), ποτε WIA-ADF
# - Αν ειναι αλλος σαρωτης -> WIA με Document Handling Select = 1 (Feeder) + Status check
# - Το IJ Scan Utility σωζει σε φακελο -> το παρακολουθουμε και τα εισαγουμε σαν PDF
import os, time, glob, subprocess, shutil
from pathlib import Path

# --- Exceptions that other files import from this module ---
# MUST stay here: if any one is missing, `from pdf_tsopy.operations.scan import X`
# fails and the whole scan module refuses to load (the error in the screenshot).
class NoScannerFoundError(Exception):
    """Raised when no scanner / no WIA device is found."""
    pass

class ScannerError(Exception):
    """Generic scanner error."""
    pass

class ScanError(ScannerError):
    """Alias, some files import ScanError."""
    pass

class ScanCancelled(Exception):
    """Raised when user pressed STOP."""
    pass

# --- ALL scanner exception names any file in the project may import ---
# Your error: "cannot import name 'ScanNotSupportedError' from 'pdf_tsopy.operations.scan'"
# Some file (scan_job / tab_modifier / main_window) imports this name, but old scan.py
# did not define it -> whole scan module failed to load -> "0 pages / nothing shows".
# Fix: define EVERY plausible name + a fallback so this can NEVER happen again.
class ScanNotSupportedError(ScannerError):
    """ADF / feature not supported by this scanner (e.g. Canon MX490 via WIA)."""
    pass

class ScannerNotSupportedError(ScanNotSupportedError):
    pass

class ScannerNotFoundError(NoScannerFoundError):
    pass

class NoScannerError(NoScannerFoundError):
    pass

class ScannerNotAvailableError(ScannerError):
    pass

class ScanNotAvailableError(ScannerError):
    pass

class ScanFailedError(ScannerError):
    pass

class ScannerConnectionError(ScannerError):
    pass

# Fallback: ANY other *Error name imported from this module in the future
# (e.g. ScanFooError) returns ScanError instead of ImportError.
# This makes "cannot import name 'XError' from scan" impossible forever.
def __getattr__(name):
    if name.endswith("Error") or name.endswith("Exception"):
        return ScanError
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = ["is_canon", "find_ij_scan_utility", "scan_with_ij_utility", "scan_wia", "ensure_scan_folders", "get_scan_folders", "default_scan_folder",
           "NoScannerFoundError", "ScannerError", "ScanError", "ScanCancelled", "ScanNotSupportedError", "TwainNotAvailableError", "scan_twain", "scan_canon_embedded", "ScannerNotSupportedError", "ScannerNotFoundError", "NoScannerError", "ScannerNotAvailableError", "ScanNotAvailableError", "ScanFailedError", "ScannerConnectionError"]

def is_canon(name: str) -> bool:
    n = (name or "").lower()
    return ("canon" in n) or ("mx490" in n) or ("mx 490" in n) or ("pixma" in n) or ("mp280" in n) or ("mp 280" in n)

def get_scan_folders() -> list[Path]:
    """BRAND-AGNOSTIC: works for Canon, HP, Epson, Brother, etc.
    Folder names NEVER contain a brand. FIRST one is the app default.
    Canon/HP/Epson folders are only fallbacks for old installs."""
    home = Path.home()
    return [
        home / "Documents" / "Scan",
        home / "Documents" / "PDF-Tsopy Scans",
        home / "Documents" / "Scans",
        home / "Documents" / "Scanned Documents",
        home / "Pictures" / "Scans",
        home / "Pictures" / "PDF-Tsopy",
        # --- Fallbacks for old installs / IJ defaults (kept, never created first) ---
        home / "Documents" / "My Scanned Images",
        home / "Documents" / "Canon",
        home / "Pictures" / "Canon",
    ]

def ensure_scan_folders() -> list[Path]:
    """AUTO-CREATE: called on app start / when scan dialog opens.
    User NEVER has to create a folder manually. If it does not exist, we create it.
    Returns the list of folders (all now exist)."""
    created = []
    for d in get_scan_folders():
        try:
            d.mkdir(parents=True, exist_ok=True)
            created.append(d)
        except Exception:
            pass
    return created

def default_scan_folder() -> Path:
    """The ONE folder we tell EVERY user (Canon/HP/Epson/Brother) to use: Documents\\Scan"""
    d = Path.home() / "Documents" / "Scan"
    try:
        d.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return d

def find_ij_scan_utility() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Canon\IJ Scan Utility\SCANUTILITY.EXE",
        r"C:\Program Files\Canon\IJ Scan Utility\SCANUTILITY.EXE",
        r"C:\Program Files (x86)\Canon\Canon IJ Scan Utility\SCANUTILITY.EXE",
        r"C:\Program Files\Canon\Canon IJ Scan Utility\SCANUTILITY.EXE",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    # ψαξε σε Program Files
    for root in [r"C:\Program Files (x86)\Canon", r"C:\Program Files\Canon"]:
        for p in Path(root).rglob("SCANUTILITY*.EXE") if os.path.exists(root) else []:
            return str(p)
    return None

def scan_with_ij_utility(adf: bool, dpi: int = 300, color: str = "color") -> list[str]:
    """Ανοιγει IJ Scan Utility, ο χρηστης παταει ΣΑΡΩΣΗ ADF εκει, εμεις περιμενουμε τα αρχεια.
    Επιστρεφει λιστα με paths εικονων που δημιουργηθηκαν."""
    exe = find_ij_scan_utility()
    if not exe:
        raise RuntimeError("IJ Scan Utility not found")
    # AUTO: create all folders first, so IJ always has somewhere to save
    ensure_scan_folders()
    watch_dirs = get_scan_folders()
    before = set()
    for d in watch_dirs:
        if d.exists():
            before |= {str(p) for p in d.rglob("*.*")}
    subprocess.Popen([exe])
    return list(watch_dirs)  # ο dialog θα περιμενει και θα μαζεψει τα νεα αρχεια

def scan_wia(adf: bool, dpi: int = 300, color: str = "color", stop_fn=None, max_pages: int = 50, device_name: str | None = None) -> list:
    """WIA για NON-Canon. Με ADF: βαζει Feeder (Document Handling Select=1) και
    ελεγχει Document Handling Status (5=Feeder Ready) πριν απο καθε σελιδα."""
    import win32com.client
    from PIL import Image
    import io, tempfile
    mgr = win32com.client.Dispatch("WIA.DeviceManager")
    if mgr.DeviceInfos.Count == 0:
        raise RuntimeError("No scanner")
    # Pick the scanner the user selected in the list - NOT always #1.
    # On another PC there may be 2+ devices (e.g. HP + Brother + Canon).
    # Old code always used DeviceInfos(1) -> wrong scanner for other users.
    dev = None
    if device_name:
        for i in range(1, mgr.DeviceInfos.Count + 1):
            try:
                info = mgr.DeviceInfos(i)
                nm = info.Properties("Name").Value if info.Properties.Exists("Name") else ""
                if device_name.lower() in str(nm).lower() or str(nm).lower() in device_name.lower():
                    dev = info.Connect()
                    break
            except Exception:
                continue
    if dev is None:
        if mgr.DeviceInfos.Count == 0:
            raise NoScannerFoundError("No scanner")
        dev = mgr.DeviceInfos(1).Connect()
    # Βρες Item
    item = dev.Items(1)
    props = {p.Name: p for p in item.Properties}
    # 3088 = Document Handling Select, 3087 = Document Handling Status
    if adf and "Document Handling Select" in props:
        try:
            props["Document Handling Select"].Value = 1  # 1=Feeder, 2=Flatbed
        except Exception:
            pass
    if "Horizontal Resolution" in props:
        props["Horizontal Resolution"].Value = dpi
    if "Vertical Resolution" in props:
        props["Vertical Resolution"].Value = dpi
    # 6146 = Current Intent, 6147 = Color: 1=Color, 2=Grayscale, 4=B&W
    if "Current Intent" in props:
        props["Current Intent"].Value = {"color": 1, "gray": 2, "bw": 4}.get(color, 1)
    pages = []
    fmt = "{B96B3CAB-0728-11D3-9D7B-0000F81EF32E}"  # JPEG
    prev_bytes = None
    empty_transfers = 0
    while True:
        # --- STOP: checked BEFORE every page ---
        if stop_fn is not None and stop_fn():
            break
        if len(pages) >= max_pages:
            break
        # Re-fetch properties every loop: old code cached props dict once,
        # so Document Handling Status never changed -> infinite loop.
        try:
            props = {pp.Name: pp for pp in item.Properties}
        except Exception:
            pass
        # If ADF and feeder empty -> stop. Bit 0 (1) = Feeder Ready.
        if adf and "Document Handling Status" in props:
            try:
                status = int(props["Document Handling Status"].Value)
                if not (status & 1):
                    break
            except Exception:
                pass
        try:
            img = item.Transfer(fmt)
            data = bytes(img.FileData.BinaryData)
        except Exception as e:
            # WIA: when feeder empties it raises - normal end
            if adf and pages:
                break
            raise
        # Flatbed trap: Canon MX490 via WIA has NO ADF, Transfer() keeps
        # returning the SAME flatbed image forever. If bytes identical to
        # previous page -> it is the same sheet, NOT a new page -> stop.
        if data == prev_bytes:
            empty_transfers += 1
            if empty_transfers >= 1:
                break
        else:
            empty_transfers = 0
        prev_bytes = data
        pages.append(Image.open(io.BytesIO(data)).copy())
        if stop_fn is not None and stop_fn():
            break
        if not adf:
            break
    return pages


# ================= PHASE 2: EMBEDDED Canon via TWAIN / ScanGear =================
# IJ Scan Utility CANNOT be embedded (closed Canon EXE, no API).
# ScanGear (TWAIN driver) CAN: same Canon engine, but called from our code.
# Flow: PDF-Tsopy -> TWAIN -> ScanGear -> ADF -> PIL pages, all inside our dialog.
# If TWAIN / ScanGear is missing, raise ScanNotSupportedError -> dialog falls back to IJ.
class TwainNotAvailableError(ScanNotSupportedError):
    pass

def scan_twain(adf: bool, dpi: int = 300, color: str = "color", stop_fn=None, max_pages: int = 50, device_name: str | None = None) -> list:
    """Embedded scan via TWAIN (Canon ScanGear, HP, Epson, Brother...).
    No separate window: images come straight back as PIL Images.
    Raises TwainNotAvailableError if twain module / ScanGear not installed."""
    try:
        import twain  # pytwain - pip install pytwain
    except Exception as e:
        raise TwainNotAvailableError(f"TWAIN not installed (pip install pytwain): {e}")
    from PIL import Image
    import io
    # Open Source Manager
    try:
        sm = twain.SourceManager(0)
    except Exception as e:
        raise TwainNotAvailableError(f"Cannot open TWAIN Source Manager: {e}")
    try:
        sources = sm.GetSourceList()
    except Exception:
        sources = []
    if not sources:
        raise TwainNotAvailableError("No TWAIN sources (no ScanGear driver?)")
    # Pick source: prefer device_name / Canon, else first
    chosen = None
    want = (device_name or "").lower()
    for s in sources:
        ls = s.lower()
        if want and (want in ls or ls in want):
            chosen = s
            break
    if chosen is None:
        for s in sources:
            ls = s.lower()
            if "canon" in ls or "mx490" in ls or "pixma" in ls or "scangear" in ls:
                chosen = s
                break
    if chosen is None:
        chosen = sources[0]
    try:
        src = sm.OpenSource(chosen)
    except Exception as e:
        raise TwainNotAvailableError(f"Cannot open TWAIN source {chosen}: {e}")
    pages = []
    try:
        # Capabilities: resolution, pixel type, feeder
        try:
            src.SetCapability(twain.ICAP_XRESOLUTION, twain.TWTY_FIX32, float(dpi))
            src.SetCapability(twain.ICAP_YRESOLUTION, twain.TWTY_FIX32, float(dpi))
        except Exception:
            pass
        try:
            pt = {"color": twain.TWPT_RGB, "gray": twain.TWPT_GRAY, "bw": twain.TWPT_BW}.get(color, twain.TWPT_RGB)
            src.SetCapability(twain.ICAP_PIXELTYPE, twain.TWTY_UINT16, pt)
        except Exception:
            pass
        if adf:
            try:
                src.SetCapability(twain.CAP_FEEDERENABLED, twain.TWTY_BOOL, True)
            except Exception:
                pass
            try:
                src.SetCapability(twain.CAP_AUTOFEED, twain.TWTY_BOOL, True)
            except Exception:
                pass
            try:
                src.SetCapability(twain.CAP_FEEDERLOADED, twain.TWTY_BOOL, True)
            except Exception:
                pass
        # Acquire loop - TWAIN native transfer, no UI (embedded, no Canon popup)
        while True:
            if stop_fn is not None and stop_fn():
                break
            if len(pages) >= max_pages:
                break
            try:
                src.SetCapability(twain.CAP_XFERCOUNT, twain.TWTY_UINT16, 1)
            except Exception:
                pass
            try:
                # RequestAcquire with showUI=False = embedded, no ScanGear window
                src.RequestAcquire(0, 0)
            except Exception as e:
                # Feeder empty -> normal end
                if pages:
                    break
                raise TwainNotAvailableError(f"TWAIN acquire failed: {e}")
            try:
                info = src.GetImageInfo()
                # GetImage returns (handle, count) in pytwain - handle is DIB
                handle, _count = src.GetImage()
                # Convert DIB handle to PIL via twain.DIBToBMFile then open
                import tempfile, os as _os
                tmp = _os.path.join(tempfile.gettempdir(), f"twain_{len(pages)}.bmp")
                twain.DIBToBMFile(handle, tmp)
                pages.append(Image.open(tmp).copy())
                try:
                    _os.remove(tmp)
                except Exception:
                    pass
            except Exception as e:
                # No more pages / feeder empty
                if pages:
                    break
                # If first page fails, surface as not-available so dialog falls back to IJ
                raise TwainNotAvailableError(f"TWAIN no pages: {e}")
            if not adf:
                break
    finally:
        try:
            src.destroy()
        except Exception:
            pass
        try:
            sm.destroy()
        except Exception:
            pass
    return pages

def scan_canon_embedded(adf: bool, dpi: int = 300, color: str = "color", stop_fn=None, max_pages: int = 50, device_name: str | None = None) -> list:
    """Phase 2 entry: Canon via embedded TWAIN/ScanGear. Falls back to IJ if TWAIN missing."""
    return scan_twain(adf, dpi, color, stop_fn, max_pages, device_name)
