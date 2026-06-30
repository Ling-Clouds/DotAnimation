"""工程面板 — 合成 / 图层列表."""

from PySide6.QtWidgets import QListWidget, QListWidgetItem, QVBoxLayout, QWidget
from PySide6.QtCore import Signal, Qt


class ProjectPanel(QWidget):
    """显示当前合成的图层列表."""

    layer_selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._list = QListWidget()
        self._list.setStyleSheet("""
            QListWidget { background: #2a2a2a; color: #dcdcdc; border: none; }
            QListWidget::item:selected { background: #4a6a8a; }
        """)
        self._list.currentRowChanged.connect(self.layer_selected.emit)
        layout.addWidget(self._list)

    def refresh(self, layers):
        """根据图层列表刷新显示."""
        self._list.clear()
        for layer in layers:
            item = QListWidgetItem(f"{layer.name} ({layer.layer_type})")
            item.setData(Qt.UserRole, layer.layer_id)
            self._list.addItem(item)
