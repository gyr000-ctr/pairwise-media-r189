# q25_frameedf

## 题面（可直接粘贴）

帧预算调度（截止期排序 + 预算裁剪 + 守恒统计）。约束：每帧按 deadline 升序取任务、同 deadline 按插入顺序，放不下的任务连同其后所有任务整体顺延；代价累计按 1e-9 容差比较，第一个任务单独超预算时仍执行一次且本帧不再执行其他任务；任意时刻 ran 加剩余任务数必须等于已加入总数，且每帧代价和不超预算（仅单任务帧例外）；ran、skipped、ticks 必须精确等于解析值，skipped 是每次推进后剩余任务数的累计；任务名重复抛 ValueError、名为空抛 IndexError、非字符串名或非数值预算抛 TypeError、预算非正抛 ValueError。 工作目录为仓库内的 q25_frameedf/。 验收：cd q25_frameedf && python -m pytest tests -q。 实现只允许使用 Python 标准库。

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
