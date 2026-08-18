import numpy as np
import hotspot_lib as hs


def test_gi_star_center_cluster_is_hottest():
    cube = np.zeros((1, 5, 5))
    cube[0, 2, 2] = 10.0
    cube[0, 2, 1] = cube[0, 2, 3] = cube[0, 1, 2] = cube[0, 3, 2] = 6.0
    z = hs.gi_star_cube(cube)
    assert z[0, 2, 2] == z.max()
    assert z[0, 2, 2] > 1.96
    assert z[0, 0, 0] < 0          # มุมไกลไม่มีค่า → ต่ำกว่า mean


def test_gi_star_constant_cube_is_zero():
    z = hs.gi_star_cube(np.full((2, 3, 3), 5.0))
    assert np.allclose(z, 0.0)


def test_mann_kendall_trend():
    z_up, p_up = hs.mann_kendall(list(range(24)))
    assert z_up > 0 and p_up < 0.001
    z_flat, p_flat = hs.mann_kendall([1.0] * 24)
    assert z_flat == 0.0 and p_flat > 0.9


def test_mann_kendall_accepts_numpy_array():
    z_up, p_up = hs.mann_kendall(np.linspace(0.0, 3.0, 24))
    assert z_up > 0 and p_up < 0.001
    assert hs.classify(np.array([0.0] * 23 + [3.0])) == 'new_hot'


HOT = 3.0
NOTHOT = 0.0
COLD = -3.0


def test_classify_categories():
    n = 24
    assert hs.classify([NOTHOT] * (n - 1) + [HOT]) == 'new_hot'
    assert hs.classify([HOT] * n) == 'persistent_hot'
    rising = [2.0 + 2.0 * i / (n - 1) for i in range(n)]          # ทุกค่า ≥ 1.96, เทรนด์ขึ้น
    assert hs.classify(rising) == 'intensifying_hot'
    falling = [5.0 - 3.0 * i / (n - 1) for i in range(n)]         # จบที่ 2.0 ยัง hot, เทรนด์ลง
    assert hs.classify(falling) == 'diminishing_hot'
    sporadic = ([HOT, NOTHOT] * (n // 2))[:-1] + [HOT]            # สลับ hot/ไม่ hot จบ hot
    assert hs.classify(sporadic) == 'sporadic_hot'
    assert hs.classify([COLD] * 3 + [NOTHOT] * (n - 4) + [HOT]) == 'oscillating_hot'
    assert hs.classify([HOT] * (n - 2) + [NOTHOT, NOTHOT]) == 'historical_hot'
    assert hs.classify([COLD] * n) == 'persistent_cold'
    assert hs.classify([NOTHOT] * n) is None


def test_grid_and_cube():
    grid = hs.make_grid(100.0, 7.0, 100.0226, 7.0225)   # 10x10 cells
    assert grid['ncols'] == 10 and grid['nrows'] == 10
    assert hs.cell_index(grid, 7.001, 100.001) == (0, 0)
    assert hs.cell_index(grid, 8.0, 100.001) is None
    sos = [{'lat': 7.001, 'lon': 100.001, 'step': 0}]
    cube = hs.build_cube(grid, 4, sos, [[] for _ in range(4)])
    assert cube[0, 0, 0] == 1 and cube[1, 0, 0] == 1 and cube[2, 0, 0] == 1
    assert cube[3, 0, 0] == 0                            # นับย้อนหลัง 3 ชม. เท่านั้น
