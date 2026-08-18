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

    try:
        with open(os.path.join(OUT, 'timeline_data.json'), encoding='utf-8') as f:
            tld = json.load(f)
    except FileNotFoundError:
        raise SystemExit("output/timeline_data.json missing — run: python 04_generate_timeline.py")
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
