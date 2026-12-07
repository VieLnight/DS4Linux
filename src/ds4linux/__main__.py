import sys

from PySide6.QtWidgets import QApplication

from . import APP_NAME
from .config import Config
from .ui.mainwindow import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    cfg = Config()
    win = MainWindow(cfg)
    win.load_profile()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
