# 🐋 WE SAVE
### Waypoint Engine for Smart & Accessible Vulnerable Evacuation

> *Built for those left behind — because a system that works for the most vulnerable, works for everyone.*

**ASEAN AI Hackathon 2026 · Track 02: Public Health & Telemedicine**
**Pilot area: Hat Yai, Songkhla, Thailand**

---

## What is WE SAVE?

WE SAVE is an AI-powered evacuation routing system that calculates **personalized safe routes** for vulnerable groups — elderly, persons with disabilities, and hospital patients — during flood disasters and in daily life.

It does three things:

| | Function | Description |
|---|---|---|
| 🔮 | **Know Before** | Predicts flood impact 6–12h ahead, delivers offline route before internet fails |
| 🗺️ | **Can Leave** | Fuzzy Logic finds the safest path for *this specific person's body* |
| 🚨 | **Can Arrive** | Rescue teams get a priority queue ranked by vulnerability score |

---

## The Problem

- ASEAN accounts for **50%+ of global disaster mortalities** — 63% of events are floods
- **60.9% of Thai elderly refuse to evacuate** — not stubbornness, but no personalized guidance
- Persons with disabilities die at **2–4× the general rate** in disasters
- Rescue teams work blind — no unified system showing who is stranded and how to reach them

---

## Tech Stack

| Layer | Technology |
|---|---|
| Terrain intelligence | AlphaEarth Foundations (Google DeepMind) via Google Earth Engine |
| Flood data | GISDRA (official Thai government, AM/PM updates) |
| Water levels | ThaiWater API (hourly) |
| Road network | OpenStreetMap + QGIS |
| AI routing | Fuzzy Logic (scikit-fuzzy) |
| Flood prediction | XGBoost |
| Vulnerability scoring | Random Forest |
| Backend API | FastAPI + PostGIS |
| User interface | LINE LIFF + Orca bot (น้องออร์ก้า) |
| Rescue dashboard | HTML + Leaflet.js |

---

## Repository Structure

```
WE_SAVE_AI_ASEAN/
│
├── part1-data-pipeline/     ← Data generation + AI models
│   ├── 01_generate_data.py  ← Hat Yai terrain, shelters, users, flood zones
│   ├── 01b_download_buildings.py ← Hat Yai building footprints (OSM Overpass API)
│   ├── 02_fuzzy_routing.py  ← Fuzzy Logic engine scores all road segments
│   ├── 03_route_calculator.py ← Route finder + vulnerability scoring
│   ├── 04_generate_timeline.py ← 24h simulated flood timeline for the time slider
│   ├── 05_hotspot_analysis.py ← Emerging Hot Spot Analysis (Getis-Ord Gi*)
│   ├── 07_train_flood_model.py ← Train XGBoost flood forecaster (6 horizons)
│   ├── 08_route_explanations.py ← Fuzzy route explanations for user demo profiles
│   ├── 06_embed_dashboard.py ← Embeds generated data into dashboard.html (@GEN markers, idempotent)
│   ├── data/                ← Input data (terrain, registry, flood zones)
│   └── output/              ← Processed outputs (routes, priority queue)
│
├── part2-backend/           ← FastAPI REST API
│   ├── main.py              ← App entry point
│   ├── data_loader.py       ← Loads all data at startup
│   ├── routers/             ← dashboard, registry, routing, alert endpoints
│   ├── models/              ← Fuzzy Logic engine module
│   └── requirements.txt
│
├── part3-dashboard/         ← Rescue Command Center (standalone HTML)
│   └── dashboard.html       ← Open directly in browser — 3D buildings, time slider, hot spot analysis, XGBoost flood forecast, fuzzy route explainability, demo mode, shareable links
│
└── part4-linebot/           ← Orca LINE Bot (น้องออร์ก้า)
    ├── index.js             ← Express server + webhook
    ├── handlers/            ← Message routing logic
    └── utils/               ← Message templates, sessions, backend API client
```

---

## Quick Start

### Run the full system

**Step 1 — Generate data (Part 1)**
```bash
cd part1-data-pipeline
pip install pandas numpy scikit-learn scikit-fuzzy geopandas shapely
python 01_generate_data.py
python 02_fuzzy_routing.py
python 03_route_calculator.py
```

**Step 2 — Start API server (Part 2)**
```bash
cd part2-backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
# API docs: http://localhost:8000/docs
```

**Step 3 — Open rescue dashboard (Part 3)**
```bash
# Simply open in browser:
open part3-dashboard/dashboard.html
```

**Step 4 — Run LINE bot (Part 4)**
```bash
cd part4-linebot
npm install
cp .env.example .env
# Fill in LINE credentials, then:
npm start
# Expose with: ngrok http 3000
```

---

## Meet Orca — น้องออร์ก้า 🐋

Orca is our LINE bot companion — a cute, gender-neutral mascot designed to feel like a trusted grandchild for elderly users. Orca collects user profiles, runs weekly health check-ins, and delivers personalized evacuation routes before internet fails during floods.

**Normal mode:** Weekly 3-question check-in · Profile onboarding · Daily navigation

**Disaster mode:** Flood alert with offline route · SOS signal → rescue dashboard · Buddy matching

---

## Key API Endpoints

```
GET  /health                          Service status
GET  /api/dashboard/priority-queue    Vulnerability-ranked rescue queue
GET  /api/dashboard/summary           Stats for dashboard header
GET  /api/route/{user_id}             Personalized safe route
POST /api/route/calculate             Route for any mobility profile
POST /api/alert/flood                 Trigger flood alert broadcast
POST /api/alert/sos                   Receive SOS signal
```

---

## Data Sources

| Source | What it provides | Status |
|---|---|---|
| ThaiWater API | River water levels (hourly) | ✅ Ready |
| GISDRA | Official flood zones + obstruction data | ✅ Ready |
| Open-Meteo | Weather forecast | ✅ Ready |
| AlphaEarth / GEE | Terrain embeddings 2017–present | ✅ Free non-commercial |
| OpenStreetMap | Road network | ✅ Ready |
| QGIS + Thai contour data | Slope per road segment | ⚠️ Pending (สวทช. mentor) |
| LINE self-registration | Vulnerable user registry | ✅ Ready |

---


## ASEAN Impact

WE SAVE is built on open data available across all ASEAN nations. Scaling to new countries requires no rebuild — only swapping the terrain and flood data layers.

- **173 million** elderly people across ASEAN by 2050
- **146 million** directly threatened by flooding
- Addresses the **2–4× disaster mortality gap** for persons with disabilities

---
