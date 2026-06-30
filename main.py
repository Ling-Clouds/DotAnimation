"""DotAnimation 启动入口."""

import sys
from PySide6.QtWidgets import QApplication

from src.ui.main_window.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("DotAnimation")
    app.setOrganizationName("DotAnimation")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
