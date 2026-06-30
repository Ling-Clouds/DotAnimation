"""属性面板 — 完整的属性编辑 + 表达式绑定."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QScrollArea, QFrame, QHBoxLayout,
    QLineEdit, QCheckBox, QPushButton, QMenu, QApplication,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDoubleValidator, QColor

from src.core.expression import ExpressionEngine
from src.layers.base import BaseLayer, Property
from src.comp_types.plot_2d.layers import PlotCurveLayer, PlotPointLayer
from .expression_editor import ExpressionEditor


class PropertyRow(QFrame):
    """单行属性控件 — 支持拖拽滑动、单击编辑、fx表达式."""

    value_changed = Signal()

    def __init__(self, layer_name: str, prop_name: str, prop: Property,
                 engine: ExpressionEngine, parent=None):
        super().__init__(parent)
        self._layer_name = layer_name
        self._prop_name = prop_name
        self._prop = prop
        self._engine = engine
        self.setFrameStyle(QFrame.StyledPanel)
        self.setStyleSheet(
            "PropertyRow { background: #353535; border-bottom: 1px solid #3a3a3a; "
            "border-radius: 2px; margin: 1px; padding: 2px; }"
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 3, 6, 3)

        # ⏱ 关键帧切换按钮
        kf_btn = QPushButton("⏱")
        kf_btn.setFixedWidth(24)
        kf_btn.setToolTip("添加/移除关键帧")
        kf_btn.setStyleSheet("QPushButton { background: transparent; color: #888; border: none; }")
        kf_btn.clicked.connect(self._on_kf)
        layout.addWidget(kf_btn)

        # 属性名
        label = QLabel(prop_name)
        label.setMinimumWidth(100)
        label.setStyleSheet("color: #aaa; font-size: 12px;")
        layout.addWidget(label)

        # 值编辑
        self._edit = QLineEdit()
        self._edit.setValidator(QDoubleValidator(-99999, 99999, 4))
        self._edit.setAlignment(Qt.AlignRight)
        self._edit.setStyleSheet(
            "QLineEdit { background: #2a2a2a; color: #fff; border: 1px solid #555; "
            "border-radius: 2px; padding: 2px 4px; }"
        )
        self._edit.setMaximumWidth(90)
        self._update_display()
        self._edit.editingFinished.connect(self._on_edit_finished)
        layout.addWidget(self._edit)

        # fx 表达式按钮
        self._fx_btn = QPushButton("fx")
        self._fx_btn.setFixedWidth(30)
        self._fx_btn.setCheckable(True)
        self._fx_btn.setToolTip("Alt+Click 或 右键 → 添加表达式")
        self._update_fx_state()
        self._fx_btn.clicked.connect(self._on_fx)
        layout.addWidget(self._fx_btn)

        # 右键菜单
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_context_menu)

        # 安装 Alt+Click 事件过滤器
        self._edit.installEventFilter(self)
        self._edit.setMouseTracking(True)

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if obj == self._edit and event.type() == QEvent.MouseButtonPress:
            if event.button() == Qt.LeftButton and event.modifiers() & Qt.AltModifier:
                self._on_fx()
                return True
        return super().eventFilter(obj, event)

    def _on_context_menu(self, pos):
        full_name = f"{self._layer_name}.{self._prop_name}"
        menu = QMenu(self)
        # 顶部显示变量名
        var_action = menu.addAction(f"变量名: {full_name}")
        var_action.setEnabled(False)
        menu.addSeparator()
        if self._prop.expression:
            menu.addAction("编辑表达式...", self._on_fx)
            menu.addAction("清除表达式", self._clear_expr)
        else:
            menu.addAction("添加表达式...", self._on_fx)
        menu.addSeparator()
        copy_action = menu.addAction("复制变量名")
        copy_action.triggered.connect(lambda: QApplication.clipboard().setText(full_name))
        menu.addAction("在此添加关键帧", self._on_kf)
        menu.addAction("重置为默认值", self._reset_default)
        menu.exec(self.mapToGlobal(pos))

    def _on_fx(self):
        ctx = {"t": 0.0, "frame": 0, "fps": 30.0, "duration": 10.0,
               "pi": 3.14159, "e": 2.71828}
        dlg = ExpressionEditor(self._layer_name, self._prop_name,
                               self._prop, self._engine, ctx, self)
        if dlg.exec() == ExpressionEditor.Accepted:
            self._update_fx_state()
            self.value_changed.emit()

    def _clear_expr(self):
        self._prop.set_expression(None)
        self._update_fx_state()
        self.value_changed.emit()

    def _on_kf(self):
        # 简化：当前时间添加关键帧
        self._prop.add_keyframe(0.0, self._prop.value)

    def _reset_default(self):
        if isinstance(self._prop.value, float):
            self._prop.value = 0.0
        self._update_display()
        self.value_changed.emit()

    def _on_edit_finished(self):
        text = self._edit.text()
        try:
            self._prop.value = float(text)
        except ValueError:
            pass
        self.value_changed.emit()

    def _update_display(self):
        val = self._prop.value
        if isinstance(val, (int, float)):
            self._edit.setText(f"{float(val):.4g}")
        else:
            self._edit.setText(str(val))

    def _update_fx_state(self):
        has_expr = bool(self._prop.expression)
        self._fx_btn.setChecked(has_expr)
        if has_expr:
            self._fx_btn.setStyleSheet(
                "QPushButton { background: #5a8aaa; color: #fff; font-weight: bold; }")
        else:
            self._fx_btn.setStyleSheet(
                "QPushButton { background: #444; color: #888; }")

    def update_value(self, value):
        self._prop.value = value
        self._update_display()


class PropertiesPanel(QWidget):
    """属性面板."""

    def __init__(self, engine: ExpressionEngine, parent=None):
        super().__init__(parent)
        self._engine = engine
        self._layer: BaseLayer | None = None
        self._rows: dict[str, PropertyRow] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._layer_label = QLabel("未选择图层")
        self._layer_label.setStyleSheet("color: #fff; font-size: 14px; font-weight: bold; padding: 8px;")
        layout.addWidget(self._layer_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { background: #2a2a2a; border: none; }")
        self._container = QWidget()
        self._prop_layout = QVBoxLayout(self._container)
        self._prop_layout.setAlignment(Qt.AlignTop)
        scroll.setWidget(self._container)
        layout.addWidget(scroll)

    def set_layer(self, layer: BaseLayer):
        self._layer = layer
        self._layer_label.setText(f"{layer.name} [{layer.layer_type}]")
        self._clear_rows()
        for name, prop in layer.all_properties().items():
            row = PropertyRow(layer.name, name, prop, self._engine)
            row.value_changed.connect(self._on_value_changed)
            self._prop_layout.addWidget(row)
            self._rows[name] = row

        # 曲线专属：显示方程
        if isinstance(layer, PlotCurveLayer):
            eq_label = QLabel(f"方程: {layer.explicit_eq if layer.curve_type == 'explicit' else f'x={layer.param_x}, y={layer.param_y}'}")
            eq_label.setStyleSheet("color: #ffa; padding: 4px;")
            self._prop_layout.addWidget(eq_label)
        elif isinstance(layer, PlotPointLayer):
            eq_label = QLabel(f"x = {layer.x_expr}\ny = {layer.y_expr}")
            eq_label.setStyleSheet("color: #ffa; padding: 4px;")
            self._prop_layout.addWidget(eq_label)

        self._prop_layout.addStretch()

    def _clear_rows(self):
        while self._prop_layout.count():
            item = self._prop_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._rows.clear()

    def _on_value_changed(self):
        # 通知主窗口重绘
        w = self.window()
        if hasattr(w, '_update_preview'):
            w._update_preview()
