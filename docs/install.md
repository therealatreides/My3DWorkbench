# Install and run

Runtime dependencies are **Flask** and `waitress`, the production WSGI
server (a hard requirement — the launcher fails loudly if it is missing).
Requires **Python 3.10+**. The app lives **at the root of this repository**
— `run.py`, `my3d_workbench/` (the package), and `tests/` sit together at
the root — so work from whichever folder the repo cloned into (the one
containing `run.py`).

## Windows

PowerShell or Command Prompt, in the project folder (the one containing `run.py`):

```powershell
py -3 -m venv .venv                     # "py -3" = newest installed Python 3; or `python` if that is 3.10+
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

* No `py` launcher? Install Python 3.10+ from python.org (tick *Add python.exe to PATH*).
* Optional demo data (1 spool + 1 model + 1 printer): `$env:SEED_DEMO = "1"; python run.py`.
* Stop the server with `Ctrl+C`.

## macOS / Linux desktop

Terminal, in the project folder:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python run.py
```

* Homebrew Python is fine too: `brew install python@3.12`, then `python3.12 -m venv .venv`.
* Optional demo data: `SEED_DEMO=1 python run.py`.

## Raspberry Pi (4 or 5, Raspberry Pi OS 64-bit)

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip     # the venv module; no-op if already present
cd ~/My3DWorkbench    # the folder that contains run.py (here the repo clone)
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python run.py
```

* Raspberry Pi OS (bookworm and newer) ships Python 3.11, so there is nothing
  to install — the `apt` line above only guarantees `python3-venv` exists.
* Optional demo data: `SEED_DEMO=1 python run.py`.

## All platforms

Open `http://localhost:8080` — or, from another machine on the same LAN,
`http://<machine-ip>:8080` (the app binds `0.0.0.0` by default). Requests
from outside the LAN (public source IPs) are refused with a 403 — the app
never serves clients beyond loopback / private / link-local ranges (see
[Security](security.md)).

## Or install it as a command (wheel)

The same app can be packaged and installed once, then started by name — no
repo checkout needed at runtime:

```bash
pip wheel . -w dist                          # build once (needs hatchling, fetched by pip)
pip install dist/my3dworkbench-*.whl
my3dworkbench                                # starts the server on :8080
```

(`pipx install dist/my3dworkbench-*.whl` works too. Same env vars on every
flavor — and by default each install keeps its own data local to itself,
see [Configuration](configuration.md).)

## Releases (prebundled, no Python needed)

Each `vX.Y.Z` tag pushes a **GitHub Actions** build that bundles the app
(PyInstaller) per platform and posts these to **GitHub → Releases**:

| File | For |
|------|-----|
| `My3DWorkbench-X.Y.Z-windows-x86_64.exe` | Windows — run it; stop with `Ctrl+C` in the console window |
| `My3DWorkbench-X.Y.Z-macos-arm64.tar.gz` | macOS / Apple Silicon (Intel Macs: use the wheel above) |
| `My3DWorkbench-X.Y.Z-linux-x86_64.tar.gz` | Linux (incl. x86-64 Pis) |
| `my3dworkbench-X.Y.Z-py3-none-any.whl` | `pip`/`pipx` on any platform |

Same env vars on every flavor (`MY3DWORKBENCH_*`, see [Configuration](configuration.md)). By default
each install keeps its data **local to itself** — the exe in the folder the
exe lives in, the pip install next to its package. macOS binaries
are not code-signed: Gatekeeper may block a first double-click (right-click →
Open, or run it in a terminal — it's a local server, not a GUI app).

**Cutting a release:** bump `version` in `pyproject.toml`, commit, then
`git tag vX.Y.Z && git push --tags` — the workflow gates on the full test
suite, then builds, smoke-tests, and publishes the assets.

Next: [Configuration](configuration.md) for data locations and environment variables, and [Running as a service](running-as-a-service.md) to start it automatically.
