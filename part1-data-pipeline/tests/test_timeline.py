import timeline_lib as tl
from shapely.geometry import Point


def test_phase_factor_shape():
    assert tl.phase_factor(0) == 0.0
    assert tl.phase_factor(5) < tl.phase_factor(9) < tl.phase_factor(12)
    assert tl.phase_factor(13) == tl.phase_factor(17) == 1.0
    assert tl.phase_factor(23) < tl.phase_factor(18)


def test_step_timestamps():
    ts = tl.step_timestamps()
    assert len(ts) == tl.N_STEPS
    assert ts[0] == "2026-06-10T06:00:00"
    assert ts[1] == "2026-06-10T07:00:00"


def test_zone_polygon_scaling_monotonic():
    bounds = {"north": 7.008, "south": 6.997, "east": 100.478, "west": 100.458}
    base = tl.zone_base_polygon(bounds)
    small = tl.zone_polygon_at(base, 0.5)
    big = tl.zone_polygon_at(base, 1.0)
    assert small.area < big.area
    assert tl.zone_polygon_at(base, 0.05) is None      # ต่ำกว่า threshold → ไม่มีน้ำ


def test_severity_rules():
    assert tl.severity_at("high", 0.05) == 0
    assert tl.severity_at("high", 0.5) == 2
    assert tl.severity_at("high", 0.9) == 3
    assert tl.severity_at("medium", 0.9) == 2
    assert tl.severity_at("low", 0.9) == 1


def test_sensor_series():
    s = tl.gen_sensor_series([2.1, 2.3, 2.5], critical=4.2)
    assert len(s) == tl.N_STEPS
    assert s[0] == 2.1
    assert max(s) > 4.2            # พีคเกิน critical
    assert s[23] < s[15]           # ช่วงท้ายน้ำลด


def test_sos_events_deterministic_and_valid():
    a = tl.gen_sos_events()
    b = tl.gen_sos_events()
    assert a == b                  # seed 42 → เหมือนกันทุกครั้ง
    assert len(a) == 60
    assert all(0 <= e["step"] <= tl.N_STEPS - 1 for e in a)
    assert all(6.9 < e["lat"] < 7.1 and 100.4 < e["lon"] < 100.6 for e in a)


def test_zone_eff_baseline_floor():
    assert tl.zone_eff('gisdra_zone_001', 'high', 0) == 0.45
    assert tl.zone_eff('gisdra_zone_001', 'high', 15) == 1.0
    assert tl.zone_eff('gisdra_zone_002', 'high', 0) == 0.0


def test_building_states():
    from shapely.geometry import Polygon
    zone = Polygon([(100.0, 7.0), (100.01, 7.0), (100.01, 7.01), (100.0, 7.01)])
    polys_by_step = [[], [(zone, 3)]]
    inside = Point(100.005, 7.005)
    near = Point(100.0104, 7.005)      # ~44m จากขอบ → เสี่ยง
    far = Point(100.05, 7.005)
    states = tl.building_states([inside, near, far], polys_by_step)
    assert states[0] == [0, 2]
    assert states[1] == [0, 1]
    assert states[2] == [0, 0]
