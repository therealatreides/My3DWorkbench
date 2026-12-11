# Color Matcher

Finds the spools in your inventory closest to a target color, ranked by
**CIEDE2000** (a lower ΔE00 means a closer match). Swatches are approximations:
lighting and finish affect real prints. No external catalog is searched.

![The Color Matcher with a green target and the closest spools ranked](../images/screens/color-matcher.png)

## Target Color

One card holds **Target Color** and **Inventory Filters**. Target Color shows a
swatch beside the editable hex value and an RGB readout. Set the color by:

- entering six hex digits (with or without `#`);
- **Pick Color**, the system color picker;
- **Screen Eyedropper**, on browsers and secure connections that support it;
- **Photo Sample** — choose a PNG, JPEG or WebP (or drop one onto the panel), then
  click a pixel or one of the suggested colors. Limits: 12 MiB, 16 megapixels, 8192
  pixels per side. Photos are read in your browser and never uploaded or saved.

## Inventory Filters

- Only spools with a valid hex color take part; spools without one are listed as
  skipped, with a link to the Filaments page to add a color.
- **Include out-of-stock** is on by default, so spools at 0 g still match. Untick it
  to match only spools with stock remaining.
- Filter by brand or material. Both lists come from the saved brands and types on
  the Filaments page and include names with no matching spool. The matcher only
  reads them; new names are added only by saving filaments.

## Closest spools

The **Closest spools** panel compares your target side by side with the best
match, followed by other ranked spools in compact cards (**Show more matches**
reveals more). Select a spool name to open its inventory details.
