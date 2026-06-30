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

    def __init__(self, layer_name: str, prop_name: str, prop,
                 engine: ExpressionEngine, parent=None):
        super().__init__(parent)
        self._layer_name = layer_name
        self._prop_name = prop_name
        # 确保 prop 是 Property 对象
        if not isinstance(prop, Property):
            prop = Property(prop)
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
            if not isinstance(prop, Property):
                prop = Property(prop)
            row = PropertyRow(layer.name, name, prop, self._engine)
            row.value_changed.connect(self._on_value_changed)
            self._prop_layout.addWidget(row)
            self._rows[name] = row

        # 曲线/点专属：编辑方程按钮
        if isinstance(layer, PlotCurveLayer):
            btn = QPushButton("✏️ 编辑曲线方程...")
            btn.setStyleSheet("QPushButton { background: #5a6a3a; color: #ffa; padding: 6px; "
                            "border-radius: 3px; font-size: 13px; }")
            btn.clicked.connect(lambda: self._edit_curve_equation(layer))
            self._prop_layout.insertWidget(0, btn)
        elif isinstance(layer, PlotPointLayer):
            btn = QPushButton("✏️ 编辑点方程...")
            btn.setStyleSheet("QPushButton { background: #5a3a6a; color: #ffa; padding: 6px; "
                            "border-radius: 3px; font-size: 13px; }")
            btn.clicked.connect(lambda: self._edit_point_equation(layer))
            self._prop_layout.insertWidget(0, btn)

        self._prop_layout.addStretch()

    def _clear_rows(self):
        while self._prop_layout.count():
            item = self._prop_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._rows.clear()

    def _on_value_changed(self):
        w = self.window()
        if hasattr(w, '_update_preview'):
            w._update_preview()

    def _edit_curve_equation(self, layer):
        from PySide6.QtWidgets import QDialog, QFormLayout, QComboBox, QLineEdit, QDialogButtonBox
        dlg = QDialog(self)
        dlg.setWindowTitle(f"编辑曲线方程 - {layer.name}")
        dlg.setStyleSheet("QDialog { background: #2a2a2a; color: #dcdcdc; }")
        layout = QFormLayout(dlg)

        curve_type = QComboBox()
        curve_type.addItems(["explicit", "parametric"])
        curve_type.setCurrentText(layer.curve_type)
        layout.addRow("类型:", curve_type)

        eq_label = QLineEdit()
        eq_label.setText(str(layer.explicit_eq.value if isinstance(layer.explicit_eq, Property) else layer.explicit_eq))
        layout.addRow("y =", eq_label)

        px_label = QLineEdit()
        px_label.setText(str(layer.param_x.value if isinstance(layer.param_x, Property) else layer.param_x))
        layout.addRow("x(s) =", px_label)
        py_label = QLineEdit()
        py_label.setText(str(layer.param_y.value if isinstance(layer.param_y, Property) else layer.param_y))
        layout.addRow("y(s) =", py_label)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        layout.addRow(btns)

        if dlg.exec() == QDialog.Accepted:
            layer.curve_type = curve_type.currentText()
            if layer.curve_type == "explicit":
                layer.explicit_eq = Property(eq_label.text())
            else:
                layer.param_x = Property(px_label.text())
                layer.param_y = Property(py_label.text())
            layer.set_expression_engine(self._engine)
            self.set_layer(layer)  # refresh

    def _edit_point_equation(self, layer):
        from PySide6.QtWidgets import QDialog, QFormLayout, QLineEdit, QDialogButtonBox
        dlg = QDialog(self)
        dlg.setWindowTitle(f"编辑点方程 - {layer.name}")
        dlg.setStyleSheet("QDialog { background: #2a2a2a; color: #dcdcdc; }")
        layout = QFormLayout(dlg)

        x_edit = QLineEdit(str(layer.x_expr.value if isinstance(layer.x_expr, Property) else layer.x_expr))
        y_edit = QLineEdit(str(layer.y_expr.value if isinstance(layer.y_expr, Property) else layer.y_expr))
        layout.addRow("x(t) =", x_edit)
        layout.addRow("y(t) =", y_edit)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        layout.addRow(btns)

        if dlg.exec() == QDialog.Accepted:
            layer.x_expr = Property(x_edit.text())
            layer.y_expr = Property(y_edit.text())
            layer.set_expression_engine(self._engine)
            self.set_layer(layer)  # refresh

