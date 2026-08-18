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
QUERY = f"[out:json][timeout:120];way[\"building\"]({SOUTH},{WEST},{NORTH},{EAST});out body geom;"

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
            return float(levels) * 3.2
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
            headers = {'Accept': 'application/json', 'User-Agent': 'WE-SAVE-AI-ASEAN/1.0'}
            r = requests.post(url, data={'data': QUERY}, headers=headers, timeout=180)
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
