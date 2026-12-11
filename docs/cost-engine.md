# Cost engine

All logic lives in `my3d_workbench/cost.py`.

**Machine rate** (computed live from `settings`):

```
total_investment    = printer_cost + additional_upfront_cost
lifetime_cost       = total_investment + annual_maintenance × life_years
uptime_hours        = 8760 × uptime_fraction
capital_per_hr      = lifetime_cost / (uptime_hours × life_years)
electrical_per_hr   = (watts / 1000) × electricity_rate
print_time_rate     = (capital_per_hr + electrical_per_hr) × buffer_factor
```

Defaults (499 + 100, 75/yr, 3 yr, 50% uptime, 150 W, $0.10643/kWh, ×1.3)
→ **≈ $0.10 per print-hour**. A `print_time_rate_override` setting can pin the
rate manually (sheet cell C5).

**Per-printer settings:** each printer may override any of these keys
(`printer_settings`; blank in the form = use the global value). Cost
calculation merges `global ← printer overrides` (`cost.merge_settings()`), so
the same engine serves both the base price and any "what would this cost on
that printer?" preview. The list of overridable keys is `COST_SETTING_KEYS` in
`cost.py` — the single source of truth shared by Settings validation and the
Printers routes.

**Per-model cost** (from the `Calculation Sheet`):

```
part material   = Σ_filament (grams_f / 1000) × cost_per_kg × efficiency_factor
labor cost      = (labor_min / 60) × labor_hourly_rate
machine cost    = print_time_hr × print_time_rate
extra materials = Σ_line item (quantity × unit_cost)   ← dowels, magnets, boxes
TOTAL cost      = part material + labor cost + machine cost + extra materials

Suggested price (50/60/70%) — computed on the TOTAL, so material line items
inflate the suggested price as well.
  price = TOTAL / (1 − margin)      (sheet G52–G56)
```

(Packaging/shipping are handled as ordinary material line items — e.g. a
"shipping box" row with its quantity and unit price — rather than a separate
"landed price" concept.)
`cost_per_kg` is derived, not stored: `cost_per_spool ÷ (spool_weight_g/1000)`.

Everything recalculates instantly when you edit a filament, a model, or a
setting — nothing in the pricing math is denormalized.

## Worked examples

These figures are checked by `tests/test_cost.py` and the API tests.

- **Machine rate at the defaults:** computed **$0.10228/hr** =
  $(499+100)+75×3 / (8760×0.5×3) + 150W×$0.10643, ×1.3.
- **Sample model:** 100 g of $20/kg PLA → material $2.20 (×1.1 efficiency),
  15 min labor @ $20/hr → $5.00, 1 print-hour → $0.10 →
  **total $7.30, suggested price at 50% margin $14.60**. Changing
  `labor_hourly_rate` to 25 moves the total to **$8.55**.
- **Per-printer overrides:** a printer overriding `printer_cost`, watts and
  electricity rate gives a blended machine rate verified by hand (for example
  $1,499 + 350 W @ $0.12 → **$0.2351/hr**; clearing the watts override and
  doubling the buffer → **$0.3136/hr**). Sending an override **blank** restores
  the global value.

See [Using the app: Printers](using-the-app/printers.md) and [Models](using-the-app/models.md) for where these numbers appear.
