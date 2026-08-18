"""
WE SAVE — Step 8: สร้างคำอธิบาย fuzzy ราย segment สำหรับเส้นทาง demo 5 คน
Input : output/road_scores.json (คะแนนจริงจาก 02), data/hatyai_roads.json, data/gisdra_flood_zones.json
Output: output/route_explanations.json
"""
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))

LIMITS = {
    'wheelchair_manual':   {'max_slope_pct': 5,  'max_water_cm': 15, 'min_width_m': 0.9},
    'wheelchair_electric': {'max_slope_pct': 5,  'max_water_cm': 10, 'min_width_m': 0.9},
    'cane':                {'max_slope_pct': 8,  'max_water_cm': 20, 'min_width_m': 0.7},
    'bedridden':           {'max_slope_pct': 3,  'max_water_cm': 5,  'min_width_m': 1.2},
    'walking':             {'max_slope_pct': 12, 'max_water_cm': 30, 'min_width_m': 0.5},
}
# ถนนของเส้นทาง demo (ตรงกับ ROUTES ใน dashboard)
ROUTE_STREETS = {
    'user_001': ['Chaiyong Road', 'Soi 5'],
    'user_002': ['Niphat Uthit 1'],
    'user_003': ['Niphat Uthit 2', 'Soi 8'],
    'user_004': ['Saneha Nukhun', 'Rat Uthit'],
    'user_005': ['Chaiyong Road', 'Soi 3'],
}


def load(rel):
    with open(os.path.join(BASE, rel), encoding='utf-8') as f:
        return json.load(f)


def street_matches(street, road_name):
    """exact or prefix-with-boundary: 'Soi 5' matches 'Soi 5'/'Soi 5 Road' but never 'Soi 53'"""
    return re.match(re.escape(street.lower()) + r'($|[^0-9a-z])', road_name.lower().strip()) is not None or \
           street.lower() == road_name.lower().strip()


def water_cm_for(lat, lon, zones):
    for z in zones:
        b = z['bounds']
        if b['south'] <= lat <= b['north'] and b['west'] <= lon <= b['east']:
            return z['current_water_depth_cm']
    return 0


def _check(v, limit, kind):
    """คืน (ok, en, th) ต่อปัจจัย"""
    if kind == 'slope':
        ok = v <= limit
        return ok, (f"slope {v}% OK" if ok else f"slope {v}% exceeds {limit}% limit"), \
                   (f"ชัน {v}% ผ่าน" if ok else f"ชัน {v}% เกินลิมิต {limit}%")
    if kind == 'water':
        ok = v <= limit
        return ok, (f"water {v}cm OK" if ok else f"water {v}cm exceeds {limit}cm limit"), \
                   (f"น้ำ {v}ซม. ผ่าน" if ok else f"น้ำ {v}ซม. เกินลิมิต {limit}ซม.")
    ok = v >= limit
    return ok, (f"width {v}m OK" if ok else f"width {v}m below {limit}m minimum"), \
               (f"กว้าง {v}ม. ผ่าน" if ok else f"กว้าง {v}ม. แคบกว่าขั้นต่ำ {limit}ม.")


def build_reason(seg, limits):
    parts = [
        _check(seg['slope_pct'], limits['max_slope_pct'], 'slope'),
        _check(seg['water_cm'], limits['max_water_cm'], 'water'),
        _check(seg['width_m'], limits['min_width_m'], 'width'),
    ]
    en = ' · '.join(p[1] for p in parts)
    th = ' · '.join(p[2] for p in parts)
    return en, th


def build_explanations(scores, roads, zones):
    roads_by_id = {r['id']: r for r in roads}
    out = {}
    for uid, streets in ROUTE_STREETS.items():
        u = scores[uid]
        limits = LIMITS[u['user']['mobility_type']]
        segs_all = u['scores']
        # NOTE: s['safety_score'] (raw, from 02_fuzzy_routing.py) is on a 0-100 scale;
        # every fuzzy_score exposed below is normalized to 0-1 to match final_score/area_avg_score.
        area_avg = round(sum(s['safety_score'] for s in segs_all) / max(1, len(segs_all)) / 100.0, 2)

        segments, used_ids = [], set()
        for street in streets:
            cands = [s for s in segs_all
                     if street_matches(street, s['road_name']) and s['road_id'] not in used_ids]
            matched = bool(cands)
            if not cands:                       # ไม่เจอชื่อ → ใช้ segment คะแนนกลางๆ เป็นตัวแทน
                cands = sorted(segs_all, key=lambda s: -s['safety_score'])[:1]
            best = max(cands, key=lambda s: s['safety_score'])
            used_ids.add(best['road_id'])
            road = roads_by_id.get(best['road_id'], {})
            seg = {
                # never pair the demo street's label with another road's data — show the real
                # road name whenever we fell back to a non-matching segment
                'name': street if matched else best['road_name'],
                'slope_pct': road.get('slope_pct', 0.0),
                'width_m': road.get('sidewalk_width_m', 1.0),
                'water_cm': water_cm_for(road.get('mid_lat', 0), road.get('mid_lon', 0), zones),
                'fuzzy_score': round(best['safety_score'] / 100.0, 2),
                'matched': matched,
            }
            seg['reason_en'], seg['reason_th'] = build_reason(seg, limits)
            segments.append(seg)

        # rejected: segment คะแนนต่ำสุดที่ไม่อยู่ในเส้นทาง พร้อมเหตุผลที่ละเมิดลิมิตชัดที่สุด
        rejected_pool = [s for s in segs_all if s['road_id'] not in used_ids
                         and s['label'] == 'DANGEROUS']
        # dedupe by road_name so the same street never appears twice — keep the lowest-score
        # (most dangerous) segment per name
        lowest_by_name = {}
        for s in rejected_pool:
            name = s['road_name']
            if name not in lowest_by_name or s['safety_score'] < lowest_by_name[name]['safety_score']:
                lowest_by_name[name] = s
        rejected_pool = list(lowest_by_name.values())
        rejected = []
        for s in sorted(rejected_pool, key=lambda s: s['safety_score'])[:2]:
            road = roads_by_id.get(s['road_id'], {})
            water = water_cm_for(road.get('mid_lat', 0), road.get('mid_lon', 0), zones)
            norm_score = round(s['safety_score'] / 100.0, 2)
            if water > limits['max_water_cm']:
                ren = f"Avoided: water {water}cm exceeds {limits['max_water_cm']}cm limit"
                rth = f"เลี่ยง: น้ำ {water}ซม. เกินลิมิต {limits['max_water_cm']}ซม."
            elif road.get('slope_pct', 0) > limits['max_slope_pct']:
                ren = f"Avoided: slope {road['slope_pct']}% exceeds {limits['max_slope_pct']}% limit"
                rth = f"เลี่ยง: ชัน {road['slope_pct']}% เกินลิมิต {limits['max_slope_pct']}%"
            else:
                ren = f"Avoided: fuzzy safety score {norm_score} — flood risk {road.get('flood_risk', 'high')}"
                rth = f"เลี่ยง: คะแนนความปลอดภัย {norm_score} — เสี่ยงน้ำท่วม{'' if road.get('flood_risk') != 'high' else 'สูง'}"
            rejected.append({'name': s['road_name'], 'fuzzy_score': norm_score,
                             'reason_en': ren, 'reason_th': rth})

        out[uid] = {
            'mobility': u['user']['mobility_type'],
            'limits': limits,
            'final_score': round(sum(s['fuzzy_score'] for s in segments) / len(segments), 2),
            'area_avg_score': area_avg,
            'segments': segments,
            'rejected': rejected,
        }
    return out


def main(write=True):
    try:
        scores = load('output/road_scores.json')
    except FileNotFoundError:
        raise SystemExit("output/road_scores.json missing — run: python 02_fuzzy_routing.py")
    if not scores:
        raise SystemExit("output/road_scores.json missing — run: python 02_fuzzy_routing.py")
    roads = load('data/hatyai_roads.json')
    zones = load('data/gisdra_flood_zones.json')
    data = build_explanations(scores, roads, zones)
    if write:
        p = os.path.join(BASE, 'output', 'route_explanations.json')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        print(f"Step 8 complete: explanations for {len(data)} users -> {p}")
        for uid, u in data.items():
            print(f"  {uid}: {len(u['segments'])} segs (route {u['final_score']} vs area {u['area_avg_score']}), "
                  f"{len(u['rejected'])} rejected")
    return data


if __name__ == '__main__':
    main()
