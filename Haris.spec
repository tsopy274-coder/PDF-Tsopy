# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path
from PyInstaller.utils.hooks import (
    collect_all,
    collect_data_files,
    collect_submodules,
)

# FIX: το pdf_tsopy ειναι στο src/, οχι στο root. Χωρις αυτο το
# collect_submodules('pdf_tsopy') δεν βρισκει τιποτα, γιατι ψαχνει στο sys.path.
# ΣΗΜΕΙΩΣΗ: στο .spec ΔΕΝ υπαρχει __file__ - το PyInstaller δινει SPECPATH.
# Γι' αυτο χρησιμοποιουμε SPECPATH, οχι __file__.
_SRC = str(Path(SPECPATH) / 'src')
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

def _collect_pywin32_system32_binaries():
    bins = []
    seen = set()
    for p in map(Path, sys.path):
        cand = p / "pywin32_system32"
        if not cand.exists():
            continue
        for pattern in ("pythoncom*.dll", "pywintypes*.dll"):
            for dll in cand.glob(pattern):
                item = (str(dll), "pywin32_system32")
                if item not in seen:
                    bins.append(item)
                    seen.add(item)
    return bins

# Πακέτα με compiled modules / data files: συλλέγονται ολόκληρα.
# Όσα δεν είναι εγκατεστημένα στο venv προσπερνιούνται.
COLLECT_PACKAGES = (
    'PyQt6',
    'pymupdf',
    'pdf2docx',
    'lxml',
    'docx',
    'pptx',
    'PIL',
    'numpy',
    'cffi',
    'cryptography',
    'pdfminer',
    'pdfplumber',
    'pypdfium2',
    'openpyxl',
    'et_xmlfile',
    'fontTools',
    'charset_normalizer',
    'onnxruntime',
    'cv2',
    'shapely',
    'pyclipper',
    'yaml',
    'rapidocr',
)

all_datas, all_binaries, all_hiddenimports = [], [], []
for _pkg in COLLECT_PACKAGES:
    try:
        _d, _b, _h = collect_all(_pkg)
    except Exception as exc:
        print(f"[spec] skip {_pkg}: {exc}")
        continue
    all_datas += _d
    all_binaries += _b
    all_hiddenimports += _h

a = Analysis(
    ['src/pdf_tsopy/main.py'],
    pathex=['src'],
    binaries=_collect_pywin32_system32_binaries() + all_binaries,
    datas=(
        all_datas
        + collect_data_files('win32com')
        + [
            ('src/pdf_tsopy/translations', 'pdf_tsopy/translations'),
            ('assets', 'assets'),
            ('fonts', 'fonts'),
        ]
    ),
    hiddenimports=(
        all_hiddenimports
        + ['PyQt6.sip', 'PyQt6.QtSvg', 'twain']
        + collect_submodules('win32com')
        + collect_submodules('pdf_tsopy')  # FIX licensing: παιρνει ΟΛΑ τα pdf_tsopy modules, ακομα κι αν καποιο import ειναι δυναμικο
        + [
            'lxml',
            'lxml.etree',
            'lxml._elementpath',
            '_cffi_backend',
            'PIL._imaging',
            'pythoncom',
            'pywintypes',
            'pdf2docx',
            'docx',
            'pdfplumber',
            'openpyxl',
            'pptx',
            'pdf_tsopy.ui.update_dialog',
            'pdf_tsopy.ui.cve_dialog',
            'pdf_tsopy.ui.about_dialog',
            'pdf_tsopy.ui.scanner_dialog',
            'pdf_tsopy.ui.print_dialog',
            'pdf_tsopy.ui.activation_dialog',
            'pdf_tsopy.ui.donate_dialog',
            # --- ΝΕΑ: Κωδικός (Αν δεν μπουν εδώ, το built exe θα σκάσει
            # με ModuleNotFoundError όταν πατήσεις κλειδωμένο PDF,
            # γιατί το import γίνεται μέσα σε συνάρτηση) ---
            'pdf_tsopy.ui.dialogs_password',
            'pdf_tsopy.operations.security',
            # --- Μολύβι / Σχήματα + υπόλοιπα operations ---
            'pdf_tsopy.operations.draw',
            'pdf_tsopy.operations.annotate',
            'pdf_tsopy.operations.convert',
            'pdf_tsopy.operations.edit',
            'pdf_tsopy.operations.merge_everything',
            'pdf_tsopy.donation',
            'pdf_tsopy.licensing',
            'pdf_tsopy.operations.ocr',
            'pdf_tsopy.operations.fonts',
            'pdf_tsopy.user_fonts',
            'pdf_tsopy.ui.images_dialog',
            'pdf_tsopy.operations.speech',
            'pdf_tsopy.ui.reader',
            'pdf_tsopy.pymupdf_compat',
            'pdf_tsopy.operations.protect_perms',
            'pdf_tsopy.ui.encrypt_dialog',
            'pdf_tsopy.ui.tabs.tab_proteger',
            'edge_tts',
            'winsdk',
            'winsdk.windows.media.speechsynthesis',
            'winsdk.windows.storage.streams',
            'winsdk.windows.foundation',
            'winsdk.windows.foundation.collections',
            'winsdk.windows.media',
            'aiohttp',
            'certifi',
            'win32com',
            'win32com.client',
            'pythoncom',
            'pdf_tsopy.operations.image_edit',
            'pdf_tsopy.ui.page_number_dialog',
            'pdf_tsopy.operations.page_numbers',
            'pdf_tsopy.operations.merge_toc',
            'pdf_tsopy.operations.draw_ext',
            'pdf_tsopy.ocr_fix',
        ]
    ),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    console=False,  # FIX: κρυβει το μαυρο cmd παραθυρο πισω απο την εφαρμογη
    name='PDF-Tsopy',
    icon='assets/logo/PDF-by-tsopy.ico',
    version='version_info.txt',
    debug=False,
    bootloader_ignore_signals=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    splash=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='PDF-Tsopy',
)
