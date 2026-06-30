"""文字图层."""

from .base import BaseLayer, Property


class TextLayer(BaseLayer):
    """文字图层 — 支持描边、背景填充."""

    layer_type = "text"

    def __init__(self, name: str = "文字", var_name: str = "text"):
        super().__init__(name, var_name)
        self.text_content = Property("Hello")
        self.font_family = "Arial"
        self.font_size = Property(24.0)
        self.font_style: str = "regular"
        self.text_align: str = "left"
        self.vertical_align: str = "top"
        self.line_spacing = Property(1.2)
        self.text_color = Property([1.0, 1.0, 1.0])
        self.text_opacity = Property(1.0)
        # 描边
        self.text_stroke_enabled = False
        self.text_stroke_color = Property([0.0, 0.0, 0.0])
        self.text_stroke_width = Property(1.0)
        self.text_stroke_opacity = Property(1.0)
        # 背景
        self.text_background_enabled = False
        self.text_background_color = Property([0.0, 0.0, 0.0])
        self.text_background_opacity = Property(0.5)
        self.text_background_padding_x = Property(4.0)
        self.text_background_padding_y = Property(2.0)

    def all_properties(self) -> dict[str, Property]:
        props = super().all_properties()
        props.update({
            "font_size": self.font_size,
            "text_color_r": Property(self.text_color.value[0]),
            "text_color_g": Property(self.text_color.value[1]),
            "text_color_b": Property(self.text_color.value[2]),
            "text_opacity": self.text_opacity,
        })
        return props
