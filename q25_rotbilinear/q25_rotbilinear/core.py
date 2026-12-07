"""双线性几何旋转（反变换采样 + 角度桶仿射缓存 + 边界模式）。

仅使用 Python 标准库。

实现要点：

* 反变换采样：对每个输出像素 ``(x, y)``，令 ``dx = x - cx``、
  ``dy = y - cy``（``cx = (w-1)/2``、``cy = (h-1)/2``），源坐标为

      ``sx = cx + dx*cos(a) - dy*sin(a)``
      ``sy = cy + dx*sin(a) + dy*cos(a)``

  再对 ``(sx, sy)`` 做双线性插值。
* 仿射采样计划（每像素的邻居下标与插值权重）按 ``(归一化角度, w, h)``
  缓存；角度桶按归一化到 ``[0, 360)`` 的角度计数。
* 0 度、整周角逐位恒等；正方形图 90 的整数倍角（含负角、超周角）直接
  按行列置换计算，保证逐位精确。
"""

import math
import numbers

# 角度桶：归一化角度 -> 重算次数（每个桶首次建立时为 1）。
_BUCKETS = {}
# 仿射采样计划缓存：(归一化角度, w, h) -> 每像素计划。
_PLANS = {}


def _norm_angle(angle):
    """校验角度并归一化到 [0, 360)，避免产生负零。"""
    if isinstance(angle, bool) or not isinstance(angle, numbers.Real):
        raise TypeError("angle must be a real number")
    value = float(angle)
    if not math.isfinite(value):
        raise ValueError("angle must be finite")
    normalized = value % 360.0
    if normalized == 0.0:
        # 同时把 -0.0 归一为正零。
        normalized = 0.0
    return normalized


def _check_int(value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("image dimensions must be integers")
    return value


def _check_mode(mode):
    if not isinstance(mode, str):
        raise TypeError("mode must be a string")
    if mode not in ("zero", "clamp"):
        raise ValueError("mode must be 'zero' or 'clamp'")
    return mode


def _check_image(img, width, height):
    need = width * height
    try:
        size = len(img)
    except TypeError:
        raise TypeError("img must be a sequence of pixels")
    if size < need:
        raise IndexError("img has fewer pixels than w*h")
    if size > need:
        raise ValueError("img has more pixels than w*h")
    for pixel in img:
        if isinstance(pixel, bool) or not isinstance(pixel, numbers.Real):
            raise TypeError("img pixels must be real numbers")
    return need


def _build_plan(width, height, angle):
    """为给定角度与尺寸构建逐像素的反变换采样计划。

    每个条目为 ``(in_bounds, i00, i10, i01, i11, fx, fy)``：

    * ``in_bounds`` —— 源坐标是否完全落在 ``[0, w-1] x [0, h-1]`` 内
      （供 ``zero`` 模式使用）；
    * ``i00/i10/i01/i11`` —— 四个角点在扁平像素数组中的下标
      （源坐标已钳制到图像范围内）；
    * ``fx/fy`` —— 双线性插值权重。
    """
    rad = math.radians(angle)
    cs = math.cos(rad)
    sn = math.sin(rad)
    cx = (width - 1) / 2.0
    cy = (height - 1) / 2.0
    max_x = width - 1
    max_y = height - 1
    plan = []
    append = plan.append
    for y in range(height):
        dy = y - cy
        base = y * width
        for x in range(width):
            dx = x - cx
            sx = cx + dx * cs - dy * sn
            sy = cy + dx * sn + dy * cs

            in_bounds = 0.0 <= sx <= max_x and 0.0 <= sy <= max_y

            # 钳制到图像范围（zero 模式下越界像素的结果会被忽略）。
            if sx < 0.0:
                sx = 0.0
            elif sx > max_x:
                sx = max_x
            if sy < 0.0:
                sy = 0.0
            elif sy > max_y:
                sy = max_y

            ix = int(sx)
            if ix > max_x:
                ix = max_x
            iy = int(sy)
            if iy > max_y:
                iy = max_y
            fx = sx - ix
            fy = sy - iy
            ix1 = ix + 1 if ix < max_x else max_x
            iy1 = iy + 1 if iy < max_y else max_y

            row0 = iy * width
            row1 = iy1 * width
            append((in_bounds, row0 + ix, row0 + ix1, row1 + ix, row1 + ix1, fx, fy))
    return plan


def _apply_plan(img, plan, mode):
    """按采样计划对整幅图做双线性插值。"""
    out = [0.0] * len(plan)
    if mode == "zero":
        for k, (in_bounds, i00, i10, i01, i11, fx, fy) in enumerate(plan):
            if not in_bounds:
                continue
            v00 = img[i00]
            v01 = img[i01]
            top = v00 + (img[i10] - v00) * fx
            v = top + ((v01 + (img[i11] - v01) * fx) - top) * fy
            out[k] = v
    else:  # clamp
        for k, (_, i00, i10, i01, i11, fx, fy) in enumerate(plan):
            v00 = img[i00]
            v01 = img[i01]
            top = v00 + (img[i10] - v00) * fx
            v = top + ((v01 + (img[i11] - v01) * fx) - top) * fy
            out[k] = v
    return out


def _permute(img, width, height, angle):
    """精确的行列置换：0、180 度以及正方形图的 90/270 度。"""
    if angle == 0.0:
        return list(img)
    if angle == 180.0:
        return [img[(height - 1 - y) * width + (width - 1 - x)]
                for y in range(height) for x in range(width)]
    # 仅正方形图可以做不改变尺寸的 90/270 度置换。
    n = width
    if angle == 90.0:
        return [img[x * n + (n - 1 - y)] for y in range(n) for x in range(n)]
    # angle == 270.0
    return [img[(n - 1 - x) * n + y] for y in range(n) for x in range(n)]


def rotate(img, w, h, angle, mode):
    """双线性旋转。

    参数：
        img   —— 长度为 ``w*h`` 的数值序列（行优先）；
        w, h  —— 图像宽高（正整数）；
        angle —— 旋转角度（度，任意实数）；
        mode  —— ``"zero"``（源坐标越界取 0）或 ``"clamp"``（先钳制到
                 ``[0, w-1] x [0, h-1]``）。

    返回与输入等尺寸的列表。
    """
    width = _check_int(w)
    height = _check_int(h)
    if width <= 0 or height <= 0:
        raise ValueError("image dimensions must be positive")
    _check_mode(mode)
    normalized = _norm_angle(angle)
    _check_image(img, width, height)

    # 角度桶：每个归一化角度只记录一次重算。
    if normalized not in _BUCKETS:
        _BUCKETS[normalized] = 1

    # 0/90/180/270 度使用精确置换，保证逐位一致。
    if normalized == 0.0 or normalized == 180.0:
        return _permute(img, width, height, normalized)
    if width == height and normalized in (90.0, 270.0):
        return _permute(img, width, height, normalized)

    key = (normalized, width, height)
    plan = _PLANS.get(key)
    if plan is None:
        plan = _build_plan(width, height, normalized)
        _PLANS[key] = plan
    return _apply_plan(img, plan, mode)


def inverse_of(angle):
    """返回归一化到 (-180, 180] 的逆向角度（与本角相加逐位抵消）。"""
    if isinstance(angle, bool) or not isinstance(angle, numbers.Real):
        raise TypeError("angle must be a real number")
    value = float(angle)
    if not math.isfinite(value):
        raise ValueError("angle must be finite")
    # 先把正角归一化到 [0, 360)，取反后再落到 (-180, 180]。
    forward = value % 360.0
    if forward == 0.0:
        forward = 0.0
    inverse = (-forward) % 360.0
    if inverse > 180.0:
        inverse -= 360.0
    if inverse == 0.0:
        # 杜绝负零。
        inverse = 0.0
    return inverse


def recomputes(angle):
    """返回该角度桶的重算次数：使用过的角恒为 1，未使用恒为 0。"""
    normalized = _norm_angle(angle)
    return _BUCKETS.get(normalized, 0)
