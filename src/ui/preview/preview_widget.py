"""预览视口 — QWidget + QPainter 绘制."""

from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QImage, QPainter


class PreviewWidget(QWidget):
    """预览视口，显示渲染结果."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._image: QImage | None = None
        self.setMinimumSize(400, 300)
        self.setStyleSheet("background-color: #1a1a1a;")

    def set_image(self, image: QImage):
        """设置要显示的图像."""
        self._image = image
        self.update()

    def paintEvent(self, event):
        """绘制渲染结果."""
        super().paintEvent(event)
        if self._image is None:
            return
        painter = QPainter(self)
        rect = self.rect()
        # 居中缩放
        iw, ih = self._image.width(), self._image.height()
        scale = min(rect.width() / iw, rect.height() / ih)
        dw, dh = int(iw * scale), int(ih * scale)
        dx = (rect.width() - dw) // 2
        dy = (rect.height() - dh) // 2
        painter.drawImage(QRect(dx, dy, dw, dh), self._image)
        painter.end()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # 通知主窗口重绘
        if self.parent() and hasattr(self.parent(), '_update_preview'):
            self.parent()._update_preview()
