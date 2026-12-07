"""注视点热力图分箱（初始未实现，仅标准库）。"""


def accumulate(points, cols, rows, sigma):
    """可分离行/列核累加成网格"""
    raise NotImplementedError


def peak(grid):
    """最大格坐标"""
    raise NotImplementedError


def normalize(grid):
    """归一化到总和为一"""
    raise NotImplementedError


def cell_updates():
    """最近一次累加的行列更新次数"""
    raise NotImplementedError
