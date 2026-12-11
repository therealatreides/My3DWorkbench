# Running as a service

Run the server on startup with no person in front of a console.

The launcher is console-safe either way: set `MY3DWORKBENCH_LOG` and *all*
server output goes to that file (line-buffered, appended, UTF-8) instead of
crashing on the missing console. Every recipe below is just "start the same
process + log file + a service manager that restarts it".

**Windows — Task Scheduler** (either works; pick by what you want to see):

* *Run whether user is logged on or not* (true background service):
  ```
  program:  C:\...\my3dworkbench.exe          (or C:\...\python run.py in your venv)
  env vars: MY3DWORKBENCH_LOG=C:\Logs\My3DWorkbench\server.log   ← required here
  trigger : At startup  (check “Run as soon as possible after a scheduled start is missed”)
  ```
* *Run only when user is logged on*: a normal console window opens at login —
  then `MY3DWORKBENCH_LOG` is optional and `Ctrl+C` in the window stops it.

**macOS — launchd (LaunchAgent, per user):**
`~/Library/LaunchAgents/io.my3dworkbench.server.plist`
```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>io.my3dworkbench.server</string>
  <key>ProgramArguments</key>
  <array><string>/path/to/my3dworkbench</string></array>  <!-- or: python + path/to/run.py -->
  <key>EnvironmentVariables</key><dict>
    <key>MY3DWORKBENCH_LOG</key><string>~/Library/Logs/My3DWorkbench/server.log</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>/dev/null</string>
  <key>StandardErrorPath</key><string>/dev/null</string>
</dict></plist>
```
```bash
mkdir -p ~/Library/Logs/My3DWorkbench
launchctl load ~/Library/LaunchAgents/io.my3dworkbench.server.plist   # `launchctl unload` to stop
```
(`launchd` resolves `~` in paths; a system-wide daemon wants `LaunchDaemons` + a
real user for the data dir — for a personal LAN server, the LaunchAgent above
is the right size.)

**Linux / Pi — systemd user service (recommended)**:
`~/.config/systemd/user/my3dworkbench.service`
```ini
[Unit]
Description=My 3D Workbench (user service)

[Service]
ExecStart=/home/pi/My3DWorkbench/.venv/bin/python /home/pi/My3DWorkbench/run.py
Environment=MY3DWORKBENCH_LOG=/home/pi/My3DWorkbench/logs/server.log
Restart=on-failure

[Install]
WantedBy=default.target
```
```bash
mkdir -p ~/My3DWorkbench/logs
systemctl --user enable --now my3dworkbench
journalctl --user -u my3dworkbench     # or: cat ~/My3DWorkbench/logs/server.log
```
A *system* unit also works (see [Raspberry Pi: system service](#raspberry-pi-system-service) below) but user units are
simpler and keep data owned by the user.

## Raspberry Pi: system service

`waitress` is a hard runtime dependency: the production WSGI server that
`run.py` boots directly (no dev-server fallback anymore).

**systemd unit** (`/etc/systemd/system/my3dworkbench.service`; paths assume the clone
lives in `~/My3DWorkbench` — adjust if it is elsewhere):

```ini
[Unit]
Description=My 3D Workbench - 3D Prints Management
After=network-online.target
Wants=network-online.target

[Service]
User=pi
WorkingDirectory=/home/pi/My3DWorkbench
ExecStart=/home/pi/My3DWorkbench/.venv/bin/python run.py
Restart=on-failure
Environment=MY3DWORKBENCH_HOST=0.0.0.0
Environment=MY3DWORKBENCH_PORT=8080

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable --now my3dworkbench
# LAN access: http://<machine-ip>:8080
# firewall (optional):  sudo ufw allow 8080
```

Backups and resetting to defaults are covered in [Configuration](configuration.md#backups-and-resets).
