"""表达式编辑器 — 弹出对话框."""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, QPushButton,
    QSplitter, QListWidget, QLineEdit, QWidget,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QTextCharFormat, QColor, QSyntaxHighlighter

from src.core.expression import ExpressionEngine
from src.layers.base import Property


class _ExprHighlighter(QSyntaxHighlighter):
    """简单的表达式语法高亮."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._keywords = [
            "if", "else", "elif", "and", "or", "not", "True", "False", "None"
        ]
        self._builtins = [
            "sin", "cos", "tan", "asin", "acos", "atan", "atan2",
            "sqrt", "abs", "exp", "log", "log10", "log2",
            "floor", "ceil", "round", "clamp", "lerp", "smoothstep",
            "inverse_lerp", "mod", "sign", "deg2rad", "rad2deg",
            "sinh", "cosh", "tanh",
            "random", "noise", "noise2d", "perlin",
        ]
    def highlightBlock(self, text):
        fmt_kw = QTextCharFormat(); fmt_kw.setForeground(QColor("#ff79c6"))
        fmt_fn = QTextCharFormat(); fmt_fn.setForeground(QColor("#50fa7b"))
        fmt_num = QTextCharFormat(); fmt_num.setForeground(QColor("#bd93f9"))
        fmt_cmt = QTextCharFormat(); fmt_cmt.setForeground(QColor("#6272a4"))
        for kw in self._keywords:
            idx = text.find(kw)
            while idx >= 0:
                self.setFormat(idx, len(kw), fmt_kw)
                idx = text.find(kw, idx + 1)
        for fn in self._builtins:
            idx = text.find(fn)
            while idx >= 0:
                self.setFormat(idx, len(fn), fmt_fn)
                idx = text.find(fn, idx + 1)
        for i, ch in enumerate(text):
            if ch.isdigit() or ch == '.':
                start = i
                while i < len(text) and (text[i].isdigit() or text[i] == '.'):
                    i += 1
                self.setFormat(start, i - start, fmt_num)
        if text.strip().startswith('#'):
            self.setFormat(0, len(text), fmt_cmt)


class ExpressionEditor(QDialog):
    """表达式编辑器弹窗."""

    def __init__(self, layer_name: str, prop_name: str, prop: Property,
                 engine: ExpressionEngine, context: dict,
                 parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"表达式编辑器 - {layer_name}.{prop_name}")
        self.resize(600, 400)
        self.setStyleSheet("QDialog { background: #2a2a2a; color: #dcdcdc; }")
        self._prop = prop
        self._engine = engine
        self._ctx = context

        layout = QVBoxLayout(self)

        # 标题信息
        info = QLabel(f"图层: {layer_name}  |  属性: {prop_name}")
        info.setStyleSheet("color: #aaa; font-size: 11px;")
        layout.addWidget(info)
        var_info = QLabel(f"变量名: {layer_name}.{prop_name}  |  类型: float")
        var_info.setStyleSheet("color: #888; font-size: 10px;")
        layout.addWidget(var_info)

        splitter = QSplitter(Qt.Horizontal)

        # 编辑区
        self._editor = QTextEdit()
        self._editor.setFont(QFont("Consolas", 12))
        self._editor.setStyleSheet(
            "QTextEdit { background: #1e1e2e; color: #f8f8f2; border: 1px solid #444; }")
        self._highlighter = _ExprHighlighter(self._editor.document())
        if prop.expression:
            self._editor.setPlainText(prop.expression)
        splitter.addWidget(self._editor)

        # 右侧面板：变量 + 函数
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(4, 4, 4, 4)

        rl.addWidget(QLabel("可用变量:"))
        self._var_list = QListWidget()
        self._var_list.setStyleSheet("QListWidget { background: #222; color: #aaa; border: 1px solid #444; }")
        self._var_list.addItems([f"{k} = {v:.3f}" if isinstance(v, float) else f"{k} = {v}"
                                 for k, v in sorted(context.items()) if not k.startswith('_')])
        rl.addWidget(self._var_list)

        rl.addWidget(QLabel("函数参考:"))
        self._fn_list = QListWidget()
        self._fn_list.setStyleSheet("QListWidget { background: #222; color: #aaa; border: 1px solid #444; }")
        self._fn_list.addItems([
            "sin(x)  cos(x)  tan(x)", "sqrt(x)  exp(x)  log(x)",
            "abs(x)  floor(x)  ceil(x)", "clamp(x,a,b)  lerp(a,b,t)",
            "smoothstep(a,b,t)  mod(x,n)", "noise(seed,x)  random(seed,a,b)",
        ])
        rl.addWidget(self._fn_list)
        splitter.addWidget(right)
        splitter.setSizes([400, 200])
        layout.addWidget(splitter)

        # 实时值 + 按钮
        footer = QHBoxLayout()
        self._value_label = QLabel(f"当前值: {prop.value}")
        self._value_label.setStyleSheet("color: #50fa7b; font-size: 13px;")
        footer.addWidget(self._value_label)
        footer.addStretch()

        apply_btn = QPushButton("应用")
        apply_btn.setStyleSheet("QPushButton { background: #4a6a8a; color: #fff; padding: 6px 16px; }")
        apply_btn.clicked.connect(self._apply)
        footer.addWidget(apply_btn)

        clear_btn = QPushButton("清除表达式")
        clear_btn.clicked.connect(self._clear)
        footer.addWidget(clear_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        footer.addWidget(cancel_btn)
        layout.addLayout(footer)

        # 实时预览定时器
        self._preview_timer = QTimer(self)
        self._preview_timer.timeout.connect(self._update_preview)
        self._preview_timer.start(200)

    def _update_preview(self):
        text = self._editor.toPlainText().strip()
        if not text:
            self._value_label.setText("(空)")
            return
        try:
            result = self._engine.evaluate(text, self._ctx)
            self._value_label.setText(f"当前值: {result:.4f}")
            self._value_label.setStyleSheet("color: #50fa7b; font-size: 13px;")
        except Exception as e:
            self._value_label.setText(f"错误: {e}")
            self._value_label.setStyleSheet("color: #ff5555; font-size: 11px;")

    def _apply(self):
        text = self._editor.toPlainText().strip()
        self._prop.set_expression(text if text else None)
        self.accept()

    def _clear(self):
        self._prop.set_expression(None)
        self.accept()
