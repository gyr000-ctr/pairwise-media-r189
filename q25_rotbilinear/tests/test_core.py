import math
import time

import pytest

import q25_rotbilinear as pkg


def bad(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def close_lists(a, b, eps=1e-9):
    return len(a) == len(b) and all(abs(x - y) <= eps for x, y in zip(a, b))


def rot90(img, n):
    return [img[c * n + (n - 1 - r)] for r in range(n) for c in range(n)]


A4 = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0]
RAMP4 = [float(i) for i in range(16)]
ONES2 = [1.0, 1.0, 1.0, 1.0]
QUAD = [1.0, 2.0, 3.0, 4.0]


CASES = [
    ("0 度逐位恒等", lambda: pkg.rotate(A4, 4, 4, 0, "zero") == A4),
    ("90 度等于转置反行", lambda: close_lists(pkg.rotate(A4, 4, 4, 90, "zero"), rot90(A4, 4))),
    ("180 度等于两次 90 度", lambda: close_lists(pkg.rotate(A4, 4, 4, 180, "zero"), rot90(rot90(A4, 4), 4))),
    ("360 度整周恒等", lambda: close_lists(pkg.rotate(A4, 4, 4, 360, "zero"), A4)),
    ("2×2 图 180 度反转", lambda: close_lists(pkg.rotate(QUAD, 2, 2, 180, "zero"), [4.0, 3.0, 2.0, 1.0])),
    ("输出尺寸不变", lambda: len(pkg.rotate([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], 3, 2, 33, "zero")) == 6),
    ("zero 模式角外归零", lambda: pkg.rotate(ONES2, 2, 2, 45, "zero")[0] == 0.0),
    ("clamp 模式角外钳制", lambda: close_lists(pkg.rotate(ONES2, 2, 2, 45, "clamp"), ONES2)),
    ("两模式结果不同", lambda: pkg.rotate(RAMP4, 4, 4, 20, "zero") != pkg.rotate(RAMP4, 4, 4, 20, "clamp")),
    ("常数图旋转不变", lambda: close_lists(pkg.rotate([7.0] * 16, 4, 4, 37, "clamp"), [7.0] * 16)),
    ("逆角度基本值", lambda: pkg.inverse_of(90) == -90 and pkg.inverse_of(-90) == 90 and pkg.inverse_of(0) == 0),
    ("逆角度归一化", lambda: abs(pkg.inverse_of(400) + 40.0) <= 1e-9 and abs(pkg.inverse_of(180) - 180.0) <= 1e-9),
    ("逆角度成对抵消", lambda: abs(pkg.inverse_of(37.5) + 37.5) <= 1e-9 and abs((123.5 + pkg.inverse_of(123.5)) % 360.0) <= 1e-9),
    ("非法 mode 与非正尺寸可区分", lambda: bad(lambda: pkg.rotate(A4, 4, 4, 10, "wrap")) and bad(lambda: pkg.rotate(A4, 0, 4, 10, "zero")) and bad(lambda: pkg.rotate(A4, 4, -1, 10, "clamp"))),
    ("非法像素与长度不符可区分", lambda: bad(lambda: pkg.rotate([1.0, 2.0, 3.0], 4, 4, 10, "zero")) and bad(lambda: pkg.rotate([1.0, 2.0, float("nan")] + RAMP4[3:], 4, 4, 10, "zero")) and bad(lambda: pkg.rotate(A4, 4, 4, float("inf"), "zero"))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
