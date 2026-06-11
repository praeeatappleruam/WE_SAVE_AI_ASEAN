"""
WE SAVE — Step 1: Generate Hat Yai Demo Dataset
================================================
Generates realistic synthetic data mirroring Hat Yai geography for demo.

NOTE: For production, replace this with:
  - OSM data via QGIS or GeoFabrik download
  - Thailand contour lines from สวทช. mentor
  - GISDRA flood zone + obstruction layer from gistda.or.th

Hat Yai center: 7.0078° N, 100.4763° E
"""

import json
import random
import math
import os
import numpy as np
import pandas as pd
from datetime import datetime

random.seed(42)
np.random.seed(42)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Hat Yai bounding box
LAT_MIN, LAT_MAX = 6.985, 7.025
LON_MIN, LON_MAX = 100.455, 100.500
CENTER_LAT, CENTER_LON = 7.0078, 100.4763

print("=" * 60)
print("WE SAVE — Part 1: Hat Yai Demo Data Generator")
print("=" * 60)

# ─────────────────────────────────────────────────────────────
# HELPER FUNCTIONS
# ─────────────────────────────────────────────────────────────

def haversine_distance(lat1, lon1, lat2, lon2):
    """Distance in meters between two lat/lon points."""
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

def random_point_near(lat, lon, max_meters=500):
    """Random lat/lon within max_meters of a center point."""
    dlat = (random.uniform(-max_meters, max_meters) / 111000)
    dlon = (random.uniform(-max_meters, max_meters) / (111000 * math.cos(math.radians(lat))))
    return lat + dlat, lon + dlon

def assign_slope_from_zone(lat, lon):
    """
    Simulate slope based on Hat Yai geography:
    - City center (around Hat Yai station): flat (0-2%)
    - Northern suburbs: moderate (2-6%)
    - Eastern hills: steep (5-12%)
    - Southern lowlands near U-Tapao: very flat (0-1%)
    """
    dist_from_center = haversine_distance(lat, lon, CENTER_LAT, CENTER_LON)

    # Eastern zone = hillier
    if lon > 100.485 and lat > 7.005:
        base = random.uniform(4, 12)
    # Northern zone = moderate
    elif lat > 7.010:
        base = random.uniform(2, 7)
    # Southern lowland
    elif lat < 6.995:
        base = random.uniform(0, 1.5)
    # City center
    elif dist_from_center < 500:
        base = random.uniform(0, 2)
    else:
        base = random.uniform(0.5, 4)

    return round(base, 2)

def assign_flood_risk(lat, lon):
    """
    Simulate flood risk based on Hat Yai 2025 flood pattern:
    - Low-lying areas near U-Tapao River: HIGH
    - City center (known flood zone): HIGH
    - Northern elevated areas: LOW
    - Eastern hills: VERY LOW
    """
    # U-Tapao River corridor (lat ~7.00, runs E-W)
    near_river = abs(lat - 7.002) < 0.005

    if near_river and lon < 100.480:
        return 'high', random.uniform(0.65, 0.95)
    elif lat < 6.998:  # Southern lowlands
        return 'high', random.uniform(0.55, 0.85)
    elif CENTER_LAT - 0.008 < lat < CENTER_LAT + 0.005 and \
         CENTER_LON - 0.010 < lon < CENTER_LON + 0.008:
        return 'medium', random.uniform(0.35, 0.65)
    elif lat > 7.015 or lon > 100.488:  # Northern/Eastern elevation
        return 'low', random.uniform(0.05, 0.25)
    else:
        return 'medium', random.uniform(0.25, 0.55)


# ─────────────────────────────────────────────────────────────
# 1. ROAD NETWORK
# ─────────────────────────────────────────────────────────────
print("\n[1/5] Generating road network...")

# Real Hat Yai major roads as anchor points
ANCHOR_ROADS = [
    # (name, type, start_lat, start_lon, end_lat, end_lon, width_m)
    ("Phetkasem Road",        "primary",   7.008, 100.460, 6.995, 100.475, 8.0),
    ("Niphat Uthit 1 Road",   "secondary", 7.010, 100.472, 7.000, 100.472, 5.0),
    ("Niphat Uthit 2 Road",   "secondary", 7.010, 100.475, 7.000, 100.475, 5.0),
    ("Niphat Uthit 3 Road",   "secondary", 7.010, 100.478, 7.000, 100.478, 5.0),
    ("Rat Uthit 200 Pi Road", "secondary", 7.005, 100.463, 7.005, 100.488, 5.5),
    ("Chaiyong Road",         "tertiary",  7.002, 100.462, 7.002, 100.480, 3.5),
    ("Saneha Nukhun Road",    "tertiary",  7.015, 100.470, 7.015, 100.485, 3.0),
    ("Kanchanawanit Road",    "primary",   7.020, 100.465, 7.000, 100.470, 7.0),
    ("Phuttamonthon Road",    "secondary", 6.995, 100.460, 6.995, 100.490, 4.5),
    ("Hat Yai-Sadao Road",    "primary",   7.008, 100.455, 7.008, 100.500, 8.0),
]

road_segments = []
seg_id = 1

# Generate anchor roads
for road_name, road_type, slat, slon, elat, elon, width in ANCHOR_ROADS:
    n_segments = random.randint(4, 8)
    lats = np.linspace(slat, elat, n_segments + 1)
    lons = np.linspace(slon, elon, n_segments + 1)

    for i in range(n_segments):
        mid_lat = (lats[i] + lats[i+1]) / 2
        mid_lon = (lons[i] + lons[i+1]) / 2
        slope = assign_slope_from_zone(mid_lat, mid_lon)
        flood_risk, flood_prob = assign_flood_risk(mid_lat, mid_lon)
        length = haversine_distance(lats[i], lons[i], lats[i+1], lons[i+1])

        road_segments.append({
            "id": f"road_{seg_id:04d}",
            "name": road_name,
            "highway": road_type,
            "start_lat": round(float(lats[i]), 6),
            "start_lon": round(float(lons[i]), 6),
            "end_lat": round(float(lats[i+1]), 6),
            "end_lon": round(float(lons[i+1]), 6),
            "mid_lat": round(float(mid_lat), 6),
            "mid_lon": round(float(mid_lon), 6),
            "length_m": round(length, 1),
            "slope_pct": slope,
            "sidewalk_width_m": round(width * random.uniform(0.6, 1.0), 1),
            "surface": random.choice(["asphalt", "asphalt", "asphalt", "concrete", "unpaved"]),
            "flood_risk": flood_risk,
            "flood_probability": round(flood_prob, 3),
            "obstruction_status": "blocked" if flood_prob > 0.75 else "clear",
            "obstruction_source": "GISDRA" if flood_prob > 0.75 else None,
            "wheelchair_accessible": slope <= 5.0 and width >= 0.9,
            "last_updated": datetime.now().isoformat()
        })
        seg_id += 1

# Generate side streets and sois
N_SOIS = 80
for _ in range(N_SOIS):
    base_lat = random.uniform(LAT_MIN + 0.002, LAT_MAX - 0.002)
    base_lon = random.uniform(LON_MIN + 0.002, LON_MAX - 0.002)
    length_deg = random.uniform(0.001, 0.004)
    direction = random.choice(['horizontal', 'vertical', 'diagonal'])

    if direction == 'horizontal':
        slat, slon = base_lat, base_lon
        elat, elon = base_lat, base_lon + length_deg
    elif direction == 'vertical':
        slat, slon = base_lat, base_lon
        elat, elon = base_lat + length_deg, base_lon
    else:
        slat, slon = base_lat, base_lon
        elat, elon = base_lat + length_deg * 0.7, base_lon + length_deg * 0.7

    mid_lat = (slat + elat) / 2
    mid_lon = (slon + elon) / 2
    slope = assign_slope_from_zone(mid_lat, mid_lon)
    flood_risk, flood_prob = assign_flood_risk(mid_lat, mid_lon)
    width = random.uniform(0.6, 2.5)
    length = haversine_distance(slat, slon, elat, elon)

    road_segments.append({
        "id": f"road_{seg_id:04d}",
        "name": f"Soi {random.randint(1, 99)}",
        "highway": random.choice(["residential", "living_street", "footway"]),
        "start_lat": round(float(slat), 6),
        "start_lon": round(float(slon), 6),
        "end_lat": round(float(elat), 6),
        "end_lon": round(float(elon), 6),
        "mid_lat": round(float(mid_lat), 6),
        "mid_lon": round(float(mid_lon), 6),
        "length_m": round(length, 1),
        "slope_pct": slope,
        "sidewalk_width_m": round(width, 1),
        "surface": random.choice(["asphalt", "concrete", "unpaved", "unpaved"]),
        "flood_risk": flood_risk,
        "flood_probability": round(flood_prob, 3),
        "obstruction_status": "blocked" if flood_prob > 0.75 else "clear",
        "obstruction_source": "GISDRA" if flood_prob > 0.75 else None,
        "wheelchair_accessible": slope <= 5.0 and width >= 0.9,
        "last_updated": datetime.now().isoformat()
    })
    seg_id += 1

roads_path = os.path.join(OUTPUT_DIR, 'hatyai_roads.json')
with open(roads_path, 'w', encoding='utf-8') as f:
    json.dump(road_segments, f, ensure_ascii=False, indent=2)

print(f"  ✅ {len(road_segments)} road segments")
print(f"  Wheelchair accessible: {sum(1 for r in road_segments if r['wheelchair_accessible'])}")
print(f"  High flood risk: {sum(1 for r in road_segments if r['flood_risk'] == 'high')}")
print(f"  Currently blocked (GISDRA): {sum(1 for r in road_segments if r['obstruction_status'] == 'blocked')}")
print(f"  Saved: {roads_path}")


# ─────────────────────────────────────────────────────────────
# 2. SHELTERS
# ─────────────────────────────────────────────────────────────
print("\n[2/5] Generating shelters...")

SHELTERS = [
    {
        "id": "shelter_001",
        "name": "โรงเรียนหาดใหญ่วิทยาลัย",
        "name_en": "Hat Yai Wittayalai School",
        "type": "school",
        "lat": 7.008, "lon": 100.473,
        "capacity": 500,
        "current_occupancy": 0,
        "wheelchair_accessible": True,
        "has_medical": True,
        "has_food": True,
        "backup_power": True,
        "status": "operational"
    },
    {
        "id": "shelter_002",
        "name": "วัดหาดใหญ่ใน",
        "name_en": "Wat Hat Yai Nai",
        "type": "temple",
        "lat": 7.003, "lon": 100.477,
        "capacity": 300,
        "current_occupancy": 0,
        "wheelchair_accessible": True,
        "has_medical": False,
        "has_food": True,
        "backup_power": False,
        "status": "operational"
    },
    {
        "id": "shelter_003",
        "name": "ศูนย์ราชการจังหวัดสงขลา",
        "name_en": "Songkhla Provincial Government Center",
        "type": "government",
        "lat": 7.015, "lon": 100.468,
        "capacity": 800,
        "current_occupancy": 0,
        "wheelchair_accessible": True,
        "has_medical": True,
        "has_food": True,
        "backup_power": True,
        "status": "operational"
    },
    {
        "id": "shelter_004",
        "name": "โรงเรียนมหาวชิราวุธ",
        "name_en": "Maha Vajiravudh School",
        "type": "school",
        "lat": 7.012, "lon": 100.480,
        "capacity": 400,
        "current_occupancy": 0,
        "wheelchair_accessible": False,
        "has_medical": False,
        "has_food": True,
        "backup_power": False,
        "status": "operational"
    },
    {
        "id": "shelter_005",
        "name": "มหาวิทยาลัยสงขลานครินทร์",
        "name_en": "Prince of Songkla University",
        "type": "university",
        "lat": 7.007, "lon": 100.499,
        "capacity": 1000,
        "current_occupancy": 0,
        "wheelchair_accessible": True,
        "has_medical": True,
        "has_food": True,
        "backup_power": True,
        "status": "operational"
    },
]

shelters_path = os.path.join(OUTPUT_DIR, 'hatyai_shelters.json')
with open(shelters_path, 'w', encoding='utf-8') as f:
    json.dump(SHELTERS, f, ensure_ascii=False, indent=2)

print(f"  ✅ {len(SHELTERS)} shelters")
print(f"  Wheelchair accessible: {sum(1 for s in SHELTERS if s['wheelchair_accessible'])}")
print(f"  With medical support: {sum(1 for s in SHELTERS if s['has_medical'])}")
print(f"  Saved: {shelters_path}")


# ─────────────────────────────────────────────────────────────
# 3. VULNERABLE USER REGISTRY (Demo personas)
# ─────────────────────────────────────────────────────────────
print("\n[3/5] Generating vulnerable user registry...")

USERS = [
    {
        "user_id": "user_001",
        "name": "คุณยายสมศรี ทองดี",
        "name_en": "Khun Yai Somsri Thongdi",
        "age": 78,
        "mobility_type": "wheelchair_manual",
        "confidence_level": 2,
        "health_conditions": ["เบาหวาน", "ความดันโลหิตสูง"],
        "living_alone": True,
        "zone": "B3",
        "lat": 7.001, "lon": 100.470,
        "emergency_contact": "081-234-5678",
        "vulnerability_score": 96,
        "line_user_id": "Uabc123demo001",
        "registered_date": "2025-11-01",
        "last_checkin": "2025-11-24",
        "checkin_status": "no_response"
    },
    {
        "user_id": "user_002",
        "name": "นายประยงค์ สุขใจ",
        "name_en": "Nai Prayong Sukjai",
        "age": 82,
        "mobility_type": "bedridden",
        "confidence_level": 1,
        "health_conditions": ["โรคหัวใจ", "ไตวาย"],
        "living_alone": False,
        "zone": "B2",
        "lat": 7.003, "lon": 100.465,
        "emergency_contact": "082-345-6789",
        "vulnerability_score": 91,
        "line_user_id": "Uabc123demo002",
        "registered_date": "2025-10-15",
        "last_checkin": "2025-11-25",
        "checkin_status": "flagged"
    },
    {
        "user_id": "user_003",
        "name": "คุณยายบุญมี แก้วใส",
        "name_en": "Khun Yai Boonmee Kaewsai",
        "age": 71,
        "mobility_type": "cane",
        "confidence_level": 5,
        "health_conditions": ["ตาบอด"],
        "living_alone": True,
        "zone": "C1",
        "lat": 7.006, "lon": 100.478,
        "emergency_contact": None,
        "vulnerability_score": 74,
        "line_user_id": "Uabc123demo003",
        "registered_date": "2025-11-10",
        "last_checkin": "2025-11-25",
        "checkin_status": "ok"
    },
    {
        "user_id": "user_004",
        "name": "นางสาวมาลี ใจดี",
        "name_en": "Nang Sao Mali Jaidee",
        "age": 65,
        "mobility_type": "walking",
        "confidence_level": 7,
        "health_conditions": ["เบาหวาน"],
        "living_alone": False,
        "zone": "A2",
        "lat": 7.012, "lon": 100.472,
        "emergency_contact": "083-456-7890",
        "vulnerability_score": 48,
        "line_user_id": "Uabc123demo004",
        "registered_date": "2025-09-20",
        "last_checkin": "2025-11-25",
        "checkin_status": "ok"
    },
    {
        "user_id": "user_005",
        "name": "นายสมชาย หลีกภัย",
        "name_en": "Nai Somchai Leekpai",
        "age": 68,
        "mobility_type": "wheelchair_electric",
        "confidence_level": 6,
        "health_conditions": ["อัมพาต"],
        "living_alone": True,
        "zone": "B3",
        "lat": 7.000, "lon": 100.473,
        "emergency_contact": "084-567-8901",
        "vulnerability_score": 82,
        "line_user_id": "Uabc123demo005",
        "registered_date": "2025-10-01",
        "last_checkin": "2025-11-24",
        "checkin_status": "no_response"
    }
]

users_path = os.path.join(OUTPUT_DIR, 'vulnerable_registry.json')
with open(users_path, 'w', encoding='utf-8') as f:
    json.dump(USERS, f, ensure_ascii=False, indent=2)

print(f"  ✅ {len(USERS)} registered vulnerable users")
for u in USERS:
    print(f"  {u['name_en']}: {u['mobility_type']}, score={u['vulnerability_score']}, "
          f"status={u['checkin_status']}")
print(f"  Saved: {users_path}")


# ─────────────────────────────────────────────────────────────
# 4. FLOOD ZONES (GISDRA simulation)
# ─────────────────────────────────────────────────────────────
print("\n[4/5] Generating GISDRA flood zone data...")

# Simulate GISDRA flood extent for Hat Yai Nov 2025 event
FLOOD_ZONES = [
    {
        "zone_id": "gisdra_zone_001",
        "zone_name": "U-Tapao River Corridor",
        "risk_level": "high",
        "current_water_depth_cm": 45,
        "flood_probability": 0.92,
        "obstruction_type": "river_overflow",
        "roads_blocked": ["road_0001", "road_0002", "road_0045", "road_0046"],
        "bounds": {
            "north": 7.008, "south": 6.997,
            "east": 100.478, "west": 100.458
        },
        "source": "GISDRA",
        "updated_at": "2025-11-26T06:00:00",
        "update_frequency": "AM/PM official"
    },
    {
        "zone_id": "gisdra_zone_002",
        "zone_name": "Hat Yai City Center",
        "risk_level": "high",
        "current_water_depth_cm": 30,
        "flood_probability": 0.78,
        "obstruction_type": "urban_flooding",
        "roads_blocked": ["road_0010", "road_0011", "road_0050"],
        "bounds": {
            "north": 7.012, "south": 7.002,
            "east": 100.483, "west": 100.468
        },
        "source": "GISDRA",
        "updated_at": "2025-11-26T06:00:00",
        "update_frequency": "AM/PM official"
    },
    {
        "zone_id": "gisdra_zone_003",
        "zone_name": "Southern Lowlands",
        "risk_level": "medium",
        "current_water_depth_cm": 18,
        "flood_probability": 0.55,
        "obstruction_type": "surface_runoff",
        "roads_blocked": ["road_0020", "road_0021"],
        "bounds": {
            "north": 6.998, "south": 6.985,
            "east": 100.490, "west": 100.455
        },
        "source": "GISDRA",
        "updated_at": "2025-11-26T06:00:00",
        "update_frequency": "AM/PM official"
    },
    {
        "zone_id": "gisdra_zone_004",
        "zone_name": "Northern Elevated Area",
        "risk_level": "low",
        "current_water_depth_cm": 0,
        "flood_probability": 0.08,
        "obstruction_type": None,
        "roads_blocked": [],
        "bounds": {
            "north": 7.025, "south": 7.013,
            "east": 100.492, "west": 100.458
        },
        "source": "GISDRA",
        "updated_at": "2025-11-26T06:00:00",
        "update_frequency": "AM/PM official"
    }
]

flood_path = os.path.join(OUTPUT_DIR, 'gisdra_flood_zones.json')
with open(flood_path, 'w', encoding='utf-8') as f:
    json.dump(FLOOD_ZONES, f, ensure_ascii=False, indent=2)

print(f"  ✅ {len(FLOOD_ZONES)} flood zones")
for z in FLOOD_ZONES:
    blocked = len(z['roads_blocked'])
    print(f"  {z['zone_name']}: {z['risk_level'].upper()} | "
          f"depth={z['current_water_depth_cm']}cm | "
          f"blocked_roads={blocked}")
print(f"  Saved: {flood_path}")


# ─────────────────────────────────────────────────────────────
# 5. WATER LEVEL (ThaiWater simulation)
# ─────────────────────────────────────────────────────────────
print("\n[5/5] Generating ThaiWater sensor readings...")

import time
WATER_SENSORS = [
    {
        "station_id": "TW_HY001",
        "station_name": "U-Tapao River — Hat Yai Bridge",
        "lat": 7.003, "lon": 100.462,
        "current_level_m": 3.85,
        "warning_level_m": 3.50,
        "critical_level_m": 4.20,
        "status": "warning",
        "trend": "rising",
        "readings_24h": [2.1, 2.3, 2.5, 2.8, 3.1, 3.4, 3.6, 3.75, 3.82, 3.85],
        "updated_at": datetime.now().isoformat()
    },
    {
        "station_id": "TW_HY002",
        "station_name": "Klong U-Tapao — Phetkasem",
        "lat": 7.005, "lon": 100.470,
        "current_level_m": 2.20,
        "warning_level_m": 2.50,
        "critical_level_m": 3.00,
        "status": "normal",
        "trend": "rising",
        "readings_24h": [1.2, 1.3, 1.5, 1.6, 1.8, 1.9, 2.0, 2.1, 2.15, 2.20],
        "updated_at": datetime.now().isoformat()
    },
    {
        "station_id": "TW_HY003",
        "station_name": "Southern Canal — Songkhla Road",
        "lat": 6.993, "lon": 100.472,
        "current_level_m": 4.10,
        "warning_level_m": 3.80,
        "critical_level_m": 4.50,
        "status": "warning",
        "trend": "stable",
        "readings_24h": [3.5, 3.6, 3.7, 3.8, 3.9, 4.0, 4.05, 4.08, 4.10, 4.10],
        "updated_at": datetime.now().isoformat()
    }
]

water_path = os.path.join(OUTPUT_DIR, 'thaiwater_sensors.json')
with open(water_path, 'w', encoding='utf-8') as f:
    json.dump(WATER_SENSORS, f, ensure_ascii=False, indent=2)

print(f"  ✅ {len(WATER_SENSORS)} ThaiWater stations")
for s in WATER_SENSORS:
    print(f"  {s['station_name']}: {s['current_level_m']}m | "
          f"status={s['status']} | trend={s['trend']}")
print(f"  Saved: {water_path}")


# ─────────────────────────────────────────────────────────────
# FINAL SUMMARY
# ─────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("PART 1 COMPLETE — All data files ready")
print("=" * 60)
print(f"\nOutput directory: {os.path.abspath(OUTPUT_DIR)}")
print("\nFiles:")
for f in sorted(os.listdir(OUTPUT_DIR)):
    fpath = os.path.join(OUTPUT_DIR, f)
    size_kb = os.path.getsize(fpath) / 1024
    print(f"  {f:<40} {size_kb:>8.1f} KB")

print("""
Next steps:
  → Run: python scripts/02_fuzzy_routing.py
  → Run: python scripts/03_vulnerability_scoring.py
  → Run: python scripts/04_route_calculator.py

For production (replace synthetic data with real):
  → QGIS: Process Thailand contour file from สวทช. mentor
  → GISDRA: Download real flood zones from gistda.or.th
  → ThaiWater: Connect to live API at thaiwater.net
  → OSM: Download Hat Yai via GeoFabrik or QGIS plugin
""")
