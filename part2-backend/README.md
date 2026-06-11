# Part 2 — FastAPI Backend

REST API serving personalized evacuation routing, rescue dashboard data, and flood alerts.

## Run

```bash
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

API docs: **http://localhost:8000/docs**

## Key endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Service status |
| GET | `/api/dashboard/summary` | Header stats |
| GET | `/api/dashboard/priority-queue` | Ranked rescue queue |
| GET | `/api/route/{user_id}` | Personalized safe route |
| POST | `/api/route/calculate` | Route for any profile |
| POST | `/api/alert/flood` | Trigger flood alert |
| POST | `/api/alert/sos` | Receive SOS signal |

## Structure

```
part2-backend/
├── main.py           # FastAPI app + CORS
├── data_loader.py    # Loads all JSON at startup
├── requirements.txt
├── routers/
│   ├── dashboard.py  # Dashboard + flood zones + sensors
│   ├── registry.py   # User registry
│   ├── routing.py    # Fuzzy Logic route calculation
│   └── alert.py      # Flood alerts + SOS
├── models/
│   └── fuzzy_engine.py  # Core Fuzzy Logic module
├── data/             # Input data (from Part 1)
└── output/           # Processed outputs (from Part 1)
```
