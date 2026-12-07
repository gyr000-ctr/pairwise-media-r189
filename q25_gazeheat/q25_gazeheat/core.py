"""注视点热力图时间衰减与 Top-K（初始未实现，仅标准库）。"""


def accumulate(points, cols, rows, sigma, half_life):
    """带时间衰减的可分离核累加"""
    raise NotImplementedError


def topk(grid, k):
    """按值降序取前 k 格"""
    raise NotImplementedError


def sweeps():
    """最近一次积累的整网格扫描次数"""
    raise NotImplementedError
