# Architecture

How the code is organized. Rules for changing it are in [AGENTS.md](../AGENTS.md).

## Project layout

```
.                              # project root (the folder that contains run.py)
├── run.py                         # dev entrypoint (boots waitress)
├── requirements.txt
├── pyproject.toml                 # wheel build + `my3dworkbench` CLI entry point
├── AGENTS.md                      # conventions for contributors and AI coding agents
├── docs/                          # documentation (this folder)
├── build/                         # PyInstaller entry point, release smoke test, docs_screenshots.py
├── .github/workflows/release.yml  # per-OS bundles, gated on the test suite
├── tests/                         # zero-dependency test suite (see testing.md)
├── my3d_workbench/                # the package (what a wheel installs)
│   ├── __init__.py                # Flask application factory + error handlers + data-dir defaults
│   ├── __main__.py                # `my3dworkbench` / `python -m my3d_workbench` launcher
│   ├── cli.py                     # console-safe server launcher (waitress, `MY3DWORKBENCH_LOG` detach)
│   ├── db.py                      # schema DDL, migrations, settings seed, per-request connections
│   ├── cost.py                    # COST ENGINE — pure functions, no Flask/DB imports
│   ├── names.py                   # NAME RULES — pure: display_name / match_key for every name comparison
│   ├── fields.py                  # stored-field contracts (web-link, hex color, ISO date) — pure
│   ├── filament_csv.py            # CSV import parsing and export serialization — pure
│   ├── filament_duplicates.py     # duplicate-spool grouping — pure
│   ├── filament_store.py          # brand/type lookup tables, spool saves, duplicate merge (SQLite)
│   ├── netguard.py                # LOCAL-NETWORK GUARD — pure IP classifier + 403 hook
│   ├── api_helpers.py             # request parsing, uploads, serializers
│   ├── errors.py                  # APIError → {"error": "..."} JSON
│   ├── seed_demo.py               # optional sample data (only on a completely empty workbench)
│   ├── routes/
│   │   ├── core.py                # / (UI), /uploads/*, /api/health
│   │   ├── filaments.py           # /api/filaments: CRUD, lookups, import/export, duplicates
│   │   ├── models.py              # /api/models: CRUD, associations, material line items, cost breakdown
│   │   ├── printers.py            # /api/printers: CRUD + per-printer cost overrides
│   │   └── settings.py            # global defaults (fixed registry) + derived machine rate
│   ├── templates/index.html       # single-page shell
│   └── static/
│       ├── css/app.css            # all styling (no dependencies)
│       └── js/
│           ├── core.js                    # API client, toasts, modals, formatters, submitOnce/confirmNoMatch
│           ├── views-filaments.js         # filament list / detail / form / import / brand and type editors
│           ├── views-filament-duplicates.js # find and merge duplicate spools
│           ├── views-models.js            # model list / cost-breakdown detail / printer preview
│           ├── forms-model.js             # model form (multi-filament selection)
│           ├── views-printers.js          # printer fleet list / form (per-printer overrides)
│           ├── views-settings.js          # global-cost + other-settings tables + machine-rate panel
│           ├── color-match.js             # CIEDE2000 matching (pure)
│           ├── matcher-photo.js           # photo palette and pixel sampling
│           ├── views-color-matcher.js     # the Color Matcher page
│           └── app.js                     # hash router + bootstrap
```

**Extensibility:** `my3d_workbench/cost.py` is the *only* place that knows
the pricing math, and it only takes/returns plain dicts — unit-test it without
any app context. Any new cost rule goes there. New API resources are a new
file in `my3d_workbench/routes/` registered in `my3d_workbench/__init__.py`.

**Pure modules** (`cost.py`, `names.py`, `fields.py`, `filament_csv.py`,
`filament_duplicates.py`, `netguard.py`) import no Flask and no database, so
they are unit-tested on plain data. Routes are thin adapters around them.

## Database schema (SQLite)

| Table             | Purpose |
|-------------------|---------|
| `filaments`       | color, type, brand, purchase link, spool weight (g), cost per spool, **`current_stock_g`** (0 = out of stock), picture path, notes, **`hex_color`** (`#rrggbb`, blank = not set), **`bed_temp_c`** / **`nozzle_temp_c`** (°C, 0 = not set) |
| `filament_brands` | saved brand names, referenced by `filaments.brand_id` (NULL for an unspecified brand) |
| `filament_materials` | saved filament types such as PLA or PLA+, referenced by `filaments.material_id` |
| `models`          | name, purpose (`Personal`/`Profit`), **`filament_amount_g`**, **`print_time_hr`**, **`labor_min`**, picture, description, notes |
| `model_filaments` | many-to-many model ↔ filament. Optional **`grams`** column pins exactly how much of that filament the model uses; when `NULL` the model's total grams are split *evenly* across its filaments at costing time |
| `settings`        | the fixed **global defaults** — the 11 cost keys + `currency_code` + **`maintenance_period_days`** (the days between proper printer maintenance; the Printers tab flags printers whose `last_maintenance` is older than this — blank turns the flag off). This is the complete registry; no other keys are accepted (only the 11 cost keys feed the cost math) |
| `printers`        | the machine fleet: `manufacturer`, `model_name`, `bed_size` (free text), `notes`, **`last_maintenance`** (last regular service: `YYYY-MM-DD`, blank = not recorded) |
| `printer_settings`| per-printer **overrides** of the cost settings (same keys as `settings`); a row present means "use this value for this printer", and deleting a row puts the printer back on the global value |

Notes:

- Foreign keys use `ON DELETE CASCADE` for child records such as model–filament
  links, so deleting a parent removes its children. `PRAGMA journal_mode=WAL`
  enables concurrent reads while a write happens.
- `filament_brands` and `filament_materials` have a unique `name_key` (the
  `names.match_key` of the name), so a second spelling of a name cannot be
  stored. They are referenced with `ON DELETE RESTRICT`: a name still used by a
  spool cannot be deleted, while deleting the last spool does not delete its
  names.
- Brand and material lists start empty on a fresh install; existing spools
  populate them automatically on upgrade, and saved names are re-normalized on
  startup without merging near-identical spellings.
- Columns added after a schema version shipped are backported on every start
  (an idempotent `ALTER TABLE`), with existing rows intact.

## Documentation screenshots

The images in `docs/images/screens/` are generated, not hand-captured:
`python build/docs_screenshots.py` starts the app on a throwaway database with
made-up sample data, drives a headless Edge/Chrome/Chromium through each screen
and rewrites the PNGs (pass screen names to redo just some; set `BROWSER` if the
browser is not found). Re-run it after changing how a page looks.

