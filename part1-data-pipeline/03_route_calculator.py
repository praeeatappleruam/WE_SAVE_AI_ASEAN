"""
WE SAVE — Step 3: Route Calculator + Vulnerability Scoring
===========================================================
Finds the safest evacuation route for each user profile
using road safety scores from the Fuzzy Logic engine.

Also computes vulnerability scores to generate the
rescue priority queue for the Emergency Mapping dashboard.
"""

import json
import math
import os
from collections import defaultdict

DATA_DIR   = os.path.join(os.path.dirname(__file__), '..', 'data')
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'output')

print("=" * 60)
print("WE SAVE — Step 3: Route Calculator + Vulnerability Scoring")
print("=" * 60)

# ─────────────────────────────────────────────────────────────
# LOAD DATA
# ─────────────────────────────────────────────────────────────
with open(os.path.join(DATA_DIR, 'hatyai_roads.json')) as f:
    roads = json.load(f)
with open(os.path.join(DATA_DIR, 'vulnerable_registry.json')) as f:
    users = json.load(f)
with open(os.path.join(DATA_DIR, 'hatyai_shelters.json')) as f:
    shelters = json.load(f)
with open(os.path.join(DATA_DIR, 'gisdra_flood_zones.json')) as f:
    flood_zones = json.load(f)
with open(os.path.join(DATA_DIR, 'thaiwater_sensors.json')) as f:
    water_sensors = json.load(f)
with open(os.path.join(OUTPUT_DIR, 'road_scores.json')) as f:
    road_scores = json.load(f)


# ─────────────────────────────────────────────────────────────
# HELPER: Distance
# ─────────────────────────────────────────────────────────────
def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))


# ─────────────────────────────────────────────────────────────
# PART A: VULNERABILITY SCORING
# ─────────────────────────────────────────────────────────────
print("\n[A] Computing vulnerability scores...")

MOBILITY_WEIGHT = {
    "bedridden":           1.0,
    "wheelchair_manual":   0.85,
    "wheelchair_electric": 0.75,
    "cane":                0.50,
    "walking":             0.20,
}

def get_nearest_flood_depth(lat, lon, flood_zones):
    """Get water depth at a location from GISDRA zones."""
    for zone in sorted(flood_zones, key=lambda z: z['current_water_depth_cm'], reverse=True):
        b = zone['bounds']
        if b['south'] <= lat <= b['north'] and b['west'] <= lon <= b['east']:
            return zone['current_water_depth_cm'], zone['risk_level']
    return 0, 'low'

def compute_vulnerability_score(user, flood_zones, water_sensors):
    """
    Score = weighted sum of:
      - Age component        (0–25)
      - Mobility component   (0–30)
      - Living alone         (0–20)
      - Health conditions    (0–15)
      - Flood proximity      (0–10)
    """
    score = 0

    # Age (25 pts)
    age = user['age']
    if age >= 80:    score += 25
    elif age >= 75:  score += 20
    elif age >= 70:  score += 15
    elif age >= 65:  score += 10
    else:            score += 5

    # Mobility (30 pts)
    mobility_w = MOBILITY_WEIGHT.get(user['mobility_type'], 0.2)
    score += int(mobility_w * 30)

    # Living alone (20 pts)
    if user['living_alone']:
        score += 20

    # Health conditions (15 pts)
    n_conditions = len(user.get('health_conditions', []))
    score += min(n_conditions * 5, 15)

    # Flood proximity (10 pts)
    depth, risk = get_nearest_flood_depth(user['lat'], user['lon'], flood_zones)
    if depth > 30:   score += 10
    elif depth > 15: score += 7
    elif depth > 5:  score += 4
    elif risk == 'medium': score += 2

    return min(score, 100)

priority_queue = []
for user in users:
    vs = compute_vulnerability_score(user, flood_zones, water_sensors)
    depth, risk = get_nearest_flood_depth(user['lat'], user['lon'], flood_zones)
    priority_queue.append({
        "rank": 0,  # filled below
        "user_id": user['user_id'],
        "name": user['name'],
        "name_en": user['name_en'],
        "age": user['age'],
        "mobility_type": user['mobility_type'],
        "living_alone": user['living_alone'],
        "health_conditions": user['health_conditions'],
        "lat": user['lat'],
        "lon": user['lon'],
        "zone": user['zone'],
        "checkin_status": user['checkin_status'],
        "vulnerability_score": vs,
        "water_depth_at_location_cm": depth,
        "flood_risk": risk,
        "emergency_contact": user.get('emergency_contact'),
        "line_user_id": user['line_user_id'],
    })

# Sort by vulnerability score descending
priority_queue.sort(key=lambda x: x['vulnerability_score'], reverse=True)
for i, item in enumerate(priority_queue):
    item['rank'] = i + 1

print(f"\n  Priority Rescue Queue:")
print(f"  {'Rank':<5} {'Name':<35} {'Score':>6} {'Mobility':<22} {'Depth':>7} {'Status'}")
print("  " + "-" * 90)
for p in priority_queue:
    print(f"  #{p['rank']:<4} {p['name_en']:<35} {p['vulnerability_score']:>6} "
          f"{p['mobility_type']:<22} {p['water_depth_at_location_cm']:>5}cm  {p['checkin_status']}")


# ─────────────────────────────────────────────────────────────
# PART B: ROUTE CALCULATION
# ─────────────────────────────────────────────────────────────
print("\n[B] Finding safest routes to shelters...")

def find_nearest_compatible_shelter(user, shelters):
    """Find nearest shelter that is compatible with user's mobility type."""
    needs_wheelchair = user['mobility_type'] in ['wheelchair_manual', 'wheelchair_electric', 'bedridden']
    compatible = []
    for s in shelters:
        if needs_wheelchair and not s['wheelchair_accessible']:
            continue
        if s['status'] != 'operational':
            continue
        remaining = s['capacity'] - s['current_occupancy']
        if remaining <= 0:
            continue
        dist = haversine(user['lat'], user['lon'], s['lat'], s['lon'])
        compatible.append((dist, s))
    if not compatible:
        compatible = [(haversine(user['lat'], user['lon'], s['lat'], s['lon']), s)
                      for s in shelters]
    return min(compatible, key=lambda x: x[0])

def find_safe_route(user, roads, user_road_scores, destination_shelter):
    """
    Simple greedy route: pick road segments that
    1. Are not DANGEROUS
    2. Move toward the destination
    3. Are wheelchair-compatible if needed

    Returns list of road segments forming the route.
    """
    needs_wheelchair = user['mobility_type'] in ['wheelchair_manual', 'wheelchair_electric', 'bedridden']
    dest_lat = destination_shelter['lat']
    dest_lon = destination_shelter['lon']

    # Build score lookup
    score_lookup = {s['road_id']: s for s in user_road_scores}

    # Filter usable roads
    usable = []
    for road in roads:
        seg_score = score_lookup.get(road['id'])
        if not seg_score:
            continue
        if seg_score['label'] == 'DANGEROUS':
            continue
        if needs_wheelchair and not road['wheelchair_accessible']:
            continue
        usable.append(road)

    if not usable:
        return [], 0, 0

    # Greedy: pick roads that are closest to user and head toward shelter
    current_lat = user['lat']
    current_lon = user['lon']
    route = []
    total_distance = 0
    visited = set()

    for _ in range(8):  # max 8 segments per route
        best = None
        best_score = -1

        for road in usable:
            if road['id'] in visited:
                continue

            # Direction score: does this road head toward destination?
            road_lat = road['mid_lat']
            road_lon = road['mid_lon']
            dist_from_current = haversine(current_lat, current_lon, road_lat, road_lon)
            dist_to_dest = haversine(road_lat, road_lon, dest_lat, dest_lon)

            if dist_from_current > 600:  # too far to jump
                continue

            seg_data = score_lookup.get(road['id'])
            safety = seg_data['safety_score'] if seg_data else 0
            direction_score = 1 / (dist_to_dest + 1)
            combined = safety * 0.6 + direction_score * 100 * 0.4

            if combined > best_score:
                best_score = combined
                best = road

        if not best:
            break

        route.append({
            "road_id": best['id'],
            "road_name": best['name'],
            "safety_score": score_lookup.get(best['id'], {}).get('safety_score', 0),
            "label": score_lookup.get(best['id'], {}).get('label', 'CAUTION'),
            "length_m": best['length_m'],
            "slope_pct": best['slope_pct'],
            "flood_risk": best['flood_risk'],
            "start_lat": best['start_lat'],
            "start_lon": best['start_lon'],
            "end_lat": best['end_lat'],
            "end_lon": best['end_lon'],
        })

        total_distance += best['length_m']
        current_lat = best['mid_lat']
        current_lon = best['mid_lon']
        visited.add(best['id'])

    avg_safety = (sum(s['safety_score'] for s in route) / len(route)) if route else 0
    return route, total_distance, avg_safety


def generate_step_by_step(route, shelter, user):
    """Generate human-readable Thai step-by-step directions."""
    steps = []
    for i, seg in enumerate(route):
        dist = seg['length_m']
        if dist < 100:
            dist_str = f"{int(dist)} เมตร"
        else:
            dist_str = f"{dist/1000:.1f} กิโลเมตร"

        risk_note = ""
        if seg['flood_risk'] == 'medium':
            risk_note = " (น้ำตื้น — ระวัง)"

        steps.append(f"{i+1}. เดินตามถนน{seg['road_name']} {dist_str}{risk_note}")

    steps.append(f"{len(steps)+1}. ถึง {shelter['name']} (Shelter) ✅")
    return steps


# ─────────────────────────────────────────────────────────────
# GENERATE ROUTES FOR ALL USERS
# ─────────────────────────────────────────────────────────────
all_routes = []
print()

for user in users:
    uid = user['user_id']
    user_scores_data = road_scores.get(uid, {}).get('scores', [])

    # Find compatible shelter
    dist_to_shelter, nearest_shelter = find_nearest_compatible_shelter(user, shelters)

    # Find safe route
    route_segments, total_dist, avg_safety = find_safe_route(
        user, roads, user_scores_data, nearest_shelter
    )

    # Generate step-by-step
    steps = generate_step_by_step(route_segments, nearest_shelter, user)

    # Build offline package
    offline_package = {
        "user_id": uid,
        "user_name": user['name'],
        "mobility_type": user['mobility_type'],
        "generated_at": "2025-11-26T06:30:00",
        "valid_for_hours": 12,
        "destination": {
            "name": nearest_shelter['name'],
            "name_en": nearest_shelter['name_en'],
            "lat": nearest_shelter['lat'],
            "lon": nearest_shelter['lon'],
            "wheelchair_accessible": nearest_shelter['wheelchair_accessible'],
            "distance_m": round(dist_to_shelter),
            "has_medical": nearest_shelter['has_medical'],
        },
        "route_summary": {
            "segments": len(route_segments),
            "total_distance_m": round(total_dist),
            "avg_safety_score": round(avg_safety, 1),
            "estimated_time_min": round(total_dist / 40),  # 40m/min walk pace
        },
        "route_segments": route_segments,
        "step_by_step_thai": steps,
        "emergency_contacts": {
            "กู้ภัยหาดใหญ่": "1784",
            "อปพร. เทศบาล": "074-200-999",
            "อสม. ประจำพื้นที่": "086-100-2345",
            "โรงพยาบาลหาดใหญ่": "074-273-200"
        }
    }

    all_routes.append(offline_package)

    print(f"  {user['name_en']}")
    print(f"    Shelter: {nearest_shelter['name_en']} ({round(dist_to_shelter)}m)")
    print(f"    Route: {len(route_segments)} segments | {round(total_dist)}m | "
          f"avg safety={round(avg_safety,1)}")
    if steps:
        print(f"    Step 1: {steps[0]}")
    print()


# ─────────────────────────────────────────────────────────────
# SAVE ALL OUTPUTS
# ─────────────────────────────────────────────────────────────

# Priority queue
pq_path = os.path.join(OUTPUT_DIR, 'priority_queue.json')
with open(pq_path, 'w', encoding='utf-8') as f:
    json.dump(priority_queue, f, ensure_ascii=False, indent=2)
print(f"✅ Priority queue saved: {pq_path}")

# Offline packages per user
packages_path = os.path.join(OUTPUT_DIR, 'offline_packages.json')
with open(packages_path, 'w', encoding='utf-8') as f:
    json.dump(all_routes, f, ensure_ascii=False, indent=2)
print(f"✅ Offline packages saved: {packages_path}")

# ─────────────────────────────────────────────────────────────
# DASHBOARD SUMMARY JSON (for rescue dashboard)
# ─────────────────────────────────────────────────────────────
dashboard_data = {
    "generated_at": "2025-11-26T06:30:00",
    "disaster_status": "ACTIVE",
    "alert_level": "HIGH",
    "flood_summary": {
        "zones_affected": len(flood_zones),
        "high_risk_zones": sum(1 for z in flood_zones if z['risk_level'] == 'high'),
        "roads_blocked": sum(len(z['roads_blocked']) for z in flood_zones),
        "max_water_depth_cm": max(z['current_water_depth_cm'] for z in flood_zones)
    },
    "registry_summary": {
        "total_registered": len(users),
        "no_response": sum(1 for u in users if u['checkin_status'] == 'no_response'),
        "flagged": sum(1 for u in users if u['checkin_status'] == 'flagged'),
        "ok": sum(1 for u in users if u['checkin_status'] == 'ok'),
    },
    "priority_queue": priority_queue,
    "shelters": shelters,
    "water_sensors": water_sensors,
    "flood_zones": flood_zones,
}

dashboard_path = os.path.join(OUTPUT_DIR, 'dashboard_data.json')
with open(dashboard_path, 'w', encoding='utf-8') as f:
    json.dump(dashboard_data, f, ensure_ascii=False, indent=2)
print(f"✅ Dashboard data saved: {dashboard_path}")

print("\n" + "=" * 60)
print("ALL OUTPUTS READY")
print("=" * 60)
print("\nOutput files:")
for fname in sorted(os.listdir(OUTPUT_DIR)):
    fpath = os.path.join(OUTPUT_DIR, fname)
    print(f"  {fname:<35} {os.path.getsize(fpath)/1024:>8.1f} KB")

print("""
Part 1 complete. Data pipeline is ready.

Next steps:
  → Part 2: FastAPI backend serving these JSON outputs
  → Part 3: React rescue dashboard consuming dashboard_data.json
  → Part 4: LINE Bot sending offline_packages.json on flood alert
""")
