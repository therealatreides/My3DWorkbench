"""Filament CRUD + cross-reference (related models) + bulk CSV import/export."""
from datetime import date

from flask import Blueprint, Response, jsonify, request

from .. import db
from .. import api_helpers as helpers
from .. import names
from .. import filament_csv, filament_duplicates, filament_store
from ..errors import APIError

bp = Blueprint("filaments", __name__, url_prefix="/api/filaments")

MAX_BULK_DELETE_IDS = 1000   # bounds the request (see endpoint)


RELATED_MODELS_SQL = """
    SELECT m.id, m.name, m.purpose, m.filament_amount_g, m.print_time_hr,
           mf.grams AS allocated_grams
    FROM models m
    JOIN model_filaments mf ON mf.model_id = m.id
    WHERE mf.filament_id = ?
    ORDER BY m.name
"""


def _get_or_404(fid):
    if not (1 <= fid <= 2**63 - 1):          # beyond INT64 — would overflow at bind time
        raise APIError("Filament not found.", 404)
    row = db.query_one("SELECT * FROM filaments WHERE id = ?", (fid,))
    if row is None:
        raise APIError("Filament not found.", 404)
    return row


def _display_name_field(name):
    """Required text, normalized like every saved name (no stray spaces,
    invisible characters or split accents) and non-empty once normalized."""
    text = names.display_name(helpers.str_field(name, required=True))
    if not text:
        raise APIError(f"Field '{name}' is required.")
    return text


def _parse_payload(existing=None):
    """Validate request fields (NO file I/O yet); returns a dict of column -> value."""
    # max_value keeps this inside SQLite's INTEGER (INT64) bind range after
    # the int(round()) below — 1e12 g (a thousand thousand tonnes) is far
    # beyond any real spool, but 1e300 would blow past the range and raise a
    # 500 at bind time.
    spool_weight_g = int(round(
        helpers.float_field("spool_weight_g", required=True, min_value=0, max_value=1e12)))
    if spool_weight_g <= 0:
        raise APIError("spool_weight_g must be greater than 0.")
    data = {
        "color_name": _display_name_field("color_name"),
        "type": helpers.str_field("type", required=True, max_len=50),
        "brand": helpers.str_field("brand", max_len=200),
        "purchase_link": helpers.web_link_field("purchase_link", max_len=500),
        "spool_weight_g": spool_weight_g,
        # capped like spool_weight_g: with the 1 g minimum spool, cost_per_kg is
        # cost × 1000 / spool — uncapped, a finite input could still serialize
        # as Infinity (not legal JSON) in list/detail responses.
        "cost_per_spool": helpers.float_field(
            "cost_per_spool", required=True, min_value=0, max_value=1e12),
        "current_stock_g": helpers.float_field("current_stock_g", min_value=0),
        "notes": helpers.str_field("notes", max_len=2000),
        # 0 = not set; capped like the other money/quantity fields so a junk
        # value can't sail through (a 4096° nozzle is not a print profile).
        "hex_color": helpers.hex_color_field("hex_color"),
        "bed_temp_c": helpers.float_field("bed_temp_c", min_value=0, max_value=1000),
        "nozzle_temp_c": helpers.float_field("nozzle_temp_c", min_value=0, max_value=1000),
        "image_path": dict(existing)["image_path"] if existing else "",
    }
    img = helpers.save_image("filaments")   # only reached when every field is valid
    if img:
        data["image_path"] = img
    return data


# Exact-match list filters: request param name -> column value. Values
# already exist in the data (the UI serves them from /facets), so a trimmed
# case-insensitive equality test is the right semantic — and it stays literal
# (a brand filter of "Pet" must not match "PetG").
EXACT_FILTERS = (("color", "color_name"), ("brand", "brand"), ("type", "type"))
STOCK_FILTERS = {"in": "current_stock_g > 0", "out": "current_stock_g <= 0"}


def _list_query():
    """Build (sql, params) for GET /api/filaments from the request args.

    ``q`` is a free-text search on color name OR brand; the brand/color/type
    params are exact (case-insensitive) matches; ``stock`` is 'in' or 'out'.
    All present filters combine with AND; blank params are ignored.
    """
    clauses, params = [], []
    like = helpers.like_pattern(request.args.get("q"))
    if like is not None:
        clauses.append("(color_name LIKE ? ESCAPE '\\' COLLATE NOCASE "
                       "OR brand LIKE ? ESCAPE '\\' COLLATE NOCASE)")
        params.extend((like, like))
    for param, column in EXACT_FILTERS:
        text = (request.args.get(param) or "").strip()
        if text:
            clauses.append(f"{column} = ? COLLATE NOCASE")
            params.append(text)
    stock = (request.args.get("stock") or "").strip().lower()
    if stock in STOCK_FILTERS:
        clauses.append(STOCK_FILTERS[stock])
    elif stock:
        raise APIError("Unknown stock filter — use 'in' or 'out'.", 400)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    return ("SELECT * FROM filaments" + where
            + " ORDER BY type, color_name, brand, id"), params


@bp.get("")
def list_filaments():
    """List all filaments.

    Optional, combinable filters (all case-insensitive):
      q=       free-text search on color name or brand
      color=   exact color name
      brand=   exact brand
      type=    exact type (PLA / PETG / …)
      stock=   'in' (grams left) or 'out' (no stock)
    """
    sql, params = _list_query()
    return jsonify([helpers.filament_to_dict(r) for r in db.query_all(sql, params)])


@bp.get("/lookups")
def list_lookups():
    """Matcher filter choices, including names no longer used by a spool."""
    return jsonify({
        "brands": [r["name"] for r in db.query_all("SELECT name FROM filament_brands ORDER BY name_key")],
        "materials": [r["name"] for r in db.query_all("SELECT name FROM filament_materials ORDER BY name_key")],
    })


@bp.get("/lookups/<kind>")
def lookup_usage(kind):
    return jsonify(filament_store.lookup_usage(db.get_db(), kind))


@bp.delete("/lookups/<kind>")
def delete_lookup(kind):
    name = request.args.get("name")
    if not name:
        raise APIError("A saved name is required.")
    filament_store.delete_unused(db.get_db(), kind, name)
    return jsonify(ok=True)


@bp.put("/lookups/<kind>")
def rename_lookup(kind):
    limit = filament_store.lookup_spec(kind)[3]
    for field in ('old_name', 'name'):
        if not isinstance(helpers.field(field), str):
            raise APIError(f"Field '{field}' must be text.")
    old_name = helpers.str_field('old_name', required=True, max_len=limit)
    new_name = helpers.str_field('name', required=True, max_len=limit)
    return jsonify(name=filament_store.rename(db.get_db(), kind, old_name, new_name))


@bp.get("/facets")
def list_facets():
    """Distinct values for the filaments page's filter dropdowns.

    Values keep their stored spelling and are sorted case-insensitively;
    blanks are dropped — a spool without a brand isn't a filter target.
    (Feeds exactly what /api/filaments' brand/color/type filters accept.)
    """
    rows = db.query_all("SELECT color_name, brand, type FROM filaments")

    def distinct(column):
        vals = {str(r[column]).strip() for r in rows if str(r[column] or "").strip()}
        return sorted(vals, key=str.lower)

    return jsonify({
        "colors": distinct("color_name"),
        "brands": distinct("brand"),
        "types": distinct("type"),
    })


@bp.post("")
def create_filament():
    data = _parse_payload()
    with helpers.image_replacement("", data["image_path"]):
        fid = filament_store.save(db.get_db(), data)
    return jsonify(helpers.filament_to_dict(
        db.query_one("SELECT * FROM filaments WHERE id = ?", (fid,)))), 201


@bp.get("/<int:fid>")
def get_filament(fid):
    d = helpers.filament_to_dict(_get_or_404(fid))
    d["related_models"] = [dict(r) for r in db.query_all(RELATED_MODELS_SQL, (fid,))]
    return jsonify(d)


@bp.put("/<int:fid>")
def update_filament(fid):
    existing = _get_or_404(fid)
    data = _parse_payload(existing=existing)
    with helpers.image_replacement(existing["image_path"], data["image_path"]):
        filament_store.save(db.get_db(), data, fid)
    return jsonify(helpers.filament_to_dict(
        db.query_one("SELECT * FROM filaments WHERE id = ?", (fid,))))


@bp.delete("/<int:fid>")
def delete_filament(fid):
    row = _get_or_404(fid)
    db.execute("DELETE FROM filaments WHERE id = ?", (fid,))
    helpers.delete_upload(dict(row)["image_path"])
    return {"ok": True}


@bp.delete("/bulk")
def bulk_delete_filaments():
    """Delete several filaments in one request (the filaments page's select mode).

    Accepts ``{"ids": [1, 2, 3]}`` — a bare list works too. Unknown, junk and
    boolean values are skipped rather than failing the request (mirroring the
    CSV importer's "skip the bad rows" philosophy); a float is only a valid id
    when it is a whole number. At most ``MAX_BULK_DELETE_IDS`` ids per request
    — beyond that it's API misuse, and it would also exceed SQLite's
    per-statement parameter limit with a 500 instead of a clean 400.
    Uploaded images of the deleted rows are cleaned up, and models using
    these filaments simply lose the link (``model_filaments`` cascades).
    """
    payload = request.get_json(silent=True)
    ids = payload.get("ids") if isinstance(payload, dict) else payload
    if not isinstance(ids, (list, tuple)):
        raise APIError("Expected {\"ids\": [1, 2, …]}.", 400)

    cleaned, seen = [], set()
    for raw in ids:
        if isinstance(raw, bool):
            continue                    # JSON true/false are not ids (int(True) would be 1!)
        if isinstance(raw, float) and not raw.is_integer():
            continue                    # 1.5 is not id 1
        try:
            value = int(raw)
        except (TypeError, ValueError, OverflowError):
            continue                    # skip junk, keep the rest
        if value > 2**63 - 1:
            continue                    # beyond INT64 — would 500 at bind time
        if value > 0 and value not in seen:
            seen.add(value)
            cleaned.append(value)
    if not cleaned:
        raise APIError("Give me at least one filament id to delete.", 400)
    if len(cleaned) > MAX_BULK_DELETE_IDS:
        raise APIError(
            f"Too many ids — at most {MAX_BULK_DELETE_IDS} filaments per request.", 400)

    placeholders = ",".join("?" for _ in cleaned)
    rows = db.query_all(
        f"SELECT * FROM filaments WHERE id IN ({placeholders})", cleaned)
    for row in rows:
        db.execute("DELETE FROM filaments WHERE id = ?", (row["id"],))
        helpers.delete_upload(dict(row)["image_path"])
    return {"ok": True, "deleted": len(rows)}


# ---------------------------------------------------------------------------
# Bulk CSV import
# ---------------------------------------------------------------------------
# Parsing and validation live in the pure ``filament_csv`` module
# (no Flask, no DB - unit-testable on plain text). This route is the
# humble adapter: read upload, decode, validate, store the dicts.

#: Transport cap on the uploaded file (an I/O concern, so it lives here in
#: the route rather than the pure parsing module). 2 MB is plenty for a spool list.
MAX_CSV_BYTES = 2 * 1024 * 1024

# ---------------------------- endpoints ----------------------------

TEMPLATE_CSV = (
    "Color,Type,Brand,Spool weight (g),Cost per spool (USD),Stock (g),Purchase link,"
    "Hex color,Bed temp (°C),Nozzle temp (°C),Notes\n"
    "Cobalt Blue,PLA,Sample Spools,1000,20.00,875,https://example.com/spool,"
    "0057b7,60,210,Primes well\n"
    "Sail,ASA,Sample Spools,750,15.50,0,,,80,260,\n"
)


def _id_field(raw, name):
    if isinstance(raw, bool) or not isinstance(raw, int) or not 1 <= raw <= 2**63 - 1:
        raise APIError(f"'{name}' must be a positive whole-number id.", 400)
    return raw


@bp.get("/matches")
def matching_filaments():
    """Spools that match ?brand=&color_name=&type= (same rules as the duplicate
    finder). With ?editing_id= the spool being edited is ignored, and nothing
    is reported when the edit leaves its identity unchanged — so the add/edit
    form warns only when a save would create or newly cause a duplicate."""
    probe = {"brand": request.args.get("brand", ""),
             "color_name": request.args.get("color_name", ""),
             "type": request.args.get("type", "")}
    wanted = filament_duplicates.duplicate_key(probe)
    editing = request.args.get("editing_id", type=int)
    rows = db.query_all(
        "SELECT id, brand, color_name, type, current_stock_g FROM filaments ORDER BY id")
    if any(r["id"] == editing and filament_duplicates.duplicate_key(r) == wanted for r in rows):
        return jsonify([])
    return jsonify([dict(r) for r in rows
                    if r["id"] != editing and filament_duplicates.duplicate_key(r) == wanted])


@bp.get("/duplicates")
def list_duplicates():
    """Groups of spools sharing brand + color name + type (case-insensitive)."""
    rows = db.query_all(
        "SELECT f.*, (SELECT COUNT(*) FROM model_filaments mf WHERE mf.filament_id = f.id)"
        " AS model_count FROM filaments f ORDER BY f.id")
    groups = filament_duplicates.group_duplicates(rows)
    return jsonify([[helpers.filament_to_dict(r) for r in group] for group in groups])


@bp.post("/duplicates/merge")
def merge_duplicates():
    """Keep one spool of a duplicate group and delete the others.

    Body: {"keep_id": 3, "remove_ids": [4, 5], "add_stock": false}. Models
    that used a removed spool use the kept one; with add_stock the removed
    spools' remaining grams are added to the kept spool.
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise APIError('Expected {"keep_id": …, "remove_ids": […]}.', 400)
    keep_id = _id_field(payload.get("keep_id"), "keep_id")
    remove = payload.get("remove_ids")
    if not isinstance(remove, list) or not 1 <= len(remove) <= MAX_BULK_DELETE_IDS:
        raise APIError(f"'remove_ids' must list 1 to {MAX_BULK_DELETE_IDS} ids.", 400)
    remove_ids = [_id_field(raw, "remove_ids") for raw in remove]
    if len(set(remove_ids)) != len(remove_ids) or keep_id in remove_ids:
        raise APIError("Each filament may appear once, and the kept one cannot be removed.", 400)
    add_stock = payload.get("add_stock", False)
    if not isinstance(add_stock, bool):
        raise APIError("'add_stock' must be true or false.", 400)
    for path in filament_store.merge_duplicates(db.get_db(), keep_id, remove_ids, add_stock):
        helpers.delete_upload(path)
    return jsonify(ok=True, kept=keep_id, removed=len(remove_ids))


@bp.get("/export")
def export_filaments():
    """Download every filament (in or out of stock) as a CSV file.

    Ignores the list filters: this is a full backup/review copy. Uses the
    importer's own headings and a UTF-8 BOM so Excel opens accents correctly.
    """
    rows = db.query_all(
        "SELECT * FROM filaments ORDER BY type, color_name, brand, id")
    body = "\ufeff" + filament_csv.export_csv(rows)
    return Response(
        body,
        mimetype="text/csv",
        headers={"Content-Disposition":
                 f'attachment; filename="filaments-{date.today().isoformat()}.csv"',
                 "Cache-Control": "no-store"})


@bp.get("/import/template")
def import_template():
    """Downloadable CSV with the expected headers plus two example rows."""
    return Response(
        TEMPLATE_CSV,
        mimetype="text/csv",
        headers={"Content-Disposition":
                 'attachment; filename="filament-import-template.csv"'})


@bp.post("/import")
def import_filaments():
    """Bulk-create filaments from an uploaded CSV (multipart field ``file``).

    Import is ADDITIVE — it never modifies or deletes existing filaments.
    A row whose brand + color + type already exists (in the inventory or
    earlier in the file) is skipped as a duplicate unless the form field
    ``allow_duplicates`` is true. Rows that don't validate are skipped
    with a per-row reason, so a mostly-good file still imports its good rows.
    """
    f = request.files.get("file")
    if f is None or not f.filename:
        raise APIError("Send the CSV as a multipart file field named 'file'.", 400)
    raw = f.stream.read(MAX_CSV_BYTES + 1)
    if len(raw) > MAX_CSV_BYTES:
        raise APIError("CSV file is too large (2 MB max).", 400)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")    # Excel's other favorite
    data_rows, colmap, unknown = filament_csv.parse_csv(text)

    imported = 0
    skipped = []
    allow_duplicates = (request.form.get("allow_duplicates") or "").lower() in ("1", "true", "on", "yes")
    # key -> where this spool was first seen ("your inventory" or a CSV row)
    seen = {filament_duplicates.duplicate_key(r): "already in your inventory"
            for r in db.query_all("SELECT brand, color_name, type FROM filaments")}
    for n, row in enumerate(data_rows, start=2):     # 1-based, past the header
        vals, err = filament_csv.parse_row(row, colmap)
        if err:
            skipped.append({"row": n, "reason": err})
            continue
        key = filament_duplicates.duplicate_key(vals)
        if key in seen and not allow_duplicates:
            skipped.append({"row": n, "duplicate": True,
                            "reason": f"duplicate: same brand, color and type {seen[key]}"})
            continue
        seen.setdefault(key, f"as row {n}")
        filament_store.save(db.get_db(), dict(vals, image_path=""))
        imported += 1

    if imported == 0:
        raise APIError("No filaments could be imported — see the per-row "
                       "problems below.", 400,
                       details={"skipped": skipped, "unknown_headers": unknown})
    return jsonify({"imported": imported, "skipped": skipped,
                    "duplicates_skipped": sum(1 for s in skipped if s.get("duplicate")),
                    "total_rows": len(data_rows), "unknown_headers": unknown}), 201
