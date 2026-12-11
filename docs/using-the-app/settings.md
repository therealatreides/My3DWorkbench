# Settings

The fixed set of **global defaults**. The key set cannot be extended; new keys are
rejected.

![The Settings page with the machine rate and global cost settings](../images/screens/settings.png)

## Cost defaults

| Key | Default | Meaning |
|---|---|---|
| `material_efficiency_factor` | 1.1 | multiplier for waste and support material |
| `labor_hourly_rate` | 20 | labor cost per hour |
| `printer_cost` | 499 | purchase price of the printer |
| `additional_upfront_cost` | 100 | upgrades made when the printer was brought up to speed |
| `annual_maintenance_cost` | 75 | repair and maintenance per year |
| `estimated_life_years` | 3 | expected useful life |
| `estimated_uptime_fraction` | 0.5 | fraction of the year spent printing (0–1) |
| `power_consumption_watts` | 150 | average draw while printing |
| `electricity_cost_kwh` | 0.10643 | electricity rate per kWh |
| `printer_cost_buffer_factor` | 1.3 | safety multiplier on the machine rate |
| `print_time_rate_override` | blank | force a fixed machine rate per print-hour |

The Settings page also shows the derived **machine rate**. How it is computed is
in [Cost engine](../cost-engine.md). Numeric values are capped at 1 trillion so
every product stays finite.

## Other settings

- **`currency_code`** — three uppercase letters (for example `EUR`), or blank for USD.
- **`maintenance_period_days`** — whole positive days (for example `45`, at most
  100 years), or blank to turn the maintenance flag off. See [Printers](printers.md).

## Editing and resetting

- Saving several settings at once is all-or-nothing.
- Resetting one setting returns it to its seeded default (it is not removed).
  The page warns before discarding unsaved edits to other settings.
- Descriptions you have customised are never overwritten by an upgrade.
