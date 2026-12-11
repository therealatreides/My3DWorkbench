# Filaments

Your spool inventory — in stock **and** out of stock alike. Each spool has a color
name, type, brand, optional purchase link (`http(s)://` only), spool weight (g),
cost per spool, **current stock (g)** (0 = out of stock), notes and an optional
picture. The cost per kg is derived (`cost_per_spool ÷ spool weight in kg`), not stored.

Each spool can also carry a **hex color code**, shown as the spool's thumbnail
when there is no photo, plus **bed and nozzle temperatures** (0 = not set).

## The page

![The Filaments page](../images/screens/filaments-list.png)

- **Add filament** stays beside the page title.
- The **Inventory tools** panel always shows **Import CSV**, **Export CSV**,
  **Find Duplicates**, **Edit Brands** and **Edit Types**.
- **Search & filter** narrows the list. Filaments are searchable by color or
  brand, **filterable by brand, color, type or stock status**, and
  **sortable by color, brand or type** (A→Z / Z→A; your choice is remembered).
- The row above the results shows the count, the sort order and **Select…** for
  bulk actions.
- Opening a spool shows its detail, including the **models that use it**.

### Selecting and deleting several spools

**Select…** enters select mode: pick any handful of spools and delete them in
one go. Model links to deleted spools disappear and their pictures are removed.

## Hex color

The hex field accepts six digits with or without `#`, in any case (`1a2b3c`,
`#1A2B3C`), and stores `#rrggbb`. A spool with no color shows **Choose
color…** instead of a swatch; clearing the field removes the swatch. Junk such
as `abc` or `zzz` is rejected.

## Brands and types

![The Edit filament form with saved Brand and Type pickers and the hex color field](../images/screens/filament-edit.png)

Brand and type are chosen from saved lists but can also be typed.

- In **Add filament** and **Edit filament**, type a new Type or Brand, or use the
  arrow beside the field to choose a saved name. New names are added when you
  save the spool.
- Names are reused whenever you save or import a spool, and ignore case, repeated spaces, invisible characters and different
  encodings of the same accent; the first spelling you used is kept. `PLA` and
  `PLA+` stay distinct.
- Use **Edit Brands** or **Edit Types** to correct a saved name across all linked
  spools. Renaming to a name that already exists is rejected rather than merging.
  **Delete** is available only when no spool (including out-of-stock spools)
  uses the selected name.
- Deleting the last spool does not delete its brand or type.
- The Color Matcher only reads these lists.

## Importing from CSV

![The Import CSV dialog](../images/screens/filament-import.png)

**Import CSV** adds spools from a file. Imports are **additive** — they never
modify or delete existing spools.

- Recognized headers: **Color**\*, **Type**\*, **Brand**, **Spool weight (g)**\*,
  **Cost per spool**\*, **Stock (g)**, **Purchase link**, **Hex color**,
  **Bed temp (°C)**, **Nozzle temp (°C)**, **Notes** (\* required). Other
  spellings such as “Name”, “Material”, “Price”, “Weight (g)” or “Nozzle
  temperature” are fine.
- Comma, semicolon, tab or pipe separated; UTF-8 (with or without BOM) or Latin-1;
  up to 2 MB and 5000 rows.
- A row whose brand, color and type already exist — in your inventory or earlier
  in the same file — is **skipped as a duplicate**, so uploading a file twice
  cannot double the inventory. Tick **Also import rows whose brand, color and
  type already exist** to import them anyway.
- Rows with problems (a bad number, an invalid hex code, a non-`http(s)` link)
  are skipped with their row number and reason; the good rows still import.
- **Download a CSV template** in the dialog for the expected headers.

## Exporting to CSV

**Export CSV** downloads every spool (in and out of stock; filters are ignored)
as `filaments-YYYY-MM-DD.csv`, using the importer's own headings so the file can
be re-imported. Temperatures of 0 are left blank. Text cells that begin with `=`,
`+`, `-` or `@` get a leading `'` so spreadsheets do not run them as formulas
(re-importing keeps that apostrophe). Importing an export back into the same
inventory skips every row as a duplicate unless you tick the override.

## Finding and merging duplicates

![The Find duplicate filaments dialog showing one group with a keeper selected](../images/screens/filament-duplicates.png)

**Find Duplicates** lists groups of spools with the same **brand, color name and
type** (ignoring case, spacing, invisible characters and accent encoding; a
blank brand only matches another blank brand).

- Pick the spool to keep in each group (the one with the most stock is suggested)
  and click **Remove**. The others are deleted; models that used them switch to
  the kept spool. A model using both keeps the combined pinned grams when both
  were pinned, otherwise it goes back to splitting its grams evenly.
- **Add the removed spools' remaining stock to the kept spool** is off by
  default, because it would double-count stock for accidental duplicates.
- Pictures of removed spools are deleted. The merge is all-or-nothing.

## Preventing accidental duplicates

- The save buttons lock while a save is running, so a double-click cannot
  create two spools.
- Adding or editing a spool that matches an existing one asks “Save anyway?”.
  Editing a spool without changing its brand, color or type does not.
- Two real spools of the same color remain possible: just confirm the warning.
