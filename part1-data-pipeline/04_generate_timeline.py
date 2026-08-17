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
