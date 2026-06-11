# Part 3 — Rescue Command Center Dashboard

Standalone HTML rescue dashboard for emergency coordinators.

## Run

No build needed — just open in browser:

```bash
open dashboard.html
# or double-click the file
```

## Features

- **Real-time map** of Hat Yai with user pins, flood zones, shelters
- **Priority rescue queue** ranked by vulnerability score
- **ThaiWater sensor** sparkline charts
- **GISDRA flood zones** with depth and obstruction data
- **Show Route** — reveals step-by-step directions per user
- **Dispatch** button — triggers rescue assignment
- **Flood Alert** / **SOS** simulation buttons for demo
- Works standalone — no backend required for demo

## Connect to live backend

To use live data from Part 2, update the API calls at the top of `dashboard.html`:

```js
const API_BASE = 'http://localhost:8000'; // your Part 2 backend
```
