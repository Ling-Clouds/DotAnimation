"""2D Plot 专属渲染."""

import math
from typing import List

from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QPainterPath

from src.core.rendering.renderer import LayerRenderer
from src.layers.base import BaseLayer
from .layers import (
    PlotGridLayer, PlotAxesLayer, PlotCurveLayer, PlotPointLayer,
    math_to_screen, sample_curve,
)


class Plot2DRenderer(LayerRenderer):
    """2D Plot 合成渲染器."""

    def __init__(self):
        super().__init__()
        self.x_range = (-10.0, 10.0)
        self.y_range = (-10.0, 10.0)
        self.bg_color = QColor(20, 20, 25)

    def _render_layer(self, painter: QPainter, layer: BaseLayer,
                      time: float, ctx: dict, w: int, h: int):
        match layer.layer_type:
            case "plot_grid":
                self._draw_grid(painter, layer, time, ctx, w, h)
            case "plot_axes":
                self._draw_axes(painter, layer, time, ctx, w, h)
            case "plot_curve":
                self._draw_curve(painter, layer, time, ctx, w, h)
            case "plot_point":
                self._draw_point(painter, layer, time, ctx, w, h)
            case _:
                super()._render_layer(painter, layer, time, ctx, w, h)

    # ── 网格 ──

    def _draw_grid(self, p: QPainter, layer: PlotGridLayer,
                   time: float, ctx: dict, w: int, h: int):
        if not self._ev(layer.show_grid, time, ctx):
            return
        opacity = self._ev(layer.grid_opacity, time, ctx)
        p.setOpacity(float(opacity))
        gc = layer.grid_color.value
        pen = QPen(QColor.fromRgbF(gc[0], gc[1], gc[2]),
                   self._ev(layer.grid_line_width, time, ctx))
        p.setPen(pen)

        x_min, x_max = self.x_range
        y_min, y_max = self.y_range
        spacing = 1.0  # 主网格间距

        # 主网格线
        x = math.floor(x_min)
        while x <= x_max:
            sx, _ = math_to_screen(x, 0, self.x_range, self.y_range, w, h)
            p.drawLine(QPointF(sx, 0), QPointF(sx, h))
            x += spacing
        y = math.floor(y_min)
        while y <= y_max:
            _, sy = math_to_screen(0, y, self.x_range, self.y_range, w, h)
            p.drawLine(QPointF(0, sy), QPointF(w, sy))
            y += spacing

    # ── 坐标轴 ──

    def _draw_axes(self, p: QPainter, layer: PlotAxesLayer,
                   time: float, ctx: dict, w: int, h: int):
        p.setOpacity(self._ev(layer.axis_opacity, time, ctx))
        ac = layer.axis_color.value
        pen = QPen(QColor.fromRgbF(ac[0], ac[1], ac[2]),
                   self._ev(layer.axis_width, time, ctx))
        p.setPen(pen)

        # X 轴
        origin_sx, origin_sy = math_to_screen(0, 0, self.x_range, self.y_range, w, h)
        x_end_sx, _ = math_to_screen(self.x_range[1], 0, self.x_range, self.y_range, w, h)
        x_start_sx, _ = math_to_screen(self.x_range[0], 0, self.x_range, self.y_range, w, h)
        p.drawLine(QPointF(x_start_sx, origin_sy), QPointF(x_end_sx, origin_sy))
        # Y 轴
        _, y_top_sy = math_to_screen(0, self.y_range[1], self.x_range, self.y_range, w, h)
        _, y_bot_sy = math_to_screen(0, self.y_range[0], self.x_range, self.y_range, w, h)
        p.drawLine(QPointF(origin_sx, y_top_sy), QPointF(origin_sx, y_bot_sy))

        # 原点标签
        if self._ev(layer.show_origin_label, time, ctx):
            p.setFont(QFont("Arial", 10))
            p.drawText(QPointF(origin_sx + 5, origin_sy - 5), "O")

    # ── 曲线 ──

    def _draw_curve(self, p: QPainter, layer: PlotCurveLayer,
                    time: float, ctx: dict, w: int, h: int):
        p.setOpacity(self._ev(layer.curve_opacity, time, ctx))
        cc = layer.curve_color.value
        pen = QPen(QColor.fromRgbF(cc[0], cc[1], cc[2]),
                   self._ev(layer.curve_width, time, ctx))
        if layer.curve_style == "dashed":
            pen.setStyle(Qt.DashLine)
        elif layer.curve_style == "dotted":
            pen.setStyle(Qt.DotLine)
        p.setPen(pen)

        engine = getattr(layer, '_expr_engine', None)
        math_pts = sample_curve(layer, 500, time, ctx, engine)
        if len(math_pts) < 2:
            return

        # Trim
        trim_s = self._ev(layer.trim_start, time, ctx)
        trim_e = self._ev(layer.trim_end, time, ctx)
        n = len(math_pts)
        si = max(0, min(n - 1, int(trim_s * (n - 1))))
        ei = max(0, min(n - 1, int(trim_e * (n - 1))))
        if si > ei:
            si, ei = ei, si

        # 绘制
        path = QPainterPath()
        sx, sy = math_to_screen(math_pts[si][0], math_pts[si][1],
                                self.x_range, self.y_range, w, h)
        path.moveTo(sx, sy)
        for i in range(si + 1, ei + 1):
            sx, sy = math_to_screen(math_pts[i][0], math_pts[i][1],
                                    self.x_range, self.y_range, w, h)
            path.lineTo(sx, sy)
        p.drawPath(path)

        # 头部形状
        if layer.head_shape != "none" and ei < n:
            hx, hy = math_pts[ei]
            self._draw_head_tail(p, layer.head_shape, hx, hy, layer.head_size,
                                 layer.head_color, layer.head_fill,
                                 layer.head_fill_color, time, ctx, w, h)

    # ── 点 ──

    def _draw_point(self, p: QPainter, layer: PlotPointLayer,
                    time: float, ctx: dict, w: int, h: int):
        engine = getattr(layer, '_expr_engine', None)
        c = {"t": time, "pi": math.pi, "e": math.e,
             "frame": int(time * 30), "fps": 30.0, "duration": 10.0}

        if layer.motion_mode == "expression":
            try:
                x_expr = layer.x_expr.evaluate(time, c) if isinstance(layer.x_expr, Property) else layer.x_expr
                y_expr = layer.y_expr.evaluate(time, c) if isinstance(layer.y_expr, Property) else layer.y_expr
                x = float(engine.compile(str(x_expr))(c)) if engine else 0
                y = float(engine.compile(str(y_expr))(c)) if engine else 0
            except Exception:
                return
        else:
            return  # ODE 在 Phase 4 实现

        sx, sy = math_to_screen(x, y, self.x_range, self.y_range, w, h)

        # 尾迹
        if self._ev(layer.trail_enabled, time, ctx):
            layer._trail_buffer.append((x, y, time))
            trail_len = self._ev(layer.trail_length, time, ctx)
            # 清理过期
            while layer._trail_buffer and (trail_len > 0 and
                   time - layer._trail_buffer[0][2] > trail_len):
                layer._trail_buffer.popleft()
            # 绘制尾迹
            tc = layer.trail_color.value
            tw = self._ev(layer.trail_width, time, ctx)
            to = self._ev(layer.trail_opacity, time, ctx)
            tp = QPen(QColor.fromRgbF(tc[0], tc[1], tc[2]), tw)
            p.setPen(tp)
            p.setOpacity(float(to))
            prev_sx, prev_sy = None, None
            for px, py, _ in layer._trail_buffer:
                tsx, tsy = math_to_screen(px, py, self.x_range, self.y_range, w, h)
                if prev_sx is not None:
                    p.drawLine(QPointF(prev_sx, prev_sy), QPointF(tsx, tsy))
                prev_sx, prev_sy = tsx, tsy

        # 点本体
        p.setOpacity(self._ev(layer.point_opacity, time, ctx))
        pc = layer.point_color.value
        ps = self._ev(layer.point_size, time, ctx)
        p.setBrush(QColor.fromRgbF(pc[0], pc[1], pc[2]))
        p.setPen(Qt.NoPen)
        if layer.point_shape == "circle":
            p.drawEllipse(QPointF(sx, sy), ps, ps)
        elif layer.point_shape == "square":
            p.drawRect(sx - ps, sy - ps, ps * 2, ps * 2)

        # 标签
        if self._ev(layer.show_label, time, ctx):
            p.setPen(QColor(255, 255, 255))
            p.setFont(QFont("Arial", 10))
            p.drawText(QPointF(sx + ps + 4, sy - ps), layer.point_label)

    # ── 头尾形状 ──

    def _draw_head_tail(self, p, shape, mx, my, size_prop, color_prop,
                        fill_prop, fill_color_prop, time, ctx, w, h):
        sx, sy = math_to_screen(mx, my, self.x_range, self.y_range, w, h)
        s = self._ev(size_prop, time, ctx)
        fc = fill_color_prop.value
        if self._ev(fill_prop, time, ctx):
            p.setBrush(QColor.fromRgbF(fc[0], fc[1], fc[2]))
        else:
            p.setBrush(Qt.NoBrush)
        cc = color_prop.value
        p.setPen(QPen(QColor.fromRgbF(cc[0], cc[1], cc[2]), 1.5))
        if shape == "circle":
            p.drawEllipse(QPointF(sx, sy), s, s)
        elif shape == "arrow":
            # 简单的三角形箭头
            arrow = QPainterPath()
            arrow.moveTo(sx + s, sy)
            arrow.lineTo(sx - s * 0.5, sy - s * 0.6)
            arrow.lineTo(sx - s * 0.5, sy + s * 0.6)
            arrow.closeSubpath()
            p.drawPath(arrow)

    def _ev(self, prop, time, ctx):
        val = prop.evaluate(time, ctx)
        try:
            return float(val)
        except (TypeError, ValueError):
            return 0.0
