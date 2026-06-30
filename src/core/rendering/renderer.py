"""图层渲染器 — QPainter 实现."""

from __future__ import annotations

import math
from typing import List

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath, QLinearGradient,
    QImage,
)
from PySide6.QtWidgets import QWidget

from src.layers.base import BaseLayer
from src.layers.background import BackgroundLayer
from src.layers.shape import ShapeLayer, ShapePath
from src.layers.text import TextLayer


class LayerRenderer:
    """使用 QPainter 逐层渲染到 QImage."""

    def __init__(self):
        self.bg_color = QColor(30, 30, 30)  # 默认深灰

    def render(self, layers: List[BaseLayer], time: float,
               ctx: dict, width: int, height: int) -> QImage:
        """渲染所有图层，返回合成后的 QImage.

        Args:
            layers: 按 order 排序的图层列表.
            time: 当前时间.
            ctx: 变量上下文.
            width, height: 画布尺寸.
        """
        image = QImage(width, height, QImage.Format_ARGB32)
        image.fill(self.bg_color)

        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)

        for layer in layers:
            if not layer.enabled:
                continue
            opacity = layer._eval(layer.opacity, time, ctx)
            if opacity <= 0:
                continue
            painter.save()
            painter.setOpacity(float(opacity))
            self._render_layer(painter, layer, time, ctx, width, height)
            painter.restore()

        painter.end()
        return image

    def _render_layer(self, painter: QPainter, layer: BaseLayer,
                      time: float, ctx: dict, w: int, h: int):
        """分发渲染."""
        match layer.layer_type:
            case "background":
                self._draw_background(painter, layer, time, ctx, w, h)
            case "shape":
                self._draw_shape(painter, layer, time, ctx, w, h)
            case "text":
                self._draw_text(painter, layer, time, ctx, w, h)

    # ── 背景 ──

    def _draw_background(self, p: QPainter, layer: BackgroundLayer,
                         time: float, ctx: dict, w: int, h: int):
        if layer.bg_type == "solid":
            c = layer.solid_color.value
            p.fillRect(0, 0, w, h, QColor.fromRgbF(c[0], c[1], c[2]))
        elif layer.bg_type == "gradient":
            start = layer._eval(layer.gradient_start, time, ctx)
            end = layer._eval(layer.gradient_end, time, ctx)
            gradient = QLinearGradient(0, 0, 0, h)
            gradient.setColorAt(start, QColor(0, 0, 10))
            gradient.setColorAt(end, QColor(10, 10, 30))
            p.fillRect(0, 0, w, h, gradient)

    # ── 形状 ──

    def _draw_shape(self, p: QPainter, layer: ShapeLayer,
                    time: float, ctx: dict, w: int, h: int):
        for path in layer.paths:
            self._draw_shape_path(p, path, time, ctx)

    def _draw_shape_path(self, p: QPainter, path: ShapePath,
                         time: float, ctx: dict):
        def ev(prop):
            return float(prop.evaluate(time, ctx))

        shape_type = path.shape_type

        if shape_type == "rect":
            w_val = ev(path.rect_width)
            h_val = ev(path.rect_height)
            r_val = ev(path.rect_roundness)
            r = QRectF(0, 0, w_val, h_val)
            # 填充
            if path.fill_enabled:
                fc = path.fill_color.value
                p.setBrush(QColor.fromRgbF(fc[0], fc[1], fc[2]))
            else:
                p.setBrush(Qt.NoBrush)
            # 描边
            if path.stroke_enabled:
                sc = path.stroke_color.value
                sw = ev(path.stroke_width)
                p.setPen(QPen(QColor.fromRgbF(sc[0], sc[1], sc[2]), sw))
            else:
                p.setPen(Qt.NoPen)
            if r_val > 0:
                p.drawRoundedRect(r, r_val, r_val)
            else:
                p.drawRect(r)
        elif shape_type == "ellipse":
            rx = ev(path.ellipse_rx)
            ry = ev(path.ellipse_ry)
            if path.fill_enabled:
                fc = path.fill_color.value
                p.setBrush(QColor.fromRgbF(fc[0], fc[1], fc[2]))
            p.drawEllipse(QPointF(0, 0), rx, ry)
        elif shape_type == "line":
            x1 = ev(path.line_start_x)
            y1 = ev(path.line_start_y)
            x2 = ev(path.line_end_x)
            y2 = ev(path.line_end_y)
            sc = path.stroke_color.value
            sw = ev(path.stroke_width)
            p.setPen(QPen(QColor.fromRgbF(sc[0], sc[1], sc[2]), sw))
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    # ── 文字 ──

    def _draw_text(self, p: QPainter, layer: TextLayer,
                   time: float, ctx: dict, w: int, h: int):
        content = str(layer._eval(layer.text_content, time, ctx))
        size = int(layer._eval(layer.font_size, time, ctx))
        c = layer.text_color.value
        opacity = layer._eval(layer.text_opacity, time, ctx)

        font = QFont(layer.font_family, size)
        p.setFont(font)
        p.setPen(QColor.fromRgbF(c[0], c[1], c[2]))
        p.setOpacity(float(opacity))
        p.drawText(10, 30, content)
