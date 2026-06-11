"""
WE SAVE — Step 2: Fuzzy Logic Routing Engine
=============================================
Scores each road segment for safety based on:
  - Slope % (from QGIS contour data)
  - Water level / flood depth (from ThaiWater + GISDRA)
  - Sidewalk width (from crowdsource)
  - Obstruction status (from GISDRA barrier layer)
  - User confidence level (from Orca registry)

Output: safety_score (0-100) per segment per user profile
  0-40  = DANGEROUS
  40-65 = CAUTION
  65-100 = SAFE
"""

import json
import numpy as np
import os

try:
    import skfuzzy as fuzz
    import skfuzzy.control as ctrl
    FUZZY_AVAILABLE = True
except ImportError:
    FUZZY_AVAILABLE = False
    print("⚠️  scikit-fuzzy not available — using manual fuzzy implementation")

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'output')
os.makedirs(OUTPUT_DIR, exist_ok=True)

print("=" * 60)
print("WE SAVE — Step 2: Fuzzy Logic Engine")
print("=" * 60)


# ─────────────────────────────────────────────────────────────
# FUZZY MEMBERSHIP FUNCTIONS (manual implementation — robust)
# ─────────────────────────────────────────────────────────────

def trimf(x, a, b, c):
    """Triangular membership function."""
    if x <= a or x >= c:
        return 0.0
    elif a < x <= b:
        return (x - a) / (b - a)
    else:
        return (c - x) / (c - b)

def trapmf(x, a, b, c, d):
    """Trapezoidal membership function."""
    if x <= a or x >= d:
        return 0.0
    elif a < x <= b:
        return (x - a) / (b - a)
    elif b < x <= c:
        return 1.0
    else:
        return (d - x) / (d - c)


class FuzzyRoutingEngine:
    """
    Fuzzy Logic engine for personalized route safety scoring.

    Inputs:
      - slope_pct       : 0–15 (road slope in percent)
      - water_depth_cm  : 0–60 (current water depth on segment)
      - sidewalk_width_m: 0–3  (walkable width in meters)
      - obstruction     : 0 or 1 (blocked by GISDRA barrier)
      - confidence      : 0–10 (user self-assessed mobility confidence)

    Output:
      - safety_score    : 0–100 (higher = safer)
    """

    def score_segment(self, slope, water, width, obstruction, confidence):
        """
        Calculate fuzzy safety score for a road segment.
        Returns (score 0-100, label, explanation_dict)
        """

        # ── Hard override: obstruction blocks route completely ──
        if obstruction == 1:
            return 0.0, "DANGEROUS", {
                "reason": "GISDRA obstruction barrier active",
                "slope": slope, "water": water,
                "width": width, "obstruction": True,
                "confidence": confidence
            }

        # ── Hard override: severe flooding ──
        if water > 40:
            return 0.0, "DANGEROUS", {
                "reason": "Severe flooding — water depth critical",
                "water_depth_cm": water
            }

        # ── Membership degrees ──────────────────────────────────

        # SLOPE
        slope_flat     = trapmf(slope, 0, 0, 1.5, 3.5)
        slope_moderate = trimf(slope, 2, 5, 9)
        slope_steep    = trapmf(slope, 7, 10, 15, 15)

        # WATER DEPTH
        water_dry      = trapmf(water, 0, 0, 3, 6)
        water_shallow  = trimf(water, 4, 12, 22)
        water_deep     = trapmf(water, 18, 28, 60, 60)

        # SIDEWALK WIDTH
        width_narrow   = trapmf(width, 0, 0, 0.7, 1.0)
        width_adequate = trimf(width, 0.8, 1.4, 2.2)
        width_wide     = trapmf(width, 1.8, 2.5, 3.0, 3.0)

        # CONFIDENCE LEVEL
        conf_low       = trapmf(confidence, 0, 0, 2.5, 4.5)
        conf_medium    = trimf(confidence, 3, 5, 7.5)
        conf_high      = trapmf(confidence, 6, 8, 10, 10)

        # ── Rule evaluation ─────────────────────────────────────
        # Format: (condition_strength, implied_safety)
        # Safety output universe: 0–100

        rule_activations = []

        # DANGEROUS rules
        r1 = min(conf_low, slope_steep)
        rule_activations.append((r1, 10))   # low conf + steep = dangerous

        r2 = min(conf_low, water_shallow)
        rule_activations.append((r2, 20))   # low conf + any water = dangerous

        r3 = min(conf_low, width_narrow)
        rule_activations.append((r3, 15))   # low conf + narrow = dangerous

        r4 = water_deep
        rule_activations.append((r4, 5))    # deep water always dangerous

        r5 = min(conf_medium, slope_steep)
        rule_activations.append((r5, 25))   # medium conf + steep = caution-danger

        # CAUTION rules
        r6 = min(conf_medium, water_shallow)
        rule_activations.append((r6, 50))   # medium + shallow = caution

        r7 = min(conf_high, water_shallow)
        rule_activations.append((r7, 55))   # high conf + shallow = caution

        r8 = min(conf_low, slope_flat, water_dry)
        rule_activations.append((r8, 45))   # low conf but flat dry = caution

        r9 = min(conf_medium, width_narrow)
        rule_activations.append((r9, 40))   # medium conf + narrow = caution

        # SAFE rules
        r10 = min(conf_high, slope_flat, water_dry)
        rule_activations.append((r10, 90))  # high conf + flat + dry = safe

        r11 = min(conf_medium, slope_flat, water_dry, width_adequate)
        rule_activations.append((r11, 80))  # medium + good conditions = safe

        r12 = min(conf_high, slope_moderate, water_dry)
        rule_activations.append((r12, 70))  # high conf + moderate + dry = mostly safe

        r13 = min(conf_medium, slope_moderate, water_dry, width_wide)
        rule_activations.append((r13, 75))  # medium + moderate + wide + dry = safe

        # ── Defuzzification (weighted average) ──────────────────
        total_weight = sum(a for a, _ in rule_activations)
        if total_weight == 0:
            score = 50.0  # default: caution
        else:
            score = sum(a * s for a, s in rule_activations) / total_weight

        score = max(0.0, min(100.0, score))

        # ── Label ────────────────────────────────────────────────
        if score < 35:
            label = "DANGEROUS"
        elif score < 60:
            label = "CAUTION"
        else:
            label = "SAFE"

        explanation = {
            "slope_pct": slope,
            "water_depth_cm": water,
            "sidewalk_width_m": width,
            "obstruction": bool(obstruction),
            "confidence_level": confidence,
            "memberships": {
                "slope": {"flat": round(slope_flat, 2), "moderate": round(slope_moderate, 2), "steep": round(slope_steep, 2)},
                "water": {"dry": round(water_dry, 2), "shallow": round(water_shallow, 2), "deep": round(water_deep, 2)},
                "confidence": {"low": round(conf_low, 2), "medium": round(conf_medium, 2), "high": round(conf_high, 2)},
            },
            "top_rule": max(rule_activations, key=lambda x: x[0])
        }

        return round(score, 2), label, explanation


# ─────────────────────────────────────────────────────────────
# SCORE ALL ROADS FOR EACH USER PROFILE
# ─────────────────────────────────────────────────────────────

engine = FuzzyRoutingEngine()

# Load data
with open(os.path.join(DATA_DIR, 'hatyai_roads.json')) as f:
    roads = json.load(f)

with open(os.path.join(DATA_DIR, 'vulnerable_registry.json')) as f:
    users = json.load(f)

with open(os.path.join(DATA_DIR, 'gisdra_flood_zones.json')) as f:
    flood_zones = json.load(f)

# Build set of blocked road IDs from GISDRA
blocked_roads = set()
for zone in flood_zones:
    for road_id in zone.get('roads_blocked', []):
        blocked_roads.add(road_id)

# Confidence level mapping per mobility type
MOBILITY_CONFIDENCE = {
    "walking":            lambda u: u['confidence_level'],
    "cane":               lambda u: min(u['confidence_level'], 6),
    "wheelchair_manual":  lambda u: min(u['confidence_level'], 4),
    "wheelchair_electric": lambda u: min(u['confidence_level'], 5),
    "bedridden":          lambda u: 1,
}

print(f"\nScoring {len(roads)} road segments for {len(users)} user profiles...")
print(f"Blocked roads from GISDRA: {len(blocked_roads)}")

results = {}
for user in users:
    uid = user['user_id']
    mobility = user['mobility_type']
    conf_fn = MOBILITY_CONFIDENCE.get(mobility, lambda u: u['confidence_level'])
    effective_conf = conf_fn(user)

    user_scores = []
    for road in roads:
        obstruction = 1 if road['id'] in blocked_roads else 0

        # Get water depth from road flood probability
        water_depth = road['flood_probability'] * 50  # scale to cm

        score, label, explanation = engine.score_segment(
            slope=road['slope_pct'],
            water=water_depth,
            width=road['sidewalk_width_m'],
            obstruction=obstruction,
            confidence=effective_conf
        )

        user_scores.append({
            "road_id": road['id'],
            "road_name": road['name'],
            "safety_score": score,
            "label": label,
            "wheelchair_accessible": road['wheelchair_accessible'],
            "length_m": road['length_m'],
            "flood_risk": road['flood_risk'],
        })

    safe_count = sum(1 for s in user_scores if s['label'] == 'SAFE')
    caution_count = sum(1 for s in user_scores if s['label'] == 'CAUTION')
    dangerous_count = sum(1 for s in user_scores if s['label'] == 'DANGEROUS')

    results[uid] = {
        "user": user,
        "effective_confidence": effective_conf,
        "segments_scored": len(user_scores),
        "safe": safe_count,
        "caution": caution_count,
        "dangerous": dangerous_count,
        "scores": user_scores
    }

    print(f"\n  {user['name_en']} ({mobility}, conf={effective_conf})")
    print(f"    SAFE: {safe_count} | CAUTION: {caution_count} | DANGEROUS: {dangerous_count}")


# ─────────────────────────────────────────────────────────────
# DEMO: Show how different users get different route scores
# ─────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("DEMO: Same road segment — different scores per user")
print("=" * 60)

# Pick a sample road
sample_road = next(r for r in roads if r['slope_pct'] > 2 and r['flood_probability'] > 0.3)
print(f"\nRoad: {sample_road['name']}")
print(f"  Slope: {sample_road['slope_pct']}%")
print(f"  Width: {sample_road['sidewalk_width_m']}m")
print(f"  Flood probability: {sample_road['flood_probability']}")
print(f"  Obstruction: {sample_road['obstruction_status']}")
water_depth = sample_road['flood_probability'] * 50
obstruction = 1 if sample_road['id'] in blocked_roads else 0

print(f"\n{'User':<35} {'Mobility':<20} {'Conf':>5} {'Score':>7} {'Label'}")
print("-" * 80)
for user in users:
    mobility = user['mobility_type']
    conf_fn = MOBILITY_CONFIDENCE.get(mobility, lambda u: u['confidence_level'])
    eff_conf = conf_fn(user)
    score, label, _ = engine.score_segment(
        slope=sample_road['slope_pct'],
        water=water_depth,
        width=sample_road['sidewalk_width_m'],
        obstruction=obstruction,
        confidence=eff_conf
    )
    emoji = "✅" if label == "SAFE" else "⚠️" if label == "CAUTION" else "❌"
    print(f"{user['name_en']:<35} {mobility:<20} {eff_conf:>5} {score:>7.1f} {emoji} {label}")

# ─────────────────────────────────────────────────────────────
# SAVE SCORED ROADS
# ─────────────────────────────────────────────────────────────
scores_path = os.path.join(OUTPUT_DIR, 'road_scores.json')
with open(scores_path, 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print(f"\n✅ Scores saved: {scores_path}")
print("\nNext: Run 03_route_calculator.py to find best paths per user")
