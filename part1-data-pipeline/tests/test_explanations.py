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
