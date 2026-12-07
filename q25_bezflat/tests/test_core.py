import math
import time

import pytest

import q25_bezflat as pkg


def etype(fn):
    try:
        fn()
    except BaseException as e:
        return type(e)
    return None


def dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def bez(pts, t):
    u = 1.0 - t
    return tuple(u * u * u * pts[0][k] + 3.0 * u * u * t * pts[1][k] + 3.0 * u * t * t * pts[2][k] + t * t * t * pts[3][k] for k in (0, 1))


def half(pts):
    a = ((pts[0][0] + pts[1][0]) / 2.0, (pts[0][1] + pts[1][1]) / 2.0)
    b = ((pts[1][0] + pts[2][0]) / 2.0, (pts[1][1] + pts[2][1]) / 2.0)
    c = ((pts[2][0] + pts[3][0]) / 2.0, (pts[2][1] + pts[3][1]) / 2.0)
    d = ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)
    e = ((b[0] + c[0]) / 2.0, (b[1] + c[1]) / 2.0)
    f = ((d[0] + e[0]) / 2.0, (d[1] + e[1]) / 2.0)
    return [pts[0], a, d, f]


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


def dev(pts, poly, n=240):
    worst = 0.0
    for i in range(n + 1):
        p = bez(pts, i / float(n))
        d = min(seg_dist(p, a, b) for a, b in zip(poly, poly[1:]))
        if d > worst:
            worst = d
    return worst


def poly_len(poly):
    total = 0.0
    for i in range(len(poly) - 1):
        total += math.hypot(poly[i + 1][0] - poly[i][0], poly[i + 1][1] - poly[i][1])
    return total


def dense_len(pts, n=2000):
    return sum(dist(bez(pts, i / float(n)), bez(pts, (i + 1) / float(n))) for i in range(n))


C = [(0.0, 0.0), (1.0, 2.0), (2.0, -1.0), (3.0, 1.0)]
SYM = [(0.0, 0.0), (1.0, 2.0), (3.0, 2.0), (4.0, 0.0)]
LINE = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)]


CASES = [
    ("端点逐位一致", lambda: pkg.flatten(C, 0.01)[0] == (0.0, 0.0) and pkg.flatten(C, 0.01)[-1] == (3.0, 1.0)),
    ("直线零细分且长度精确", lambda: pkg.flatten(LINE, 0.01) == [(0.0, 0.0), (3.0, 0.0)] and pkg.length(LINE, 0.01) == 3.0),
    ("判据满足即停", lambda: pkg.flatten(SYM, 100.0) == [SYM[0], SYM[3]] and pkg.length(SYM, 100.0) == 4.0),
    ("最小细分点数 9", lambda: len(pkg.flatten(C, 0.05)) == 9 and pkg.flatten(C, 0.05)[4] == (1.5, 0.5)),
    ("最小细分点数 29", lambda: len(pkg.flatten(C, 0.005)) == 29 and len(pkg.flatten(C, 0.01)) == 23),
    ("半边结果为整体前缀", lambda: pkg.flatten(half(C), 0.05) == pkg.flatten(C, 0.05)[:5] and len(pkg.flatten(half(C), 0.05)) == 5),
    ("偏差不超容差", lambda: dev(C, pkg.flatten(C, 0.01)) <= 0.01 + 1e-12),
    ("偏差与点数同时成立", lambda: dev(C, pkg.flatten(C, 0.005)) <= 0.005 + 1e-12 and len(pkg.flatten(C, 0.005)) == 29),
    ("长度逐位等于段长和", lambda: pkg.length(C, 0.05) == poly_len(pkg.flatten(C, 0.05)) and pkg.length(C, 0.005) == poly_len(pkg.flatten(C, 0.005))),
    ("长度与密采样一致", lambda: abs(pkg.length(C, 1e-3) - dense_len(C)) <= 1e-3),
    ("点数随容差单调不减", lambda: len(pkg.flatten(C, 0.05)) < len(pkg.flatten(C, 0.01)) < len(pkg.flatten(C, 0.005))),
    ("参数求值逐位", lambda: pkg.point_at(C, 0.0) == C[0] and pkg.point_at(C, 1.0) == C[3] and pkg.point_at(C, 0.5) == bez(C, 0.5) and pkg.point_at(C, 0.25) == bez(C, 0.25) and pkg.point_at(C, 0.75) == bez(C, 0.75)),
    ("对称曲线中点", lambda: pkg.point_at(SYM, 0.5) == (2.0, 1.5)),
    ("退化曲线", lambda: pkg.flatten([(2.0, 2.0)] * 4, 1e-6) == [(2.0, 2.0), (2.0, 2.0)] and pkg.length([(2.0, 2.0)] * 4, 1e-6) == 0.0),
    ("三类异常可区分", lambda: etype(lambda: pkg.flatten(C, "0.1")) is TypeError and etype(lambda: pkg.flatten([(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, float("nan"))], 0.1)) is ValueError and etype(lambda: pkg.flatten([(0.0,), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)], 0.1)) is IndexError and etype(lambda: pkg.point_at(C, 1.5)) is ValueError and etype(lambda: pkg.flatten([(0.0, 0.0)], 0.1)) is ValueError),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
