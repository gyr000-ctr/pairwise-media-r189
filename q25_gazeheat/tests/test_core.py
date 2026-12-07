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


def full(points, cols, rows, sigma, half_life, t):
    inv = 1.0 / (2.0 * sigma * sigma)
    R = [0.0] * rows
    C = [0.0] * cols
    for p in points:
        f = 0.5 ** ((t - p[2]) / (2.0 * half_life))
        for r in range(rows):
            R[r] += f * math.exp(-((p[1] - (r + 0.5) / rows) ** 2) * inv)
        for c in range(cols):
            C[c] += f * math.exp(-((p[0] - (c + 0.5) / cols) ** 2) * inv)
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


def load(h, points):
    for p in points:
        h.add(p)
    return h


def grow(h, points, cols, rows, sigma, half_life):
    live = []
    for p in points:
        h.add(p)
        live.append(p)
        if not closeg(h.grid(p[2] + 0.5), full(live, cols, rows, sigma, half_life, p[2] + 0.5)):
            return False
    return h.count() == len(points) and h.sweeps() == 1


def top_ok(h, t, k):
    g = h.grid(t)
    top = h.topk(k)
    if len(top) != min(k, len(g) * len(g[0])):
        return False
    if top[0][2] != max(max(row) for row in g):
        return False
    if any(top[i][2] < top[i + 1][2] for i in range(len(top) - 1)):
        return False
    if len(set((r, c) for r, c, v in top)) != len(top):
        return False
    return all(g[r][c] == v for r, c, v in top)


def timed(h, n, cols, rows):
    t0 = time.perf_counter()
    for i in range(n):
        h.add((0.5 + 0.4 * math.sin(0.31 * i), 0.5 + 0.4 * math.cos(0.73 * i), 0.05 * i, 1e6))
        h.grid(0.05 * i)
    return (time.perf_counter() - t0) * 1000.0, h.count(), h.sweeps()


P10 = [(0.7, 0.1, 1.0, 2.5), (0.2, 0.8, 0.0, 3.0), (0.9, 0.4, 3.0, 4.0),
       (0.35, 0.6, 2.5, 9.0), (0.55, 0.45, 5.5, 6.0), (0.1, 0.9, 4.0, 9.0),
       (0.75, 0.85, 7.0, 7.5), (0.05, 0.15, 6.0, 9.0), (0.85, 0.65, 9.0, 9.5),
       (0.45, 0.25, 8.0, 8.5)]


CASES = [
    ("空实例零网格与扫数", lambda: (lambda h: h.grid(1.0) == [[0.0] * 6 for _ in range(4)] and h.sweeps() == 1 and h.count() == 0 and h.topk(3) == [(0, 0, 0.0), (0, 1, 0.0), (0, 2, 0.0)])(pkg.GazeHeat(6, 4, 0.3, 1.0))),
    ("单点逐格等于因子积", lambda: (lambda h: (h.add((0.3, 0.7, 2.0, 9.0)), closeg(h.grid(2.0), full([(0.3, 0.7, 2.0, 9.0)], 5, 5, 0.35, 3.0, 2.0)), rank1(h.grid(2.0), ((0, 0, 2, 3), (1, 4, 4, 2))), h.sweeps() == 1, h.count() == 1)[1:] == (True, True, True, True))(pkg.GazeHeat(5, 5, 0.35, 3.0))),
    ("逐点追加与全量一致", lambda: (lambda h: grow(h, P10, 6, 5, 0.25, 2.0) and closeg(h.grid(9.5), full(P10, 6, 5, 0.25, 2.0, 9.5)))(pkg.GazeHeat(6, 5, 0.25, 2.0))),
    ("查询是纯函数", lambda: (lambda h: (load(h, P10[:3]), closeg(h.grid(3.0), full(P10[:3], 6, 5, 0.25, 2.0, 3.0)), h.grid(3.0) == h.grid(3.0), closeg(h.grid(7.0), full(P10[:3], 6, 5, 0.25, 2.0, 7.0)), closeg(h.grid(0.5), full(P10[:3], 6, 5, 0.25, 2.0, 0.5)), closeg(h.grid(7.0), full(P10[:3], 6, 5, 0.25, 2.0, 7.0)))[1:] == (True, True, True, True, True))(pkg.GazeHeat(6, 5, 0.25, 2.0))),
    ("淘汰后与剩余点一致", lambda: (lambda h: (lambda live: (load(h, P10), h.prune(3.0) == 2, h.count() == 8, closeg(h.grid(3.0), full(live, 6, 5, 0.25, 2.0, 3.0)), closeg(h.grid(8.0), full(live, 6, 5, 0.25, 2.0, 8.0)), h.sweeps() == 1)[1:] == (True, True, True, True, True))([p for p in P10 if p[3] > 3.0]))(pkg.GazeHeat(6, 5, 0.25, 2.0))),
    ("淘汰边界与幂等", lambda: (lambda h: (h.add((0.5, 0.5, 0.0, 2.0)), h.add((0.2, 0.2, 0.0, 5.0)), h.prune(2.0), h.count(), h.prune(2.0), h.prune(5.0), h.count(), h.prune(99.0))[2:] == (1, 1, 0, 1, 0, 0))(pkg.GazeHeat(4, 4, 0.3, 1.0))),
    ("全部过期归零且平局有序", lambda: (lambda h: (load(h, P10), h.prune(9.6), h.count(), total(h.grid(9.0)), h.topk(4), h.sweeps())[2:] == (0, 0.0, [(0, 0, 0.0), (0, 1, 0.0), (0, 2, 0.0), (0, 3, 0.0)], 1))(pkg.GazeHeat(4, 4, 0.3, 1.0))),
    ("topk 与当前网格一致", lambda: (lambda h: (load(h, P10[:4]), top_ok(h, 4.0, 5), top_ok(h, 1.0, 3), h.prune(3.5) == 2, top_ok(h, 4.0, 5), top_ok(h, 4.0, 99), top_ok(h, 8.0, 2))[1:] == (True, True, True, True, True, True))(pkg.GazeHeat(5, 6, 0.3, 2.0))),
    ("topk 超量返回全部", lambda: (lambda h: (load(h, P10[:3]), (lambda top: len(top) == 20 and top[0][2] >= top[-1][2] and sorted((r, c) for r, c, v in top) == [(r, c) for r in range(5) for c in range(4)])(h.topk(100)))[1])(pkg.GazeHeat(4, 5, 0.3, 2.0))),
    ("时间平移不变", lambda: (lambda h: (load(h, [(0.2, 0.8, 10.0, 900.0), (0.7, 0.1, 7.0, 900.0)]), (lambda g: (lambda k: (load(k, [(0.2, 0.8, 510.0, 900.0), (0.7, 0.1, 507.0, 900.0)]), closeg(g, k.grid(504.0)))[1])(pkg.GazeHeat(4, 4, 0.25, 2.0)))(h.grid(4.0)))[1])(pkg.GazeHeat(4, 4, 0.25, 2.0))),
    ("衰减随时间单调", lambda: (lambda h: (load(h, P10[:4]), (lambda a: (lambda b: all(b[r][c] < a[r][c] for r in range(5) for c in range(4)) and a[0][0] > 0.0 and total(b) < total(a))(h.grid(6.0)))(h.grid(4.0)))[1])(pkg.GazeHeat(4, 5, 0.3, 1.0))),
    ("sweeps 恒为零", lambda: (lambda h: (load(h, P10), h.sweeps(), h.grid(9.0), h.sweeps(), h.prune(3.0), h.sweeps(), h.topk(2), h.sweeps(), h.add(P10[0]), h.sweeps())[1::2] == (1, 1, 1, 1, 1))(pkg.GazeHeat(6, 5, 0.25, 2.0))),
    ("尺寸与参数非法", lambda: etype(lambda: pkg.GazeHeat(6.0, 4, 0.3, 1.0)) is TypeError and etype(lambda: pkg.GazeHeat(6, True, 0.3, 1.0)) is TypeError and etype(lambda: pkg.GazeHeat(6, 4, "0.3", 1.0)) is TypeError and etype(lambda: pkg.GazeHeat(6, 4, 0.3, None)) is TypeError and etype(lambda: pkg.GazeHeat(0, 4, 0.3, 1.0)) is ValueError and etype(lambda: pkg.GazeHeat(6, -1, 0.3, 1.0)) is ValueError and etype(lambda: pkg.GazeHeat(6, 4, 0.0, 1.0)) is ValueError and etype(lambda: pkg.GazeHeat(6, 4, 0.3, 0.0)) is ValueError and etype(lambda: pkg.GazeHeat(6, 4, float("nan"), 1.0)) is ValueError and etype(lambda: pkg.GazeHeat(6, 4, 0.3, float("inf"))) is ValueError and etype(lambda: pkg.GazeHeat(6, 4, 0.3, 1.0).grid("1")) is TypeError and etype(lambda: pkg.GazeHeat(6, 4, 0.3, 1.0).prune(float("nan"))) is ValueError and etype(lambda: pkg.GazeHeat(6, 4, 0.3, 1.0).topk(0)) is ValueError and etype(lambda: pkg.GazeHeat(6, 4, 0.3, 1.0).topk(1.5)) is TypeError),
    ("点结构与取值非法", lambda: etype(lambda: pkg.GazeHeat(3, 3, 0.2, 1.0).add((0.1, 0.2))) is IndexError and etype(lambda: pkg.GazeHeat(3, 3, 0.2, 1.0).add((0.1, 0.2, 0.0, 5.0, 1.0))) is ValueError and etype(lambda: pkg.GazeHeat(3, 3, 0.2, 1.0).add(0.5)) is TypeError and etype(lambda: pkg.GazeHeat(3, 3, 0.2, 1.0).add(("0.1", 0.2, 0.0, 5.0))) is TypeError and etype(lambda: pkg.GazeHeat(3, 3, 0.2, 1.0).add((0.1, 0.2, 0.0, float("nan")))) is ValueError and etype(lambda: pkg.GazeHeat(3, 3, 0.2, 1.0).add((0.1, 0.2, 5.0, 1.0))) is ValueError and (lambda h: (h.add((1.4, -0.3, 0.0, 9.0)), closeg(h.grid(0.0), full([(1.0, 0.0, 0.0, 9.0)], 4, 4, 0.2, 1.0, 0.0)))[1])(pkg.GazeHeat(4, 4, 0.2, 1.0))),
    ("硬性能门槛", lambda: (lambda r: r[0] < 150.0 and r[1] == 400 and r[2] == 1)(timed(pkg.GazeHeat(24, 24, 0.2, 5.0), 400, 24, 24))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
