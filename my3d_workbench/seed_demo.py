"""Optional demo data (SEED_DEMO=1 python run.py). Idempotent."""
from . import db, filament_store


def seed_demo(app):
    with app.app_context():
        # Only a completely empty workbench gets demo data: checking one table
        # would re-add the demo model and printer after the user deleted spools.
        if any(db.query_one(f"SELECT 1 FROM {table} LIMIT 1")
               for table in ("filaments", "models", "printers")):
            return
        fid = filament_store.save(db.get_db(), {
            "color_name": "Cobalt Blue", "type": "PLA", "brand": "Generic",
            "purchase_link": "https://example.com/spool", "spool_weight_g": 1000,
            "cost_per_spool": 20.0, "current_stock_g": 1250, "image_path": "",
            "notes": "Demo spool", "hex_color": "", "bed_temp_c": 0, "nozzle_temp_c": 0})
        db.execute(
            """INSERT INTO models (name, purpose, description, filament_amount_g,
                                   print_time_hr, labor_min, notes)
               VALUES (?,?,?,?,?,?,?)""",
            ("Benchy Demo", "Profit", "Sample boat model.", 100, 1.2, 15, "Demo model"),
        )
        mid = db.query_one("SELECT MAX(id) v FROM models")["v"]
        db.execute("INSERT INTO model_filaments (model_id, filament_id) VALUES (?,?)", (mid, fid))
        # A sample printer with a few cost-setting overrides, so the Models
        # tab's per-printer preview has something to demonstrate.
        db.execute(
            "INSERT INTO printers (manufacturer, model_name, bed_size, notes) VALUES (?,?,?,?)",
            ("Bambu Lab", "P1S", "256 x 256 x 256 mm", "Demo printer"))
        pid = db.query_one("SELECT MAX(id) v FROM printers")["v"]
        for key, value in (("printer_cost", "1499"),
                           ("power_consumption_watts", "350"),
                           ("electricity_cost_kwh", "0.12")):
            db.execute("INSERT INTO printer_settings (printer_id, key, value) VALUES (?,?,?)",
                       (pid, key, value))
