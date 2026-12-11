# Configuration

## Environment variables

| Variable              | Default                              | Purpose                          |
|-----------------------|--------------------------------------|----------------------------------|
| `MY3DWORKBENCH_HOST`  | `0.0.0.0`                            | bind address                     |
| `MY3DWORKBENCH_PORT`  | `8080`                               | port                             |
| `MY3DWORKBENCH_HOME`  | the app's install folder (see below) | data folder (DB + uploads)       |
| `MY3DWORKBENCH_DB`    | `<data dir>/My3DWorkbench.db`        | SQLite file location             |
| `MY3DWORKBENCH_UPLOADS` | `<data dir>/uploads`              | uploaded pictures                |
| `MY3DWORKBENCH_LOG`     | unset                              | append all server output to this file — **required when running without a console** (scheduled tasks, launchd, systemd)    |
| `SEED_DEMO`           | unset                                | `1` = also load sample data      |

The data folder default is **local to the install** — the data lives where
the app lives, never in the OS app-data folder (all overridable, any
folder works):

* **Dev checkout / Raspberry Pi:** the repo itself — `my3d_workbench/My3DWorkbench.db`
  + `my3d_workbench/uploads/` + `my3d_workbench/resources.json`
* **`pip install my3dworkbench`:** next to the installed package (site-packages)
* **Bundled binary:** the folder the executable lives in

Each install therefore owns its own data. (Before the rename, data likewise
lived in the project folder — `spool.db` + `uploads/`; either keep both
pointed at those files with `MY3DWORKBENCH_DB` / `MY3DWORKBENCH_UPLOADS`, or
drop them into your install's data folder.)

## Backups and resets

Everything lives in the data dir — `My3DWorkbench.db`, `uploads/`, and the
user-editable `resources.json` file (default: *local to the install* — for
a repo checkout that's the `my3d_workbench/` folder itself; all overridable,
see above). Copy all three and you're backed up.

**Back to defaults:** delete `My3DWorkbench.db` (settings reseed on next start) —
filament/model data is user data and will not come back.

To start the server unattended with a log file, see [Running as a service](running-as-a-service.md).
