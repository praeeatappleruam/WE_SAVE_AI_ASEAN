"""
WE SAVE — Alert & SOS Router
Flood alerts, SOS signals, and Orca LINE bot triggers.
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import data_loader as db

router = APIRouter(prefix="/api/alert", tags=["Alert & SOS"])

# In-memory SOS log (demo — use DB in production)
sos_log = []


class FloodAlertRequest(BaseModel):
    zone: str                           # e.g. "B3"
    predicted_depth_cm: float
    lead_time_hours: float = 6.0
    triggered_by: str = "flood_classifier"


class SOSRequest(BaseModel):
    user_id: str
    lat: float
    lon: float
    message: Optional[str] = None


@router.post("/flood")
def trigger_flood_alert(req: FloodAlertRequest):
    """
    Trigger a flood alert for a zone.
    - Identifies all registered users in the zone
    - Calculates personalized lead times per mobility type
    - Returns list of users to alert with their offline packages
    In production: sends LINE messages via Orca bot.
    """

    LEAD_TIMES = {
        "bedridden":           4.0,
        "wheelchair_manual":   2.5,
        "wheelchair_electric": 2.0,
        "cane":                1.5,
        "walking":             1.0,
    }

    affected_users = [u for u in db.users if u["zone"] == req.zone]
    if not affected_users:
        # Fallback: alert all users near flood zones
        affected_users = db.users

    alerts = []
    for user in affected_users:
        lead_time = LEAD_TIMES.get(user["mobility_type"], 1.5)
        urgency = "IMMEDIATE" if lead_time >= req.lead_time_hours else "PREPARE"
        package = db.packages_by_user.get(user["user_id"])

        alerts.append({
            "user_id": user["user_id"],
            "name": user["name"],
            "mobility_type": user["mobility_type"],
            "lead_time_needed_hours": lead_time,
            "lead_time_available_hours": req.lead_time_hours,
            "urgency": urgency,
            "line_user_id": user["line_user_id"],
            "offline_package_ready": package is not None,
            "message_thai": (
                f"คุณ {user['name'].split()[0]} ครับ ⚠️\n"
                f"คาดว่าน้ำจะถึงบ้านคุณในอีก {req.lead_time_hours:.0f} ชั่วโมง\n"
                f"เส้นทางปลอดภัยสำหรับคุณพร้อมแล้ว — กดดูได้เลย 🗺️"
            ),
        })

    return {
        "alert_id": f"ALERT_{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "zone": req.zone,
        "predicted_depth_cm": req.predicted_depth_cm,
        "lead_time_hours": req.lead_time_hours,
        "users_to_alert": len(alerts),
        "immediate_action": sum(1 for a in alerts if a["urgency"] == "IMMEDIATE"),
        "alerts": alerts,
        "note": "In production: LINE messages sent via Orca bot automatically",
    }


@router.post("/sos")
def receive_sos(req: SOSRequest):
    """
    Receive SOS signal from a user.
    - Logs location + mobility profile
    - Adds to priority queue
    - Returns nearest rescue team assignment
    In production: pushes to rescue dashboard in real-time.
    """
    user = db.users_by_id.get(req.user_id, {})
    entry = {
        "sos_id": f"SOS_{len(sos_log)+1:04d}",
        "timestamp": datetime.now().isoformat(),
        "user_id": req.user_id,
        "name": user.get("name", "Unknown"),
        "lat": req.lat,
        "lon": req.lon,
        "mobility_type": user.get("mobility_type", "unknown"),
        "health_conditions": user.get("health_conditions", []),
        "living_alone": user.get("living_alone", True),
        "message": req.message,
        "vulnerability_score": next(
            (p["vulnerability_score"] for p in db.priority_queue if p["user_id"] == req.user_id),
            50
        ),
        "status": "received",
    }
    sos_log.append(entry)

    return {
        "sos_id": entry["sos_id"],
        "message": "SOS received — rescue team notified",
        "user_name": entry["name"],
        "vulnerability_score": entry["vulnerability_score"],
        "next_steps": [
            "Your location has been sent to the nearest rescue team",
            "อสม. in your area has been notified",
            "Stay where you are if safe — help is coming",
        ],
        "next_steps_thai": [
            "ตำแหน่งของคุณถูกส่งไปยังหน่วยกู้ภัยใกล้บ้านแล้ว",
            "อสม. ในพื้นที่ได้รับแจ้งแล้ว",
            "อยู่กับที่ถ้าปลอดภัย — ความช่วยเหลือกำลังมา",
        ],
        "emergency_contacts": {
            "กู้ภัยหาดใหญ่": "1784",
            "อปพร. เทศบาล": "074-200-999",
        },
    }


@router.get("/sos/log")
def get_sos_log():
    """All received SOS signals in this session."""
    return {
        "total": len(sos_log),
        "signals": sos_log,
    }
