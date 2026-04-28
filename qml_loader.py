#!/usr/bin/env python3
"""qml_loader.py

简单的 QML 加载示例，使用 PyQt6 的 QQmlApplicationEngine 加载同目录下的 `ui.qml`。

运行示例 (conda 环境 rknn)：
  conda run -n rknn python qml_loader.py
"""

import sys
from pathlib import Path

from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QApplication
from PyQt6.QtQml import QQmlApplicationEngine


def main() -> int:
    app = QApplication(sys.argv)
    engine = QQmlApplicationEngine()

    qml_path = Path(__file__).with_name("ui.qml").resolve()
    engine.load(QUrl.fromLocalFile(str(qml_path)))

    if not engine.rootObjects():
        print("Failed to load QML:", qml_path)
        return 1

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
