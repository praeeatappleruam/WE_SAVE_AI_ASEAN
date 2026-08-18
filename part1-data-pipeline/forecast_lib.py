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
