"""注视点热力图在线增量与过期淘汰（初始未实现，仅标准库）。"""


class GazeHeat:
    """注视点热力图在线增量与过期淘汰"""

    def __init__(self, cols, rows, sigma, half_life):
        """建行列因子表"""
        raise NotImplementedError

    def add(self, point):
        """增量并入一个带过期时刻的注视点"""
        raise NotImplementedError

    def prune(self, t):
        """淘汰过期点并返回淘汰个数"""
        raise NotImplementedError

    def grid(self, t):
        """查询该时刻的热力网格"""
        raise NotImplementedError

    def topk(self, k):
        """当前网格的降序前 k 格"""
        raise NotImplementedError

    def sweeps(self):
        """最近一次变更的整网格扫描数"""
        raise NotImplementedError

    def count(self):
        """存活点数"""
        raise NotImplementedError
