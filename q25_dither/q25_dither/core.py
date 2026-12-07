"""量化抖动与噪声整形（初始未实现，仅标准库）。"""


def quantize(samples, bits, dither):
    """一阶误差反馈加抖动量化"""
    raise NotImplementedError


def snr(samples, out):
    """信噪比（分贝）"""
    raise NotImplementedError


def clamp(v, bits):
    """钳到可表示范围"""
    raise NotImplementedError
