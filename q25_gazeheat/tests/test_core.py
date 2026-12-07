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


def sep(points, cols, rows, sigma, r1, c1, r2, c2):
    g = pkg.accumulate(points, cols, rows, sigma)
    return abs(g[r1][c1] * g[r2][c2] / (g[r1][c2] * g[r2][c1]) - 1.0)


def sep_total(point, cols, rows, sigma):
    g = pkg.accumulate([point], cols, rows, sigma)
    inv = 1.0 / (2.0 * sigma * sigma)
    gx = 0.0
    for c in range(cols):
        gx += math.exp(-((point[0] - (c + 0.5) / cols) ** 2) * inv)
    gy = 0.0
    for r in range(rows):
        gy += math.exp(-((point[1] - (r + 0.5) / rows) ** 2) * inv)
    return abs(total(g) - gx * gy)


G3 = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0], [7.0, 8.0, 9.0]]
GZ = [[0.0, 0.0], [0.0, 0.0]]


CASES = [
    ("空点集全零", lambda: pkg.accumulate([], 3, 2, 0.3) == [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]] and pkg.accumulate([], 1, 1, 1.0) == [[0.0]]),
    ("网格尺寸与矩形", lambda: len(pkg.accumulate([(0.5, 0.5)], 4, 3, 0.2)) == 3 and all(len(row) == 4 for row in pkg.accumulate([(0.5, 0.5)], 4, 3, 0.2))),
    ("格心点恰得 1 且只一格非零", lambda: pkg.accumulate([(0.5, 0.5)], 5, 5, 1e-6)[2][2] == 1.0 and sum(1 for row in pkg.accumulate([(0.5, 0.5)], 5, 5, 1e-6) for v in row if v != 0.0) == 1),
    ("峰值定位", lambda: pkg.peak(pkg.accumulate([(0.0, 0.0)], 5, 5, 0.1)) == (0, 0) and pkg.peak(pkg.accumulate([(0.5, 0.5)], 5, 5, 0.3)) == (2, 2)),
    ("核可分离", lambda: sep([(0.3, 0.7)], 5, 5, 0.35, 1, 2, 3, 4) <= 1e-12),
    ("可分总量恒等式", lambda: sep_total((0.3, 0.7), 5, 5, 0.35) <= 1e-12 and sep_total((0.0, 1.0), 4, 6, 0.2) <= 1e-12),
    ("越界点钳制逐位相等", lambda: pkg.accumulate([(1.4, -0.3)], 4, 4, 0.2) == pkg.accumulate([(1.0, 0.0)], 4, 4, 0.2) and pkg.accumulate([(-0.9, 1.7)], 4, 4, 0.2) == pkg.accumulate([(0.0, 1.0)], 4, 4, 0.2)),
    ("归一化总和为一且可还原", lambda: abs(total(pkg.normalize(G3)) - 1.0) <= 1e-9 and all(abs(pkg.normalize(G3)[r][c] * 45.0 - G3[r][c]) <= 1e-12 for r in range(3) for c in range(3))),
    ("归一化不改变峰值位置", lambda: pkg.peak(pkg.normalize(G3)) == pkg.peak(G3) and pkg.peak(pkg.normalize([[0.0, 1.0], [1.0, 0.0]])) == (0, 1) and pkg.peak(pkg.normalize(GZ)) == (0, 0)),
    ("归一化保持严格序", lambda: all(pkg.normalize(G3)[r][c] < pkg.normalize(G3)[r][c + 1] for r in range(3) for c in range(2)) and pkg.normalize(GZ) == [[0.0, 0.0], [0.0, 0.0]]),
    ("两点线性叠加", lambda: all(abs(a - 2.0 * b) <= 1e-12 for ra, rb in zip(pkg.accumulate([(0.25, 0.75), (0.25, 0.75)], 4, 4, 0.3), pkg.accumulate([(0.25, 0.75)], 4, 4, 0.3)) for a, b in zip(ra, rb))),
    ("点数增加总量增加", lambda: total(pkg.accumulate([(0.2, 0.2), (0.8, 0.8)], 5, 5, 0.1)) > total(pkg.accumulate([(0.2, 0.2)], 5, 5, 0.1))),
    ("峰值平局取小行列", lambda: pkg.peak([[0.0, 1.0], [1.0, 0.0]]) == (0, 1) and pkg.peak([[2.0, 2.0], [2.0, 2.0]]) == (0, 0) and pkg.peak(GZ) == (0, 0)),
    ("类型错误可区分", lambda: etype(lambda: pkg.accumulate([], 3.0, 3, 0.2)) is TypeError and etype(lambda: pkg.accumulate([], 3, 3, "0.2")) is TypeError and etype(lambda: pkg.accumulate(0.5, 3, 3, 0.2)) is TypeError and etype(lambda: pkg.normalize("g")) is TypeError),
    ("取值与索引错误", lambda: etype(lambda: pkg.accumulate([], 0, 3, 0.2)) is ValueError and etype(lambda: pkg.accumulate([], 3, 3, 0)) is ValueError and etype(lambda: pkg.accumulate([(0.1,)], 3, 3, 0.2)) is IndexError and etype(lambda: pkg.normalize([[1.0], [1.0, 2.0]])) is ValueError and etype(lambda: pkg.accumulate([(0.1, 0.2, 0.3)], 3, 3, 0.2)) is ValueError),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
