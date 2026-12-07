import math
import time

import pytest

import q25_dither as pkg


import random


def etype(fn):
    try:
        fn()
    except BaseException as e:
        return type(e)
    return None


def seeded(seed, samples, bits, dither):
    random.seed(seed)
    return pkg.quantize(samples, bits, dither)


def two(seed):
    random.seed(seed)
    return random.random(), random.random()


def round_away(r):
    return math.floor(r + 0.5) if r >= 0.0 else math.ceil(r - 0.5)


def maxerr(samples, out, bits):
    step = 1.0 / float(1 << (bits - 1))
    return max(abs(a - b) for a, b in zip(samples, out))


def prefix_err(samples, out, bits):
    worst = 0.0
    acc = 0.0
    for a, b in zip(samples, out):
        acc += a - b
        worst = max(worst, abs(acc))
    return worst


def ongrid(out, bits):
    step = 1.0 / float(1 << (bits - 1))
    return all(v == round(v / step) * step for v in out)


def mean_first(seed_hi, x, bits, d):
    vals = []
    for s in range(seed_hi):
        random.seed(s)
        vals.append(pkg.quantize([x], bits, d)[0])
    return sum(vals) / float(len(vals))


SINE = [0.9 * math.sin(0.37 * i) for i in range(48)]
RAMP = [-1.0 + 2.0 * i / 64.0 for i in range(65)]
MID4 = [-1.0 + 0.0625 + 0.125 * i for i in range(8)]


CASES = [
    ("零抖动可复现", lambda: seeded(1, SINE, 8, 0) == seeded(2, SINE, 8, 0)),
    ("零抖动逐点误差不超一格", lambda: maxerr(SINE, seeded(0, SINE, 8, 0), 8) <= 1.0 / 128.0 + 1e-12 and maxerr(SINE, seeded(0, SINE, 4, 0), 4) <= 1.0 / 8.0 + 1e-12),
    ("任意前缀累计误差不超半格", lambda: prefix_err(SINE, seeded(0, SINE, 8, 0), 8) <= 0.5 / 128.0 + 1e-12 and prefix_err(SINE, seeded(0, SINE, 10, 0), 10) <= 0.5 / 512.0 + 1e-12),
    ("输出严格落网格", lambda: ongrid(seeded(3, SINE, 8, 0.5), 8) and ongrid(seeded(3, RAMP, 6, 0.25), 6) and ongrid(seeded(3, SINE, 2, 0), 2)),
    ("网格点输入逐位不变", lambda: all(pkg.quantize([k * 0.125], 4, 0)[0] == k * 0.125 for k in range(-8, 8))),
    ("半格平局向远离零取整", lambda: pkg.quantize([0.0625], 4, 0)[0] == 0.125 and pkg.quantize([-0.0625], 4, 0)[0] == -0.125),
    ("抖动误差不超两格", lambda: maxerr(SINE, seeded(7, SINE, 8, 0.5), 8) <= 2.0 / 128.0 + 1e-12 and maxerr(SINE, seeded(7, SINE, 10, 1.0), 10) <= 2.0 / 512.0 + 1e-12),
    ("同种子重放且异种子不同", lambda: seeded(5, SINE, 8, 0.5) == seeded(5, SINE, 8, 0.5) and seeded(1, MID4, 4, 1.0) != seeded(2, MID4, 4, 1.0)),
    ("抖动零均值", lambda: abs(mean_first(256, 0.31, 8, 1.0) - 0.31) <= 1.0 / 128.0),
    ("每样本恰取两次随机数", lambda: seeded(0, [0.0], 8, 1.0)[0] == round_away(two(0)[0] - two(0)[1]) * (1.0 / 128.0)),
    ("clamp 端点逐位", lambda: pkg.clamp(-3.0, 8) == -1.0 and pkg.clamp(3.0, 8) == 1.0 - 1.0 / 128.0 and pkg.clamp(1.0, 16) == 1.0 - 1.0 / 32768.0 and pkg.clamp(-2.0, 2) == -1.0),
    ("clamp 区间内幂等", lambda: pkg.clamp(0.25, 8) == 0.25 and pkg.clamp(pkg.clamp(0.3, 8), 8) == pkg.clamp(0.3, 8) and pkg.clamp(0.0, 2) == 0.0),
    ("越界样本先钳制", lambda: pkg.quantize([5.0, -5.0], 4, 0) == [0.875, -1.0]),
    ("snr 逐位精确且空序列合法", lambda: pkg.snr([0.5], [0.25]) == 10.0 * math.log10(4.0) and math.isinf(pkg.snr(SINE, list(SINE))) and pkg.snr(SINE, list(SINE)) > 0 and pkg.quantize([], 8, 0) == [] and pkg.quantize([], 2, 1.0) == []),
    ("四类异常可区分", lambda: etype(lambda: pkg.quantize([0.0], "8", 0)) is TypeError and etype(lambda: pkg.quantize([0.0], 1, 0)) is ValueError and etype(lambda: pkg.quantize(0.5, 8, 0)) is TypeError and etype(lambda: pkg.snr([0.5], [0.25, 0.0])) is IndexError and etype(lambda: pkg.quantize([0.0], 8, -1)) is ValueError),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
