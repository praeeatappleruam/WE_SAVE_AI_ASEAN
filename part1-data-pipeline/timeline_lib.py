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
    (7.0070, 100.4755, 14, 14, 22, 0.0030, 'uniform'), # City Center — ยังแรงอยู่ช่วงท้าย
    (6.9850, 100.4450, 10, 20, 23, 0.0030, 'late'),   # Southern Lowlands (SW edge, clear of zone flood polygon) — โผล่ปลายสุด (new)
]
SOS_SCATTER = (12, 3, 22, 6.985, 100.45, 7.03, 100.50)  # (count, lo, hi, s, w, n, e)

ZONE_BASE_EFF = {'gisdra_zone_001': 0.45}   # chronic river flooding — keeps sev>=2 all day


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


def zone_eff(zone_id, risk, step):
    return max(phase_factor(step) * zone_multiplier(risk), ZONE_BASE_EFF.get(zone_id, 0.0))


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
