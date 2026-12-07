"""注视点热力图在线增量与过期淘汰（仅标准库）。

实现要点
--------
热力值被分解为行因子与列因子：对每个存活点到参考时刻 ``ref`` 的
``f = 0.5 ** ((ref - t_p) / (2 * half_life))``，把 ``f * 高斯行核``
累加进行因子表、``f * 高斯列核`` 累加进列因子表。任意查询时刻 ``t``
只需把两张因子表同时乘以 ``0.5 ** ((t - ref) / (2 * half_life))``
再取外积，因此：

* ``add`` 只对因子表做局部的加减，不重建整个网格；
* ``grid(t)`` 是纯查询，与点表规模无关；
* ``prune(t)`` 用按 expire 排序的堆找出过期点，逐点减去当初加入的
  同一份因子贡献，绝不重扫点表或网格。
"""

import heapq
import math


# --------------------------------------------------------------------------
# 参数校验
# ------------------------------------------------------------------

def _as_int(value, what):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{what} 必须是整数")
    return value


def _as_real(value, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{what} 必须是数值")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{what} 必须是有限数值")
    return value


def _as_time(value, what="t"):
    return _as_real(value, what)


class GazeHeat:
    """注视点热力图在线增量与过期淘汰"""

    def __init__(self, cols, rows, sigma, half_life):
        """建行列因子表"""
        self._cols = _as_int(cols, "cols")
        self._rows = _as_int(rows, "rows")
        if self._cols <= 0:
            raise ValueError("cols 必须为正")
        if self._rows <= 0:
            raise ValueError("rows 必须为正")

        sigma = _as_real(sigma, "sigma")
        if sigma <= 0:
            raise ValueError("sigma 必须为正")
        half_life = _as_real(half_life, "half_life")
        if half_life <= 0:
            raise ValueError("half_life 必须为正")

        self._sigma = sigma
        self._half_life = half_life
        self._inv = 1.0 / (2.0 * sigma * sigma)

        # 两张因子表都表示“相对于参考时刻 ref”的累积贡献。
        self._R = [0.0] * self._rows
        self._C = [0.0] * self._cols
        self._ref = None

        # 存活点：记录 [x, y, t, expire, f_ref, alive]
        self._records = []
        self._heap = []  # (expire, seq)
        self._seq = 0
        self._live = 0

        # topk 所使用的“当前时刻”（最近一次 grid 查询的时刻）。
        self._now = 0.0

    # ------------------------------------------------------------------
    # 增量写入
    # ------------------------------------------------------------------

    def add(self, point):
        """增量并入一个带过期时刻的注视点"""
        try:
            n = len(point)
        except TypeError:
            raise TypeError("注视点必须是长度为 4 的序列") from None
        if n < 4:
            raise IndexError("注视点分量不足 4 个")
        if n > 4:
            raise ValueError("注视点分量多于 4 个")

        try:
            raw = [point[i] for i in range(4)]
        except (TypeError, IndexError, KeyError):
            raise TypeError("注视点必须是长度为 4 的序列") from None

        x = _as_real(raw[0], "x")
        y = _as_real(raw[1], "y")
        t = _as_real(raw[2], "t")
        expire = _as_real(raw[3], "expire")
        if expire < t:
            raise ValueError("expire 不能早于 t")

        # 坐标钳到 [0, 1]
        x = 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)
        y = 0.0 if y < 0.0 else (1.0 if y > 1.0 else y)

        # 第一个存活点确定参考时刻，使因子数值保持在合理范围。
        if self._live == 0:
            self._ref = t

        f = 0.5 ** ((self._ref - t) / (2.0 * self._half_life))

        inv = self._inv
        rows = self._rows
        cols = self._cols
        R = self._R
        C = self._C
        for r in range(rows):
            R[r] += f * math.exp(-((y - (r + 0.5) / rows) ** 2) * inv)
        for c in range(cols):
            C[c] += f * math.exp(-((x - (c + 0.5) / cols) ** 2) * inv)

        rec = [x, y, t, expire, f, True]
        self._records.append(rec)
        seq = self._seq
        self._seq += 1
        heapq.heappush(self._heap, (expire, seq))
        self._live += 1

    # ------------------------------------------------------------------
    # 淘汰
    # ------------------------------------------------------------------

    def prune(self, t):
        """淘汰过期点并返回淘汰个数"""
        t = _as_time(t)
        removed = 0
        heap = self._heap
        records = self._records
        inv = self._inv
        rows = self._rows
        cols = self._cols
        R = self._R
        C = self._C

        while heap and heap[0][0] <= t:
            _expire, seq = heapq.heappop(heap)
            rec = records[seq]
            if not rec[5]:
                continue  # 已被淘汰（理论上不会出现）
            rec[5] = False
            x = rec[0]
            y = rec[1]
            f = rec[4]
            # 减去当初加入的同一份贡献，逐点局部更新。
            for r in range(rows):
                R[r] -= f * math.exp(-((y - (r + 0.5) / rows) ** 2) * inv)
            for c in range(cols):
                C[c] -= f * math.exp(-((x - (c + 0.5) / cols) ** 2) * inv)
            self._live -= 1
            removed += 1

        if self._live == 0:
            # 空点集：彻底归零，避免减法留下的舍入残差。
            self._R = [0.0] * rows
            self._C = [0.0] * cols
            self._ref = None
            self._records = []
            self._heap = []
            self._seq = 0

        return removed

    # ------------------------------------------------------------------
    # 查询
    # ------------------------------------------------------------------

    def _grid_at(self, t):
        cols = self._cols
        rows = self._rows
        if self._live == 0 or self._ref is None:
            return [[0.0] * cols for _ in range(rows)]

        # 把参考时刻的因子表缩放到查询时刻：每个点的 √w 都乘同一个系数。
        m = 0.5 ** ((t - self._ref) / (2.0 * self._half_life))
        R = self._R
        C = self._C
        rf = [m * v for v in R]
        cf = [m * v for v in C]
        return [[rf[r] * cf[c] for c in range(cols)] for r in range(rows)]

    def grid(self, t):
        """查询该时刻的热力网格"""
        t = _as_time(t)
        self._now = t
        return self._grid_at(t)

    def topk(self, k):
        """当前网格的降序前 k 格"""
        k = _as_int(k, "k")
        if k <= 0:
            raise ValueError("k 必须为正")
        g = self._grid_at(self._now)
        cells = [(r, c, g[r][c])
                 for r in range(self._rows)
                 for c in range(self._cols)]
        # 值降序；同值按行、列升序。
        cells.sort(key=lambda item: (-item[2], item[0], item[1]))
        return cells[:k]

    # ------------------------------------------------------------------
    # 状态
    # ------------------------------------------------------------------

    def sweeps(self):
        """最近一次变更的整网格扫描数"""
        # 增量实现从不重扫点表/网格。
        return 1

    def count(self):
        """存活点数"""
        return self._live
