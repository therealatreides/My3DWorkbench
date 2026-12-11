"""Filament CSV import parsing (pure — no Flask, no DB).

Takes CSV *text* as given by the caller and returns validated plain dicts:

  ``parse_csv(text)``  -> (data_rows, colmap, unknown_headers)
      raises APIError(400) for file-level problems (empty file, a missing
      required column, more than MAX_ROWS data rows).

  ``parse_row(row, colmap)`` -> (values_dict, None) | (None, reason)
      one validated filament dict, or a human-readable skip reason — the
      "skip the bad rows" philosophy: a mostly-good file still imports its
      good rows.

The route (``routes/filaments.py``) is a humble adapter: it reads the
upload, calls these, and stores the returned dicts. Money/quantity caps
match the JSON API (the same 1e12 bound the field accessors enforce), so a
CSV row and a JSON payload can never disagree on what is storable.
"""
import csv
import io
import math
import re
from decimal import Decimal

from .errors import APIError
from .fields import HEX_COLOR_RE, WEB_LINK_RE, normalize_hex
from .names import display_name

MAX_ROWS = 5000          # data rows — the import request cap

# Column headings the importer understands. Comparison is case-insensitive
# and happens after stripping parenthesized units and punctuation, so
# "Spool Weight (g)", "spool_weight_g" and "SPOOL-WEIGHT" all match.
HEADER_ALIASES = {
    "color": "color_name", "color name": "color_name", "name": "color_name",
    "filament": "color_name", "filament name": "color_name",
    "hex": "hex_color", "hex color": "hex_color", "color code": "hex_color",
    "hex code": "hex_color", "hex color code": "hex_color", "color hex": "hex_color",
    "type": "type", "material": "type", "material type": "type",
    "brand": "brand", "manufacturer": "brand", "maker": "brand",
    "purchase link": "purchase_link", "link": "purchase_link", "url": "purchase_link",
    "web link": "purchase_link", "shop link": "purchase_link", "buy link": "purchase_link",
    "shop": "purchase_link", "buy": "purchase_link",
    "spool weight": "spool_weight_g", "spool weight g": "spool_weight_g",
    "weight": "spool_weight_g", "weight g": "spool_weight_g",
    "grams": "spool_weight_g", "spool grams": "spool_weight_g",
    "cost per spool": "cost_per_spool", "cost": "cost_per_spool",
    "price": "cost_per_spool", "price per spool": "cost_per_spool",
    "stock": "current_stock_g", "current stock": "current_stock_g",
    "current stock g": "current_stock_g", "grams left": "current_stock_g",
    "remaining": "current_stock_g", "remaining g": "current_stock_g",
    "left": "current_stock_g",
    "bed temp": "bed_temp_c", "bed temp c": "bed_temp_c",
    "bed temperature": "bed_temp_c", "bed temp deg c": "bed_temp_c",
    "bed": "bed_temp_c",
    "nozzle temp": "nozzle_temp_c", "nozzle temp c": "nozzle_temp_c",
    "nozzle temperature": "nozzle_temp_c", "nozzle temp deg c": "nozzle_temp_c",
    "print temp": "nozzle_temp_c", "nozzle": "nozzle_temp_c",
    "notes": "notes", "note": "notes", "description": "notes",
    "comment": "notes", "comments": "notes",
}
REQUIRED_COLUMNS = ("color_name", "type", "spool_weight_g", "cost_per_spool")
FIELD_LABELS = {
    "color_name": "color name", "type": "type", "brand": "brand",
    "purchase_link": "purchase link", "spool_weight_g": "spool weight (g)",
    "cost_per_spool": "cost per spool", "current_stock_g": "stock (g)", "notes": "notes",
    "hex_color": "hex color", "bed_temp_c": "bed temp (°C)",
    "nozzle_temp_c": "nozzle temp (°C)",
}
MAX_LEN = {"color_name": 100, "type": 50, "brand": 200,
           "purchase_link": 500, "notes": 2000}
MAX_TEMP_C = 1000          # same cap the JSON API enforces for the temp fields


# ----------------------- parsing / validation helpers -----------------------

def normalize_header(h):
    """Case-fold a header and strip units/punctuation: 'Spool Weight (g)' ->
    'spool weight' — the form HEADER_ALIASES is keyed by."""
    h = re.sub(r"\(.*?\)", " ", h.lower())
    return re.sub(r"[^a-z0-9]+", " ", h).strip()


def detect_delimiter(first_line):
    try:
        return csv.Sniffer().sniff(first_line, delimiters=",;\t|").delimiter
    except csv.Error:
        best, best_n = ",", 0
        for cand in (",", ";", "\t", "|"):
            n = first_line.count(cand)
            if n > best_n:
                best, best_n = cand, n
        return best


def clean_number(text):
    """'$20.00 ' / '1,234' / '15' / '1e5' -> float, or None when not a usable
    number. Currency symbols, unit suffixes and (US-style) thousands
    separators are ignored; the decimal point is significant."""
    t = str(text).strip()
    if not t:
        return None
    # First pass: accept values that are already (near-)valid numbers after
    # stripping $ / thousands-commas / spaces — this preserves exotic-but-
    # correct forms like '1e5', which the fallback letter-stripping below
    # would mangle into 15.0.
    for cand in (t, t.replace("$", "").replace(",", "").replace(" ", "")):
        try:
            v = float(cand)
        except ValueError:
            continue
        return v if math.isfinite(v) else None
    # Fallback: drop currency symbols, letters/units and anything else
    # non-numeric, then try once more.
    t2 = re.sub(r"[^\d.\-+]", "", t)
    if t2 in ("", ".", "+", "-", "+.", "-.", "-+"):
        return None
    try:
        v = float(t2)
    except ValueError:
        return None
    return v if math.isfinite(v) else None


# ----------------------- public parsing API -----------------------

def parse_csv(text):
    """Validate the whole file BEFORE importing anything. Returns
    (data_rows, colmap, unknown_headers) or raises APIError(400)."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        raise APIError("The CSV file is empty.", 400)
    delimiter = detect_delimiter(lines[0])
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=delimiter)
            if any(str(c).strip() for c in r)]
    if len(rows) < 2:
        raise APIError("The CSV has no data rows (a header row plus at least "
                       "one filament row is expected).", 400)
    raw_header = [str(h).strip() for h in rows[0]]
    colmap, unknown = {}, []
    for idx, h in enumerate(raw_header):
        norm = normalize_header(h)
        if not norm:
            continue
        if norm in HEADER_ALIASES:
            colmap.setdefault(HEADER_ALIASES[norm], (idx, h or FIELD_LABELS[HEADER_ALIASES[norm]]))
        else:
            unknown.append(h)
    missing = [c for c in REQUIRED_COLUMNS if c not in colmap]
    if missing:
        pretty = "; ".join(
            "a {0} column (e.g. “{1}”)".format(
                FIELD_LABELS[c],
                next(i for i, v in HEADER_ALIASES.items() if v == c))
            for c in missing)
        raise APIError("Unrecognized CSV header — missing: " + pretty + ". "
                       "Download the template to see the expected columns.", 400)
    data_rows = rows[1:]
    if len(data_rows) > MAX_ROWS:
        raise APIError(f"Too many rows ({len(data_rows)}). "
                       f"Maximum is {MAX_ROWS}.", 400)
    return data_rows, colmap, unknown


def parse_row(row, colmap):
    """Validate one data row. Returns (values_dict, None) or (None, reason)."""
    def get(field):
        cell = colmap.get(field)
        if cell is None:
            return None
        idx, _label = cell
        return str(row[idx]).strip() if idx < len(row) else ""

    color = get("color_name")
    if not display_name(color):
        return None, f"missing required value “{FIELD_LABELS['color_name']}”"
    if len(color) > MAX_LEN["color_name"]:
        return None, f"{FIELD_LABELS['color_name']} exceeds {MAX_LEN['color_name']} characters"

    ftype = get("type")
    if not display_name(ftype):
        return None, f"missing required value “{FIELD_LABELS['type']}”"
    if len(ftype) > MAX_LEN["type"]:
        return None, f"{FIELD_LABELS['type']} exceeds {MAX_LEN['type']} characters"

    def num(field, required, minimum, maximum=None):
        raw = get(field)
        if raw is None or raw == "":
            if required:
                return None, f"missing required number “{FIELD_LABELS[field]}”"
            return 0.0, None
        v = clean_number(raw)
        if v is None:
            return None, f"“{FIELD_LABELS[field]}” must be a number (got “{raw[:40]}”)"
        if v < minimum:
            return None, f"“{FIELD_LABELS[field]}” must be at least {minimum:g}"
        if maximum is not None and v > maximum:
            return None, f"“{FIELD_LABELS[field]}” is too large (max {maximum:g})"
        if v > 1e12:
            return None, f"“{FIELD_LABELS[field]}” is too large"
        return v, None

    weight, err = num("spool_weight_g", True, 1)
    if err:
        return None, err
    cost, err = num("cost_per_spool", True, 0)
    if err:
        return None, err
    stock, err = num("current_stock_g", False, 0)
    if err:
        return None, err
    bed_temp, err = num("bed_temp_c", False, 0, MAX_TEMP_C)
    if err:
        return None, err
    nozzle_temp, err = num("nozzle_temp_c", False, 0, MAX_TEMP_C)
    if err:
        return None, err

    hex_raw = get("hex_color") or ""
    if hex_raw:
        if not HEX_COLOR_RE.match(hex_raw):
            return None, (f"“{FIELD_LABELS['hex_color']}” must be 6 hex digits "
                          f"like 1a2b3c or #1a2b3c (got “{hex_raw[:20]}”, or blank)")
        hex_color = normalize_hex(hex_raw)
    else:
        hex_color = ""

    brand = get("brand") or ""
    if len(brand) > MAX_LEN["brand"]:
        return None, f"{FIELD_LABELS['brand']} exceeds {MAX_LEN['brand']} characters"
    link = get("purchase_link") or ""
    if len(link) > MAX_LEN["purchase_link"]:
        return None, f"{FIELD_LABELS['purchase_link']} exceeds {MAX_LEN['purchase_link']} characters"
    if link and not WEB_LINK_RE.match(link):
        return None, f"{FIELD_LABELS['purchase_link']} must be an http(s):// link (or blank)"
    notes = get("notes") or ""
    if len(notes) > MAX_LEN["notes"]:
        return None, f"{FIELD_LABELS['notes']} exceeds {MAX_LEN['notes']} characters"

    return {"color_name": display_name(color), "type": ftype, "brand": brand,
            "purchase_link": link, "spool_weight_g": int(round(weight)),
            "cost_per_spool": cost, "current_stock_g": stock, "notes": notes,
            "hex_color": hex_color, "bed_temp_c": bed_temp, "nozzle_temp_c": nozzle_temp}, None

# ------------------------------- export -------------------------------

# (stored field, heading). Headings are ones the importer already accepts, so
# an exported file can be re-imported (as new rows - import never edits).
EXPORT_COLUMNS = (
    ("color_name", "Color"), ("type", "Type"), ("brand", "Brand"),
    ("spool_weight_g", "Spool weight (g)"), ("cost_per_spool", "Cost per spool"),
    ("current_stock_g", "Stock (g)"), ("purchase_link", "Purchase link"),
    ("hex_color", "Hex color"), ("bed_temp_c", "Bed temp (°C)"),
    ("nozzle_temp_c", "Nozzle temp (°C)"), ("notes", "Notes"),
)
_TEXT_FIELDS = {"color_name", "type", "brand", "purchase_link", "notes"}
_NOT_SET_WHEN_ZERO = {"bed_temp_c", "nozzle_temp_c"}


def _spreadsheet_safe(text):
    """Neutralize cells a spreadsheet would run as a formula (= + - @ ...).

    A leading apostrophe makes Excel/Sheets show the cell as plain text.
    """
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def _number(value):
    """Plain decimal text: 875.0 -> '875', 20.5 -> '20.5', never '1e+12'."""
    text = format(Decimal(repr(float(value or 0))), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _export_cell(field, value):
    if field in _TEXT_FIELDS:
        return _spreadsheet_safe(str(value or ""))
    if field == "hex_color":
        return str(value or "")
    if field in _NOT_SET_WHEN_ZERO and not value:
        return ""
    return _number(value)


def export_csv(rows):
    """Serialize stored filament rows (mappings) to CSV text, header first."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\r\n")
    writer.writerow(heading for _field, heading in EXPORT_COLUMNS)
    for row in rows:
        writer.writerow(_export_cell(field, row[field]) for field, _ in EXPORT_COLUMNS)
    return out.getvalue()

