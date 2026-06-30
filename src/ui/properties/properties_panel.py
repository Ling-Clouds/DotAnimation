"""属性面板 — 显示选中图层的属性."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QScrollArea, QFrame, QHBoxLayout,
    QLineEdit, QCheckBox, QPushButton,
)
from PySide6.QtCore import Qt, Signal

from src.core.expression import ExpressionEngine
from src.layers.base import BaseLayer, Property


class PropertyRow(QFrame):
    """单行属性控件."""

    value_changed = Signal()

    def __init__(self, name: str, prop: Property, expr_engine: ExpressionEngine,
                 parent=None):
        super().__init__(parent)
        self._name = name
        self._prop = prop
        self._engine = expr_engine
        self.setFrameStyle(QFrame.StyledPanel)
        self.setStyleSheet("PropertyRow { background: #353535; border: 1px solid #444; "
                          "border-radius: 3px; margin: 1px; padding: 2px; }")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)

        # 名称
        label = QLabel(name)
        label.setMinimumWidth(100)
        label.setStyleSheet("color: #aaa;")
        layout.addWidget(label)

        # 值输入
        val = prop.value
        if isinstance(val, float):
            self._edit = QLineEdit(f"{val:.2f}")
        elif isinstance(val, bool):
            self._edit = QCheckBox()
            self._edit.setChecked(val)
        else:
            self._edit = QLineEdit(str(val))
        self._edit.setStyleSheet("background: #2a2a2a; color: #fff; border: 1px solid #555;")
        layout.addWidget(self._edit)

        # fx 按钮
        fx_btn = QPushButton("fx")
        fx_btn.setFixedWidth(30)
        fx_btn.setCheckable(True)
        fx_btn.setChecked(prop.expression is not None)
        fx_btn.setStyleSheet("QPushButton { background: #444; color: #888; } "
                             "QPushButton:checked { background: #6a8aaa; color: #fff; }")
        fx_btn.clicked.connect(self._on_fx_clicked)
        layout.addWidget(fx_btn)

    def _on_fx_clicked(self):
        self._prop.set_expression("1.0" if self._prop.expression is None else None)

    def update_value(self, value):
        if isinstance(self._edit, QLineEdit):
            self._edit.setText(f"{float(value):.2f}")
        elif isinstance(self._edit, QCheckBox):
            self._edit.setChecked(bool(value))


class PropertiesPanel(QWidget):
    """属性面板."""

    def __init__(self, expr_engine: ExpressionEngine, parent=None):
        super().__init__(parent)
        self._engine = expr_engine
        self._rows: dict[str, PropertyRow] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # 图层名称
        self._layer_label = QLabel("未选择图层")
        self._layer_label.setStyleSheet("color: #fff; font-size: 14px; padding: 8px;")
        layout.addWidget(self._layer_label)

        # 可滚动属性区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { background: #2a2a2a; border: none; }")
        self._prop_container = QWidget()
        self._prop_layout = QVBoxLayout(self._prop_container)
        self._prop_layout.setAlignment(Qt.AlignTop)
        scroll.setWidget(self._prop_container)
        layout.addWidget(scroll)

    def set_layer(self, layer: BaseLayer):
        """切换到指定图层的属性."""
        self._layer_label.setText(f"{layer.name} ({layer.layer_type})")
        self._clear_rows()
        for name, prop in layer.all_properties().items():
            row = PropertyRow(name, prop, self._engine)
            self._prop_layout.addWidget(row)
            self._rows[name] = row
        self._prop_layout.addStretch()

    def _clear_rows(self):
        for row in self._rows.values():
            self._prop_layout.removeWidget(row)
            row.deleteLater()
        self._rows.clear()
