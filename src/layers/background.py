"""背景图层."""

from .base import BaseLayer, Property


class BackgroundLayer(BaseLayer):
    """纯色 / 渐变背景."""

    layer_type = "background"

    def __init__(self, name: str = "背景", var_name: str = "background"):
        super().__init__(name, var_name)
        self.bg_type: str = "solid"  # solid | gradient
        self.solid_color = Property([0.0, 0.0, 0.0])  # RGB
        self.bg_opacity = Property(1.0)

        # 渐变参数
        self.gradient_type: str = "linear"
        self.gradient_start = Property(0.0)
        self.gradient_end = Property(1.0)

    def all_properties(self) -> dict[str, Property]:
        props = super().all_properties()
        props.update({
            "solid_color_r": Property(self.solid_color.value[0]),
            "solid_color_g": Property(self.solid_color.value[1]),
            "solid_color_b": Property(self.solid_color.value[2]),
            "bg_opacity": self.bg_opacity,
        })
        return props
