# -*- coding: utf-8 -*-
"""
Embedded Serial Tool - PyQt6 functional version

运行：
    pip install PyQt6
    python embedded_serial_tool_pyqt.py

已实现功能：
- 串口扫描、选择、连接、断开
- 波特率、数据位、停止位、校验位配置
- ASCII / HEX 发送
- 接收数据显示，支持 ASCII / HEX 显示切换
- 时间戳、自动换行、自动滚动、暂停显示、清空、搜索、保存日志
- 自动/周期发送
- CRC-16/IBM、CRC-16/MODBUS、CRC-8、CRC-32 计算
- TX/RX 字节数、包数、错误数、连接时长、实时速率曲线
- DTR / RTS 控制，CTS / DSR / RI / DCD 状态读取
- 快捷指令、自定义发送、简单脚本批量发送、协议快速解析

说明：
- 真实串口依赖 PyQt6.QtSerialPort。
- 如果电脑上没有真实串口，程序会显示 DEMO 端口，方便调试 UI 和收发流程。
"""

from __future__ import annotations

import binascii
import html
import random
import re
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from PyQt6.QtCore import QDateTime, QIODevice, QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QCursor, QFont, QKeySequence, QPainter, QPainterPath, QPen, QTextCursor, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

try:
    from PyQt6.QtSerialPort import QSerialPort, QSerialPortInfo

    HAS_QSERIAL = True
except Exception:  # pragma: no cover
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
QPushButton:disabled, QToolButton:disabled {{
    color: {T.muted_2};
    background: #0d1521;
    border-color: #182335;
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
QPushButton#TileButton {{
    background: #121d2d;
    border: 1px solid {T.border};
    border-radius: 9px;
    padding: 5px 6px;
    font-weight: 600;
}}
QPushButton#TileButton:hover {{
    background: #19283b;
    border-color: #37608a;
}}
QLineEdit, QTextEdit, QComboBox {{
    background: {T.panel_3};
    border: 1px solid {T.border};
    border-radius: 7px;
    padding: 7px 9px;
    selection-background-color: {T.blue};
    selection-color: white;
}}
QLineEdit:disabled, QTextEdit:disabled, QComboBox:disabled {{
    color: {T.muted_2};
    background: #0a111c;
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
QProgressBar {{
    border: 0;
    border-radius: 5px;
    background: #243247;
    height: 10px;
    text-align: center;
}}
QProgressBar::chunk {{
    border-radius: 5px;
    background: {T.green};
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


@dataclass
class LogEntry:
    ts: str
    direction: str
    level: str
    message: str
    color: str


def card(object_name: str = "Card") -> QFrame:
    frame = QFrame()
    frame.setObjectName(object_name)
    return frame


def label(text: str, object_name: str | None = None) -> QLabel:
    w = QLabel(text)
    if object_name:
        w.setObjectName(object_name)
    return w


def set_dot_color(w: QLabel, color: str, size: int = 10) -> None:
    w.setFixedSize(size, size)
    w.setStyleSheet(f"background:{color}; border-radius:{size // 2}px;")


def dot(color: str, size: int = 10) -> QLabel:
    w = QLabel()
    set_dot_color(w, color, size)
    return w


def section_header(title: str, right_widget: QWidget | None = None) -> QWidget:
    box = QWidget()
    layout = QHBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(8)
    layout.addWidget(label(title, "SectionTitle"))
    layout.addStretch(1)
    if right_widget is not None:
        layout.addWidget(right_widget)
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


def format_bytes(value: int) -> str:
    if value >= 1024 * 1024:
        return f"{value / 1024 / 1024:.2f} MB"
    if value >= 1024:
        return f"{value / 1024:.2f} KB"
    return f"{value} B"


def parse_hex_bytes(text: str) -> bytes:
    """Parse HEX text such as '01 03 0A', '0x01,0x03', '01-03-0A'."""
    raw = text.strip()
    if not raw:
        return b""
    raw = raw.replace("0x", "").replace("0X", "")
    compact = re.sub(r"[\s,;:_\-]+", "", raw)
    if len(compact) % 2 != 0:
        raise ValueError("HEX 数据长度必须为偶数。")
    if not re.fullmatch(r"[0-9a-fA-F]*", compact):
        raise ValueError("HEX 数据包含非法字符，只能包含 0-9 / A-F。")
    return bytes.fromhex(compact)


def decode_escapes(text: str) -> str:
    """Decode common serial escape sequences while keeping normal Chinese text safe."""

    def repl_hex(match: re.Match[str]) -> str:
        return chr(int(match.group(1), 16))

    text = re.sub(r"\\x([0-9a-fA-F]{2})", repl_hex, text)
    replacements = {
        r"\r": "\r",
        r"\n": "\n",
        r"\t": "\t",
        r"\0": "\0",
        r"\\": "\\",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text


def crc16_reflected(data: bytes, init: int, poly: int = 0xA001) -> int:
    crc = init & 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ poly
            else:
                crc >>= 1
            crc &= 0xFFFF
    return crc & 0xFFFF


def crc8(data: bytes, init: int = 0x00, poly: int = 0x07) -> int:
    crc = init & 0xFF
    for b in data:
        crc ^= b
        for _ in range(8):
            if crc & 0x80:
                crc = ((crc << 1) ^ poly) & 0xFF
            else:
                crc = (crc << 1) & 0xFF
    return crc & 0xFF


class SpeedChart(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(118)
        self.tx = deque([0.0] * 50, maxlen=50)
        self.rx = deque([0.0] * 50, maxlen=50)
        self.max_value = 12.0

    def push(self, tx_kb: float, rx_kb: float) -> None:
        self.tx.append(max(0.0, tx_kb))
        self.rx.append(max(0.0, rx_kb))
        self.max_value = max(12.0, max(self.tx, default=0.0), max(self.rx, default=0.0))
        self.update()

    def _path(self, values: deque[float], rect: QRectF) -> QPainterPath:
        points = list(values)
        path = QPainterPath()
        if not points:
            return path
        step = rect.width() / max(1, len(points) - 1)
        for i, v in enumerate(points):
            x = rect.left() + i * step
            y = rect.bottom() - (min(v, self.max_value) / self.max_value) * rect.height()
            if i == 0:
                path.moveTo(QPointF(x, y))
            else:
                path.lineTo(QPointF(x, y))
        return path

    def _area_path(self, values: deque[float], rect: QRectF) -> QPainterPath:
        points = list(values)
        path = QPainterPath()
        if not points:
            return path
        step = rect.width() / max(1, len(points) - 1)
        for i, v in enumerate(points):
            x = rect.left() + i * step
            y = rect.bottom() - (min(v, self.max_value) / self.max_value) * rect.height()
            if i == 0:
                path.moveTo(QPointF(x, rect.bottom()))
                path.lineTo(QPointF(x, y))
            else:
                path.lineTo(QPointF(x, y))
        path.lineTo(QPointF(rect.right(), rect.bottom()))
        path.closeSubpath()
        return path

    def paintEvent(self, event) -> None:  # noqa: N802
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(46, 20, self.width() - 60, self.height() - 36)
        grid_pen = QPen(QColor("#26354a"), 1)
        p.setFont(QFont("Segoe UI", 8))
        for value in (0, self.max_value / 3, self.max_value * 2 / 3, self.max_value):
            y = rect.bottom() - (value / self.max_value) * rect.height()
            p.setPen(grid_pen)
            p.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            p.setPen(QColor(T.muted))
            p.drawText(
                QRectF(0, y - 9, 40, 18),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                f"{value:.0f}K",
            )
        p.fillPath(self._area_path(self.rx, rect), QColor(53, 208, 127, 42))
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
        self.entries: list[LogEntry] = []
        self.filter_text = "所有数据"
        self.timestamp_enabled = True
        self.autoscroll = True

    def add_entry(
        self,
        direction: str,
        level: str,
        message: str,
        color: str | None = None,
        append_visible: bool = True,
    ) -> None:
        now = QDateTime.currentDateTime().toString("HH:mm:ss.zzz")
        if color is None:
            color = T.green if direction == "RX" else T.text
        if level == "ERR":
            color = T.red
        entry = LogEntry(now, direction, level, message, color)
        self.entries.append(entry)
        if append_visible and self._matches_filter(entry):
            self.append(self._format_entry(entry))
            if self.autoscroll:
                self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())

    def _matches_filter(self, entry: LogEntry) -> bool:
        if self.filter_text == "仅 TX":
            return entry.direction == "TX"
        if self.filter_text == "仅 RX":
            return entry.direction == "RX"
        if self.filter_text == "错误":
            return entry.level == "ERR"
        return True

    def _format_entry(self, entry: LogEntry) -> str:
        if entry.direction == "TX":
            arrow = "→"
            arrow_color = T.blue
        elif entry.direction == "RX":
            arrow = "←"
            arrow_color = T.cyan
        else:
            arrow = "•"
            arrow_color = T.muted
        if entry.level == "ERR":
            arrow = "⚠"
            arrow_color = T.red
        ts = f'<span style="color:{T.muted};">{entry.ts}</span>&nbsp;&nbsp;' if self.timestamp_enabled else ""
        safe_message = html.escape(entry.message)
        return (
            f'{ts}<span style="color:{arrow_color};">{arrow}</span>&nbsp;&nbsp;'
            f'<span style="color:{entry.color}; font-weight:700;">[{html.escape(entry.level)}]</span>&nbsp;&nbsp;'
            f'<span style="color:{entry.color};">{safe_message}</span>'
        )

    def rebuild(self, filter_text: str | None = None, timestamp_enabled: bool | None = None) -> None:
        if filter_text is not None:
            self.filter_text = filter_text
        if timestamp_enabled is not None:
            self.timestamp_enabled = timestamp_enabled
        self.clear()
        for entry in self.entries:
            if self._matches_filter(entry):
                self.append(self._format_entry(entry))
        if self.autoscroll:
            self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())

    def clear_all(self) -> None:
        self.entries.clear()
        self.clear()

    def plain_text_all(self) -> str:
        lines: list[str] = []
        for e in self.entries:
            lines.append(f"{e.ts}\t{e.direction}\t{e.level}\t{e.message}")
        return "\n".join(lines)


class TileButton(QPushButton):
    def __init__(self, icon: str, text: str, color: str, parent: QWidget | None = None) -> None:
        super().__init__(f"{icon}\n{text}", parent)
        self.setObjectName("TileButton")
        self.setFixedSize(76, 66)
        self.setStyleSheet(
            f"QPushButton#TileButton {{ color:{T.text}; }}"
            f"QPushButton#TileButton::first-line {{ color:{color}; }}"
        )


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
        self.demo_mode = False
        self.paused = False
        self.connected_at: QDateTime | None = None

        self.tx_bytes = 0
        self.rx_bytes = 0
        self.tx_packets = 0
        self.rx_packets = 0
        self.error_packets = 0
        self.crc_error_packets = 0
        self.last_tx_bytes = 0
        self.last_rx_bytes = 0
        self.script_queue: deque[str] = deque()

        self.demo_timer = QTimer(self)
        self.demo_timer.timeout.connect(self.append_demo_rx)
        self.auto_send_timer = QTimer(self)
        self.auto_send_timer.timeout.connect(self.send_auto_payload_once)
        self.script_timer = QTimer(self)
        self.script_timer.timeout.connect(self.send_next_script_line)

        if self.serial:
            self.serial.readyRead.connect(self.on_serial_ready_read)
            self.serial.errorOccurred.connect(self.on_serial_error)

        self.build_ui()
        self.refresh_ports()
        self.install_shortcuts()
        self.update_clock()
        self.update_connection_ui(False)
        self.update_stats()
        self.update_crc_result()

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)

        self.traffic_timer = QTimer(self)
        self.traffic_timer.timeout.connect(self.update_realtime_status)
        self.traffic_timer.start(1000)

        self._log("SYS", "INFO", "程序已启动，选择串口后点击连接。", T.muted)
        if not HAS_QSERIAL:
            self._log("SYS", "ERR", "当前环境没有 PyQt6.QtSerialPort，只能使用 DEMO 端口。", T.orange)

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
        texts.addWidget(label("嵌入式串口工具  (v2.2.0)", "SubTitle"))
        layout.addLayout(texts)
        layout.addStretch(1)
        return brand

    def create_top_bar(self) -> QFrame:
        frame = card("TopBar")
        frame.setFixedHeight(66)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(18, 10, 18, 10)
        layout.setSpacing(12)

        self.port_combo = combo([], width=130)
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

        self.connection_dot = dot(T.muted_2, 10)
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
        for icon, handler in [("刷新", self.refresh_ports), ("⚙", self.show_settings_tip), ("☼", self.toggle_theme_tip)]:
            btn = QToolButton()
            btn.setText(icon)
            btn.setFixedSize(42 if icon == "刷新" else 32, 32)
            btn.setObjectName("Ghost")
            btn.clicked.connect(handler)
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
        refresh = QToolButton()
        refresh.setText("⟳")
        refresh.setFixedSize(32, 28)
        refresh.clicked.connect(self.refresh_ports)
        layout.addWidget(section_header("设备列表", refresh))
        self.device_rows_layout = QVBoxLayout()
        self.device_rows_layout.setSpacing(2)
        layout.addLayout(self.device_rows_layout)
        return frame

    def create_recent_list(self) -> QFrame:
        frame = card()
        frame.setMinimumHeight(152)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addWidget(section_header("最近连接", label("⋮", "Muted")))
        self.recent_rows_layout = QVBoxLayout()
        self.recent_rows_layout.setSpacing(6)
        layout.addLayout(self.recent_rows_layout)
        self.recent_connections: deque[tuple[str, str, str]] = deque(maxlen=5)
        self.render_recent_connections()
        return frame

    def create_project_list(self) -> QFrame:
        frame = card()
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addWidget(section_header("项目配置", label("+    ⋯", "Muted")))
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
        new_session.clicked.connect(self.new_session)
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
            btn.clicked.connect(lambda _=False, n=name: self.tab_tip(n))
            tab_layout.addWidget(btn)
        tab_layout.addStretch(1)
        layout.addWidget(tabs)

        main = card()
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self.clear_button = QPushButton("清空")
        self.clear_button.clicked.connect(self.clear_log)
        toolbar.addWidget(self.clear_button)
        self.pause_button = QPushButton("暂停")
        self.pause_button.clicked.connect(self.toggle_pause)
        toolbar.addWidget(self.pause_button)
        self.save_button = QPushButton("保存")
        self.save_button.clicked.connect(self.save_log)
        toolbar.addWidget(self.save_button)

        self.timestamp_check = QCheckBox("时间戳")
        self.timestamp_check.setChecked(True)
        self.timestamp_check.stateChanged.connect(self.rebuild_log)
        self.wrap_check = QCheckBox("自动换行")
        self.wrap_check.setChecked(True)
        self.wrap_check.stateChanged.connect(self.toggle_wrap)
        self.hex_check = QCheckBox("HEX")
        toolbar.addWidget(self.timestamp_check)
        toolbar.addWidget(self.wrap_check)
        toolbar.addWidget(self.hex_check)

        self.log_filter_combo = combo(["所有数据", "仅 TX", "仅 RX", "错误"], width=110)
        self.log_filter_combo.currentTextChanged.connect(self.rebuild_log)
        toolbar.addWidget(self.log_filter_combo)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索内容")
        self.search_edit.setFixedWidth(230)
        self.search_edit.returnPressed.connect(self.search_log)
        toolbar.addWidget(self.search_edit)
        search_btn = QPushButton("查找")
        search_btn.clicked.connect(self.search_log)
        toolbar.addWidget(search_btn)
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
        multi_tab.clicked.connect(self.open_script_dialog)
        tabs.addWidget(send_tab)
        tabs.addWidget(multi_tab)
        tabs.addStretch(1)
        layout.addLayout(tabs)

        body = QHBoxLayout()
        left = QVBoxLayout()
        self.send_edit = QTextEdit()
        self.send_edit.setFixedHeight(62)
        self.send_edit.setText("AT+RESET")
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
        self.big_send_button = QPushButton("发送\nCtrl+Enter")
        self.big_send_button.setObjectName("Primary")
        self.big_send_button.setFixedSize(112, 88)
        self.big_send_button.clicked.connect(self.send_payload)
        body.addWidget(self.big_send_button)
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
        layout.addWidget(section_header("快捷工具", label("⌃", "Muted")))
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        items: list[tuple[str, str, str, Callable[[], None]]] = [
            ("◎", "自定义发送", T.blue, self.custom_send_dialog),
            ("↻", "周期发送", T.green, self.toggle_auto_send_from_tile),
            ("⌘", "脚本命令", T.cyan, self.open_script_dialog),
            ("ϟ", "快捷指令", T.red, self.show_quick_command_menu),
            ("♡", "CRC计算", T.cyan, self.update_crc_result),
            ("✾", "协议解析", T.orange, self.parse_current_payload),
        ]
        for i, (ic, text, col, handler) in enumerate(items):
            btn = TileButton(ic, text, col)
            btn.clicked.connect(handler)
            grid.addWidget(btn, i // 4, i % 4)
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
        self.auto_switch = QCheckBox("启用")
        self.auto_switch.setChecked(False)
        self.auto_switch.stateChanged.connect(self.toggle_auto_send)
        head.addWidget(self.auto_switch)
        layout.addLayout(head)

        self.auto_data = QLineEdit("AT+KEEPALIVE")
        self.auto_period = QLineEdit("1000")
        self.auto_mode_combo = combo(["ASCII", "HEX"], "ASCII")
        self.auto_line_end_combo = combo(["\\r\\n", "\\n", "\\r", "None"], "\\r\\n")
        layout.addLayout(self.field_row("数据", self.auto_data))
        layout.addLayout(self.field_row("周期", self.auto_period, "ms"))
        layout.addLayout(self.field_row("发送方式", self.auto_mode_combo))
        layout.addLayout(self.field_row("行尾", self.auto_line_end_combo))

        buttons = QHBoxLayout()
        self.auto_stop_button = QPushButton("停止")
        self.auto_stop_button.setObjectName("Danger")
        self.auto_stop_button.clicked.connect(lambda: self.stop_auto_send())
        send_now = QPushButton("立即发送")
        send_now.clicked.connect(self.send_auto_payload_once)
        buttons.addWidget(self.auto_stop_button)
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
        self.crc_algo_combo = combo(["CRC-16/IBM", "CRC-16/MODBUS", "CRC-8", "CRC-32"], "CRC-16/MODBUS")
        self.crc_algo_combo.currentTextChanged.connect(self.update_crc_result)
        row1.addWidget(self.crc_algo_combo, 1)
        row1.addWidget(label("初始值", "Muted"))
        self.crc_init_edit = QLineEdit("0xFFFF")
        self.crc_init_edit.textChanged.connect(self.update_crc_result)
        row1.addWidget(self.crc_init_edit, 1)
        layout.addLayout(row1)

        self.crc_data_edit = QLineEdit("01 03 00 00 00 0A")
        self.crc_data_edit.textChanged.connect(self.update_crc_result)
        layout.addLayout(self.field_row("数据 (HEX)", self.crc_data_edit))
        self.crc_result_edit = QLineEdit()
        self.crc_result_edit.setReadOnly(True)
        copy = QPushButton("复制")
        copy.clicked.connect(self.copy_crc_result)
        result_row = self.field_row("结果", self.crc_result_edit)
        result_row.addWidget(copy)
        layout.addLayout(result_row)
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
        self.status_dot = dot(T.muted_2, 12)
        row.addWidget(self.status_dot)
        self.status_label = label("未连接")
        self.status_label.setStyleSheet(f"font-size:24px; font-weight:900; color:{T.red};")
        row.addWidget(self.status_label)
        row.addStretch(1)
        status.layout.addLayout(row)
        self.status_port_label = label("--    --    --")
        self.duration_label = label("连接时长：00:00:00", "Muted")
        status.layout.addWidget(self.status_port_label)
        status.layout.addWidget(self.duration_label)
        layout.addWidget(status, 1)

        stats = MetricCard("收发统计")
        stat_row = QHBoxLayout()
        tx = QVBoxLayout()
        tx.addWidget(label("发送 (TX)", "Muted"))
        self.tx_label = label("0 B", "MetricValueBlue")
        self.tx_packets_label = label("0 包", "Muted")
        tx.addWidget(self.tx_label)
        tx.addWidget(self.tx_packets_label)
        rx = QVBoxLayout()
        rx.addWidget(label("接收 (RX)", "Muted"))
        self.rx_label = label("0 B", "MetricValueGreen")
        self.rx_packets_label = label("0 包", "Muted")
        rx.addWidget(self.rx_label)
        rx.addWidget(self.rx_packets_label)
        stat_row.addLayout(tx)
        stat_row.addStretch(1)
        stat_row.addLayout(rx)
        stats.layout.addLayout(stat_row)
        layout.addWidget(stats, 1)

        errors = MetricCard("错误统计")
        err_row = QHBoxLayout()
        e1 = QVBoxLayout()
        e1.addWidget(label("错误包", "Muted"))
        self.error_label = label("0", "MetricValueRed")
        e1.addWidget(self.error_label)
        e2 = QVBoxLayout()
        e2.addWidget(label("校验错误", "Muted"))
        self.crc_error_label = label("0", "MetricValueOrange")
        e2.addWidget(self.crc_error_label)
        err_row.addLayout(e1)
        err_row.addStretch(1)
        err_row.addLayout(e2)
        errors.layout.addLayout(err_row)
        layout.addWidget(errors, 1)

        buffer = MetricCard("缓存状态")
        self.rx_buffer_label = label("接收缓存    0 B / 1.0 MB        0%", "Muted")
        self.tx_buffer_label = label("发送缓存    0 B / 1.0 MB        0%", "Muted")
        self.rx_progress = self.progress_bar(T.green)
        self.tx_progress = self.progress_bar(T.blue)
        buffer.layout.addWidget(self.rx_buffer_label)
        buffer.layout.addWidget(self.rx_progress)
        buffer.layout.addWidget(self.tx_buffer_label)
        buffer.layout.addWidget(self.tx_progress)
        layout.addWidget(buffer, 1)

        chart = MetricCard("数据速率")
        legend = QHBoxLayout()
        legend.addStretch(1)
        legend.addWidget(dot(T.blue, 7))
        self.tx_rate_label = label("TX: 0 KB/s", "Muted")
        legend.addWidget(self.tx_rate_label)
        legend.addSpacing(12)
        legend.addWidget(dot(T.green, 7))
        self.rx_rate_label = label("RX: 0 KB/s", "Muted")
        legend.addWidget(self.rx_rate_label)
        chart.layout.addLayout(legend)
        self.speed_chart = SpeedChart()
        chart.layout.addWidget(self.speed_chart, 1)
        layout.addWidget(chart, 2)
        return wrap

    def progress_bar(self, color: str) -> QProgressBar:
        bar = QProgressBar()
        bar.setRange(0, 1000)
        bar.setValue(0)
        bar.setTextVisible(False)
        bar.setFixedHeight(10)
        bar.setStyleSheet(
            f"QProgressBar {{ border:0; border-radius:5px; background:#243247; }}"
            f"QProgressBar::chunk {{ border-radius:5px; background:{color}; }}"
        )
        return bar

    def create_footer(self) -> QFrame:
        footer = QFrame()
        footer.setObjectName("TopBar")
        footer.setFixedHeight(38)
        layout = QHBoxLayout(footer)
        layout.setContentsMargins(14, 0, 14, 0)
        layout.setSpacing(12)
        self.footer_state_label = label("就绪", "Muted")
        layout.addWidget(self.footer_state_label)
        layout.addStretch(1)

        self.dtr_check = QCheckBox("DTR")
        self.rts_check = QCheckBox("RTS")
        self.dtr_check.stateChanged.connect(self.apply_dtr_rts)
        self.rts_check.stateChanged.connect(self.apply_dtr_rts)
        layout.addWidget(self.dtr_check)
        layout.addWidget(self.rts_check)

        self.pin_dots: dict[str, QLabel] = {}
        for name in ["CTS", "DSR", "RI", "DCD"]:
            layout.addWidget(label(name, "Muted"))
            self.pin_dots[name] = dot(T.muted_2, 8)
            layout.addWidget(self.pin_dots[name])
        layout.addStretch(1)
        self.clock_label = label("系统时间：--", "Muted")
        layout.addWidget(self.clock_label)
        return footer

    def install_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.send_payload)
        QShortcut(QKeySequence("Ctrl+Enter"), self, activated=self.send_payload)
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self.save_log)
        QShortcut(QKeySequence("F5"), self, activated=self.refresh_ports)

    # ------------------------------ Serial ------------------------------
    def refresh_ports(self, *_args) -> None:
        current = self.port_combo.currentText() if hasattr(self, "port_combo") else ""
        self.port_combo.blockSignals(True)
        self.port_combo.clear()
        infos = []
        if HAS_QSERIAL and QSerialPortInfo is not None:
            infos = list(QSerialPortInfo.availablePorts())

        ports: list[tuple[str, str, str]] = []
        for info in infos:
            name = info.portName()
            desc = info.description() or info.manufacturer() or "Serial Port"
            detail = f"{desc}"
            ports.append((name, desc, detail))

        if not ports:
            ports.append(("DEMO", "模拟串口", "No serial port found"))

        for name, _, _ in ports:
            self.port_combo.addItem(name)
        idx = self.port_combo.findText(current)
        if idx < 0:
            idx = self.port_combo.findText("COM6")
        if idx < 0:
            idx = 0
        self.port_combo.setCurrentIndex(idx)
        self.port_combo.blockSignals(False)

        self.render_device_rows(ports)
        self._log("SYS", "INFO", f"已刷新串口：{', '.join(p[0] for p in ports)}", T.muted)

    def render_device_rows(self, ports: list[tuple[str, str, str]]) -> None:
        while self.device_rows_layout.count():
            item = self.device_rows_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        selected = self.port_combo.currentText()
        for port, desc, detail in ports:
            text = f"{desc}\n{port}    {detail}"
            row = QPushButton(text)
            row.setObjectName("SideItem")
            row.setProperty("active", "true" if port == selected else "false")
            row.setMinimumHeight(44)
            row.clicked.connect(lambda _=False, p=port: self.select_port(p))
            self.device_rows_layout.addWidget(row)
        self.device_rows_layout.addStretch(1)

    def select_port(self, port: str) -> None:
        idx = self.port_combo.findText(port)
        if idx >= 0:
            self.port_combo.setCurrentIndex(idx)
        self.refresh_ports_highlight_only()

    def refresh_ports_highlight_only(self) -> None:
        # Rebuild using combo contents when only active highlight changes.
        ports = [(self.port_combo.itemText(i), "Serial Port" if self.port_combo.itemText(i) != "DEMO" else "模拟串口", "") for i in range(self.port_combo.count())]
        self.render_device_rows(ports)

    def connect_serial(self, *_args) -> None:
        if self.connected:
            self._log("SYS", "INFO", "串口已经连接。", T.muted)
            return
        port_name = self.port_combo.currentText().strip()
        if not port_name:
            QMessageBox.warning(self, "连接失败", "没有可用串口。")
            return

        self.demo_mode = port_name == "DEMO" or not HAS_QSERIAL
        if self.demo_mode:
            self.demo_timer.start(1800)
            self.connected = True
            self.connected_at = QDateTime.currentDateTime()
            self.update_connection_ui(True)
            self.add_recent_connection(port_name)
            self._log("SYS", "INFO", "已进入 DEMO 模式：可测试发送、自动发送、日志和统计。", T.orange)
            return

        assert self.serial is not None
        self.serial.setPortName(port_name)
        self.serial.setBaudRate(int(self.baud_combo.currentText()))
        self.serial.setDataBits(self._data_bits())
        self.serial.setStopBits(self._stop_bits())
        self.serial.setParity(self._parity())
        self.serial.setFlowControl(QSerialPort.FlowControl.NoFlowControl)
        if not self.serial.open(QIODevice.OpenModeFlag.ReadWrite):
            msg = self.serial.errorString() or "未知错误"
            self._log("SYS", "ERR", f"打开串口失败：{msg}", T.red)
            QMessageBox.warning(self, "串口连接失败", msg)
            return

        self.connected = True
        self.connected_at = QDateTime.currentDateTime()
        self.apply_dtr_rts()
        self.update_connection_ui(True)
        self.add_recent_connection(port_name)
        self._log("SYS", "INFO", f"已连接 {port_name} @ {self.baud_combo.currentText()} {self.data_bits_combo.currentText()}{self.parity_abbr()}{self.stop_bits_combo.currentText()}", T.green)

    def disconnect_serial(self, *_args) -> None:
        if not self.connected:
            return
        self.stop_auto_send()
        self.demo_timer.stop()
        self.script_timer.stop()
        self.script_queue.clear()
        if self.serial and self.serial.isOpen():
            self.serial.close()
        self.connected = False
        self.demo_mode = False
        self.connected_at = None
        self.update_connection_ui(False)
        self._log("SYS", "INFO", "串口已断开。", T.orange)

    def update_connection_ui(self, is_connected: bool) -> None:
        set_dot_color(self.connection_dot, T.green if is_connected else T.muted_2, 10)
        set_dot_color(self.status_dot, T.green if is_connected else T.muted_2, 12)
        self.status_label.setText("已连接" if is_connected else "未连接")
        self.status_label.setStyleSheet(
            f"font-size:24px; font-weight:900; color:{T.green if is_connected else T.red};"
        )
        port = self.port_combo.currentText() if hasattr(self, "port_combo") else "--"
        mode = f"{self.data_bits_combo.currentText()}{self.parity_abbr()}{self.stop_bits_combo.currentText()}" if hasattr(self, "data_bits_combo") else "--"
        self.status_port_label.setText(f"{port}    {self.baud_combo.currentText() if hasattr(self, 'baud_combo') else '--'}    {mode}")
        self.footer_state_label.setText("已连接" if is_connected else "就绪")
        self.connect_button.setEnabled(not is_connected)
        self.disconnect_button.setEnabled(is_connected)
        for w in [self.port_combo, self.baud_combo, self.data_bits_combo, self.stop_bits_combo, self.parity_combo]:
            w.setEnabled(not is_connected)
        self.dtr_check.setEnabled(is_connected)
        self.rts_check.setEnabled(is_connected)
        if not is_connected:
            for d in self.pin_dots.values():
                set_dot_color(d, T.muted_2, 8)
            self.duration_label.setText("连接时长：00:00:00")

    def send_payload(self, *_args) -> None:
        text = self.send_edit.toPlainText()
        if text == "":
            return
        try:
            payload = self.build_payload(text, self.send_mode_combo.currentText(), self.line_end_combo.currentText())
        except ValueError as exc:
            QMessageBox.warning(self, "发送失败", str(exc))
            return
        self.write_payload(payload)

    def write_payload(self, payload: bytes, log_text: str | None = None) -> bool:
        if not payload:
            return False
        if not self.connected:
            QMessageBox.warning(self, "发送失败", "请先连接串口。")
            self._log("SYS", "ERR", "发送失败：串口未连接。", T.red)
            return False

        ok = True
        if self.demo_mode:
            QTimer.singleShot(140, lambda: self.demo_reply(payload))
        elif self.serial and self.serial.isOpen():
            written = self.serial.write(payload)
            ok = written != -1
            if ok:
                self.serial.flush()
            else:
                self.error_packets += 1
                self._log("SYS", "ERR", f"串口写入失败：{self.serial.errorString()}", T.red)
        else:
            ok = False
            self.error_packets += 1
            self._log("SYS", "ERR", "串口未打开，无法发送。", T.red)

        if ok:
            self.tx_bytes += len(payload)
            self.tx_packets += 1
            self._log("TX", "TX", log_text or self.render_payload(payload), T.text)
            self.update_stats()
        return ok

    def build_payload(self, text: str, mode: str, line_end: str) -> bytes:
        if mode == "HEX":
            return parse_hex_bytes(text)
        content = decode_escapes(text)
        if line_end != "None":
            end = decode_escapes(line_end)
            if not content.endswith(end):
                content += end
        return content.encode("utf-8")

    def render_payload(self, data: bytes) -> str:
        if self.hex_check.isChecked():
            return " ".join(f"{b:02X}" for b in data)
        try:
            text = data.decode("utf-8", errors="replace")
            return text.replace("\r", "\\r").replace("\n", "\\n")
        except Exception:
            return " ".join(f"{b:02X}" for b in data)

    def on_serial_ready_read(self) -> None:
        if not self.serial:
            return
        data = bytes(self.serial.readAll())
        if not data:
            return
        self.rx_bytes += len(data)
        self.rx_packets += 1
        self._log("RX", "RX", self.render_payload(data), T.green)
        self.update_stats()

    def on_serial_error(self, error) -> None:
        if not self.serial or not HAS_QSERIAL:
            return
        if error == QSerialPort.SerialPortError.NoError:
            return
        # Some platforms emit harmless errors while closing; avoid duplicate scary popups.
        if not self.connected:
            return
        msg = self.serial.errorString() or str(error)
        self.error_packets += 1
        self.update_stats()
        self._log("SYS", "ERR", f"串口错误：{msg}", T.red)

    def append_demo_rx(self) -> None:
        samples = [
            b"+OK\r\n",
            b"+TEMP:25.6\r\n",
            b'{"id":1,"status":"ok","value":123.45}\r\n',
            bytes.fromhex("55 AA 5A A5 01 02 03 04"),
            b"+PING:32ms\r\n",
        ]
        self.receive_demo_data(random.choice(samples))

    def demo_reply(self, payload: bytes) -> None:
        upper = payload.upper()
        if b"AT+RESET" in upper:
            data = b"+RESET:OK\r\n"
        elif b"AT+VER" in upper:
            data = b"SmartDevice v1.2.3\r\n"
        elif b"AT+TEMP" in upper:
            data = b"+TEMP:25.6\r\n"
        elif b"AT+KEEP" in upper:
            data = b"+ALIVE\r\n"
        else:
            data = b"+OK\r\n"
        self.receive_demo_data(data)

    def receive_demo_data(self, data: bytes) -> None:
        if not self.connected:
            return
        self.rx_bytes += len(data)
        self.rx_packets += 1
        self._log("RX", "RX", self.render_payload(data), T.green)
        self.update_stats()

    # ------------------------------ Auto/script/tools ------------------------------
    def toggle_auto_send(self, *_args) -> None:
        if self.auto_switch.isChecked():
            self.start_auto_send()
        else:
            self.stop_auto_send(log=False)

    def toggle_auto_send_from_tile(self, *_args) -> None:
        self.auto_switch.setChecked(not self.auto_switch.isChecked())

    def start_auto_send(self) -> None:
        if not self.connected:
            self.auto_switch.blockSignals(True)
            self.auto_switch.setChecked(False)
            self.auto_switch.blockSignals(False)
            QMessageBox.warning(self, "自动发送", "请先连接串口。")
            return
        try:
            period = int(self.auto_period.text().strip())
            if period < 20:
                raise ValueError
        except ValueError:
            self.auto_switch.blockSignals(True)
            self.auto_switch.setChecked(False)
            self.auto_switch.blockSignals(False)
            QMessageBox.warning(self, "自动发送", "周期必须是大于等于 20 的毫秒整数。")
            return
        self.auto_send_timer.start(period)
        self._log("SYS", "INFO", f"自动发送已启动，周期 {period} ms。", T.green)

    def stop_auto_send(self, log: bool = True) -> None:
        if self.auto_send_timer.isActive():
            self.auto_send_timer.stop()
            if log:
                self._log("SYS", "INFO", "自动发送已停止。", T.orange)
        if self.auto_switch.isChecked():
            self.auto_switch.blockSignals(True)
            self.auto_switch.setChecked(False)
            self.auto_switch.blockSignals(False)

    def send_auto_payload_once(self, *_args) -> None:
        try:
            payload = self.build_payload(self.auto_data.text(), self.auto_mode_combo.currentText(), self.auto_line_end_combo.currentText())
        except ValueError as exc:
            QMessageBox.warning(self, "自动发送失败", str(exc))
            self.stop_auto_send()
            return
        self.write_payload(payload)

    def custom_send_dialog(self, *_args) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("自定义发送")
        dialog.resize(520, 260)
        layout = QVBoxLayout(dialog)
        edit = QTextEdit()
        edit.setPlaceholderText("输入要发送的数据，例如 AT+VER 或 01 03 00 00 00 0A")
        edit.setText(self.send_edit.toPlainText())
        mode = combo(["ASCII", "HEX"], self.send_mode_combo.currentText())
        end = combo(["\\r\\n", "\\n", "\\r", "None"], self.line_end_combo.currentText())
        form = QHBoxLayout()
        form.addWidget(label("模式", "Muted"))
        form.addWidget(mode)
        form.addWidget(label("行尾", "Muted"))
        form.addWidget(end)
        form.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(edit)
        layout.addLayout(form)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                payload = self.build_payload(edit.toPlainText(), mode.currentText(), end.currentText())
            except ValueError as exc:
                QMessageBox.warning(self, "发送失败", str(exc))
                return
            self.write_payload(payload)

    def open_script_dialog(self, *_args) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("脚本命令 / 多行发送")
        dialog.resize(620, 420)
        layout = QVBoxLayout(dialog)
        tip = label("每行一条命令；空行和 # 开头的行会跳过。发送模式使用主发送区的模式和行尾设置。", "Muted")
        edit = QTextEdit()
        edit.setPlaceholderText("AT+VER\nAT+TEMP\nAT+RESET")
        edit.setText("AT+VER\nAT+TEMP\nAT+RESET")
        interval_edit = QLineEdit("100")
        row = QHBoxLayout()
        row.addWidget(label("行间隔", "Muted"))
        row.addWidget(interval_edit)
        row.addWidget(label("ms", "Muted"))
        row.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("开始发送")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(tip)
        layout.addWidget(edit, 1)
        layout.addLayout(row)
        layout.addWidget(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        lines = [line.strip() for line in edit.toPlainText().splitlines() if line.strip() and not line.strip().startswith("#")]
        if not lines:
            return
        try:
            interval = max(20, int(interval_edit.text().strip()))
        except ValueError:
            QMessageBox.warning(self, "脚本命令", "行间隔必须是毫秒整数。")
            return
        self.script_queue = deque(lines)
        self.script_timer.start(interval)
        self._log("SYS", "INFO", f"脚本发送开始，共 {len(lines)} 行，间隔 {interval} ms。", T.green)
        self.send_next_script_line()

    def send_next_script_line(self) -> None:
        if not self.script_queue:
            self.script_timer.stop()
            self._log("SYS", "INFO", "脚本发送完成。", T.green)
            return
        line = self.script_queue.popleft()
        try:
            payload = self.build_payload(line, self.send_mode_combo.currentText(), self.line_end_combo.currentText())
        except ValueError as exc:
            self.error_packets += 1
            self._log("SYS", "ERR", f"脚本行发送失败：{exc} / {line}", T.red)
            self.update_stats()
            return
        self.write_payload(payload)

    def show_quick_command_menu(self, *_args) -> None:
        menu = QMenu(self)
        commands = [
            ("AT", "基础握手"),
            ("AT+VER", "读取版本"),
            ("AT+TEMP", "读取温度"),
            ("AT+RESET", "设备复位"),
            ("01 03 00 00 00 0A", "Modbus 示例 HEX"),
        ]
        for cmd, title in commands:
            action = menu.addAction(f"{title}    {cmd}")
            action.triggered.connect(lambda _=False, c=cmd: self.apply_quick_command(c))
        menu.exec(QCursor.pos())

    def apply_quick_command(self, cmd: str) -> None:
        self.send_edit.setText(cmd)
        if re.fullmatch(r"(?:[0-9a-fA-F]{2}[\s,;:_\-]*)+", cmd):
            self.send_mode_combo.setCurrentText("HEX")
            self.line_end_combo.setCurrentText("None")
        else:
            self.send_mode_combo.setCurrentText("ASCII")
            self.line_end_combo.setCurrentText("\\r\\n")
        self.send_payload()

    def parse_current_payload(self, *_args) -> None:
        text = self.send_edit.toPlainText().strip() or self.crc_data_edit.text().strip()
        try:
            if self.send_mode_combo.currentText() == "HEX" or re.fullmatch(r"(?:0x)?[0-9a-fA-F]{2}(?:[\s,;:_\-]*(?:0x)?[0-9a-fA-F]{2})*", text):
                data = parse_hex_bytes(text)
            else:
                data = decode_escapes(text).encode("utf-8")
        except ValueError as exc:
            QMessageBox.warning(self, "协议解析", str(exc))
            return
        ascii_preview = data.decode("utf-8", errors="replace").replace("\r", "\\r").replace("\n", "\\n")
        hex_preview = " ".join(f"{b:02X}" for b in data)
        crc_modbus = crc16_reflected(data, 0xFFFF)
        msg = (
            f"长度：{len(data)} 字节\n"
            f"HEX：{hex_preview}\n"
            f"ASCII：{ascii_preview}\n"
            f"CRC-16/MODBUS：0x{crc_modbus:04X}\n"
        )
        QMessageBox.information(self, "协议解析结果", msg)

    # ------------------------------ CRC / log / status ------------------------------
    def update_crc_result(self, *_args) -> None:
        if not hasattr(self, "crc_result_edit"):
            return
        try:
            data = parse_hex_bytes(self.crc_data_edit.text())
            init = int(self.crc_init_edit.text().strip().replace("0x", "").replace("0X", ""), 16)
            algo = self.crc_algo_combo.currentText()
            if algo in ("CRC-16/IBM", "CRC-16/MODBUS"):
                value = crc16_reflected(data, init)
                self.crc_result_edit.setText(f"0x{value:04X}")
            elif algo == "CRC-8":
                value = crc8(data, init)
                self.crc_result_edit.setText(f"0x{value:02X}")
            else:
                value = binascii.crc32(data, init) & 0xFFFFFFFF
                self.crc_result_edit.setText(f"0x{value:08X}")
        except Exception as exc:
            self.crc_result_edit.setText(f"错误：{exc}")

    def copy_crc_result(self, *_args) -> None:
        QApplication.clipboard().setText(self.crc_result_edit.text())
        self._log("SYS", "INFO", f"CRC 结果已复制：{self.crc_result_edit.text()}", T.muted)

    def _log(self, direction: str, level: str, message: str, color: str | None = None) -> None:
        self.log_view.add_entry(direction, level, message, color, append_visible=not self.paused)

    def rebuild_log(self, *_args) -> None:
        self.log_view.rebuild(self.log_filter_combo.currentText(), self.timestamp_check.isChecked())

    def toggle_wrap(self, *_args) -> None:
        if self.wrap_check.isChecked():
            self.log_view.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        else:
            self.log_view.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)

    def toggle_pause(self, *_args) -> None:
        self.paused = not self.paused
        self.pause_button.setText("继续" if self.paused else "暂停")
        if not self.paused:
            self.rebuild_log()
            self._log("SYS", "INFO", "日志显示已恢复。", T.muted)
        else:
            self._log("SYS", "INFO", "日志显示已暂停，数据仍会继续统计。", T.orange)

    def clear_log(self, *_args) -> None:
        self.log_view.clear_all()
        self._log("SYS", "INFO", "日志已清空。", T.muted)

    def save_log(self, *_args) -> None:
        default = f"serial_log_{QDateTime.currentDateTime().toString('yyyyMMdd_HHmmss')}.txt"
        path, _ = QFileDialog.getSaveFileName(self, "保存日志", str(Path.home() / default), "Text Files (*.txt);;All Files (*)")
        if not path:
            return
        try:
            Path(path).write_text(self.log_view.plain_text_all(), encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self, "保存失败", str(exc))
            return
        self._log("SYS", "INFO", f"日志已保存：{path}", T.green)

    def search_log(self, *_args) -> None:
        pattern = self.search_edit.text().strip()
        if not pattern:
            return
        cursor = self.log_view.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self.log_view.setTextCursor(cursor)
        if not self.log_view.find(pattern):
            QMessageBox.information(self, "查找", "没有找到匹配内容。")

    def update_clock(self) -> None:
        self.clock_label.setText("系统时间：" + QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss"))
        if self.connected and self.connected_at is not None:
            seconds = self.connected_at.secsTo(QDateTime.currentDateTime())
            h, rem = divmod(seconds, 3600)
            m, s = divmod(rem, 60)
            self.duration_label.setText(f"连接时长：{h:02d}:{m:02d}:{s:02d}")

    def update_realtime_status(self) -> None:
        tx_rate = (self.tx_bytes - self.last_tx_bytes) / 1024.0
        rx_rate = (self.rx_bytes - self.last_rx_bytes) / 1024.0
        self.last_tx_bytes = self.tx_bytes
        self.last_rx_bytes = self.rx_bytes
        self.tx_rate_label.setText(f"TX: {tx_rate:.1f} KB/s")
        self.rx_rate_label.setText(f"RX: {rx_rate:.1f} KB/s")
        self.speed_chart.push(tx_rate, rx_rate)
        self.update_buffers()
        self.update_pin_status()

    def update_stats(self) -> None:
        self.tx_label.setText(format_bytes(self.tx_bytes))
        self.rx_label.setText(format_bytes(self.rx_bytes))
        self.tx_packets_label.setText(f"{self.tx_packets} 包")
        self.rx_packets_label.setText(f"{self.rx_packets} 包")
        self.error_label.setText(str(self.error_packets))
        self.crc_error_label.setText(str(self.crc_error_packets))
        self.update_buffers()

    def update_buffers(self) -> None:
        rx_pending = 0
        tx_pending = 0
        if self.serial and self.serial.isOpen():
            rx_pending = max(0, int(self.serial.bytesAvailable()))
            tx_pending = max(0, int(self.serial.bytesToWrite()))
        cap = 1024 * 1024
        rx_ratio = min(1000, int(rx_pending / cap * 1000))
        tx_ratio = min(1000, int(tx_pending / cap * 1000))
        self.rx_progress.setValue(rx_ratio)
        self.tx_progress.setValue(tx_ratio)
        self.rx_buffer_label.setText(f"接收缓存    {format_bytes(rx_pending)} / 1.0 MB        {rx_ratio / 10:.1f}%")
        self.tx_buffer_label.setText(f"发送缓存    {format_bytes(tx_pending)} / 1.0 MB        {tx_ratio / 10:.1f}%")

    def update_pin_status(self) -> None:
        if not self.serial or not self.serial.isOpen() or not HAS_QSERIAL:
            if not self.connected:
                for d in self.pin_dots.values():
                    set_dot_color(d, T.muted_2, 8)
            return
        signals = self.serial.pinoutSignals()
        mapping = {
            "CTS": QSerialPort.PinoutSignal.ClearToSendSignal,
            "DSR": QSerialPort.PinoutSignal.DataSetReadySignal,
            "RI": QSerialPort.PinoutSignal.RingIndicatorSignal,
            "DCD": QSerialPort.PinoutSignal.DataCarrierDetectSignal,
        }
        for name, flag in mapping.items():
            active = bool(signals & flag)
            set_dot_color(self.pin_dots[name], T.green if active else T.muted_2, 8)

    def apply_dtr_rts(self, *_args) -> None:
        if self.serial and self.serial.isOpen():
            self.serial.setDataTerminalReady(self.dtr_check.isChecked())
            self.serial.setRequestToSend(self.rts_check.isChecked())

    def add_recent_connection(self, port: str) -> None:
        item = (f"▧  {port}", f"{self.baud_combo.currentText()}    刚刚", QDateTime.currentDateTime().toString("HH:mm:ss"))
        self.recent_connections.appendleft(item)
        self.render_recent_connections()

    def render_recent_connections(self) -> None:
        if not hasattr(self, "recent_rows_layout"):
            return
        while self.recent_rows_layout.count():
            item = self.recent_rows_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if not self.recent_connections:
            defaults = [("▧  COM6", "115200    2分钟前", ""), ("▧  COM3", "921600    1小时前", ""), ("▧  COM12", "115200    昨天", "")]
            rows = defaults
        else:
            rows = list(self.recent_connections)
        for left, right, _ in rows:
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            h.addWidget(label(left))
            h.addStretch(1)
            h.addWidget(label(right, "Muted"))
            self.recent_rows_layout.addWidget(row)

    # ------------------------------ small UI helpers ------------------------------
    def new_session(self, *_args) -> None:
        self.disconnect_serial()
        self.tx_bytes = self.rx_bytes = self.tx_packets = self.rx_packets = 0
        self.error_packets = self.crc_error_packets = 0
        self.last_tx_bytes = self.last_rx_bytes = 0
        self.log_view.clear_all()
        self.update_stats()
        self._log("SYS", "INFO", "已创建新会话。", T.green)

    def show_settings_tip(self, *_args) -> None:
        QMessageBox.information(self, "设置", "这里可以继续扩展主题、保存路径、默认串口参数等配置。")

    def toggle_theme_tip(self, *_args) -> None:
        QMessageBox.information(self, "主题", "当前示例实现了深色主题；后续可在这里加入浅色/深色切换。")

    def tab_tip(self, name: str) -> None:
        if "串口调试" in name:
            return
        QMessageBox.information(self, "模块", f"{name} 模块入口已预留，可在此基础上扩展完整页面。")

    def parity_abbr(self) -> str:
        return {"None": "N", "Even": "E", "Odd": "O", "Mark": "M", "Space": "S"}.get(self.parity_combo.currentText(), "N")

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
