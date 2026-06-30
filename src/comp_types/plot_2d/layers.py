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
        # 曲线定义 — 使用 Property 使表达式可绑定
        self.curve_type: str = "explicit"  # explicit | parametric
        self.explicit_eq = Property("sin(x)")
        self.explicit_x_start = Property(-10.0)
        self.explicit_x_end = Property(10.0)
        self.param_x = Property("cos(s)")
        self.param_y = Property("sin(s)")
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

    def all_properties(self) -> dict:
        props = super().all_properties()
        props.update({
            "explicit_eq": self.explicit_eq,
            "explicit_x_start": self.explicit_x_start,
            "explicit_x_end": self.explicit_x_end,
            "param_x": self.param_x,
            "param_y": self.param_y,
            "param_s_start": self.param_s_start,
            "param_s_end": self.param_s_end,
            "trim_start": self.trim_start,
            "trim_end": self.trim_end,
            "trim_offset": self.trim_offset,
            "curve_color_r": Property(self.curve_color.value[0]),
            "curve_color_g": Property(self.curve_color.value[1]),
            "curve_color_b": Property(self.curve_color.value[2]),
            "curve_width": self.curve_width,
            "curve_opacity": self.curve_opacity,
            "head_size": self.head_size,
            "tail_size": self.tail_size,
        })
        return props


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

    def all_properties(self) -> dict:
        props = super().all_properties()
        props.update({
            "x_expr": self.x_expr,
            "y_expr": self.y_expr,
            "point_size": self.point_size,
            "point_opacity": self.point_opacity,
            "point_color_r": Property(self.point_color.value[0]),
            "point_color_g": Property(self.point_color.value[1]),
            "point_color_b": Property(self.point_color.value[2]),
            "trail_enabled": self.trail_enabled,
            "trail_length": self.trail_length,
            "trail_opacity": self.trail_opacity,
            "trail_width": self.trail_width,
        })
        return props


def sample_curve(curve, num_samples: int, time: float,
                 ctx: dict, engine) -> List[tuple[float, float]]:
    """采样曲线，返回数学坐标列表 [(x, y), ...]."""
    points = []
    # 读取 Property 的当前值
    if curve.curve_type == "explicit":
        eq = curve.explicit_eq.evaluate(time, ctx) if isinstance(curve.explicit_eq, Property) else curve.explicit_eq
        x_start = curve.explicit_x_start.evaluate(time, ctx)
        x_end = curve.explicit_x_end.evaluate(time, ctx)
        compiled = engine.compile(str(eq)) if engine and eq else None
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
        px = curve.param_x.evaluate(time, ctx) if isinstance(curve.param_x, Property) else curve.param_x
        py = curve.param_y.evaluate(time, ctx) if isinstance(curve.param_y, Property) else curve.param_y
        s_start = curve.param_s_start.evaluate(time, ctx)
        s_end = curve.param_s_end.evaluate(time, ctx)
        comp_x = engine.compile(str(px)) if engine and px else None
        comp_y = engine.compile(str(py)) if engine and py else None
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
