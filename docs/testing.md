# Testing

A zero-dependency suite lives in `tests/` — plain asserts plus a small runner, so
it needs **nothing extra** (no pytest, no network).

## Running it

```bash
.venv/Scripts/python tests/run_tests.py     # Windows
.venv/bin/python tests/run_tests.py         # Linux / Pi
node --test tests/*.test.cjs                # browser-side logic (needs Node 18 or newer)
```

Exit code 0 and `ALL GREEN` means pass. Run the Python tests **through
`run_tests.py`**: it uses a temporary database and uploads directory (never your
real data dir — which is *local to the install* by default: the repo's
`my3d_workbench/` folder for a dev checkout). Test modules are discovered
automatically; functions are numbered `test_NN_name`.

> The live-server test binds a **random localhost** port (no internet needed)
> and always kills its subprocess in a `finally`. If you Ctrl-C mid-test, one
> stray `run.py` may linger on its port — harmless; end the task if you care.

### Test safety

`tests/test_api.py` creates and deletes records, so it refuses to load
(`tests/_guard.py`) unless `MY3DWORKBENCH_DB` points inside the system temp
folder. Importing it by hand can therefore never write to your real inventory;
`run_tests.py` always supplies a throwaway database. `tests/test_db_guard.py`
proves the refusal.

## What is covered

| Area | Where | What it checks |
|---|---|---|
| Cost engine | `test_cost.py` | machine-rate derivation at the defaults, per-model cost and suggested prices, per-printer override merging, zero-cost edge cases, and the worked examples in [Cost engine](cost-engine.md) |
| REST API | `test_api.py` | validation (reject, don't coerce), cascades, search semantics, uploads, JSON error envelopes, the 413 handler, the path-traversal guard, bulk-settings atomicity, the exact multipart field shapes the browser sends, and a live `run.py`/waitress subprocess hammered by 8 concurrent threads; responses are checked with a strict JSON parser (no `Infinity` tokens) |
| Settings | `test_api.py` | the fixed key registry; `DELETE` resets to the seeded default (the old behavior silently made a deleted rate $0 until restart); `maintenance_period_days` validation and atomic bulk updates; descriptions that drop the old worksheet note, rebase untouched defaults and keep customised ones |
| Printers | `test_api.py` | per-printer overrides and `?printer=` previews (blank restores global), and real-calendar validation of the last-maintenance date (leap days, `2026-02-30`, date-times, booleans); the card and banner rendering is client-side JS over those API-verified fields |
| Models | `test_api.py` | material line items (create, replace, clear, caps, bad rows leave data untouched, cascade), filament associations and pinned grams, and cross-references from filaments |
| Filaments | `test_api.py`, `test_filament_csv.py` | hex color and temperature fields (forms, caps, junk, legacy-database migration); bulk delete with a mixed selection; CSV import (header aliases, delimiters, BOM and Unicode, number cleaning, per-row reasons, all-invalid → 400, limits, template round-trip); CSV export (round-trips through the importer, plain decimals, blank temperatures, formula neutralizing) |
| Brands and types | `test_api.py` | migration and backfill, renaming across spools, collision rejection, usage counts and unused-only deletion, parallel saves creating each name once, the database refusing a second spelling |
| Duplicates | `test_api.py`, `test_filament_duplicates.py`, `test_names.py` | look-alike names (case, spacing, accent encoding, full-width, invisible characters) share one entry and one group; merge re-points model links, combines pinned grams, optionally adds stock, deletes pictures, rejects bad ids and non-duplicates and changes nothing on failure; CSV import skips repeats unless allowed; the `matches` endpoints; blank-after-normalization names are rejected; the demo seed runs once, only on an empty workbench |
| Security | `test_api.py` | validation hardening (booleans, ids, capped money, no script-scheme links) and the local-network guard: the pure classifier (loopback, RFC 1918, IPv6 ULA, link-local, IPv4-mapped IPv6 allowed; public, TEST-NET, multicast, unparseable, `None` denied) and, through the live app, `403` with the standard envelope for public sources even on a `POST` |
| Failure handling | `test_api.py` | simulated database write failures roll back bulk settings and model edits, and failed image replacements keep the original upload without leaving a new file |
| Browser logic | `*.test.cjs` | `settings-ui` (legacy currency display, unsaved-edit warning), `filament-lookups-ui` (saved-name pickers, blank hex shows no swatch), `color-match` (CIEDE2000 against published reference pairs, inventory filtering and ordering, photo palette and coordinate mapping), `duplicate-guards-ui` (a double-click creates one record, and the test fails when the guard is removed) |
| Documentation | `test_docs.py` | every relative link and anchor resolves, every page is linked from the README, and every `/api` route is documented (and vice versa) |
