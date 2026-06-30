"""主窗口 — QMainWindow + 可停靠面板."""

from PySide6.QtWidgets import (
    QMainWindow, QMenuBar, QStatusBar, QToolBar, QDockWidget,
    QApplication,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence, QPalette, QColor

from src.core.timeline import TimelineEngine, LoopMode
from src.core.expression import ExpressionEngine
from src.layers.base import BaseLayer
from src.layers.background import BackgroundLayer
from src.layers.shape import ShapeLayer, ShapePath
from src.layers.text import TextLayer
from src.comp_types.plot_2d import Plot2DComp, PlotCurveLayer, PlotPointLayer

from ..preview.preview_widget import PreviewWidget
from ..properties.properties_panel import PropertiesPanel
from ..timeline_widget.timeline_panel import TimelinePanel
from ..project_panel.project_panel import ProjectPanel


class MainWindow(QMainWindow):
    """DotAnimation 主窗口."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("DotAnimation - 2D Plot")
        self.resize(1400, 900)

        # 核心引擎
        self.expr_engine = ExpressionEngine()
        self.timeline = TimelineEngine(duration=10.0, fps=30)
        self.comp = Plot2DComp(width=800, height=600, fps=30, duration=10.0)
        self.layers = self.comp.layers

        # 设置深色主题
        self._setup_dark_theme()

        # UI
        self._setup_menu()
        self._setup_toolbar()
        self._setup_panels()
        self._setup_statusbar()
        self._setup_timer()

        # 添加演示图层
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
        # Plot2D 工具
        self._act_add_point = toolbar.addAction("● 加点")
        self._act_add_curve = toolbar.addAction("∿ 加2D曲线")
        self._act_add_point.triggered.connect(self._on_add_point)
        self._act_add_curve.triggered.connect(self._on_add_curve)

    # ── 面板 ──

    def _setup_panels(self):
        # 预览视口
        self.preview = PreviewWidget(self)
        self.preview.setContextMenuPolicy(Qt.CustomContextMenu)
        self.preview.customContextMenuRequested.connect(self._on_preview_menu)
        self.setCentralWidget(self.preview)

        # 工程面板（左侧）— 显示合成
        self.project_panel = ProjectPanel(self)
        self.project_panel.set_comps([self.comp])
        project_dock = QDockWidget("工程", self)
        project_dock.setWidget(self.project_panel)
        self.addDockWidget(Qt.LeftDockWidgetArea, project_dock)

        # 属性面板（右侧）
        self.properties_panel = PropertiesPanel(self.expr_engine, self)
        prop_dock = QDockWidget("属性", self)
        prop_dock.setWidget(self.properties_panel)
        self.addDockWidget(Qt.RightDockWidgetArea, prop_dock)

        # 时间轴（底部）— 显示图层
        self.timeline_panel = TimelinePanel(self.timeline, self)
        self.timeline_panel.set_layers(self.layers)
        time_dock = QDockWidget("时间轴", self)
        time_dock.setWidget(self.timeline_panel)
        self.addDockWidget(Qt.BottomDockWidgetArea, time_dock)

        # 连接信号
        self.timeline_panel._track_tree.itemClicked.connect(self._on_track_item_clicked)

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
        self.comp.width = self.preview.width()
        self.comp.height = self.preview.height()
        img = self.comp.render(t)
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
        # 2D Plot 已自带背景+网格+坐标轴
        # 添加一条正弦曲线
        curve = self.comp.add_curve("正弦波", "sine", curve_type="explicit",
                                     explicit_eq="sin(x)")
        curve.curve_color.value = [1.0, 0.6, 0.0]
        # 添加一个圆周运动点
        point = self.comp.add_point("动点", "moving_pt",
                                     x_expr="cos(t)*5", y_expr="sin(t)*5")
        point.point_color.value = [1.0, 0.2, 0.2]
        point.point_size.value = 6.0
        # 刷新 UI
        self.project_panel.refresh(self.layers)
        self.timeline_panel.set_layers(self.layers)

    def _on_track_item_clicked(self, item, col):
        idx = item.data(0, Qt.UserRole)
        if isinstance(idx, int) and 0 <= idx < len(self.layers):
            layer = self.layers[idx]
            self.properties_panel.set_layer(layer)

    def _on_add_point(self):
        pt = self.comp.add_point(f"点{len(self.layers)}", f"point_{len(self.layers)}")
        self.timeline_panel.set_layers(self.layers)
        self.properties_panel.set_layer(pt)
        self._update_preview()

    def _on_add_curve(self):
        c = self.comp.add_curve(f"2D曲线{len(self.layers)}", f"curve_{len(self.layers)}")
        self.timeline_panel.set_layers(self.layers)
        self.properties_panel.set_layer(c)
        self._update_preview()

    def _on_preview_menu(self, pos):
        from PySide6.QtWidgets import QMenu
        menu = QMenu(self)
        menu.addAction("新建点...", self._on_add_point)
        menu.addAction("新建2D曲线...", self._on_add_curve)
        menu.addSeparator()
        menu.addAction("重置视口", self._on_reset_view)
        menu.exec(self.preview.mapToGlobal(pos))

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
        self.comp.x_range = [-10.0, 10.0]
        self.comp.y_range = [-10.0, 10.0]
        self.status_bar.showMessage("视图已重置", 2000)
        self._update_preview()

    # ── 视口交互 ──

    def wheelEvent(self, event):
        """滚轮缩放."""
        delta = event.angleDelta().y()
        factor = 1.15 if delta > 0 else 1.0 / 1.15
        pw, ph = self.preview.width(), self.preview.height()
        cx = event.position().x() / pw if pw > 0 else 0.5
        cy = event.position().y() / ph if ph > 0 else 0.5
        self.comp.zoom(factor, cx, cy)
        self._update_preview()

    def mousePressEvent(self, event):
        if event.button() == Qt.MiddleButton:
            self._pan_start = (event.position().x(), event.position().y())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MiddleButton:
            dx = event.position().x() - self._pan_start[0]
            dy = event.position().y() - self._pan_start[1]
            self._pan_start = (event.position().x(), event.position().y())
            self.comp.pan(dx, dy)
            self._update_preview()
        super().mouseMoveEvent(event)

    _pan_start = (0.0, 0.0)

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
