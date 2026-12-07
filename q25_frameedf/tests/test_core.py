import math
import time

import pytest

import q25_frameedf as pkg


def etype(fn):
    try:
        fn()
    except BaseException as e:
        return type(e)
    return None


CASES = [
    ("按截止期排序", lambda: ((lambda s: (s.add("a", 3, 4), s.add("b", 1, 3), s.add("c", 2, 5), s.add("d", 4, 6), s.step()))(pkg.FrameSched(10)))[-1] == ["b", "c"]),
    ("预算内全部执行", lambda: len(((lambda s: (s.add("a", 1, 1), s.add("b", 2, 1), s.add("c", 3, 1), s.add("d", 4, 1), s.step()))(pkg.FrameSched(10)))[-1]) == 4),
    ("超预算整体顺延", lambda: ((lambda s: (s.add("a", 3, 4), s.add("b", 1, 3), s.add("c", 2, 5), s.add("d", 4, 6), s.step(), s.step()))(pkg.FrameSched(10)))[-2:] == (["b", "c"], ["a", "d"])),
    ("同截止期按插入顺序", lambda: ((lambda s: (s.add("p", 2, 1), s.add("q", 2, 1), s.add("r", 1, 1), s.step()))(pkg.FrameSched(10)))[-1] == ["r", "p", "q"]),
    ("单任务超预算只跑它", lambda: ((lambda s: (s.add("big", 1, 5), s.add("other", 2, 1), s.step()))(pkg.FrameSched(1)))[-1] == ["big"]),
    ("超预算任务只跑一次", lambda: ((lambda s: (s.add("big", 1, 5), s.step(), s.step(), s.pending()))(pkg.FrameSched(1)))[-3:] == (["big"], [], [])),
    ("浮点容差同帧容纳", lambda: ((lambda s: (s.add("a", 1, 0.1), s.add("b", 2, 0.1), s.add("c", 3, 0.1), s.step(), s.step()))(pkg.FrameSched(0.3)))[-2:] == (["a", "b", "c"], [])),
    ("浮点容差不足则顺延", lambda: ((lambda s: (s.add("a", 1, 0.1), s.add("b", 2, 0.1), s.add("c", 3, 0.1), s.step(), s.step()))(pkg.FrameSched(0.299999)))[-2:] == (["a", "b"], ["c"])),
    ("恰在容差边界的顺序", lambda: ((lambda s: (s.add("a", 1, 1.0), s.add("b", 2, 1e-9), s.add("c", 3, 2e-9), s.step(), s.step()))(pkg.FrameSched(1.0)))[-2:] == (["a", "b"], ["c"])),
    ("pending 顺序", lambda: ((lambda s: (s.add("late", 9, 1), s.add("early", 1, 1), s.pending()))(pkg.FrameSched(5)))[-1] == ["early", "late"]),
    ("执行后出队与空队列", lambda: ((lambda s: (s.add("a", 1, 1), s.step(), s.pending()))(pkg.FrameSched(5)))[-1] == [] and pkg.FrameSched(5).step() == [] and pkg.FrameSched(5).pending() == []),
    ("守恒律 ran 加剩余", lambda: ((lambda s: (s.add("t1", 1, 4), s.add("t2", 2, 4), s.add("t3", 3, 4), s.add("t4", 4, 4), s.add("t5", 5, 4), s.step(), s.stats()["ran"] + len(s.pending()), s.step(), s.stats()["ran"] + len(s.pending())))(pkg.FrameSched(10)))[-3::2] == (5, 5)),
    ("统计精确值", lambda: ((lambda s: (s.add("t1", 1, 4), s.add("t2", 2, 4), s.add("t3", 3, 4), s.add("t4", 4, 4), s.add("t5", 5, 4), s.step(), s.step(), s.step(), s.stats()))(pkg.FrameSched(10)))[-1] == {"ran": 5, "skipped": 4, "ticks": 3}),
    ("单任务帧例外与统计", lambda: ((lambda s: (s.add("a", 1, 5), s.add("b", 2, 5), s.step(), s.step(), s.stats()))(pkg.FrameSched(1)))[-2:] == (["b"], {"ran": 2, "skipped": 1, "ticks": 2})),
    ("三类异常可区分", lambda: etype(lambda: pkg.FrameSched("10")) is TypeError and etype(lambda: pkg.FrameSched(0)) is ValueError and etype(lambda: pkg.FrameSched(5).add("", 1, 1)) is IndexError and etype(lambda: pkg.FrameSched(5).add(7, 1, 1)) is TypeError and etype(lambda: pkg.FrameSched(5).add("x", 1, 0)) is ValueError and etype(lambda: pkg.FrameSched(5).add("x", float("nan"), 1)) is ValueError and etype(lambda: (lambda s: (s.add("x", 1, 1), s.add("x", 2, 1)))(pkg.FrameSched(5))) is ValueError),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
