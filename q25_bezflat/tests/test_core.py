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


def mid(a, b):
    return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)


def line_dist(p, a, b):
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    l2 = dx * dx + dy * dy
    if l2 <= 0.0:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    return abs(dx * (p[1] - a[1]) - dy * (p[0] - a[0])) / math.sqrt(l2)


def rec(pts, tol):
    out = [pts[0]]

    def walk(p0, p1, p2, p3, depth):
        if line_dist(p1, p0, p3) <= tol and line_dist(p2, p0, p3) <= tol:
            out.append(p3)
            return
        if depth >= 30:
            out.append(p3)
            return
        a = mid(p0, p1)
        b = mid(p1, p2)
        c = mid(p2, p3)
        d = mid(a, b)
        e = mid(b, c)
        f = mid(d, e)
        walk(p0, a, d, f, depth + 1)
        walk(f, e, c, p3, depth + 1)

    walk(pts[0], pts[1], pts[2], pts[3], 0)
    return out


def seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx = bx - ax
    dy = by - ay
    l2 = dx * dx + dy * dy
    if l2 <= 0.0:
        return dist(p, a)
    t = ((p[0] - ax) * dx + (p[1] - ay) * dy) / l2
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


def bez_ms():
    t = time.perf_counter()
    poly = pkg.flatten(C, 1e-9)
    return (time.perf_counter() - t) * 1000.0, len(poly)


C = [(0.0, 0.0), (1.0, 2.0), (2.0, -1.0), (3.0, 1.0)]
SYM = [(0.0, 0.0), (1.0, 2.0), (3.0, 2.0), (4.0, 0.0)]
LINE = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)]
NC9 = len(rec(C, 1e-9))


CASES = [
    ("端点与直线零细分", lambda: pkg.flatten(C, 0.01)[0] == (0.0, 0.0) and pkg.flatten(C, 0.01)[-1] == (3.0, 1.0) and pkg.flatten(LINE, 0.01) == [(0.0, 0.0), (3.0, 0.0)] and pkg.length(LINE, 0.01) == 3.0),
    ("判据满足即停", lambda: pkg.flatten(SYM, 100.0) == [SYM[0], SYM[3]] and pkg.length(SYM, 100.0) == 4.0),
    ("顶点数恰为 9/23/29", lambda: len(pkg.flatten(C, 0.05)) == 9 and pkg.flatten(C, 0.05)[4] == (1.5, 0.5) and len(pkg.flatten(C, 0.01)) == 23 and len(pkg.flatten(C, 0.005)) == 29),
    ("半边结果为整体前缀", lambda: pkg.flatten(half(C), 0.05) == pkg.flatten(C, 0.05)[:5] and len(pkg.flatten(half(C), 0.05)) == 5),
    ("偏差不超容差", lambda: dev(C, pkg.flatten(C, 0.01)) <= 0.01 + 1e-12 and dev(C, pkg.flatten(C, 0.005)) <= 0.005 + 1e-12),
    ("长度逐位等于段长和", lambda: pkg.length(C, 0.05) == poly_len(pkg.flatten(C, 0.05)) and pkg.length(C, 0.005) == poly_len(pkg.flatten(C, 0.005))),
    ("长度与密采样一致", lambda: abs(pkg.length(C, 1e-3) - dense_len(C)) <= 1e-3),
    ("点数随容差单调不减", lambda: len(pkg.flatten(C, 0.05)) < len(pkg.flatten(C, 0.01)) < len(pkg.flatten(C, 0.005))),
    ("参数求值逐位", lambda: pkg.point_at(C, 0.0) == C[0] and pkg.point_at(C, 1.0) == C[3] and pkg.point_at(C, 0.5) == bez(C, 0.5) and pkg.point_at(C, 0.25) == bez(C, 0.25) and pkg.point_at(C, 0.75) == bez(C, 0.75)),
    ("退化曲线与对称中点", lambda: pkg.flatten([(2.0, 2.0)] * 4, 1e-6) == [(2.0, 2.0), (2.0, 2.0)] and pkg.length([(2.0, 2.0)] * 4, 1e-6) == 0.0 and pkg.point_at(SYM, 0.5) == (2.0, 1.5)),
    ("与递归版逐点一致", lambda: all(pkg.flatten(q, t) == rec(q, t) for q, t in ((C, 0.05), (C, 0.005), (C, 1e-3), (SYM, 0.02), (LINE, 1e-9), ([(2.0, 2.0)] * 4, 1e-6)))),
    ("显式栈深度峰值受限", lambda: (pkg.flatten(C, 1e-7), pkg.stack_depth())[1] <= 32 and (pkg.flatten(C, 1e-7), pkg.stack_depth())[1] >= 2 and (pkg.flatten(LINE, 0.01), pkg.stack_depth()) == ([(0.0, 0.0), (3.0, 0.0)], 1)),
    ("深细分仍与递归一致", lambda: len(pkg.flatten(C, 1e-7)) > 5000 and pkg.flatten(C, 1e-7) == rec(C, 1e-7) and (pkg.flatten(C, 1e-7), pkg.stack_depth())[1] <= 32),
    ("四类异常可区分", lambda: etype(lambda: pkg.flatten(C, "0.1")) is TypeError and etype(lambda: pkg.flatten([(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, float("nan"))], 0.1)) is ValueError and etype(lambda: pkg.flatten([(0.0,), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)], 0.1)) is IndexError and etype(lambda: pkg.point_at(C, 1.5)) is ValueError and etype(lambda: pkg.flatten([(0.0, 0.0)], 0.1)) is ValueError),
    ("硬性能门槛五万七千顶点", lambda: (lambda r: r[0] <= 130.0 and r[1] == NC9)(bez_ms())),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
