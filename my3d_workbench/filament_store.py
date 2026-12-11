"""Keep spool display names and their lookup references together in SQLite."""


import math

from .errors import APIError
from .filament_duplicates import duplicate_key
from .names import display_name, match_key


# SQL identifiers are fixed here; names supplied by users are always bound values.
LOOKUPS = {
    'brands': ('filament_brands', 'brand_id', 'brand', 200),
    'materials': ('filament_materials', 'material_id', 'type', 50),
}


def lookup_spec(kind):
    if kind not in LOOKUPS:
        raise APIError('Unknown filament lookup.', 404)
    return LOOKUPS[kind]


def lookup_usage(conn, kind):
    table, reference, _, _ = lookup_spec(kind)
    return [dict(row) for row in conn.execute(
        f'SELECT n.name, COUNT(f.id) AS spool_count FROM {table} n '
        f'LEFT JOIN filaments f ON f.{reference}=n.id GROUP BY n.id ORDER BY n.name_key')]


def delete_unused(conn, kind, name):
    table, reference, _, _ = lookup_spec(kind)
    with conn:
        deleted = conn.execute(
            f'DELETE FROM {table} WHERE name=? AND NOT EXISTS '
            f'(SELECT 1 FROM filaments WHERE {reference}={table}.id)', (name,))
        if not deleted.rowcount:
            if conn.execute(f'SELECT 1 FROM {table} WHERE name=?', (name,)).fetchone():
                raise APIError('Cannot delete a name used by a filament.', 409)
            raise APIError('That saved name no longer exists.', 404)


def rename(conn, kind, old_name, new_name):
    table, reference, column, _ = LOOKUPS[kind]
    name = display_name(new_name)
    if not name:
        raise APIError('A name is required.', 400)
    with conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute(f'SELECT id FROM {table} WHERE name = ?', (old_name,)).fetchone()
        if row is None:
            raise APIError('That saved name no longer exists.', 404)
        key = match_key(name)
        if conn.execute(f'SELECT 1 FROM {table} WHERE name_key=? AND id!=?', (key, row['id'])).fetchone():
            raise APIError('That name is already in use. Choose a different spelling.', 409)
        conn.execute(f'UPDATE {table} SET name=?, name_key=? WHERE id=?', (name, key, row['id']))
        conn.execute(f"UPDATE filaments SET {column}=?, updated_at=datetime('now') WHERE {reference}=?",
                     (name, row['id']))
    return name


def _merged_grams(kept, removed):
    """Pinned grams of two links to one model: both pinned add up; otherwise
    the model goes back to "split evenly" (NULL), as a pinned and an unpinned
    link cannot be combined without guessing."""
    return None if kept is None or removed is None else kept + removed


def merge_duplicates(conn, keep_id, remove_ids, add_stock):
    """Delete duplicate spools, moving their model links onto the kept spool.

    All ids must exist and share one duplicate_key (otherwise 409/404 and
    nothing changes). Returns the removed rows' image paths so the caller can
    delete the files once the database change has committed.
    """
    ids = [keep_id, *remove_ids]
    marks = ",".join("?" for _ in ids)
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        rows = {r["id"]: r for r in conn.execute(
            f"SELECT * FROM filaments WHERE id IN ({marks})", ids)}
        if len(rows) != len(ids):
            raise APIError("One of those filaments no longer exists. Reload and try again.", 404)
        if len({duplicate_key(r) for r in rows.values()}) != 1:
            raise APIError("Those filaments are not duplicates of each other.", 409)
        for rid in remove_ids:
            for link in conn.execute(
                    "SELECT model_id, grams FROM model_filaments WHERE filament_id=?", (rid,)).fetchall():
                kept = conn.execute(
                    "SELECT grams FROM model_filaments WHERE model_id=? AND filament_id=?",
                    (link["model_id"], keep_id)).fetchone()
                if kept is None:
                    conn.execute("UPDATE model_filaments SET filament_id=? WHERE model_id=? AND filament_id=?",
                                 (keep_id, link["model_id"], rid))
                    continue
                conn.execute("UPDATE model_filaments SET grams=? WHERE model_id=? AND filament_id=?",
                             (_merged_grams(kept["grams"], link["grams"]), link["model_id"], keep_id))
                conn.execute("DELETE FROM model_filaments WHERE model_id=? AND filament_id=?",
                             (link["model_id"], rid))
        if add_stock:
            total = rows[keep_id]["current_stock_g"] + sum(rows[r]["current_stock_g"] for r in remove_ids)
            if not math.isfinite(total):
                raise APIError("Combined stock is too large to store.", 400)
            conn.execute("UPDATE filaments SET current_stock_g=?, updated_at=datetime('now') WHERE id=?",
                         (total, keep_id))
        conn.execute(f"DELETE FROM filaments WHERE id IN ({','.join('?' for _ in remove_ids)})", remove_ids)
    return [rows[r]["image_path"] for r in remove_ids]


def _resolve(conn, table, value):
    name = display_name(value)
    if not name:
        return None, ''
    key = match_key(name)
    conn.execute(f'INSERT INTO {table} (name, name_key) VALUES (?, ?) '
                 'ON CONFLICT(name_key) DO NOTHING', (name, key))
    return conn.execute(f'SELECT id, name FROM {table} WHERE name_key = ?', (key,)).fetchone()


def _references(conn, brand, material):
    brand_id, brand = _resolve(conn, 'filament_brands', brand)
    material_id, material = _resolve(conn, 'filament_materials', material)
    return dict(brand_id=brand_id, brand=brand, material_id=material_id, type=material)


def refresh_names(conn):
    """Re-normalize saved brand/type names after the comparison rules change.

    Idempotent. A name is left untouched when its new key would collide with
    another saved name (two near-identical spellings are not merged silently).
    """
    for table, _reference, column, _limit in LOOKUPS.values():
        reference = _reference
        for row in conn.execute(f'SELECT id, name, name_key FROM {table}').fetchall():
            name, key = display_name(row['name']), match_key(row['name'])
            if not name or (name, key) == (row['name'], row['name_key']):
                continue
            if conn.execute(f'SELECT 1 FROM {table} WHERE name_key=? AND id!=?', (key, row['id'])).fetchone():
                continue
            conn.execute(f'UPDATE {table} SET name=?, name_key=? WHERE id=?', (name, key, row['id']))
            conn.execute(f'UPDATE filaments SET {column}=? WHERE {reference}=?', (name, row['id']))


def backfill(conn):
    refresh_names(conn)
    rows = conn.execute('SELECT id, brand, type FROM filaments WHERE '
                        "(brand_id IS NULL AND brand != '') OR (material_id IS NULL AND type != '') ORDER BY id")
    for row in rows.fetchall():
        names = _references(conn, row['brand'], row['type'])
        conn.execute('UPDATE filaments SET brand_id=:brand_id, brand=:brand, '
                     'material_id=:material_id, type=:type WHERE id=:id', dict(names, id=row['id']))


# Both validated write adapters supply the same fields (CSV has no image).
_COLUMNS = ('color_name', 'type', 'material_id', 'brand', 'brand_id', 'purchase_link',
            'spool_weight_g', 'cost_per_spool', 'current_stock_g', 'image_path', 'notes',
            'hex_color', 'bed_temp_c', 'nozzle_temp_c')


def save(conn, data, fid=None):
    with conn:
        values = {**data, **_references(conn, data['brand'], data['type'])}
        if values['material_id'] is None:
            raise APIError('A type is required.', 400)
        if fid is None:
            params = ', '.join(':' + col for col in _COLUMNS)
            return conn.execute(f"INSERT INTO filaments ({', '.join(_COLUMNS)}) VALUES ({params})",
                                values).lastrowid
        assignments = ', '.join(f'{col}=:{col}' for col in _COLUMNS)
        conn.execute(f"UPDATE filaments SET {assignments}, updated_at=datetime('now') WHERE id=:id",
                     dict(values, id=fid))
        return fid
