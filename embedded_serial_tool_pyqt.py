"""
Embedded Serial Tool - PyQt6 UI Prototype

运行：
    pip install PyQt6
    python embedded_serial_tool_pyqt.py

说明：
- 界面按深色版“嵌入式串口工具”效果图复刻。
- 如果 PyQt6.QtSerialPort 可用，会自动使用真实串口；否则进入演示模式。
- 当前代码重点是 UI、布局、视觉风格和基础收发框架，后续可以继续接入协议解析、CRC、脚本命令等业务逻辑。
"""

from __future__ import annotations

import html
import random
import sys
from collections import deque
from dataclasses import dataclass
from typing import Iterable

from PyQt6.QtCore import QDateTime, QIODevice, QPointF, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

try:
    from PyQt6.QtSerialPort import QSerialPort, QSerialPortInfo

    HAS_QSERIAL = True
except Exception:  # pragma: no cover - fallback for machines without QtSerialPort
    QSerialPort = None
    QSerialPortInfo = None
    HAS_QSERIAL = False


@dataclass(frozen=True)
class Theme:
    bg: str = "#08111d"
    panel: str = "#101a29"
    panel_2: str = "#142033"
    panel_3: str = "#0c1522"
    border: str = "#243247"
    border_soft: str = "#1b293b"
    text: str = "#e8eef8"
    muted: str = "#9eabbc"
    muted_2: str = "#6d7d91"
    blue: str = "#2f80ff"
    blue_2: str = "#1f6bff"
    cyan: str = "#18c6ff"
    green: str = "#35d07f"
    orange: str = "#ff9f1a"
    red: str = "#ff5d63"
    purple: str = "#8f7cff"


T = Theme()


APP_QSS = f"""
* {{
    font-family: "Microsoft YaHei", "Segoe UI", "PingFang SC", Arial, sans-serif;
    font-size: 13px;
    color: {T.text};
}}
QMainWindow, QWidget#Root {{
    background: {T.bg};
}}
QFrame#Card {{
    background: {T.panel};
    border: 1px solid {T.border_soft};
    border-radius: 10px;
}}
QFrame#CardSoft {{
    background: {T.panel_2};
    border: 1px solid {T.border_soft};
    border-radius: 9px;
}}
QFrame#TopBar {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {T.panel}, stop:1 #121a2a);
    border: 1px solid {T.border_soft};
    border-radius: 10px;
}}
QLabel#Title {{
    font-size: 22px;
    font-weight: 700;
    color: {T.text};
}}
QLabel#SubTitle {{
    font-size: 12px;
    color: {T.muted};
}}
QLabel#SectionTitle {{
    font-size: 15px;
    font-weight: 700;
    color: {T.text};
}}
QLabel#Muted {{
    color: {T.muted};
}}
QLabel#TinyMuted {{
    color: {T.muted_2};
    font-size: 11px;
}}
QLabel#MetricValueBlue {{
    color: {T.blue};
    font-size: 22px;
    font-weight: 800;
}}
QLabel#MetricValueGreen {{
    color: {T.green};
    font-size: 22px;
    font-weight: 800;
}}
QLabel#MetricValueRed {{
    color: {T.red};
    font-size: 24px;
    font-weight: 800;
}}
QLabel#MetricValueOrange {{
    color: {T.orange};
    font-size: 24px;
    font-weight: 800;
}}
QPushButton, QToolButton {{
    background: #121d2d;
    border: 1px solid {T.border};
    border-radius: 7px;
    padding: 7px 12px;
    color: {T.text};
}}
QPushButton:hover, QToolButton:hover {{
    background: #18273b;
    border-color: #31506f;
}}
QPushButton:pressed, QToolButton:pressed {{
    background: #0d1724;
}}
QPushButton#Primary {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2f87ff, stop:1 #1d56d9);
    border: 1px solid #3b8dff;
    color: white;
    font-weight: 700;
}}
QPushButton#Primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #4b9aff, stop:1 #2468f2);
}}
QPushButton#Danger {{
    color: {T.red};
    border-color: #813a43;
    background: transparent;
    font-weight: 700;
}}
QPushButton#Danger:hover {{
    background: rgba(255, 93, 99, 0.10);
}}
QPushButton#Ghost {{
    background: transparent;
    border: 1px solid {T.border};
}}
QPushButton#TabButton {{
    background: transparent;
    border: 0;
    border-radius: 0;
    color: {T.muted};
    padding: 8px 12px;
    text-align: left;
}}
QPushButton#TabButton[active="true"] {{
    color: {T.blue};
    border-bottom: 2px solid {T.blue};
    font-weight: 700;
}}
QPushButton#SideItem {{
    background: transparent;
    border: 0;
    text-align: left;
    padding: 9px 10px;
}}
QPushButton#SideItem:hover {{
    background: #152236;
}}
QPushButton#SideItem[active="true"] {{
    background: #18263a;
    border-left: 3px solid {T.blue};
    color: {T.blue};
}}
QLineEdit, QTextEdit, QComboBox {{
    background: {T.panel_3};
    border: 1px solid {T.border};
    border-radius: 7px;
    padding: 7px 9px;
    selection-background-color: {T.blue};
    selection-color: white;
}}
QComboBox::drop-down {{
    width: 22px;
    border: none;
}}
QComboBox QAbstractItemView {{
    background: {T.panel};
    border: 1px solid {T.border};
    selection-background-color: #20314b;
    outline: 0;
}}
QTextEdit#LogView {{
    background: #0a1320;
    border: 1px solid {T.border_soft};
    border-radius: 8px;
    padding: 10px;
    font-family: "Cascadia Mono", "Consolas", "JetBrains Mono", monospace;
    font-size: 13px;
}}
QCheckBox {{
    spacing: 8px;
    color: {T.text};
}}
QCheckBox::indicator {{
    width: 15px;
    height: 15px;
    border-radius: 3px;
    border: 1px solid {T.border};
    background: {T.panel_3};
}}
QCheckBox::indicator:checked {{
    background: {T.blue};
    border: 1px solid {T.blue};
}}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #41506a;
    border-radius: 5px;
    min-height: 28px;
}}
QScrollBar::handle:vertical:hover {{
    background: #596b88;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: #41506a;
    border-radius: 5px;
    min-width: 28px;
}}
"""


def card(object_name: str = "Card") -> QFrame:
    frame = QFrame()
    frame.setObjectName(object_name)
    return frame


def label(text: str, object_name: str | None = None) -> QLabel:
    w = QLabel(text)
    if object_name:
        w.setObjectName(object_name)
    return w


def dot(color: str, size: int = 10) -> QLabel:
    w = QLabel()
    w.setFixedSize(size, size)
    w.setStyleSheet(f"background:{color}; border-radius:{size // 2}px;")
    return w


def tool_icon(text: str, color: str) -> QLabel:
    w = QLabel(text)
    w.setAlignment(Qt.AlignmentFlag.AlignCenter)
    w.setFixedSize(32, 26)
    w.setStyleSheet(f"font-size: 19px; font-weight: 800; color:{color};")
    return w


def section_header(title: str, right: str = "") -> QWidget:
    box = QWidget()
    layout = QHBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(8)
    layout.addWidget(label(title, "SectionTitle"))
    layout.addStretch(1)
    if right:
        layout.addWidget(label(right, "Muted"))
    return box


def combo(values: Iterable[str], current: str | None = None, width: int | None = None) -> QComboBox:
    c = QComboBox()
    c.addItems(list(values))
    if current:
        i = c.findText(current)
        if i >= 0:
            c.setCurrentIndex(i)
    if width:
        c.setFixedWidth(width)
    return c


class SpeedChart(QWidget):
    """Small real-time looking chart used by the bottom dashboard."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(118)
        self.tx = deque([random.uniform(3.0, 8.0) for _ in range(48)], maxlen=48)
        self.rx = deque([random.uniform(1.3, 3.3) for _ in range(48)], maxlen=48)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(900)

    def tick(self) -> None:
        self.tx.append(max(0.5, min(11.5, self.tx[-1] + random.uniform(-1.6, 1.8))))
        self.rx.append(max(0.3, min(7.5, self.rx[-1] + random.uniform(-0.7, 0.8))))
        self.update()

    def _path(self, values: deque[float], rect: QRectF, max_value: float = 12.0) -> QPainterPath:
        points = list(values)
        path = QPainterPath()
        if not points:
            return path
        step = rect.width() / max(1, len(points) - 1)
        for i, v in enumerate(points):
            x = rect.left() + i * step
            y = rect.bottom() - (v / max_value) * rect.height()
            if i == 0:
                path.moveTo(QPointF(x, y))
            else:
                path.lineTo(QPointF(x, y))
        return path

    def _area_path(self, values: deque[float], rect: QRectF, max_value: float = 12.0) -> QPainterPath:
        points = list(values)
        path = QPainterPath()
        if not points:
            return path
        step = rect.width() / max(1, len(points) - 1)
        for i, v in enumerate(points):
            x = rect.left() + i * step
            y = rect.bottom() - (v / max_value) * rect.height()
            if i == 0:
                path.moveTo(QPointF(x, rect.bottom()))
                path.lineTo(QPointF(x, y))
            else:
                path.lineTo(QPointF(x, y))
        path.lineTo(QPointF(rect.right(), rect.bottom()))
        path.closeSubpath()
        return path

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(42, 20, self.width() - 56, self.height() - 36)
        grid_pen = QPen(QColor("#26354a"), 1)
        p.setPen(grid_pen)
        p.setFont(QFont("Segoe UI", 8))

        for value in (0, 4, 8, 12):
            y = rect.bottom() - (value / 12.0) * rect.height()
            p.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            p.setPen(QColor(T.muted))
            p.drawText(QRectF(0, y - 9, 36, 18), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{value}K")
            p.setPen(grid_pen)

        rx_area = self._area_path(self.rx, rect)
        p.fillPath(rx_area, QColor(53, 208, 127, 42))

        p.setPen(QPen(QColor(T.blue), 2))
        p.drawPath(self._path(self.tx, rect))
        p.setPen(QPen(QColor(T.green), 2))
        p.drawPath(self._path(self.rx, rect))


class LogViewer(QTextEdit):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("LogView")
        self.setReadOnly(True)
        self.setAcceptRichText(True)
        self.setMinimumHeight(320)
        self.setFont(QFont("Consolas", 10))

    def add_line(self, direction: str, level: str, message: str, color: str | None = None) -> None:
        now = QDateTime.currentDateTime().toString("HH:mm:ss.zzz")
        arrow = "→" if direction == "TX" else "←"
        arrow_color = T.blue if direction == "TX" else T.cyan
        if level == "ERR":
            arrow = "⚠"
            color = T.red
        elif color is None:
            color = T.green if direction == "RX" else T.text

        safe_message = html.escape(message)
        line = (
            f'<span style="color:{T.muted};">{now}</span>&nbsp;&nbsp;'
            f'<span style="color:{arrow_color};">{arrow}</span>&nbsp;&nbsp;'
            f'<span style="color:{color}; font-weight:700;">[{level}]</span>&nbsp;&nbsp;'
            f'<span style="color:{color};">{safe_message}</span>'
        )
        self.append(line)
        self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())

    def load_demo(self) -> None:
        demo_lines = [
            ("TX", "TX", "01 03 00 00 00 0A C5 CD", T.text),
            ("RX", "RX", "01 03 14 00 11 22 33 44 55 66 77 88 99 AA BB CC DD EE FF 6A 6B", T.green),
            ("RX", "RX", "+OK", T.green),
            ("TX", "TX", "AT+VER?", T.text),
            ("RX", "RX", "SmartDevice v1.2.3", T.green),
            ("TX", "TX", "AT+TEMP?", T.text),
            ("RX", "RX", "+TEMP:25.6", T.text),
            ("RX", "RX", "7E 04 10 02 31 32 33 34 35 36 37 38 39 41 42 43 44 45 46 47 1A 2B", T.orange),
            ("RX", "ERR", "Framing Error", T.red),
            ("TX", "TX", "55 AA 5A A5", T.text),
            ("RX", "RX", "55 AA 5A A5 01 02 03 04 CRC:0xBEEF", T.text),
            ("RX", "RX", "+PING:32ms", T.green),
            ("RX", "RX", '{"id":1,"status":"ok","value":123.45}', T.text),
        ]
        for d, lvl, msg, col in demo_lines:
            self.add_line(d, lvl, msg, col)
        self.append(f'<div style="color:{T.muted_2}; text-align:center;">--- 自动滚动已开启 ---</div>')


class IconTile(QFrame):
    def __init__(self, icon: str, text: str, color: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("CardSoft")
        self.setFixedSize(76, 66)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(2)
        layout.addWidget(tool_icon(icon, color), alignment=Qt.AlignmentFlag.AlignCenter)
        txt = label(text)
        txt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        txt.setStyleSheet("font-size: 12px; font-weight: 600;")
        layout.addWidget(txt)


class MetricCard(QFrame):
    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(18, 14, 18, 14)
        self.layout.setSpacing(8)
        self.layout.addWidget(label(title, "SectionTitle"))


class EmbeddedSerialTool(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Embedded Serial Tool")
        self.resize(1560, 900)
        self.setMinimumSize(1260, 760)

        self.serial = QSerialPort(self) if HAS_QSERIAL else None
        self.connected = False
        self.tx_bytes = 0
        self.rx_bytes = 0

        self.demo_timer = QTimer(self)
        self.demo_timer.timeout.connect(self.append_demo_rx)

        if self.serial:
            self.serial.readyRead.connect(self.on_serial_ready_read)

        self.build_ui()
        self.refresh_ports()
        self.log_view.load_demo()
        self.update_clock()

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)

    # ------------------------------ UI ------------------------------
    def build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)

        outer = QVBoxLayout(root)
        outer.setContentsMargins(12, 12, 12, 0)
        outer.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(10)
        header.addWidget(self.create_brand(), 0)
        header.addWidget(self.create_top_bar(), 1)
        outer.addLayout(header, 0)

        workspace = QHBoxLayout()
        workspace.setSpacing(10)
        workspace.addWidget(self.create_left_sidebar(), 0)
        workspace.addWidget(self.create_center_area(), 1)
        workspace.addWidget(self.create_right_sidebar(), 0)
        outer.addLayout(workspace, 1)

        outer.addWidget(self.create_bottom_metrics(), 0)
        outer.addWidget(self.create_footer(), 0)

    def create_brand(self) -> QWidget:
        brand = QWidget()
        brand.setFixedWidth(300)
        layout = QHBoxLayout(brand)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        icon = QLabel("⌁")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setFixedSize(48, 48)
        icon.setStyleSheet(
            f"background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {T.blue},stop:1 #0b3c98);"
            "border-radius:10px; font-size:26px; font-weight:900; color:white;"
        )
        layout.addWidget(icon)

        texts = QVBoxLayout()
        texts.setSpacing(2)
        texts.addWidget(label("Embedded Serial Tool", "Title"))
        texts.addWidget(label("嵌入式串口工具  (v2.1.0)", "SubTitle"))
        layout.addLayout(texts)
        layout.addStretch(1)
        return brand

    def create_top_bar(self) -> QFrame:
        frame = card("TopBar")
        frame.setFixedHeight(66)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(18, 10, 18, 10)
        layout.setSpacing(12)

        self.port_combo = combo([], width=110)
        self.baud_combo = combo(["9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"], "115200", 124)
        self.data_bits_combo = combo(["5", "6", "7", "8"], "8", 74)
        self.stop_bits_combo = combo(["1", "1.5", "2"], "1", 82)
        self.parity_combo = combo(["None", "Even", "Odd", "Mark", "Space"], "None", 105)

        for text, widget in [
            ("端口", self.port_combo),
            ("波特率", self.baud_combo),
            ("数据位", self.data_bits_combo),
            ("停止位", self.stop_bits_combo),
            ("校验位", self.parity_combo),
        ]:
            layout.addWidget(label(text, "Muted"))
            layout.addWidget(widget)

        self.connection_dot = dot(T.green, 10)
        layout.addSpacing(6)
        layout.addWidget(self.connection_dot)

        self.connect_button = QPushButton("连接")
        self.connect_button.setObjectName("Primary")
        self.connect_button.setFixedWidth(86)
        self.connect_button.clicked.connect(self.connect_serial)
        layout.addWidget(self.connect_button)

        self.disconnect_button = QPushButton("断开")
        self.disconnect_button.setFixedWidth(76)
        self.disconnect_button.clicked.connect(self.disconnect_serial)
        layout.addWidget(self.disconnect_button)

        layout.addStretch(1)
        for icon in ("⚙", "☼", "—", "□", "×"):
            btn = QToolButton()
            btn.setText(icon)
            btn.setFixedSize(32, 32)
            btn.setObjectName("Ghost")
            layout.addWidget(btn)

        return frame

    def create_left_sidebar(self) -> QWidget:
        side = QWidget()
        side.setFixedWidth(300)
        layout = QVBoxLayout(side)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        layout.addWidget(self.create_device_list())
        layout.addWidget(self.create_recent_list())
        layout.addWidget(self.create_project_list(), 1)
        return side

    def create_device_list(self) -> QFrame:
        frame = card()
        frame.setMinimumHeight(198)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)
        layout.addWidget(section_header("设备列表", "⟳      +"))

        devices = [
            ("USB-UART (CH340)", "COM6", True),
            ("CP210x USB to UART", "COM3", False),
            ("USB Serial Port", "COM8", False),
            ("J-Link CDC UART", "COM12", False),
        ]
        for name, port, active in devices:
            row = QPushButton(f"{name:<22}     {port}")
            row.setObjectName("SideItem")
            row.setProperty("active", "true" if active else "false")
            layout.addWidget(row)
        return frame

    def create_recent_list(self) -> QFrame:
        frame = card()
        frame.setMinimumHeight(152)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addWidget(section_header("最近连接", "⋮"))
        recent = [("▧  COM6", "115200    2分钟前"), ("▧  COM3", "921600    1小时前"), ("▧  COM12", "115200    昨天")]
        for left, right in recent:
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            h.addWidget(label(left))
            h.addStretch(1)
            h.addWidget(label(right, "Muted"))
            layout.addWidget(row)
        return frame

    def create_project_list(self) -> QFrame:
        frame = card()
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addWidget(section_header("项目配置", "+    ⋯"))

        smart = QPushButton("▣   SmartDevice")
        smart.setObjectName("SideItem")
        smart.setProperty("active", "true")
        layout.addWidget(smart)

        default = QPushButton("▧   默认配置")
        default.setObjectName("SideItem")
        layout.addWidget(default)

        layout.addStretch(1)
        new_session = QPushButton("＋  新建会话")
        new_session.setObjectName("Ghost")
        new_session.setMinimumHeight(42)
        layout.addWidget(new_session)
        return frame

    def create_center_area(self) -> QWidget:
        center = QWidget()
        layout = QVBoxLayout(center)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        tabs = card()
        tabs.setFixedHeight(48)
        tab_layout = QHBoxLayout(tabs)
        tab_layout.setContentsMargins(8, 4, 8, 0)
        tab_layout.setSpacing(6)
        names = ["▣ 串口调试", "⌁ 数据曲线", "▦ 数据包分析", "λ AT指令调试", "✧ 固件升级", "⌘ 多会话"]
        for i, name in enumerate(names):
            btn = QPushButton(name)
            btn.setObjectName("TabButton")
            btn.setProperty("active", "true" if i == 0 else "false")
            tab_layout.addWidget(btn)
        tab_layout.addStretch(1)
        layout.addWidget(tabs)

        main = card()
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        for text in ("清空", "暂停", "保存"):
            b = QPushButton(text)
            b.setFixedHeight(34)
            if text == "清空":
                b.clicked.connect(self.clear_log)
            toolbar.addWidget(b)
        self.timestamp_check = QCheckBox("时间戳")
        self.timestamp_check.setChecked(True)
        self.wrap_check = QCheckBox("自动换行")
        self.wrap_check.setChecked(True)
        self.hex_check = QCheckBox("HEX")
        toolbar.addWidget(self.timestamp_check)
        toolbar.addWidget(self.wrap_check)
        toolbar.addWidget(self.hex_check)
        toolbar.addWidget(combo(["所有数据", "仅 TX", "仅 RX", "错误"], width=110))
        search = QLineEdit()
        search.setPlaceholderText("搜索内容")
        search.setFixedWidth(230)
        toolbar.addWidget(search)
        main_layout.addLayout(toolbar)

        self.log_view = LogViewer()
        main_layout.addWidget(self.log_view, 1)

        send_panel = self.create_send_panel()
        main_layout.addWidget(send_panel, 0)
        layout.addWidget(main, 1)
        return center

    def create_send_panel(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("CardSoft")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(8)

        tabs = QHBoxLayout()
        send_tab = QPushButton("发送")
        send_tab.setObjectName("TabButton")
        send_tab.setProperty("active", "true")
        multi_tab = QPushButton("多行发送")
        multi_tab.setObjectName("TabButton")
        tabs.addWidget(send_tab)
        tabs.addWidget(multi_tab)
        tabs.addStretch(1)
        layout.addLayout(tabs)

        body = QHBoxLayout()
        left = QVBoxLayout()
        self.send_edit = QTextEdit()
        self.send_edit.setFixedHeight(62)
        self.send_edit.setText("AT+RESET\\r\\n")
        left.addWidget(self.send_edit)

        controls = QHBoxLayout()
        self.send_mode_combo = combo(["ASCII", "HEX"], "ASCII", 100)
        self.line_end_combo = combo(["\\r\\n", "\\n", "\\r", "None"], "\\r\\n", 90)
        small_send = QPushButton("✈ 发送")
        small_send.clicked.connect(self.send_payload)
        controls.addWidget(self.send_mode_combo)
        controls.addWidget(self.line_end_combo)
        controls.addWidget(small_send)
        controls.addStretch(1)
        clear_btn = QPushButton("清空")
        clear_btn.clicked.connect(self.send_edit.clear)
        controls.addWidget(clear_btn)
        controls.addWidget(QPushButton("⌄"))
        left.addLayout(controls)

        body.addLayout(left, 1)
        big_send = QPushButton("发送\nCtrl+Enter")
        big_send.setObjectName("Primary")
        big_send.setFixedSize(112, 88)
        big_send.clicked.connect(self.send_payload)
        body.addWidget(big_send)
        layout.addLayout(body)
        return frame

    def create_right_sidebar(self) -> QWidget:
        right = QWidget()
        right.setFixedWidth(370)
        layout = QVBoxLayout(right)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        layout.addWidget(self.create_quick_tools())
        layout.addWidget(self.create_auto_send())
        layout.addWidget(self.create_crc_panel())
        layout.addStretch(1)
        return right

    def create_quick_tools(self) -> QFrame:
        frame = card()
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)
        layout.addWidget(section_header("快捷工具", "⌃"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        items = [
            ("◎", "自定义发送", T.blue),
            ("＋", "震荡发送", T.green),
            ("⌘", "脚本命令", T.cyan),
            ("ϟ", "快捷指令", T.red),
            ("♡", "CRC计算", T.cyan),
            ("✾", "协议解析", T.orange),
        ]
        for i, (ic, text, col) in enumerate(items):
            grid.addWidget(IconTile(ic, text, col), i // 4, i % 4)
        layout.addLayout(grid)
        return frame

    def create_auto_send(self) -> QFrame:
        frame = card()
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        head = QHBoxLayout()
        head.addWidget(label("自动发送", "SectionTitle"))
        head.addStretch(1)
        self.auto_switch = QCheckBox()
        self.auto_switch.setChecked(True)
        self.auto_switch.stateChanged.connect(self.toggle_auto_send)
        head.addWidget(self.auto_switch)
        layout.addLayout(head)

        self.auto_data = QLineEdit("AT+KEEPLIVE\\r\\n")
        self.auto_period = QLineEdit("1000")
        layout.addLayout(self.field_row("数据", self.auto_data))
        layout.addLayout(self.field_row("周期", self.auto_period, "ms"))
        layout.addLayout(self.field_row("发送方式", combo(["ASCII", "HEX"], "ASCII")))

        buttons = QHBoxLayout()
        stop = QPushButton("停止")
        stop.setObjectName("Danger")
        send_now = QPushButton("立即发送")
        send_now.clicked.connect(self.send_auto_payload_once)
        buttons.addWidget(stop)
        buttons.addWidget(send_now)
        layout.addLayout(buttons)
        return frame

    def create_crc_panel(self) -> QFrame:
        frame = card()
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addWidget(label("校验计算 (CRC)", "SectionTitle"))
        row1 = QHBoxLayout()
        row1.addWidget(label("多项式", "Muted"))
        row1.addWidget(combo(["CRC-16/IBM", "CRC-16/MODBUS", "CRC-8", "CRC-32"], "CRC-16/IBM"), 1)
        row1.addWidget(label("初始值", "Muted"))
        row1.addWidget(QLineEdit("0xFFFF"), 1)
        layout.addLayout(row1)
        layout.addLayout(self.field_row("数据 (HEX)", QLineEdit("01 03 00 00 00 0A")))
        layout.addLayout(self.field_row("结果", QLineEdit("0xC5CD"), "⧉"))
        return frame

    def field_row(self, name: str, widget: QWidget, suffix: str | None = None) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(label(name, "Muted"))
        row.addWidget(widget, 1)
        if suffix:
            row.addWidget(label(suffix, "Muted"))
        return row

    def create_bottom_metrics(self) -> QWidget:
        wrap = QWidget()
        wrap.setFixedHeight(162)
        layout = QHBoxLayout(wrap)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        status = MetricCard("连接状态")
        row = QHBoxLayout()
        row.addWidget(dot(T.green, 12))
        self.status_label = label("已连接")
        self.status_label.setStyleSheet(f"font-size:24px; font-weight:900; color:{T.green};")
        row.addWidget(self.status_label)
        row.addStretch(1)
        status.layout.addLayout(row)
        status.layout.addWidget(label("COM6    115200    8N1"))
        status.layout.addWidget(label("连接时长：00:02:35", "Muted"))
        layout.addWidget(status, 1)

        stats = MetricCard("收发统计")
        row = QHBoxLayout()
        tx = QVBoxLayout()
        tx.addWidget(label("发送 (TX)", "Muted"))
        self.tx_label = label("1.23 MB", "MetricValueBlue")
        tx.addWidget(self.tx_label)
        tx.addWidget(label("12545 包", "Muted"))
        rx = QVBoxLayout()
        rx.addWidget(label("接收 (RX)", "Muted"))
        self.rx_label = label("4.56 MB", "MetricValueGreen")
        rx.addWidget(self.rx_label)
        rx.addWidget(label("25632 包", "Muted"))
        row.addLayout(tx)
        row.addStretch(1)
        row.addLayout(rx)
        stats.layout.addLayout(row)
        layout.addWidget(stats, 1)

        errors = MetricCard("错误统计")
        row = QHBoxLayout()
        e1 = QVBoxLayout()
        e1.addWidget(label("错误包", "Muted"))
        e1.addWidget(label("12", "MetricValueRed"))
        e2 = QVBoxLayout()
        e2.addWidget(label("校验错误", "Muted"))
        e2.addWidget(label("3", "MetricValueOrange"))
        row.addLayout(e1)
        row.addStretch(1)
        row.addLayout(e2)
        errors.layout.addLayout(row)
        layout.addWidget(errors, 1)

        buffer = MetricCard("缓存状态")
        buffer.layout.addWidget(label("接收缓存    1.2 KB / 1.0 MB        0.12%", "Muted"))
        buffer.layout.addWidget(self.fake_progress(T.green, 0.12))
        buffer.layout.addWidget(label("发送缓存    0 KB / 1.0 MB          0%", "Muted"))
        buffer.layout.addWidget(self.fake_progress(T.blue, 0.0))
        layout.addWidget(buffer, 1)

        chart = MetricCard("数据速率")
        legend = QHBoxLayout()
        legend.addStretch(1)
        legend.addWidget(dot(T.blue, 7))
        legend.addWidget(label("TX: 2.3 KB/s", "Muted"))
        legend.addSpacing(12)
        legend.addWidget(dot(T.green, 7))
        legend.addWidget(label("RX: 8.7 KB/s", "Muted"))
        chart.layout.addLayout(legend)
        chart.layout.addWidget(SpeedChart(), 1)
        layout.addWidget(chart, 2)

        return wrap

    def fake_progress(self, color: str, ratio: float) -> QWidget:
        outer = QFrame()
        outer.setFixedHeight(10)
        outer.setStyleSheet(f"background:#243247; border-radius:5px;")
        inner = QFrame(outer)
        inner.setStyleSheet(f"background:{color}; border-radius:5px;")
        inner.setGeometry(0, 0, max(2, int(190 * ratio)), 10)
        return outer

    def create_footer(self) -> QFrame:
        footer = QFrame()
        footer.setObjectName("TopBar")
        footer.setFixedHeight(38)
        layout = QHBoxLayout(footer)
        layout.setContentsMargins(14, 0, 14, 0)
        layout.setSpacing(12)
        layout.addWidget(label("就绪", "Muted"))
        layout.addStretch(1)
        for name, active in [("DTR", True), ("RTS", True), ("CTS", True), ("DSR", True), ("RI", False), ("DCD", True)]:
            layout.addWidget(label(name, "Muted"))
            layout.addWidget(dot(T.green if active else T.muted_2, 8))
        layout.addStretch(1)
        self.clock_label = label("系统时间：--", "Muted")
        layout.addWidget(self.clock_label)
        return footer

    # ------------------------------ Serial / interactions ------------------------------
    def refresh_ports(self) -> None:
        self.port_combo.clear()
        ports: list[str] = []
        if HAS_QSERIAL and QSerialPortInfo is not None:
            ports = [info.portName() for info in QSerialPortInfo.availablePorts()]
        if not ports:
            ports = ["COM6", "COM3", "COM8", "COM12"]
        self.port_combo.addItems(ports)
        index = self.port_combo.findText("COM6")
        if index >= 0:
            self.port_combo.setCurrentIndex(index)

    def connect_serial(self) -> None:
        if self.connected:
            return

        if self.serial and HAS_QSERIAL:
            self.serial.setPortName(self.port_combo.currentText())
            self.serial.setBaudRate(int(self.baud_combo.currentText()))
            self.serial.setDataBits(self._data_bits())
            self.serial.setStopBits(self._stop_bits())
            self.serial.setParity(self._parity())
            if not self.serial.open(QIODevice.OpenModeFlag.ReadWrite):
                self.log_view.add_line("RX", "ERR", f"Open failed: {self.serial.errorString()}", T.red)
                QMessageBox.warning(self, "串口连接失败", self.serial.errorString())
                return
        else:
            self.demo_timer.start(2200)

        self.connected = True
        self.status_label.setText("已连接")
        self.status_label.setStyleSheet(f"font-size:24px; font-weight:900; color:{T.green};")
        self.log_view.add_line("RX", "RX", f"Connected to {self.port_combo.currentText()} @ {self.baud_combo.currentText()}", T.green)

    def disconnect_serial(self) -> None:
        if self.serial and self.serial.isOpen():
            self.serial.close()
        self.demo_timer.stop()
        self.connected = False
        self.status_label.setText("未连接")
        self.status_label.setStyleSheet(f"font-size:24px; font-weight:900; color:{T.red};")
        self.log_view.add_line("RX", "ERR", "Serial disconnected", T.red)

    def send_payload(self) -> None:
        text = self.send_edit.toPlainText().strip()
        if not text:
            return

        try:
            payload = self.build_payload(text, self.send_mode_combo.currentText(), self.line_end_combo.currentText())
        except ValueError as exc:
            QMessageBox.warning(self, "发送失败", str(exc))
            return

        if self.serial and self.serial.isOpen():
            self.serial.write(payload)
        self.tx_bytes += len(payload)
        self.tx_label.setText(f"{max(1.23, self.tx_bytes / 1024 / 1024):.2f} MB")
        self.log_view.add_line("TX", "TX", self.render_payload(payload), T.text)

    def send_auto_payload_once(self) -> None:
        self.send_edit.setText(self.auto_data.text())
        self.send_payload()

    def toggle_auto_send(self) -> None:
        # 这里保留开关入口，后续可以接入周期发送定时器。
        state = "enabled" if self.auto_switch.isChecked() else "disabled"
        self.log_view.add_line("RX", "RX", f"Auto send {state}", T.muted)

    def on_serial_ready_read(self) -> None:
        if not self.serial:
            return
        data = bytes(self.serial.readAll())
        if not data:
            return
        self.rx_bytes += len(data)
        self.rx_label.setText(f"{max(4.56, self.rx_bytes / 1024 / 1024):.2f} MB")
        self.log_view.add_line("RX", "RX", self.render_payload(data), T.green)

    def append_demo_rx(self) -> None:
        samples = [
            b"+OK\\r\\n",
            b"+TEMP:25.6\\r\\n",
            b'{"id":1,"status":"ok","value":123.45}\\r\\n',
            bytes.fromhex("55 AA 5A A5 01 02 03 04"),
            b"+PING:32ms\\r\\n",
        ]
        data = random.choice(samples)
        self.rx_bytes += len(data)
        self.rx_label.setText(f"{max(4.56, self.rx_bytes / 1024 / 1024):.2f} MB")
        self.log_view.add_line("RX", "RX", self.render_payload(data), T.green)

    def build_payload(self, text: str, mode: str, line_end: str) -> bytes:
        if mode == "HEX":
            compact = text.replace(" ", "").replace("\n", "").replace("\t", "")
            if len(compact) % 2 != 0:
                raise ValueError("HEX 数据长度必须为偶数。")
            try:
                return bytes.fromhex(compact)
            except ValueError as exc:
                raise ValueError("HEX 数据包含非法字符。") from exc

        normalized = text.encode("utf-8").decode("unicode_escape")
        if line_end != "None":
            normalized += line_end.encode("utf-8").decode("unicode_escape")
        return normalized.encode("utf-8")

    def render_payload(self, data: bytes) -> str:
        if self.hex_check.isChecked():
            return " ".join(f"{b:02X}" for b in data)
        try:
            return data.decode("utf-8", errors="replace").replace("\r", "\\r").replace("\n", "\\n")
        except Exception:
            return " ".join(f"{b:02X}" for b in data)

    def clear_log(self) -> None:
        self.log_view.clear()

    def update_clock(self) -> None:
        self.clock_label.setText("系统时间：" + QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss"))

    def _data_bits(self):
        if not HAS_QSERIAL:
            return None
        mapping = {
            "5": QSerialPort.DataBits.Data5,
            "6": QSerialPort.DataBits.Data6,
            "7": QSerialPort.DataBits.Data7,
            "8": QSerialPort.DataBits.Data8,
        }
        return mapping.get(self.data_bits_combo.currentText(), QSerialPort.DataBits.Data8)

    def _stop_bits(self):
        if not HAS_QSERIAL:
            return None
        mapping = {
            "1": QSerialPort.StopBits.OneStop,
            "1.5": QSerialPort.StopBits.OneAndHalfStop,
            "2": QSerialPort.StopBits.TwoStop,
        }
        return mapping.get(self.stop_bits_combo.currentText(), QSerialPort.StopBits.OneStop)

    def _parity(self):
        if not HAS_QSERIAL:
            return None
        mapping = {
            "None": QSerialPort.Parity.NoParity,
            "Even": QSerialPort.Parity.EvenParity,
            "Odd": QSerialPort.Parity.OddParity,
            "Mark": QSerialPort.Parity.MarkParity,
            "Space": QSerialPort.Parity.SpaceParity,
        }
        return mapping.get(self.parity_combo.currentText(), QSerialPort.Parity.NoParity)


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Microsoft YaHei", 10))
    app.setStyleSheet(APP_QSS)
    win = EmbeddedSerialTool()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
