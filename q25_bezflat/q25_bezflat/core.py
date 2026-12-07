"""自适应贝塞尔细分（平坦度判据 + 显式区间栈 + 参数求值）。

仅使用 Python 标准库。细分结果与 tests/test_core.py 中的递归参考
实现 rec() 逐点一致：相同的 de Casteljau 二分运算顺序、相同的内控制点
到首末弦距离判据、相同的 depth >= 30 截断，只是把递归换成显式区间栈。
"""

import math
from collections.abc import Sequence

# 最近一次 flatten() 调用中区间栈内区间数的峰值
_peak = 0


def _check_pts(pts):
    """控制点结构校验。

    - 非序列（或字符串/字节串）-> TypeError
    - 控制点数量不是 4 -> ValueError
    - 分量不足（点缺少 x/y）-> IndexError（由索引自然抛出）
    - 分量非有限 -> ValueError
    """
    if not isinstance(pts, Sequence) or isinstance(pts, (str, bytes, bytearray)):
        raise TypeError("pts must be a sequence of 4 control points")
    if len(pts) != 4:
        raise ValueError("pts must contain exactly 4 control points")
    for p in pts:
        # 分量不足时 p[1] 自然抛 IndexError
        if not math.isfinite(p[0]) or not math.isfinite(p[1]):
            raise ValueError("control point components must be finite")


def flatten(pts, tol):
    """用显式区间栈把三次贝塞尔曲线自适应细分成折线。

    判据：两个内控制点到首末弦的距离都不超过 tol 即停，否则在参数中点
    二分（de Casteljau）。depth 达到 30 强制停止，与递归版一致。
    """
    global _peak

    _check_pts(pts)
    # 字符串等非数值 tol 在此自然抛 TypeError；非正/非有限抛 ValueError
    if tol <= 0.0:
        raise ValueError("tol must be positive")
    if not math.isfinite(tol):
        raise ValueError("tol must be finite")

    x0, y0 = pts[0][0], pts[0][1]
    x1, y1 = pts[1][0], pts[1][1]
    x2, y2 = pts[2][0], pts[2][1]
    x3, y3 = pts[3][0], pts[3][1]

    out = [(x0, y0)]
    # 栈元素为扁平 9 元组：(p0x, p0y, p1x, p1y, p2x, p2y, p3x, p3y, depth)
    stack = [(x0, y0, x1, y1, x2, y2, x3, y3, 0)]
    peak = 1
    sqrt = math.sqrt

    while stack:
        x0, y0, x1, y1, x2, y2, x3, y3, depth = stack.pop()

        # 首末弦
        dx = x3 - x0
        dy = y3 - y0
        l2 = dx * dx + dy * dy

        if l2 <= 0.0:
            # 首末重合：退化为到 p0 的距离，与参考 line_dist 完全一致
            flat = (
                math.hypot(x1 - x0, y1 - y0) <= tol
                and math.hypot(x2 - x0, y2 - y0) <= tol
            )
        else:
            s = sqrt(l2)
            # 与递归版相同的距离表达式、相同的短路顺序
            d1 = abs(dx * (y1 - y0) - dy * (x1 - x0)) / s
            if d1 <= tol:
                d2 = abs(dx * (y2 - y0) - dy * (x2 - x0)) / s
                flat = d2 <= tol
            else:
                flat = False

        if flat or depth >= 30:
            out.append((x3, y3))
            continue

        # de Casteljau 二分，运算顺序与递归版的 mid() 链完全一致
        ax = (x0 + x1) / 2.0
        ay = (y0 + y1) / 2.0
        bx = (x1 + x2) / 2.0
        by = (y1 + y2) / 2.0
        cx = (x2 + x3) / 2.0
        cy = (y2 + y3) / 2.0
        ddx = (ax + bx) / 2.0
        ddy = (ay + by) / 2.0
        ex = (bx + cx) / 2.0
        ey = (by + cy) / 2.0
        fx = (ddx + ex) / 2.0
        fy = (ddy + ey) / 2.0
        nd = depth + 1

        # 先压右半再压左半，保证左半先出栈，叶节点按参数递增排列
        stack.append((fx, fy, ex, ey, cx, cy, x3, y3, nd))
        stack.append((x0, y0, ax, ay, ddx, ddy, fx, fy, nd))
        n = len(stack)
        if n > peak:
            peak = n

    _peak = peak
    return out


def length(pts, tol):
    """折线长度：逐段 hypot 求和（与 flatten 出的折线段长和逐位一致）。"""
    poly = flatten(pts, tol)
    total = 0.0
    for i in range(len(poly) - 1):
        total += math.hypot(
            poly[i + 1][0] - poly[i][0],
            poly[i + 1][1] - poly[i][1],
        )
    return total


def point_at(pts, t):
    """按参数 t ∈ [0, 1] 求三次贝塞尔曲线上的点。"""
    _check_pts(pts)
    if not (0.0 <= t <= 1.0):
        raise ValueError("t must be within [0.0, 1.0]")

    x0, y0 = pts[0][0], pts[0][1]
    x1, y1 = pts[1][0], pts[1][1]
    x2, y2 = pts[2][0], pts[2][1]
    x3, y3 = pts[3][0], pts[3][1]

    u = 1.0 - t
    uu = u * u
    tt = t * t
    # 算术结构与测试参考 bez() 完全一致，保证逐位相等
    return (
        u * uu * x0 + 3.0 * uu * t * x1 + 3.0 * u * tt * x2 + tt * t * x3,
        u * uu * y0 + 3.0 * uu * t * y1 + 3.0 * u * tt * y2 + tt * t * y3,
    )


def stack_depth():
    """返回最近一次细分栈内区间数的峰值。"""
    return _peak
