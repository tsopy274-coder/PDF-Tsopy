"""
get_ocr_models.py — Κατεβάζει ΜΙΑ φορά τα μοντέλα OCR (ελληνικά) στο venv του build.

Τρέξε το με την Python του build:
    C:\\venvs\\pdf312\\Scripts\\python.exe get_ocr_models.py

Μετά το build (Haris.spec) τα βάζει μόνο του μέσα στο PDF-Tsopy,
οπότε ο πελάτης δεν χρειάζεται internet ούτε Tesseract.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

import rapidocr

BASE = "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/"
FILES = {
    "PP-OCRv6_det_medium.onnx": (BASE + "PP-OCRv6/det/PP-OCRv6_det_medium.onnx",
                                 "92078b7355007ccfffcd4c8cd441a3afd4538904d06881b29a155e1e679907c2"),
    "el_PP-OCRv5_rec_mobile.onnx": (BASE + "PP-OCRv5/rec/el_PP-OCRv5_rec_mobile.onnx",
                                    "b4368bccd557123c702b7549fee6cd1e94b581337d1c9b65310f109131542b7f"),
}
DICT_NAME = "ppocrv5_el_dict.txt"

models = Path(rapidocr.__file__).parent / "models"
models.mkdir(parents=True, exist_ok=True)
print("Φάκελος μοντέλων:", models)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


ok = True
for name, (url, digest) in FILES.items():
    dest = models / name
    if dest.is_file() and sha256(dest) == digest:
        print("OK (υπάρχει)  ", name)
        continue
    print("Κατέβασμα     ", name, "...", flush=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PDF-Tsopy-build"})
        with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            got = 0
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                got += len(chunk)
                if total:
                    print(f"\r   {got * 100 // total:3d}%  ({got // (1 << 20)} / {total // (1 << 20)} MB)", end="", flush=True)
        print()
        if sha256(tmp) != digest:
            tmp.unlink(missing_ok=True)
            print("ΣΦΑΛΜΑ: λάθος checksum για", name)
            ok = False
            continue
        tmp.replace(dest)
        print("OK            ", name)
    except Exception as e:
        tmp.unlink(missing_ok=True)
        print("ΣΦΑΛΜΑ στο κατέβασμα του", name, "->", e)
        ok = False

# Λεξικό χαρακτήρων: βγαίνει από τα μεταδεδομένα του ελληνικού μοντέλου
rec = models / "el_PP-OCRv5_rec_mobile.onnx"
dict_path = models / DICT_NAME
if rec.is_file() and not dict_path.is_file():
    try:
        import onnxruntime as ort
        meta = ort.InferenceSession(str(rec), providers=["CPUExecutionProvider"]).get_modelmeta().custom_metadata_map
        chars = meta.get("character")
        if chars:
            dict_path.write_text(chars if chars.endswith("\n") else chars + "\n", encoding="utf-8")
            print("OK (φτιάχτηκε)", DICT_NAME)
        else:
            print("ΣΦΑΛΜΑ: το μοντέλο δεν έχει λίστα χαρακτήρων. Κλειδιά:", list(meta))
            ok = False
    except Exception as e:
        print("ΣΦΑΛΜΑ στη δημιουργία του", DICT_NAME, "->", e)
        ok = False

print()
for name in ("PP-OCRv6_det_medium.onnx", "el_PP-OCRv5_rec_mobile.onnx", DICT_NAME, "ch_ppocr_mobile_v2.0_cls_mobile.onnx"):
    print(("OK      " if (models / name).is_file() else "ΛΕΙΠΕΙ  ") + name)
    ok &= (models / name).is_file()
print()
print("Όλα έτοιμα." if ok else "Κάποια λείπουν: στείλε αυτή την έξοδο στο Claude.")
sys.exit(0 if ok else 1)
