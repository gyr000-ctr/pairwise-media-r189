import math
import time

import pytest

import q25_dither as pkg


import random


def bad(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def seeded(seed, samples, bits, dither):
    random.seed(seed)
    return pkg.quantize(samples, bits, dither)


def maxerr(samples, out, bits):
    step = 1.0 / float(1 << (bits - 1))
    return max(abs(a - b) for a, b in zip(samples, out))


def ongrid(out, bits):
    step = 1.0 / float(1 << (bits - 1))
    return all(abs(v / step - round(v / step)) <= 1e-9 for v in out)


SINE = [0.9 * math.sin(0.37 * i) for i in range(48)]
RAMP = [-1.0 + 2.0 * i / 64.0 for i in range(65)]
MID4 = [-1.0 + 0.0625 + 0.125 * i for i in range(8)]


CASES = [
    ("零抖动可复现", lambda: seeded(1, SINE, 8, 0) == seeded(2, SINE, 8, 0)),
    ("零抖动逐点误差不超一格", lambda: maxerr(SINE, seeded(0, SINE, 8, 0), 8) <= 1.0 / 128.0 + 1e-12),
    ("零抖动累计误差不超半格", lambda: abs(sum(seeded(0, SINE, 8, 0)) - sum(SINE)) <= 0.5 / 128.0 + 1e-12),
    ("输出落在量化网格", lambda: ongrid(seeded(3, SINE, 8, 0.5), 8) and ongrid(seeded(3, RAMP, 6, 0.25), 6)),
    ("不同种子不同序列", lambda: seeded(1, MID4, 4, 1.0) != seeded(2, MID4, 4, 1.0)),
    ("抖动误差不超两格", lambda: maxerr(SINE, seeded(7, SINE, 8, 0.5), 8) <= 2.0 / 128.0 + 1e-12),
    ("同种子抖动可重放", lambda: seeded(5, SINE, 8, 0.5) == seeded(5, SINE, 8, 0.5)),
    ("clamp 两端", lambda: pkg.clamp(-3.0, 8) == -1.0 and pkg.clamp(3.0, 8) == 1.0 - 1.0 / 128.0),
    ("clamp 区间内幂等", lambda: pkg.clamp(0.25, 8) == 0.25 and pkg.clamp(-1.0, 4) == -1.0 and pkg.clamp(0.0, 2) == 0.0),
    ("越界样本先钳制", lambda: pkg.quantize([5.0, -5.0], 4, 0) == [0.875, -1.0]),
    ("无噪声信噪比为无穷", lambda: math.isinf(pkg.snr(SINE, list(SINE))) and pkg.snr(SINE, list(SINE)) > 0),
    ("信噪比数值定义", lambda: abs(pkg.snr([0.5], [0.25]) - 10.0 * math.log10(4.0)) <= 1e-9),
    ("位深越高信噪比越大", lambda: pkg.snr(SINE, seeded(0, SINE, 12, 0)) > pkg.snr(SINE, seeded(0, SINE, 8, 0)) + 10.0),
    ("空序列与非有限样本", lambda: pkg.quantize([], 8, 0) == [] and pkg.quantize([], 8, 0.5) == [] and bad(lambda: pkg.quantize([0.0, float("nan")], 8, 0)) and bad(lambda: pkg.quantize([float("inf")], 8, 0))),
    ("非法位深与非法抖动可区分", lambda: bad(lambda: pkg.quantize([0.0], 1, 0)) and bad(lambda: pkg.clamp(0.0, 17)) and bad(lambda: pkg.quantize([0.0], 8, -0.5)) and bad(lambda: pkg.quantize([0.0], 8, float("inf")))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
