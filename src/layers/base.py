"""基础图层 — 通用属性、变换、求值管道."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from src.core.keyframe import KeyframeChannel, Interpolation
from src.core.expression import ExpressionEngine


# ── 属性系统 ──

@dataclass
class Property:
    """单个可动画属性.

    求值管道: default → keyframe → expression → final value.
    """
    value: Any                         # 静态默认值
    keyframes: KeyframeChannel = field(default_factory=KeyframeChannel)
    expression: str | None = None      # 表达式源代码
    expression_blend: str = "replace"  # replace | add | multiply
    _compiled_expr: Callable | None = field(default=None, repr=False)

    def evaluate(self, time: float, context: dict[str, Any],
                 engine: ExpressionEngine | None = None) -> Any:
        """求值管道."""
        # 1. 从默认值开始
        result = self.value

        # 2. 关键帧覆盖
        if self.keyframes.has_keyframes():
            kf_val = self.keyframes.evaluate(time)
            result = kf_val

        # 3. 表达式
        if self.expression and engine:
            if self._compiled_expr is None:
                self._compiled_expr = engine.compile(self.expression)
            expr_val = self._compiled_expr(context)

            match self.expression_blend:
                case "replace":
                    result = expr_val
                case "add":
                    result = result + expr_val
                case "multiply":
                    result = result * expr_val

        return result

    def set_expression(self, expr: str | None):
        """设置表达式（清除编译缓存）."""
        self.expression = expr
        self._compiled_expr = None

    def add_keyframe(self, time: float, value: Any,
                     interp: Interpolation = Interpolation.LINEAR):
        """添加关键帧."""
        self.keyframes.add(time, float(value), interp)


class PropertyGroup:
    """属性组 — 用于组织层级属性（如 位置.x, 位置.y）."""

    def __init__(self, name: str):
        self.name = name
        self.properties: dict[str, Property] = {}

    def add(self, name: str, default: Any) -> Property:
        prop = Property(default)
        self.properties[name] = prop
        return prop

    def __getattr__(self, name: str) -> Property:
        if name in self.properties:
            return self.properties[name]
        raise AttributeError(f"PropertyGroup '{self.name}' 没有属性 '{name}'")


# ── 基础图层 ──

class BaseLayer:
    """所有图层的基类.

    提供通用属性: 标识、变换、混合、求值管道.
    """

    layer_type: str = "base"  # 子类覆盖

    def __init__(self, name: str = "图层", var_name: str = "layer"):
        # 标识
        self.name = name
        self.var_name = var_name
        self.enabled: bool = True
        self.order: int = 0
        self._id: str = f"layer_{id(self)}"

        # 变换
        self.position_x = Property(0.0)
        self.position_y = Property(0.0)
        self.scale_x = Property(1.0)
        self.scale_y = Property(1.0)
        self.rotation = Property(0.0)
        self.anchor_x = Property(0.0)
        self.anchor_y = Property(0.0)
        self.opacity = Property(1.0)

        # 混合
        self.blend_mode: str = "normal"

        # 表达式引擎引用（由合成注入）
        self._expr_engine: ExpressionEngine | None = None

    @property
    def layer_id(self) -> str:
        return self._id

    def set_expression_engine(self, engine: ExpressionEngine):
        self._expr_engine = engine

    def evaluate_transform(self, time: float, ctx: dict[str, Any]) -> dict[str, float]:
        """求值所有变换属性."""
        return {
            "position_x": self._eval(self.position_x, time, ctx),
            "position_y": self._eval(self.position_y, time, ctx),
            "scale_x": self._eval(self.scale_x, time, ctx),
            "scale_y": self._eval(self.scale_y, time, ctx),
            "rotation": self._eval(self.rotation, time, ctx),
            "anchor_x": self._eval(self.anchor_x, time, ctx),
            "anchor_y": self._eval(self.anchor_y, time, ctx),
            "opacity": self._eval(self.opacity, time, ctx),
        }

    def _eval(self, prop: Property, time: float, ctx: dict[str, Any]) -> Any:
        val = prop.evaluate(time, ctx, self._expr_engine)
        if isinstance(val, str):
            return val
        try:
            return float(val)
        except (TypeError, ValueError):
            return val

    def all_properties(self) -> dict[str, Property]:
        """返回所有可动画属性的扁平字典."""
        return {
            "position_x": self.position_x,
            "position_y": self.position_y,
            "scale_x": self.scale_x,
            "scale_y": self.scale_y,
            "rotation": self.rotation,
            "anchor_x": self.anchor_x,
            "anchor_y": self.anchor_y,
            "opacity": self.opacity,
        }
