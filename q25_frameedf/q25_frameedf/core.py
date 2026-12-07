"""帧预算调度（初始未实现，仅标准库）。"""


class FrameSched:
    """帧预算调度"""

    def __init__(self, budget):
        """构造：每帧预算，内部建立最小堆"""
        raise NotImplementedError

    def add(self, name, deadline, cost):
        """加入任务（名字唯一）并压入堆"""
        raise NotImplementedError

    def cancel(self, name):
        """惰性取消：只标记，不重建堆"""
        raise NotImplementedError

    def step(self):
        """推进一帧并返回执行名列表"""
        raise NotImplementedError

    def pending(self):
        """剩余任务名（按截止期）"""
        raise NotImplementedError

    def stats(self):
        """统计 ran/skipped/ticks"""
        raise NotImplementedError

    def rebuilds(self):
        """整堆重建次数（恒为 0）"""
        raise NotImplementedError
