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


def simulate(xs, bits, hist):
    step = 1.0 / float(1 << (bits - 1))
    half = step * 0.5
    nlev = 1 << (bits - 1)
    hik = nlev - 1
    hi = 1.0 - step
    err = 0.0
    outs = []
    errs = []
    for v in xs:
        x = -1.0 if v < -1.0 else (hi if v > hi else v)
        y = x + err
        k = round_away(y / step)
        k = -nlev if k < -nlev else (hik if k > hik else k)
        q = k * step
        outs.append(q)
        err = y - q
        err = half if err > half else (-half if err < -half else err)
        errs.append(err)
    return outs, errs[-hist:]


def timed(fn):
    t = time.perf_counter()
    out = fn()
    return (time.perf_counter() - t) * 1000.0, out


SINE = [0.9 * math.sin(0.37 * i) for i in range(48)]
RAMP = [-1.0 + 2.0 * i / 64.0 for i in range(65)]
MID4 = [-1.0 + 0.0625 + 0.125 * i for i in range(8)]
SMALL = simulate([0.3, 0.1], 4, 1024)
S2000 = [0.8 * math.sin(0.013 * i) + 0.1 * math.cos(0.31 * i) for i in range(2000)]
SIM2000 = simulate(S2000, 8, 1024)
BIG = [0.9 * math.sin(0.0007 * i) for i in range(200000)]


CASES = [
    ("零抖动可复现且逐点误差不超一格", lambda: seeded(1, SINE, 8, 0) == seeded(2, SINE, 8, 0) and maxerr(SINE, seeded(1, SINE, 8, 0), 8) <= 1.0 / 128.0 + 1e-12 and maxerr(SINE, seeded(1, SINE, 4, 0), 4) <= 1.0 / 8.0 + 1e-12),
    ("任意前缀累计误差不超半格", lambda: prefix_err(SINE, seeded(1, SINE, 8, 0), 8) <= 0.5 / 128.0 + 1e-12 and prefix_err(SINE, seeded(1, SINE, 10, 0), 10) <= 0.5 / 512.0 + 1e-12 and prefix_err(RAMP[:64], seeded(1, RAMP[:64], 6, 0), 6) <= 0.5 / 32.0 + 1e-12),
    ("输出落网格且半格平局远离零", lambda: ongrid(seeded(3, SINE, 8, 0.5), 8) and ongrid(seeded(3, RAMP, 6, 0.25), 6) and pkg.quantize([0.0625], 4, 0)[0] == 0.125 and pkg.quantize([-0.0625], 4, 0)[0] == -0.125),
    ("网格点输入逐位不变", lambda: all(pkg.quantize([k * 0.125], 4, 0)[0] == k * 0.125 for k in range(-8, 8))),
    ("抖动误差不超两格且种子可区分", lambda: maxerr(SINE, seeded(7, SINE, 8, 0.5), 8) <= 2.0 / 128.0 + 1e-12 and maxerr(SINE, seeded(7, SINE, 10, 1.0), 10) <= 2.0 / 512.0 + 1e-12 and seeded(5, SINE, 8, 0.5) == seeded(5, SINE, 8, 0.5) and seeded(1, MID4, 4, 1.0) != seeded(2, MID4, 4, 1.0)),
    ("抖动零均值", lambda: abs(mean_first(256, 0.31, 8, 1.0) - 0.31) <= 1.0 / 128.0),
    ("每样本恰取两次随机数", lambda: seeded(0, [0.0], 8, 1.0)[0] == round_away(two(0)[0] - two(0)[1]) * (1.0 / 128.0)),
    ("clamp 端点幂等与越界钳制", lambda: pkg.clamp(-3.0, 8) == -1.0 and pkg.clamp(3.0, 8) == 1.0 - 1.0 / 128.0 and pkg.clamp(1.0, 16) == 1.0 - 1.0 / 32768.0 and pkg.clamp(pkg.clamp(0.3, 8), 8) == pkg.clamp(0.3, 8) and pkg.quantize([5.0, -5.0], 4, 0) == [0.875, -1.0]),
    ("snr 逐位无穷与空序列", lambda: pkg.snr([0.5], [0.25]) == 10.0 * math.log10(4.0) and math.isinf(pkg.snr(SINE, list(SINE))) and pkg.snr(SINE, list(SINE)) > 0 and pkg.quantize([], 8, 0) == [] and pkg.quantize([], 2, 1.0) == []),
    ("写入格数恰为样本数", lambda: (pkg.quantize([], 8, 0), pkg.writes(), len(pkg.quantize(SINE, 8, 0.5)), pkg.writes()) == ([], 0, 48, 48)),
    ("残差历史按时间序且钳半格", lambda: (pkg.quantize([0.3, 0.1], 4, 0), pkg.writes(), pkg.history()) == (SMALL[0], 2, SMALL[1])),
    ("历史窗口上限一千零二十四", lambda: (pkg.quantize(S2000, 8, 0), pkg.writes(), pkg.history()) == (SIM2000[0], 2000, SIM2000[1])),
    ("位深 2 与 16 边界", lambda: ongrid(pkg.quantize(SINE, 2, 0), 2) and ongrid(pkg.quantize(SINE, 16, 0), 16) and max(pkg.quantize(SINE, 2, 0)) <= 0.5 and min(pkg.quantize(SINE, 2, 0)) >= -1.0 and len(pkg.quantize(SINE, 16, 0.5)) == 48),
    ("四类异常可区分", lambda: etype(lambda: pkg.quantize([0.0], "8", 0)) is TypeError and etype(lambda: pkg.quantize([0.0], 1, 0)) is ValueError and etype(lambda: pkg.quantize(0.5, 8, 0)) is TypeError and etype(lambda: pkg.snr([0.5], [0.25, 0.0])) is IndexError and etype(lambda: pkg.quantize([0.0], 8, -1)) is ValueError and etype(lambda: pkg.quantize([float("inf")], 8, 0)) is ValueError),
    ("硬性能门槛二十万样本", lambda: (lambda r: r[0] <= 150.0 and len(r[1]) == 200000 and pkg.writes() == 200000)(timed(lambda: pkg.quantize(BIG, 8, 0.5)))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
