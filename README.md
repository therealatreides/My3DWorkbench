# My 3D Workbench — 3D Prints Management

A small, local web app for running a 3D-printing workflow. It runs on Windows,
macOS and Linux (including a Raspberry Pi) with **no internet access needed at
runtime**, no external CDNs and no frontend framework: plain Flask + SQLite +
vanilla JS.

![The Filaments page showing the spool inventory with search, filters and inventory tools](https://github.com/therealatreides/My3DWorkbench/blob/main/docs/images/screens/filaments-list.png)

*Screenshots in this documentation show made-up sample data.*

## What it does

- **Filaments** — your spool inventory, in stock and out of stock: hex colors,
  bed and nozzle temperatures, CSV import and export, saved brands and types,
  duplicate finding and merging, bulk delete.
- **Models** — a catalog of prints with the filaments they use, extra material
  line items (dowels, magnets, boxes) and a live cost with suggested prices.
- **Printers** — your fleet, each with its own cost-setting overrides and a
  last-maintenance date with an overdue flag. Any model's cost can be previewed
  on any printer.
- **Color Matcher** — finds the spool in your inventory closest to a color you
  pick, type, sample from a photo or lift from the screen.
- **Resources** — a searchable directory of common 3D-printing websites for
  models, design, slicing, troubleshooting, filament, and printer control.
- **Settings and cost engine** — global cost defaults and a pricing engine
  ported 1:1 from a spreadsheet used for years.

## Quick start

Requires **Python 3.10+**. From the folder that contains `run.py`:

```bash
python3 -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Then open `http://localhost:8080`. Add `SEED_DEMO=1` before `python run.py` for
sample data. There is no login: it is built for a trusted local network (see
[Security](docs/security.md)).

## Documentation

| I want to… | Read |
|---|---|
| Install it on Windows, macOS, Linux or a Raspberry Pi, or use a prebundled release | [Install and run](docs/install.md) |
| Change the port, data folder or logging, or back up my data | [Configuration](docs/configuration.md) |
| Start it automatically on boot | [Running as a service](docs/running-as-a-service.md) |
| Know what is and is not protected | [Security](docs/security.md) |
| Manage spools, imports, exports, brands and duplicates | [Filaments](docs/using-the-app/filaments.md) |
| Cost a model | [Models](docs/using-the-app/models.md) |
| Track printers and maintenance | [Printers](docs/using-the-app/printers.md) |
| Match a color to my inventory | [Color Matcher](docs/using-the-app/color-matcher.md) |
| Find common 3D-printing websites | [3D Printing Resources](docs/using-the-app/resources.md) |
| Change the global cost defaults | [Settings](docs/using-the-app/settings.md) |
| Understand the pricing math | [Cost engine](docs/cost-engine.md) |
| Script the app | [API reference](docs/api.md) |
| Find my way around the code and database | [Architecture](docs/architecture.md) |
| Run or write tests | [Testing](docs/testing.md) |

Contributors and AI coding agents: read [AGENTS.md](AGENTS.md) for the project
conventions and for which document to update when behavior changes.

## Donations

To support this project, you can make a donation to the current maintainer:

### Paypal:

[![Paypal](https://github.com/therealatreides/My3DWorkbench/blob/main/docs/images/paypal_btn_donateCC_LG_1.gif)](https://www.paypal.com/donate/?hosted_button_id=E6BPVFVTQ6TKU)

### Cashapp: $MuadDibttv

<img src="https://github.com/therealatreides/My3DWorkbench/blob/main/docs/images/cashapp_qr.png" alt="Cashapp QR for $MuadDibttv" width="265px">
