import math
import time

import pytest

import q25_rotbilinear as pkg


def etype(fn):
    try:
        fn()
    except BaseException as e:
        return type(e)
    return None


def rot90(img, n):
    return [img[c * n + (n - 1 - r)] for r in range(n) for c in range(n)]


def affine(w, h):
    return [3.0 * float(i % w) + 5.0 * float(i // w) + 2.0 for i in range(w * h)]


def lin_stats(w, h, angle):
    img = affine(w, h)
    out = pkg.rotate(img, w, h, angle, "zero")
    cx = (w - 1) / 2.0
    cy = (h - 1) / 2.0
    rad = math.radians(angle)
    cs = math.cos(rad)
    sn = math.sin(rad)
    n = 0
    worst = 0.0
    for y in range(h):
        for x in range(w):
            dx = x - cx
            dy = y - cy
            sx = cx + dx * cs - dy * sn
            sy = cy + dx * sn + dy * cs
            if 0.5 <= sx <= w - 1.5 and 0.5 <= sy <= h - 1.5:
                n += 1
                d = abs(out[y * w + x] - (3.0 * sx + 5.0 * sy + 2.0))
                if d > worst:
                    worst = d
    return n, worst


def within(img, out):
    lo = min(img)
    hi = max(img)
    return all(lo - 1e-12 <= v <= hi + 1e-12 for v in out)


def rot_ms():
    t = time.perf_counter()
    for _ in range(100):
        out = pkg.rotate(BIGIMG, BW, BW, 23.5, "clamp")
    return (time.perf_counter() - t) * 1000.0, 100, out


A4 = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0]
RAMP4 = [float(i) for i in range(16)]
ONES2 = [1.0, 1.0, 1.0, 1.0]
QUAD = [1.0, 2.0, 3.0, 4.0]
BW = 64
BIGIMG = affine(BW, BW)


CASES = [
    ("0 度与整周逐位恒等", lambda: pkg.rotate(A4, 4, 4, 0, "zero") == A4 and pkg.rotate([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], 3, 2, 0, "zero") == [1.0, 2.0, 3.0, 4.0, 5.0, 6.0] and pkg.rotate([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], 3, 2, 360, "zero") == [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]),
    ("90 度逐位置换", lambda: pkg.rotate(A4, 4, 4, 90, "zero") == rot90(A4, 4) and pkg.rotate(A4, 4, 4, 90, "clamp") == rot90(A4, 4)),
    ("180/270 与负角超周角", lambda: pkg.rotate(A4, 4, 4, 180, "zero") == rot90(rot90(A4, 4), 4) and pkg.rotate(A4, 4, 4, 270, "zero") == rot90(rot90(rot90(A4, 4), 4), 4) and pkg.rotate(A4, 4, 4, -90, "zero") == pkg.rotate(A4, 4, 4, 270, "zero") and pkg.rotate(A4, 4, 4, 450, "zero") == pkg.rotate(A4, 4, 4, 90, "zero") and pkg.rotate(A4, 4, 4, -180, "zero") == pkg.rotate(A4, 4, 4, 180, "zero")),
    ("2×2 图逐位置换", lambda: pkg.rotate(QUAD, 2, 2, 180, "zero") == [4.0, 3.0, 2.0, 1.0] and pkg.rotate(QUAD, 2, 2, 90, "zero") == rot90(QUAD, 2)),
    ("输出尺寸不变", lambda: len(pkg.rotate([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], 3, 2, 33, "zero")) == 6 and len(pkg.rotate(A4, 4, 4, 33, "clamp")) == 16),
    ("zero 归零与 clamp 常数", lambda: pkg.rotate(ONES2, 2, 2, 45, "zero")[0] == 0.0 and pkg.rotate([7.0] * 16, 4, 4, 37, "clamp") == [7.0] * 16),
    ("clamp 输出为凸组合", lambda: within(RAMP4, pkg.rotate(RAMP4, 4, 4, 20, "clamp")) and within(A4, pkg.rotate(A4, 4, 4, 71, "clamp")) and within(ONES2, pkg.rotate(ONES2, 2, 2, 45, "clamp"))),
    ("仿射图内点精确复现", lambda: lin_stats(6, 6, 20)[0] >= 12 and lin_stats(6, 6, 20)[1] <= 1e-12 and lin_stats(7, 5, 33)[1] <= 1e-12),
    ("整倍角两模式一致且非整倍角不同", lambda: pkg.rotate(A4, 4, 4, 90, "zero") == pkg.rotate(A4, 4, 4, 90, "clamp") and pkg.rotate(RAMP4, 4, 4, 20, "zero") != pkg.rotate(RAMP4, 4, 4, 20, "clamp")),
    ("逆角度精确值", lambda: pkg.inverse_of(90) == -90.0 and pkg.inverse_of(-90) == 90.0 and pkg.inverse_of(0) == 0.0 and pkg.inverse_of(180) == 180.0 and pkg.inverse_of(360) == 0.0 and math.copysign(1.0, pkg.inverse_of(360)) == 1.0),
    ("逆角度归一与逐位抵消", lambda: pkg.inverse_of(37.5) == -37.5 and pkg.inverse_of(400) == -40.0 and pkg.inverse_of(-400) == 40.0 and all(-180.0 < pkg.inverse_of(a) <= 180.0 for a in (37.5, 180.0, -180.0, 400.0, -400.0, 179.9))),
    ("缓存命中且重算计数为一", lambda: (pkg.rotate(A4, 4, 4, 33.0, "zero"), pkg.rotate(A4, 4, 4, 33.0, "zero"), pkg.recomputes(33.0), pkg.recomputes(393.0), pkg.recomputes(-327.0), pkg.recomputes(77.0))[2:] == (1, 1, 1, 0) and pkg.rotate(A4, 4, 4, 33.0, "zero") == pkg.rotate(A4, 4, 4, 393.0, "zero") and pkg.rotate(A4, 4, 4, 33.0, "clamp") != pkg.rotate(A4, 4, 4, 33.0, "zero")),
    ("类型错误可区分", lambda: etype(lambda: pkg.rotate(A4, 4.0, 4, 10, "zero")) is TypeError and etype(lambda: pkg.rotate(A4, 4, 4, 10, 1)) is TypeError and etype(lambda: pkg.rotate(["1"] + A4[1:], 4, 4, 10, "zero")) is TypeError and etype(lambda: pkg.inverse_of("1")) is TypeError),
    ("取值与索引错误", lambda: etype(lambda: pkg.rotate(A4, 0, 4, 10, "zero")) is ValueError and etype(lambda: pkg.rotate(A4, 4, 4, 10, "wrap")) is ValueError and etype(lambda: pkg.rotate([1.0, 2.0, 3.0], 4, 4, 10, "zero")) is IndexError and etype(lambda: pkg.rotate([1.0] * 17, 4, 4, 10, "zero")) is ValueError and etype(lambda: pkg.rotate(A4, 4, 4, float("inf"), "zero")) is ValueError),
    ("硬性能门槛六十四格一百帧", lambda: (lambda r: r[0] <= 200.0 and r[1] == 100 and len(r[2]) == 4096 and pkg.recomputes(23.5) == 1)(rot_ms())),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
