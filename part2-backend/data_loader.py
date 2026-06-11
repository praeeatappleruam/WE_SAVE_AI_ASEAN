"""
WE SAVE — Data Loader
Loads all JSON data files once at startup and provides
cached access throughout the application.
"""

import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"

def _load(path: Path) -> dict | list:
    with open(path, encoding="utf-8") as f:
        return json.load(f)

# ── Load all data at import time ──────────────────────────────
roads            = _load(DATA_DIR / "hatyai_roads.json")
shelters         = _load(DATA_DIR / "hatyai_shelters.json")
users            = _load(DATA_DIR / "vulnerable_registry.json")
flood_zones      = _load(DATA_DIR / "gisdra_flood_zones.json")
water_sensors    = _load(DATA_DIR / "thaiwater_sensors.json")
dashboard_data   = _load(OUTPUT_DIR / "dashboard_data.json")
offline_packages = _load(OUTPUT_DIR / "offline_packages.json")
priority_queue   = _load(OUTPUT_DIR / "priority_queue.json")
road_scores      = _load(OUTPUT_DIR / "road_scores.json")

# ── Quick lookup dicts ────────────────────────────────────────
users_by_id    = {u["user_id"]: u for u in users}
shelters_by_id = {s["id"]: s for s in shelters}
packages_by_user = {p["user_id"]: p for p in offline_packages}
