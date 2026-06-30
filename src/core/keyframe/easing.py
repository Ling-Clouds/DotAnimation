"""缓动插值函数."""

from enum import Enum


class Interpolation(Enum):
    HOLD = "hold"
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"
    BEZIER = "bezier"


def interpolate(t: float, a: float, b: float, mode: Interpolation,
                strength: float = 1.0,
                cp_in: tuple[float, float] = (0.4, 0.0),
                cp_out: tuple[float, float] = (0.2, 1.0)) -> float:
    """插值计算.

    Args:
        t: 归一化时间 [0, 1].
        a: 起始值.
        b: 结束值.
        mode: 插值模式.
        strength: ease 的力度.
        cp_in/cp_out: bezier 控制点.

    Returns:
        插值结果.
    """
    if t <= 0:
        return a
    if t >= 1:
        return b

    match mode:
        case Interpolation.HOLD:
            return a
        case Interpolation.LINEAR:
            return a + (b - a) * t
        case Interpolation.EASE_IN:
            return a + (b - a) * (t ** (strength + 1))
        case Interpolation.EASE_OUT:
            return a + (b - a) * (1 - (1 - t) ** (strength + 1))
        case Interpolation.EASE_IN_OUT:
            if t < 0.5:
                return a + (b - a) * 0.5 * ((2 * t) ** (strength + 1))
            else:
                return a + (b - a) * (1 - 0.5 * ((2 - 2 * t) ** (strength + 1)))
        case Interpolation.BEZIER:
            return _cubic_bezier(t, cp_in, cp_out, a, b)
        case _:
            return a + (b - a) * t


def _cubic_bezier(t: float, cp_in: tuple[float, float],
                  cp_out: tuple[float, float],
                  a: float, b: float) -> float:
    """三次贝塞尔缓动.

    使用简化的贝塞尔求值 — 对 Y 轴做牛顿迭代.
    """
    p0x, p0y = 0.0, 0.0
    p1x, p1y = cp_in
    p2x, p2y = cp_out
    p3x, p3y = 1.0, 1.0

    # 牛顿迭代求 t_x → t
    x = t
    for _ in range(8):
        dx = _bezier_derivative(x, p0x, p1x, p2x, p3x)
        if abs(dx) < 1e-10:
            break
        bx = _bezier_point(x, p0x, p1x, p2x, p3x)
        x -= (bx - t) / dx
    x = max(0.0, min(1.0, x))

    # 求 Y
    y = _bezier_point(x, p0y, p1y, p2y, p3y)
    return a + (b - a) * y


def _bezier_point(t: float, p0: float, p1: float, p2: float, p3: float) -> float:
    """三次贝塞尔曲线上的点."""
    u = 1 - t
    return u*u*u * p0 + 3*u*u*t * p1 + 3*u*t*t * p2 + t*t*t * p3


def _bezier_derivative(t: float, p0: float, p1: float, p2: float, p3: float) -> float:
    """三次贝塞尔曲线的一阶导数."""
    u = 1 - t
    return 3*u*u * (p1 - p0) + 6*u*t * (p2 - p1) + 3*t*t * (p3 - p2)
