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
