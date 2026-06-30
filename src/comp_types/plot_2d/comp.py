"""2D Plot 合成."""

from typing import List

from src.core.expression import ExpressionEngine
from src.layers.base import BaseLayer, Property
from src.layers.background import BackgroundLayer
from .layers import PlotGridLayer, PlotAxesLayer, PlotCurveLayer, PlotPointLayer
from .renderer import Plot2DRenderer


class Plot2DComp:
    """2D Plot 合成 — 数学坐标空间中绘制曲线和点."""

    def __init__(self, name: str = "2D Plot 合成",
                 width: int = 800, height: int = 600, fps: float = 30,
                 duration: float = 10.0):
        self.name = name
        self.width = width
        self.height = height
        self.fps = fps
        self.duration = duration

        # 视口
        self.x_range: list[float] = [-10.0, 10.0]
        self.y_range: list[float] = [-10.0, 10.0]
        self.lock_aspect_ratio: bool = True

        # 引擎
        self.expr_engine = ExpressionEngine()
        self.renderer = Plot2DRenderer()

        # 自动图层
        self.layers: List[BaseLayer] = []
        self._create_auto_layers()

        # 更新渲染器视口
        self._sync_renderer_viewport()

    def _create_auto_layers(self):
        """创建自动图层: 背景、网格、坐标轴."""
        bg = BackgroundLayer("背景", "bg")
        bg.solid_color.value = [0.0, 0.0, 0.0]
        self.layers.append(bg)

        grid = PlotGridLayer()
        self.layers.append(grid)

        axes = PlotAxesLayer()
        self.layers.append(axes)

        for layer in self.layers:
            layer.set_expression_engine(self.expr_engine)

    def _sync_renderer_viewport(self):
        self.renderer.x_range = tuple(self.x_range)
        self.renderer.y_range = tuple(self.y_range)

    def add_curve(self, name: str = "2D曲线", var_name: str = "curve",
                  curve_type: str = "explicit",
                  explicit_eq: str = "sin(x)",
                  param_x: str = "cos(s)", param_y: str = "sin(s)") -> PlotCurveLayer:
        """添加曲线图层."""
        curve = PlotCurveLayer(name, var_name)
        curve.curve_type = curve_type
        curve.explicit_eq = Property(explicit_eq)
        curve.param_x = Property(param_x)
        curve.param_y = Property(param_y)
        curve.set_expression_engine(self.expr_engine)
        self.layers.append(curve)
        return curve

    def add_point(self, name: str = "点", var_name: str = "point",
                  x_expr: str = "cos(t)", y_expr: str = "sin(t)") -> PlotPointLayer:
        """添加自由点图层."""
        point = PlotPointLayer(name, var_name)
        point.x_expr = x_expr
        point.y_expr = y_expr
        point.set_expression_engine(self.expr_engine)
        self.layers.append(point)
        return point

    def render(self, time: float) -> object:
        """渲染当前帧."""
        self._sync_renderer_viewport()
        ctx = {"t": time, "pi": 3.141592653589793, "e": 2.718281828459045,
               "frame": int(time * self.fps), "fps": self.fps,
               "duration": self.duration}
        return self.renderer.render(self.layers, time, ctx,
                                    self.width, self.height)

    def zoom(self, factor: float, center_x: float = 0.5, center_y: float = 0.5):
        """缩放视口."""
        x_span = self.x_range[1] - self.x_range[0]
        y_span = self.y_range[1] - self.y_range[0]
        new_x_span = x_span * factor
        new_y_span = y_span * factor
        cx = self.x_range[0] + x_span * center_x
        cy = self.y_range[0] + y_span * center_y
        self.x_range = [cx - new_x_span * center_x, cx + new_x_span * (1 - center_x)]
        self.y_range = [cy - new_y_span * center_y, cy + new_y_span * (1 - center_y)]

    def pan(self, dx: float, dy: float):
        """平移视口 (dx, dy 为屏幕像素偏移)."""
        x_span = self.x_range[1] - self.x_range[0]
        y_span = self.y_range[1] - self.y_range[0]
        self.x_range[0] -= dx / self.width * x_span
        self.x_range[1] -= dx / self.width * x_span
        self.y_range[0] += dy / self.height * y_span
        self.y_range[1] += dy / self.height * y_span
