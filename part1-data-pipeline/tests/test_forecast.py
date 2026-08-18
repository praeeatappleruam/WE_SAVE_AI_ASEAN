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
