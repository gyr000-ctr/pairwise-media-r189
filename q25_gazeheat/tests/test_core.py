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


def fact_row(points, rows, sigma, half_life):
    tref = max(p[2] for p in points)
    inv = 1.0 / (2.0 * sigma * sigma)
    out = []
    for r in range(rows):
        cy = (r + 0.5) / rows
        acc = 0.0
        for px, py, pt in points:
            ws = 0.5 ** ((tref - pt) / (2.0 * half_life))
            acc += ws * math.exp(-((py - cy) ** 2) * inv)
        out.append(acc)
    return out


def fact_col(points, cols, sigma, half_life):
    tref = max(p[2] for p in points)
    inv = 1.0 / (2.0 * sigma * sigma)
    out = []
    for c in range(cols):
        cx = (c + 0.5) / cols
        acc = 0.0
        for px, py, pt in points:
            ws = 0.5 ** ((tref - pt) / (2.0 * half_life))
            acc += ws * math.exp(-((px - cx) ** 2) * inv)
        out.append(acc)
    return out


def expected(points, cols, rows, sigma, half_life):
    R = fact_row(points, rows, sigma, half_life)
    C = fact_col(points, cols, sigma, half_life)
    return [[R[r] * C[c] for c in range(cols)] for r in range(rows)]


def closeg(a, b, eps=1e-12):
    if len(a) != len(b):
        return False
    for r in range(len(a)):
        if len(a[r]) != len(b[r]):
            return False
        for c in range(len(a[r])):
            if abs(a[r][c] - b[r][c]) > eps:
                return False
    return True


def heat_ms():
    t = time.perf_counter()
    grid = pkg.accumulate(PTS, 32, 32, 0.2, 5.0)
    return (time.perf_counter() - t) * 1000.0, len(grid), sum(sum(row) for row in grid), pkg.sweeps()


PTS = [(0.5 + 0.4 * math.sin(0.7 * i), 0.5 + 0.4 * math.cos(0.9 * i), 0.02 * i) for i in range(8000)]
G5 = [[1.0, 3.0, 2.0], [4.0, 0.0, 5.0]]
GZ = [[0.0, 0.0], [0.0, 0.0]]
P3 = [(0.2, 0.8, 3.0), (0.7, 0.1, 0.0), (0.35, 0.6, 1.5)]


CASES = [
    ("空点集全零与扫数", lambda: pkg.accumulate([], 3, 2, 0.3, 1.0) == [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]] and pkg.sweeps() == 1 and pkg.accumulate([], 1, 1, 1.0, 2.0) == [[0.0]]),
    ("网格尺寸钳制与矩形", lambda: (lambda g: len(g) == 3 and all(len(row) == 4 for row in g))(pkg.accumulate([(0.5, 0.5, 0.0)], 4, 3, 0.2, 1.0)) and pkg.accumulate([(1.4, -0.3, 0.0)], 4, 4, 0.2, 1.0) == pkg.accumulate([(1.0, 0.0, 0.0)], 4, 4, 0.2, 1.0)),
    ("单点逐格等于因子积", lambda: closeg(pkg.accumulate([(0.3, 0.7, 2.0)], 5, 5, 0.35, 3.0), expected([(0.3, 0.7, 2.0)], 5, 5, 0.35, 3.0))),
    ("半衰期平方根合成", lambda: closeg(pkg.accumulate([(0.4, 0.6, 0.0), (0.4, 0.6, 1.0)], 4, 4, 0.3, 1.0), expected([(0.4, 0.6, 0.0), (0.4, 0.6, 1.0)], 4, 4, 0.3, 1.0)) and closeg(pkg.accumulate([(0.4, 0.6, 0.0), (0.4, 0.6, 1.0)], 4, 4, 0.3, 2.0), expected([(0.4, 0.6, 0.0), (0.4, 0.6, 1.0)], 4, 4, 0.3, 2.0))),
    ("时间整体平移不变", lambda: closeg(pkg.accumulate([(0.2, 0.8, 10.0), (0.7, 0.1, 7.0)], 4, 4, 0.25, 2.0), pkg.accumulate([(0.2, 0.8, 110.0), (0.7, 0.1, 107.0)], 4, 4, 0.25, 2.0))),
    ("旧点衰减到零", lambda: (lambda g, s: closeg(g, s) and total(g) > 0.0)(pkg.accumulate([(0.5, 0.5, 0.0), (0.2, 0.2, 4000.0)], 4, 4, 0.3, 1.0), pkg.accumulate([(0.2, 0.2, 0.0)], 4, 4, 0.3, 1.0))),
    ("全同刻等价无衰减", lambda: closeg(pkg.accumulate([(0.2, 0.3, 5.0), (0.8, 0.9, 5.0)], 6, 5, 0.3, 2.0), expected([(0.2, 0.3, 5.0), (0.8, 0.9, 5.0)], 6, 5, 0.3, 2.0))),
    ("网格恒为秩一", lambda: rank1(pkg.accumulate(P3, 6, 5, 0.25, 2.0), ((0, 0, 2, 3), (1, 4, 4, 2), (0, 5, 3, 1))) and rank1(pkg.accumulate(P3, 7, 6, 0.3, 2.0), ((0, 0, 3, 4), (2, 1, 5, 6)))),
    ("总质量等于因子和之积", lambda: (lambda g: abs(total(g) - sum(fact_row(P3, 5, 0.25, 2.0)) * sum(fact_col(P3, 6, 0.25, 2.0))) <= 1e-12)(pkg.accumulate(P3, 6, 5, 0.25, 2.0))),
    ("topk 降序与平局", lambda: pkg.topk(G5, 3) == [(1, 2, 5.0), (1, 0, 4.0), (0, 1, 3.0)] and pkg.topk([[1.0, 1.0], [1.0, 1.0]], 3) == [(0, 0, 1.0), (0, 1, 1.0), (1, 0, 1.0)] and pkg.topk(G5, 1) == [(1, 2, 5.0)]),
    ("topk 超量与全零", lambda: pkg.topk(G5, 9) == [(1, 2, 5.0), (1, 0, 4.0), (0, 1, 3.0), (0, 2, 2.0), (0, 0, 1.0), (1, 1, 0.0)] and pkg.topk(GZ, 2) == [(0, 0, 0.0), (0, 1, 0.0)]),
    ("topk 与累积网格一致", lambda: (lambda g: (lambda top: len(top) == 5 and all(top[i][2] >= top[i + 1][2] for i in range(4)) and abs(top[0][2] - max(max(row) for row in g)) <= 1e-12 and all(g[r][c] == v for r, c, v in top) and len(set((r, c) for r, c, v in top)) == 5)(pkg.topk(g, 5)))(pkg.accumulate([(0.9, 0.1, 0.0), (0.1, 0.9, 0.5)], 5, 5, 0.2, 1.0)) and pkg.topk(pkg.accumulate([(0.9, 0.1, 0.0)], 5, 5, 0.2, 1.0), 1)[0][:2] == (0, 4)),
    ("尺寸核宽半衰期非法", lambda: etype(lambda: pkg.accumulate([], 3.0, 3, 0.2, 1.0)) is TypeError and etype(lambda: pkg.accumulate([], 3, 3, "0.2", 1.0)) is TypeError and etype(lambda: pkg.accumulate([], 3, 3, 0.2, None)) is TypeError and etype(lambda: pkg.accumulate([], 0, 3, 0.2, 1.0)) is ValueError and etype(lambda: pkg.accumulate([], 3, 3, 0.0, 1.0)) is ValueError and etype(lambda: pkg.accumulate([], 3, 3, 0.2, 0.0)) is ValueError and etype(lambda: pkg.accumulate([], 3, 3, float("nan"), 1.0)) is ValueError and etype(lambda: pkg.accumulate([], 3, 3, 0.2, float("inf"))) is ValueError),
    ("点与网格非法", lambda: etype(lambda: pkg.accumulate(0.5, 3, 3, 0.2, 1.0)) is TypeError and etype(lambda: pkg.accumulate([(0.1, 0.2)], 3, 3, 0.2, 1.0)) is IndexError and etype(lambda: pkg.accumulate([(0.1, 0.2, 0.0, 0.0)], 3, 3, 0.2, 1.0)) is ValueError and etype(lambda: pkg.accumulate([("0.1", 0.2, 0.0)], 3, 3, 0.2, 1.0)) is TypeError and etype(lambda: pkg.accumulate([(0.1, 0.2, float("nan"))], 3, 3, 0.2, 1.0)) is ValueError and etype(lambda: pkg.topk([[1.0], [1.0, 2.0]], 2)) is ValueError and etype(lambda: pkg.topk([[1.0, "2.0"]], 1)) is TypeError and etype(lambda: pkg.topk([[1.0]], 0)) is ValueError and etype(lambda: pkg.topk([[1.0]], 1.5)) is TypeError),
    ("硬性能门槛八千点", lambda: (lambda r: r[0] <= 150.0 and r[1] == 32 and r[2] > 0.0 and r[3] == 1)(heat_ms())),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
