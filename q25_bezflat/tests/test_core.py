import math
import time

import pytest

import q25_bezflat as pkg


def bad(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def close(a, b, eps=1e-9):
    return len(a) == len(b) and all(abs(x - y) <= eps for x, y in zip(a, b))


def dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def bez(pts, t):
    u = 1.0 - t
    return tuple(u * u * u * pts[0][k] + 3.0 * u * u * t * pts[1][k] + 3.0 * u * t * t * pts[2][k] + t * t * t * pts[3][k] for k in (0, 1))


def seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx = bx - ax
    dy = by - ay
    L2 = dx * dx + dy * dy
    if L2 <= 0.0:
        return dist(p, a)
    t = ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2
    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
    return dist(p, (ax + t * dx, ay + t * dy))


def dev(pts, poly, n=121):
    worst = 0.0
    for i in range(n + 1):
        p = bez(pts, i / float(n))
        d = min(seg_dist(p, a, b) for a, b in zip(poly, poly[1:]))
        if d > worst:
            worst = d
    return worst


def dense_len(pts, n=2000):
    return sum(dist(bez(pts, i / float(n)), bez(pts, (i + 1) / float(n))) for i in range(n))


C = [(0.0, 0.0), (1.0, 2.0), (2.0, -1.0), (3.0, 1.0)]
SYM = [(0.0, 0.0), (1.0, 2.0), (3.0, 2.0), (4.0, 0.0)]
LINE = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)]


CASES = [
    ("端点精确", lambda: pkg.flatten(C, 0.01)[0] == (0.0, 0.0) and pkg.flatten(C, 0.01)[-1] == (3.0, 1.0)),
    ("直线不细分", lambda: pkg.flatten(LINE, 0.01) == [(0.0, 0.0), (3.0, 0.0)]),
    ("偏差不超容差一", lambda: dev(C, pkg.flatten(C, 0.05)) <= 0.05 + 1e-12),
    ("偏差不超容差二", lambda: dev(C, pkg.flatten(C, 0.005)) <= 0.005 + 1e-12),
    ("容差越小点越多", lambda: len(pkg.flatten(C, 0.001)) > len(pkg.flatten(C, 0.05))),
    ("直线长度精确", lambda: abs(pkg.length(LINE, 0.01) - 3.0) <= 1e-9),
    ("长度不小于弦长", lambda: pkg.length(C, 0.01) >= dist(C[0], C[3]) - 1e-9),
    ("长度随容差收敛", lambda: abs(pkg.length(C, 1e-4) - pkg.length(C, 1e-6)) <= 1e-3),
    ("长度与密采样一致", lambda: abs(pkg.length(C, 1e-5) - dense_len(C)) <= 1e-3),
    ("参数取端点", lambda: pkg.point_at(C, 0.0) == (0.0, 0.0) and pkg.point_at(C, 1.0) == (3.0, 1.0)),
    ("参数与伯恩斯坦一致", lambda: close(pkg.point_at(C, 0.25), bez(C, 0.25))),
    ("对称曲线中点", lambda: close(pkg.point_at(SYM, 0.5), (2.0, 1.5))),
    ("退化曲线", lambda: pkg.flatten([(2.0, 2.0), (2.0, 2.0), (2.0, 2.0), (2.0, 2.0)], 0.01) == [(2.0, 2.0), (2.0, 2.0)] and pkg.length([(2.0, 2.0), (2.0, 2.0), (2.0, 2.0), (2.0, 2.0)], 0.01) == 0.0),
    ("容差非正报错", lambda: bad(lambda: pkg.flatten(C, 0.0)) and bad(lambda: pkg.flatten(C, -0.5)) and bad(lambda: pkg.length(C, 0.0))),
    ("非法控制点与非法参数可区分", lambda: bad(lambda: pkg.flatten([(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)], 0.1)) and bad(lambda: pkg.flatten([(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, float("nan"))], 0.1)) and bad(lambda: pkg.point_at(C, 1.5)) and bad(lambda: pkg.point_at([(0.0, 0.0)], 0.5))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
