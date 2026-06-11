"""
WE SAVE — Registry Router
Vulnerable user registry — read and manage.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import data_loader as db

router = APIRouter(prefix="/api/registry", tags=["Registry"])


class NewUser(BaseModel):
    name: str
    age: int
    mobility_type: str          # walking / cane / wheelchair_manual / wheelchair_electric / bedridden
    confidence_level: int       # 0-10
    health_conditions: list[str] = []
    living_alone: bool
    zone: str
    lat: float
    lon: float
    emergency_contact: Optional[str] = None


@router.get("")
def get_all_users():
    """All registered vulnerable users."""
    return {
        "total": len(db.users),
        "users": db.users,
    }


@router.get("/{user_id}")
def get_user(user_id: str):
    """Single user profile by ID."""
    user = db.users_by_id.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    return user


@router.post("")
def register_user(user: NewUser):
    """
    Register a new vulnerable user.
    In production: writes to PostGIS database.
    Demo: returns the profile that would be saved.
    """
    import random, string
    new_id = "user_" + "".join(random.choices(string.digits, k=3))
    profile = {
        "user_id": new_id,
        **user.dict(),
        "vulnerability_score": 0,  # recalculated on save
        "checkin_status": "new",
        "line_user_id": None,
        "registered_date": "2025-11-26",
        "last_checkin": None,
    }
    return {
        "message": "User registered successfully",
        "user_id": new_id,
        "profile": profile,
    }


@router.get("/{user_id}/checkin-history")
def get_checkin_history(user_id: str):
    """Weekly check-in history for a user."""
    user = db.users_by_id.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    # Demo: return mock history
    return {
        "user_id": user_id,
        "name": user["name"],
        "history": [
            {"week": "2025-W47", "status": "ok",          "mobility_update": "ปกติ"},
            {"week": "2025-W46", "status": "ok",          "mobility_update": "ปกติ"},
            {"week": "2025-W45", "status": "flagged",     "mobility_update": "แย่ลงนิดหน่อย"},
            {"week": "2025-W44", "status": "ok",          "mobility_update": "ปกติ"},
            {"week": "2025-W43", "status": "no_response", "mobility_update": None},
        ]
    }
