"""2D Plot 专属图层: 网格、坐标轴、曲线、点."""

import math
from collections import deque
from typing import List

from src.layers.base import BaseLayer, Property


# ── 坐标映射 ──

def math_to_screen(mx: float, my: float,
                   x_range: tuple[float, float],
                   y_range: tuple[float, float],
                   w: int, h: int) -> tuple[float, float]:
    """数学坐标 → 屏幕像素坐标."""
    sx = (mx - x_range[0]) / (x_range[1] - x_range[0]) * w
    sy = (y_range[1] - my) / (y_range[1] - y_range[0]) * h
    return sx, sy


def screen_to_math(sx: float, sy: float,
                   x_range: tuple[float, float],
                   y_range: tuple[float, float],
                   w: int, h: int) -> tuple[float, float]:
    """屏幕像素坐标 → 数学坐标."""
    mx = x_range[0] + sx / w * (x_range[1] - x_range[0])
    my = y_range[1] - sy / h * (y_range[1] - y_range[0])
    return mx, my


# ── 网格图层 ──

class PlotGridLayer(BaseLayer):
    """坐标网格 + 刻度."""
    layer_type = "plot_grid"

    def __init__(self, name="网格", var_name="grid"):
        super().__init__(name, var_name)
        self.show_grid = Property(True)
        self.show_ticks = Property(True)
        self.show_tick_labels = Property(True)
        self.grid_color = Property([0.2, 0.2, 0.2])
        self.grid_line_width = Property(0.5)
        self.tick_length = Property(0.15)
        self.tick_color = Property([0.4, 0.4, 0.4])
        self.tick_font_size = Property(10.0)
        self.sub_grid_enabled = Property(True)
        self.sub_grid_divisions = Property(5)
        self.sub_grid_color = Property([0.15, 0.15, 0.15])
        self.grid_opacity = Property(0.5)


# ── 坐标轴图层 ──

class PlotAxesLayer(BaseLayer):
    """X/Y 坐标轴."""
    layer_type = "plot_axes"

    def __init__(self, name="坐标轴", var_name="axes"):
        super().__init__(name, var_name)
        self.axis_color = Property([1.0, 1.0, 1.0])
        self.axis_width = Property(1.5)
        self.show_arrows = Property(True)
        self.arrow_size = Property(0.3)
        self.show_labels = Property(True)
        self.label_font_size = Property(14.0)
        self.show_origin_label = Property(True)
        self.axis_opacity = Property(1.0)


# ── 2D 曲线图层 ──

class PlotCurveLayer(BaseLayer):
    """参数方程或显式函数曲线."""
    layer_type = "plot_curve"

    def __init__(self, name="2D曲线", var_name="curve"):
        super().__init__(name, var_name)
        # 曲线定义
        self.curve_type: str = "explicit"  # explicit | parametric
        self.explicit_eq: str = "sin(x)"
        self.explicit_x_start = Property(-10.0)
        self.explicit_x_end = Property(10.0)
        self.param_x: str = "cos(s)"
        self.param_y: str = "sin(s)"
        self.param_s_start = Property(0.0)
        self.param_s_end = Property(6.283185)
        # Trim
        self.trim_start = Property(0.0)
        self.trim_end = Property(1.0)
        self.trim_offset = Property(0.0)
        # 视觉
        self.curve_color = Property([1.0, 0.4, 0.0])
        self.curve_width = Property(2.0)
        self.curve_opacity = Property(1.0)
        self.curve_style: str = "solid"
        # 头部形状
        self.head_shape: str = "none"
        self.head_size = Property(12.0)
        self.head_color = Property([1.0, 0.4, 0.0])
        self.head_fill = Property(True)
        self.head_fill_color = Property([1.0, 0.4, 0.0])
        self.head_line_width = Property(1.5)
        # 尾部形状
        self.tail_shape: str = "none"
        self.tail_size = Property(12.0)
        self.tail_color = Property([1.0, 0.4, 0.0])
        self.tail_fill = Property(True)
        self.tail_fill_color = Property([1.0, 0.4, 0.0])
        self.tail_line_width = Property(1.5)


# ── 自由点图层 ──

class PlotPointLayer(BaseLayer):
    """自由运动的点."""
    layer_type = "plot_point"

    def __init__(self, name="点", var_name="point"):
        super().__init__(name, var_name)
        self.motion_mode: str = "expression"
        self.x_expr: str = "cos(t)"
        self.y_expr: str = "sin(t)"
        # 视觉
        self.point_size = Property(8.0)
        self.point_color = Property([1.0, 0.0, 0.0])
        self.point_opacity = Property(1.0)
        self.point_shape: str = "circle"
        self.show_label = Property(True)
        self.point_label: str = "A"
        # 尾迹
        self.trail_enabled = Property(True)
        self.trail_length = Property(5.0)  # 秒, -1 = infinity
        self.trail_color = Property([1.0, 0.0, 0.0])
        self.trail_width = Property(1.0)
        self.trail_opacity = Property(0.5)
        self.trail_fade = Property(True)
        # ODE
        self.ode_d2x_dt2: str = ""
        self.ode_d2y_dt2: str = ""
        self.ode_vx0 = Property(0.0)
        self.ode_vy0 = Property(0.0)
        self.ode_integrator: str = "rk4"
        self.ode_sub_steps = Property(4)

        # 尾迹缓冲区（运行态）
        self._trail_buffer: deque = deque()
        self._last_x: float = 0.0
        self._last_y: float = 0.0


def sample_curve(curve: PlotCurveLayer, num_samples: int, time: float,
                 ctx: dict, engine) -> List[tuple[float, float]]:
    """采样曲线，返回 [(sx, sy), ...] 屏幕坐标列表（简化版返回数学坐标）.

    返回数学坐标，由调用者负责转换为屏幕坐标.
    """
    points = []
    if curve.curve_type == "explicit":
        x_start = float(curve.explicit_x_start.evaluate(time, ctx))
        x_end = float(curve.explicit_x_end.evaluate(time, ctx))
        compiled = engine.compile(curve.explicit_eq) if engine else None
        for i in range(num_samples):
            t_norm = i / (num_samples - 1) if num_samples > 1 else 0
            x = x_start + (x_end - x_start) * t_norm
            try:
                y = float(compiled({"x": x, "t": time})) if compiled else 0.0
                if math.isfinite(y):
                    points.append((x, y))
            except Exception:
                pass
    else:
        s_start = float(curve.param_s_start.evaluate(time, ctx))
        s_end = float(curve.param_s_end.evaluate(time, ctx))
        comp_x = engine.compile(curve.param_x) if engine else None
        comp_y = engine.compile(curve.param_y) if engine else None
        for i in range(num_samples):
            t_norm = i / (num_samples - 1) if num_samples > 1 else 0
            s = s_start + (s_end - s_start) * t_norm
            try:
                c = {"s": s, "t": time, "pi": math.pi, "e": math.e}
                x = float(comp_x(c)) if comp_x else 0.0
                y = float(comp_y(c)) if comp_y else 0.0
                if math.isfinite(x) and math.isfinite(y):
                    points.append((x, y))
            except Exception:
                pass
    return points
