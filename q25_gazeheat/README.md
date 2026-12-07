# q25_gazeheat

## 题面（可直接粘贴）

注视点热力图分箱（可分离高斯核 + 峰值定位 + 归一化）。约束：注视点先钳到 [0,1]，第 c 列格心取 (c+0.5)/cols、行格心取 (r+0.5)/rows，单点权重必须是行因子与列因子的乘积，格内总量必须等于行因子和与列因子和之积（≤1e-12）；核宽极小时格心点恰得 1.0 且只该格非零；峰值按行列返回、平局取行小再列小，全零网格取 (0,0)；归一化后总和为 1、乘回还原原值（≤1e-12），归一化不得改变峰值位置与严格序，全零网格仍全零；尺寸非整数抛 TypeError，尺寸非正或核宽非正抛 ValueError，点为非序列抛 TypeError，点分量不足抛 IndexError，网格非矩形抛 ValueError。 工作目录为仓库内的 q25_gazeheat/。 验收：cd q25_gazeheat && python -m pytest tests -q。 实现只允许使用 Python 标准库。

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
