"""自适应贝塞尔细分（初始未实现，仅标准库）。"""


def flatten(pts, tol):
    """用显式区间栈自适应细分成折线"""
    raise NotImplementedError


def length(pts, tol):
    """折线长度"""
    raise NotImplementedError


def point_at(pts, t):
    """按参数取点"""
    raise NotImplementedError


def stack_depth():
    """最近一次细分的区间栈峰值"""
    raise NotImplementedError
