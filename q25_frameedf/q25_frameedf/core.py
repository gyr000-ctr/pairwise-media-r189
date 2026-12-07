"""帧预算调度：截止期最小堆 + 惰性删除 + 预算裁剪（仅使用 Python 标准库）。

调度规则
--------
* 任务始终存放在按 ``(deadline, 插入序号)`` 排序的最小堆中，同 deadline
  严格按 ``add`` 调用顺序执行。
* 每帧从堆顶依次取任务，累计代价；代价比较带 ``1e-9`` 容差。
* 某个已执行任务之后第一个放不下的任务，连同它后面的所有任务整体顺延到
  下一帧（本帧直接停止推进）。
* 若帧内第一个存活任务单独超出预算，仍强制执行一次，且本帧不再执行
  任何其他任务。
* ``cancel(name)`` 只把名字标记为已取消（惰性删除），不重建堆；被取消的
  堆条目在后续推进/查询时才按需剔除。
"""

import heapq

#: 代价/预算比较的浮点容差（绝对容差）。
_EPS = 1e-9

#: 任务名字的生命周期状态。
_LIVE = 0        # 已加入、未取消、未执行（仍在调度队列中）
_CANCELLED = 1   # 已被 cancel 标记（堆条目待惰性剔除）
_DONE = 2        # 已被 step 执行出队


class FrameSched:
    """帧预算调度器。"""

    def __init__(self, budget):
        """构造：给定每帧预算，内部建立按 (deadline, 序号) 的最小堆。"""
        if not isinstance(budget, (int, float)):
            raise TypeError("budget must be a number")
        if not budget > 0:  # 同时拒绝 0、负数与 NaN
            raise ValueError("budget must be positive")
        self._budget = budget

        # 堆元素统一为 (deadline, seq, name, cost)；seq 全局唯一，
        # 因此堆的排序键严格是 (deadline, seq)。
        self._heap = []
        self._seq = 0

        # name -> _LIVE / _CANCELLED / _DONE；名字在调度器生命周期内唯一。
        self._status = {}

        # 守恒计数：_live == 当前未执行且未取消的任务数。
        self._live = 0
        self._ran = 0
        self._skipped = 0
        self._ticks = 0
        self._rebuilds = 0  # 整堆重建次数；增量 heapq 维护，恒为 0

    def add(self, name, deadline, cost):
        """加入任务（名字唯一）并压入最小堆。

        名字重复、或使用已取消的名字均抛 ``ValueError``；空名抛
        ``IndexError``；非字符串名抛 ``TypeError``；代价非数值抛
        ``TypeError``、代价非正抛 ``ValueError``。
        """
        if not isinstance(name, str):
            raise TypeError("task name must be a string")
        if name == "":
            raise IndexError("task name must not be empty")
        if not isinstance(cost, (int, float)):
            raise TypeError("task cost must be a number")
        if not cost > 0:  # 同时拒绝 0、负数与 NaN
            raise ValueError("task cost must be positive")
        if name in self._status:
            raise ValueError("duplicate or reused task name: %r" % (name,))

        self._status[name] = _LIVE
        self._live += 1
        self._seq += 1
        heapq.heappush(self._heap, (deadline, self._seq, name, cost))

    def cancel(self, name):
        """惰性取消任务：只标记删除，不重建堆。

        名字存在且仍在队列中时标记为已取消并返回 ``True``；名字未知、
        已取消或已执行时返回 ``False``。参数校验与 :meth:`add` 一致。
        """
        if not isinstance(name, str):
            raise TypeError("task name must be a string")
        if name == "":
            raise IndexError("task name must not be empty")

        if self._status.get(name) != _LIVE:
            return False

        self._status[name] = _CANCELLED
        self._live -= 1
        return True

    def _fits(self, used, cost):
        """累计代价 ``used + cost`` 是否不超过预算（带 1e-9 容差）。"""
        return used + cost <= self._budget + _EPS

    def step(self):
        """推进一帧，返回本帧实际执行的任务名列表（按执行顺序）。

        空队列推进返回空列表；每次推进都会累加 ``ticks``，并把推进后
        的剩余任务数累计进 ``skipped``。
        """
        self._ticks += 1
        executed = []
        used = 0.0

        while self._heap:
            # 惰性剔除堆顶的已取消条目（不重建堆，也不触碰堆的其余部分）。
            top = self._heap[0]
            if self._status.get(top[2]) == _CANCELLED:
                heapq.heappop(self._heap)
                continue

            deadline, seq, name, cost = top

            if not executed and not self._fits(used, cost):
                # 帧内第一个存活任务单独超出预算：强制执行一次，
                # 且本帧不再执行其他任务。
                heapq.heappop(self._heap)
                self._status[name] = _DONE
                self._ran += 1
                self._live -= 1
                executed.append(name)
                break

            if not self._fits(used, cost):
                # 当前任务放不下：它连同其后所有任务整体顺延，
                # 该任务仍留在堆顶，下一帧重新判定。
                break

            # 预算容差内容纳：出堆并执行。
            heapq.heappop(self._heap)
            self._status[name] = _DONE
            self._ran += 1
            self._live -= 1
            executed.append(name)
            used += cost

        # skipped = 每次推进后剩余任务数的累计。
        self._skipped += self._live
        return executed

    def pending(self):
        """返回剩余任务名，按 (deadline, 插入序号) 升序。"""
        return [
            entry[2]
            for entry in sorted(self._heap)
            if self._status.get(entry[2]) == _LIVE
        ]

    def stats(self):
        """返回统计字典 ``{"ran": ..., "skipped": ..., "ticks": ...}``。"""
        return {
            "ran": self._ran,
            "skipped": self._skipped,
            "ticks": self._ticks,
        }

    def rebuilds(self):
        """整堆重建次数。

        全部维护通过 :mod:`heapq` 的增量 push/pop 与惰性标记完成，
        从不重建堆，因此恒为 ``0``。
        """
        return self._rebuilds
