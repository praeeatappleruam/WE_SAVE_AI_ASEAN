"""
WE SAVE — Dashboard Router
Endpoints for the rescue command center dashboard.
"""

from fastapi import APIRouter
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import data_loader as db

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("")
def get_dashboard():
    """Full dashboard data — map, priority queue, flood zones, sensors."""
    return db.dashboard_data


@router.get("/priority-queue")
def get_priority_queue():
    """Vulnerability-ranked rescue priority queue."""
    return {
        "count": len(db.priority_queue),
        "queue": db.priority_queue,
    }


@router.get("/flood-zones")
def get_flood_zones():
    """Current GISDRA flood zones with obstruction data."""
    return {
        "source": "GISDRA",
        "update_frequency": "AM/PM during flood events",
        "zones": db.flood_zones,
    }


@router.get("/water-sensors")
def get_water_sensors():
    """ThaiWater sensor readings — hourly updates."""
    return {
        "source": "ThaiWater",
        "update_frequency": "Every 60 minutes",
        "stations": db.water_sensors,
    }


@router.get("/shelters")
def get_shelters():
    """All shelters with capacity and accessibility info."""
    return {
        "total": len(db.shelters),
        "wheelchair_accessible": sum(1 for s in db.shelters if s["wheelchair_accessible"]),
        "shelters": db.shelters,
    }


@router.get("/summary")
def get_summary():
    """Quick stats for dashboard header cards."""
    pq = db.priority_queue
    return {
        "total_registered": len(db.users),
        "no_response": sum(1 for u in db.users if u["checkin_status"] == "no_response"),
        "flagged": sum(1 for u in db.users if u["checkin_status"] == "flagged"),
        "ok": sum(1 for u in db.users if u["checkin_status"] == "ok"),
        "high_priority_rescues": sum(1 for p in pq if p["vulnerability_score"] >= 70),
        "roads_blocked": sum(
            len(z["roads_blocked"]) for z in db.flood_zones
        ),
        "max_water_depth_cm": max(
            z["current_water_depth_cm"] for z in db.flood_zones
        ),
        "disaster_status": db.dashboard_data.get("disaster_status", "ACTIVE"),
    }
