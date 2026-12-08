# q25_frameedf

## 题面（可直接粘贴）

帧预算调度（截止期最小堆 + 惰性删除 + 预算裁剪）。约束：每帧按 deadline 升序、同 deadline 按插入顺序执行，放不下的任务连同其后所有任务整体顺延，代价按 1e-9 容差比较，第一个任务单独超预算时仍执行一次且本帧不再执行其他；任务必须放进按 (deadline, 序号) 的最小堆，cancel(name) 只标记删除而不重建堆，rebuilds() 恒为 0，ran 加剩余任务数必须等于已加入总数减已取消数；ran、skipped（每次推进后剩余数累计）、ticks 必须精确等于解析值，空队列每次推进返回空；任务名重复或取消后重用抛 ValueError、名为空抛 IndexError、非字符串名或非数值预算抛 TypeError、预算或代价非正抛 ValueError；2 万任务推进 300 帧不得超 150 ms。 工作目录为仓库内的 q25_frameedf/；约束核对以仓库内可复跑的测试交付，验收：cd q25_frameedf && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd q25_frameedf && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：游戏开发
- 任务类型：功能开发
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
