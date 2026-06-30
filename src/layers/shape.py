"""形状图层."""

from typing import List

from .base import BaseLayer, Property


class ShapePath:
    """形状图层中的单条路径."""

    def __init__(self, shape_type: str = "rect", expr_engine=None):
        self.shape_type = shape_type  # rect | ellipse | line | polygon | star
        self._expr_engine = expr_engine
        # 矩形
        self.rect_width = Property(100.0)
        self.rect_height = Property(50.0)
        self.rect_roundness = Property(0.0)
        # 椭圆
        self.ellipse_rx = Property(50.0)
        self.ellipse_ry = Property(30.0)
        # 直线
        self.line_start_x = Property(0.0)
        self.line_start_y = Property(0.0)
        self.line_end_x = Property(100.0)
        self.line_end_y = Property(0.0)
        # 多边形
        self.polygon_sides = Property(6)
        self.polygon_radius = Property(50.0)
        # 星形
        self.star_points = Property(5)
        self.star_outer_radius = Property(50.0)
        self.star_inner_radius = Property(25.0)
        # 描边
        self.stroke_enabled = True
        self.stroke_color = Property([1.0, 1.0, 1.0])
        self.stroke_width = Property(2.0)
        self.stroke_opacity = Property(1.0)
        # 填充
        self.fill_enabled = True
        self.fill_color = Property([1.0, 0.4, 0.0])
        self.fill_opacity = Property(1.0)
        # Trim
        self.trim_start = Property(0.0)
        self.trim_end = Property(1.0)
        self.trim_offset = Property(0.0)


class ShapeLayer(BaseLayer):
    """矢量图形图层."""

    layer_type = "shape"

    def __init__(self, name: str = "形状", var_name: str = "shape"):
        super().__init__(name, var_name)
        self.paths: List[ShapePath] = []

    def add_path(self, shape_type: str = "rect") -> ShapePath:
        path = ShapePath(shape_type, self._expr_engine)
        self.paths.append(path)
        return path

    def _eval(self, prop: Property, time: float, ctx: dict):
        val = prop.evaluate(time, ctx, self._expr_engine)
        try:
            return float(val)
        except (TypeError, ValueError):
            return val

    def all_properties(self) -> dict[str, Property]:
        props = super().all_properties()
        for i, path in enumerate(self.paths):
            prefix = f"path{i}"
            props[f"{prefix}_stroke_color_r"] = Property(path.stroke_color.value[0])
            props[f"{prefix}_stroke_width"] = path.stroke_width
            props[f"{prefix}_fill_color_r"] = Property(path.fill_color.value[0])
            props[f"{prefix}_trim_start"] = path.trim_start
            props[f"{prefix}_trim_end"] = path.trim_end
        return props
