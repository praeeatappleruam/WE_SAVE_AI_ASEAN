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
    x = [float(v) for v in series]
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
        if opp.any():
            return 'oscillating'
        if flags[:-1].sum() == 0:
            return 'new'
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
