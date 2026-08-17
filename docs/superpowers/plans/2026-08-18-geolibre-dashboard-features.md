# GeoLibre-inspired Dashboard Features — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** เพิ่มฟีเจอร์ 6 ตัวจาก design spec (auto legend, swatches, time slider, emerging hot spot, 3D buildings, basemap toggle + share links) เข้า WE SAVE rescue dashboard โดยยังเปิดไฟล์ HTML เดียว demo ได้

**Architecture:** Pipeline Python ใหม่ 4 ไฟล์ (ดาวน์โหลดตึก, สร้าง timeline จำลอง, คำนวณ Getis-Ord Gi*, ฉีดข้อมูลเข้า HTML ระหว่าง marker comments) + แก้ `dashboard.html` เพิ่ม LAYER_REGISTRY กลางที่ขับทั้ง legend/pills/toggle และฟีเจอร์ map ใหม่ทั้งหมด

**Tech Stack:** Python 3 (numpy, shapely, requests, pytest) · MapLibre GL JS 4.7.1 (มีอยู่แล้วใน dashboard) · ไม่มี dependency ใหม่ฝั่ง browser

**Spec:** `docs/superpowers/specs/2026-08-17-geolibre-dashboard-features-design.md`

## Global Constraints

- ทุกการสุ่มใน pipeline ใช้ `random.Random(42)` — รันซ้ำได้ผลเหมือนเดิม (ห้าม `random.seed` global, ห้าม `datetime.now()`)
- Timeline มี **24 step** เริ่ม `2026-06-10T06:00:00` (step ละ 1 ชม.)
- สีใช้ token เดิมของ dashboard: safe `#34c98e`, warn `#f2b441`, danger `#e8546f`, info `#4f7df9`
- เกณฑ์สถิติ: hot ที่ z ≥ 1.96, cold ที่ z ≤ −1.96, trend มีนัยสำคัญที่ p < 0.05, "เกือบตลอด" = ≥ 90% ของ steps
- dashboard ต้องทำงานได้เมื่อ `TIMELINE`/`HOTSPOT`/`BUILDINGS` เป็น `null` (graceful degradation)
- พิกัดใน JSON ปัดเศษ 5 ตำแหน่ง, z-score ปัด 2 ตำแหน่ง
- ห้ามแตะ `01_generate_data.py`, `02_fuzzy_routing.py`, `03_route_calculator.py`
- คอมมิตท้ายทุก task; ข้อความคอมมิตลงท้ายด้วย `Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>`
- คำสั่งทั้งหมดรันจาก `part1-data-pipeline/` เว้นแต่ระบุอื่น (Windows: ใช้ `python` ไม่ใช่ `python3`)

**หมายเหตุการตัดสินใจ:** spec §6 บอก "ขยาย 01_download_osm.py" — plan นี้แยกเป็นไฟล์ใหม่ `01b_download_buildings.py` แทน เพราะ (1) `01_download_osm.py` ใช้ osmnx ซึ่งไม่อยู่ใน dependency ที่ README ระบุ และเป็นสคริปต์ linear ที่รันทั้งไฟล์ทีเดียว (2) ตึกใช้แค่ `requests` ก็พอ ไม่ต้องเพิ่ม dependency หนัก ผลลัพธ์ (`data/hatyai_buildings.json`) ตรงตาม spec ทุกประการ

---

### Task 1: Building footprints downloader (`01b_download_buildings.py`)

**Files:**
- Create: `part1-data-pipeline/01b_download_buildings.py`
- Create: `part1-data-pipeline/tests/conftest.py`
- Create: `part1-data-pipeline/tests/test_buildings.py`
- Create: `part1-data-pipeline/data/hatyai_buildings.json` (ผลจากการรันสคริปต์ — commit ลง repo เป็น fallback ตาม spec §6)

**Interfaces:**
- Produces: `data/hatyai_buildings.json` — GeoJSON FeatureCollection, แต่ละ feature: `geometry` (Polygon, พิกัด 5 ตำแหน่ง), `properties: { "osm_id": int, "btype": str, "h": float }`
- Produces (import ได้): `estimate_height(tags: dict, osm_id) -> float`, `ring_area_m2(ring: list[[lon,lat]]) -> float`, `stable_hash(s) -> int`

- [ ] **Step 1: ติดตั้ง dependencies**

```powershell
pip install requests shapely numpy pytest
```

- [ ] **Step 2: เขียน failing tests**

สร้าง `part1-data-pipeline/tests/conftest.py`:

```python
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
```

สร้าง `part1-data-pipeline/tests/test_buildings.py`:

```python
import importlib

bld = importlib.import_module("01b_download_buildings")


def test_height_from_levels_wins_over_type():
    assert bld.estimate_height({"building": "hospital", "building:levels": "3"}, 1) == 3 * 3.2


def test_height_hospital_default():
    assert bld.estimate_height({"building": "hospital"}, 1) == 24.0


def test_height_house_is_deterministic_and_in_range():
    h1 = bld.estimate_height({"building": "house"}, 12345)
    h2 = bld.estimate_height({"building": "house"}, 12345)
    assert h1 == h2
    assert 4.0 <= h1 <= 7.0


def test_height_generic_in_range():
    h = bld.estimate_height({"building": "yes"}, 999)
    assert 5.0 <= h <= 9.0


def test_ring_area_of_known_square():
    # สี่เหลี่ยม 0.001° x 0.001° ที่ lat ~7° ≈ 111.32m x 110.49m ≈ 12,300 m²
    ring = [[100.47, 7.0], [100.471, 7.0], [100.471, 7.001], [100.47, 7.001], [100.47, 7.0]]
    area = bld.ring_area_m2(ring)
    assert 11500 < area < 13000


def test_bad_levels_falls_back_to_type():
    assert bld.estimate_height({"building": "hotel", "building:levels": "abc"}, 1) == 20.0
```

หมายเหตุ: ชื่อไฟล์ขึ้นต้นด้วยเลขจึง import ตรงๆ ไม่ได้ ต้องใช้ `importlib.import_module`

- [ ] **Step 3: รัน test ยืนยันว่า fail**

```powershell
python -m pytest tests/test_buildings.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named '01b_download_buildings'`

- [ ] **Step 4: เขียน `01b_download_buildings.py`**

```python
"""
WE SAVE — Step 1b: Download Hat Yai building footprints (OSM Overpass API)
Output: data/hatyai_buildings.json (GeoJSON FeatureCollection)
- ความสูงประมาณจาก building:levels หรือ default ตามประเภทอาคาร (deterministic)
- ถ้า Overpass ล่มและมีไฟล์เดิมอยู่แล้ว → ใช้ไฟล์เดิม (fallback ตาม spec)
"""
import json
import math
import os

import requests

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
OUT_PATH = os.path.join(DATA_DIR, 'hatyai_buildings.json')

# bbox แคบกว่า pilot bbox เพื่อคุมจำนวนตึก (ครอบ demo view center 100.479,7.003)
SOUTH, WEST, NORTH, EAST = 6.99, 100.455, 7.02, 100.50
MAX_BUILDINGS = 9000
MIN_AREA_M2 = 30.0
M_PER_DEG_LAT = 111320.0

OVERPASS_ENDPOINTS = [
    'https://overpass-api.de/api/interpreter',
    'https://overpass.kumi.systems/api/interpreter',
]
QUERY = f"""
[out:json][timeout:120];
way["building"]({SOUTH},{WEST},{NORTH},{EAST});
out body geom;
"""

TYPE_HEIGHTS = {
    'hospital': 24.0, 'hotel': 20.0, 'apartments': 18.0,
    'mall': 15.0, 'retail': 15.0, 'commercial': 15.0, 'supermarket': 15.0,
    'office': 12.0, 'school': 8.0, 'college': 8.0, 'university': 8.0,
}
HOUSE_TYPES = {'house', 'residential', 'detached', 'terrace', 'terraced', 'hut', 'bungalow'}


def stable_hash(s):
    """hash เสถียรข้ามการรัน (hash() ของ Python ถูก salt ต่อ process)"""
    h = 0
    for ch in str(s):
        h = (h * 131 + ord(ch)) % 1000003
    return h


def estimate_height(tags, osm_id):
    levels = tags.get('building:levels')
    if levels:
        try:
            return round(float(levels) * 3.2, 1)
        except ValueError:
            pass
    btype = tags.get('building', 'yes')
    if btype in TYPE_HEIGHTS:
        return TYPE_HEIGHTS[btype]
    if btype in HOUSE_TYPES:
        return float(4 + stable_hash(osm_id) % 4)      # 4–7 m
    return float(5 + stable_hash(osm_id) % 5)          # 5–9 m


def ring_area_m2(ring):
    """shoelace บนพิกัดองศา แปลงเป็น m² ด้วย local scale ที่ latitude ของ ring"""
    if len(ring) < 4:
        return 0.0
    lat0 = sum(p[1] for p in ring) / len(ring)
    kx = M_PER_DEG_LAT * math.cos(math.radians(lat0))
    ky = M_PER_DEG_LAT
    area = 0.0
    for i in range(len(ring) - 1):
        x1, y1 = ring[i][0] * kx, ring[i][1] * ky
        x2, y2 = ring[i + 1][0] * kx, ring[i + 1][1] * ky
        area += x1 * y2 - x2 * y1
    return abs(area) / 2.0


def fetch_overpass():
    last_err = None
    for url in OVERPASS_ENDPOINTS:
        try:
            print(f"  querying {url} ...")
            r = requests.post(url, data={'data': QUERY}, timeout=180)
            r.raise_for_status()
            return r.json()
        except Exception as e:                                   # noqa: BLE001
            print(f"  !! {url} failed: {e}")
            last_err = e
    raise last_err


def main():
    print("=" * 60)
    print("WE SAVE — Step 1b: Download Hat Yai building footprints")
    print("=" * 60)
    os.makedirs(DATA_DIR, exist_ok=True)
    try:
        raw = fetch_overpass()
    except Exception as e:                                       # noqa: BLE001
        if os.path.exists(OUT_PATH):
            print(f"  Overpass unavailable ({e}) — using committed fallback {OUT_PATH}")
            return
        raise SystemExit(f"Overpass failed and no fallback file exists: {e}")

    feats = []
    for el in raw.get('elements', []):
        geom = el.get('geometry')
        if el.get('type') != 'way' or not geom or len(geom) < 4:
            continue
        ring = [[round(p['lon'], 5), round(p['lat'], 5)] for p in geom]
        if ring[0] != ring[-1]:
            ring.append(ring[0])
        area = ring_area_m2(ring)
        if area < MIN_AREA_M2:
            continue
        tags = el.get('tags', {})
        feats.append({
            'type': 'Feature',
            'properties': {
                'osm_id': el['id'],
                'btype': tags.get('building', 'yes'),
                'h': estimate_height(tags, el['id']),
                '_area': area,
            },
            'geometry': {'type': 'Polygon', 'coordinates': [ring]},
        })

    feats.sort(key=lambda f: -f['properties']['_area'])
    feats = feats[:MAX_BUILDINGS]
    for f in feats:
        del f['properties']['_area']

    fc = {'type': 'FeatureCollection', 'features': feats}
    with open(OUT_PATH, 'w', encoding='utf-8') as fh:
        json.dump(fc, fh, ensure_ascii=False, separators=(',', ':'))
    print(f"  Saved {len(feats)} buildings -> {OUT_PATH} "
          f"({os.path.getsize(OUT_PATH) / 1024:.0f} KB)")
    print("Step 1b complete")


if __name__ == '__main__':
    main()
```

- [ ] **Step 5: รัน test ยืนยันว่า pass**

```powershell
python -m pytest tests/test_buildings.py -v
```

Expected: 6 passed

- [ ] **Step 6: รันสคริปต์จริง**

```powershell
python 01b_download_buildings.py
```

Expected: `Saved N buildings -> ...` โดย N อยู่ราว 3,000–9,000 · ถ้า Overpass ล่มทั้ง 2 endpoint ให้รอแล้วรันใหม่ (ครั้งแรกยังไม่มี fallback)

- [ ] **Step 7: ตรวจผลไฟล์**

```powershell
python -c "import json; fc=json.load(open('data/hatyai_buildings.json',encoding='utf-8')); print(len(fc['features']), fc['features'][0]['properties'])"
```

Expected: จำนวน ≥ 1000 และ properties มี `osm_id`, `btype`, `h`

- [ ] **Step 8: Commit (รวมไฟล์ข้อมูลเป็น fallback)**

```powershell
git add 01b_download_buildings.py tests/ data/hatyai_buildings.json
git commit -m "feat(pipeline): download Hat Yai building footprints from Overpass"
```

---

### Task 2: Timeline library (`timeline_lib.py`)

**Files:**
- Create: `part1-data-pipeline/timeline_lib.py`
- Create: `part1-data-pipeline/tests/test_timeline.py`

**Interfaces:**
- Produces (Task 3 ใช้):
  - `N_STEPS = 24`, `START_ISO = "2026-06-10T06:00:00"`
  - `step_timestamps() -> list[str]` (24 ISO strings)
  - `phase_factor(step: int) -> float` (0.0–1.0)
  - `zone_base_polygon(bounds: dict) -> shapely.Polygon` — ellipse ใน bounds `{north,south,east,west}`
  - `zone_multiplier(risk: str) -> float` — high 1.0 / medium 0.8 / low 0.5
  - `severity_at(risk: str, eff: float) -> int` — 0–3
  - `zone_polygon_at(base_poly, eff: float) -> shapely.Polygon | None`
  - `gen_sensor_series(readings_24h: list, critical: float) -> list[float]` (24 ค่า)
  - `gen_sos_events() -> list[dict]` — `{id, lat, lon, step, user_type}`
  - `building_states(centroids: list[shapely.Point], polys_by_step: list[list[tuple[Polygon, int]]]) -> list[list[int]]`
  - `round_geom(geojson_dict, nd=5) -> dict`

- [ ] **Step 1: เขียน failing tests**

สร้าง `part1-data-pipeline/tests/test_timeline.py`:

```python
import timeline_lib as tl
from shapely.geometry import Point


def test_phase_factor_shape():
    assert tl.phase_factor(0) == 0.0
    assert tl.phase_factor(5) < tl.phase_factor(9) < tl.phase_factor(12)
    assert tl.phase_factor(13) == tl.phase_factor(17) == 1.0
    assert tl.phase_factor(23) < tl.phase_factor(18)


def test_step_timestamps():
    ts = tl.step_timestamps()
    assert len(ts) == tl.N_STEPS
    assert ts[0] == "2026-06-10T06:00:00"
    assert ts[1] == "2026-06-10T07:00:00"


def test_zone_polygon_scaling_monotonic():
    bounds = {"north": 7.008, "south": 6.997, "east": 100.478, "west": 100.458}
    base = tl.zone_base_polygon(bounds)
    small = tl.zone_polygon_at(base, 0.5)
    big = tl.zone_polygon_at(base, 1.0)
    assert small.area < big.area
    assert tl.zone_polygon_at(base, 0.05) is None      # ต่ำกว่า threshold → ไม่มีน้ำ


def test_severity_rules():
    assert tl.severity_at("high", 0.05) == 0
    assert tl.severity_at("high", 0.5) == 2
    assert tl.severity_at("high", 0.9) == 3
    assert tl.severity_at("medium", 0.9) == 2
    assert tl.severity_at("low", 0.9) == 1


def test_sensor_series():
    s = tl.gen_sensor_series([2.1, 2.3, 2.5], critical=4.2)
    assert len(s) == tl.N_STEPS
    assert s[0] == 2.1
    assert max(s) > 4.2            # พีคเกิน critical
    assert s[23] < s[15]           # ช่วงท้ายน้ำลด


def test_sos_events_deterministic_and_valid():
    a = tl.gen_sos_events()
    b = tl.gen_sos_events()
    assert a == b                  # seed 42 → เหมือนกันทุกครั้ง
    assert len(a) == 50
    assert all(0 <= e["step"] <= tl.N_STEPS - 1 for e in a)
    assert all(6.9 < e["lat"] < 7.1 and 100.4 < e["lon"] < 100.6 for e in a)


def test_building_states():
    from shapely.geometry import Polygon
    zone = Polygon([(100.0, 7.0), (100.01, 7.0), (100.01, 7.01), (100.0, 7.01)])
    polys_by_step = [[], [(zone, 3)]]
    inside = Point(100.005, 7.005)
    near = Point(100.0104, 7.005)      # ~44m จากขอบ → เสี่ยง
    far = Point(100.05, 7.005)
    states = tl.building_states([inside, near, far], polys_by_step)
    assert states[0] == [0, 2]
    assert states[1] == [0, 1]
    assert states[2] == [0, 0]
```

- [ ] **Step 2: รัน test ยืนยันว่า fail**

```powershell
python -m pytest tests/test_timeline.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'timeline_lib'`

- [ ] **Step 3: เขียน `timeline_lib.py`**

```python
"""
WE SAVE — timeline_lib: ฟังก์ชัน pure สำหรับสร้างเหตุการณ์น้ำท่วมจำลอง 24 ชม.
ใช้โดย 04_generate_timeline.py — deterministic ทั้งหมด (Random(42))
"""
import math
import random
from datetime import datetime, timedelta

from shapely.affinity import scale as shp_scale
from shapely.geometry import Polygon, mapping

N_STEPS = 24
START_ISO = "2026-06-10T06:00:00"
EFF_THRESHOLD = 0.12                      # ต่ำกว่านี้ = ยังไม่มีน้ำ
RISK_DIST_DEG = 80.0 / 111320.0           # 80 เมตร เป็นองศา (ระยะ "เสี่ยง")

USER_TYPES = ['elderly', 'wheelchair', 'bedridden', 'cane', 'walking']
SOS_CLUSTERS = [
    # (center_lat, center_lon, count, step_lo, step_hi, spread_deg, mode)
    (7.0025, 100.4680, 24, 6, 17, 0.0035, 'late'),    # U-Tapao — เร่งตัว (intensifying)
    (7.0070, 100.4755, 14, 14, 20, 0.0030, 'uniform'), # City Center — โผล่ช่วงท้าย (new)
]
SOS_SCATTER = (12, 3, 22, 6.985, 100.45, 7.03, 100.50)  # (count, lo, hi, s, w, n, e)


def step_timestamps():
    t0 = datetime.fromisoformat(START_ISO)
    return [(t0 + timedelta(hours=i)).isoformat() for i in range(N_STEPS)]


def phase_factor(step):
    """0-5 ก่อนท่วม → 6-12 น้ำขึ้น → 13-17 พีค → 18-23 น้ำลด"""
    if step <= 5:
        return 0.15 * (step / 5.0)
    if step <= 12:
        return 0.15 + 0.85 * ((step - 5) / 7.0)
    if step <= 17:
        return 1.0
    return max(0.25, 1.0 - 0.15 * (step - 17))


def zone_base_polygon(bounds, n_pts=24):
    cx = (bounds['east'] + bounds['west']) / 2.0
    cy = (bounds['north'] + bounds['south']) / 2.0
    rx = (bounds['east'] - bounds['west']) / 2.0
    ry = (bounds['north'] - bounds['south']) / 2.0
    pts = [(cx + rx * math.cos(2 * math.pi * i / n_pts),
            cy + ry * math.sin(2 * math.pi * i / n_pts)) for i in range(n_pts)]
    return Polygon(pts)


def zone_multiplier(risk):
    return {'high': 1.0, 'medium': 0.8, 'low': 0.5}.get(risk, 0.5)


def severity_at(risk, eff):
    if eff < EFF_THRESHOLD:
        return 0
    if risk == 'high':
        return 3 if eff >= 0.75 else (2 if eff >= 0.4 else 1)
    if risk == 'medium':
        return 2 if eff >= 0.75 else 1
    return 1


def zone_polygon_at(base_poly, eff):
    if eff < EFF_THRESHOLD:
        return None
    return shp_scale(base_poly, xfact=eff, yfact=eff, origin='centroid')


def gen_sensor_series(readings_24h, critical):
    base = readings_24h[0]
    peak = critical + 0.3
    return [round(base + (peak - base) * phase_factor(t), 2) for t in range(N_STEPS)]


def gen_sos_events():
    rng = random.Random(42)
    events = []
    for (clat, clon, count, lo, hi, spread, mode) in SOS_CLUSTERS:
        for _ in range(count):
            step = int(round(rng.triangular(lo, hi, hi if mode == 'late' else (lo + hi) / 2)))
            events.append({
                'lat': round(clat + rng.uniform(-spread, spread), 5),
                'lon': round(clon + rng.uniform(-spread, spread), 5),
                'step': max(0, min(N_STEPS - 1, step)),
                'user_type': rng.choice(USER_TYPES),
            })
    count, lo, hi, s, w, n, e = SOS_SCATTER
    for _ in range(count):
        events.append({
            'lat': round(rng.uniform(s, n), 5),
            'lon': round(rng.uniform(w, e), 5),
            'step': rng.randint(lo, hi),
            'user_type': rng.choice(USER_TYPES),
        })
    for i, ev in enumerate(events):
        ev['id'] = f"sos_{i + 1:03d}"
    return events


def building_states(centroids, polys_by_step):
    """คืน state ต่อตึกต่อ step: 0 ปลอดภัย, 1 เสี่ยง (≤80m จากน้ำ sev>=2 หรืออยู่ในโซน sev 1), 2 ถูกน้ำท่วม"""
    out = []
    for pt in centroids:
        states = []
        for step_polys in polys_by_step:
            s = 0
            for poly, sev in step_polys:
                minx, miny, maxx, maxy = poly.bounds
                if not (minx - RISK_DIST_DEG <= pt.x <= maxx + RISK_DIST_DEG
                        and miny - RISK_DIST_DEG <= pt.y <= maxy + RISK_DIST_DEG):
                    continue
                if sev >= 2:
                    if poly.contains(pt):
                        s = 2
                        break
                    if s < 1 and poly.distance(pt) <= RISK_DIST_DEG:
                        s = 1
                elif sev == 1 and s == 0 and poly.contains(pt):
                    s = 1
            states.append(s)
        out.append(states)
    return out


def round_geom(geom_dict, nd=5):
    """ปัดเศษพิกัดใน GeoJSON geometry dict (รองรับ Polygon)"""
    def rnd(coords):
        if isinstance(coords[0], (int, float)):
            return [round(coords[0], nd), round(coords[1], nd)]
        return [rnd(c) for c in coords]
    return {'type': geom_dict['type'], 'coordinates': rnd(geom_dict['coordinates'])}


def zone_geometry_at(base_poly, eff, nd=5):
    poly = zone_polygon_at(base_poly, eff)
    return round_geom(mapping(poly), nd) if poly is not None else None
```

- [ ] **Step 4: รัน test ยืนยันว่า pass**

```powershell
python -m pytest tests/test_timeline.py -v
```

Expected: 7 passed

- [ ] **Step 5: Commit**

```powershell
git add timeline_lib.py tests/test_timeline.py
git commit -m "feat(pipeline): timeline_lib - deterministic flood event simulation helpers"
```

---

### Task 3: Timeline generator script (`04_generate_timeline.py`)

**Files:**
- Create: `part1-data-pipeline/04_generate_timeline.py`
- อ่าน: `data/gisdra_flood_zones.json` (fields: `zone_id`, `zone_name`, `risk_level`, `bounds{north,south,east,west}`), `data/thaiwater_sensors.json` (fields: `station_id`, `station_name`, `lat`, `lon`, `warning_level_m`, `critical_level_m`, `readings_24h`), `data/hatyai_buildings.json` (จาก Task 1)

**Interfaces:**
- Produces: `output/timeline_data.json`:
  ```jsonc
  { "steps": [str × 24],
    "flood_zones": [{ "zone_id", "name", "risk", "severity_by_step": [int × 24], "geometry_by_step": [Polygon|null × 24] }],
    "sensors": [{ "station_id", "name", "lat", "lon", "warning_level_m", "critical_level_m", "levels_by_step": [float × 24] }],
    "sos_events": [{ "id", "lat", "lon", "step", "user_type" }] }
  ```
- Produces: `output/buildings_render.json` — GeoJSON FC, feature: `geometry` Polygon, `properties: { "h": float, "s": [int × 24] }`

- [ ] **Step 1: เขียน `04_generate_timeline.py`**

```python
"""
WE SAVE — Step 4: สร้างเหตุการณ์น้ำท่วมจำลอง 24 ชม. สำหรับ Time Slider
Input : data/gisdra_flood_zones.json, data/thaiwater_sensors.json, data/hatyai_buildings.json
Output: output/timeline_data.json, output/buildings_render.json
"""
import json
import os

from shapely.geometry import shape

import timeline_lib as tl

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
OUT = os.path.join(BASE, 'output')


def load(name):
    with open(os.path.join(DATA, name), encoding='utf-8') as f:
        return json.load(f)


def main():
    print("=" * 60)
    print("WE SAVE — Step 4: Generate flood timeline (24 steps)")
    print("=" * 60)
    os.makedirs(OUT, exist_ok=True)
    zones_in = load('gisdra_flood_zones.json')
    sensors_in = load('thaiwater_sensors.json')
    buildings_in = load('hatyai_buildings.json')

    steps = tl.step_timestamps()

    # ── flood zones ──
    flood_zones = []
    polys_by_step = [[] for _ in range(tl.N_STEPS)]   # [(shapely_poly, severity)] ต่อ step
    for z in zones_in:
        base = tl.zone_base_polygon(z['bounds'])
        mult = tl.zone_multiplier(z['risk_level'])
        sev_list, geom_list = [], []
        for t in range(tl.N_STEPS):
            eff = tl.phase_factor(t) * mult
            sev = tl.severity_at(z['risk_level'], eff)
            geom = tl.zone_geometry_at(base, eff)
            sev_list.append(sev)
            geom_list.append(geom)
            if geom is not None:
                polys_by_step[t].append((shape(geom), sev))
        flood_zones.append({
            'zone_id': z['zone_id'], 'name': z['zone_name'], 'risk': z['risk_level'],
            'severity_by_step': sev_list, 'geometry_by_step': geom_list,
        })
    print(f"  [1/4] zones: {len(flood_zones)}")

    # ── sensors ──
    sensors = [{
        'station_id': s['station_id'], 'name': s['station_name'],
        'lat': s['lat'], 'lon': s['lon'],
        'warning_level_m': s['warning_level_m'], 'critical_level_m': s['critical_level_m'],
        'levels_by_step': tl.gen_sensor_series(s['readings_24h'], s['critical_level_m']),
    } for s in sensors_in]
    print(f"  [2/4] sensors: {len(sensors)}")

    # ── SOS ──
    sos = tl.gen_sos_events()
    print(f"  [3/4] SOS events: {len(sos)}")

    timeline = {'steps': steps, 'flood_zones': flood_zones, 'sensors': sensors, 'sos_events': sos}
    p1 = os.path.join(OUT, 'timeline_data.json')
    with open(p1, 'w', encoding='utf-8') as f:
        json.dump(timeline, f, ensure_ascii=False, separators=(',', ':'))
    print(f"        -> {p1} ({os.path.getsize(p1) / 1024:.0f} KB)")

    # ── buildings render (สถานะน้ำท่วมราย step ต่อตึก) ──
    feats = buildings_in['features']
    centroids = [shape(f['geometry']).centroid for f in feats]
    states = tl.building_states(centroids, polys_by_step)
    out_feats = [{
        'type': 'Feature',
        'properties': {'h': f['properties']['h'], 's': st},
        'geometry': f['geometry'],
    } for f, st in zip(feats, states)]
    flooded_final = sum(1 for f in out_feats if f['properties']['s'][-1] == 2)
    p2 = os.path.join(OUT, 'buildings_render.json')
    with open(p2, 'w', encoding='utf-8') as f:
        json.dump({'type': 'FeatureCollection', 'features': out_feats}, f,
                  ensure_ascii=False, separators=(',', ':'))
    print(f"  [4/4] buildings: {len(out_feats)} (flooded at last step: {flooded_final})")
    print(f"        -> {p2} ({os.path.getsize(p2) / 1024:.0f} KB)")
    print("Step 4 complete — next: python 05_hotspot_analysis.py")


if __name__ == '__main__':
    main()
```

- [ ] **Step 2: รันและตรวจผล**

```powershell
python 04_generate_timeline.py
python -c "import json; d=json.load(open('output/timeline_data.json',encoding='utf-8')); print(len(d['steps']), len(d['flood_zones']), len(d['sensors']), len(d['sos_events']))"
```

Expected: สคริปต์จบไม่มี error · ผล print `24 4 3 50` (zones 4, sensors 3 ตามไฟล์ data เดิม)

- [ ] **Step 3: ตรวจ sanity ของ timeline**

```powershell
python -c "import json; d=json.load(open('output/timeline_data.json',encoding='utf-8')); z=d['flood_zones'][0]; print('sev@0,9,15,23 =', z['severity_by_step'][0], z['severity_by_step'][9], z['severity_by_step'][15], z['severity_by_step'][23]); print('geom@0 none:', z['geometry_by_step'][0] is None)"
```

Expected: severity เพิ่มจาก 0 → สูงสุดช่วง step 15 แล้วลดลง เช่น `sev@0,9,15,23 = 0 2 3 1` และ `geom@0 none: True`

- [ ] **Step 4: Commit**

```powershell
git add 04_generate_timeline.py output/timeline_data.json output/buildings_render.json
git commit -m "feat(pipeline): generate 24-step flood timeline + per-building flood states"
```

---

### Task 4: Hot spot library (`hotspot_lib.py`) — Getis-Ord Gi* + จำแนก category

**Files:**
- Create: `part1-data-pipeline/hotspot_lib.py`
- Create: `part1-data-pipeline/tests/test_hotspot.py`

**Interfaces:**
- Produces (Task 5 ใช้):
  - `Z_HOT = 1.96`
  - `gi_star_cube(cube: np.ndarray[T,R,C]) -> np.ndarray[T,R,C]` — z-score ต่อ (t, cell), เพื่อนบ้าน 3×3×3 (space 8 ทิศ + self, time ±1)
  - `mann_kendall(series) -> tuple[float, float]` — (z_mk, p_two_sided)
  - `classify(z_series: list[float]) -> str | None` — เช่น `"intensifying_hot"`, `"new_cold"`, หรือ `None`
  - `make_grid(west, south, east, north, cell_lat=0.00225, cell_lon=0.00226) -> dict{west,south,cell_lat,cell_lon,nrows,ncols}`
  - `cell_index(grid, lat, lon) -> tuple[int,int] | None`
  - `build_cube(grid, n_steps, sos_events, polys_by_step) -> np.ndarray`

- [ ] **Step 1: เขียน failing tests**

สร้าง `part1-data-pipeline/tests/test_hotspot.py`:

```python
import numpy as np
import hotspot_lib as hs


def test_gi_star_center_cluster_is_hottest():
    cube = np.zeros((1, 5, 5))
    cube[0, 2, 2] = 10.0
    cube[0, 2, 1] = cube[0, 2, 3] = cube[0, 1, 2] = cube[0, 3, 2] = 6.0
    z = hs.gi_star_cube(cube)
    assert z[0, 2, 2] == z.max()
    assert z[0, 2, 2] > 1.96
    assert z[0, 0, 0] < 0          # มุมไกลไม่มีค่า → ต่ำกว่า mean


def test_gi_star_constant_cube_is_zero():
    z = hs.gi_star_cube(np.full((2, 3, 3), 5.0))
    assert np.allclose(z, 0.0)


def test_mann_kendall_trend():
    z_up, p_up = hs.mann_kendall(list(range(24)))
    assert z_up > 0 and p_up < 0.001
    z_flat, p_flat = hs.mann_kendall([1.0] * 24)
    assert z_flat == 0.0 and p_flat > 0.9


HOT = 3.0
NOTHOT = 0.0
COLD = -3.0


def test_classify_categories():
    n = 24
    assert hs.classify([NOTHOT] * (n - 1) + [HOT]) == 'new_hot'
    assert hs.classify([HOT] * n) == 'persistent_hot'
    rising = [2.0 + 2.0 * i / (n - 1) for i in range(n)]          # ทุกค่า ≥ 1.96, เทรนด์ขึ้น
    assert hs.classify(rising) == 'intensifying_hot'
    falling = [5.0 - 3.0 * i / (n - 1) for i in range(n)]         # จบที่ 2.0 ยัง hot, เทรนด์ลง
    assert hs.classify(falling) == 'diminishing_hot'
    sporadic = ([HOT, NOTHOT] * (n // 2))[:-1] + [HOT]            # สลับ hot/ไม่ hot จบ hot
    assert hs.classify(sporadic) == 'sporadic_hot'
    assert hs.classify([COLD] * 3 + [NOTHOT] * (n - 4) + [HOT]) == 'oscillating_hot'
    assert hs.classify([HOT] * (n - 2) + [NOTHOT, NOTHOT]) == 'historical_hot'
    assert hs.classify([COLD] * n) == 'persistent_cold'
    assert hs.classify([NOTHOT] * n) is None


def test_grid_and_cube():
    grid = hs.make_grid(100.0, 7.0, 100.0226, 7.0225)   # 10x10 cells
    assert grid['ncols'] == 10 and grid['nrows'] == 10
    assert hs.cell_index(grid, 7.001, 100.001) == (0, 0)
    assert hs.cell_index(grid, 8.0, 100.001) is None
    sos = [{'lat': 7.001, 'lon': 100.001, 'step': 0}]
    cube = hs.build_cube(grid, 4, sos, [[] for _ in range(4)])
    assert cube[0, 0, 0] == 1 and cube[1, 0, 0] == 1 and cube[2, 0, 0] == 1
    assert cube[3, 0, 0] == 0                            # นับย้อนหลัง 3 ชม. เท่านั้น
```

- [ ] **Step 2: รัน test ยืนยันว่า fail**

```powershell
python -m pytest tests/test_hotspot.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'hotspot_lib'`

- [ ] **Step 3: เขียน `hotspot_lib.py`**

```python
"""
WE SAVE — hotspot_lib: Getis-Ord Gi* บน space-time cube + จำแนก Emerging Hot Spot
เกณฑ์ตาม spec: hot z>=1.96, cold z<=-1.96, trend Mann-Kendall p<0.05, "เกือบตลอด" >=90%
"""
import math

import numpy as np
from shapely.geometry import Point

Z_HOT = 1.96
PCT_THRESH = 0.9
P_TREND = 0.05


def gi_star_cube(cube):
    """z-score Gi* ต่อ (t,r,c) — เพื่อนบ้าน binary weight 3x3 เชิงพื้นที่ x ±1 step เชิงเวลา"""
    cube = np.asarray(cube, dtype=float)
    T, R, C = cube.shape
    n = cube.size
    xbar = cube.mean()
    s = cube.std()
    z = np.zeros_like(cube)
    if s == 0 or n < 2:
        return z
    for t in range(T):
        for r in range(R):
            for c in range(C):
                block = cube[max(0, t - 1):t + 2, max(0, r - 1):r + 2, max(0, c - 1):c + 2]
                w = block.size
                den = s * math.sqrt((n * w - w * w) / (n - 1))
                if den > 0:
                    z[t, r, c] = (block.sum() - xbar * w) / den
    return z


def mann_kendall(series):
    """คืน (z_mk, p_two_sided) — ไม่ใช้ scipy: p จาก erfc"""
    x = list(series)
    n = len(x)
    s = 0
    for i in range(n - 1):
        for j in range(i + 1, n):
            s += (x[j] > x[i]) - (x[j] < x[i])
    var = n * (n - 1) * (2 * n + 5) / 18.0
    if s > 0:
        zmk = (s - 1) / math.sqrt(var)
    elif s < 0:
        zmk = (s + 1) / math.sqrt(var)
    else:
        zmk = 0.0
    p = math.erfc(abs(zmk) / math.sqrt(2))
    return zmk, p


def _classify_side(flags, opp, zmk, p, positive):
    """จำแนกฝั่งเดียว (hot: positive=True / cold: positive=False) — flags คือ bool array ของฝั่งนั้น"""
    final = bool(flags[-1])
    frac = flags.mean()
    trend_strengthen = (p < P_TREND) and ((zmk > 0) == positive)
    trend_weaken = (p < P_TREND) and (zmk != 0) and ((zmk > 0) != positive)
    if final:
        if flags[:-1].sum() == 0:
            return 'new'
        if opp.any():
            return 'oscillating'
        if frac >= PCT_THRESH:
            if trend_strengthen:
                return 'intensifying'
            if trend_weaken:
                return 'diminishing'
            return 'persistent'
        return 'sporadic'
    if frac >= PCT_THRESH:
        return 'historical'
    return None


def classify(z_series):
    z = np.asarray(z_series, dtype=float)
    hot = z >= Z_HOT
    cold = z <= -Z_HOT
    zmk, p = mann_kendall(z_series)
    if hot[-1] or (not cold[-1] and hot.mean() >= PCT_THRESH):
        cat = _classify_side(hot, cold, zmk, p, positive=True)
        return f"{cat}_hot" if cat else None
    if cold[-1] or cold.mean() >= PCT_THRESH:
        cat = _classify_side(cold, hot, zmk, p, positive=False)
        return f"{cat}_cold" if cat else None
    return None


def make_grid(west, south, east, north, cell_lat=0.00225, cell_lon=0.00226):
    return {
        'west': west, 'south': south, 'cell_lat': cell_lat, 'cell_lon': cell_lon,
        'ncols': int(math.ceil((east - west) / cell_lon)),
        'nrows': int(math.ceil((north - south) / cell_lat)),
    }


def cell_index(grid, lat, lon):
    c = int((lon - grid['west']) // grid['cell_lon'])
    r = int((lat - grid['south']) // grid['cell_lat'])
    if 0 <= r < grid['nrows'] and 0 <= c < grid['ncols']:
        return r, c
    return None


def build_cube(grid, n_steps, sos_events, polys_by_step):
    """ค่า cell = SOS ย้อนหลัง 3 ชม. + 1 ถ้า centroid ของ cell อยู่ในน้ำ severity>=2"""
    cube = np.zeros((n_steps, grid['nrows'], grid['ncols']))
    for ev in sos_events:
        idx = cell_index(grid, ev['lat'], ev['lon'])
        if idx is None:
            continue
        r, c = idx
        for t in range(ev['step'], min(ev['step'] + 3, n_steps)):
            cube[t, r, c] += 1
    for t in range(n_steps):
        flooded = [p for p, sev in polys_by_step[t] if sev >= 2]
        if not flooded:
            continue
        for r in range(grid['nrows']):
            lat = grid['south'] + (r + 0.5) * grid['cell_lat']
            for c in range(grid['ncols']):
                lon = grid['west'] + (c + 0.5) * grid['cell_lon']
                for p in flooded:
                    minx, miny, maxx, maxy = p.bounds
                    if minx <= lon <= maxx and miny <= lat <= maxy and p.contains(Point(lon, lat)):
                        cube[t, r, c] += 1
                        break
    return cube
```

- [ ] **Step 4: รัน test ยืนยันว่า pass**

```powershell
python -m pytest tests/test_hotspot.py -v
```

Expected: 6 passed · ถ้า `test_classify_categories` fail ที่เคสใด ให้ print `hs.mann_kendall(series)` ของเคสนั้นดูว่า p/ทิศทาง ตรงตามเกณฑ์หรือไม่ — ห้ามแก้เกณฑ์ใน lib ให้ผ่าน test โดยไม่เข้าใจสาเหตุ

- [ ] **Step 5: Commit**

```powershell
git add hotspot_lib.py tests/test_hotspot.py
git commit -m "feat(pipeline): Getis-Ord Gi* space-time cube + emerging hot spot classification"
```

---

### Task 5: Hot spot analysis script (`05_hotspot_analysis.py`)

**Files:**
- Create: `part1-data-pipeline/05_hotspot_analysis.py`
- อ่าน: `output/timeline_data.json` (จาก Task 3)

**Interfaces:**
- Produces: `output/hotspot_grid.json` — GeoJSON FC เฉพาะ cell ที่มี category · feature properties: `{ "cell_id": "r{r}_c{c}", "category": str, "z_by_step": [float×24 ปัด 2], "z_final": float, "p_final": float }`

- [ ] **Step 1: เขียน `05_hotspot_analysis.py`**

```python
"""
WE SAVE — Step 5: Emerging Hot Spot Analysis (Getis-Ord Gi*) บนพื้นที่ pilot หาดใหญ่
Input : output/timeline_data.json
Output: output/hotspot_grid.json (GeoJSON — เฉพาะ cell ที่มี pattern)
"""
import json
import math
import os
from collections import Counter

from shapely.geometry import shape

import hotspot_lib as hs

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'output')

# pilot bbox เดิมของโปรเจกต์ (README part1): W 100.42, S 6.98, E 100.49, N 7.05
GRID_W, GRID_S, GRID_E, GRID_N = 100.42, 6.98, 100.49, 7.05


def main():
    print("=" * 60)
    print("WE SAVE — Step 5: Emerging Hot Spot Analysis (Gi*)")
    print("=" * 60)
    with open(os.path.join(OUT, 'timeline_data.json'), encoding='utf-8') as f:
        tld = json.load(f)
    n_steps = len(tld['steps'])

    polys_by_step = [[] for _ in range(n_steps)]
    for z in tld['flood_zones']:
        for t, geom in enumerate(z['geometry_by_step']):
            if geom is not None:
                polys_by_step[t].append((shape(geom), z['severity_by_step'][t]))

    grid = hs.make_grid(GRID_W, GRID_S, GRID_E, GRID_N)
    print(f"  [1/3] grid {grid['nrows']}x{grid['ncols']} cells x {n_steps} steps")
    cube = hs.build_cube(grid, n_steps, tld['sos_events'], polys_by_step)
    print(f"  [2/3] cube total events: {cube.sum():.0f}")
    zc = hs.gi_star_cube(cube)

    feats = []
    for r in range(grid['nrows']):
        for c in range(grid['ncols']):
            series = zc[:, r, c]
            cat = hs.classify(series)
            if cat is None:
                continue
            w = grid['west'] + c * grid['cell_lon']
            s_ = grid['south'] + r * grid['cell_lat']
            e = w + grid['cell_lon']
            n_ = s_ + grid['cell_lat']
            rnd = lambda v: round(v, 5)
            z_final = float(series[-1])
            feats.append({
                'type': 'Feature',
                'properties': {
                    'cell_id': f"r{r}_c{c}",
                    'category': cat,
                    'z_by_step': [round(float(v), 2) for v in series],
                    'z_final': round(z_final, 2),
                    'p_final': round(math.erfc(abs(z_final) / math.sqrt(2)), 4),
                },
                'geometry': {'type': 'Polygon', 'coordinates': [[
                    [rnd(w), rnd(s_)], [rnd(e), rnd(s_)], [rnd(e), rnd(n_)],
                    [rnd(w), rnd(n_)], [rnd(w), rnd(s_)],
                ]]},
            })

    counts = Counter(f['properties']['category'] for f in feats)
    p = os.path.join(OUT, 'hotspot_grid.json')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump({'type': 'FeatureCollection', 'features': feats}, f,
                  ensure_ascii=False, separators=(',', ':'))
    print(f"  [3/3] classified cells: {len(feats)}")
    for cat, cnt in sorted(counts.items()):
        print(f"        {cat}: {cnt}")
    print(f"        -> {p} ({os.path.getsize(p) / 1024:.0f} KB)")
    print("Step 5 complete — next: python 06_embed_dashboard.py")


if __name__ == '__main__':
    main()
```

- [ ] **Step 2: รันและตรวจผล**

```powershell
python 05_hotspot_analysis.py
```

Expected: จบไม่มี error · มี classified cells > 10 · category counts ควรมีอย่างน้อย `new_hot`, `intensifying_hot` หรือ `persistent_hot` (SOS clusters ออกแบบมาให้เกิด pattern เหล่านี้) — ถ้าได้ 0 cells ให้เช็คว่า timeline มี SOS ตรง bbox grid

- [ ] **Step 3: Commit**

```powershell
git add 05_hotspot_analysis.py output/hotspot_grid.json
git commit -m "feat(pipeline): emerging hot spot analysis over pilot-area space-time grid"
```

---

### Task 6: Data markers ใน dashboard + embed script (`06_embed_dashboard.py`)

**Files:**
- Modify: `part3-dashboard/dashboard.html` (เพิ่ม marker block หลัง `const C = {...}` ~line 708)
- Create: `part1-data-pipeline/06_embed_dashboard.py`
- Create: `part1-data-pipeline/tests/test_embed.py`

**Interfaces:**
- Produces (ฝั่ง JS, task 7–12 ใช้): global consts `TIMELINE`, `HOTSPOT`, `BUILDINGS` — เป็น object ตาม schema ใน Task 3/5 หรือ `null` เมื่อยังไม่ embed
- Produces (ฝั่ง Python): `inject(html: str, name: str, payload_json: str) -> str` ใน `06_embed_dashboard.py`

- [ ] **Step 1: เพิ่ม marker block ใน dashboard.html**

Edit — ค้นหา (unique):

```js
// Accent palette mapped to design tokens
const C = { safe:"#34c98e", warn:"#f2b441", danger:"#e8546f", info:"#4f7df9" };
```

แทนที่ด้วย:

```js
// Accent palette mapped to design tokens
const C = { safe:"#34c98e", warn:"#f2b441", danger:"#e8546f", info:"#4f7df9" };

// ── GENERATED DATA — filled by part1-data-pipeline/06_embed_dashboard.py ──
/* @GEN:TIMELINE:BEGIN */
const TIMELINE = null;
/* @GEN:TIMELINE:END */
/* @GEN:HOTSPOT:BEGIN */
const HOTSPOT = null;
/* @GEN:HOTSPOT:END */
/* @GEN:BUILDINGS:BEGIN */
const BUILDINGS = null;
/* @GEN:BUILDINGS:END */
```

- [ ] **Step 2: เขียน failing test**

สร้าง `part1-data-pipeline/tests/test_embed.py`:

```python
import importlib

emb = importlib.import_module("06_embed_dashboard")

HTML = """<script>
/* @GEN:TIMELINE:BEGIN */
const TIMELINE = null;
/* @GEN:TIMELINE:END */
</script>"""


def test_inject_replaces_between_markers():
    out = emb.inject(HTML, 'TIMELINE', '{"steps":[1]}')
    assert 'const TIMELINE = {"steps":[1]};' in out
    assert 'const TIMELINE = null' not in out
    assert '/* @GEN:TIMELINE:BEGIN */' in out and '/* @GEN:TIMELINE:END */' in out


def test_inject_is_idempotent():
    once = emb.inject(HTML, 'TIMELINE', '{"a":1}')
    twice = emb.inject(once, 'TIMELINE', '{"a":1}')
    assert once == twice


def test_inject_missing_marker_raises():
    try:
        emb.inject(HTML, 'HOTSPOT', '{}')
        assert False, "should raise"
    except SystemExit:
        pass


def test_inject_preserves_backslashes():
    out = emb.inject(HTML, 'TIMELINE', '{"s":"a\\\\nb"}')
    assert '"a\\\\nb"' in out
```

- [ ] **Step 3: รัน test ยืนยันว่า fail**

```powershell
python -m pytest tests/test_embed.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named '06_embed_dashboard'`

- [ ] **Step 4: เขียน `06_embed_dashboard.py`**

```python
"""
WE SAVE — Step 6: ฝังข้อมูล generated ลง dashboard.html ระหว่าง @GEN markers
รันซ้ำได้ (idempotent) — backup ไฟล์เดิมเป็น dashboard.html.bak ก่อนเขียนทับ
"""
import json
import os
import re
import shutil

BASE = os.path.dirname(os.path.abspath(__file__))
DASH = os.path.abspath(os.path.join(BASE, '..', 'part3-dashboard', 'dashboard.html'))
SOURCES = {
    'TIMELINE': ('timeline_data.json', '04_generate_timeline.py'),
    'HOTSPOT': ('hotspot_grid.json', '05_hotspot_analysis.py'),
    'BUILDINGS': ('buildings_render.json', '04_generate_timeline.py'),
}


def inject(html, name, payload_json):
    pattern = re.compile(
        r'(/\* @GEN:' + name + r':BEGIN \*/)(.*?)(/\* @GEN:' + name + r':END \*/)',
        re.DOTALL)
    if not pattern.search(html):
        raise SystemExit(f"marker @GEN:{name} not found in dashboard.html")
    # ใช้ replacement function — payload มี backslash ได้โดยไม่พังจาก \g escape ของ re.sub
    return pattern.sub(
        lambda m: m.group(1) + "\nconst " + name + " = " + payload_json + ";\n" + m.group(3),
        html, count=1)


def main():
    print("=" * 60)
    print("WE SAVE — Step 6: Embed generated data into dashboard.html")
    print("=" * 60)
    with open(DASH, encoding='utf-8') as f:
        html = f.read()
    for name, (fname, producer) in SOURCES.items():
        path = os.path.join(BASE, 'output', fname)
        if not os.path.exists(path):
            raise SystemExit(f"missing output/{fname} — run: python {producer}")
        with open(path, encoding='utf-8') as f:
            data = json.load(f)                       # validate ว่าเป็น JSON จริง
        payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
        html = inject(html, name, payload)
        print(f"  embedded {name}: {len(payload) / 1024:.0f} KB")
    shutil.copyfile(DASH, DASH + '.bak')
    with open(DASH, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"  -> {DASH} ({os.path.getsize(DASH) / 1024:.0f} KB total)")
    print("Step 6 complete — open part3-dashboard/dashboard.html in a browser")


if __name__ == '__main__':
    main()
```

- [ ] **Step 5: รัน test ยืนยันว่า pass**

```powershell
python -m pytest tests/test_embed.py -v
```

Expected: 4 passed

- [ ] **Step 6: รัน embed จริง + smoke เปิดเบราว์เซอร์**

```powershell
python 06_embed_dashboard.py
Start-Process ..\part3-dashboard\dashboard.html
```

Expected: embed สำเร็จทั้ง 3 ชุด · เปิดเบราว์เซอร์ dashboard หน้าตา**เหมือนเดิมทุกประการ** (ยังไม่มี UI ใหม่) · DevTools Console: `TIMELINE.steps.length` = 24, ไม่มี error สีแดง

- [ ] **Step 7: เพิ่ม `.gitignore` สำหรับไฟล์ backup แล้ว commit**

เพิ่มบรรทัด `*.bak` ต่อท้ายไฟล์ `.gitignore` (root ของ repo) จากนั้น:

```powershell
git add ../.gitignore ../part3-dashboard/dashboard.html 06_embed_dashboard.py tests/test_embed.py
git commit -m "feat: embed pipeline data into dashboard via @GEN markers"
```

---

### Task 7: LAYER_REGISTRY + Automatic Legend + Symbology swatches

**Files:**
- Modify: `part3-dashboard/dashboard.html` — HTML pills block (~line 619), legend card (~line 627), JS `toggleLayer` (~line 1017), `let layers` (~line 729), INIT block (~line 1110), CSS ก่อน `</style>`

**Interfaces:**
- Consumes: ไม่มี (ฟีเจอร์แรกฝั่ง JS)
- Produces (task 8–12 ใช้): `LAYER_REGISTRY: Array`, `regGet(key) -> entry|undefined`, `registerLayer(entry)`, `toggleLayer(key, btn?)`, `renderLayerPills()`, `renderLegend()`, `glyphHTML(glyph, color) -> str` · registry entry shape: `{ key, label, glyph:'dot'|'line'|'square', color, visible:bool, legend:[{sw,color,label}], apply(show) }`

- [ ] **Step 1: แทน HTML pills 3 ปุ่มด้วย container**

Edit — ค้นหา:

```html
  <button class="toggle-pill active" data-layer="users" onclick="toggleLayer('users',this)">Persons</button>
  <button class="toggle-pill active" data-layer="shelters" onclick="toggleLayer('shelters',this)">Shelters</button>
  <button class="toggle-pill active" data-layer="floods" onclick="toggleLayer('floods',this)">Flood zones</button>
```

แทนที่ด้วย:

```html
  <span id="layer-pills" style="display:contents"></span>
```

- [ ] **Step 2: แทนเนื้อใน legend card**

Edit — ค้นหา:

```html
    <div class="legend-card glass" id="legend-card">
      <div class="legend-title">Map Legend</div>
      <div class="legend-item"><span class="legend-dot" style="background:var(--accent-danger)"></span>Stranded / SOS</div>
      <div class="legend-item"><span class="legend-dot" style="background:var(--accent-safe)"></span>Confirmed safe</div>
      <div class="legend-item"><span class="legend-dot" style="background:var(--accent-warn)"></span>Flagged / no response</div>
      <div class="legend-item"><span class="legend-dot" style="background:#fff;border:1px solid #ccc;border-radius:3px;width:12px;height:10px"></span>Shelter</div>
      <div class="legend-item"><span style="width:14px;height:0;border-top:2px dashed var(--accent-danger)"></span>Flood zone HIGH</div>
      <div class="legend-item"><span style="width:14px;height:0;border-top:2px dashed var(--accent-warn)"></span>Flood zone MED</div>
    </div>
```

แทนที่ด้วย:

```html
    <div class="legend-card glass" id="legend-card">
      <div class="legend-title">Map Legend</div>
      <div id="legend-body"></div>
    </div>
```

- [ ] **Step 3: ลบ state เก่า แล้วเพิ่ม registry**

Edit — ค้นหา:

```js
let layers = {users:true,shelters:true,floods:true};
```

แทนที่ด้วย:

```js
// ── LAYER REGISTRY — single source of truth: pills + legend + visibility ──
const LAYER_REGISTRY = [
  { key:'users', label:'Persons', glyph:'dot', color:'#e8546f', visible:true,
    legend:[{sw:'dot',color:'#e8546f',label:'Stranded / SOS'},
            {sw:'dot',color:'#34c98e',label:'Confirmed safe'},
            {sw:'dot',color:'#f2b441',label:'Flagged / no response'}],
    apply(show){ Object.values(userMarkers).forEach(m => m.getElement().style.display = show ? '' : 'none'); } },
  { key:'shelters', label:'Shelters', glyph:'square', color:'#ffffff', visible:true,
    legend:[{sw:'square',color:'#ffffff',label:'จุดพักพิง (Shelter)'}],
    apply(show){ shelterMarkers.forEach(m => m.getElement().style.display = show ? '' : 'none'); } },
  { key:'floods', label:'Flood zones', glyph:'line', color:'#e8546f', visible:true,
    legend:[{sw:'line',color:'#e8546f',label:'น้ำท่วมรุนแรง'},
            {sw:'line',color:'#f2b441',label:'น้ำท่วมปานกลาง'},
            {sw:'line',color:'#34c98e',label:'เฝ้าระวัง'}],
    apply(show){ ['floods-fill','floods-line'].forEach(id => {
      if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', show ? 'visible' : 'none'); }); } },
  { key:'routes', label:'Routes', glyph:'line', color:'#2f6bff', visible:true,
    legend:[{sw:'line',color:'#2f6bff',label:'เส้นทางอพยพ'}],
    apply(show){ ['routes-case','routes-line'].forEach(id => {
      if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', show ? 'visible' : 'none'); }); } },
];
function regGet(key){ return LAYER_REGISTRY.find(l => l.key === key); }
function registerLayer(entry){ LAYER_REGISTRY.push(entry); renderLayerPills(); renderLegend(); }
function glyphHTML(g, color){
  if (g === 'line')   return `<span class="sw sw-line" style="border-top-color:${color}"></span>`;
  if (g === 'square') return `<span class="sw sw-square" style="background:${color}"></span>`;
  return `<span class="sw sw-dot" style="background:${color}"></span>`;
}
function renderLayerPills(){
  const wrap = document.getElementById('layer-pills');
  wrap.innerHTML = '';
  LAYER_REGISTRY.forEach(e => {
    const b = document.createElement('button');
    b.className = 'toggle-pill' + (e.visible ? ' active' : '');
    b.innerHTML = glyphHTML(e.glyph, e.color) + e.label;
    b.onclick = () => toggleLayer(e.key, b);
    wrap.appendChild(b);
  });
}
function renderLegend(){
  const body = document.getElementById('legend-body');
  body.innerHTML = '';
  LAYER_REGISTRY.filter(e => e.visible && e.legend && e.legend.length).forEach(e => {
    const sec = document.createElement('div');
    sec.className = 'legend-sec';
    sec.innerHTML = `<div class="legend-sec-title">${e.label}</div>` +
      e.legend.map(r => `<div class="legend-item">${glyphHTML(r.sw, r.color)}${r.label}</div>`).join('');
    body.appendChild(sec);
  });
  if (!body.children.length) body.innerHTML = '<div class="legend-item">ไม่มี layer ที่เปิดอยู่</div>';
}
```

- [ ] **Step 4: แทน toggleLayer เดิม**

Edit — ค้นหา:

```js
function toggleLayer(type, btn) {
  layers[type] = !layers[type];
  btn.classList.toggle('active', layers[type]);
  const show = layers[type];
  if (type === 'users') {
    Object.values(userMarkers).forEach(m => m.getElement().style.display = show ? '' : 'none');
  } else if (type === 'shelters') {
    shelterMarkers.forEach(m => m.getElement().style.display = show ? '' : 'none');
  } else if (type === 'floods') {
    ['floods-fill','floods-line'].forEach(id => {
      if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', show ? 'visible' : 'none');
    });
  }
}
```

แทนที่ด้วย:

```js
function toggleLayer(key, btn) {
  const e = regGet(key);
  if (!e) return;
  e.visible = !e.visible;
  if (btn) btn.classList.toggle('active', e.visible);
  e.apply(e.visible);
  renderLegend();
}
```

- [ ] **Step 5: เพิ่ม CSS**

Edit — ค้นหา `</style>` แทนที่ด้วย:

```css
  /* ── SWATCHES + AUTO LEGEND ─────────────────────────── */
  .sw { display:inline-block; vertical-align:middle; margin-right:6px; }
  .sw-dot { width:10px; height:10px; border-radius:50%; box-shadow:0 0 0 1px rgba(0,0,0,0.12); }
  .sw-line { width:14px; height:0; border-top:3px solid; border-radius:2px; }
  .sw-square { width:10px; height:10px; border-radius:3px; box-shadow:0 0 0 1px rgba(0,0,0,0.12); }
  .toggle-pill .sw { margin-right:5px; }
  .legend-sec { margin-bottom:8px; }
  .legend-sec-title { font-size:11px; font-weight:700; color:var(--ink); margin:6px 0 3px; }
</style>
```

- [ ] **Step 6: เรียก render ตอน init**

Edit — ค้นหา:

```js
// ── INIT ────────────────────────────────────────────────────
initMap();
```

แทนที่ด้วย:

```js
// ── INIT ────────────────────────────────────────────────────
initMap();
renderLayerPills();
renderLegend();
```

- [ ] **Step 7: Smoke test ในเบราว์เซอร์**

```powershell
Start-Process ..\part3-dashboard\dashboard.html
```

ตรวจ: (1) pills 4 ปุ่ม (Persons/Shelters/Flood zones/Routes) มี glyph สี (2) กด `i` เปิด legend เห็นหัวข้อ+แถวตาม layer ที่เปิด (3) ปิด Persons → pill จาง, markers หาย, section Persons หายจาก legend (4) Console ไม่มี error

- [ ] **Step 8: Commit**

```powershell
git add ../part3-dashboard/dashboard.html
git commit -m "feat(dashboard): layer registry with automatic legend and symbology swatches"
```

---

### Task 8: Time Slider

**Files:**
- Modify: `part3-dashboard/dashboard.html` — HTML หลัง `.bl-cards` (~line 655), JS ใหม่, `map.on('load')` (~line 790), CSS

**Interfaces:**
- Consumes: `TIMELINE` (Task 6), `registerLayer`/`regGet` (Task 7), `renderSensors`/`drawSparkline`/`C`/`showToast` (เดิม)
- Produces (task 9, 10, 12 ใช้): `let tStep` (index ปัจจุบัน), `stepTo(t)`, `initTimeline()`, hooks ที่ stepTo เรียกถ้ามี: `updateBuildingColors(t)`, `updateHotspotOpacity(t)`

- [ ] **Step 1: เพิ่ม HTML time bar**

Edit — ค้นหา:

```html
<!-- E. RIGHT QUEUE PANEL -->
```

แทนที่ด้วย:

```html
<!-- G. TIME SLIDER -->
<div class="time-bar glass anim d4" id="time-bar" style="display:none">
  <button class="tb-btn" id="tb-play" onclick="togglePlay()">▶</button>
  <button class="tb-btn" onclick="stepTo(tStep-1)">⏮</button>
  <input type="range" id="tb-range" min="0" max="23" value="23" oninput="stepTo(+this.value)">
  <button class="tb-btn" onclick="stepTo(tStep+1)">⏭</button>
  <div class="tb-time"><span id="tb-label">—</span><span class="tb-live" id="tb-live">LIVE</span></div>
</div>

<!-- E. RIGHT QUEUE PANEL -->
```

- [ ] **Step 2: เพิ่ม CSS**

Edit — ค้นหา `</style>` แทนที่ด้วย:

```css
  /* ── TIME SLIDER ────────────────────────────────────── */
  .time-bar { position:fixed; left:50%; bottom:18px; transform:translateX(-50%);
    display:flex; align-items:center; gap:10px; padding:10px 16px; z-index:5; }
  .tb-btn { border:none; background:transparent; font-size:14px; cursor:pointer;
    color:var(--ink); padding:4px 6px; border-radius:8px; }
  .tb-btn:hover { background:rgba(40,60,90,0.08); }
  #tb-range { width:260px; accent-color:var(--accent-info); }
  .tb-time { display:flex; align-items:center; gap:8px; min-width:150px; }
  #tb-label { font-size:12px; font-weight:600; color:var(--ink); white-space:nowrap; }
  .tb-live { font-size:10px; font-weight:800; letter-spacing:0.08em; color:#fff;
    background:var(--accent-danger); border-radius:var(--pill-radius); padding:2px 8px; }
  .sensor-marker { width:14px; height:14px; border-radius:50%; background:var(--accent-info);
    border:2.5px solid #fff; box-shadow:0 2px 8px rgba(0,0,0,0.35); }
  .sos-mini { font-size:15px; filter:drop-shadow(0 2px 4px rgba(0,0,0,0.4)); }
</style>
```

- [ ] **Step 3: เพิ่ม JS ของ time slider**

Edit — วางบล็อกนี้ก่อนบรรทัด `// ── INIT ────` (comment INIT ที่ท้ายไฟล์):

```js
// ── TIME SLIDER (GeoLibre-inspired) ─────────────────────────
let tStep = 0, playTimer = null;
let sosMarkers = [];          // {el, step}
let sensorMapMarkers = [];    // {el, s}
const SEV_COLOR = { 1:'#34c98e', 2:'#f2b441', 3:'#e8546f' };

function fmtStep(iso){
  const d = new Date(iso);
  return d.toLocaleDateString('th-TH', { day:'numeric', month:'short' }) + ' ' +
         d.toLocaleTimeString('th-TH', { hour:'2-digit', minute:'2-digit' });
}
function floodFCAt(t){
  return { type:'FeatureCollection', features: TIMELINE.flood_zones
    .filter(z => z.geometry_by_step[t])
    .map(z => ({ type:'Feature',
      properties:{ color: SEV_COLOR[z.severity_by_step[t]] || '#34c98e' },
      geometry: z.geometry_by_step[t] })) };
}
function initTimeline(){
  if (!TIMELINE) return;
  document.getElementById('time-bar').style.display = 'flex';
  document.getElementById('tb-range').max = TIMELINE.steps.length - 1;
  TIMELINE.sos_events.forEach(ev => {
    const el = document.createElement('div');
    el.innerHTML = '<div class="sos-marker sos-mini">🆘</div>';
    new maplibregl.Marker({ element:el, anchor:'center' }).setLngLat([ev.lon, ev.lat]).addTo(map);
    el.style.display = 'none';
    sosMarkers.push({ el, step: ev.step });
  });
  TIMELINE.sensors.forEach(s => {
    const el = document.createElement('div');
    el.className = 'sensor-marker';
    new maplibregl.Marker({ element:el, anchor:'center' }).setLngLat([s.lon, s.lat]).addTo(map);
    sensorMapMarkers.push({ el, s });
  });
  registerLayer({ key:'sos', label:'SOS', glyph:'dot', color:'#e8546f', visible:true,
    legend:[{sw:'dot',color:'#e8546f',label:'สัญญาณ SOS'}],
    apply(show){ sosMarkers.forEach(o => o.el.style.display = (show && o.step <= tStep) ? '' : 'none'); } });
  registerLayer({ key:'sensors', label:'Sensors', glyph:'dot', color:'#4f7df9', visible:true,
    legend:[{sw:'dot',color:'#34c98e',label:'ระดับน้ำปกติ'},
            {sw:'dot',color:'#f2b441',label:'ถึงระดับเตือนภัย'},
            {sw:'dot',color:'#e8546f',label:'ถึงระดับวิกฤต'}],
    apply(show){ sensorMapMarkers.forEach(o => o.el.style.display = show ? '' : 'none'); } });
  stepTo(TIMELINE.steps.length - 1);
}
function stepTo(t){
  if (!TIMELINE) return;
  const last = TIMELINE.steps.length - 1;
  tStep = Math.min(last, Math.max(0, t));
  document.getElementById('tb-range').value = tStep;
  document.getElementById('tb-label').textContent = fmtStep(TIMELINE.steps[tStep]);
  document.getElementById('tb-live').style.display = tStep === last ? '' : 'none';
  if (map.getSource('floods')) map.getSource('floods').setData(floodFCAt(tStep));
  const sosOn = regGet('sos') && regGet('sos').visible;
  sosMarkers.forEach(o => o.el.style.display = (sosOn && o.step <= tStep) ? '' : 'none');
  sensorMapMarkers.forEach(o => {
    const lvl = o.s.levels_by_step[tStep];
    o.el.style.background = lvl >= o.s.critical_level_m ? '#e8546f'
                          : lvl >= o.s.warning_level_m ? '#f2b441' : '#34c98e';
    o.el.title = `${o.s.name} — ${lvl.toFixed(2)} m`;
  });
  renderSensorsAt(tStep);
  if (typeof updateBuildingColors === 'function') updateBuildingColors(tStep);
  if (typeof updateHotspotOpacity === 'function') updateHotspotOpacity(tStep);
}
function renderSensorsAt(t){
  const wrap = document.getElementById('sensor-rows');
  wrap.innerHTML = '';
  TIMELINE.sensors.forEach((s, i) => {
    const lvl = s.levels_by_step[t];
    const status = lvl >= s.critical_level_m ? 'danger' : lvl >= s.warning_level_m ? 'warn' : 'safe';
    const col = status === 'safe' ? C.safe : status === 'danger' ? C.danger : C.warn;
    const chipCls = status === 'safe' ? 'sc-safe' : status === 'danger' ? 'sc-danger' : 'sc-warn';
    const badge = status === 'safe' ? '✓ Normal' : status === 'danger' ? '✖ Critical' : '⚠ Warning';
    const prev = s.levels_by_step[Math.max(0, t - 1)];
    const arrow = lvl > prev ? '↑ Rising' : lvl < prev ? '↓ Falling' : '→ Stable';
    const spark = s.levels_by_step.slice(Math.max(0, t - 9), t + 1);
    const row = document.createElement('div');
    row.className = 'sensor-row';
    row.innerHTML = `
      <div class="sensor-main">
        <div class="sensor-name">${s.name}</div>
        <div class="sensor-sub">${arrow} · Warn ${s.warning_level_m.toFixed(2)}m · Crit ${s.critical_level_m.toFixed(2)}m</div>
      </div>
      <div style="text-align:right">
        <div class="sensor-level" style="color:${col}">${lvl.toFixed(2)}m</div>
      </div>
      <div class="spark" id="spark${i+1}"></div>
      <span class="status-chip-sm ${chipCls}">${badge}</span>
    `;
    wrap.appendChild(row);
    drawSparkline(`spark${i+1}`, spark, col);
  });
}
function togglePlay(){
  const btn = document.getElementById('tb-play');
  if (playTimer){ clearInterval(playTimer); playTimer = null; btn.textContent = '▶'; return; }
  if (tStep >= TIMELINE.steps.length - 1) stepTo(0);
  btn.textContent = '⏸';
  playTimer = setInterval(() => {
    if (tStep >= TIMELINE.steps.length - 1){ togglePlay(); return; }
    stepTo(tStep + 1);
  }, 800);
}
```

- [ ] **Step 4: เรียก initTimeline ใน map load**

Edit — ค้นหา:

```js
    setTimeout(() => selectUser('user_001'), 300);
```

แทนที่ด้วย:

```js
    initTimeline();
    setTimeout(() => selectUser('user_001'), 300);
```

- [ ] **Step 5: Smoke test**

เปิด dashboard ตรวจ: (1) แถบ slider โผล่ล่างกลาง อยู่ที่ตำแหน่งขวาสุด + ป้าย LIVE (2) ลาก slider ไป step 0 → น้ำหาย, SOS หาย, sensor เขียว, sparkline สั้น (3) กด ▶ → เล่นอัตโนมัติ น้ำค่อยๆ ขยาย SOS ทยอยโผล่ ถึงท้ายแล้วหยุดเอง (4) pills มี SOS/Sensors เพิ่ม (5) Console ไม่มี error

- [ ] **Step 6: Commit**

```powershell
git add ../part3-dashboard/dashboard.html
git commit -m "feat(dashboard): time slider scrubbing flood timeline, SOS, and sensors"
```

---

### Task 9: Emerging Hot Spot layer

**Files:**
- Modify: `part3-dashboard/dashboard.html` — JS ใหม่ + เรียกใน map load

**Interfaces:**
- Consumes: `HOTSPOT` (Task 6), `registerLayer` (Task 7), `tStep` (Task 8)
- Produces: `initHotspot()`, `updateHotspotOpacity(t)` (Task 8 เรียกผ่าน typeof-guard แล้ว)

- [ ] **Step 1: เพิ่ม JS**

Edit — วางบล็อกนี้ก่อนบรรทัด `// ── TIME SLIDER` (ที่เพิ่มใน Task 8):

```js
// ── EMERGING HOT SPOT LAYER (Getis-Ord Gi*) ─────────────────
const HOTSPOT_COLORS = {
  new_hot:'#ff5e4d', intensifying_hot:'#d7191c', persistent_hot:'#b10026',
  diminishing_hot:'#f29e2e', sporadic_hot:'#f8b195', oscillating_hot:'#c26bd1',
  historical_hot:'#9e9e9e',
  new_cold:'#74add1', intensifying_cold:'#2c7bb6', persistent_cold:'#08519c',
  diminishing_cold:'#a6bddb', sporadic_cold:'#c6dbef', oscillating_cold:'#8073ac',
  historical_cold:'#bdbdbd',
};
const HOTSPOT_LABELS_TH = {
  new_hot:'จุดร้อนเกิดใหม่', intensifying_hot:'จุดร้อนทวีความรุนแรง',
  persistent_hot:'จุดร้อนต่อเนื่อง', diminishing_hot:'จุดร้อนกำลังลด',
  sporadic_hot:'จุดร้อนเป็นพักๆ', oscillating_hot:'จุดร้อนแกว่งตัว', historical_hot:'จุดร้อนในอดีต',
  new_cold:'จุดเย็นเกิดใหม่', intensifying_cold:'จุดเย็นทวีตัว', persistent_cold:'จุดเย็นต่อเนื่อง',
  diminishing_cold:'จุดเย็นกำลังลด', sporadic_cold:'จุดเย็นเป็นพักๆ',
  oscillating_cold:'จุดเย็นแกว่งตัว', historical_cold:'จุดเย็นในอดีต',
};
function initHotspot(){
  if (!HOTSPOT || !HOTSPOT.features || !HOTSPOT.features.length) return;
  map.addSource('hotspot', { type:'geojson', data:HOTSPOT });
  const matchExpr = ['match', ['get','category']];
  Object.entries(HOTSPOT_COLORS).forEach(([k, v]) => matchExpr.push(k, v));
  matchExpr.push('#888888');
  map.addLayer({ id:'hotspot-fill', type:'fill', source:'hotspot',
    layout:{ visibility:'none' },
    paint:{ 'fill-color':matchExpr, 'fill-opacity':0.35,
            'fill-outline-color':'rgba(255,255,255,0.25)' } }, 'floods-fill');
  map.on('click', 'hotspot-fill', e => {
    const p = e.features[0].properties;
    new maplibregl.Popup({ offset:8 }).setLngLat(e.lngLat).setHTML(
      `<div class="user-popup"><h3>${HOTSPOT_LABELS_TH[p.category] || p.category}</h3>` +
      `<p style="font-size:12px">Gi* z-score: <b>${(+p.z_final).toFixed(2)}</b> · p ≈ ${(+p.p_final).toFixed(3)}</p>` +
      `<p style="font-size:11px;color:#5d6b7c">Emerging Hot Spot Analysis · space-time cube 24 ชม.</p></div>`
    ).addTo(map);
  });
  const present = [...new Set(HOTSPOT.features.map(f => f.properties.category))];
  registerLayer({ key:'hotspot', label:'Hot spots', glyph:'square', color:'#d7191c', visible:false,
    legend: present.map(cat => ({ sw:'square', color:HOTSPOT_COLORS[cat] || '#888',
                                  label:HOTSPOT_LABELS_TH[cat] || cat })),
    apply(show){ if (map.getLayer('hotspot-fill'))
      map.setLayoutProperty('hotspot-fill', 'visibility', show ? 'visible' : 'none'); } });
}
function updateHotspotOpacity(t){
  if (!map.getLayer('hotspot-fill')) return;
  map.setPaintProperty('hotspot-fill', 'fill-opacity',
    ['interpolate', ['linear'], ['abs', ['at', t, ['get','z_by_step']]],
      0, 0.04, 1.96, 0.18, 3.5, 0.55]);
}
```

- [ ] **Step 2: เรียกใน map load**

Edit — ค้นหา:

```js
    initTimeline();
    setTimeout(() => selectUser('user_001'), 300);
```

แทนที่ด้วย:

```js
    initTimeline();
    initHotspot();
    setTimeout(() => selectUser('user_001'), 300);
```

(สำคัญ: `initHotspot` หลัง `initTimeline` — hotspot-fill ต้องวางก่อน `floods-fill` ซึ่งมีอยู่แล้วตั้งแต่ map load)

- [ ] **Step 3: Smoke test**

ตรวจ: (1) pill "Hot spots" โผล่ (ไม่ active) (2) กดเปิด → cell สีแดง/ส้มเป็นกระจุกบริเวณ U-Tapao กับ City Center (3) legend มีแถว category ภาษาไทยเฉพาะที่มีจริง (4) คลิก cell → popup z-score (5) ลาก slider ไป step แรกๆ → cell จางลง (6) Console ไม่มี error

- [ ] **Step 4: Commit**

```powershell
git add ../part3-dashboard/dashboard.html
git commit -m "feat(dashboard): emerging hot spot layer with Thai category legend and z-score popups"
```

---

### Task 10: 3D Buildings layer

**Files:**
- Modify: `part3-dashboard/dashboard.html` — JS ใหม่ + เรียกใน map load

**Interfaces:**
- Consumes: `BUILDINGS` (Task 6), `TIMELINE` (อาจ null), `registerLayer` (Task 7)
- Produces: `initBuildings()`, `updateBuildingColors(t)` (Task 8 เรียกผ่าน typeof-guard แล้ว)

- [ ] **Step 1: เพิ่ม JS**

Edit — วางบล็อกนี้ก่อนบรรทัด `// ── EMERGING HOT SPOT LAYER` (จาก Task 9):

```js
// ── 3D BUILDINGS (GeoLibre NYC-style, colored by flood state) ──
const BLD_COLORS = { 0:'#8fa3b8', 1:'#f2b441', 2:'#e8546f' };
function buildingColorExpr(t){
  return ['match', ['at', t, ['get','s']], 1, BLD_COLORS[1], 2, BLD_COLORS[2], BLD_COLORS[0]];
}
function initBuildings(){
  if (!BUILDINGS || !BUILDINGS.features || !BUILDINGS.features.length) return;
  const lastIdx = BUILDINGS.features[0].properties.s.length - 1;
  map.addSource('buildings', { type:'geojson', data:BUILDINGS });
  map.addLayer({ id:'buildings-3d', type:'fill-extrusion', source:'buildings',
    paint:{
      'fill-extrusion-height':['get','h'],
      'fill-extrusion-base':0,
      'fill-extrusion-opacity':0.88,
      'fill-extrusion-color':buildingColorExpr(lastIdx),
    } });
  registerLayer({ key:'buildings', label:'Buildings', glyph:'square', color:'#8fa3b8', visible:true,
    legend:[{sw:'square',color:BLD_COLORS[0],label:'อาคารปลอดภัย'},
            {sw:'square',color:BLD_COLORS[1],label:'เสี่ยง — ติดขอบน้ำ (≤80m)'},
            {sw:'square',color:BLD_COLORS[2],label:'ถูกน้ำท่วมถึง'}],
    apply(show){ if (map.getLayer('buildings-3d'))
      map.setLayoutProperty('buildings-3d', 'visibility', show ? 'visible' : 'none'); } });
}
function updateBuildingColors(t){
  if (!map.getLayer('buildings-3d')) return;
  map.setPaintProperty('buildings-3d', 'fill-extrusion-color', buildingColorExpr(t));
}
```

- [ ] **Step 2: เรียกใน map load**

Edit — ค้นหา:

```js
    initTimeline();
    initHotspot();
```

แทนที่ด้วย:

```js
    initBuildings();
    initTimeline();
    initHotspot();
```

(`initBuildings` ก่อน `initTimeline` เพื่อให้ `stepTo` ครั้งแรกตอนท้าย initTimeline ตั้งสีตึกให้ตรง step ได้เลย)

- [ ] **Step 3: Smoke test**

ตรวจ: (1) เห็นตึก 3D ทั่วเมืองในมุมเอียง (pitch 64 ค่าเริ่มต้น) (2) ตึกในโซนน้ำเป็นสีแดง/เหลือง นอกโซนเทาฟ้า (3) ลาก slider จาก 0 → 23 ตึกค่อยๆ เปลี่ยนสี ไม่กระตุก (60fps โดยประมาณ — สังเกตด้วยตา ไม่หน่วงชัดเจน) (4) กด 2D → ตึกยังอยู่ (extrusion ทำงานได้แม้ terrain ปิด) (5) toggle Buildings pill ปิด/เปิดได้ (6) Console ไม่มี error

- [ ] **Step 4: Commit**

```powershell
git add ../part3-dashboard/dashboard.html
git commit -m "feat(dashboard): 3D building extrusions colored by per-step flood state"
```

---

### Task 11: Basemap toggle (ดาวเทียม ↔ โทนมืด)

**Files:**
- Modify: `part3-dashboard/dashboard.html` — style sources/layers ใน `initMap` (~line 748), ปุ่มใน `.map-chips`, JS

**Interfaces:**
- Consumes: `map`, `showToast`
- Produces (Task 12 ใช้): `let baseMode` (`'sat'`|`'dark'`), `toggleBasemap(btn?)`

- [ ] **Step 1: เพิ่ม dark source + layer ใน style**

Edit — ค้นหา:

```js
      sources: {
        sat: { type:'raster', tiles:[SAT_TILES], tileSize:256, maxzoom:19, attribution:'© Esri World Imagery' },
        dem: { type:'raster-dem', tiles:[DEM_TILES], encoding:'terrarium', tileSize:256, maxzoom:15, attribution:'AWS Terrain Tiles' },
      },
      layers: [
        { id:'sat',  type:'raster',    source:'sat' },
        { id:'hill', type:'hillshade', source:'dem', paint:{ 'hillshade-exaggeration':0.6 } },
      ],
```

แทนที่ด้วย:

```js
      sources: {
        sat: { type:'raster', tiles:[SAT_TILES], tileSize:256, maxzoom:19, attribution:'© Esri World Imagery' },
        dark: { type:'raster', tiles:[DARK_TILES], tileSize:256, maxzoom:19, attribution:'© CARTO © OpenStreetMap contributors' },
        dem: { type:'raster-dem', tiles:[DEM_TILES], encoding:'terrarium', tileSize:256, maxzoom:15, attribution:'AWS Terrain Tiles' },
      },
      layers: [
        { id:'sat',  type:'raster',    source:'sat' },
        { id:'dark', type:'raster',    source:'dark', layout:{ visibility:'none' } },
        { id:'hill', type:'hillshade', source:'dem', paint:{ 'hillshade-exaggeration':0.6 } },
      ],
```

- [ ] **Step 2: เพิ่ม const + ฟังก์ชัน toggle**

Edit — ค้นหา:

```js
const DEM_TILES = 'https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png';
```

แทนที่ด้วย:

```js
const DEM_TILES = 'https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png';
const DARK_TILES = 'https://basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png';
```

จากนั้นค้นหา:

```js
function toggleLegend(btn) {
```

แทนที่ด้วย:

```js
// ── BASEMAP TOGGLE (satellite <-> dark) ─────────────────────
let baseMode = 'sat';
function toggleBasemap(btn) {
  baseMode = baseMode === 'sat' ? 'dark' : 'sat';
  map.setLayoutProperty('sat', 'visibility', baseMode === 'sat' ? 'visible' : 'none');
  map.setLayoutProperty('dark', 'visibility', baseMode === 'dark' ? 'visible' : 'none');
  if (btn) btn.textContent = baseMode === 'sat' ? '🛰' : '🌙';
  showToast(baseMode === 'dark' ? '🌙 Dark basemap' : '🛰 Satellite basemap');
}

function toggleLegend(btn) {
```

- [ ] **Step 3: เพิ่มปุ่ม**

Edit — ค้นหา:

```html
  <button class="toggle-pill active" id="dim-toggle" onclick="toggleDimension(this)">3D</button>
```

แทนที่ด้วย:

```html
  <button class="toggle-pill active" id="dim-toggle" onclick="toggleDimension(this)">3D</button>
  <button class="toggle-pill" id="base-toggle" onclick="toggleBasemap(this)" title="สลับ basemap">🛰</button>
```

- [ ] **Step 4: Smoke test**

ตรวจ: (1) กด 🛰 → แผนที่เปลี่ยนเป็นโทนมืด ตึก 3D สี flood เด่นขึ้นแบบภาพ NYC, ปุ่มเป็น 🌙 (2) กดอีกครั้งกลับดาวเทียม (3) terrain 3D ยังทำงานทั้งสองโหมด (4) Console ไม่มี error

- [ ] **Step 5: Commit**

```powershell
git add ../part3-dashboard/dashboard.html
git commit -m "feat(dashboard): satellite/dark basemap toggle (CARTO dark matter)"
```

---

### Task 12: Shareable state links

**Files:**
- Modify: `part3-dashboard/dashboard.html` — ปุ่มใน topbar (~line 594), JS, จุดเรียกท้าย map load

**Interfaces:**
- Consumes: `tStep`/`stepTo` (Task 8), `LAYER_REGISTRY`/`toggleLayer`/`renderLayerPills` (Task 7), `baseMode`/`toggleBasemap` (Task 11), `selectedUser`/`selectUser` (เดิม)
- Produces: `buildShareURL() -> str`, `copyShareLink()`, `applyShareParams()`

- [ ] **Step 1: เพิ่มปุ่ม Share**

Edit — ค้นหา:

```html
    <button class="ghost-btn" onclick="downloadReport()">⤓ Download</button>
```

แทนที่ด้วย:

```html
    <button class="ghost-btn" onclick="copyShareLink()">🔗 Share</button>
    <button class="ghost-btn" onclick="downloadReport()">⤓ Download</button>
```

- [ ] **Step 2: เพิ่ม JS**

Edit — วางบล็อกนี้ก่อนบรรทัด `// ── INIT ────`:

```js
// ── SHAREABLE STATE LINKS (GeoLibre ?tool= style) ───────────
function buildShareURL(){
  const c = map.getCenter();
  const params = new URLSearchParams();
  if (TIMELINE) params.set('t', tStep);
  params.set('layers', LAYER_REGISTRY.filter(e => e.visible).map(e => e.key).join(','));
  params.set('base', baseMode);
  params.set('cam', [c.lng.toFixed(5), c.lat.toFixed(5), map.getZoom().toFixed(2),
                     map.getPitch().toFixed(0), map.getBearing().toFixed(0)].join(','));
  if (selectedUser) params.set('sel', selectedUser);
  return location.href.split('?')[0] + '?' + params.toString();
}
function copyShareLink(){
  const url = buildShareURL();
  const done = () => showToast('🔗 คัดลอกลิงก์สถานะปัจจุบันแล้ว');
  if (navigator.clipboard && navigator.clipboard.writeText)
    navigator.clipboard.writeText(url).then(done, () => fallbackCopy(url, done));
  else fallbackCopy(url, done);
}
function fallbackCopy(text, done){
  const ta = document.createElement('textarea');
  ta.value = text;
  document.body.appendChild(ta);
  ta.select();
  try { document.execCommand('copy'); } catch(e) {}
  ta.remove();
  done();
}
function applyShareParams(){
  const q = new URLSearchParams(location.search);
  if (!q.toString()) return false;
  if (q.get('base') === 'dark' && baseMode !== 'dark')
    toggleBasemap(document.getElementById('base-toggle'));
  if (q.get('layers') !== null){
    const want = new Set(q.get('layers').split(',').filter(Boolean));
    LAYER_REGISTRY.forEach(e => { if (e.visible !== want.has(e.key)) toggleLayer(e.key); });
    renderLayerPills();
  }
  if (TIMELINE && q.get('t') !== null){
    const t = parseInt(q.get('t'), 10);
    if (!isNaN(t)) stepTo(t);
  }
  const cam = (q.get('cam') || '').split(',').map(Number);
  if (cam.length === 5 && cam.every(v => !isNaN(v)))
    map.jumpTo({ center:[cam[0], cam[1]], zoom:cam[2], pitch:cam[3], bearing:cam[4] });
  const sel = q.get('sel');
  if (sel && USERS.some(u => u.user_id === sel)) setTimeout(() => selectUser(sel), 400);
  return true;
}
```

- [ ] **Step 3: เรียกท้าย map load + งดสลับ auto-select เมื่อมี sel param**

Edit — ค้นหา:

```js
    initBuildings();
    initTimeline();
    initHotspot();
    setTimeout(() => selectUser('user_001'), 300);
```

แทนที่ด้วย:

```js
    initBuildings();
    initTimeline();
    initHotspot();
    const restored = applyShareParams();
    if (!restored) setTimeout(() => selectUser('user_001'), 300);
```

- [ ] **Step 4: Smoke test**

ตรวจ: (1) เปิด dark basemap + hotspot layer + ลาก slider ไป step 10 + หมุนกล้อง → กด 🔗 Share → toast ขึ้น (2) วางลิงก์ในแท็บใหม่ → เห็นสถานะเดียวกันครบ (step, layers, basemap, camera) (3) เปิดแบบไม่มี query → พฤติกรรมเดิม (auto-select user_001) (4) Console ไม่มี error ทั้งสองแบบ

- [ ] **Step 5: Commit**

```powershell
git add ../part3-dashboard/dashboard.html
git commit -m "feat(dashboard): shareable deep links restoring time step, layers, basemap, camera"
```

---

### Task 13: Full pipeline re-run + README + acceptance check

**Files:**
- Modify: `part1-data-pipeline/README.md` (เพิ่มลำดับรันสคริปต์ใหม่)
- Modify: `part3-dashboard/dashboard.html` (ผลจาก embed รอบสุดท้าย)

**Interfaces:**
- Consumes: ทุกอย่างจาก Task 1–12

- [ ] **Step 1: รัน pipeline ครบวงจร + test ทั้งหมด**

```powershell
python -m pytest tests -v
python 01b_download_buildings.py
python 04_generate_timeline.py
python 05_hotspot_analysis.py
python 06_embed_dashboard.py
```

Expected: pytest ผ่านทั้งหมด (≥ 23 tests) · ทุกสคริปต์จบไม่มี error

- [ ] **Step 2: อัปเดต README ของ part1**

เพิ่ม section ต่อท้าย `part1-data-pipeline/README.md`:

```markdown
## GeoLibre-inspired dashboard data (Time Slider · Hot Spot · 3D Buildings)

รันตามลำดับหลังจาก 3 สคริปต์หลัก:

```bash
pip install requests shapely numpy pytest
python 01b_download_buildings.py   # ตึกจาก OSM Overpass (มี fallback ใน data/)
python 04_generate_timeline.py     # เหตุการณ์น้ำท่วมจำลอง 24 ชม. + สถานะตึกราย step
python 05_hotspot_analysis.py      # Emerging Hot Spot (Getis-Ord Gi*) บน space-time cube
python 06_embed_dashboard.py       # ฝังผลทั้งหมดลง part3-dashboard/dashboard.html
python -m pytest tests -v          # unit tests ของ pipeline
```

ผลลัพธ์ฝังใน `dashboard.html` ระหว่าง `/* @GEN:...:BEGIN */ ... /* @GEN:...:END */` — เปิดไฟล์เดียวใช้งานได้ ไม่ต้องมี server
```

- [ ] **Step 3: ไล่ตรวจ Acceptance Criteria จาก spec ในเบราว์เซอร์**

เปิด `part3-dashboard/dashboard.html` แล้วเช็คทั้ง 7 ข้อ:

1. ฟีเจอร์ครบ 6: auto legend, swatches, time slider, hot spot, 3D buildings, basemap+share
2. toggle ทุก layer → legend อัปเดตเอง
3. scrub slider → น้ำ/ตึก/SOS/sensor/hot spot สอดคล้องกันทุก step
4. hot spot มี ≥ 3 categories และ popup แสดง z-score
5. ตึก ≥ 1,000 หลัง scrub ไม่กระตุก
6. Copy Link → เปิดแท็บใหม่เห็นสถานะเดียวกัน
7. ทดสอบ graceful degradation: แก้ `const TIMELINE = {...}` เป็น `null` ชั่วคราวใน DevTools ไม่ได้ (เป็น const ใน source) — ใช้วิธี: สำรอง dashboard.html, รัน `git stash` เฉพาะการทดสอบไม่ได้ ให้ทดสอบด้วยการเปิดไฟล์ `git show suwat/geolibre-features~N:part3-dashboard/dashboard.html` ก่อน embed หรือง่ายสุด: ก่อนรัน 06 ให้ copy dashboard.html ไว้ ตรวจว่าเวอร์ชัน marker = null เปิดได้ปกติ (ทำแล้วใน Task 6 Step 6 — ✓ ผ่านถ้าครั้งนั้นไม่มี error)

ข้อไหน fail → กลับไปแก้ task ที่เกี่ยวข้องก่อน commit ปิดงาน

- [ ] **Step 4: Commit ปิดงาน**

```powershell
git add ../part3-dashboard/dashboard.html README.md
git commit -m "docs(pipeline): document GeoLibre-feature data pipeline run order + final embed"
```

---

## Self-Review Notes (ทำแล้วตอนเขียน plan)

- **Spec coverage:** §4→Task 2-3 · §5→Task 4-5 · §6→Task 1, 10 · §7.1-7.2→Task 7 · §7.3→Task 8 · §7.4→Task 9 · §7.5→Task 11 · §7.6→Task 12 · §8 (error handling)→กระจายใน Task 1 (fallback), 6 (marker/validate/bak), 7-10 (null guards) · §9→tests ใน Task 1,2,4,6 + smoke ทุก dashboard task · §10→Task 13
- **Type consistency:** `TIMELINE.sensors[].levels_by_step` (Task 3 ผลิต = Task 8 ใช้) · `BUILDINGS.features[].properties.{h,s}` (Task 3 = Task 10) · `HOTSPOT.features[].properties.{category,z_by_step,z_final,p_final}` (Task 5 = Task 9) · hooks `updateBuildingColors`/`updateHotspotOpacity` เรียกด้วย typeof-guard ตรงชื่อกันทุก task
- **จุดเสี่ยงที่รู้ตัว:** จำนวนตึกจริงจาก Overpass ไม่รู้ล่วงหน้า (คุมด้วย MIN_AREA + MAX_BUILDINGS) · ขนาด dashboard.html หลัง embed อาจถึง ~3–6 MB (ยอมรับได้สำหรับไฟล์ local demo — ถ้าเกิน 10 MB ให้ลด MAX_BUILDINGS เหลือ 6000 แล้วรัน 04→06 ใหม่)
