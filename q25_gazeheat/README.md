# q25_gazeheat

## 题面（可直接粘贴）

注视点热力图增量（局部因子 + 淘汰 + 查询一致）。约束：GazeHeat(cols, rows, sigma, half_life).add 收 (x,y,t,expire)，只许局部增减因子，sweeps() 恒为 1（不得重扫点表/网格）；w=0.5^((t−t_p)/half_life)，行/列因子乘 √w 取外积，x、y 钳到 [0,1]；prune(t) 淘汰 expire<=t 的点，之后 grid(t) 必等于剩余点全量重算（≤1e-12）且不漂移；grid(t) 可重复且不改状态，topk(k) 与当前时刻的网格一致，同值按行列升序；边界：空点集、全过期、expire=t、乱序追加、单点；错：尺寸/k 非整数、分量非数值 TypeError，尺寸/核宽/半衰期非正、expire<t、k<=0、分量过多 ValueError，分量不足 IndexError；400 追加各带 1 次查询 24×24<150ms。 工作目录为仓库内的 q25_gazeheat/；约束核对以仓库内可复跑的测试交付，验收：cd q25_gazeheat && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd q25_gazeheat && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：其他
- 任务类型：功能开发
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
