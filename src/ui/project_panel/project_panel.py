"""工程面板 — 合成列表 (不显示图层)."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem, QMenu,
)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QAction


class ProjectPanel(QWidget):
    """显示工程中的合成列表。图层在时间轴面板中管理。"""

    comp_selected = Signal(str)  # comp name
    layer_selected = Signal(int)  # layer index (kept for backward compat)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.setStyleSheet("""
            QTreeWidget { background: #2a2a2a; color: #dcdcdc; border: none; }
            QTreeWidget::item:selected { background: #4a6a8a; }
        """)
        self._tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self._tree.customContextMenuRequested.connect(self._on_context_menu)
        self._tree.itemClicked.connect(self._on_item_clicked)
        layout.addWidget(self._tree)

        self._comps = {}  # comp_name -> QTreeWidgetItem

    def set_comps(self, comps: list):
        """设置合成列表."""
        self._tree.clear()
        self._comps.clear()
        for comp in comps:
            name = getattr(comp, 'name', str(comp))
            item = QTreeWidgetItem([f"📁 {name}"])
            item.setData(0, Qt.UserRole, name)
            self._tree.addTopLevelItem(item)
            self._comps[name] = item

    def refresh(self, layers):
        """兼容旧接口 — 显示图层（将被废弃）."""
        self._tree.clear()
        for layer in layers:
            item = QTreeWidgetItem([f"{layer.name} ({layer.layer_type})"])
            item.setData(0, Qt.UserRole, layer.layer_id)
            self._tree.addTopLevelItem(item)

    def _on_item_clicked(self, item, col):
        name = item.data(0, Qt.UserRole)
        if name in self._comps:
            self.comp_selected.emit(name)

    def _on_context_menu(self, pos):
        item = self._tree.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        menu.addAction("打开合成")
        menu.addAction("重命名")
        menu.addSeparator()
        menu.addAction("合成设置...")
        menu.addAction("导出此合成...")
        menu.exec(self._tree.mapToGlobal(pos))
