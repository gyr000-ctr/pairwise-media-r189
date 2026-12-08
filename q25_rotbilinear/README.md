# q25_rotbilinear

## 题面（可直接粘贴）

双线性几何旋转（反变换采样 + 角度桶仿射缓存 + 边界模式）。约束：输出与输入等尺寸，逐点按 x-cx、y-cy 与 cos、sin 求源坐标后双线性插值，0 度与整周逐位恒等，正方形图 90 整数倍角（含负角超周角）逐位等于行列置换；仿射采样计划按角度桶缓存（角度归一化到 [0,360)），同角度重复命中且结果逐位不变，recomputes(angle) 是该桶重算次数，同角度重复恒为 1、未用角度恒为 0；zero 越界取 0，clamp 先钳到 [0,w-1]、[0,h-1] 且输出不越输入极值，仿射图内点必须精确复现 3x+5y+2；逆角度归一化到 (-180,180] 且无负零、与本角逐位抵消；尺寸非整数抛 TypeError、尺寸非正或 mode 非法抛 ValueError、像素非数值抛 TypeError、像素不足宽乘高抛 IndexError；64×64 图同角度连续 100 帧不得超 200 ms。 工作目录为仓库内的 q25_rotbilinear/；约束核对以仓库内可复跑的测试交付，验收：cd q25_rotbilinear && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd q25_rotbilinear && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图像处理
- 任务类型：功能开发
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
