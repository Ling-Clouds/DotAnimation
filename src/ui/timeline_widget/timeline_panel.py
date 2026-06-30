"""时间轴面板 — 时间标尺 + 图层轨道 + 播放控制."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFrame, QSplitter, QTreeWidget, QTreeWidgetItem, QMenu,
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QFontMetrics, QAction

from src.core.timeline import TimelineEngine
from src.layers.base import BaseLayer


class TimeRuler(QWidget):
    """时间标尺 — 可拖拽的当前时间指示器."""

    time_changed = Signal(float)

    def __init__(self, timeline: TimelineEngine, parent=None):
        super().__init__(parent)
        self._tl = timeline
        self.setMinimumHeight(28)
        self.setMaximumHeight(28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._dragging = False
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(50)  # 20fps refresh for smooth scrubber

    def paintEvent(self, event):
        p = QPainter(self)
        w, h = self.width(), self.height()
        dur = self._tl.duration
        # 背景
        p.fillRect(0, 0, w, h, QColor(35, 35, 35))
        if dur <= 0:
            p.end()
            return
        # 刻度线
        p.setPen(QPen(QColor(80, 80, 80), 1))
        p.setFont(QFont("Consolas", 8))
        for i in range(int(dur) + 1):
            x = int(i / dur * w)
            p.drawLine(x, h - 10, x, h)
            p.setPen(QColor(120, 120, 120))
            p.drawText(x + 3, h - 14, f"{i}s")
            p.setPen(QPen(QColor(80, 80, 80), 1))
        # 当前时间指示器 (红色竖线 + 三角)
        cx = int(self._tl.current_time / dur * w) if dur > 0 else 0
        p.setPen(QPen(QColor(255, 60, 60), 2))
        p.drawLine(cx, 0, cx, h)
        p.setBrush(QColor(255, 60, 60))
        from PySide6.QtCore import QPointF
        p.drawPolygon([QPointF(cx - 5, 0), QPointF(cx + 5, 0), QPointF(cx, 8)])
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._seek(event.position().x())

    def mouseMoveEvent(self, event):
        if self._dragging:
            self._seek(event.position().x())

    def mouseReleaseEvent(self, event):
        self._dragging = False

    def _seek(self, x: float):
        dur = self._tl.duration
        w = self.width()
        t = max(0, min(dur, x / w * dur)) if w > 0 else 0
        self._tl.seek(t)
        self.time_changed.emit(t)
        self.update()


class TimelinePanel(QWidget):
    """时间轴面板."""

    layer_selected = Signal(int)

    def __init__(self, timeline: TimelineEngine, parent=None):
        super().__init__(parent)
        self._timeline = timeline
        self._layers: list[BaseLayer] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        # ── 播放控制栏 ──
        ctrl = QHBoxLayout()
        bs = "QPushButton { background: #444; color: #fff; padding: 3px 6px; border-radius: 3px; }"
        self._btn_stop = QPushButton("⏹"); self._btn_stop.setStyleSheet(bs); self._btn_stop.clicked.connect(self._on_stop)
        self._btn_play = QPushButton("⏵"); self._btn_play.setStyleSheet(bs); self._btn_play.clicked.connect(self._on_play)
        self._btn_prev = QPushButton("⏮"); self._btn_prev.setStyleSheet(bs); self._btn_prev.clicked.connect(lambda: self._step(-1))
        self._btn_next = QPushButton("⏭"); self._btn_next.setStyleSheet(bs); self._btn_next.clicked.connect(lambda: self._step(1))
        self._time_label = QLabel("00:00:00:00")
        self._time_label.setStyleSheet("color: #0f0; font-family: Consolas; font-size: 13px;")
        for b in [self._btn_stop, self._btn_play, self._btn_prev, self._btn_next]:
            b.setFixedWidth(32); ctrl.addWidget(b)
        ctrl.addWidget(self._time_label)
        ctrl.addStretch()
        # 缓存指示
        ctrl.addWidget(QLabel("🟢缓存 ████  🔵过期 ████"))
        layout.addLayout(ctrl)

        # ── 时间标尺 ──
        self._ruler = TimeRuler(timeline)
        self._ruler.time_changed.connect(self._on_time_changed)
        layout.addWidget(self._ruler)

        # ── 图层轨道 ──
        self._track_tree = QTreeWidget()
        self._track_tree.setHeaderLabels(["图层 / 属性", ""])
        self._track_tree.setColumnWidth(0, 180)
        self._track_tree.setStyleSheet("""
            QTreeWidget { background: #222; color: #ccc; border: 1px solid #444; }
            QTreeWidget::item { padding: 1px 4px; }
            QTreeWidget::item:selected { background: #3a5a7a; }
        """)
        self._track_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self._track_tree.customContextMenuRequested.connect(self._on_track_menu)
        layout.addWidget(self._track_tree, stretch=1)

        # 更新定时器
        self._refresh_timer = QTimer(self)
        self._refresh_timer.timeout.connect(self.update_time_display)
        self._refresh_timer.start(100)

    def set_layers(self, layers: list[BaseLayer]):
        self._layers = layers
        self._rebuild_tracks()

    def _rebuild_tracks(self):
        self._track_tree.clear()
        for i, layer in enumerate(self._layers):
            root = QTreeWidgetItem([f"{layer.name}", ""])
            root.setData(0, Qt.UserRole, i)
            # 展开常用属性
            for name in ["opacity", "position_x", "position_y"]:
                if hasattr(layer, name):
                    child = QTreeWidgetItem([f"  {name}", ""])
                    root.addChild(child)
            self._track_tree.addTopLevelItem(root)

    def update_time_display(self):
        t = self._timeline.current_time
        fps = max(1, self._timeline.fps)
        total = int(t)
        h, m = total // 3600, (total % 3600) // 60
        s, f = total % 60, int((t - int(t)) * fps)
        self._time_label.setText(f"{h:02d}:{m:02d}:{s:02d}:{f:02d}")
        self._btn_play.setText("⏸" if self._timeline.is_playing else "⏵")

    def _on_time_changed(self, t):
        self.update_time_display()

    def _on_track_menu(self, pos):
        item = self._track_tree.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        menu.addAction("添加关键帧")
        menu.addAction("添加表达式...")
        menu.addAction("清除关键帧")
        menu.exec(self._track_tree.mapToGlobal(pos))

    def _on_stop(self): self._timeline.stop(); self.update_time_display()
    def _on_play(self):
        if self._timeline.is_playing: self._timeline.pause()
        else: self._timeline.play()
        self.update_time_display()
    def _step(self, d):
        if d > 0: self._timeline.step_forward(d)
        else: self._timeline.step_backward(abs(d))
        self.update_time_display()
