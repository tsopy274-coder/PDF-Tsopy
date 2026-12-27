# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""PDF → Excel: όλο το κείμενο της σελίδας σε κελιά, στη θέση που έχει στο έγγραφο.

Πίνακες με πλαίσιο διαβάζονται από τις γραμμές τους. Όλα τα άλλα (πίνακες χωρίς κάθετες γραμμές, στοιχεία
τιμολογίου, σύνολα) χωρίζονται σε στήλες από τα κενά τους. Οι αριθμοί γράφονται ως αριθμοί, για να αθροίζονται.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

CELL_LIMIT = 32000


@dataclass
class Item:
    text: str
    x0: float
    x1: float
    y: float
    size: float = 11
    bold: bool = False
    italic: bool = False
    color: int = 0
    fill: str | None = None
    col: int | None = None       # γνωστή στήλη (πίνακας με πλαίσιο)


@dataclass
class Row:
    y: float
    items: list = field(default_factory=list)
    table: int | None = None
    bottom: float = 0


# ── αριθμοί ────────────────────────────────────────────────────────────────
_NUM = re.compile(r"^([-+−]?)\s*([€$£]?)\s*(\d[\d.,]*)\s*(€|EUR|\$|£|%)?$")


def decimal_mark(texts) -> str | None:
    """Ποιο σύμβολο χωρίζει τα δεκαδικά σε αυτό το έγγραφο (από τους ξεκάθαρους αριθμούς)."""
    votes = {".": 0, ",": 0}
    for t in texts:
        m = _NUM.match(t.strip())
        n = m and m[3]
        if not n:
            continue
        a, b = n.rfind("."), n.rfind(",")
        if a >= 0 and b >= 0:
            votes["." if a > b else ","] += 3
        elif (a >= 0) != (b >= 0):
            s = "." if a >= 0 else ","
            if n.count(s) > 1:
                votes["," if s == "." else "."] += 3
            elif len(n) - n.rfind(s) - 1 != 3:
                votes[s] += 1
    if votes["."] == votes[","]:
        return None
    return max(votes, key=votes.get)


def to_number(text: str, mark: str | None):
    """(τιμή, μορφή κελιού) ή None. Ό,τι δεν είναι σίγουρα ποσό ή πλήθος μένει κείμενο (ΑΦΜ, τηλέφωνα, κωδικοί)."""
    m = _NUM.match(text.strip())
    if not m:
        return None
    sign, before, n, after = m.groups()
    unit = after or before
    if n[-1] in ".,":
        return None
    dots, commas = n.count("."), n.count(",")
    if dots and commas:
        dec = "." if n.rfind(".") > n.rfind(",") else ","
    elif dots + commas == 0:
        dec = None
    else:
        s = "." if dots else ","
        tail = len(n) - n.rfind(s) - 1
        if dots + commas > 1:
            dec = "," if s == "." else "."
        elif tail != 3 or n.startswith("0"):
            dec = s
        elif mark:                       # 1.240: χιλιάδες ή δεκαδικά; Το λένε οι άλλοι αριθμοί
            dec = mark
        elif unit and unit != "%":
            dec = "," if s == "." else "."
        else:
            return None
    whole, _, frac = n.partition(dec) if dec and dec in n else (n, "", "")
    if any(c in frac for c in ".,"):
        return None
    groups = re.split(r"[.,]", whole)
    if len(groups) > 1 and not (1 <= len(groups[0]) <= 3 and all(len(g) == 3 for g in groups[1:])):
        return None
    digits = "".join(groups)
    if len(digits) > 1 and digits.startswith("0"):
        return None
    if not frac and len(groups) == 1 and not unit and len(digits) > 7:
        return None
    if len(digits) + len(frac) > 15:
        return None
    value = float(f"{digits}.{frac}") if frac else int(digits)
    value = -value if sign in ("-", "−") else value
    shape = ("#,##0" if len(groups) > 1 or (unit and unit != "%") else "0") + ("." + "0" * len(frac) if frac else "")
    if unit == "%":
        return value / 100, "0" + ("." + "0" * len(frac) if frac else "") + "%"
    if unit:
        shape = f'{shape} "{unit}"' if after else f'"{unit}"{shape}'
    return value, shape


# ── ανάγνωση σελίδας ───────────────────────────────────────────────────────
def _fills(page):
    out = []
    try:
        for d in page.get_drawings():
            c, r = d.get("fill"), d["rect"]
            if c is not None and r.width > 8 and r.height > 5 and (d.get("fill_opacity") or 1) > .3:
                out.append((r, "%02X%02X%02X" % tuple(round(v * 255) for v in c)))
    except Exception:
        pass
    return out


def _rules(page):
    """Κάθετες γραμμές: χωρίζουν στήλες όσο κοντά κι αν είναι τα κείμενα."""
    out = []
    try:
        for d in page.get_drawings():
            for it in d["items"]:
                if it[0] == "l" and abs(it[1].x - it[2].x) < 1:
                    out.append((it[1].x, min(it[1].y, it[2].y), max(it[1].y, it[2].y)))
                elif it[0] == "re" and it[1].width < 2:
                    out.append((it[1].x0, it[1].y0, it[1].y1))
    except Exception:
        pass
    return [r for r in out if r[2] - r[1] > 6]


def read_items(page) -> list[Item]:
    """Κομμάτια κειμένου: λέξεις στη σειρά, κομμένες όπου το κενό είναι μεγάλο."""
    words, turned = [], []
    for b in page.get_text("rawdict").get("blocks", []):
        for ln in b.get("lines", []) if b.get("type") == 0 else []:
            flat = abs(ln["dir"][0] - 1) < .01
            cur = None
            for sp in ln["spans"]:
                name = sp.get("font", "").lower()
                bold = bool(sp.get("flags", 0) & 16) or "bold" in name
                italic = bool(sp.get("flags", 0) & 2) or "italic" in name or "oblique" in name
                for ch in sp["chars"]:
                    if not ch["c"].strip():
                        cur = None
                        continue
                    x0, _, x1, _ = ch["bbox"]
                    if cur is None or (flat and x0 - cur.x1 > .2 * sp["size"]):
                        cur = Item("", x0, x1, ch["origin"][1], sp["size"], bold, italic, sp.get("color", 0))
                        (words if flat else turned).append(cur)
                    cur.text += ch["c"]
                    cur.x1 = max(cur.x1, x1)
                    cur.x0 = min(cur.x0, x0)
            if not flat and ln["spans"]:         # γυρισμένο κείμενο: ολόκληρη η γραμμή σε ένα κελί
                mine = []
                while turned and turned[-1] is not None:
                    mine.append(turned.pop())
                if mine:
                    mine.reverse()
                    mine[0].text = " ".join(w.text for w in mine)
                    turned += [mine[0], None]
    seen, unique = set(), []
    for w in words:                              # ψεύτικα έντονα: το ίδιο κείμενο γραμμένο δύο φορές
        k = (w.text, round(w.x0 / 1.5), round(w.y / 1.5))
        if k not in seen:
            seen.add(k)
            unique.append(w)
    rules = _rules(page)
    out = []
    for row in group_rows(unique):
        cur = None
        for w in sorted(row.items, key=lambda w: w.x0):
            size = min(w.size, cur.size) if cur else 0
            if cur is None or w.x0 - cur.x1 > 1.15 * size or any(
                    cur.x1 - 1 <= x <= w.x0 + 1 and a <= w.y - .2 * w.size <= b for x, a, b in rules):
                cur = w
                out.append(cur)
            else:
                cur.text += ("" if w.x0 - cur.x1 < .12 * size else " ") + w.text
                cur.x1 = max(cur.x1, w.x1)
                cur.bold, cur.italic = cur.bold and w.bold, cur.italic and w.italic
    out += [t for t in turned if t is not None]
    fills = _fills(page)
    for it in out:
        for r, c in fills:                       # το τελευταίο που ζωγραφίστηκε είναι αυτό που φαίνεται
            if r.x0 - 1 <= (it.x0 + it.x1) / 2 <= r.x1 + 1 and r.y0 <= it.y - .3 * it.size <= r.y1:
                it.fill = c
    return out


def group_rows(items) -> list[Row]:
    rows: list[Row] = []
    for w in sorted(items, key=lambda w: (w.y, w.x0)):
        near = next((r for r in reversed(rows[-4:]) if abs(r.y - w.y) < .35 * min(w.size, r.items[0].size)), None)
        if near:
            near.items.append(w)
        else:
            rows.append(Row(w.y, [w]))
    for r in rows:
        r.items.sort(key=lambda w: w.x0)
        r.bottom = r.y
    return rows


# ── στήλες ─────────────────────────────────────────────────────────────────
def _merge(spans):
    out = []
    for a, b in sorted(spans):
        if out and a < out[-1][1] - .5:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _index(cols, it):
    return max(range(len(cols)), key=lambda k: min(cols[k][1], it.x1) - max(cols[k][0], it.x0))


def _fits(rows, cols):
    return all(len({_index(cols, it) for it in r.items}) == len(r.items) for r in rows)


def _zones(rows):
    """Συνεχόμενες γραμμές με τις ίδιες στήλες."""
    gaps = sorted(b.y - a.y for a, b in zip(rows, rows[1:]) if b.y - a.y > 1)
    pitch = gaps[len(gaps) // 2] if gaps else 14
    zones = []
    for r in rows:
        z = zones[-1] if zones else None
        if z and r.table is None and z["table"] is None:
            multi = [x for x in z["rows"] + [r] if len(x.items) > 1]
            cols = _merge([(it.x0, it.x1) for x in multi for it in x.items])
            most = max((len(x.items) for x in z["rows"]), default=1)
            jump = r.y - z["rows"][-1].bottom > 1.6 * pitch and len(r.items) > 1 and most > 1 and len(r.items) != most
            if len(r.items) > 1 and z["cols"] and len(cols) > max(most, len(r.items)):      # άλλη διάταξη, όχι κενά κελιά
                hits = sum(any(min(c[1], it.x1) > max(c[0], it.x0) for c in z["cols"]) for it in r.items)
                jump = jump or hits < len(r.items) / 2
            if not jump and (len(r.items) < 2 or _fits(multi, cols)):
                z["rows"].append(r)
                z["cols"] = cols
                continue
        elif z and r.table is not None and z["table"] == r.table:
            z["rows"].append(r)
            continue
        cols = _merge([(it.x0, it.x1) for it in r.items]) if len(r.items) > 1 and r.table is None else []
        zones.append({"rows": [r], "cols": cols, "table": r.table})
    return zones


def _align(cols, grid):
    """Αντιστοιχεί τις στήλες μιας περιοχής στις στήλες του φύλλου, με τη σειρά τους."""
    n, m = len(cols), len(grid)
    if n == m:
        return list(range(n))

    def score(c, g):
        near = min(abs(c[0] - g[0]), abs(c[1] - g[1]), abs(sum(c) - sum(g)) / 2)
        return max(0, min(c[1], g[1]) - max(c[0], g[0])) / max(1, min(c[1] - c[0], g[1] - g[0])) - near / 60

    best = {(0, k): (0.0, []) for k in range(m + 1)}
    for i in range(1, n + 1):
        for k in range(i, m + 1):
            opts = []
            if (i, k - 1) in best:
                opts.append(best[i, k - 1])
            if (i - 1, k - 1) in best:
                s, p = best[i - 1, k - 1]
                opts.append((s + score(cols[i - 1], grid[k - 1]), p + [k - 1]))
            if opts:
                best[i, k] = max(opts, key=lambda o: o[0])
    return best[n, m][1]


def _place(zones):
    """Δίνει σε κάθε κομμάτι τη στήλη του. Επιστρέφει το πλέγμα [(x0, x1)]."""
    main = max(zones, key=lambda z: (len(z["cols"]), len(z["rows"])), default=None)
    grid = [tuple(c) for c in main["cols"]] if main and main["cols"] else []
    for z in zones:
        where = _align(z["cols"], grid) if z["cols"] else []
        for r in z["rows"]:
            for it in r.items:
                if it.col is not None:
                    it.col = where[it.col]
                elif len(r.items) > 1:
                    it.col = where[_index(z["cols"], it)]
                elif not grid or it.x0 <= grid[0][0] + 2 * it.size:
                    it.col = 0
                else:
                    it.col = min(range(len(grid)), key=lambda k: min(abs(it.x0 - grid[k][0]), abs(it.x1 - grid[k][1])))
    return grid


def framed_tables(plumb_page):
    """[(bbox, στήλες, γραμμές κελιών)] για πίνακες με πλήρες πλαίσιο."""
    out = []
    ox, oy = plumb_page.bbox[0], plumb_page.bbox[1]
    for t in plumb_page.find_tables():
        data = [["" if c is None else str(c) for c in row] for row in t.extract()]
        cols = max((len(r) for r in data), default=0)
        filled = sum(1 for r in data for c in r if c.strip())
        if cols < 2 or len(data) < 2 or filled < .3 * cols * len(data):
            continue                             # πλαίσιο γύρω από κείμενο, όχι πίνακας
        xs = sorted({round(c[0] - ox, 1) for r in t.rows for c in r.cells if c})
        x1 = t.bbox[2] - ox
        if len(xs) != cols:
            xs = [t.bbox[0] - ox + k * (t.bbox[2] - t.bbox[0]) / cols for k in range(cols)]
        box = (t.bbox[0] - ox, t.bbox[1] - oy, t.bbox[2] - ox, t.bbox[3] - oy)
        tops = [r.bbox[1] - oy for r in t.rows]
        out.append((box, list(zip(xs, xs[1:] + [x1])), data, tops))
    return out


def page_rows(page, plumb_page=None) -> list[Row]:
    items = read_items(page)
    rows = []
    tables = framed_tables(plumb_page) if plumb_page is not None else []
    for n, (box, cols, data, tops) in enumerate(tables):
        inside = [i for i in items if box[0] - 2 <= (i.x0 + i.x1) / 2 <= box[2] + 2 and box[1] - 1 <= i.y - .3 * i.size <= box[3] + 1]
        items = [i for i in items if i not in inside]
        for k, cells in enumerate(data):
            end = tops[k + 1] if k + 1 < len(tops) else box[3]
            r = Row(tops[k], table=n, bottom=end)
            for c, text in enumerate(cells):
                src = next((i for i in inside if cols[c][0] <= (i.x0 + i.x1) / 2 <= cols[c][1] and tops[k] <= i.y - .3 * i.size <= end), None)
                base = src or Item("", 0, 0, 0)
                r.items.append(Item(text.strip(), cols[c][0], cols[c][1], tops[k], base.size, base.bold, base.italic, base.color, base.fill, c))
            rows.append(r)
    rows += group_rows(items)
    rows.sort(key=lambda r: r.y)
    return rows


# ── εγγραφή ────────────────────────────────────────────────────────────────
def write_sheet(ws, page, plumb_page=None) -> int:
    """Γράφει τη σελίδα στο φύλλο. Επιστρέφει πόσα κελιά γέμισαν."""
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.properties import PageSetupProperties

    rows = page_rows(page, plumb_page)
    if not rows:
        return 0
    zones = _zones(rows)
    for z in zones:                              # οι στήλες των πινάκων με πλαίσιο
        if z["table"] is not None:
            z["cols"] = [[i.x0, i.x1] for i in z["rows"][0].items]
    grid = _place(zones)
    mark = decimal_mark(i.text for r in rows for i in r.items)
    line = Side(style="thin", color="BFBFBF")
    at, prev, widths, cells = 1, None, {}, 0
    for r in rows:
        if prev is not None:
            size = max((i.size for i in r.items), default=11)
            same = len(r.items) > 2 and [i.col for i in r.items] == [i.col for i in prev.items]     # κεφαλίδα και γραμμές μαζί
            if not same and (r.table is None or r.table != prev.table) and r.y - prev.bottom > (2.3 if r.table is None else .9) * size:
                at += 1
        lines = 1
        for it in r.items:
            cell = ws.cell(row=at, column=it.col + 1)
            if it.text:
                num = to_number(it.text, mark)
                if num:
                    cell.value, cell.number_format = num
                else:
                    cell.value = clean(it.text)
                    cell.data_type = "s"         # κείμενο που αρχίζει με = δεν γίνεται τύπος
                cells += 1
                tall = it.text.count("\n") + 1
                lines = max(lines, tall)
                dark = it.color and it.color != 0xFFFFFF or (it.color == 0xFFFFFF and it.fill)
                cell.font = Font(name="Calibri", bold=it.bold, italic=it.italic, size=min(24, max(8, round(it.size))),
                                 color="%06X" % it.color if dark else None)
                if tall > 1:
                    cell.alignment = Alignment(wrap_text=True, vertical="top")
                if len(r.items) > 1:
                    longest = max(len(x) for x in it.text.split("\n")) * max(1, it.size / 11) * (1.1 if it.bold else 1)
                    widths[it.col] = max(widths.get(it.col, 0), longest)
            if r.table is not None:
                cell.border = Border(line, line, line, line)
        paint = next((i.fill for i in r.items if i.fill and i.fill != "FFFFFF"), None)
        if paint:
            whole = all(i.fill == paint for i in r.items if i.text)
            for c in range(max(1, len(grid))) if whole else [i.col for i in r.items if i.fill == paint]:
                ws.cell(row=at, column=c + 1).fill = PatternFill("solid", fgColor=paint)
        size = max((i.size for i in r.items), default=11)
        if lines > 1 or size > 12:
            ws.row_dimensions[at].height = round(lines * min(24, size) * 1.35, 1)
        at, prev = at + 1, r
    for c, w in widths.items():
        ws.column_dimensions[get_column_letter(c + 1)].width = min(60, max(9, w + 3))
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    return cells


_BAD = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def clean(text: str) -> str:
    """Χαρακτήρες που δεν δέχεται το Excel."""
    return _BAD.sub("", text)[:CELL_LIMIT]
