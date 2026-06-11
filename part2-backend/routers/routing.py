"""
WE SAVE — Routing Router
Personalized safe route calculation using Fuzzy Logic engine.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import math, sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import data_loader as db
from models.fuzzy_engine import score_segment, effective_confidence

router = APIRouter(prefix="/api/route", tags=["Routing"])


def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def get_flood_depth_at(lat, lon):
    """Estimate water depth at a location from GISDRA zones."""
    for zone in sorted(db.flood_zones, key=lambda z: z["current_water_depth_cm"], reverse=True):
        b = zone["bounds"]
        if b["south"] <= lat <= b["north"] and b["west"] <= lon <= b["east"]:
            return zone["current_water_depth_cm"]
    return 0


def get_blocked_roads():
    blocked = set()
    for zone in db.flood_zones:
        for rid in zone.get("roads_blocked", []):
            blocked.add(rid)
    return blocked


def find_safe_route(user: dict, destination: dict) -> dict:
    """Fuzzy Logic personalized routing."""
    needs_wheelchair = user["mobility_type"] in [
        "wheelchair_manual", "wheelchair_electric", "bedridden"
    ]
    conf = effective_confidence(user)
    blocked = get_blocked_roads()
    dest_lat, dest_lon = destination["lat"], destination["lon"]

    # Score all segments for this user
    scored = []
    for road in db.roads:
        obstruction = 1 if road["id"] in blocked else 0
        water = get_flood_depth_at(road["mid_lat"], road["mid_lon"])
        sc, label, _ = score_segment(
            slope=road["slope_pct"],
            water=water,
            width=road["sidewalk_width_m"],
            obstruction=obstruction,
            confidence=conf,
        )
        if label == "DANGEROUS":
            continue
        if needs_wheelchair and not road["wheelchair_accessible"]:
            continue
        scored.append({**road, "safety_score": sc, "label": label, "water_depth_cm": water})

    # Greedy routing toward destination
    current_lat, current_lon = user["lat"], user["lon"]
    route_segs, visited = [], set()

    for _ in range(8):
        best, best_val = None, -1
        for seg in scored:
            if seg["id"] in visited:
                continue
            d_from = haversine(current_lat, current_lon, seg["mid_lat"], seg["mid_lon"])
            if d_from > 700:
                continue
            d_to = haversine(seg["mid_lat"], seg["mid_lon"], dest_lat, dest_lon)
            val = seg["safety_score"] * 0.6 + (1 / (d_to + 1)) * 40000 * 0.4
            if val > best_val:
                best_val, best = val, seg
        if not best:
            break
        route_segs.append(best)
        current_lat, current_lon = best["mid_lat"], best["mid_lon"]
        visited.add(best["id"])

    total_dist = sum(s["length_m"] for s in route_segs)
    avg_safety = (sum(s["safety_score"] for s in route_segs) / len(route_segs)) if route_segs else 0
    eta_min = round(total_dist / 40) if total_dist > 0 else 0

    # Thai step-by-step
    steps = []
    for i, seg in enumerate(route_segs):
        d = seg["length_m"]
        dist_str = f"{int(d)} เมตร" if d < 100 else f"{d/1000:.1f} กิโลเมตร"
        note = " ⚠️ (น้ำตื้น — ระวัง)" if seg["flood_risk"] == "medium" else ""
        steps.append(f"{i+1}. เดินตามถนน{seg['name']} {dist_str}{note}")
    steps.append(f"{len(steps)+1}. ถึง {destination.get('name', 'Shelter')} ✅")

    return {
        "user_id": user["user_id"],
        "mobility_type": user["mobility_type"],
        "effective_confidence": conf,
        "destination": destination,
        "route_summary": {
            "segments": len(route_segs),
            "total_distance_m": round(total_dist),
            "avg_safety_score": round(avg_safety, 1),
            "estimated_time_min": eta_min,
            "wheelchair_compatible": needs_wheelchair,
        },
        "step_by_step_thai": steps,
        "segments": [
            {
                "road_id": s["id"],
                "road_name": s["name"],
                "safety_score": s["safety_score"],
                "label": s["label"],
                "length_m": s["length_m"],
                "flood_risk": s["flood_risk"],
                "water_depth_cm": s["water_depth_cm"],
            }
            for s in route_segs
        ],
        "emergency_contacts": {
            "กู้ภัยหาดใหญ่": "1784",
            "อปพร. เทศบาล": "074-200-999",
            "อสม. ประจำพื้นที่": "086-100-2345",
        },
    }


# ── Endpoints ────────────────────────────────────────────────

@router.get("/{user_id}")
def get_route_for_user(user_id: str, shelter_id: Optional[str] = None):
    """
    Calculate personalized safe route for a registered user.
    Optionally specify a target shelter_id, otherwise uses nearest compatible.
    """
    user = db.users_by_id.get(user_id)
    if not user:
        raise HTTPException(404, f"User {user_id} not found")

    needs_wheelchair = user["mobility_type"] in [
        "wheelchair_manual", "wheelchair_electric", "bedridden"
    ]

    if shelter_id:
        destination = db.shelters_by_id.get(shelter_id)
        if not destination:
            raise HTTPException(404, f"Shelter {shelter_id} not found")
    else:
        # Find nearest compatible shelter
        compatible = [
            s for s in db.shelters
            if s["status"] == "operational"
            and (not needs_wheelchair or s["wheelchair_accessible"])
            and (s["capacity"] - s["current_occupancy"]) > 0
        ]
        if not compatible:
            compatible = db.shelters
        destination = min(
            compatible,
            key=lambda s: haversine(user["lat"], user["lon"], s["lat"], s["lon"])
        )

    return find_safe_route(user, destination)


@router.get("/{user_id}/offline-package")
def get_offline_package(user_id: str):
    """
    Get pre-computed offline route package for a user.
    Delivered via LINE before internet fails during flood alert.
    """
    package = db.packages_by_user.get(user_id)
    if not package:
        raise HTTPException(404, f"No offline package for user {user_id}")
    return package


class RouteRequest(BaseModel):
    mobility_type: str
    confidence_level: int
    health_conditions: list[str] = []
    living_alone: bool = False
    lat: float
    lon: float
    shelter_id: Optional[str] = None


@router.post("/calculate")
def calculate_route_anonymous(req: RouteRequest):
    """
    Calculate route for an anonymous user (e.g. demo or new registration).
    """
    user = {
        "user_id": "anon",
        "name": "ผู้ใช้ทั่วไป",
        "mobility_type": req.mobility_type,
        "confidence_level": req.confidence_level,
        "health_conditions": req.health_conditions,
        "living_alone": req.living_alone,
        "lat": req.lat,
        "lon": req.lon,
    }
    needs_wheelchair = req.mobility_type in [
        "wheelchair_manual", "wheelchair_electric", "bedridden"
    ]
    compatible = [
        s for s in db.shelters
        if s["status"] == "operational"
        and (not needs_wheelchair or s["wheelchair_accessible"])
    ]
    destination = min(
        compatible or db.shelters,
        key=lambda s: haversine(req.lat, req.lon, s["lat"], s["lon"])
    )
    return find_safe_route(user, destination)
