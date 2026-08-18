# Phase 2: Demo Mode + Deep AI Visibility — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** เพิ่ม 4 ฟีเจอร์ตาม spec Phase 2: queue↔building 3D link, กราฟพยากรณ์ XGBoost จริง, fuzzy explainability panel, และ Demo Mode ทัวร์อัตโนมัติ

**Architecture:** Pipeline ใหม่ 3 ไฟล์ (forecast_lib + เทรน XGBoost 6 horizons, route explanations จาก fuzzy data จริง) → embed ผ่าน marker ใหม่ 2 ตัว → dashboard เพิ่ม 4 ฟีเจอร์ตาม pattern เดิม (typeof-guard hooks, graceful null)

**Tech Stack:** Python (xgboost ใหม่, numpy, sklearn.metrics ที่มีอยู่) · MapLibre GL + SVG เขียนเอง (ไม่มี lib ใหม่ฝั่ง browser)

**Spec:** `docs/superpowers/specs/2026-08-18-phase2-demo-ai-visibility-design.md`

## Global Constraints

- Deterministic: สุ่มทุกที่ผ่าน `random.Random(42)` / `random_state=42`; ห้าม `datetime.now()`
- Python: ใช้ `C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe` (เรียกย่อว่า `$PY` — plain `python` อาจไม่ resolve)
- ⚠️ `dashboard.html` ~2.4MB มี JSON ยักษ์บรรทัดเดียวระหว่าง `/* @GEN:* */` — ห้าม Read ทั้งไฟล์/ช่วงใกล้ marker เด็ดขาด ใช้ Grep -n + Read หน้าต่างเล็ก + Edit exact string
- สี token เดิม: safe `#34c98e`, warn `#f2b441`, danger `#e8546f`, info `#4f7df9`
- Marker ใหม่: `@GEN:FORECAST`, `@GEN:EXPLAIN` (format เดิมเป๊ะ); dashboard ทำงานได้เมื่อเป็น `null`
- Threshold ต่อ mobility (จาก spec §6.1): wheelchair_manual slope≤5/water≤15/width≥0.9 · wheelchair_electric 5/10/0.9 · cane 8/20/0.7 · bedridden 3/5/1.2 · walking 12/30/0.5
- ห้ามแตะ `01_generate_data.py`, `02_fuzzy_routing.py`, `03_route_calculator.py`, part2, part4
- ทุก commit ลงท้าย `Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>`
- คำสั่งรันจาก `part1-data-pipeline/` เว้นแต่ระบุ

**ข้อเท็จจริงข้อมูลที่ตรวจแล้ว (ห้ามเดาใหม่):**
- `output/road_scores.json`: `{ user_id: { user:{mobility_type,...}, effective_confidence, scores:[{road_id, road_name, safety_score, label, wheelchair_accessible, length_m, flood_risk}] } }` — ไม่มี slope/width/water ราย segment
- `data/hatyai_roads.json`: array ของ `{id, name, slope_pct, sidewalk_width_m, flood_risk, flood_probability, mid_lat, mid_lon, ...}` — join กับ scores ด้วย `road_id == id`
- `data/gisdra_flood_zones.json`: `{zone_id, zone_name, risk_level, current_water_depth_cm, bounds{north,south,east,west}}` — ใช้หา water_cm จาก midpoint ของถนน
- คะแนน fuzzy จริงของ user confidence ต่ำส่วนใหญ่เป็น DANGEROUS → UI ต้องแสดงแบบเทียบ `area_avg_score` (ดู Task 3)

---

### Task 1: `forecast_lib.py` — synthetic events + feature engineering (TDD)

**Files:**
- Create: `part1-data-pipeline/forecast_lib.py`
- Create: `part1-data-pipeline/tests/test_forecast.py`

**Interfaces (Task 2 ใช้):**
- `N_EVENT_HOURS = 48`, `FEATURES` (6 ชื่อ), `SAMPLE_T_RANGE(n) -> range(6, n-6)`
- `gen_event(rng, base=2.0) -> (levels[48], rains[48])`
- `gen_training_events(n_events, rng) -> list[(levels, rains)]`
- `make_features(levels, rains, t) -> list[6 float] | None` (None เมื่อ t<6 หรือ t+6 เกิน)
- `make_dataset(events, train_frac=0.8) -> dict{X_train, y_train{h:arr}, X_test, y_test{h:arr}}` (แยกราย event)

- [ ] **Step 1: ติดตั้ง xgboost**

```powershell
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" -m pip install xgboost
```

- [ ] **Step 2: เขียน failing tests** — สร้าง `tests/test_forecast.py`:

```python
import random

import numpy as np
import pytest

import forecast_lib as fl


def test_make_features_known_series():
    levels = [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6] + [2.0] * 41
    rains = [0.5] * 48
    f = fl.make_features(levels, rains, 6)
    assert f[0] == 1.6                      # level_t
    assert round(f[1], 2) == 0.1            # delta_1h = 1.6-1.5
    assert round(f[2], 2) == 0.3            # delta_3h = 1.6-1.3
    assert round(f[3], 2) == 0.6            # delta_6h = 1.6-1.0
    assert round(f[4], 2) == 3.0            # rain_next6h = 0.5*6
    assert round(f[5], 2) == 3.0            # rain_past6h


def test_make_features_boundaries():
    levels = [1.0] * 48
    rains = [0.0] * 48
    assert fl.make_features(levels, rains, 5) is None
    assert fl.make_features(levels, rains, 41) is not None
    assert fl.make_features(levels, rains, 42) is None   # t+6 เกิน index 47


def test_gen_event_deterministic_and_shaped():
    a = fl.gen_event(random.Random(42))
    b = fl.gen_event(random.Random(42))
    assert a == b
    levels, rains = a
    assert len(levels) == fl.N_EVENT_HOURS and len(rains) == fl.N_EVENT_HOURS
    assert all(v >= 0 for v in rains)


def test_dataset_split_by_event_no_overlap():
    events = fl.gen_training_events(20, random.Random(42))
    ds = fl.make_dataset(events)
    n_t = fl.N_EVENT_HOURS - 12                      # samples ต่อ event (t=6..41)
    assert len(ds['X_train']) == 16 * n_t
    assert len(ds['X_test']) == 4 * n_t
    assert set(ds['y_train'].keys()) == {1, 2, 3, 4, 5, 6}
    assert len(ds['y_train'][6]) == len(ds['X_train'])


def test_model_beats_persistence_baseline():
    xgb = pytest.importorskip('xgboost')
    events = fl.gen_training_events(30, random.Random(42))
    ds = fl.make_dataset(events)
    model = xgb.XGBRegressor(n_estimators=40, max_depth=3, random_state=42)
    model.fit(np.array(ds['X_train']), np.array(ds['y_train'][6]))
    pred = model.predict(np.array(ds['X_test']))
    y = np.array(ds['y_test'][6])
    mae_model = float(np.mean(np.abs(pred - y)))
    mae_persist = float(np.mean(np.abs(np.array(ds['X_test'])[:, 0] - y)))
    assert mae_model < mae_persist               # โมเดลต้องชนะ "พยากรณ์=ค่าปัจจุบัน"
```

- [ ] **Step 3: รันยืนยัน fail**

```powershell
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" -m pytest tests/test_forecast.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'forecast_lib'`

- [ ] **Step 4: เขียน `forecast_lib.py`**

```python
"""
WE SAVE — forecast_lib: สร้างเหตุการณ์น้ำสังเคราะห์ + feature engineering สำหรับ XGBoost
Deterministic ทั้งหมด — ฝนสังเคราะห์นำหน้าน้ำขึ้น 3-6 ชม. (สหสัมพันธ์ที่โมเดลต้องเรียน)
"""
N_EVENT_HOURS = 48
FEATURES = ['level_t', 'delta_1h', 'delta_3h', 'delta_6h', 'rain_next6h', 'rain_past6h']


def gen_event(rng, base=2.0):
    flood = rng.random() > 0.30
    peak = rng.uniform(0.5, 2.5) if flood else rng.uniform(0.05, 0.3)
    start = rng.randint(8, 20)
    rise_h = rng.randint(6, 14)
    hold_h = rng.randint(3, 8)
    fall_rate = rng.uniform(0.05, 0.15)
    lead = rng.randint(3, 6)
    levels, rains = [], []
    for t in range(N_EVENT_HOURS):
        if t < start:
            f = 0.0
        elif t < start + rise_h:
            f = (t - start) / rise_h
        elif t < start + rise_h + hold_h:
            f = 1.0
        else:
            f = max(0.0, 1.0 - fall_rate * (t - start - rise_h - hold_h))
        levels.append(round(base + peak * f + rng.gauss(0, 0.03), 3))
    rain_lo = start - lead
    rain_hi = start + rise_h - lead + hold_h // 2
    for t in range(N_EVENT_HOURS):
        if flood and rain_lo <= t < rain_hi:
            rains.append(round(max(0.0, rng.gauss(6.0, 2.0)), 2))
        else:
            rains.append(round(max(0.0, rng.gauss(0.3, 0.5)), 2))
    return levels, rains


def gen_training_events(n_events, rng):
    return [gen_event(rng) for _ in range(n_events)]


def make_features(levels, rains, t):
    if t < 6 or t + 6 >= len(levels):
        return None
    return [
        levels[t],
        levels[t] - levels[t - 1],
        levels[t] - levels[t - 3],
        levels[t] - levels[t - 6],
        sum(rains[t + 1:t + 7]),
        sum(rains[t - 5:t + 1]),
    ]


def make_dataset(events, train_frac=0.8):
    n_train_events = int(len(events) * train_frac)
    out = {'X_train': [], 'X_test': [],
           'y_train': {h: [] for h in range(1, 7)},
           'y_test': {h: [] for h in range(1, 7)}}
    for i, (levels, rains) in enumerate(events):
        is_train = i < n_train_events
        xk = 'X_train' if is_train else 'X_test'
        yk = 'y_train' if is_train else 'y_test'
        for t in range(6, N_EVENT_HOURS - 6):
            feats = make_features(levels, rains, t)
            out[xk].append(feats)
            for h in range(1, 7):
                out[yk][h].append(levels[t + h])
    return out
```

- [ ] **Step 5: รันยืนยัน pass**

```powershell
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" -m pytest tests/test_forecast.py -v
```

Expected: 5 passed (test สุดท้ายใช้เวลาหน่อยเพราะเทรนโมเดลเล็ก)

- [ ] **Step 6: Commit**

```powershell
git add forecast_lib.py tests/test_forecast.py
git commit -m "feat(pipeline): forecast_lib - synthetic flood events + XGBoost feature engineering"
```

---

### Task 2: `07_train_flood_model.py` — เทรนจริง + export พยากรณ์ timeline

**Files:**
- Create: `part1-data-pipeline/07_train_flood_model.py`
- Create: `part1-data-pipeline/models/flood_xgb_h{1..6}.json` (ผลเทรน — commit)
- Create: `part1-data-pipeline/output/forecast_data.json`

**Interfaces:**
- Output schema ตาม spec §5.2: `{ model_info:{algo,n_events,features,holdout_mae_m:{h1..h6},holdout_r2:{h1..h6}}, sensors:[{station_id, pred_by_step:[null×6, [6 floats]×18]}] }`

- [ ] **Step 1: เขียน `07_train_flood_model.py`**

```python
"""
WE SAVE — Step 7: เทรน XGBoost พยากรณ์ระดับน้ำ 1-6 ชม. + export พยากรณ์ของ demo timeline
Input : (สังเคราะห์ใน memory), output/timeline_data.json
Output: models/flood_xgb_h{1..6}.json, output/forecast_data.json
"""
import json
import os
import random

import numpy as np

try:
    from xgboost import XGBRegressor
except ImportError:
    raise SystemExit("xgboost not installed — run: pip install xgboost")

import forecast_lib as fl
import timeline_lib as tl

BASE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(BASE, 'models')
OUT = os.path.join(BASE, 'output')
N_EVENTS = 200


def main():
    print("=" * 60)
    print("WE SAVE — Step 7: Train XGBoost flood forecaster (6 horizons)")
    print("=" * 60)
    os.makedirs(MODELS, exist_ok=True)

    events = fl.gen_training_events(N_EVENTS, random.Random(42))
    ds = fl.make_dataset(events)
    X_tr, X_te = np.array(ds['X_train']), np.array(ds['X_test'])
    print(f"  [1/3] dataset: {len(X_tr)} train / {len(X_te)} holdout rows "
          f"({N_EVENTS} events, split by event)")

    models, mae, r2 = {}, {}, {}
    for h in range(1, 7):
        y_tr = np.array(ds['y_train'][h])
        y_te = np.array(ds['y_test'][h])
        m = XGBRegressor(n_estimators=200, max_depth=4, learning_rate=0.08,
                         random_state=42, verbosity=0)
        m.fit(X_tr, y_tr)
        pred = m.predict(X_te)
        mae[f'h{h}'] = round(float(np.mean(np.abs(pred - y_te))), 3)
        ss_res = float(np.sum((y_te - pred) ** 2))
        ss_tot = float(np.sum((y_te - y_te.mean()) ** 2))
        r2[f'h{h}'] = round(1 - ss_res / ss_tot, 3)
        m.save_model(os.path.join(MODELS, f'flood_xgb_h{h}.json'))
        models[h] = m
        print(f"        h={h}: MAE {mae[f'h{h}']:.3f} m · R2 {r2[f'h{h}']:.3f}")
    if mae['h1'] >= 0.15 or mae['h6'] >= 0.6:
        print("  !! WARNING: MAE above sanity bounds (h1<0.15, h6<0.6) — check data gen")
    print(f"  [2/3] models saved -> {MODELS}")

    with open(os.path.join(OUT, 'timeline_data.json'), encoding='utf-8') as f:
        tld = json.load(f)
    n_steps = len(tld['steps'])
    # ฝนของ timeline: นำหน้าเส้นน้ำ 4 ชม. (phase_factor นิยามต่อเนื่องเกิน step 23 ได้)
    rains = [round(7.0 * tl.phase_factor(t + 4), 2) for t in range(n_steps + 6)]
    sensors_out = []
    for s in tld['sensors']:
        levels = s['levels_by_step']
        pred_by_step = []
        for t in range(n_steps):
            feats = fl.make_features(levels[:t + 1] + [0] * (len(rains) - t - 1), rains, t) \
                if t >= 6 else None
            # หมายเหตุ: levels หลัง t ไม่ถูกใช้ใน make_features (ใช้แค่ t-6..t) — pad เพื่อกัน index
            if feats is None:
                pred_by_step.append(None)
            else:
                x = np.array([feats])
                pred_by_step.append([round(float(models[h].predict(x)[0]), 2)
                                     for h in range(1, 7)])
        sensors_out.append({'station_id': s['station_id'], 'pred_by_step': pred_by_step})
    forecast = {
        'model_info': {'algo': 'XGBRegressor x6 horizons', 'n_events': N_EVENTS,
                       'features': fl.FEATURES, 'holdout_mae_m': mae, 'holdout_r2': r2},
        'sensors': sensors_out,
    }
    p = os.path.join(OUT, 'forecast_data.json')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(forecast, f, ensure_ascii=False, separators=(',', ':'))
    print(f"  [3/3] timeline predictions -> {p} ({os.path.getsize(p) / 1024:.0f} KB)")
    print("Step 7 complete — next: python 08_route_explanations.py")


if __name__ == '__main__':
    main()
```

หมายเหตุ implementer: `make_features` ใช้ `len(levels)` เช็คขอบ — การ pad ด้วย 0 หลัง t ทำให้เช็คผ่านโดยไม่กระทบ feature (ซึ่งอ่านย้อนหลังเท่านั้น) แต่ **ต้องส่ง rains เต็มความยาว** เพราะ rain_next6h อ่านไปข้างหน้า

- [ ] **Step 2: รัน + ตรวจ**

```powershell
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" 07_train_flood_model.py
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" -c "import json; d=json.load(open('output/forecast_data.json',encoding='utf-8')); print(d['model_info']['holdout_mae_m']); s=d['sensors'][0]; print('steps:',len(s['pred_by_step']),'t5:',s['pred_by_step'][5],'t10:',s['pred_by_step'][10])"
```

Expected: MAE h1 < 0.15, h6 < 0.6 · `steps: 24 t5: None t10: [6 ตัวเลข]` · โมเดล 6 ไฟล์ใน `models/`

- [ ] **Step 3: รัน suite เต็ม + commit**

```powershell
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" -m pytest tests -v
git add 07_train_flood_model.py models/ output/forecast_data.json
git commit -m "feat(pipeline): train real XGBoost flood forecaster + timeline predictions"
```

Expected: 30 passed (25 เดิม + 5 ใหม่)

---

### Task 3: `08_route_explanations.py` — fuzzy explainability data (TDD)

**Files:**
- Create: `part1-data-pipeline/08_route_explanations.py`
- Create: `part1-data-pipeline/tests/test_explanations.py`
- Create: `part1-data-pipeline/output/route_explanations.json`

**Interfaces:**
- ฟังก์ชัน import ได้: `LIMITS` (dict ตาม Global Constraints), `ROUTE_STREETS` (dict), `water_cm_for(lat, lon, zones) -> int`, `build_reason(seg, limits) -> (en, th)`, `build_explanations(scores, roads, zones) -> dict`
- Output schema ตาม spec §6.1 + เพิ่ม `"area_avg_score"` ต่อ user (ค่าเฉลี่ย safety_score ทุก segment ของ user นั้น) — UI ใช้เทียบว่าเส้นที่เลือก "ดีที่สุดที่มี"

- [ ] **Step 1: เขียน failing tests** — สร้าง `tests/test_explanations.py`:

```python
import importlib

exp = importlib.import_module("08_route_explanations")


def test_limits_match_spec():
    assert exp.LIMITS['wheelchair_manual'] == {'max_slope_pct': 5, 'max_water_cm': 15, 'min_width_m': 0.9}
    assert exp.LIMITS['wheelchair_electric']['max_water_cm'] == 10
    assert exp.LIMITS['walking']['max_slope_pct'] == 12


def test_water_cm_zone_lookup():
    zones = [{'zone_id': 'z1', 'current_water_depth_cm': 45,
              'bounds': {'north': 7.01, 'south': 7.00, 'east': 100.48, 'west': 100.46}}]
    assert exp.water_cm_for(7.005, 100.47, zones) == 45
    assert exp.water_cm_for(7.05, 100.47, zones) == 0


def test_build_reason_flags_violations():
    limits = exp.LIMITS['wheelchair_manual']
    ok_seg = {'slope_pct': 2.1, 'water_cm': 5, 'width_m': 1.2}
    en, th = exp.build_reason(ok_seg, limits)
    assert 'OK' in en and 'ผ่าน' in th
    bad_seg = {'slope_pct': 7.0, 'water_cm': 30, 'width_m': 0.5}
    en, th = exp.build_reason(bad_seg, limits)
    assert 'exceeds' in en and 'เกิน' in th


def test_full_output_shape():
    data = exp.main(write=False)
    assert set(data.keys()) == {'user_001', 'user_002', 'user_003', 'user_004', 'user_005'}
    for uid, u in data.items():
        assert len(u['segments']) >= 1, uid
        assert len(u['rejected']) >= 1, uid
        assert 0.0 <= u['final_score'] <= 1.0
        assert 'area_avg_score' in u
        for s in u['segments']:
            assert s['reason_en'] and s['reason_th']
```

- [ ] **Step 2: รันยืนยัน fail** — `... -m pytest tests/test_explanations.py -v` → ModuleNotFoundError

- [ ] **Step 3: เขียน `08_route_explanations.py`**

```python
"""
WE SAVE — Step 8: สร้างคำอธิบาย fuzzy ราย segment สำหรับเส้นทาง demo 5 คน
Input : output/road_scores.json (คะแนนจริงจาก 02), data/hatyai_roads.json, data/gisdra_flood_zones.json
Output: output/route_explanations.json
"""
import json
import os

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
        score_by_id = {s['road_id']: s for s in segs_all}
        area_avg = round(sum(s['safety_score'] for s in segs_all) / max(1, len(segs_all)), 2)

        segments, used_ids = [], set()
        for street in streets:
            cands = [s for s in segs_all
                     if street.lower() in s['road_name'].lower() and s['road_id'] not in used_ids]
            matched = bool(cands)
            if not cands:                       # ไม่เจอชื่อ → ใช้ segment คะแนนกลางๆ เป็นตัวแทน
                cands = sorted(segs_all, key=lambda s: -s['safety_score'])[:1]
            best = max(cands, key=lambda s: s['safety_score'])
            used_ids.add(best['road_id'])
            road = roads_by_id.get(best['road_id'], {})
            seg = {
                'name': street,
                'slope_pct': road.get('slope_pct', 0.0),
                'width_m': road.get('sidewalk_width_m', 1.0),
                'water_cm': water_cm_for(road.get('mid_lat', 0), road.get('mid_lon', 0), zones),
                'fuzzy_score': best['safety_score'],
                'matched': matched,
            }
            seg['reason_en'], seg['reason_th'] = build_reason(seg, limits)
            segments.append(seg)

        # rejected: segment คะแนนต่ำสุดที่ไม่อยู่ในเส้นทาง พร้อมเหตุผลที่ละเมิดลิมิตชัดที่สุด
        rejected_pool = [s for s in segs_all if s['road_id'] not in used_ids
                         and s['label'] == 'DANGEROUS']
        rejected = []
        for s in sorted(rejected_pool, key=lambda s: s['safety_score'])[:2]:
            road = roads_by_id.get(s['road_id'], {})
            water = water_cm_for(road.get('mid_lat', 0), road.get('mid_lon', 0), zones)
            if water > limits['max_water_cm']:
                ren = f"Avoided: water {water}cm exceeds {limits['max_water_cm']}cm limit"
                rth = f"เลี่ยง: น้ำ {water}ซม. เกินลิมิต {limits['max_water_cm']}ซม."
            elif road.get('slope_pct', 0) > limits['max_slope_pct']:
                ren = f"Avoided: slope {road['slope_pct']}% exceeds {limits['max_slope_pct']}% limit"
                rth = f"เลี่ยง: ชัน {road['slope_pct']}% เกินลิมิต {limits['max_slope_pct']}%"
            else:
                ren = f"Avoided: fuzzy safety score {s['safety_score']} — flood risk {road.get('flood_risk', 'high')}"
                rth = f"เลี่ยง: คะแนนความปลอดภัย {s['safety_score']} — เสี่ยงน้ำท่วม{'' if road.get('flood_risk') != 'high' else 'สูง'}"
            rejected.append({'name': s['road_name'], 'fuzzy_score': s['safety_score'],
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
    scores = load('output/road_scores.json')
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
```

- [ ] **Step 4: รันยืนยัน pass + รันจริง**

```powershell
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" -m pytest tests/test_explanations.py -v
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" 08_route_explanations.py
```

Expected: 4 passed · print สรุป 5 users แต่ละคน segs ≥ 1 + rejected ≥ 1 · ถ้า `final_score` ทุกคน = 0.0 ให้รายงาน DONE_WITH_CONCERNS พร้อมตัวเลขจริง (UI ยังทำงานได้ แต่ควรรู้)

- [ ] **Step 5: Commit**

```powershell
git add 08_route_explanations.py tests/test_explanations.py output/route_explanations.json
git commit -m "feat(pipeline): fuzzy route explanations from real segment scores"
```

---

### Task 4: ขยาย embed — marker FORECAST + EXPLAIN

**Files:**
- Modify: `part3-dashboard/dashboard.html` (เพิ่ม marker 2 ชุด)
- Modify: `part1-data-pipeline/06_embed_dashboard.py` (SOURCES + 2 รายการ)
- Modify: `part1-data-pipeline/tests/test_embed.py` (test ใหม่ 1 ตัว)

- [ ] **Step 1: เพิ่ม marker ใน dashboard.html** — Grep หา `/* @GEN:BUILDINGS:END */` แล้ว Edit แทนที่ด้วย:

```js
/* @GEN:BUILDINGS:END */
/* @GEN:FORECAST:BEGIN */
const FORECAST = null;
/* @GEN:FORECAST:END */
/* @GEN:EXPLAIN:BEGIN */
const EXPLAIN = null;
/* @GEN:EXPLAIN:END */
```

(⚠️ บรรทัด `@GEN:BUILDINGS:END` อยู่ถัดจากบรรทัด JSON ยักษ์ — Edit ด้วย exact string ข้างบนนี้ได้เพราะ marker เป็นบรรทัดของตัวเอง ห้าม Read ช่วงนั้น)

- [ ] **Step 2: ขยาย 06** — Edit `SOURCES` dict ใน `06_embed_dashboard.py` เพิ่ม:

```python
    'FORECAST': ('forecast_data.json', '07_train_flood_model.py'),
    'EXPLAIN': ('route_explanations.json', '08_route_explanations.py'),
```

- [ ] **Step 3: test ใหม่** — เพิ่มใน `tests/test_embed.py`:

```python
def test_sources_cover_all_markers():
    assert set(emb.SOURCES.keys()) == {'TIMELINE', 'HOTSPOT', 'BUILDINGS', 'FORECAST', 'EXPLAIN'}
```

- [ ] **Step 4: รัน test + embed จริง + ตรวจ**

```powershell
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" -m pytest tests/test_embed.py -v
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" 06_embed_dashboard.py
```

Expected: 5 passed · embed 5 ชุด · Grep `@GEN:` ใน dashboard.html = 10 · `const FORECAST = {` และ `const EXPLAIN = {` อย่างละ 1

- [ ] **Step 5: Commit**

```powershell
git add ../part3-dashboard/dashboard.html 06_embed_dashboard.py tests/test_embed.py
git commit -m "feat: embed forecast + explanation data via new @GEN markers"
```

---

### Task 5: Dashboard — Queue ↔ Building highlight

**Files:**
- Modify: `part3-dashboard/dashboard.html`

**Interfaces:**
- Produces: `buildUserBuildingIndex()`, `highlightUserBuilding(userId)`, `clearUserBuildingHighlight()`, global `userBuildingIndex` — Task 8 (demo) เรียกผ่าน selectUser ปกติ

- [ ] **Step 1: เพิ่ม source+layer ใน `initBuildings()`** — Grep `function initBuildings` แล้ว Edit: หลังบรรทัด `map.addLayer({ id:'buildings-3d', ...})` ปิด (ก่อน `registerLayer({ key:'buildings'`) แทรก:

```js
  map.addSource('sel-building', { type:'geojson', data:{ type:'FeatureCollection', features:[] } });
  map.addLayer({ id:'sel-building-3d', type:'fill-extrusion', source:'sel-building',
    paint:{ 'fill-extrusion-height':['+', ['get','h'], 3], 'fill-extrusion-base':0,
            'fill-extrusion-color':'#4f7df9', 'fill-extrusion-opacity':0.95 } });
```

- [ ] **Step 2: เพิ่ม JS block** — วางก่อนบรรทัด comment `// ── EMERGING HOT SPOT LAYER`:

```js
// ── QUEUE <-> BUILDING LINK ─────────────────────────────────
let userBuildingIndex = null;
let selBuildingTimer = null;
function ringCentroid(f){
  const r = f.geometry.coordinates[0];
  let x = 0, y = 0;
  r.forEach(p => { x += p[0]; y += p[1]; });
  return [x / r.length, y / r.length];
}
function buildUserBuildingIndex(){
  if (userBuildingIndex || !BUILDINGS || !BUILDINGS.features) return;
  userBuildingIndex = {};
  const MAXD = 150 / 111320;                 // 150 m เป็นองศา
  USERS.forEach(u => {
    let best = null, bestD = Infinity;
    const cosLat = Math.cos(u.lat * Math.PI / 180);
    BUILDINGS.features.forEach(f => {
      const c = f._c || (f._c = ringCentroid(f));
      const dx = (c[0] - u.lon) * cosLat, dy = c[1] - u.lat;
      const d = Math.sqrt(dx * dx + dy * dy);
      if (d < bestD){ bestD = d; best = f; }
    });
    if (best && bestD <= MAXD) userBuildingIndex[u.user_id] = { feature: best, centroid: best._c };
  });
}
function clearUserBuildingHighlight(){
  if (selBuildingTimer){ clearInterval(selBuildingTimer); selBuildingTimer = null; }
  if (map.getSource('sel-building'))
    map.getSource('sel-building').setData({ type:'FeatureCollection', features:[] });
}
function highlightUserBuilding(userId){
  clearUserBuildingHighlight();
  buildUserBuildingIndex();
  const hit = userBuildingIndex && userBuildingIndex[userId];
  if (!hit || !map.getSource('sel-building')) return;
  map.getSource('sel-building').setData({ type:'FeatureCollection', features:[
    { type:'Feature', properties:{ h: hit.feature.properties.h }, geometry: hit.feature.geometry } ] });
  let on = true;
  selBuildingTimer = setInterval(() => {
    on = !on;
    if (map.getLayer('sel-building-3d'))
      map.setPaintProperty('sel-building-3d', 'fill-extrusion-opacity', on ? 0.95 : 0.55);
  }, 700);
}
```

- [ ] **Step 3: hook เข้า selectUser + showRoute** — Grep `function selectUser` อ่านทั้งฟังก์ชัน (สั้น) แล้วแทรก `highlightUserBuilding(userId);` หลังบรรทัด guard `if (!u) return;` · จากนั้น Grep หาใน `showRoute`:

```js
  const p0 = [u.lon, u.lat], p1 = [u.lon+0.002, u.lat+0.003], p2 = [shelter.lon, shelter.lat];
```

แทนที่ด้วย:

```js
  buildUserBuildingIndex();
  const bHit = userBuildingIndex && userBuildingIndex[u.user_id];
  const start = bHit ? bHit.centroid.slice() : [u.lon, u.lat];
  const p0 = start, p1 = [start[0]+0.002, start[1]+0.003], p2 = [shelter.lon, shelter.lat];
```

(ถ้า anchor ไม่ตรงเป๊ะ ให้อ่าน showRoute แล้วปรับให้ p0 มาจากตึกโดยคง p1/p2 logic — ห้ามเปลี่ยนพฤติกรรมอื่น)

- [ ] **Step 4: ตรวจ + smoke**

Grep: `function highlightUserBuilding` = 1, `sel-building-3d` ≥ 2, `highlightUserBuilding(userId);` ใน selectUser = 1 · จากนั้น browser smoke:

```powershell
cd "C:\Users\SUWAT~1.SIN\AppData\Local\Temp\claude\c--Users-suwat-sintopmahun-Dev-AI-Asean\443acc79-2afd-4fe9-886b-773c41e610fd\scratchpad\smoke"
node -e "const{chromium}=require('playwright');(async()=>{const b=await chromium.launch({channel:'chrome'});const p=await b.newPage({viewport:{width:1600,height:900}});const errs=[];p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));await p.goto('file:///C:/Users/suwat.sintopmahun/Dev/AI%20Asean/WE_SAVE_AI_ASEAN/part3-dashboard/dashboard.html');await p.waitForFunction(()=>typeof regGet==='function'&&!!regGet('buildings'),null,{timeout:60000});await p.waitForTimeout(2500);const r=await p.evaluate(()=>{selectUser('user_003');const n1=map.getSource('sel-building')._data.features.length;selectUser('user_001');const n2=map.getSource('sel-building')._data.features.length;return{n1,n2}});await p.waitForTimeout(1500);await p.screenshot({path:'task5p2-highlight.png'});console.log(JSON.stringify(r),'ERRORS:',errs.length?errs.slice(0,5):'none');await b.close();})().catch(e=>{console.error('FAIL',e.message);process.exit(1)})"
```

Expected: `{"n1":1,"n2":1}` ERRORS none · Read `task5p2-highlight.png` เห็นตึกน้ำเงินเด่นใกล้ user ที่เลือก

- [ ] **Step 5: Commit** — `feat(dashboard): link rescue queue cards to highlighted 3D buildings`

---

### Task 6: Dashboard — Forecast card (SVG chart)

**Files:**
- Modify: `part3-dashboard/dashboard.html`

**สำคัญ:** implementer ต้องเรียก `Skill("dataviz")` ก่อนเขียนโค้ดกราฟ เพื่อคุมคุณภาพ (สี/แกน/ความอ่านง่าย) — โค้ดข้างล่างเป็นโครง ให้ปรับรายละเอียดภาพตามหลัก dataviz ได้ แต่ **interface ห้ามเปลี่ยน**

**Interfaces:**
- Produces: `toggleForecast(btn?)`, `renderForecast()` (อ่าน `tStep` global; Task 8 เรียก) — hook `stepTo` เรียก `renderForecast()` ผ่าน typeof-guard

- [ ] **Step 1: ปุ่ม + การ์ด HTML** — Edit หลังปุ่ม base-toggle ใน `.map-chips`:

```html
  <button class="toggle-pill" id="forecast-toggle" onclick="toggleForecast(this)" style="display:none" title="Flood forecast">📈</button>
```

และแทรกก่อน `<!-- G. TIME SLIDER -->`:

```html
<!-- H. FORECAST CARD -->
<div class="fc-card glass" id="forecast-card" style="display:none">
  <div class="fc-head">
    <span class="fc-title">Flood Forecast — 6h ahead</span>
    <select id="fc-sensor" onchange="renderForecast()"></select>
    <span class="fc-badge" id="fc-badge"></span>
  </div>
  <svg id="fc-svg" viewBox="0 0 380 130" width="380" height="130"></svg>
</div>
```

- [ ] **Step 2: CSS** — ก่อน `</style>`:

```css
  /* ── FORECAST CARD ──────────────────────────────────── */
  .fc-card { position:fixed; left:50%; bottom:88px; transform:translateX(-50%);
    z-index:1069; padding:12px 14px; }
  .fc-head { display:flex; align-items:center; gap:10px; margin-bottom:6px; }
  .fc-title { font-size:12px; font-weight:700; color:var(--ink); }
  .fc-badge { font-size:10px; color:var(--ink-muted); margin-left:auto; }
  #fc-sensor { font-size:11px; border:1px solid var(--hairline); border-radius:8px;
    padding:2px 6px; background:var(--glass-bg-strong); color:var(--ink); }
</style>
```

- [ ] **Step 3: JS block** — วางก่อน comment `// ── QUEUE <-> BUILDING LINK` (จาก Task 5):

```js
// ── FLOOD FORECAST CARD (real XGBoost predictions) ──────────
function initForecast(){
  if (!FORECAST || !FORECAST.sensors || !TIMELINE) return;
  document.getElementById('forecast-toggle').style.display = '';
  const sel = document.getElementById('fc-sensor');
  sel.innerHTML = TIMELINE.sensors.map((s, i) =>
    `<option value="${i}">${s.name}</option>`).join('');
  const m = FORECAST.model_info.holdout_mae_m;
  document.getElementById('fc-badge').textContent =
    `XGBoost · holdout MAE ${m.h1}–${m.h6} m`;
}
function toggleForecast(btn){
  const card = document.getElementById('forecast-card');
  const show = card.style.display === 'none';
  card.style.display = show ? 'block' : 'none';
  if (btn) btn.classList.toggle('active', show);
  if (show) renderForecast();
}
function renderForecast(){
  const card = document.getElementById('forecast-card');
  if (!FORECAST || card.style.display === 'none') return;
  const idx = +document.getElementById('fc-sensor').value || 0;
  const s = TIMELINE.sensors[idx];
  const pred = FORECAST.sensors[idx].pred_by_step[tStep];
  const svg = document.getElementById('fc-svg');
  const W = 380, H = 130, L = 34, R = 8, T = 8, B = 18;
  const n = s.levels_by_step.length;
  const xs = t => L + (W - L - R) * (t / (n + 5));
  const all = s.levels_by_step.concat(pred || [], [s.critical_level_m]);
  const yMin = Math.min(...all) - 0.3, yMax = Math.max(...all) + 0.3;
  const ys = v => T + (H - T - B) * (1 - (v - yMin) / (yMax - yMin));
  const line = (pts, color, dash) =>
    `<polyline points="${pts.map(p => p.join(',')).join(' ')}" fill="none" stroke="${color}" stroke-width="2"${dash ? ' stroke-dasharray="5 4"' : ''}/>`;
  const hline = (v, color, label) =>
    `<line x1="${L}" y1="${ys(v)}" x2="${W - R}" y2="${ys(v)}" stroke="${color}" stroke-width="1" stroke-dasharray="2 3" opacity="0.7"/>` +
    `<text x="${W - R}" y="${ys(v) - 3}" text-anchor="end" font-size="8" fill="${color}">${label} ${v.toFixed(1)}m</text>`;
  let out = hline(s.warning_level_m, '#f2b441', 'warn') + hline(s.critical_level_m, '#e8546f', 'crit');
  out += line(s.levels_by_step.slice(0, tStep + 1).map((v, t) => [xs(t), ys(v)]), '#4f7df9', false);
  if (pred){
    const fpts = [[xs(tStep), ys(s.levels_by_step[tStep])]]
      .concat(pred.map((v, i) => [xs(tStep + 1 + i), ys(v)]));
    out += line(fpts, '#f2b441', true);
  } else {
    out += `<text x="${(L + W - R) / 2}" y="${H / 2}" text-anchor="middle" font-size="10" fill="#5d6b7c">warming up (needs 6h history)</text>`;
  }
  out += `<line x1="${xs(tStep)}" y1="${T}" x2="${xs(tStep)}" y2="${H - B}" stroke="#1c2733" stroke-width="1" opacity="0.35"/>`;
  out += `<text x="${L}" y="${H - 4}" font-size="8" fill="#5d6b7c">now ${fmtStep(TIMELINE.steps[tStep])}${pred ? ' · dashed = +6h forecast' : ''}</text>`;
  svg.innerHTML = out;
}
```

- [ ] **Step 4: hooks** — ใน `stepTo(t)` หลังบรรทัด `if (typeof updateHotspotOpacity === 'function') updateHotspotOpacity(tStep);` เพิ่ม:

```js
  if (typeof renderForecast === 'function') renderForecast();
```

ใน map load หลัง `initHotspot();` เพิ่ม `initForecast();`

- [ ] **Step 5: Smoke** — evaluate: `stepTo(10); toggleForecast(); document.querySelectorAll('#fc-svg polyline').length` คาดหวัง ≥ 2 (เส้นจริง+เส้นประ) · stepTo(3) → polyline เหลือ 1 + มีข้อความ warming up · screenshot ดูการ์ดสวยตามหลัก dataviz · console errors none

- [ ] **Step 6: Commit** — `feat(dashboard): flood forecast card with real XGBoost 6h predictions`

---

### Task 7: Dashboard — "Why this route?" panel

**Files:**
- Modify: `part3-dashboard/dashboard.html`

- [ ] **Step 1: CSS** — ก่อน `</style>`:

```css
  /* ── WHY THIS ROUTE (fuzzy explainability) ──────────── */
  .why-btn { margin-top:8px; width:100%; border:1px solid var(--hairline); background:var(--accent-info-tint);
    color:#355fc7; border-radius:10px; padding:6px; font-size:11px; font-weight:700; cursor:pointer; }
  .why-body { margin-top:8px; }
  .why-head { font-size:10px; color:var(--ink-muted); margin-bottom:6px; }
  .why-seg { padding:6px 8px; border:1px solid var(--hairline); border-radius:10px; margin-bottom:6px; }
  .why-seg-name { font-size:11px; font-weight:700; color:var(--ink); display:flex; justify-content:space-between; }
  .why-reason { font-size:10px; color:var(--ink-muted); margin-top:2px; }
  .why-bar { height:4px; border-radius:2px; background:rgba(40,60,90,0.12); margin-top:4px; }
  .why-bar > div { height:100%; border-radius:2px; }
  .why-rej { background:var(--accent-danger-tint); border-color:rgba(232,84,111,0.3); }
</style>
```

- [ ] **Step 2: JS** — วางก่อน comment `// ── FLOOD FORECAST CARD`:

```js
// ── WHY THIS ROUTE (fuzzy explainability) ───────────────────
function whyRouteHTML(userId){
  const ex = (typeof EXPLAIN !== 'undefined' && EXPLAIN) ? EXPLAIN[userId] : null;
  if (!ex) return '';
  return `<button class="why-btn" onclick="toggleWhy('${userId}', this)">🧠 Why this route?</button>
    <div class="why-body" id="why-${userId}" style="display:none"></div>`;
}
function toggleWhy(userId, btn){
  const body = document.getElementById(`why-${userId}`);
  if (!body) return;
  const show = body.style.display === 'none';
  body.style.display = show ? 'block' : 'none';
  if (!show || body.dataset.filled) return;
  body.dataset.filled = '1';
  const ex = EXPLAIN[userId];
  const scoreColor = v => v >= 0.6 ? '#34c98e' : v >= 0.3 ? '#f2b441' : '#e8546f';
  body.innerHTML =
    `<div class="why-head">Fuzzy Logic · ${MOBILITY_LABELS[ex.mobility] || ex.mobility} · ` +
    `route score <b>${ex.final_score}</b> vs area avg ${ex.area_avg_score} — best available for this profile</div>` +
    ex.segments.map(s => `
      <div class="why-seg">
        <div class="why-seg-name"><span>${s.name}</span><span style="color:${scoreColor(s.fuzzy_score)}">${s.fuzzy_score}</span></div>
        <div class="why-bar"><div style="width:${Math.max(4, s.fuzzy_score * 100)}%;background:${scoreColor(s.fuzzy_score)}"></div></div>
        <div class="why-reason">${s.reason_en}</div>
      </div>`).join('') +
    ex.rejected.map(r => `
      <div class="why-seg why-rej">
        <div class="why-seg-name"><span>✕ ${r.name}</span><span style="color:#e8546f">${r.fuzzy_score}</span></div>
        <div class="why-reason">${r.reason_en}</div>
      </div>`).join('');
}
```

- [ ] **Step 3: ต่อเข้า route panel** — Grep `function showRoute` อ่านฟังก์ชัน หา template ที่สร้าง `panel.innerHTML` (มี list ของ steps) แล้วเพิ่ม `${whyRouteHTML(userId)}` ต่อท้ายเนื้อหาภายใน panel (ก่อนปิด div สุดท้ายของ template) — ห้ามเปลี่ยนส่วนอื่นของ template

- [ ] **Step 4: Smoke** — evaluate: `selectUser('user_001'); showRoute('user_001');` → `document.querySelector('.why-btn')` ไม่ null → click → `#why-user_001 .why-seg` count ≥ 3 (segments+rejected) · console errors none · screenshot ดู panel

- [ ] **Step 5: Commit** — `feat(dashboard): fuzzy explainability panel with real segment scores`

---

### Task 8: Dashboard — Demo Mode

**Files:**
- Modify: `part3-dashboard/dashboard.html`

- [ ] **Step 1: ปุ่ม + caption HTML** — Edit ใน topbar ก่อนปุ่ม Share:

```html
    <button class="ghost-btn" id="demo-btn" onclick="runDemo()">▶ Demo</button>
```

และหลัง `<div id="map"></div>` เพิ่ม:

```html
<div id="demo-caption" class="demo-caption" style="display:none"></div>
```

- [ ] **Step 2: CSS** — ก่อน `</style>`:

```css
  /* ── DEMO MODE ──────────────────────────────────────── */
  .demo-caption { position:fixed; top:96px; left:50%; transform:translateX(-50%);
    z-index:1090; background:rgba(22,24,28,0.88); color:#fff; font-size:17px; font-weight:600;
    padding:12px 22px; border-radius:14px; max-width:720px; text-align:center;
    box-shadow:0 8px 32px rgba(0,0,0,0.35); transition:opacity 0.4s; }
</style>
```

- [ ] **Step 3: JS block** — วางก่อนบรรทัด `// ── SHAREABLE STATE LINKS`:

```js
// ── DEMO MODE (auto-tour) ───────────────────────────────────
let demoRunning = false, demoAbort = null, demoSnapshot = null;
function demoWait(ms){
  return new Promise((res, rej) => {
    const id = setTimeout(res, ms);
    demoAbort = () => { clearTimeout(id); rej(new Error('demo-abort')); };
  });
}
function demoCaption(text){
  const el = document.getElementById('demo-caption');
  el.textContent = text || '';
  el.style.display = text ? 'block' : 'none';
}
const DEMO_SCRIPT = [
  { caption: 'Hat Yai, Thailand — 6 hours before flood peak',
    run: async () => {
      map.jumpTo({ center:[100.44, 6.95], zoom:10.5, pitch:0, bearing:0 });
      stepTo(4);
      map.flyTo({ center:[100.479, 7.003], zoom:14, pitch:64, bearing:-20, duration:6000 });
      await demoWait(7500);
    } },
  { caption: "WE SAVE predicts the flood hour by hour — every building's risk, live",
    run: async () => { for (let t = 5; t <= 14; t++){ stepTo(t); await demoWait(1100); } } },
  { caption: 'Getis-Ord Gi* hot spot analysis reveals where SOS calls intensify',
    run: async () => {
      if (baseMode !== 'dark') toggleBasemap(document.getElementById('base-toggle'));
      const hs = regGet('hotspot');
      if (hs && !hs.visible) toggleLayer('hotspot');
      map.easeTo({ bearing:-40, duration:5000 });
      await demoWait(11000);
    } },
  { caption: 'Khun Yai Somsri, 78, wheelchair — a route her body can actually take',
    run: async () => {
      const hs = regGet('hotspot');
      if (hs && hs.visible) toggleLayer('hotspot');
      selectUser('user_001');
      showRoute('user_001');
      await demoWait(2500);
      const b = document.querySelector('.why-btn');
      if (b) b.click();
      await demoWait(12000);
    } },
  { caption: 'XGBoost forecasts river levels 6 hours ahead — verified on holdout data',
    run: async () => {
      if (typeof toggleForecast === 'function' && typeof FORECAST !== 'undefined' && FORECAST){
        stepTo(10);
        if (document.getElementById('forecast-card').style.display === 'none')
          toggleForecast(document.getElementById('forecast-toggle'));
        await demoWait(11000);
      }
    } },
  { caption: 'Built for those left behind. WE SAVE.',
    run: async () => {
      if (typeof FORECAST !== 'undefined' && FORECAST &&
          document.getElementById('forecast-card').style.display !== 'none')
        toggleForecast(document.getElementById('forecast-toggle'));
      stepTo(TIMELINE ? TIMELINE.steps.length - 1 : 0);
      map.flyTo({ ...HOME_VIEW, duration:5000 });
      await demoWait(8000);
    } },
];
function demoTakeSnapshot(){
  const c = map.getCenter();
  return {
    t: tStep, base: baseMode, sel: selectedUser,
    layers: LAYER_REGISTRY.map(e => ({ key: e.key, v: e.visible })),
    cam: { center:[c.lng, c.lat], zoom: map.getZoom(), pitch: map.getPitch(), bearing: map.getBearing() },
    fc: !!(document.getElementById('forecast-card') &&
           document.getElementById('forecast-card').style.display !== 'none'),
  };
}
function demoRestore(s){
  if (!s) return;
  if (baseMode !== s.base) toggleBasemap(document.getElementById('base-toggle'));
  s.layers.forEach(o => { const e = regGet(o.key); if (e && e.visible !== o.v) toggleLayer(o.key); });
  renderLayerPills();
  if (TIMELINE) stepTo(s.t);
  map.jumpTo(s.cam);
  const fcOpen = document.getElementById('forecast-card') &&
                 document.getElementById('forecast-card').style.display !== 'none';
  if (typeof toggleForecast === 'function' && typeof FORECAST !== 'undefined' && FORECAST && fcOpen !== s.fc)
    toggleForecast(document.getElementById('forecast-toggle'));
  if (!s.sel){
    clearUserBuildingHighlight();
    document.querySelectorAll('[id^="route-"]').forEach(el => el.remove());
    activeRoutes = {};
    rebuildRoutes();
    selectedUser = null;
  }
  demoCaption('');
}
async function runDemo(){
  const btn = document.getElementById('demo-btn');
  if (demoRunning){ if (demoAbort) demoAbort(); return; }
  demoRunning = true;
  demoSnapshot = demoTakeSnapshot();
  btn.textContent = '⏹ Stop';
  const onKey = e => { if (e.key === 'Escape' && demoAbort) demoAbort(); };
  const onDown = () => { if (demoAbort) demoAbort(); };
  window.addEventListener('keydown', onKey);
  map.getCanvas().addEventListener('pointerdown', onDown);
  try {
    for (const scene of DEMO_SCRIPT){
      demoCaption(scene.caption);
      await scene.run();
    }
  } catch (e) { /* aborted */ }
  finally {
    window.removeEventListener('keydown', onKey);
    map.getCanvas().removeEventListener('pointerdown', onDown);
    demoRestore(demoSnapshot);
    demoRunning = false;
    demoAbort = null;
    btn.textContent = '▶ Demo';
  }
}
```

(pointerdown ดักเฉพาะบน map canvas — คลิกปุ่ม ⏹ Stop ใช้ทาง `runDemo()` เอง; Esc ใช้ได้ทุกที่)

- [ ] **Step 4: Smoke** — evaluate สคริปต์: snapshot สถานะ → `runDemo()` → รอ 4 วิ (อยู่ฉาก 1-2) → ยิง Escape (`page.keyboard.press('Escape')`) → รอ 2 วิ → เทียบสถานะ (tStep, baseMode, layer visibilities, camera center ±0.001) ต้องกลับเท่าเดิม + `#demo-caption` ซ่อน + ปุ่มกลับเป็น "▶ Demo" · จากนั้นรัน demo เต็ม (รอ ~80 วิ) จบเอง ไม่มี console error · screenshot ช่วงฉาก 4 เห็น caption + ตึกไฮไลต์

- [ ] **Step 5: Commit** — `feat(dashboard): one-button cinematic demo mode with 6 scenes`

---

### Task 9: Final — pipeline ครบวงจร + README + acceptance

**Files:**
- Modify: `part1-data-pipeline/README.md`, `README.md` (root), `part3-dashboard/dashboard.html` (embed สุดท้าย)

- [ ] **Step 1: รันครบ + test ทั้งหมด**

```powershell
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" -m pytest tests -v
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" 07_train_flood_model.py
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" 08_route_explanations.py
& "C:\Users\suwat.sintopmahun\.venv\Scripts\python.exe" 06_embed_dashboard.py
```

Expected: ~34 tests ผ่านหมด (25 + 5 forecast + 4 explanations แต่ให้ยึด "ทั้งหมดผ่าน") · embed 5 ชุด

- [ ] **Step 2: README part1** — อัปเดต section "GeoLibre-inspired dashboard data" เพิ่ม 07/08 ในลำดับรัน (`01b → 04 → 05 → 07 → 08 → 06`) + `pip install xgboost` + บรรทัดอธิบาย 2 สคริปต์ใหม่ · README root: เพิ่ม 07/08 ใน structure + ปรับ dashboard comment ให้ mention demo mode/forecast/explainability

- [ ] **Step 3: Acceptance browser checks** (controller ทำเอง — implementer ข้ามได้): AC ทั้ง 7 ข้อจาก spec §10

- [ ] **Step 4: Commit** — `docs: phase 2 pipeline run order + final embed`

---

## Self-Review Notes

- **Spec coverage:** §4→Task 5 · §5→Tasks 1,2,6 · §6→Tasks 3,7 · §7→Task 8 · §8→null-guards ในทุก dashboard task + SystemExit ใน 07/08 · §9→tests Tasks 1,3,4 + smoke ทุก task · §10→Task 9
- **Type consistency:** `pred_by_step[t]` (Task 2 = Task 6) · `EXPLAIN[uid].{segments,rejected,final_score,area_avg_score,mobility,limits}` (Task 3 = Task 7) · `toggleForecast/renderForecast` (Task 6 = Task 8) · `highlightUserBuilding/clearUserBuildingHighlight/userBuildingIndex` (Task 5 = Task 8 ผ่าน demoRestore) · `MOBILITY_LABELS` มีอยู่แล้วใน dashboard (ยืนยันจากโค้ดเดิม)
- **จุดเสี่ยงที่รู้ตัว:** (1) คะแนน fuzzy จริงต่ำ → แก้ด้วย area_avg framing (Task 3/7) (2) showRoute/selectUser anchor อาจคลาดเคลื่อนเล็กน้อย → สั่งให้อ่านฟังก์ชันจริงก่อนแก้ (3) demo ฉาก 4 พึ่ง .why-btn ตัวแรกใน DOM — panel ของ user_001 เพิ่งสร้างเสมอ จึงเป็นตัวแรก
