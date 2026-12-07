import math
import time

import pytest

import q25_gazeheat as pkg


def bad(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def total(grid):
    return sum(sum(row) for row in grid)


def sep(points, cols, rows, sigma, r1, c1, r2, c2):
    g = pkg.accumulate(points, cols, rows, sigma)
    return abs(g[r1][c1] * g[r2][c2] / (g[r1][c2] * g[r2][c1]) - 1.0)


G3 = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0], [7.0, 8.0, 9.0]]
GZ = [[0.0, 0.0], [0.0, 0.0]]


CASES = [
    ("空点集全零", lambda: pkg.accumulate([], 3, 2, 0.3) == [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]),
    ("网格尺寸", lambda: len(pkg.accumulate([(0.5, 0.5)], 4, 3, 0.2)) == 3 and all(len(row) == 4 for row in pkg.accumulate([(0.5, 0.5)], 4, 3, 0.2))),
    ("角点峰值", lambda: pkg.peak(pkg.accumulate([(0.0, 0.0)], 5, 5, 0.1)) == (0, 0)),
    ("格心峰值", lambda: pkg.peak(pkg.accumulate([(0.5, 0.5)], 5, 5, 0.3)) == (2, 2)),
    ("核可分离", lambda: sep([(0.3, 0.7)], 5, 5, 0.35, 1, 2, 3, 4) <= 1e-9),
    ("越界点钳制", lambda: pkg.accumulate([(1.4, -0.3)], 4, 4, 0.2) == pkg.accumulate([(1.0, 0.0)], 4, 4, 0.2) and pkg.accumulate([(-0.9, 1.7)], 4, 4, 0.2) == pkg.accumulate([(0.0, 1.0)], 4, 4, 0.2)),
    ("归一化总和为一", lambda: abs(total(pkg.normalize(G3)) - 1.0) <= 1e-9),
    ("归一化保持比例", lambda: all(abs(pkg.normalize(G3)[r][c] * 45.0 - G3[r][c]) <= 1e-9 for r in range(3) for c in range(3))),
    ("全零网格归一化", lambda: pkg.normalize(GZ) == [[0.0, 0.0], [0.0, 0.0]]),
    ("两点线性叠加", lambda: all(abs(a - 2.0 * b) <= 1e-9 for ra, rb in zip(pkg.accumulate([(0.25, 0.75), (0.25, 0.75)], 4, 4, 0.3), pkg.accumulate([(0.25, 0.75)], 4, 4, 0.3)) for a, b in zip(ra, rb))),
    ("点数增加总量增加", lambda: total(pkg.accumulate([(0.2, 0.2), (0.8, 0.8)], 5, 5, 0.1)) > total(pkg.accumulate([(0.2, 0.2)], 5, 5, 0.1))),
    ("峰值平局取小行列", lambda: pkg.peak([[0.0, 1.0], [1.0, 0.0]]) == (0, 1) and pkg.peak(GZ) == (0, 0)),
    ("非法尺寸报错", lambda: bad(lambda: pkg.accumulate([], 0, 3, 0.2)) and bad(lambda: pkg.accumulate([], 3, -1, 0.2)) and bad(lambda: pkg.accumulate([], 3, 3, 0)) and bad(lambda: pkg.accumulate([], 3, 3, float("inf")))),
    ("非法注视点报错", lambda: bad(lambda: pkg.accumulate([(0.1, 0.2, 0.3)], 3, 3, 0.2)) and bad(lambda: pkg.accumulate([(float("nan"), 0.0)], 3, 3, 0.2))),
    ("非法网格报错", lambda: bad(lambda: pkg.normalize([])) and bad(lambda: pkg.normalize([[1.0], [1.0, 2.0]])) and bad(lambda: pkg.peak([[1.0, float("inf")]]))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
