# API reference

All mutations accept **JSON or `multipart/form-data`** (the latter lets the
UI send a picture file plus fields in one request). Every failure, including
unexpected 500s, uses the `{"error": "..."}` envelope. Every `/api/...` route
below is checked against the running app by `tests/test_docs.py`, so this page
cannot silently drift from the code.

## Filaments
| Method | Path | Notes |
|---|---|---|
| GET | `/api/filaments` | inventory source for Color Matcher; all spools + derived `cost_per_kg`, `in_stock`; combinable filters (all case-insensitive): `q=` free text on **color name OR brand**, `color=` / `brand=` / `type=` exact match, `stock=` `in` \| `out` |
| GET | `/api/filaments/lookups` | saved choices for the add/edit filament modals and Color Matcher: all brand and material names (`brands`, `materials`), including unused entries; read-only |
| GET | `/api/filaments/lookups/<kind>` | names with `spool_count` for the editor (`kind`: `brands` or `materials`) |
| DELETE | `/api/filaments/lookups/<kind>?name=…` | delete an unused name; 409 if any spool references it, 404 if already gone |
| PUT | `/api/filaments/lookups/<kind>` | rename a saved entry (`kind`: `brands` or `materials`; body `old_name`, `name`) across linked spools; duplicate names return 409 |
| GET | `/api/filaments/facets` | distinct brand / color / type values present in the data (feeds the UI filter dropdowns) |
| POST | `/api/filaments` | create (fields: `color_name`, `type`, `brand`, `purchase_link` (an `http(s)://` link or blank — anything else is a 400), `spool_weight_g` (1 … 1 trillion g), `cost_per_spool` (≤ 1 trillion), `current_stock_g`, `notes`, **`hex_color`** (6 hex digits, `#` optional, case-insensitive — stored canonical `#rrggbb`; junk like `abc` or `zzz` is a 400), **`bed_temp_c`** / **`nozzle_temp_c`** (0 … 1000 °C, 0 = not set), optional file `picture`) |
| GET | `/api/filaments/<id>` | detail **including `related_models`** (cross-reference view) |
| PUT | `/api/filaments/<id>` | update |
| DELETE | `/api/filaments/<id>` | deletes; model links cascade away |
| DELETE | `/api/filaments/bulk` | **bulk delete** (the UI's select mode) — JSON `{"ids": [1, 2, …]}` or a bare list; unknown / junk / boolean values are skipped without failing the request, at most 1000 ids per request; model links cascade away and uploaded images of the deleted rows are removed |
| GET | `/api/filaments/export` | download **every** filament (in and out of stock; list filters are ignored) as `filaments-YYYY-MM-DD.csv` — UTF-8 with BOM, the importer's own headings, 0 °C temps left blank. Text cells starting with `=`, `+`, `-` or `@` get a leading `'` so spreadsheets don't run them as formulas (re-importing keeps that apostrophe) |
| GET | `/api/filaments/duplicates` | groups of two or more spools with the same **brand + color name + type** (case, extra spaces, invisible characters and accent/full-width spellings are ignored — see `my3d_workbench/names.py`; a blank brand only matches a blank brand), each spool with its `model_count` |
| GET | `/api/filaments/matches` | spools matching `?brand=&color_name=&type=` by the same rules. With `?editing_id=` the spool being edited is ignored and nothing is reported if the edit keeps its identity — the add/edit form uses this to ask “Save anyway?” before creating or newly causing a duplicate |
| POST | `/api/filaments/duplicates/merge` | `{keep_id, remove_ids, add_stock}` — delete the removed spools (they must all be duplicates of the kept one: 409 otherwise, 404 if one is gone). Their model links move to the kept spool (a model using both adds the pinned grams when both are pinned, else returns to even split); `add_stock: true` adds the removed spools' remaining grams to the kept spool; removed pictures are deleted. All-or-nothing |
| GET | `/api/filaments/import/template` | downloadable CSV with the expected headers + example rows |
| POST | `/api/filaments/import` | **bulk import** — multipart file field `file` (CSV, ≤2 MB), now including optional **Hex color**, **Bed temp (°C)** and **Nozzle temp (°C)** columns (other spellings like “Nozzle temperature” are accepted too). Additive: never touches existing rows. A row whose brand + color + type already exists, or repeats an earlier row in the file, is **skipped as a duplicate** (`duplicate: true`, counted in `duplicates_skipped`) so uploading a file twice cannot double the inventory; send form field `allow_duplicates=1` (the “Also import rows … already exist” checkbox) to import them anyway. Per-row problems are reported (`skipped: [{row, reason}]`) instead of failing the whole file. Flexible headers (case/punctuation/unit-agnostic), accepts comma/semicolon/tab/pipe, UTF-8 (BOM ok) or Latin-1. A purchase link, if present, must be an `http(s)://` link. A row with an invalid hex code (e.g. `zzz`) is skipped with a reason, not silently stored. |

## Models
| Method | Path | Notes |
|---|---|---|
| GET | `/api/models` | list with filaments + cost summary; optional `?q=` — case-insensitive match on **name only**; optional `?printer=<id>` — cost computed with that printer's setting overrides |
| POST | `/api/models` | create — `filament_amount_g` / `print_time_hr` / `labor_min` each ≤ 1,000,000; extra fields: `filament_ids` (id list — booleans, non-whole floats and out-of-range ids are 400), `filament_grams` (`{"<id>": 120}` optional grams per filament, each ≤ 1,000,000 g) + `materials` (optional list of line items as {description, quantity, unit_cost} objects — each row is valued quantity × unit cost; max 50 rows, qty and cost each capped at 1,000,000) |
| GET | `/api/models/matches` | models whose name matches `?name=` (same rules; `?editing_id=` as above) — the model form warns before saving a second model with the same name |
| GET | `/api/models/<id>` | detail + `breakdown` (full cost table incl. `materials` rows, `materials_cost` and suggested prices); with `?printer=<id>` also returns **`printer_preview`** (the same breakdown recomputed with that printer's overrides) |
| PUT | `/api/models/<id>` | update (replaces filament associations and the material line items) |
| DELETE | `/api/models/<id>` | cascade |

## Printers
| Method | Path | Notes |
|---|---|---|
| GET | `/api/printers` | list with each printer's `settings` overrides **and its resulting `machine_rate`** |
| POST | `/api/printers` | create (fields: `model_name`*, `manufacturer`, `bed_size`, `notes`, **`last_maintenance`** (a real calendar date in `YYYY-MM-DD` form or blank — junk like `2026-02-30`, reordered dates, or date-times is a 400) + any of the 11 cost-setting keys, each ≤ 1 trillion and `estimated_uptime_fraction` ≤ 1; blank = inherit global) |
| GET | `/api/printers/<id>` | detail |
| PUT | `/api/printers/<id>` | update — a cost-setting key sent **blank** removes that override; a key not sent is left alone |
| DELETE | `/api/printers/<id>` | deletes; its `printer_settings` cascade away |

## Settings (global cost defaults + preferences)
| Method | Path | Notes |
|---|---|---|
| GET | `/api/settings` | all 13 defaults + `machine_rate` derivation details |
| GET | `/api/settings/<key>` | one key's value and description |
| PUT | `/api/settings/<key>` | change one key's value/description; `currency_code` accepts three uppercase letters (e.g. `EUR`) or blank (USD) |
| DELETE | `/api/settings/<key>` | **reset the key to its seeded default** (response: `{"ok": true, "reset_to": <value>}`) — the registry is fixed, so this is "back to factory", not a row removal |
| PUT | `/api/settings` | bulk JSON object `{"key": "value", …}` — atomic, all-or-nothing |

The key set is **fixed** (the 11 numeric cost keys + `currency_code` +
`maintenance_period_days`); new keys are rejected on every write path. Numeric
values are capped at 1 trillion (that keeps every product the cost engine forms
finite — so no response can contain a raw `Infinity`), and
`estimated_uptime_fraction` must be a 0–1 fraction of the year.
`maintenance_period_days` must be whole positive days (e.g. `45`) capped at
100 years, or blank to disable the flag — half-days, zero-days and booleans are
a 400, never coerced. Resetting one setting warns before discarding unsaved edits to other settings on the page.

## Misc
| Method | Path | Notes |
|---|---|---|
| GET | `/api/resources` | the 3D Printing Resources directory from the user-managed `resources.json` file; every item has `category`, `name`, `url`, and `description` text |
| GET | `/api/health` | liveness check |

`GET /` serves the single-page UI and `GET /uploads/<filename>` serves uploaded pictures (directory-scoped).

## Validation rules

Validation **rejects, it never coerces** — each of these has a regression test:

- **Booleans are not numbers or ids.** `cost_per_spool: true`, `notes: false`, a
  `filament_grams` value of `true` or a `printer_cost: true` override are a 400
  (Python's `float(True) == 1.0` used to let them through as 1).
- **Ids are whole, in-range integers.** `filament_ids: [1.9]` and `[true]` are a
  400 (previously they silently linked filament 1); ids beyond the INT64 range
  are a clean 400/404 JSON envelope instead of an HTML 500; a whole-number float
  such as `2.0` is still accepted as 2.
- **Responses are always valid JSON.** Money and quantity inputs are capped
  (`cost_per_spool`, `filament_amount_g`, `print_time_hr`, `labor_min`, settings
  values, overrides) and the engine guards a near-zero uptime denominator, so no
  finite request can produce an `Infinity` token (a 1 g spool at $10⁹⁹⁹ used to).
- **No script-scheme links.** `javascript:`, `data:` or `vbscript:` values for
  `purchase_link` are a 400 on create (row not created) and on update (stored
  link untouched); a CSV import row carrying one is skipped with a reason while
  the good rows still import. `https://example.com` passes on every path.
- **Names are normalized and must not be blank.** A name that is empty after
  trimming and removing invisible characters is a 400 for type, color name,
  model name and brand renames (see [Filaments](using-the-app/filaments.md)).
- **Non-local clients get a 403** with the standard envelope, even on a `POST`
  ([Security](security.md)).
