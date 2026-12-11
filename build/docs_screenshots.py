"""Regenerate the documentation screenshots (docs/images/screens/*.png).

Starts the app on a throwaway database filled with made-up sample data (never
your real inventory), drives a headless Chromium-family browser through each
screen and saves a PNG. Standard library only.

    python build/docs_screenshots.py            # all screens
    python build/docs_screenshots.py color-matcher models-list

Set BROWSER to the path of Edge/Chrome/Chromium if it is not found automatically.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
OUT = os.path.join(ROOT, "docs", "images", "screens")

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome", "chromium", "chromium-browser", "microsoft-edge",
]

# name -> (url hash, window size, JS run in the page after it loads)
SHOTS = {
    "filaments-list": ("#/filaments", (1280, 1050), ""),
    "filament-edit": ("#/filaments", (1280, 1000), """
        await click('.card'); await click('[data-on=edit]'); await until('#fil-form');"""),
    "filament-duplicates": ("#/filaments", (1280, 900), """
        await click('[data-on=duplicates]'); await until('.dup-group');"""),
    "filament-import": ("#/filaments", (1280, 900), """
        await click('[data-on=import]'); await until('#imp-file');"""),
    "models-list": ("#/models", (1280, 470), ""),
    "model-detail": ("#/models", (1280, 1000), """
        await clickCard('Hex Wrench Holder'); await until('.modal');"""),
    "printers": ("#/printers", (1280, 420), ""),
    "color-matcher": ("#/color-matcher", (1280, 1100), """
        await until('#match-hex'); const hex = document.querySelector('#match-hex');
        hex.value = '#4a9a52'; hex.dispatchEvent(new Event('input')); await pause(300);"""),
    "resources": ("#/resources", (1280, 1000), ""),
    "settings": ("#/settings", (1280, 760), ""),
}

# ---------------------------------------------------------------- sample data
SPOOLS = [  # brand, type, color, hex, stock g, cost, bed, nozzle
    ("Bambu Lab", "PLA", "Mistletoe Green", "#3F8E43", 820, 19.99, 55, 220),
    ("Bambu Lab", "PLA", "Red", "#C12E1F", 640, 19.99, 55, 220),
    ("Bambu Lab", "PLA", "Gold", "#E4BD68", 310, 21.99, 55, 220),
    ("Bambu Lab", "PLA", "Jade White", "#FFFFFF", 0, 19.99, 55, 220),
    ("Polymaker", "PLA", "Cotton White", "#E6DDDB", 950, 18.99, 60, 210),
    ("Polymaker", "PLA", "Army Beige", "#CCA897", 480, 18.99, 60, 210),
    ("SUNLU", "PLA+", "Red", "#BC2726", 1000, 16.50, 60, 215),
    ("SUNLU", "PLA+", "Klein Blue", "#1729AB", 720, 16.50, 60, 215),
    ("Elegoo", "Rapid PLA+", "Ocean Blue", "#03A4E0", 560, 17.99, 60, 215),
    ("Elegoo", "Rapid PLA+", "Sakura Pink", "#FFE0E6", 230, 17.99, 60, 215),
    ("Overture", "PETG", "Space Gray", "#76797D", 880, 20.49, 75, 245),
    ("Overture", "PETG", "Grass Green", "#C4D802", 0, 20.49, 75, 245),
    ("Snapmaker", "PLA Matte", "Sage Green", "#A3B2A4", 400, 22.99, 60, 215),
    ("Prusament", "PETG", "Prusa Orange", "#EB5405", 950, 29.99, 85, 250),
    # two deliberate duplicates, for the Find Duplicates screen
    ("SUNLU", "PLA+", "Black", "#000000", 1000, 16.50, 60, 215),
    ("sunlu", "PLA+", "BLACK", "#000000", 350, 15.00, 60, 215),
]


def seed(api):
    ids = {}
    for brand, kind, color, hex_color, stock, cost, bed, nozzle in SPOOLS:
        spool = api("POST", "/api/filaments", {
            "color_name": color, "type": kind, "brand": brand, "spool_weight_g": 1000,
            "cost_per_spool": cost, "current_stock_g": stock, "hex_color": hex_color,
            "bed_temp_c": bed, "nozzle_temp_c": nozzle})
        ids[(brand, color)] = spool["id"]
    red, green, gold = ids[("Bambu Lab", "Red")], ids[("Bambu Lab", "Mistletoe Green")], ids[("Bambu Lab", "Gold")]
    api("POST", "/api/models", {
        "name": "Hex Wrench Holder", "purpose": "Profit", "filament_amount_g": 85, "print_time_hr": 2.5,
        "labor_min": 20, "description": "Wall-mounted holder for a metric hex key set.",
        "filament_ids": [red], "materials": [
            {"description": "Neodymium magnets", "quantity": 4, "unit_cost": 0.35},
            {"description": "Shipping box", "quantity": 1, "unit_cost": 1.2}]})
    api("POST", "/api/models", {
        "name": "Desk Cable Organizer", "purpose": "Personal", "filament_amount_g": 120, "print_time_hr": 4,
        "labor_min": 10, "filament_ids": [green, gold], "filament_grams": {str(green): 90, str(gold): 30}})
    api("POST", "/api/models", {
        "name": "Calibration Benchy", "purpose": "Personal", "filament_amount_g": 15, "print_time_hr": 0.7,
        "labor_min": 0, "filament_ids": [red]})
    api("POST", "/api/printers", {
        "manufacturer": "Bambu Lab", "model_name": "P1S", "bed_size": "256 x 256 x 256 mm",
        "last_maintenance": time.strftime("%Y-%m-%d", time.localtime(time.time() - 12 * 86400)),
        "notes": "Enclosed; prints PETG and ASA.", "printer_cost": 699, "power_consumption_watts": 350})
    api("POST", "/api/printers", {
        "manufacturer": "Creality", "model_name": "Ender-3 V3 SE", "bed_size": "220 x 220 x 250 mm",
        "last_maintenance": time.strftime("%Y-%m-%d", time.localtime(time.time() - 120 * 86400)),
        "notes": "Workhorse for PLA.", "printer_cost": 199, "power_consumption_watts": 270})


# ------------------------------------------------------------------- plumbing
def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def find_browser():
    for candidate in [os.environ.get("BROWSER", "")] + BROWSERS:
        found = candidate if candidate and os.path.isfile(candidate) else shutil.which(candidate or "")
        if found:
            return found
    sys.exit("No Edge/Chrome/Chromium found. Set the BROWSER environment variable.")


def make_proxy(app_port, page_script):
    """Serve the app, with a script injected into the page, in front of the real server."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            try:
                reply = urllib.request.urlopen(f"http://127.0.0.1:{app_port}{self.path}", timeout=20)
                body, kind, status = reply.read(), reply.headers.get("Content-Type", ""), 200
            except urllib.error.HTTPError as err:
                body, kind, status = err.read(), err.headers.get("Content-Type", ""), err.code
            if self.path.split("?")[0] == "/":
                body = body.replace(b"</body>", page_script.encode() + b"</body>")
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def build_page_script():
    actions = {name: code for name, (_hash, _size, code) in SHOTS.items()}
    return """<script>
    const pause = (ms) => new Promise((r) => setTimeout(r, ms));
    const until = async (selector) => { for (let i = 0; i < 100 && !document.querySelector(selector); i++) await pause(50); };
    const click = async (selector) => { await until(selector); document.querySelector(selector).click(); await pause(400); };
    const clickCard = async (text) => {
      await until('#app .card');
      [...document.querySelectorAll('#app .card')].find((c) => c.textContent.includes(text)).click(); await pause(400);
    };
    const ACTIONS = %s;
    addEventListener('load', async () => {
      const name = new URLSearchParams(location.search).get('shot');
      await until('#app .card, #app .matcher, #app table, #app .toolbar');
      await pause(500);
      await (new Function('click', 'clickCard', 'until', 'pause', 'return (async () => {' + (ACTIONS[name] || '') + '})()'))(click, clickCard, until, pause);
    });
    </script>""" % json.dumps(actions)


def main(wanted):
    browser = find_browser()
    scratch = tempfile.mkdtemp(prefix="m3wb-shots-")
    app_port = free_port()
    env = dict(os.environ, MY3DWORKBENCH_HOST="127.0.0.1", MY3DWORKBENCH_PORT=str(app_port),
               MY3DWORKBENCH_DB=os.path.join(scratch, "shots.db"),
               MY3DWORKBENCH_UPLOADS=os.path.join(scratch, "uploads"))
    env.pop("SEED_DEMO", None)
    server = subprocess.Popen([sys.executable, os.path.join(ROOT, "run.py")], cwd=ROOT, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        base = f"http://127.0.0.1:{app_port}"
        for _ in range(100):
            try:
                urllib.request.urlopen(base + "/api/health", timeout=2)
                break
            except OSError:
                time.sleep(0.2)
        else:
            sys.exit("The app did not start.")

        def api(method, path, body):
            request = urllib.request.Request(base + path, method=method, data=json.dumps(body).encode(),
                                             headers={"Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(request, timeout=20))

        seed(api)
        proxy = make_proxy(app_port, build_page_script())
        os.makedirs(OUT, exist_ok=True)
        for name, (route, (width, height), _code) in SHOTS.items():
            if wanted and name not in wanted:
                continue
            target = os.path.join(OUT, name + ".png")
            profile = tempfile.mkdtemp(prefix="m3wb-profile-")
            subprocess.run([browser, "--headless", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                            f"--user-data-dir={profile}", f"--window-size={width},{height}",
                            "--force-device-scale-factor=1", "--virtual-time-budget=9000",
                            f"--screenshot={target}",
                            f"http://127.0.0.1:{proxy.server_port}/?shot={name}{route}"],
                           capture_output=True, timeout=90)
            shutil.rmtree(profile, ignore_errors=True)
            print(f"{name}: {os.path.getsize(target) // 1024} KB" if os.path.exists(target) else f"{name}: FAILED")
    finally:
        server.terminate()
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    main(set(sys.argv[1:]))
