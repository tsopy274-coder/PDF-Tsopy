# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""
operations/edit_text.py — Διόρθωση κειμένου μέσα στο PDF
====================================================================
- list_text_blocks: τα κείμενα μιας σελίδας, με τις γραμμές τους όπως είναι στο έγγραφο
- replace_block_text: γράφει ξανά ΜΟΝΟ από την πρώτη λέξη που άλλαξε ως το τέλος της γραμμής της,
  στην ίδια γραμμή βάσης, με ίδια όψη (γραμματοσειρά, έντονα, μέγεθος, χρώμα).
  Αν δεν χωράει, στενεύει ελάχιστα και μετά περνάει λέξεις στην επόμενη γραμμή. Δεν χάνεται ποτέ κείμενο.
"""
from __future__ import annotations

import math
from collections import namedtuple
from difflib import SequenceMatcher

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

Style = namedtuple("Style", "font flags size color rise")
SOFT = 0.93     # τόσο στενεύει μια γραμμή πριν περάσει λέξη στην επόμενη
HARD = 0.55     # τόσο στενεύει όταν δεν υπάρχει άλλη γραμμή να πάει


def _require():
    if fitz is None:
        raise RuntimeError("PyMuPDF (fitz) is required")


def _read_line(ln):
    """{text, chars, styles, origin, dir, x0, x1, size}. Τα x μετριούνται πάνω στη φορά της γραμμής."""
    dx, dy = ln.get("dir", (1, 0))
    chars, styles = [], []
    base = None
    for sp in ln.get("spans", []):
        for ch in sp.get("chars", []):
            ox, oy = ch["origin"]
            if base is None and ch["c"].strip():
                base = (ox, oy)
            r = fitz.Rect(ch["bbox"])
            ends = [(px * dx + py * dy) for px in (r.x0, r.x1) for py in (r.y0, r.y1)]
            bx, by = base or (ox, oy)
            rise = round((ox - bx) * dy - (oy - by) * dx, 1)        # εκθέτες και δείκτες
            st = Style(sp.get("font", ""), sp.get("flags", 0), float(sp.get("size", 11)), sp.get("color", 0), rise)
            start = ox * dx + oy * dy
            if chars and chars[-1][0].strip() and ch["c"].strip() and start - chars[-1][2] > 0.2 * st.size:
                chars.append((" ", chars[-1][2], start, None))      # κενό που δεν γράφεται στο PDF
                styles.append(styles[-1])
            chars.append((ch["c"], start, max(ends), r))
            styles.append(st)
    while chars and not chars[-1][0].strip():
        chars.pop(); styles.pop()
    while chars and not chars[0][0].strip():
        chars.pop(0); styles.pop(0)
    if not chars:
        return None
    box = fitz.Rect(min(c[3].x0 for c in chars if c[3]), min(c[3].y0 for c in chars if c[3]),
                    max(c[3].x1 for c in chars if c[3]), max(c[3].y1 for c in chars if c[3]))
    return {"text": "".join(c[0] for c in chars), "chars": chars, "styles": styles, "origin": base, "dir": (dx, dy),
            "x0": chars[0][1], "x1": chars[-1][2], "box": box, "size": max(s.size for s in styles)}


def _page_blocks(page):
    out = []
    for b in page.get_text("rawdict").get("blocks", []):
        if b.get("type", 0) != 0:
            continue
        lines = [x for x in map(_read_line, b.get("lines", [])) if x]
        joined = lines[:1]
        for ln in lines[1:]:                     # μια πρόταση που αρχίζει με μεγαλύτερο κενό στην ίδια γραμμή
            if _next_to(joined[-1], ln, 1.2):
                _join(joined[-1], ln)
            else:
                joined.append(ln)
        if joined:
            out.append(joined)
    out = _rejoin(out)
    return [((min(ln["box"].x0 for ln in ls), min(ln["box"].y0 for ln in ls),
              max(ln["box"].x1 for ln in ls), max(ln["box"].y1 for ln in ls)), ls) for ls in out]


def _next_to(a, b, gap):
    return (a["dir"] == b["dir"] == (1.0, 0.0) and abs(a["origin"][1] - b["origin"][1]) < .5
            and -.1 * a["size"] <= b["x0"] - a["x1"] < gap * a["size"])


def _join(a, b):
    a["chars"] += [(" ", a["x1"], b["x0"], None)] + b["chars"]
    a["styles"] += [a["styles"][-1]] + b["styles"]
    a["text"] += " " + b["text"]
    a["x1"], a["box"], a["size"] = b["x1"], a["box"] | b["box"], max(a["size"], b["size"])


def _rejoin(blocks):
    """Μια προηγούμενη διόρθωση γράφεται στο τέλος του αρχείου: την ξαναβάζει στη γραμμή και στην παράγραφό της."""
    out = []
    for lines in blocks:
        first, home = lines[0], None
        for ls in out:
            for i, ln in enumerate(ls):
                if _next_to(ln, first, .6):
                    _join(ln, first)
                    ls[i + 1:i + 1] = lines[1:]
                    home = ls
                    break
                if (i and ls[i - 1]["dir"] == first["dir"] == ln["dir"] == (1.0, 0.0)
                        and ls[i - 1]["origin"][1] + 1 < first["origin"][1] < ln["origin"][1] - 1
                        and abs(first["x0"] - min(ls[i - 1]["x0"], ln["x0"])) < 3 * first["size"]):
                    ls[i:i] = lines
                    home = ls
                    break
            if home:
                break
        if not home:
            out.append(lines)
    for ls in out:
        if all(ln["dir"] == (1.0, 0.0) for ln in ls):
            ls.sort(key=lambda ln: (round(ln["origin"][1]), ln["x0"]))
    return out


def list_text_blocks(doc, page_index):
    """Επιστρέφει blocks: [{index, rect, text, fontsize, font, color, lines}]"""
    _require()
    out = []
    for i, (bbox, lines) in enumerate(_page_blocks(doc[page_index])):
        n = {}
        for ln in lines:
            for s in ln["styles"]:
                n[s] = n.get(s, 0) + 1
        main = max(n, key=n.get)
        out.append({"index": i, "rect": tuple(bbox), "text": "\n".join(ln["text"] for ln in lines),
                    "fontsize": round(main.size, 1), "font": main.font, "color": int(main.color), "lines": lines})
    return out


def _color_to_rgb(color_int):
    return tuple((int(color_int) >> k & 255) / 255.0 for k in (16, 8, 0))


def _find_greek_font():
    """Βρίσκει γραμματοσειρά με ελληνικά (Unicode TTF) στο σύστημα."""
    import os
    candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ]
    return next((c for c in candidates if os.path.exists(c)), None)


class _Fonts:
    """Η γραμματοσειρά για κάθε κομμάτι, με αυτή τη σειρά: η επιλογή του χρήστη, η ίδια η γραμματοσειρά του PDF
    (αν έχει όλα τα γράμματα), η ίδια από τον υπολογιστή, αλλιώς όποια έχει τα πιο κοντινά πλάτη γραμμάτων."""

    def __init__(self, page=None, lines=()):
        self.cache, self.user, self.page = {}, None, page
        self.widths, self.inside = {}, None
        for ln in lines:                         # πόσο φαρδύ είναι κάθε γράμμα στο έγγραφο
            if ln["dir"] == (1.0, 0.0):
                for c, st in zip(ln["chars"], ln["styles"]):
                    if c[3] is not None and c[0].isalnum() and st.size:
                        self.widths.setdefault((st.font, st.flags), {})[c[0]] = c[3].width / st.size
        try:
            from pdf_tsopy.user_fonts import get_user_font
            self.user = get_user_font()
        except Exception:
            pass

    def get(self, style, text):
        key = (style.font, style.flags, "".join(sorted(set(text))))
        if key not in self.cache:
            self.cache[key] = self._find(style, text)
        return self.cache[key]

    @staticmethod
    def _covers(font, text):
        return all(c.isspace() or font.has_glyph(ord(c)) for c in text)

    def _error(self, font, style):
        """Μέση διαφορά πλάτους από τα γράμματα του εγγράφου (None αν δεν αρκούν για σύγκριση)."""
        seen = {c: w for c, w in self.widths.get((style.font, style.flags), {}).items() if font.has_glyph(ord(c))}
        if len(seen) < 3:
            return None
        return sum(abs(font.glyph_advance(ord(c)) - w) for c, w in seen.items()) / len(seen)

    def _embedded(self, style, text):
        if self.page is None:
            return None
        plain = lambda n: "".join(c for c in n.split("+")[-1].lower() if c.isalnum())
        if self.inside is None:
            self.inside = []
            for f in self.page.get_fonts(full=True):
                try:
                    buf = self.page.parent.extract_font(f[0])[3]
                    if buf:
                        self.inside.append((plain(f[3]), f"tsopy_x{f[0]}", buf, fitz.Font(fontbuffer=buf)))
                except Exception:
                    pass
        for name, ref, buf, font in self.inside:
            if name != plain(style.font) or not self._covers(font, text):
                continue
            err = self._error(font, style)
            if err is None or err > .01:         # άλλη κωδικοποίηση: τα γράμματα θα έβγαιναν λάθος
                continue
            try:                                 # δοκιμή σε πρόχειρη σελίδα: διαβάζεται σωστά;
                with fitz.open() as d:
                    t = d.new_page(width=4000)
                    t.insert_font(fontname=ref, fontbuffer=buf)
                    t.insert_text((20, 50), text, fontname=ref, fontsize=10)
                    got = t.get_text()
                    if "".join(got.split()) != "".join(text.split()):
                        continue
                # όπου το κενό διαβάζεται ως «μη διασπώμενο», οι λέξεις γράφονται μία μία, για να δουλεύει η αναζήτηση
                return font, {"fontname": ref, "buffer": buf, "words": "\xa0" in got and "\xa0" not in text}
            except Exception:
                continue
        return None

    def _installed(self, style, text):
        from pdf_tsopy.operations import font_match as fm
        bold, italic, serif, mono = fm._style({"font": style.font, "flags": style.flags})
        low = style.font.lower()
        if "sans" in low or "gothic" in low:     # πολλά PDF δηλώνουν λάθος ότι έχουν πατούρες
            serif = False
        det = fm.DetectedFont(style.font, fm.normalize_family(style.font), style.size, (0, 0, 0), bold, italic, serif, mono)
        if fm.family_variant(style.font, bold, italic, text):
            return fm.match_font(det, text)
        best = None
        for key in dict.fromkeys(fm._ALIASES.get(det.key, ()) + sum(fm._FALLBACK.values(), ()) + ("calibri", "verdana", "cambria")):
            cands = [e for e in fm.font_catalog() if e.key == key and fm.covers(e, text)]
            if not cands:
                continue
            e = min(cands, key=lambda c: (c.bold != bold) * 2 + (c.italic != italic))
            err = self._error(fm._open_font(e.path), style)
            if err is None:
                break
            err += .02 * ((e.bold != bold) + (e.italic != italic)) + (.004 if e.serif != serif else 0)
            if best is None or err < best[0]:
                best = (err, e)
        return best[1] if best else fm.match_font(det, text)

    def _find(self, style, text):
        path = None
        try:
            if self.user and self._covers(fitz.Font(fontfile=self.user), text):
                path = self.user
            if not path:
                same = self._embedded(style, text)
                if same:
                    return same
                entry = self._installed(style, text)
                path = entry.path if entry else None
        except Exception:
            path = None
        path = path or _find_greek_font()
        if not path:
            return fitz.Font("helv"), {"fontname": "helv"}
        try:
            from pdf_tsopy.user_fonts import pdf_font_name
            name = pdf_font_name(path)
        except Exception:
            name = "greekfont"
        return fitz.Font(fontfile=path), {"fontname": name, "fontfile": path}


def _runs(text, styles):
    """Συνεχόμενα κομμάτια με ίδια όψη."""
    out = []
    for c, s in zip(text, styles):
        if out and out[-1][1] == s:
            out[-1][0] += c
        else:
            out.append([c, s])
    return out


def _width(fonts, text, styles):
    return sum(fonts.get(s, t)[0].text_length(t, fontsize=s.size) for t, s in _runs(text, styles))


def _carry_styles(old, old_styles, new):
    """Κάθε χαρακτήρας του νέου κειμένου παίρνει την όψη που είχε εκεί το παλιό."""
    out = [None] * len(new)
    a = 0
    while a < min(len(old), len(new)) and old[a] == new[a]:
        out[a] = old_styles[a]; a += 1
    z = 0
    while z < min(len(old), len(new)) - a and old[-1 - z] == new[-1 - z]:
        out[-1 - z] = old_styles[-1 - z]; z += 1
    mo, mn = old[a:len(old) - z], new[a:len(new) - z]
    if mo and mn and len(mo) * len(mn) < 4_000_000:
        for i, j, k in SequenceMatcher(None, mo, mn, autojunk=False).get_matching_blocks():
            for q in range(k):
                out[a + j + q] = old_styles[a + i + q]
        first = old_styles[a]                    # αντικατάσταση: η όψη αυτού που έφυγε
        for q in range(a, len(new) - z):
            if out[q] is None:
                out[q] = first
            else:
                first = out[q]
    last = next((s for s in out if s), old_styles[0])
    for q, s in enumerate(out):
        if s is None:
            out[q] = last
        else:
            last = s
    return out


def _split(text, styles, fits):
    """(χωράει, περισσεύει), κομμένο σε κενό. Κρατάει τουλάχιστον μία λέξη."""
    cut = len(text)
    while True:
        cut = text.rfind(" ", 0, cut)
        if cut <= 0:
            cut = text.find(" ")
            if cut <= 0:
                return (text, styles), ("", [])
            break
        if fits(text[:cut], styles[:cut]):
            break
    return (text[:cut], styles[:cut]), (text[cut + 1:], styles[cut + 1:])


def _free_edge(page, ln, others, rules):
    """Ως πού μπορεί να φτάσει μια γραμμή που δεν ανήκει σε παράγραφο: η στήλη, μια λεζάντα δίπλα, γραμμή πίνακα."""
    if ln["dir"] != (1.0, 0.0):
        return ln["x1"]
    y, right = ln["origin"][1], ln["x1"]
    w = page.cropbox.width if page.rotation % 180 == 0 else page.rect.height
    column = max([o["x1"] for o in others if o["dir"] == ln["dir"] and o["x0"] <= right] + [0])
    limit = column if column > right else w - min(max(ln["x0"], 12), 40)
    for o in others:
        if o["dir"] == ln["dir"] and abs(o["origin"][1] - y) < ln["size"] and o["x0"] >= right - 1:
            limit = min(limit, o["x0"] - 0.4 * ln["size"])
    for r in rules:
        if r.y0 <= y - 1 <= r.y1 and r.x0 >= right - 1:
            limit = min(limit, r.x0 - 2)
    return max(limit, right)


def _vertical_rules(page):
    try:
        return [d["rect"] for d in page.get_drawings() if d["rect"].width < 2 or d["type"] == "s"]
    except Exception:
        return []


def _is_hidden(page, rects):
    """Αόρατο κείμενο OCR πάνω από σκαναρισμένη εικόνα."""
    try:
        for t in page.get_texttrace():
            if t.get("type") == 3 and any(fitz.Rect(t["bbox"]).intersects(r) for r in rects):
                return True
    except Exception:
        pass
    return False


def _erase(page, removed):
    """Σβήνει ακριβώς αυτούς τους χαρακτήρες. Φόντο, εικόνες, γραμμές και σύνδεσμοι μένουν."""
    boxes = [c[3] for ln, chars in removed for c in chars if c[3] is not None and not c[3].is_empty]
    if not boxes:
        return
    links = page.get_links()
    if _is_hidden(page, boxes):
        for ln, chars in removed:                # σκαναρισμένη σελίδα: σβήνει και τα εικονοστοιχεία
            r = fitz.Rect()
            for c in chars:
                if c[3] is not None:
                    r |= c[3]
            page.add_redact_annot(r + (-1, -1, 1, 1), fill=(1, 1, 1))
        page.apply_redactions()
    else:
        for ln, chars in removed:                # μια λεπτή λωρίδα μέσα σε κάθε γράμμα: δεν αγγίζει τα διπλανά και τις κοντινές γραμμές
            for c in chars:
                r = c[3]
                if r is None or r.is_empty:
                    continue
                m = r + (r.width * .3, r.height * .35, -r.width * .3, -r.height * .35)
                if ln["dir"] == (1.0, 0.0):
                    y = min(max(ln["origin"][1] - .3 * ln["size"], r.y0 + .2 * r.height), r.y1 - .2 * r.height)
                    m.y0, m.y1 = y - .25, y + .25
                page.add_redact_annot(m, fill=False, cross_out=False)
        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE)
    kept = [(k["kind"], tuple(k["from"])) for k in page.get_links()]
    for k in links:
        if (k["kind"], tuple(k["from"])) not in kept:
            try:
                page.insert_link({a: b for a, b in k.items() if a not in ("xref", "id")})
            except Exception:
                pass


def _write(page, at, text, kw, look):
    try:
        if "buffer" in kw:                       # μετά το σβήσιμο, γιατί καθαρίζει τις γραμματοσειρές της σελίδας
            page.insert_font(fontname=kw["fontname"], fontbuffer=kw["buffer"])
        page.insert_text(at, text, fontname=kw["fontname"], fontfile=kw.get("fontfile"), **look)
    except Exception:                            # το παλιό κείμενο έχει ήδη σβηστεί: το νέο πρέπει να γραφτεί
        page.insert_text(at, text, fontname="greekfont", fontfile=_find_greek_font(), **look)


def replace_block_text(doc, page_index, block, new_text, fontsize=None, color_rgb=None):
    """Αλλάζει το κείμενο ενός block (από τη list_text_blocks). Οι αλλαγές γραμμής του new_text κρατιούνται."""
    _require()
    page = doc[page_index]
    blocks = _page_blocks(page)
    lines = block.get("lines")
    if not lines:
        lines = min(blocks, key=lambda b: sum(abs(p - q) for p, q in zip(b[0], block["rect"])))[1]
    mine = {(ln["origin"], ln["text"]) for ln in lines}
    others = [ln for _, ls in blocks for ln in ls if (ln["origin"], ln["text"]) not in mine]
    fonts = _Fonts(page, [ln for _, ls in blocks for ln in ls])

    scale = 1.0
    if fontsize and abs(float(fontsize) - float(block.get("fontsize", fontsize))) > 0.05:
        scale = float(fontsize) / float(block["fontsize"])

    old_text = "\n".join(ln["text"] for ln in lines)
    old_styles = []
    for ln in lines:
        old_styles += ln["styles"] + [ln["styles"][-1]]
    new_text = "\n".join(" ".join(x.split(" ")).rstrip() for x in new_text.replace("\r", "").replace("\t", " ").split("\n")).strip("\n")
    styles = _carry_styles(old_text, old_styles[:-1], new_text)
    todo, at = [], 0
    for t in new_text.split("\n"):
        todo.append((t, styles[at:at + len(t)]))
        at += len(t) + 1

    right = max(ln["x1"] for ln in lines)
    rules = _vertical_rules(page)
    last = lines[-1]
    ys = [b["origin"][1] - a["origin"][1] for a, b in zip(lines, lines[1:]) if b["origin"][1] - a["origin"][1] > 1]
    pitch = min(ys) if ys else last["size"] * 1.2
    left = min(ln["x0"] for ln in lines)

    def place(j):
        """Αρχή, φορά και αριστερή άκρη της γραμμής j. Μετά την τελευταία, συνεχίζει από κάτω."""
        if j < len(lines):
            return lines[j]["origin"], lines[j]["dir"], lines[j]["x0"]
        dx, dy = last["dir"]
        k = (j - len(lines) + 1) * pitch * scale
        back = last["x0"] - left if (dx, dy) == (1.0, 0.0) else 0
        ox, oy = last["origin"]
        return (ox - back * dx - k * dy, oy - back * dy + k * dx), (dx, dy), last["x0"] - back

    def below_free(j):
        (ox, oy), d, x = place(j)
        if d != (1.0, 0.0):
            return False
        height = page.cropbox.height if page.rotation % 180 == 0 else page.rect.width
        band = fitz.Rect(x, oy - last["size"] * .7, right, oy + last["size"] * .2)
        return band.y1 < height and not any(
            o["dir"] == d and o["x0"] < band.x1 and o["x1"] > band.x0 and band.y0 < o["origin"][1] < band.y1 + o["size"] * .7
            for o in others)

    def flows(j):
        """Η γραμμή j συνεχίζει στην επόμενη της ίδιας παραγράφου;"""
        a, b = lines[j], lines[j + 1]
        return (a["dir"] == b["dir"] == (1.0, 0.0) and b["origin"][1] - a["origin"][1] > a["size"] * .5
                and abs(b["x0"] - a["x0"]) < 3 * a["size"] and a["x1"] > right - .15 * (right - left))

    removed, writes = [], []
    j = 0
    while j < len(todo):
        text, sts = todo[j]
        old = lines[j] if j < len(lines) else None
        if old and text == old["text"] and scale == 1.0 and color_rgb is None:
            j += 1
            continue
        origin, d, x0 = place(j)
        sts = [s._replace(size=s.size * scale, rise=s.rise * scale) for s in sts]
        keep, fit = 0, 1.0
        if old:
            if scale == 1.0 and color_rgb is None:       # η αρχή της γραμμής που δεν άλλαξε μένει ανέγγιχτη
                n = 0
                while n < min(len(text), len(old["text"])) and text[n] == old["text"][n]:
                    n += 1
                whole = (n == len(text) or text[n] == " ") and (n == len(old["text"]) or old["text"][n] == " ")
                keep = n if whole else text.rfind(" ", 0, n) + 1
            m = _width(fonts, old["text"][keep:], old["styles"][keep:])
            if m > 0 and keep < len(old["text"]):        # η νέα γραμματοσειρά στο πλάτος της παλιάς
                fit = min(1.12, max(.88, (old["x1"] - old["chars"][keep][1]) / m))
            start = old["chars"][keep][1] if keep < len(old["chars"]) else old["x1"]
        else:
            start = x0
        edge = right
        if old and not (j + 1 < len(lines) and flows(j)) and not (j and flows(j - 1)):
            edge = _free_edge(page, old, others + [x for x in lines if x is not old], rules)
        for o in others + lines:                 # κείμενο δίπλα στην ίδια γραμμή
            if old and o is not old and o["dir"] == d and abs(o["origin"][1] - origin[1]) < .5 * old["size"] and o["x0"] >= old["x1"] - 1:
                edge = min(edge, max(old["x1"], o["x0"] - .3 * old["size"]))
        room = max(edge, x0 + 20) - start + .5
        tail, tst = text[keep:], sts[keep:]
        size_of = lambda t, s: _width(fonts, t, s) * fit
        w = size_of(tail, tst)
        squeeze = 1.0
        if w > room:
            squeeze = room / w
            spill = (j + 1 < len(lines) and flows(j)) or (j + 1 >= len(lines) and j + 1 == len(todo) and below_free(j + 1))
            if j + 1 < len(todo) and j + 1 >= len(lines):
                spill = True
            if len(todo) < len(lines) and j + 1 == len(todo):    # ο χρήστης ένωσε γραμμές: υπάρχει χώρος από κάτω
                spill = True
            if squeeze < SOFT and spill and " " in tail:
                (tail, tst), (rest, rst) = _split(tail, tst, lambda t, s: size_of(t, s) * SOFT <= room)
                if rest:
                    rst = [s._replace(size=s.size / scale, rise=s.rise / scale) for s in rst]
                    if j + 1 < len(todo) and (j + 1 >= len(lines) or flows(j)):
                        nt, ns = todo[j + 1]
                        todo[j + 1] = (rest + (" " + nt if nt else ""), rst + ([rst[-1]] + ns if nt else []))
                    else:
                        todo.insert(j + 1, (rest, rst))
                w = size_of(tail, tst)
                squeeze = min(1.0, room / w) if w else 1.0
            if squeeze < HARD:                   # δεν υπάρχει πουθενά χώρος: μικραίνουν και τα γράμματα
                tst = [s._replace(size=s.size * squeeze / HARD, rise=s.rise * squeeze / HARD) for s in tst]
                squeeze = HARD
        if old:
            removed.append((old, old["chars"][keep:]))
        shift = start - x0
        writes.append(((origin[0] + shift * d[0], origin[1] + shift * d[1]), d, tail, tst, fit * squeeze))
        j += 1
    for ln in lines[len(todo):]:
        removed.append((ln, ln["chars"]))

    _erase(page, removed)
    for origin, (dx, dy), text, sts, k in writes:
        pt = fitz.Point(origin)
        mat = fitz.Matrix(k, 0, 0, 1, 0, 0) * fitz.Matrix(math.degrees(math.atan2(-dy, dx)))
        x = 0.0
        for t, s in _runs(text, sts):
            font, kw = fonts.get(s, t)
            if t.strip():
                look = {"fontsize": s.size, "color": color_rgb or _color_to_rgb(s.color), "morph": (pt, mat)}
                step = 0.0
                for bit in (t.split(" ") if kw.get("words") else [t]):
                    if bit:
                        _write(page, pt + (x + step, -s.rise), bit, kw, look)
                    step += font.text_length(bit + " ", fontsize=s.size)
            x += font.text_length(t, fontsize=s.size)
    return True
