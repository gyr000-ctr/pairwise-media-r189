"""量化抖动与噪声整形（一阶误差反馈 + 残差环形历史 + TPDF 抖动，仅标准库）。"""

import math
import random

_RING_SIZE = 1024

# 最近一次 quantize 的寄存器状态
_writes = 0
_history = []


def _check_bits(bits):
    # bool 是 int 的子类，但位深必须是“真正的”整数
    if isinstance(bits, bool) or not isinstance(bits, int):
        raise TypeError("bits must be an integer")
    if bits < 2 or bits > 32:
        raise ValueError("bits out of supported range [2, 32]")


def clamp(v, bits):
    """钳到可表示范围：[-1, 1 - step]。"""
    _check_bits(bits)
    step = 1.0 / float(1 << (bits - 1))
    hi = 1.0 - step
    if v < -1.0:
        return -1.0
    if v > hi:
        return hi
    return v


def quantize(samples, bits, dither):
    """一阶误差反馈加 TPDF 抖动量化，并写满环形残差历史。"""
    global _writes, _history

    _check_bits(bits)
    if isinstance(samples, (str, bytes, bytearray)) or not hasattr(samples, "__iter__"):
        raise TypeError("samples must be an iterable sequence of numbers")
    if dither < 0:
        raise ValueError("dither must be non-negative")

    nlev = 1 << (bits - 1)
    step = 1.0 / float(nlev)
    half = step * 0.5
    hi = 1.0 - step
    hik = nlev - 1

    floor = math.floor
    ceil = math.ceil
    isfinite = math.isfinite
    rnd = random.random

    ring = [0.0] * _RING_SIZE
    pos = 0
    err = 0.0
    out = []
    n = 0

    if dither:
        d = float(dither)
        for v in samples:
            if not isfinite(v):
                raise ValueError("samples must be finite numbers")
            if v < -1.0:
                x = -1.0
            elif v > hi:
                x = hi
            else:
                x = v
            # TPDF 抖动：两个均匀分布之差，每样本恰取两次全局随机数
            r = (x + err) / step + d * (rnd() - rnd())
            if r >= 0.0:
                k = floor(r + 0.5)
            else:
                k = ceil(r - 0.5)
            if k > hik:
                k = hik
            elif k < -nlev:
                k = -nlev
            q = k * step
            out.append(q)
            # 一阶误差反馈，残差钳到半格
            err = x + err - q
            if err > half:
                err = half
            elif err < -half:
                err = -half
            ring[pos] = err
            pos += 1
            if pos == _RING_SIZE:
                pos = 0
            n += 1
    else:
        for v in samples:
            if not isfinite(v):
                raise ValueError("samples must be finite numbers")
            if v < -1.0:
                x = -1.0
            elif v > hi:
                x = hi
            else:
                x = v
            y = x + err
            r = y / step
            if r >= 0.0:
                k = floor(r + 0.5)
            else:
                k = ceil(r - 0.5)
            if k > hik:
                k = hik
            elif k < -nlev:
                k = -nlev
            q = k * step
            out.append(q)
            err = y - q
            if err > half:
                err = half
            elif err < -half:
                err = -half
            ring[pos] = err
            pos += 1
            if pos == _RING_SIZE:
                pos = 0
            n += 1

    if n <= _RING_SIZE:
        hist = ring[:n]
    else:
        # 环形回绕后按时间序还原最近 _RING_SIZE 条
        hist = ring[pos:] + ring[:pos]

    _writes = n
    _history = hist
    return out


def snr(samples, out):
    """信噪比（分贝）：10*log10(信号能量 / 噪声能量)，无噪声返回 +inf。"""
    if len(samples) != len(out):
        raise IndexError("samples and out must have equal length")
    signal = 0.0
    noise = 0.0
    for x, y in zip(samples, out):
        d = x - y
        signal += x * x
        noise += d * d
    if noise == 0.0:
        return float("inf")
    return 10.0 * math.log10(signal / noise)


def writes():
    """最近一次量化的寄存器格写入次数（恰等于样本数）。"""
    return _writes


def history():
    """最近一次量化的残差环形历史（时间序，最多 1024 条）。"""
    return list(_history)
