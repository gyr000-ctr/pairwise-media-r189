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


def churn(s):
    for i in range(2000):
        s.add("t%d" % i, float(i), 1.0)
    for i in range(0, 2000, 2):
        s.cancel("t%d" % i)
    before = (s.rebuilds(), len(s.pending()))
    ran = s.step()
    return (before[0], before[1], ran, s.rebuilds())


def bench(s, n, frames):
    t = time.perf_counter()
    for i in range(n):
        s.add("t%d" % i, float((i * 37) % 1000), 1.0)
    for _ in range(frames):
        s.step()
    ms = (time.perf_counter() - t) * 1000.0
    st = s.stats()
    return ms, st["ran"], s.rebuilds(), st["ticks"]


CASES = [
    ("按截止期排序", lambda: ((lambda s: (s.add("a", 3, 4), s.add("b", 1, 3), s.add("c", 2, 5), s.add("d", 4, 6), s.step()))(pkg.FrameSched(10)))[-1] == ["b", "c"]),
    ("预算内全部执行", lambda: len(((lambda s: (s.add("a", 1, 1), s.add("b", 2, 1), s.add("c", 3, 1), s.add("d", 4, 1), s.step()))(pkg.FrameSched(10)))[-1]) == 4),
    ("超预算整体顺延", lambda: ((lambda s: (s.add("a", 3, 4), s.add("b", 1, 3), s.add("c", 2, 5), s.add("d", 4, 6), s.step(), s.step()))(pkg.FrameSched(10)))[-2:] == (["b", "c"], ["a", "d"])),
    ("同截止期按插入顺序", lambda: ((lambda s: (s.add("p", 2, 1), s.add("q", 2, 1), s.add("r", 1, 1), s.step()))(pkg.FrameSched(10)))[-1] == ["r", "p", "q"]),
    ("单任务超预算只跑它", lambda: ((lambda s: (s.add("big", 1, 5), s.add("other", 2, 1), s.step()))(pkg.FrameSched(1)))[-1] == ["big"]),
    ("超预算任务只跑一次且队列空", lambda: ((lambda s: (s.add("big", 1, 5), s.step(), s.step(), s.pending()))(pkg.FrameSched(1)))[-3:] == (["big"], [], [])),
    ("浮点容差同帧容纳与不足顺延", lambda: ((lambda s: (s.add("a", 1, 0.1), s.add("b", 2, 0.1), s.add("c", 3, 0.1), s.step()))(pkg.FrameSched(0.3)))[-1] == ["a", "b", "c"] and ((lambda s: (s.add("a", 1, 0.1), s.add("b", 2, 0.1), s.add("c", 3, 0.1), s.step(), s.step()))(pkg.FrameSched(0.299999)))[-2:] == (["a", "b"], ["c"])),
    ("恰在容差边界的顺序", lambda: ((lambda s: (s.add("a", 1, 1.0), s.add("b", 2, 1e-9), s.add("c", 3, 2e-9), s.step(), s.step()))(pkg.FrameSched(1.0)))[-2:] == (["a", "b"], ["c"])),
    ("pending 顺序与出队", lambda: ((lambda s: (s.add("late", 9, 1), s.add("early", 1, 1), s.pending()))(pkg.FrameSched(5)))[-1] == ["early", "late"] and ((lambda s: (s.add("a", 1, 1), s.step(), s.pending()))(pkg.FrameSched(5)))[-1] == [] and pkg.FrameSched(5).step() == [] and pkg.FrameSched(5).pending() == []),
    ("守恒律 ran 加剩余", lambda: ((lambda s: (s.add("t1", 1, 4), s.add("t2", 2, 4), s.add("t3", 3, 4), s.add("t4", 4, 4), s.add("t5", 5, 4), s.step(), s.stats()["ran"] + len(s.pending()), s.step(), s.stats()["ran"] + len(s.pending())))(pkg.FrameSched(10)))[-3::2] == (5, 5)),
    ("统计精确值", lambda: ((lambda s: (s.add("t1", 1, 4), s.add("t2", 2, 4), s.add("t3", 3, 4), s.add("t4", 4, 4), s.add("t5", 5, 4), s.step(), s.step(), s.step(), s.stats()))(pkg.FrameSched(10)))[-1] == {"ran": 5, "skipped": 4, "ticks": 3} and ((lambda s: (s.add("a", 1, 5), s.add("b", 2, 5), s.step(), s.step(), s.stats()))(pkg.FrameSched(1)))[-2:] == (["b"], {"ran": 2, "skipped": 1, "ticks": 2})),
    ("取消后不再执行且零重建", lambda: ((lambda s: (s.add("a", 1, 1), s.add("b", 2, 1), s.add("c", 3, 1), s.cancel("b"), s.step(), s.pending(), s.rebuilds()))(pkg.FrameSched(5)))[-3:] == (["a", "c"], [], 0)),
    ("大量取消仍零重建", lambda: churn(pkg.FrameSched(3.0)) == (0, 1000, ["t1", "t3", "t5"], 0)),
    ("取消返回值与名字不可重用", lambda: ((lambda s: (s.add("a", 1, 1), s.cancel("a"), s.cancel("a"), s.cancel("z"), s.step()))(pkg.FrameSched(5)))[1:4] == (True, False, False) and etype(lambda: (lambda s: (s.add("x", 1, 1), s.cancel("x"), s.add("x", 2, 1)))(pkg.FrameSched(5))) is ValueError and etype(lambda: pkg.FrameSched(5).cancel(7)) is TypeError and etype(lambda: pkg.FrameSched(5).cancel("")) is IndexError and etype(lambda: pkg.FrameSched(5).add("", 1, 1)) is IndexError and etype(lambda: pkg.FrameSched(5).add("y", 1, 0)) is ValueError and etype(lambda: pkg.FrameSched("5")) is TypeError),
    ("硬性能门槛两万任务三百帧", lambda: (lambda r: r[0] <= 150.0 and r[1] == 900 and r[2] == 0 and r[3] == 300)(bench(pkg.FrameSched(3.0), 20000, 300))),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
