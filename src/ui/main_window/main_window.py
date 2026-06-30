"""主窗口 — QMainWindow + 可停靠面板."""

from PySide6.QtWidgets import (
    QMainWindow, QMenuBar, QStatusBar, QToolBar, QDockWidget,
    QApplication,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence, QPalette, QColor

from src.core.timeline import TimelineEngine, LoopMode
from src.core.expression import ExpressionEngine
from src.core.rendering import LayerRenderer
from src.layers.base import BaseLayer
from src.layers.background import BackgroundLayer
from src.layers.shape import ShapeLayer, ShapePath
from src.layers.text import TextLayer

from ..preview.preview_widget import PreviewWidget
from ..properties.properties_panel import PropertiesPanel
from ..timeline_widget.timeline_panel import TimelinePanel
from ..project_panel.project_panel import ProjectPanel


class MainWindow(QMainWindow):
    """DotAnimation 主窗口."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("DotAnimation")
        self.resize(1400, 900)

        # 核心引擎
        self.expr_engine = ExpressionEngine()
        self.timeline = TimelineEngine(duration=10.0, fps=30)
        self.renderer = LayerRenderer()
        self.layers: list[BaseLayer] = []

        # 设置深色主题
        self._setup_dark_theme()

        # UI
        self._setup_menu()
        self._setup_toolbar()
        self._setup_panels()
        self._setup_statusbar()
        self._setup_timer()

        # 添加默认图层用于演示
        self._add_demo_layers()

    # ── 主题 ──

    def _setup_dark_theme(self):
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(40, 40, 40))
        palette.setColor(QPalette.WindowText, QColor(220, 220, 220))
        palette.setColor(QPalette.Base, QColor(30, 30, 30))
        palette.setColor(QPalette.Text, QColor(220, 220, 220))
        palette.setColor(QPalette.Button, QColor(50, 50, 50))
        palette.setColor(QPalette.ButtonText, QColor(220, 220, 220))
        palette.setColor(QPalette.Highlight, QColor(70, 130, 180))
        QApplication.instance().setPalette(palette)
        self.setStyleSheet("""
            QMainWindow { background-color: #282828; }
            QDockWidget { color: #dcdcdc; }
            QToolBar { background: #353535; border: none; spacing: 4px; padding: 2px; }
            QStatusBar { background: #252525; color: #999; }
        """)

    # ── 菜单 ──

    def _setup_menu(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("文件")
        file_menu.addAction("保存", self._on_save, QKeySequence.Save)
        file_menu.addAction("导出", self._on_export)
        file_menu.addSeparator()
        file_menu.addAction("退出", self.close, "Ctrl+Q")

        comp_menu = menubar.addMenu("合成")
        comp_menu.addAction("合成设置...", self._on_comp_settings)
        comp_menu.addAction("添加到渲染队列", self._on_render_queue)

        view_menu = menubar.addMenu("视图")
        view_menu.addAction("适配窗口", self._on_reset_view, "Home")

    def _setup_toolbar(self):
        toolbar = QToolBar("工具栏")
        toolbar.setMovable(False)
        self.addToolBar(Qt.TopToolBarArea, toolbar)

        # 通用工具
        self._act_select = toolbar.addAction("🖱 选择")
        self._act_hand = toolbar.addAction("✋ 手形")
        self._act_zoom = toolbar.addAction("🔍 缩放")
        toolbar.addSeparator()
        # Plot2D 工具（Phase 3 实现功能）
        self._act_add_point = toolbar.addAction("● 加点")
        self._act_add_curve = toolbar.addAction("∿ 加2D曲线")
        self._act_add_point.setEnabled(False)
        self._act_add_curve.setEnabled(False)

    # ── 面板 ──

    def _setup_panels(self):
        # 预览视口
        self.preview = PreviewWidget(self)
        self.setCentralWidget(self.preview)

        # 工程面板（左侧）
        self.project_panel = ProjectPanel(self)
        project_dock = QDockWidget("工程", self)
        project_dock.setWidget(self.project_panel)
        self.addDockWidget(Qt.LeftDockWidgetArea, project_dock)

        # 属性面板（右侧）
        self.properties_panel = PropertiesPanel(self.expr_engine, self)
        prop_dock = QDockWidget("属性", self)
        prop_dock.setWidget(self.properties_panel)
        self.addDockWidget(Qt.RightDockWidgetArea, prop_dock)

        # 时间轴（底部）
        self.timeline_panel = TimelinePanel(self.timeline, self)
        time_dock = QDockWidget("时间轴", self)
        time_dock.setWidget(self.timeline_panel)
        self.addDockWidget(Qt.BottomDockWidgetArea, time_dock)

        # 连接选择信号
        self.project_panel.layer_selected.connect(self._on_layer_selected)

    def _setup_statusbar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")

    # ── 定时器（播放驱动） ──

    def _setup_timer(self):
        self._play_timer = QTimer(self)
        self._play_timer.timeout.connect(self._on_tick)
        self.timeline.on_play_state_changed = self._on_play_state_changed
        self.timeline.on_time_changed = lambda t: self._update_preview()

    def _on_tick(self):
        self.timeline.tick()
        self.timeline_panel.update_time_display()

    def _on_play_state_changed(self, playing: bool):
        if playing:
            self._play_timer.start(int(1000 / self.timeline.fps))
        else:
            self._play_timer.stop()

    # ── 预览更新 ──

    def _update_preview(self):
        t = self.timeline.current_time
        ctx = {"t": t, "frame": self.timeline.current_frame,
               "fps": self.timeline.fps, "duration": self.timeline.duration,
               "pi": 3.141592653589793, "e": 2.718281828459045}
        cw, ch = self.preview.width(), self.preview.height()
        img = self.renderer.render(self.layers, t, ctx, cw, ch)
        self.preview.set_image(img)
        self._update_status(t)

    def _update_status(self, t: float):
        frame = self.timeline.current_frame
        total = self.timeline.frame_count
        self.status_bar.showMessage(
            f"帧: {frame}/{total}  |  时间: {t:.3f}s  |  "
            f"播放中" if self.timeline.is_playing else "就绪"
        )

    # ── 图层管理 ──

    def add_layer(self, layer: BaseLayer):
        layer.set_expression_engine(self.expr_engine)
        layer.order = len(self.layers)
        self.layers.append(layer)
        self.project_panel.refresh(self.layers)
        self.timeline_panel.set_layers(self.layers)
        self._update_preview()

    def _add_demo_layers(self):
        # 背景
        bg = BackgroundLayer("背景", "bg")
        self.add_layer(bg)
        # 矩形
        rect = ShapeLayer("矩形", "rect")
        path = rect.add_path("rect")
        path.fill_color.value = [0.2, 0.5, 0.8]
        path.fill_enabled = True
        path.stroke_enabled = True
        path.stroke_color.value = [1.0, 1.0, 1.0]
        self.add_layer(rect)
        # 文字
        text = TextLayer("标题", "title")
        text.text_content.value = "DotAnimation v0.2"
        text.font_size.value = 32
        self.add_layer(text)

    def _on_layer_selected(self, index: int):
        if 0 <= index < len(self.layers):
            layer = self.layers[index]
            self.properties_panel.set_layer(layer)

    # ── 菜单回调 ──

    def _on_save(self):
        self.status_bar.showMessage("保存功能将在 Phase 6 实现", 3000)

    def _on_export(self):
        self.status_bar.showMessage("导出功能将在 Phase 5 实现", 3000)

    def _on_comp_settings(self):
        self.status_bar.showMessage("合成设置", 2000)

    def _on_render_queue(self):
        self.status_bar.showMessage("渲染队列", 2000)

    def _on_reset_view(self):
        self.status_bar.showMessage("视图已重置", 2000)

    # ── 键盘事件 ──

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_Space:
            if self.timeline.is_playing:
                self.timeline.pause()
            else:
                self.timeline.play()
        elif key == Qt.Key_Right:
            self.timeline.step_forward()
            self.timeline_panel.update_time_display()
        elif key == Qt.Key_Left:
            self.timeline.step_backward()
            self.timeline_panel.update_time_display()
        elif key == Qt.Key_Home:
            self.timeline.seek(0)
            self.timeline_panel.update_time_display()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        self.timeline.stop()
        super().closeEvent(event)
