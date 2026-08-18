import importlib

bld = importlib.import_module("01b_download_buildings")


def test_height_from_levels_wins_over_type():
    assert bld.estimate_height({"building": "hospital", "building:levels": "3"}, 1) == 3 * 3.2


def test_height_hospital_default():
    assert bld.estimate_height({"building": "hospital"}, 1) == 24.0


def test_height_house_is_deterministic_and_in_range():
    h1 = bld.estimate_height({"building": "house"}, 12345)
    h2 = bld.estimate_height({"building": "house"}, 12345)
    assert h1 == h2
    assert 4.0 <= h1 <= 7.0


def test_height_generic_in_range():
    h = bld.estimate_height({"building": "yes"}, 999)
    assert 5.0 <= h <= 9.0


def test_ring_area_of_known_square():
    # สี่เหลี่ยม 0.001° x 0.001° ที่ lat ~7° ≈ 111.32m x 110.49m ≈ 12,300 m²
    ring = [[100.47, 7.0], [100.471, 7.0], [100.471, 7.001], [100.47, 7.001], [100.47, 7.0]]
    area = bld.ring_area_m2(ring)
    assert 11500 < area < 13000


def test_bad_levels_falls_back_to_type():
    assert bld.estimate_height({"building": "hotel", "building:levels": "abc"}, 1) == 20.0


def test_height_fractional_levels():
    assert bld.estimate_height({"building": "hotel", "building:levels": "2.5"}, 1) == 2.5 * 3.2
