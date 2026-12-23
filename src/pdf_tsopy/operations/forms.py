"""operations/forms.py — Φόρμες PDF (AcroForm): ανάγνωση, συμπλήρωση και δημιουργία πεδίων.

Όλα τοπικά, με PyMuPDF widgets. Οι συναρτήσεις ΔΕΝ κάνουν checkpoint/undo ούτε εκπέμπουν
σήματα: αυτό το κάνει το UI (Document.checkpoint() πριν, Document.changed.emit() μετά).
"""
from __future__ import annotations
import pymupdf

KIND_TEXT, KIND_CHECK, KIND_RADIO, KIND_COMBO, KIND_LIST = "text", "checkbox", "radio", "combo", "list"
CREATABLE_KINDS = (KIND_TEXT, KIND_CHECK, KIND_COMBO, KIND_LIST)

_FLAG_READONLY = 1
_FLAG_MULTILINE = 1 << 12
_FLAG_EDIT = 1 << 18          # combo box: επιτρέπεται πληκτρολόγηση

_TYPE_TO_KIND = {
    pymupdf.PDF_WIDGET_TYPE_TEXT: KIND_TEXT,
    pymupdf.PDF_WIDGET_TYPE_CHECKBOX: KIND_CHECK,
    pymupdf.PDF_WIDGET_TYPE_RADIOBUTTON: KIND_RADIO,
    pymupdf.PDF_WIDGET_TYPE_COMBOBOX: KIND_COMBO,
    pymupdf.PDF_WIDGET_TYPE_LISTBOX: KIND_LIST,
}


def _widgets(page) -> list:
    try:
        return list(page.widgets() or [])
    except Exception:
        return []


def _is_checked(widget) -> bool:
    v = widget.field_value
    if isinstance(v, bool):
        return v
    return str(v).strip() not in ("", "Off", "False", "false", "0", "None")


def has_form(doc) -> bool:
    """True αν το έγγραφο είναι PDF και έχει πεδία φόρμας."""
    if not getattr(doc, "is_pdf", False):
        return False
    return bool(doc.is_form_pdf)


def list_fields(doc) -> list[dict]:
    """Επιστρέφει τα πεδία της φόρμας (ένα στοιχείο ανά όνομα πεδίου, με όλες τις σελίδες του).

    Κάθε στοιχείο: name, kind, value, options (combo/list/radio), pages (0-based),
    readonly, multiline.  Τα κουμπιά (push buttons) και οι υπογραφές παραλείπονται.
    """
    if not has_form(doc):
        return []
    merged: dict[str, dict] = {}
    for pno in range(len(doc)):
        for w in _widgets(doc[pno]):
            kind = _TYPE_TO_KIND.get(w.field_type)
            if kind is None:
                continue
            name = w.field_name or f"#{w.xref}"
            flags = int(w.field_flags or 0)
            e = merged.setdefault(name, {
                "name": name, "kind": kind, "value": "", "options": [], "pages": [],
                "readonly": False, "multiline": False, "editable": False,
            })
            if pno not in e["pages"]:
                e["pages"].append(pno)
            e["readonly"] = e["readonly"] or bool(flags & _FLAG_READONLY)
            if kind == KIND_TEXT:
                e["value"] = "" if w.field_value is None else str(w.field_value)
                e["multiline"] = bool(flags & _FLAG_MULTILINE)
            elif kind == KIND_CHECK:
                e["value"] = bool(e["value"]) or _is_checked(w)
            elif kind == KIND_RADIO:
                state = w.on_state()
                if state and state not in e["options"]:
                    e["options"].append(state)
                if _is_checked(w):
                    e["value"] = state or ""
            else:   # combo / list
                e["editable"] = e["editable"] or (kind == KIND_COMBO and bool(flags & _FLAG_EDIT))
                e["options"] = [str(c) for c in (w.choice_values or [])]
                e["value"] = "" if w.field_value is None else str(w.field_value)
    return list(merged.values())


def set_field_values(doc, changes: dict) -> int:
    """Εφαρμόζει αλλαγές {όνομα_πεδίου: νέα_τιμή}. Επιστρέφει πόσα widgets ενημερώθηκαν.

    text → str · checkbox → bool · radio → όνομα επιλογής (ή "" για καμία) · combo/list → str
    """
    if not changes:
        return 0
    n = 0
    for pno in range(len(doc)):
        page = doc[pno]
        for w in _widgets(page):
            name = w.field_name or f"#{w.xref}"
            if name not in changes:
                continue
            kind = _TYPE_TO_KIND.get(w.field_type)
            value = changes[name]
            if kind == KIND_TEXT:
                w.field_value = "" if value is None else str(value)
            elif kind == KIND_CHECK:
                on = w.on_state()
                w.field_value = (on if on else True) if value else "Off"
            elif kind == KIND_RADIO:
                on = w.on_state()
                w.field_value = on if (value and on == value) else "Off"
            elif kind in (KIND_COMBO, KIND_LIST):
                w.field_value = str(value)
            else:
                continue
            w.update()
            n += 1
    if n:
        try:   # οι εξωτερικοί viewers ξαναδημιουργούν την εμφάνιση με τις δικές τους γραμματοσειρές
            doc.need_appearances(True)
        except Exception:
            pass
    return n


def field_exists(doc, name: str) -> bool:
    for pno in range(len(doc)):
        for w in _widgets(doc[pno]):
            if (w.field_name or "") == name:
                return True
    return False


def add_blank_page(doc, after_index: int, width: float | None = None, height: float | None = None) -> int:
    """Νέα κενή σελίδα μετά τη σελίδα `after_index` (ίδιο μέγεθος, αλλιώς A4). Επιστρέφει τον δείκτη της."""
    if width is None or height is None:
        if 0 <= after_index < len(doc):
            r = doc[after_index].mediabox
            width, height = r.width, r.height
        else:
            width, height = 595.28, 841.89
    pos = max(0, min(after_index + 1, len(doc)))
    doc.new_page(pno=pos, width=width, height=height)
    return pos


def create_field(doc, page_index: int, kind: str, rect, name: str, value=None,
                 options=(), fontsize: float = 11.0, readonly: bool = False,
                 multiline: bool = False, editable: bool = False):
    """Δημιουργεί νέο πεδίο φόρμας (text / checkbox / combo / list) στη σελίδα `page_index`.

    rect: pymupdf.Rect-like στη «θέα» της σελίδας (όπως φαίνεται)· για σελίδες με περιστροφή
    μετατρέπεται στο χώρο της σελίδας.
    """
    if kind not in CREATABLE_KINDS:
        raise ValueError(f"unsupported field kind: {kind}")
    name = (name or "").strip()
    if not name:
        raise ValueError("empty field name")
    if field_exists(doc, name):
        raise ValueError(f"a field named '{name}' already exists")

    page = doc[page_index]
    r = pymupdf.Rect(rect)
    if page.rotation:
        r = r.transform(page.derotation_matrix)
    r.normalize()
    if r.width < 4 or r.height < 4:
        raise ValueError("field area too small")

    w = pymupdf.Widget()
    w.field_name = name
    w.rect = r
    w.text_fontsize = float(fontsize)
    w.border_width = 1
    w.border_color = (0.2, 0.3, 0.7)
    w.fill_color = (0.93, 0.95, 1.0)
    flags = 0
    if readonly:
        flags |= _FLAG_READONLY
    if kind == KIND_TEXT:
        w.field_type = pymupdf.PDF_WIDGET_TYPE_TEXT
        w.field_value = "" if value is None else str(value)
        if multiline:
            flags |= _FLAG_MULTILINE
    elif kind == KIND_CHECK:
        w.field_type = pymupdf.PDF_WIDGET_TYPE_CHECKBOX
        w.field_value = bool(value)
    else:
        opts = [str(o) for o in options if str(o).strip()]
        if not opts:
            raise ValueError("no options")
        w.field_type = (pymupdf.PDF_WIDGET_TYPE_COMBOBOX if kind == KIND_COMBO
                        else pymupdf.PDF_WIDGET_TYPE_LISTBOX)
        w.choice_values = opts
        w.field_value = str(value) if value in opts else opts[0]
    if editable and kind == KIND_COMBO:
        flags |= _FLAG_EDIT
    if flags:
        w.field_flags = flags
    return page.add_widget(w)
