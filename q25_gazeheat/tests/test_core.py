import math
import time

import pytest

import q25_gazeheat as pkg


def etype(fn):
    try:
        fn()
    except BaseException as e:
        return type(e)
    return None


def total(grid):
    return sum(sum(row) for row in grid)


def rank1(grid, pairs):
    for r1, c1, r2, c2 in pairs:
        a = grid[r1][c1] * grid[r2][c2]
        b = grid[r1][c2] * grid[r2][c1]
        if abs(a - b) > 1e-12 * max(1.0, abs(a), abs(b)):
            return False
    return True


def factor(points, cols, rows, sigma, r, c):
    inv = 1.0 / (2.0 * sigma * sigma)
    acc = 0.0
    for px, py in points:
        gx = math.exp(-((px - (c + 0.5) / cols) ** 2) * inv)
        gy = math.exp(-((py - (r + 0.5) / rows) ** 2) * inv)
        acc += gy * gx
    return acc


def mass(points, cols, rows, sigma):
    inv = 1.0 / (2.0 * sigma * sigma)
    rsum = 0.0
    csum = 0.0
    for px, py in points:
        for c in range(cols):
            csum += math.exp(-((px - (c + 0.5) / cols) ** 2) * inv)
        for r in range(rows):
            rsum += math.exp(-((py - (r + 0.5) / rows) ** 2) * inv)
    return rsum * csum


def heat_ms():
    t = time.perf_counter()
    grid = pkg.accumulate(PTS, 32, 32, 0.2)
    return (time.perf_counter() - t) * 1000.0, len(grid), sum(sum(row) for row in grid)


PTS = [(0.5 + 0.4 * math.sin(0.7 * i), 0.5 + 0.4 * math.cos(0.9 * i)) for i in range(8000)]
G3 = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0], [7.0, 8.0, 9.0]]
GZ = [[0.0, 0.0], [0.0, 0.0]]


CASES = [
    ("空点集全零", lambda: pkg.accumulate([], 3, 2, 0.3) == [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]] and pkg.accumulate([], 1, 1, 1.0) == [[0.0]]),
    ("网格尺寸与矩形", lambda: len(pkg.accumulate([(0.5, 0.5)], 4, 3, 0.2)) == 3 and all(len(row) == 4 for row in pkg.accumulate([(0.5, 0.5)], 4, 3, 0.2))),
    ("单点网格为行因子乘列因子", lambda: all(abs(pkg.accumulate([(0.3, 0.7)], 5, 5, 0.35)[r][c] - factor([(0.3, 0.7)], 5, 5, 0.35, r, c)) <= 1e-12 for r in range(5) for c in range(5))),
    ("核宽极小时格心恰为一", lambda: pkg.accumulate([(0.5, 0.5)], 5, 5, 1e-6)[2][2] == 1.0 and sum(1 for row in pkg.accumulate([(0.5, 0.5)], 5, 5, 1e-6) for v in row if v != 0.0) == 1),
    ("峰值定位", lambda: pkg.peak(pkg.accumulate([(0.0, 0.0)], 5, 5, 0.1)) == (0, 0) and pkg.peak(pkg.accumulate([(0.5, 0.5)], 5, 5, 0.3)) == (2, 2)),
    ("总质量等于行列因子和之积", lambda: abs(total(pkg.accumulate([(0.2, 0.8), (0.7, 0.1)], 6, 5, 0.25)) - mass([(0.2, 0.8), (0.7, 0.1)], 6, 5, 0.25)) <= 1e-12 and abs(total(pkg.accumulate([(0.0, 0.0), (1.0, 1.0)], 4, 4, 0.4)) - mass([(0.0, 0.0), (1.0, 1.0)], 4, 4, 0.4)) <= 1e-12),
    ("网格恒为可分离秩一", lambda: rank1(pkg.accumulate([(0.2, 0.8), (0.7, 0.1), (0.3, 0.3)], 6, 5, 0.25), ((0, 0, 2, 3), (1, 4, 4, 2), (0, 5, 3, 1))) and rank1(pkg.accumulate(PTS, 7, 6, 0.3), ((0, 0, 3, 4), (2, 1, 5, 6)))),
    ("越界点钳制逐位相等", lambda: pkg.accumulate([(1.4, -0.3)], 4, 4, 0.2) == pkg.accumulate([(1.0, 0.0)], 4, 4, 0.2) and pkg.accumulate([(-0.9, 1.7)], 4, 4, 0.2) == pkg.accumulate([(0.0, 1.0)], 4, 4, 0.2)),
    ("更新次数恰为点数两倍", lambda: (pkg.accumulate([], 3, 2, 0.3), pkg.cell_updates(), pkg.accumulate([(0.2, 0.2)], 4, 4, 0.3), pkg.cell_updates(), len(pkg.accumulate(PTS, 5, 5, 0.3)), pkg.cell_updates()) == ([[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]], 0, pkg.accumulate([(0.2, 0.2)], 4, 4, 0.3), 2, 5, 16000)),
    ("归一化总和为一且可还原", lambda: abs(total(pkg.normalize(G3)) - 1.0) <= 1e-9 and all(abs(pkg.normalize(G3)[r][c] * 45.0 - G3[r][c]) <= 1e-12 for r in range(3) for c in range(3))),
    ("归一化不改变峰值位置", lambda: pkg.peak(pkg.normalize(G3)) == pkg.peak(G3) and pkg.peak(pkg.normalize([[0.0, 1.0], [1.0, 0.0]])) == (0, 1) and pkg.peak(pkg.normalize(GZ)) == (0, 0)),
    ("归一化保持严格序与全零", lambda: all(pkg.normalize(G3)[r][c] < pkg.normalize(G3)[r][c + 1] for r in range(3) for c in range(2)) and pkg.normalize(GZ) == [[0.0, 0.0], [0.0, 0.0]]),
    ("峰值平局取小行列", lambda: pkg.peak([[0.0, 1.0], [1.0, 0.0]]) == (0, 1) and pkg.peak([[2.0, 2.0], [2.0, 2.0]]) == (0, 0) and pkg.peak(GZ) == (0, 0) and pkg.peak(pkg.accumulate([(0.9, 0.1), (0.9, 0.1)], 5, 5, 0.2)) == (0, 4)),
    ("四类异常可区分", lambda: etype(lambda: pkg.accumulate([], 3.0, 3, 0.2)) is TypeError and etype(lambda: pkg.accumulate([], 3, 3, "0.2")) is TypeError and etype(lambda: pkg.accumulate(0.5, 3, 3, 0.2)) is TypeError and etype(lambda: pkg.normalize("g")) is TypeError and etype(lambda: pkg.accumulate([], 0, 3, 0.2)) is ValueError and etype(lambda: pkg.accumulate([], 3, 3, 0)) is ValueError and etype(lambda: pkg.accumulate([(0.1,)], 3, 3, 0.2)) is IndexError and etype(lambda: pkg.accumulate([(0.1, 0.2, 0.3)], 3, 3, 0.2)) is ValueError and etype(lambda: pkg.normalize([[1.0], [1.0, 2.0]])) is ValueError),
    ("硬性能门槛八千点三十二格", lambda: (lambda r: r[0] <= 100.0 and r[1] == 32 and r[2] > 0.0 and pkg.cell_updates() == 16000)(heat_ms())),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
