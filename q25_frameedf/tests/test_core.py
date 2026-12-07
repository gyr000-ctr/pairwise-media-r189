import math
import time

import pytest

import q25_frameedf as pkg


def bad(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


CASES = [
    ("按截止期排序", lambda: ((lambda s: (s.add("a", 3, 4), s.add("b", 1, 3), s.add("c", 2, 5), s.add("d", 4, 6), s.step()))(pkg.FrameSched(10)))[-1] == ["b", "c"]),
    ("预算内全部执行", lambda: len(((lambda s: (s.add("a", 1, 1), s.add("b", 2, 1), s.add("c", 3, 1), s.add("d", 4, 1), s.step()))(pkg.FrameSched(10)))[-1]) == 4),
    ("超预算整体顺延", lambda: ((lambda s: (s.add("a", 3, 4), s.add("b", 1, 3), s.add("c", 2, 5), s.add("d", 4, 6), s.step(), s.step()))(pkg.FrameSched(10)))[-2:] == (["b", "c"], ["a", "d"])),
    ("同截止期按插入顺序", lambda: ((lambda s: (s.add("p", 2, 1), s.add("q", 2, 1), s.add("r", 1, 1), s.step()))(pkg.FrameSched(10)))[-1] == ["r", "p", "q"]),
    ("单任务超预算也执行", lambda: ((lambda s: (s.add("big", 1, 5), s.step()))(pkg.FrameSched(1)))[-1] == ["big"]),
    ("超预算任务只跑一次", lambda: ((lambda s: (s.add("big", 1, 5), s.step(), s.step(), s.pending()))(pkg.FrameSched(1)))[-3:] == (["big"], [], [])),
    ("浮点代价容差", lambda: ((lambda s: (s.add("a", 1, 0.1), s.add("b", 2, 0.2), s.step()))(pkg.FrameSched(0.3)))[-1] == ["a", "b"]),
    ("代价恰等于预算", lambda: len(((lambda s: (s.add("a", 1, 6), s.add("b", 2, 4), s.step()))(pkg.FrameSched(10)))[-1]) == 2),
    ("pending 顺序", lambda: ((lambda s: (s.add("late", 9, 1), s.add("early", 1, 1), s.pending()))(pkg.FrameSched(5)))[-1] == ["early", "late"]),
    ("执行后出队", lambda: ((lambda s: (s.add("a", 1, 1), s.step(), s.pending()))(pkg.FrameSched(5)))[-1] == []),
    ("空队列推进", lambda: pkg.FrameSched(5).step() == [] and pkg.FrameSched(5).pending() == []),
    ("统计三字段", lambda: sorted(pkg.FrameSched(5).stats().keys()) == ["ran", "skipped", "ticks"]),
    ("ran 与 ticks 计数", lambda: ((lambda s: (s.add("t1", 1, 4), s.add("t2", 2, 4), s.add("t3", 3, 4), s.add("t4", 4, 4), s.add("t5", 5, 4), s.step(), s.step(), s.stats()))(pkg.FrameSched(10)))[-1]["ticks"] == 2 and ((lambda s: (s.add("t1", 1, 4), s.add("t2", 2, 4), s.add("t3", 3, 4), s.add("t4", 4, 4), s.add("t5", 5, 4), s.step(), s.step(), s.stats()))(pkg.FrameSched(10)))[-1]["ran"] == 4),
    ("skipped 累计", lambda: ((lambda s: (s.add("t1", 1, 4), s.add("t2", 2, 4), s.add("t3", 3, 4), s.add("t4", 4, 4), s.add("t5", 5, 4), s.step(), s.stats()))(pkg.FrameSched(10)))[-1]["skipped"] == 3),
    ("非法预算与非法任务可区分", lambda: bad(lambda: pkg.FrameSched(0)) and bad(lambda: pkg.FrameSched(-2.5)) and bad(lambda: pkg.FrameSched(5).add("", 1, 1)) and bad(lambda: pkg.FrameSched(5).add("x", 1, 0)) and bad(lambda: pkg.FrameSched(5).add("x", float("nan"), 1))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
