"""量化抖动与噪声整形（初始未实现，仅标准库）。"""


def quantize(samples, bits, dither):
    """一阶误差反馈加抖动量化，写满环形残差历史"""
    raise NotImplementedError


def snr(samples, out):
    """信噪比（分贝）"""
    raise NotImplementedError


def clamp(v, bits):
    """钳到可表示范围"""
    raise NotImplementedError


def writes():
    """最近一次量化的寄存器格写入次数"""
    raise NotImplementedError


def history():
    """最近一次量化的残差环形历史（时间序）"""
    raise NotImplementedError
