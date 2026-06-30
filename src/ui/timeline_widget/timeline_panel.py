"""时间轴面板 — 图层关键帧轨道 + 播放控制."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QScrollArea,
    QFrame,
)
from PySide6.QtCore import Qt, Signal

from src.core.timeline import TimelineEngine
from src.layers.base import BaseLayer


class TimelinePanel(QWidget):
    """时间轴面板."""

    def __init__(self, timeline: TimelineEngine, parent=None):
        super().__init__(parent)
        self._timeline = timeline
        self._layers: list[BaseLayer] = []
        self._layer_rows: list[QFrame] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        # 播放控制
        ctrl_layout = QHBoxLayout()
        btn_style = "QPushButton { background: #444; color: #fff; padding: 4px 8px; border-radius: 3px; }"

        self._btn_stop = QPushButton("⏹")
        self._btn_play = QPushButton("⏵")
        self._btn_prev = QPushButton("⏮")
        self._btn_next = QPushButton("⏭")

        for btn in [self._btn_stop, self._btn_play, self._btn_prev, self._btn_next]:
            btn.setStyleSheet(btn_style)
            btn.setFixedWidth(36)

        self._btn_stop.clicked.connect(self._on_stop)
        self._btn_play.clicked.connect(self._on_play)
        self._btn_prev.clicked.connect(lambda: self._step(-1))
        self._btn_next.clicked.connect(lambda: self._step(1))

        ctrl_layout.addWidget(self._btn_stop)
        ctrl_layout.addWidget(self._btn_play)
        ctrl_layout.addWidget(self._btn_prev)
        ctrl_layout.addWidget(self._btn_next)

        self._time_label = QLabel("00:00:00:00")
        self._time_label.setStyleSheet("color: #0f0; font-family: monospace; font-size: 14px;")
        ctrl_layout.addWidget(self._time_label)
        ctrl_layout.addStretch()
        layout.addLayout(ctrl_layout)

        # 图层轨道区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { background: #222; border: 1px solid #444; }")
        self._track_container = QWidget()
        self._track_layout = QVBoxLayout(self._track_container)
        self._track_layout.setAlignment(Qt.AlignTop)
        scroll.setWidget(self._track_container)
        layout.addWidget(scroll, stretch=1)

    def set_layers(self, layers: list[BaseLayer]):
        """设置显示的图层列表."""
        self._layers = layers
        self._rebuild_tracks()

    def _rebuild_tracks(self):
        for row in self._layer_rows:
            self._track_layout.removeWidget(row)
            row.deleteLater()
        self._layer_rows.clear()

        for layer in self._layers:
            row = QFrame()
            row.setStyleSheet("QFrame { background: #2a2a2a; border-bottom: 1px solid #444; "
                             "padding: 2px 8px; color: #ddd; }")
            row_layout = QHBoxLayout(row)
            label = QLabel(f"{layer.name}")
            label.setMinimumWidth(80)
            row_layout.addWidget(label)
            row_layout.addStretch()
            self._track_layout.addWidget(row)
            self._layer_rows.append(row)

    def update_time_display(self):
        """更新时间显示."""
        t = self._timeline.current_time
        frame = self._timeline.current_frame
        total = self._timeline.frame_count
        fps = self._timeline.fps

        total_sec = int(t)
        h = total_sec // 3600
        m = (total_sec % 3600) // 60
        s = total_sec % 60
        f = frame % int(fps)
        self._time_label.setText(f"{h:02d}:{m:02d}:{s:02d}:{f:02d}")

        self._btn_play.setText("⏸" if self._timeline.is_playing else "⏵")

    def _on_stop(self):
        self._timeline.stop()
        self.update_time_display()

    def _on_play(self):
        if self._timeline.is_playing:
            self._timeline.pause()
        else:
            self._timeline.play()
        self.update_time_display()

    def _step(self, delta: int):
        if delta > 0:
            self._timeline.step_forward(delta)
        else:
            self._timeline.step_backward(abs(delta))
        self.update_time_display()
