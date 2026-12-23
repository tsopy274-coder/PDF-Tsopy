# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""operations/compare.py — Σύγκριση δύο εκδόσεων ενός εγγράφου PDF (κείμενο + οπτική).

Βήματα
------
1. Για κάθε σελίδα υπολογίζεται δακτυλικό αποτύπωμα κειμένου.
2. Οι σελίδες των δύο εγγράφων ευθυγραμμίζονται με difflib (έτσι μια σελίδα που προστέθηκε ή
   αφαιρέθηκε στη μέση δεν «μετατοπίζει» όλες τις επόμενες).
3. Κάθε ζεύγος σελίδων συγκρίνεται: λέξεις (προσθήκες/διαγραφές με θέσεις) και οπτικά
   (μικρογραφία σε γκρι, ποσοστό pixels που διαφέρουν).
Όλα γίνονται τοπικά· τίποτα δεν στέλνεται σε δίκτυο.
"""
from __future__ import annotations
import csv
import hashlib
import html
import io
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Callable

STATUS_SAME, STATUS_CHANGED, STATUS_VISUAL = "same", "changed", "visual"
STATUS_ADDED, STATUS_REMOVED = "added", "removed"
VISUAL_THRESHOLD_PCT = 0.5        # % pixels που διαφέρουν ώστε να θεωρηθεί οπτική αλλαγή
_THUMB_WIDTH = 160
_PIXEL_DELTA = 32


@dataclass
class PageDiff:
    status: str
    index_a: int | None = None          # δείκτης σελίδας στο έγγραφο A (από 0) ή None
    index_b: int | None = None
    words_added: int = 0                # λέξεις που υπάρχουν μόνο στο B
    words_removed: int = 0              # λέξεις που υπάρχουν μόνο στο A
    visual_pct: float = 0.0
    size_changed: bool = False
    rects_a: list = field(default_factory=list)   # (x0, y0, x1, y1) λέξεων που αφαιρέθηκαν (στο A)
    rects_b: list = field(default_factory=list)   # (x0, y0, x1, y1) λέξεων που προστέθηκαν (στο B)

    @property
    def differs(self) -> bool:
        return self.status != STATUS_SAME


# ── Καθαρός πυρήνας (χωρίς PyMuPDF) — εύκολα δοκιμάσιμος ─────────────────────

def fingerprint(words: list[str]) -> str:
    text = " ".join(w.strip().lower() for w in words if w.strip())
    return hashlib.md5(text.encode("utf-8")).hexdigest() if text else ""


def align_pages(fps_a: list[str], fps_b: list[str]) -> list[tuple[int | None, int | None]]:
    """Επιστρέφει ζεύγη (i, j): (i, None) = μόνο στο A, (None, j) = μόνο στο B."""
    pairs: list[tuple[int | None, int | None]] = []
    sm = SequenceMatcher(None, fps_a, fps_b, autojunk=False)
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        if tag == "equal":
            pairs += [(a0 + k, b0 + k) for k in range(a1 - a0)]
        elif tag == "delete":
            pairs += [(i, None) for i in range(a0, a1)]
        elif tag == "insert":
            pairs += [(None, j) for j in range(b0, b1)]
        else:   # replace: ζευγαρώνουμε θεσιακά, τα περισσευούμενα είναι προσθήκες/διαγραφές
            n = min(a1 - a0, b1 - b0)
            pairs += [(a0 + k, b0 + k) for k in range(n)]
            pairs += [(i, None) for i in range(a0 + n, a1)]
            pairs += [(None, j) for j in range(b0 + n, b1)]
    return pairs


def diff_words(words_a: list[str], words_b: list[str]):
    """Συγκρίνει δύο λίστες λέξεων. Επιστρέφει (δείκτες_διαγραμμένων_στο_A, δείκτες_νέων_στο_B)."""
    removed: list[int] = []
    added: list[int] = []
    sm = SequenceMatcher(None, words_a, words_b, autojunk=False)
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        if tag in ("delete", "replace"):
            removed += list(range(a0, a1))
        if tag in ("insert", "replace"):
            added += list(range(b0, b1))
    return removed, added


# ── Εξαγωγή δεδομένων από PyMuPDF ────────────────────────────────────────────

def _page_words(page) -> list[tuple]:
    """[(x0, y0, x1, y1, λέξη), ...] σε σειρά ανάγνωσης."""
    try:
        raw = page.get_text("words", sort=True)
    except TypeError:
        raw = sorted(page.get_text("words"), key=lambda w: (round(w[1]), w[0]))
    return [(w[0], w[1], w[2], w[3], str(w[4]).strip()) for w in raw if str(w[4]).strip()]


def _thumb(page):
    import pymupdf
    from PIL import Image
    zoom = _THUMB_WIDTH / max(page.rect.width, 1.0)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), colorspace=pymupdf.csGRAY, alpha=False)
    return Image.frombytes("L", (pix.width, pix.height), pix.samples)


def visual_difference_pct(page_a, page_b) -> float:
    """Ποσοστό (0–100) των pixels που διαφέρουν αισθητά, σε μικρογραφίες ίδιου μεγέθους."""
    from PIL import ImageChops
    a, b = _thumb(page_a), _thumb(page_b)
    if a.size != b.size:
        b = b.resize(a.size)
    diff = ImageChops.difference(a, b)
    hist = diff.histogram()
    return 100.0 * sum(hist[_PIXEL_DELTA + 1:]) / max(a.size[0] * a.size[1], 1)


def _analyze_pair(page_a, page_b, i: int, j: int) -> PageDiff:
    wa, wb = _page_words(page_a), _page_words(page_b)
    removed, added = diff_words([w[4] for w in wa], [w[4] for w in wb])
    d = PageDiff(STATUS_SAME, i, j, words_added=len(added), words_removed=len(removed))
    d.rects_a = [wa[k][:4] for k in removed]
    d.rects_b = [wb[k][:4] for k in added]
    d.size_changed = (abs(page_a.rect.width - page_b.rect.width) > 1.0
                      or abs(page_a.rect.height - page_b.rect.height) > 1.0)
    d.visual_pct = visual_difference_pct(page_a, page_b)
    if d.words_added or d.words_removed:
        d.status = STATUS_CHANGED
    elif d.visual_pct > VISUAL_THRESHOLD_PCT or d.size_changed:
        d.status = STATUS_VISUAL
    return d


def compare_documents(doc_a, doc_b,
                      progress_cb: Callable[[int, int, str], None] | None = None,
                      cancel_cb: Callable[[], bool] | None = None) -> list[PageDiff]:
    """Συγκρίνει δύο έγγραφα και επιστρέφει λίστα PageDiff με τη σειρά εμφάνισης.

    cancel_cb() → True: ρίχνει OcrCancelled (το ίδιο που χειρίζεται το νήμα εργασιών της εφαρμογής).
    """
    def _check():
        if cancel_cb is not None and cancel_cb():
            from pdf_tsopy.operations.ocr import OcrCancelled
            raise OcrCancelled()

    n_a, n_b = len(doc_a), len(doc_b)
    total = n_a + n_b + max(n_a, n_b)
    done = 0

    def _tick(msg: str):
        nonlocal done
        done += 1
        if progress_cb is not None:
            progress_cb(done, total, msg)

    fps_a, fps_b = [], []
    for i in range(n_a):
        _check()
        fps_a.append(fingerprint([w[4] for w in _page_words(doc_a[i])]))
        _tick(f"A {i + 1}/{n_a}")
    for j in range(n_b):
        _check()
        fps_b.append(fingerprint([w[4] for w in _page_words(doc_b[j])]))
        _tick(f"B {j + 1}/{n_b}")

    result: list[PageDiff] = []
    for i, j in align_pages(fps_a, fps_b):
        _check()
        if i is None:
            result.append(PageDiff(STATUS_ADDED, None, j))
        elif j is None:
            result.append(PageDiff(STATUS_REMOVED, i, None))
        else:
            result.append(_analyze_pair(doc_a[i], doc_b[j], i, j))
        _tick("…")
    return result


def summarize(diffs: list[PageDiff]) -> dict[str, int]:
    out = {STATUS_SAME: 0, STATUS_CHANGED: 0, STATUS_VISUAL: 0, STATUS_ADDED: 0, STATUS_REMOVED: 0}
    for d in diffs:
        out[d.status] += 1
    return out


# ── Αναφορά διαφορών ─────────────────────────────────────────────────────────

def _page_label(idx: int | None) -> str:
    return "—" if idx is None else str(idx + 1)


def report_rows(diffs: list[PageDiff], only_differences: bool = True) -> list[list[str]]:
    rows = []
    for d in diffs:
        if only_differences and not d.differs:
            continue
        rows.append([d.status, _page_label(d.index_a), _page_label(d.index_b),
                     str(d.words_added), str(d.words_removed), f"{d.visual_pct:.1f}"])
    return rows


def report_csv(diffs: list[PageDiff], headers: list[str], only_differences: bool = True) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(headers)
    w.writerows(report_rows(diffs, only_differences))
    return buf.getvalue()


def report_text(diffs: list[PageDiff], title: str, headers: list[str], labels: dict[str, str],
                only_differences: bool = True) -> str:
    rows = report_rows(diffs, only_differences)
    lines = [title, "=" * len(title), ""]
    lines.append(" | ".join(headers))
    for r in rows:
        lines.append(" | ".join([labels.get(r[0], r[0])] + r[1:]))
    return "\n".join(lines) + "\n"


def report_html(diffs: list[PageDiff], title: str, headers: list[str], labels: dict[str, str],
                only_differences: bool = True) -> str:
    esc = html.escape
    rows = report_rows(diffs, only_differences)
    colors = {STATUS_CHANGED: "#fff4cc", STATUS_VISUAL: "#e6f0ff",
              STATUS_ADDED: "#e3f7e3", STATUS_REMOVED: "#fde3e3"}
    body = "".join(
        f"<tr style=\"background:{colors.get(r[0], '#fff')}\"><td>{esc(labels.get(r[0], r[0]))}</td>"
        + "".join(f"<td>{esc(c)}</td>" for c in r[1:]) + "</tr>"
        for r in rows)
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    return (
        "<!DOCTYPE html><html><head><meta charset=\"utf-8\">"
        f"<title>{esc(title)}</title><style>body{{font-family:Segoe UI,Arial,sans-serif;margin:24px}}"
        "table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:4px 10px;text-align:left}"
        f"th{{background:#eee}}</style></head><body><h2>{esc(title)}</h2>"
        f"<table><tr>{head}</tr>{body}</table></body></html>")
