"""
WE SAVE — FastAPI Backend
=========================
Main application entry point.

Run with:
    uvicorn main:app --reload --port 8000

API docs:
    http://localhost:8000/docs       (Swagger UI)
    http://localhost:8000/redoc      (ReDoc)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers.dashboard import router as dashboard_router
from routers.registry  import router as registry_router
from routers.routing   import router as routing_router
from routers.alert     import router as alert_router

# ── App ───────────────────────────────────────────────────────
app = FastAPI(
    title="WE SAVE API",
    description="""
**WE SAVE** — Waypoint Engine for Smart & Accessible Vulnerable Evacuation

AI-powered personalized evacuation routing for elderly, persons with disabilities,
and hospital patients during flood disasters in ASEAN.

## Core endpoints

| Group | Description |
|---|---|
| `/api/dashboard` | Rescue command center data — map, priority queue, flood zones |
| `/api/registry`  | Vulnerable user registry — read and register |
| `/api/route`     | Fuzzy Logic personalized routing |
| `/api/alert`     | Flood alerts and SOS signals |
""",
    version="1.0.0",
    contact={"name": "WE SAVE Team", "email": "wesave@hackathon.dev"},
)

# ── CORS (allow React dashboard and LINE LIFF) ────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────
app.include_router(dashboard_router)
app.include_router(registry_router)
app.include_router(routing_router)
app.include_router(alert_router)


# ── Health check ──────────────────────────────────────────────
@app.get("/", tags=["Health"])
def root():
    return {
        "service": "WE SAVE API",
        "status": "operational",
        "version": "1.0.0",
        "disaster_mode": True,
        "pilot_area": "Hat Yai, Songkhla, Thailand",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health():
    import data_loader as db
    return {
        "status": "ok",
        "data_loaded": {
            "roads": len(db.roads),
            "users": len(db.users),
            "shelters": len(db.shelters),
            "flood_zones": len(db.flood_zones),
            "water_sensors": len(db.water_sensors),
        }
    }
