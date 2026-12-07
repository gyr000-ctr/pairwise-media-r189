# q25_gazeheat

## 题面（可直接粘贴）

注视点热力图时间衰减与 Top-K（行/列因子表 + 半衰期 + Top-K）。约束：accumulate(points, cols, rows, sigma, half_life) 收 (x,y,t) 三元组，x、y 钳到 [0,1]，以最大时间戳为参考，权重 w=0.5^((t_ref−t)/half_life)；行、列因子表各乘 √w 后取外积，使单点网格正比于 w，空点集全零；topk(grid, k) 按值降序返回前 k 个 (行,列,值)，同值按行列升序，k 超格数返回全部；sweeps() 为最近一次积累的整网格扫描数，恒为 1；总质量等于行因子和与列因子和之积（≤1e-12）；时间平移不变网格；尺寸/k 非整数、点非序列/分量非数值抛 TypeError，尺寸/核宽/半衰期非正、k≤0、多余分量或网格非矩形抛 ValueError，分量不足抛 IndexError；8000 点 32×32 不得超 150 ms。 工作目录为仓库内的 q25_gazeheat/。 验收：cd q25_gazeheat && python -m pytest tests -q。 实现只允许使用 Python 标准库。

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
