"""
Embedded Serial Tool - PyQt6 功能完整版

运行：
    pip install PyQt6
    python embedded_serial_tool_pyqt.py

可选：
    PyQt6 自带 QtSerialPort 时会使用真实串口；没有串口或没有 QtSerialPort 时会自动提供 DEMO 端口，方便调试界面和流程。

已实现：
- 透明/半透明无边框窗口，自定义最小化、最大化、关闭按钮
- 串口扫描、连接、断开、自定义波特率、DTR/RTS、线路状态
- ASCII/HEX 收发、日志过滤、搜索、保存、自动发送、快捷发送、脚本发送
- 数据曲线：从 RX/TX 中提取 ASCII 数值或字节值，实时绘图、表格、导出 CSV
- 数据包分析：自动、换行、固定长度、帧头帧尾、JSON、AT、Modbus RTU 解析，导出 CSV
- AT 指令：指令库、增删改、搜索、单条发送、序列发送、JSON 持久化
- 固件升级：选择文件、生成测试固件、分包发送、简单帧协议、进度、暂停/继续/停止
- 多会话：创建、复制、激活、连接、断开、删除、导入/导出会话配置，支持多串口对象
"""

from __future__ import annotations

import binascii
import codecs
import csv
import html
import json
import math
import os
import random
import re
import sys
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Deque, Dict, Iterable, List, Optional, Tuple

from PyQt6.QtCore import QDateTime, QIODevice, QPoint, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIntValidator, QMouseEvent, QPainter, QPainterPath, QPen, QTextCursor
from PyQt6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizeGrip,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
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


# -----------------------------------------------------------------------------
# 主题与通用样式
# -----------------------------------------------------------------------------


@dataclass(frozen=True)
class Theme:
    bg: str = "#07101c"
    shell: str = "rgba(8, 18, 31, 235)"
    panel: str = "#101b2b"
    panel_2: str = "#142235"
    panel_3: str = "#0b1422"
    border: str = "#26384f"
    border_soft: str = "#1d2b3e"
    text: str = "#edf4ff"
    muted: str = "#a7b3c4"
    muted_2: str = "#718198"
    blue: str = "#2f86ff"
    blue_2: str = "#1e6df0"
    cyan: str = "#1ed6ff"
    green: str = "#34d686"
    orange: str = "#ffad33"
    red: str = "#ff6370"
    purple: str = "#9b86ff"


T = Theme()

APP_QSS = f"""
* {{
    font-family: "Microsoft YaHei", "Segoe UI", "PingFang SC", Arial, sans-serif;
    font-size: 13px;
    color: {T.text};
}}
QWidget#WindowRoot {{
    background: transparent;
}}
QFrame#Shell {{
    background-color: {T.shell};
    border: 1px solid rgba(95, 136, 185, 0.42);
    border-radius: 18px;
}}
QFrame#TitleBar {{
    background: rgba(255, 255, 255, 0.015);
    border: 0;
    border-top-left-radius: 18px;
    border-top-right-radius: 18px;
}}
QFrame#Card {{
    background: rgba(16, 27, 43, 0.94);
    border: 1px solid {T.border_soft};
    border-radius: 12px;
}}
QFrame#CardSoft {{
    background: rgba(20, 34, 53, 0.88);
    border: 1px solid {T.border_soft};
    border-radius: 10px;
}}
QFrame#TopBar {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(16, 27, 43, 0.96), stop:1 rgba(18, 29, 47, 0.92));
    border: 1px solid {T.border_soft};
    border-radius: 12px;
}}
QLabel#AppTitle {{
    font-size: 16px;
    font-weight: 800;
}}
QLabel#Title {{
    font-size: 22px;
    font-weight: 800;
}}
QLabel#SubTitle {{
    font-size: 12px;
    color: {T.muted};
}}
QLabel#SectionTitle {{
    font-size: 15px;
    font-weight: 800;
}}
QLabel#Muted {{
    color: {T.muted};
}}
QLabel#TinyMuted {{
    color: {T.muted_2};
    font-size: 11px;
}}
QLabel#Pill {{
    background: rgba(47, 134, 255, 0.14);
    color: {T.blue};
    border: 1px solid rgba(47, 134, 255, 0.25);
    padding: 4px 8px;
    border-radius: 10px;
    font-weight: 700;
}}
QLabel#MetricValueBlue {{
    color: {T.blue};
    font-size: 22px;
    font-weight: 900;
}}
QLabel#MetricValueGreen {{
    color: {T.green};
    font-size: 22px;
    font-weight: 900;
}}
QLabel#MetricValueRed {{
    color: {T.red};
    font-size: 24px;
    font-weight: 900;
}}
QLabel#MetricValueOrange {{
    color: {T.orange};
    font-size: 24px;
    font-weight: 900;
}}
QPushButton, QToolButton {{
    background: rgba(18, 30, 48, 0.95);
    border: 1px solid {T.border};
    border-radius: 8px;
    padding: 7px 12px;
    color: {T.text};
}}
QPushButton:hover, QToolButton:hover {{
    background: rgba(28, 45, 70, 0.98);
    border-color: #3a5a7f;
}}
QPushButton:pressed, QToolButton:pressed {{
    background: rgba(11, 20, 34, 0.98);
}}
QPushButton#Primary {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #37a3ff, stop:1 #1c60e6);
    border: 1px solid #4aa4ff;
    color: white;
    font-weight: 800;
}}
QPushButton#Primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #56b2ff, stop:1 #2b72ff);
}}
QPushButton#Danger {{
    color: {T.red};
    border-color: rgba(255, 99, 112, 0.46);
    background: rgba(255, 99, 112, 0.06);
    font-weight: 800;
}}
QPushButton#Danger:hover {{
    background: rgba(255, 99, 112, 0.15);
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
    padding: 10px 13px;
    text-align: left;
}}
QPushButton#TabButton[active="true"] {{
    color: {T.cyan};
    border-bottom: 2px solid {T.cyan};
    font-weight: 900;
}}
QPushButton#SideButton {{
    background: rgba(47, 134, 255, 0.10);
    color: {T.blue};
    border-color: rgba(47, 134, 255, 0.25);
    font-weight: 800;
}}
QToolButton#TitleButton {{
    background: transparent;
    border: 0;
    border-radius: 8px;
    padding: 4px;
    font-size: 15px;
}}
QToolButton#TitleButton:hover {{
    background: rgba(255, 255, 255, 0.08);
}}
QToolButton#CloseButton {{
    background: transparent;
    border: 0;
    border-radius: 8px;
    padding: 4px;
    font-size: 15px;
}}
QToolButton#CloseButton:hover {{
    background: rgba(255, 99, 112, 0.85);
}}
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox {{
    background: rgba(11, 20, 34, 0.96);
    border: 1px solid {T.border};
    border-radius: 8px;
    padding: 7px 9px;
    selection-background-color: {T.blue};
    selection-color: white;
}}
QTextEdit#LogView, QPlainTextEdit#CodeEdit {{
    background: rgba(7, 15, 26, 0.98);
    border: 1px solid {T.border_soft};
    border-radius: 10px;
    padding: 10px;
    font-family: "Cascadia Mono", "Consolas", "JetBrains Mono", monospace;
    font-size: 13px;
}}
QComboBox::drop-down {{
    width: 22px;
    border: none;
}}
QComboBox QAbstractItemView {{
    background: {T.panel};
    border: 1px solid {T.border};
    selection-background-color: #223654;
    outline: 0;
}}
QCheckBox {{
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid {T.border};
    background: {T.panel_3};
}}
QCheckBox::indicator:checked {{
    background: {T.blue};
    border-color: {T.blue};
}}
QListWidget {{
    background: transparent;
    border: 0;
    outline: 0;
}}
QListWidget::item {{
    padding: 9px 8px;
    border-radius: 8px;
}}
QListWidget::item:hover {{
    background: rgba(255,255,255,0.04);
}}
QListWidget::item:selected {{
    background: rgba(47, 134, 255, 0.16);
    color: {T.blue};
}}
QTableWidget {{
    background: rgba(7, 15, 26, 0.92);
    border: 1px solid {T.border_soft};
    border-radius: 10px;
    gridline-color: {T.border_soft};
    selection-background-color: rgba(47, 134, 255, 0.24);
    outline: 0;
}}
QHeaderView::section {{
    background: rgba(20, 34, 53, 0.98);
    color: {T.muted};
    padding: 7px 8px;
    border: 0;
    border-right: 1px solid {T.border_soft};
}}
QProgressBar {{
    background: rgba(7, 15, 26, 0.96);
    border: 1px solid {T.border};
    border-radius: 8px;
    text-align: center;
    height: 20px;
}}
QProgressBar::chunk {{
    border-radius: 8px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {T.cyan}, stop:1 {T.blue});
}}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: rgba(122, 145, 176, 0.35);
    border-radius: 5px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: rgba(122, 145, 176, 0.35);
    border-radius: 5px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0px; }}
"""


# -----------------------------------------------------------------------------
# 通用工具函数
# -----------------------------------------------------------------------------


def now_str(ms: bool = True) -> str:
    return QDateTime.currentDateTime().toString("HH:mm:ss.zzz" if ms else "HH:mm:ss")


def readable_size(value: int) -> str:
    units = ["B", "KB", "MB", "GB"]
    f = float(max(0, value))
    for unit in units:
        if f < 1024 or unit == units[-1]:
            if unit == "B":
                return f"{int(f)} {unit}"
            return f"{f:.2f} {unit}"
        f /= 1024
    return f"{value} B"


def clean_hex_text(text: str) -> str:
    text = re.sub(r"0x", "", text, flags=re.IGNORECASE)
    return re.sub(r"[^0-9a-fA-F]", "", text)


def parse_hex_bytes(text: str, allow_empty: bool = True) -> bytes:
    clean = clean_hex_text(text)
    if not clean:
        if allow_empty:
            return b""
        raise ValueError("HEX 内容为空")
    if len(clean) % 2 != 0:
        raise ValueError("HEX 字符数量必须为偶数")
    try:
        return bytes.fromhex(clean)
    except ValueError as exc:
        raise ValueError("HEX 内容包含非法字符") from exc


def bytes_to_hex(data: bytes, max_len: Optional[int] = None) -> str:
    body = data if max_len is None else data[:max_len]
    text = " ".join(f"{b:02X}" for b in body)
    if max_len is not None and len(data) > max_len:
        text += f" ... (+{len(data) - max_len}B)"
    return text


def decode_serial_text(data: bytes) -> str:
    if not data:
        return ""

    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig", errors="replace")
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")

    if len(data) >= 4:
        even = data[0::2]
        odd = data[1::2]
        even_nul = even.count(0) / max(1, len(even))
        odd_nul = odd.count(0) / max(1, len(odd))
        if odd_nul >= 0.35 and even_nul <= 0.08:
            return data.decode("utf-16-le", errors="replace")
        if even_nul >= 0.35 and odd_nul <= 0.08:
            return data.decode("utf-16-be", errors="replace")

    utf8_text = data.decode("utf-8", errors="replace")
    gb_text = data.decode("gb18030", errors="replace")
    if gb_text.count("\ufffd") < utf8_text.count("\ufffd"):
        return gb_text
    return utf8_text


def is_utf16_like(data: bytes) -> bool:
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return True
    if len(data) < 4:
        return False
    even = data[0::2]
    odd = data[1::2]
    even_nul = even.count(0) / max(1, len(even))
    odd_nul = odd.count(0) / max(1, len(odd))
    return (odd_nul >= 0.35 and even_nul <= 0.08) or (even_nul >= 0.35 and odd_nul <= 0.08)


def decode_utf8_stream(decoder: object, data: bytes) -> str:
    try:
        return str(decoder.decode(data, final=False))
    except Exception:
        return decode_serial_text(data)


def invalid_utf8_ratio(data: bytes) -> float:
    if not data:
        return 0.0
    text = data.decode("utf-8", errors="replace")
    return text.count("\ufffd") / max(1, len(text))


def escape_serial_text(text: str) -> str:
    return (
        text.replace("\0", "\\0")
        .replace("\r", "\\r")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )


def bytes_to_ascii(data: bytes, max_len: Optional[int] = None) -> str:
    body = data if max_len is None else data[:max_len]
    text = escape_serial_text(decode_serial_text(body))
    if max_len is not None and len(data) > max_len:
        text += f" ... (+{len(data) - max_len}B)"
    return text


def bytes_to_log_text(data: bytes, max_len: Optional[int] = None, decoded_text: Optional[str] = None) -> str:
    text = escape_serial_text(decoded_text if decoded_text is not None else decode_serial_text(data if max_len is None else data[:max_len]))
    if max_len is not None and len(data) > max_len:
        text += f" ... (+{len(data) - max_len}B)"
    if invalid_utf8_ratio(data) >= 0.18:
        text += f"    [HEX {bytes_to_hex(data, 80)}]"
    return text


def decode_escapes(text: str) -> str:
    def repl(match: re.Match[str]) -> str:
        return chr(int(match.group(1), 16))

    text = re.sub(r"\\x([0-9a-fA-F]{2})", repl, text)
    text = text.replace("\\r", "\r").replace("\\n", "\n").replace("\\t", "\t")
    text = text.replace("\\0", "\0")
    return text


def text_to_bytes(text: str, line_ending: str = "无") -> bytes:
    ending_map = {
        "无": "",
        "\\r": "\r",
        "\\n": "\n",
        "\\r\\n": "\r\n",
    }
    return (decode_escapes(text) + ending_map.get(line_ending, "")).encode("utf-8", errors="replace")


def crc16_lsb(data: bytes, init: int = 0x0000, poly: int = 0xA001) -> int:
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


def calc_crc(name: str, data: bytes) -> int:
    if name == "CRC-16/IBM":
        return crc16_lsb(data, init=0x0000)
    if name == "CRC-16/MODBUS":
        return crc16_lsb(data, init=0xFFFF)
    if name == "CRC-8":
        return crc8(data)
    if name == "CRC-32":
        return binascii.crc32(data) & 0xFFFFFFFF
    return sum(data) & 0xFFFF


def extract_numbers_from_ascii(data: bytes) -> List[float]:
    text = decode_serial_text(data)
    return [float(x) for x in re.findall(r"[-+]?\d+(?:\.\d+)?", text)]


def is_probably_printable(data: bytes) -> bool:
    if not data:
        return True
    text = decode_serial_text(data)
    if not text:
        return False
    useful = sum(1 for ch in text if ch in "\r\n\t" or ch.isprintable())
    bad = text.count("\ufffd")
    return useful / len(text) > 0.82 and bad / len(text) <= 0.1


def make_simple_frame(frame_type: int, seq: int, payload: bytes) -> bytes:
    body = bytes([frame_type & 0xFF]) + seq.to_bytes(2, "big") + len(payload).to_bytes(2, "big") + payload
    checksum = sum(body) & 0xFFFF
    return b"\x55\xAA" + body + checksum.to_bytes(2, "big")


def safe_int(text: str, default: int = 0) -> int:
    try:
        return int(str(text).strip())
    except Exception:
        return default


def app_data_path(filename: str) -> Path:
    base = Path.home() / ".embedded_serial_tool"
    base.mkdir(parents=True, exist_ok=True)
    return base / filename


# -----------------------------------------------------------------------------
# 数据结构
# -----------------------------------------------------------------------------


@dataclass
class LogRecord:
    timestamp: str
    direction: str
    data: bytes = b""
    message: str = ""
    level: str = "INFO"
    session_id: str = ""
    decoded_text: str = ""


@dataclass
class SerialSession:
    id: str
    name: str
    port_name: str = "DEMO-COM6"
    baud: int = 115200
    data_bits: int = 8
    stop_bits: str = "1"
    parity: str = "None"
    note: str = ""
    serial: object = None
    connected: bool = False
    created_at: float = field(default_factory=time.time)
    connected_at: float = 0.0
    tx_bytes: int = 0
    rx_bytes: int = 0
    tx_packets: int = 0
    rx_packets: int = 0
    error_packets: int = 0
    crc_errors: int = 0
    current_tx: int = 0
    current_rx: int = 0
    last_tx_rate: int = 0
    last_rx_rate: int = 0
    log: Deque[LogRecord] = field(default_factory=lambda: deque(maxlen=2500))
    rx_text_decoder: object = field(default_factory=lambda: codecs.getincrementaldecoder("utf-8")("replace"))

    @property
    def elapsed_text(self) -> str:
        if not self.connected or self.connected_at <= 0:
            return "00:00:00"
        sec = int(time.time() - self.connected_at)
        h, rem = divmod(sec, 3600)
        m, s = divmod(rem, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"


# -----------------------------------------------------------------------------
# 小组件
# -----------------------------------------------------------------------------


class TitleBar(QFrame):
    def __init__(self, main_window: "MainWindow") -> None:
        super().__init__()
        self.main_window = main_window
        self.setObjectName("TitleBar")
        self.setFixedHeight(46)
        self._drag_pos: Optional[QPoint] = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 10, 0)
        layout.setSpacing(10)

        icon = QLabel("◈")
        icon.setStyleSheet(f"font-size: 20px; color: {T.cyan}; font-weight: 900;")
        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        title = QLabel("Embedded Serial Tool")
        title.setObjectName("AppTitle")
        subtitle = QLabel("嵌入式串口工具 · 功能完整版")
        subtitle.setObjectName("TinyMuted")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        layout.addWidget(icon)
        layout.addLayout(title_box)
        layout.addStretch(1)

        badge = QLabel("Transparent UI")
        badge.setObjectName("Pill")
        layout.addWidget(badge)

        self.btn_min = QToolButton()
        self.btn_min.setObjectName("TitleButton")
        self.btn_min.setText("—")
        self.btn_min.setFixedSize(34, 30)
        self.btn_min.clicked.connect(self.main_window.showMinimized)
        layout.addWidget(self.btn_min)

        self.btn_max = QToolButton()
        self.btn_max.setObjectName("TitleButton")
        self.btn_max.setText("□")
        self.btn_max.setFixedSize(34, 30)
        self.btn_max.clicked.connect(self.main_window.toggle_max_restore)
        layout.addWidget(self.btn_max)

        self.btn_close = QToolButton()
        self.btn_close.setObjectName("CloseButton")
        self.btn_close.setText("×")
        self.btn_close.setFixedSize(34, 30)
        self.btn_close.clicked.connect(self.main_window.close)
        layout.addWidget(self.btn_close)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.main_window.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            if not self.main_window.isMaximized():
                self.main_window.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_pos = None
        event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.main_window.toggle_max_restore()
            event.accept()


class StatusDot(QLabel):
    def __init__(self, color: str = T.muted_2, size: int = 9) -> None:
        super().__init__()
        self._size = size
        self.setFixedSize(size + 2, size + 2)
        self.set_color(color)

    def set_color(self, color: str) -> None:
        self.setStyleSheet(f"background: {color}; border-radius: {self._size // 2}px;")


class RateChartWidget(QWidget):
    def __init__(self, max_points: int = 80) -> None:
        super().__init__()
        self.max_points = max_points
        self.tx_values: Deque[float] = deque([0.0] * 10, maxlen=max_points)
        self.rx_values: Deque[float] = deque([0.0] * 10, maxlen=max_points)
        self.setMinimumHeight(95)

    def add_rates(self, tx: float, rx: float) -> None:
        self.tx_values.append(float(tx))
        self.rx_values.append(float(rx))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ANN001
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(8, 8, -8, -8)
        painter.fillRect(rect, QColor(8, 15, 26, 180))
        grid_pen = QPen(QColor(75, 93, 122, 70), 1)
        painter.setPen(grid_pen)
        for i in range(1, 4):
            y = rect.top() + rect.height() * i / 4
            painter.drawLine(rect.left(), int(y), rect.right(), int(y))
        max_v = max(max(self.tx_values, default=0), max(self.rx_values, default=0), 1.0)
        max_v = max(max_v, 256.0)
        self._draw_series(painter, rect, list(self.rx_values), max_v, QColor(T.green))
        self._draw_series(painter, rect, list(self.tx_values), max_v, QColor(T.blue))
        painter.setPen(QColor(T.muted_2))
        painter.drawText(rect.adjusted(4, 2, -4, -2), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, f"max {readable_size(int(max_v))}/s")

    def _draw_series(self, painter: QPainter, rect, values: List[float], max_v: float, color: QColor) -> None:  # noqa: ANN001
        if len(values) < 2:
            return
        path = QPainterPath()
        step = rect.width() / max(1, len(values) - 1)
        for i, v in enumerate(values):
            x = rect.left() + i * step
            y = rect.bottom() - (min(v, max_v) / max_v) * rect.height()
            if i == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        pen = QPen(color, 2)
        painter.setPen(pen)
        painter.drawPath(path)


class NumericChartWidget(QWidget):
    def __init__(self, max_points: int = 500) -> None:
        super().__init__()
        self.values: Deque[float] = deque(maxlen=max_points)
        self.auto_scale = True
        self.fixed_min = 0.0
        self.fixed_max = 255.0
        self.setMinimumHeight(320)

    def add_values(self, values: Iterable[float]) -> None:
        for value in values:
            if math.isfinite(float(value)):
                self.values.append(float(value))
        self.update()

    def clear(self) -> None:
        self.values.clear()
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ANN001
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(45, 18, -18, -34)
        painter.fillRect(self.rect(), QColor(7, 15, 26, 125))
        painter.setPen(QPen(QColor(74, 93, 122, 80), 1))
        for i in range(5):
            y = rect.top() + rect.height() * i / 4
            painter.drawLine(rect.left(), int(y), rect.right(), int(y))
        for i in range(1, 8):
            x = rect.left() + rect.width() * i / 8
            painter.drawLine(int(x), rect.top(), int(x), rect.bottom())

        if not self.values:
            painter.setPen(QColor(T.muted))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "等待串口数据：ASCII 数值或字节值会实时显示在这里")
            return

        values = list(self.values)
        if self.auto_scale:
            min_v, max_v = min(values), max(values)
            if abs(max_v - min_v) < 1e-9:
                min_v -= 1
                max_v += 1
            pad = (max_v - min_v) * 0.08
            min_v -= pad
            max_v += pad
        else:
            min_v, max_v = self.fixed_min, self.fixed_max
            if max_v <= min_v:
                max_v = min_v + 1

        painter.setPen(QColor(T.muted_2))
        painter.drawText(4, rect.top() + 8, f"{max_v:.2f}")
        painter.drawText(4, rect.bottom(), f"{min_v:.2f}")

        path = QPainterPath()
        step = rect.width() / max(1, len(values) - 1)
        for i, v in enumerate(values):
            x = rect.left() + i * step
            ratio = (v - min_v) / (max_v - min_v)
            y = rect.bottom() - max(0.0, min(1.0, ratio)) * rect.height()
            if i == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        painter.setPen(QPen(QColor(T.cyan), 2.2))
        painter.drawPath(path)
        painter.setPen(QColor(T.muted))
        painter.drawText(rect.adjusted(4, 4, -4, -4), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, f"points: {len(values)}   latest: {values[-1]:.4g}")


# -----------------------------------------------------------------------------
# 功能页：数据曲线
# -----------------------------------------------------------------------------


class DataCurvePage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.capturing = True
        self.samples: List[Tuple[str, str, float, str]] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        toolbar = QFrame()
        toolbar.setObjectName("Card")
        tb = QHBoxLayout(toolbar)
        tb.setContentsMargins(12, 10, 12, 10)
        tb.addWidget(self._title("数据曲线", "从串口数据中提取数字并实时绘图"))
        tb.addStretch(1)
        tb.addWidget(QLabel("采集源"))
        self.source_combo = QComboBox()
        self.source_combo.addItems(["RX ASCII数值", "RX字节值", "TX+RX ASCII数值", "TX+RX字节值"])
        tb.addWidget(self.source_combo)
        self.auto_scale_check = QCheckBox("自动缩放")
        self.auto_scale_check.setChecked(True)
        self.auto_scale_check.stateChanged.connect(self._update_scale)
        tb.addWidget(self.auto_scale_check)
        self.start_btn = QPushButton("暂停采集")
        self.start_btn.clicked.connect(self.toggle_capture)
        tb.addWidget(self.start_btn)
        clear_btn = QPushButton("清空")
        clear_btn.clicked.connect(self.clear)
        tb.addWidget(clear_btn)
        export_btn = QPushButton("导出CSV")
        export_btn.clicked.connect(self.export_csv)
        tb.addWidget(export_btn)
        layout.addWidget(toolbar)

        content = QHBoxLayout()
        chart_card = QFrame()
        chart_card.setObjectName("Card")
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(12, 12, 12, 12)
        self.chart = NumericChartWidget()
        chart_layout.addWidget(self.chart, 1)
        stat_row = QHBoxLayout()
        self.latest_label = QLabel("Latest: --")
        self.latest_label.setObjectName("Muted")
        self.min_label = QLabel("Min: --")
        self.min_label.setObjectName("Muted")
        self.max_label = QLabel("Max: --")
        self.max_label.setObjectName("Muted")
        self.count_label = QLabel("Count: 0")
        self.count_label.setObjectName("Muted")
        for label in [self.latest_label, self.min_label, self.max_label, self.count_label]:
            stat_row.addWidget(label)
        stat_row.addStretch(1)
        chart_layout.addLayout(stat_row)
        content.addWidget(chart_card, 3)

        table_card = QFrame()
        table_card.setObjectName("Card")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(12, 12, 12, 12)
        head = QLabel("采样数据")
        head.setObjectName("SectionTitle")
        table_layout.addWidget(head)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["时间", "方向", "数值", "原始片段"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table_layout.addWidget(self.table, 1)
        content.addWidget(table_card, 2)
        layout.addLayout(content, 1)

    def _title(self, title: str, subtitle: str) -> QWidget:
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        t = QLabel(title)
        t.setObjectName("SectionTitle")
        s = QLabel(subtitle)
        s.setObjectName("TinyMuted")
        v.addWidget(t)
        v.addWidget(s)
        return box

    def _update_scale(self) -> None:
        self.chart.auto_scale = self.auto_scale_check.isChecked()
        self.chart.update()

    def toggle_capture(self) -> None:
        self.capturing = not self.capturing
        self.start_btn.setText("暂停采集" if self.capturing else "开始采集")

    def feed_serial(self, direction: str, data: bytes) -> None:
        if not self.capturing:
            return
        source = self.source_combo.currentText()
        if source.startswith("RX") and direction != "RX":
            return
        if "ASCII" in source:
            values = extract_numbers_from_ascii(data)
            raw = bytes_to_ascii(data, 80)
        else:
            values = [float(v) for v in data[:64]]
            raw = bytes_to_hex(data, 80)
        if not values:
            return
        self.chart.add_values(values)
        for value in values[:32]:
            self.samples.append((now_str(), direction, float(value), raw))
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(self.samples[-1][0]))
            self.table.setItem(row, 1, QTableWidgetItem(direction))
            self.table.setItem(row, 2, QTableWidgetItem(f"{value:.6g}"))
            self.table.setItem(row, 3, QTableWidgetItem(raw))
        while self.table.rowCount() > 800:
            self.table.removeRow(0)
        self.table.scrollToBottom()
        self._refresh_stats()

    def _refresh_stats(self) -> None:
        values = list(self.chart.values)
        if not values:
            self.latest_label.setText("Latest: --")
            self.min_label.setText("Min: --")
            self.max_label.setText("Max: --")
            self.count_label.setText("Count: 0")
            return
        self.latest_label.setText(f"Latest: {values[-1]:.6g}")
        self.min_label.setText(f"Min: {min(values):.6g}")
        self.max_label.setText(f"Max: {max(values):.6g}")
        self.count_label.setText(f"Count: {len(values)}")

    def clear(self) -> None:
        self.samples.clear()
        self.chart.clear()
        self.table.setRowCount(0)
        self._refresh_stats()

    def export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "导出曲线数据", "curve_samples.csv", "CSV Files (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["time", "direction", "value", "raw"])
            writer.writerows(self.samples)
        QMessageBox.information(self, "导出完成", f"已导出 {len(self.samples)} 条采样数据。")


# -----------------------------------------------------------------------------
# 功能页：数据包分析
# -----------------------------------------------------------------------------


class PacketAnalysisPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.buffers: Dict[str, bytearray] = {"RX": bytearray(), "TX": bytearray()}
        self.packet_index = 0
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        toolbar = QFrame()
        toolbar.setObjectName("Card")
        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.addWidget(self._title("数据包分析", "支持换行、定长、帧头帧尾、JSON、AT、Modbus RTU 等解析方式"))
        layout.addStretch(1)
        layout.addWidget(QLabel("解析模式"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["自动识别", "按换行", "固定长度", "帧头帧尾", "JSON", "AT响应", "Modbus RTU"])
        layout.addWidget(self.mode_combo)
        layout.addWidget(QLabel("固定长度"))
        self.fixed_len_spin = QSpinBox()
        self.fixed_len_spin.setRange(1, 4096)
        self.fixed_len_spin.setValue(8)
        layout.addWidget(self.fixed_len_spin)
        layout.addWidget(QLabel("帧头"))
        self.header_edit = QLineEdit("55 AA")
        self.header_edit.setFixedWidth(85)
        layout.addWidget(self.header_edit)
        layout.addWidget(QLabel("帧尾"))
        self.tail_edit = QLineEdit("0D 0A")
        self.tail_edit.setFixedWidth(85)
        layout.addWidget(self.tail_edit)
        self.pause_check = QCheckBox("暂停")
        layout.addWidget(self.pause_check)
        clear_btn = QPushButton("清空")
        clear_btn.clicked.connect(self.clear)
        layout.addWidget(clear_btn)
        export_btn = QPushButton("导出CSV")
        export_btn.clicked.connect(self.export_csv)
        layout.addWidget(export_btn)
        root.addWidget(toolbar)

        body = QHBoxLayout()
        table_card = QFrame()
        table_card.setObjectName("Card")
        tl = QVBoxLayout(table_card)
        tl.setContentsMargins(12, 12, 12, 12)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["#", "时间", "方向", "长度", "类型", "摘要", "HEX"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.itemSelectionChanged.connect(self._show_selected_detail)
        tl.addWidget(self.table)
        body.addWidget(table_card, 3)

        detail_card = QFrame()
        detail_card.setObjectName("Card")
        dl = QVBoxLayout(detail_card)
        dl.setContentsMargins(12, 12, 12, 12)
        title = QLabel("包详情")
        title.setObjectName("SectionTitle")
        dl.addWidget(title)
        self.detail = QPlainTextEdit()
        self.detail.setObjectName("CodeEdit")
        self.detail.setReadOnly(True)
        dl.addWidget(self.detail, 1)
        body.addWidget(detail_card, 1)
        root.addLayout(body, 1)

    def _title(self, title: str, subtitle: str) -> QWidget:
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        t = QLabel(title)
        t.setObjectName("SectionTitle")
        s = QLabel(subtitle)
        s.setObjectName("TinyMuted")
        v.addWidget(t)
        v.addWidget(s)
        return box

    def feed_serial(self, direction: str, data: bytes) -> None:
        if self.pause_check.isChecked() or not data:
            return
        mode = self.mode_combo.currentText()
        if mode == "自动识别":
            self.add_packet(direction, data)
        elif mode in ("按换行", "JSON", "AT响应"):
            self._feed_line_mode(direction, data, force_mode=mode)
        elif mode == "固定长度":
            self._feed_fixed_mode(direction, data, self.fixed_len_spin.value())
        elif mode == "帧头帧尾":
            self._feed_frame_mode(direction, data)
        elif mode == "Modbus RTU":
            self.add_packet(direction, data, forced_type="Modbus RTU")

    def _feed_line_mode(self, direction: str, data: bytes, force_mode: str) -> None:
        buf = self.buffers[direction]
        buf.extend(data)
        while b"\n" in buf:
            idx = buf.index(b"\n") + 1
            packet = bytes(buf[:idx])
            del buf[:idx]
            self.add_packet(direction, packet, forced_type=force_mode)
        if len(buf) > 4096:
            self.add_packet(direction, bytes(buf), forced_type=force_mode)
            buf.clear()

    def _feed_fixed_mode(self, direction: str, data: bytes, length: int) -> None:
        buf = self.buffers[direction]
        buf.extend(data)
        while len(buf) >= length:
            packet = bytes(buf[:length])
            del buf[:length]
            self.add_packet(direction, packet, forced_type="Fixed")

    def _feed_frame_mode(self, direction: str, data: bytes) -> None:
        try:
            header = parse_hex_bytes(self.header_edit.text(), allow_empty=False)
            tail = parse_hex_bytes(self.tail_edit.text(), allow_empty=False)
        except ValueError:
            self.add_packet(direction, data, forced_type="Frame/Error")
            return
        buf = self.buffers[direction]
        buf.extend(data)
        while True:
            start = bytes(buf).find(header)
            if start < 0:
                if len(buf) > len(header):
                    del buf[:-len(header)]
                return
            if start > 0:
                del buf[:start]
            end = bytes(buf).find(tail, len(header))
            if end < 0:
                if len(buf) > 8192:
                    self.add_packet(direction, bytes(buf), forced_type="Frame/Overflow")
                    buf.clear()
                return
            end += len(tail)
            packet = bytes(buf[:end])
            del buf[:end]
            self.add_packet(direction, packet, forced_type="Frame")

    def add_packet(self, direction: str, data: bytes, forced_type: Optional[str] = None) -> None:
        self.packet_index += 1
        ptype, summary = self.analyze_packet(data, forced_type)
        row = self.table.rowCount()
        self.table.insertRow(row)
        values = [
            str(self.packet_index),
            now_str(),
            direction,
            str(len(data)),
            ptype,
            summary,
            bytes_to_hex(data, 96),
        ]
        for col, value in enumerate(values):
            item = QTableWidgetItem(value)
            if col == 0:
                item.setData(Qt.ItemDataRole.UserRole, data)
            self.table.setItem(row, col, item)
        while self.table.rowCount() > 1200:
            self.table.removeRow(0)
        self.table.scrollToBottom()

    def analyze_packet(self, data: bytes, forced_type: Optional[str] = None) -> Tuple[str, str]:
        text = decode_serial_text(data).strip()
        if forced_type == "JSON" or (text.startswith("{") and text.endswith("}")):
            try:
                obj = json.loads(text)
                return "JSON", json.dumps(obj, ensure_ascii=False)[:140]
            except Exception:
                return "JSON?", text[:140]
        if forced_type == "AT响应" or text.startswith("AT") or text.startswith("+") or text in {"OK", "ERROR"}:
            if "ERROR" in text:
                return "AT/Error", text[:140]
            return "AT", text[:140]
        if forced_type == "Modbus RTU" or (len(data) >= 5 and data[1] in range(1, 0x80)):
            if len(data) >= 4:
                got = int.from_bytes(data[-2:], "little")
                calc = crc16_lsb(data[:-2], init=0xFFFF)
                ok = got == calc
                return "Modbus RTU", f"addr=0x{data[0]:02X}, func=0x{data[1]:02X}, crc={'OK' if ok else f'ERR got=0x{got:04X} calc=0x{calc:04X}'}"
        if data.startswith(b"\x55\xAA") and len(data) >= 9:
            frame_type = data[2]
            seq = int.from_bytes(data[3:5], "big")
            length = int.from_bytes(data[5:7], "big")
            return "SimpleFrame", f"type=0x{frame_type:02X}, seq={seq}, payload_len={length}"
        if forced_type:
            return forced_type, bytes_to_ascii(data, 140) if is_probably_printable(data) else bytes_to_hex(data, 96)
        if is_probably_printable(data):
            return "ASCII", bytes_to_ascii(data, 140)
        return "Binary", bytes_to_hex(data, 96)

    def _show_selected_detail(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            return
        item = self.table.item(row, 0)
        data = item.data(Qt.ItemDataRole.UserRole) if item else b""
        if not isinstance(data, (bytes, bytearray)):
            data = b""
        lines = [
            f"编号: {self.table.item(row, 0).text()}",
            f"时间: {self.table.item(row, 1).text()}",
            f"方向: {self.table.item(row, 2).text()}",
            f"长度: {len(data)} bytes",
            f"类型: {self.table.item(row, 4).text()}",
            "",
            "HEX:",
            bytes_to_hex(bytes(data)),
            "",
            "ASCII:",
            decode_serial_text(bytes(data)),
        ]
        self.detail.setPlainText("\n".join(lines))

    def clear(self) -> None:
        self.buffers = {"RX": bytearray(), "TX": bytearray()}
        self.packet_index = 0
        self.table.setRowCount(0)
        self.detail.clear()

    def export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "导出包分析", "packet_analysis.csv", "CSV Files (*.csv)")
        if not path:
            return
        headers = [self.table.horizontalHeaderItem(i).text() for i in range(self.table.columnCount())]
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for row in range(self.table.rowCount()):
                writer.writerow([self.table.item(row, col).text() if self.table.item(row, col) else "" for col in range(self.table.columnCount())])
        QMessageBox.information(self, "导出完成", f"已导出 {self.table.rowCount()} 条数据包。")


# -----------------------------------------------------------------------------
# 功能页：AT 指令
# -----------------------------------------------------------------------------


class ATCommandPage(QWidget):
    sendCommand = pyqtSignal(str)

    DEFAULT_COMMANDS = [
        {"name": "测试通信", "cmd": "AT", "desc": "检查设备是否响应", "delay": 100, "ending": "\\r\\n"},
        {"name": "查询版本", "cmd": "AT+VER?", "desc": "查询固件版本", "delay": 100, "ending": "\\r\\n"},
        {"name": "查询温度", "cmd": "AT+TEMP?", "desc": "读取温度", "delay": 100, "ending": "\\r\\n"},
        {"name": "查询状态", "cmd": "AT+STATUS?", "desc": "读取状态", "delay": 100, "ending": "\\r\\n"},
        {"name": "设备重启", "cmd": "AT+RESET", "desc": "软重启设备", "delay": 500, "ending": "\\r\\n"},
        {"name": "恢复出厂", "cmd": "AT+FACTORY", "desc": "恢复默认参数", "delay": 1000, "ending": "\\r\\n"},
    ]

    def __init__(self) -> None:
        super().__init__()
        self.commands: List[Dict[str, object]] = []
        self.storage_path = app_data_path("at_commands.json")
        self._build_ui()
        self.load_commands()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        toolbar = QFrame()
        toolbar.setObjectName("Card")
        tb = QHBoxLayout(toolbar)
        tb.setContentsMargins(12, 10, 12, 10)
        tb.addWidget(self._title("AT 指令调试", "维护指令库，支持单条发送和批量序列发送"))
        tb.addStretch(1)
        tb.addWidget(QLabel("搜索"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("名称 / 指令 / 描述")
        self.search_edit.textChanged.connect(self.refresh_table)
        tb.addWidget(self.search_edit)
        send_btn = QPushButton("发送选中")
        send_btn.setObjectName("Primary")
        send_btn.clicked.connect(self.send_selected)
        tb.addWidget(send_btn)
        seq_btn = QPushButton("序列发送")
        seq_btn.clicked.connect(self.send_sequence)
        tb.addWidget(seq_btn)
        root.addWidget(toolbar)

        body = QHBoxLayout()
        table_card = QFrame()
        table_card.setObjectName("Card")
        tl = QVBoxLayout(table_card)
        tl.setContentsMargins(12, 12, 12, 12)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["名称", "指令", "描述", "延时ms", "结尾"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._fill_form)
        self.table.doubleClicked.connect(lambda *_: self.send_selected())
        tl.addWidget(self.table, 1)
        body.addWidget(table_card, 3)

        form_card = QFrame()
        form_card.setObjectName("Card")
        fl = QVBoxLayout(form_card)
        fl.setContentsMargins(14, 14, 14, 14)
        title = QLabel("指令编辑")
        title.setObjectName("SectionTitle")
        fl.addWidget(title)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("指令名称")
        self.cmd_edit = QLineEdit()
        self.cmd_edit.setPlaceholderText("例如 AT+VER?")
        self.desc_edit = QLineEdit()
        self.desc_edit.setPlaceholderText("描述")
        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(0, 60000)
        self.delay_spin.setValue(100)
        self.ending_combo = QComboBox()
        self.ending_combo.addItems(["无", "\\r", "\\n", "\\r\\n"])
        self.ending_combo.setCurrentText("\\r\\n")
        for label, widget in [
            ("名称", self.name_edit),
            ("指令", self.cmd_edit),
            ("描述", self.desc_edit),
            ("序列延时", self.delay_spin),
            ("结尾", self.ending_combo),
        ]:
            fl.addWidget(QLabel(label))
            fl.addWidget(widget)
        btn_row = QGridLayout()
        add_btn = QPushButton("新增/更新")
        add_btn.setObjectName("Primary")
        add_btn.clicked.connect(self.add_or_update)
        del_btn = QPushButton("删除选中")
        del_btn.setObjectName("Danger")
        del_btn.clicked.connect(self.delete_selected)
        save_btn = QPushButton("保存库")
        save_btn.clicked.connect(self.save_commands)
        reset_btn = QPushButton("恢复默认")
        reset_btn.clicked.connect(self.reset_default)
        btn_row.addWidget(add_btn, 0, 0)
        btn_row.addWidget(del_btn, 0, 1)
        btn_row.addWidget(save_btn, 1, 0)
        btn_row.addWidget(reset_btn, 1, 1)
        fl.addLayout(btn_row)
        fl.addStretch(1)
        body.addWidget(form_card, 1)
        root.addLayout(body, 1)

    def _title(self, title: str, subtitle: str) -> QWidget:
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        t = QLabel(title)
        t.setObjectName("SectionTitle")
        s = QLabel(subtitle)
        s.setObjectName("TinyMuted")
        v.addWidget(t)
        v.addWidget(s)
        return box

    def load_commands(self) -> None:
        if self.storage_path.exists():
            try:
                self.commands = json.loads(self.storage_path.read_text(encoding="utf-8"))
            except Exception:
                self.commands = list(self.DEFAULT_COMMANDS)
        else:
            self.commands = list(self.DEFAULT_COMMANDS)
        self.refresh_table()

    def save_commands(self) -> None:
        self.storage_path.write_text(json.dumps(self.commands, ensure_ascii=False, indent=2), encoding="utf-8")
        QMessageBox.information(self, "已保存", f"AT 指令库已保存到：\n{self.storage_path}")

    def reset_default(self) -> None:
        self.commands = list(self.DEFAULT_COMMANDS)
        self.refresh_table()

    def refresh_table(self) -> None:
        key = self.search_edit.text().strip().lower() if hasattr(self, "search_edit") else ""
        self.table.setRowCount(0)
        for idx, cmd in enumerate(self.commands):
            text = f"{cmd.get('name','')} {cmd.get('cmd','')} {cmd.get('desc','')}".lower()
            if key and key not in text:
                continue
            row = self.table.rowCount()
            self.table.insertRow(row)
            values = [cmd.get("name", ""), cmd.get("cmd", ""), cmd.get("desc", ""), str(cmd.get("delay", 0)), cmd.get("ending", "\\r\\n")]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, idx)
                self.table.setItem(row, col, item)

    def selected_command_index(self) -> Optional[int]:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if not item:
            return None
        idx = item.data(Qt.ItemDataRole.UserRole)
        return int(idx) if idx is not None else None

    def _fill_form(self) -> None:
        idx = self.selected_command_index()
        if idx is None or idx >= len(self.commands):
            return
        cmd = self.commands[idx]
        self.name_edit.setText(str(cmd.get("name", "")))
        self.cmd_edit.setText(str(cmd.get("cmd", "")))
        self.desc_edit.setText(str(cmd.get("desc", "")))
        self.delay_spin.setValue(int(cmd.get("delay", 0)))
        self.ending_combo.setCurrentText(str(cmd.get("ending", "\\r\\n")))

    def add_or_update(self) -> None:
        name = self.name_edit.text().strip()
        cmd_text = self.cmd_edit.text().strip()
        if not name or not cmd_text:
            QMessageBox.warning(self, "内容不完整", "名称和指令不能为空。")
            return
        data = {
            "name": name,
            "cmd": cmd_text,
            "desc": self.desc_edit.text().strip(),
            "delay": self.delay_spin.value(),
            "ending": self.ending_combo.currentText(),
        }
        idx = self.selected_command_index()
        if idx is not None and idx < len(self.commands):
            self.commands[idx] = data
        else:
            self.commands.append(data)
        self.refresh_table()

    def delete_selected(self) -> None:
        idx = self.selected_command_index()
        if idx is None:
            return
        del self.commands[idx]
        self.refresh_table()

    def build_payload_from_command(self, cmd: Dict[str, object]) -> str:
        ending_map = {"无": "", "\\r": "\r", "\\n": "\n", "\\r\\n": "\r\n"}
        return decode_escapes(str(cmd.get("cmd", ""))) + ending_map.get(str(cmd.get("ending", "\\r\\n")), "\r\n")

    def send_selected(self) -> None:
        idx = self.selected_command_index()
        if idx is None:
            QMessageBox.information(self, "请选择指令", "请先在表格中选择一条 AT 指令。")
            return
        self.sendCommand.emit(self.build_payload_from_command(self.commands[idx]))

    def send_sequence(self) -> None:
        visible_indices: List[int] = []
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item:
                visible_indices.append(int(item.data(Qt.ItemDataRole.UserRole)))
        if not visible_indices:
            return
        elapsed = 0
        for idx in visible_indices:
            cmd = self.commands[idx]
            QTimer.singleShot(elapsed, lambda c=cmd: self.sendCommand.emit(self.build_payload_from_command(c)))
            elapsed += int(cmd.get("delay", 100))


# -----------------------------------------------------------------------------
# 功能页：固件升级
# -----------------------------------------------------------------------------


class FirmwareUpgradePage(QWidget):
    sendChunk = pyqtSignal(bytes)

    def __init__(self) -> None:
        super().__init__()
        self.fw_data = b""
        self.offset = 0
        self.seq = 0
        self.running = False
        self.paused = False
        self.started_at = 0.0
        self.can_send_callback: Optional[Callable[[], bool]] = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._send_next_chunk)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        toolbar = QFrame()
        toolbar.setObjectName("Card")
        tb = QHBoxLayout(toolbar)
        tb.setContentsMargins(12, 10, 12, 10)
        tb.addWidget(self._title("固件升级", "通用串口 Bootloader 分包发送流程，可按项目协议继续扩展 ACK/重传"))
        tb.addStretch(1)
        self.status_label = QLabel("未加载固件")
        self.status_label.setObjectName("Pill")
        tb.addWidget(self.status_label)
        root.addWidget(toolbar)

        body = QHBoxLayout()
        cfg_card = QFrame()
        cfg_card.setObjectName("Card")
        cfg = QVBoxLayout(cfg_card)
        cfg.setContentsMargins(14, 14, 14, 14)
        title = QLabel("升级配置")
        title.setObjectName("SectionTitle")
        cfg.addWidget(title)
        cfg.addWidget(QLabel("固件文件"))
        file_row = QHBoxLayout()
        self.file_edit = QLineEdit()
        self.file_edit.setPlaceholderText("选择 .bin / .hex / 任意二进制文件")
        file_row.addWidget(self.file_edit, 1)
        browse_btn = QPushButton("浏览")
        browse_btn.clicked.connect(self.browse_file)
        file_row.addWidget(browse_btn)
        cfg.addLayout(file_row)
        demo_btn = QPushButton("生成测试固件")
        demo_btn.clicked.connect(self.generate_demo_firmware)
        cfg.addWidget(demo_btn)

        cfg.addWidget(QLabel("协议"))
        self.protocol_combo = QComboBox()
        self.protocol_combo.addItems(["简单分包协议", "原始二进制"])
        cfg.addWidget(self.protocol_combo)
        cfg.addWidget(QLabel("分包大小"))
        self.chunk_spin = QSpinBox()
        self.chunk_spin.setRange(16, 4096)
        self.chunk_spin.setValue(256)
        cfg.addWidget(self.chunk_spin)
        cfg.addWidget(QLabel("发送间隔 ms"))
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(1, 5000)
        self.interval_spin.setValue(20)
        cfg.addWidget(self.interval_spin)
        self.erase_check = QCheckBox("开始前发送擦除/准备帧")
        self.erase_check.setChecked(True)
        cfg.addWidget(self.erase_check)
        self.verify_check = QCheckBox("结束时发送 CRC32 校验帧")
        self.verify_check.setChecked(True)
        cfg.addWidget(self.verify_check)

        self.info_label = QLabel("大小: --\nCRC32: --")
        self.info_label.setObjectName("Muted")
        cfg.addWidget(self.info_label)
        cfg.addStretch(1)
        body.addWidget(cfg_card, 1)

        run_card = QFrame()
        run_card.setObjectName("Card")
        run = QVBoxLayout(run_card)
        run.setContentsMargins(14, 14, 14, 14)
        run_title = QLabel("升级进度")
        run_title.setObjectName("SectionTitle")
        run.addWidget(run_title)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        run.addWidget(self.progress)
        btn_row = QHBoxLayout()
        self.start_btn = QPushButton("开始升级")
        self.start_btn.setObjectName("Primary")
        self.start_btn.clicked.connect(self.start_upgrade)
        self.pause_btn = QPushButton("暂停")
        self.pause_btn.clicked.connect(self.toggle_pause)
        self.stop_btn = QPushButton("停止")
        self.stop_btn.setObjectName("Danger")
        self.stop_btn.clicked.connect(self.stop_upgrade)
        btn_row.addWidget(self.start_btn)
        btn_row.addWidget(self.pause_btn)
        btn_row.addWidget(self.stop_btn)
        btn_row.addStretch(1)
        run.addLayout(btn_row)
        self.speed_label = QLabel("速度: --    已发送: 0 / 0")
        self.speed_label.setObjectName("Muted")
        run.addWidget(self.speed_label)
        self.log_edit = QPlainTextEdit()
        self.log_edit.setObjectName("CodeEdit")
        self.log_edit.setReadOnly(True)
        run.addWidget(self.log_edit, 1)
        body.addWidget(run_card, 2)
        root.addLayout(body, 1)

    def _title(self, title: str, subtitle: str) -> QWidget:
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        t = QLabel(title)
        t.setObjectName("SectionTitle")
        s = QLabel(subtitle)
        s.setObjectName("TinyMuted")
        v.addWidget(t)
        v.addWidget(s)
        return box

    def browse_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "选择固件文件", "", "Firmware (*.bin *.hex *.fw);;All Files (*)")
        if path:
            self.file_edit.setText(path)
            self.load_file(path)

    def load_file(self, path: str) -> bool:
        try:
            self.fw_data = Path(path).read_bytes()
        except Exception as exc:
            QMessageBox.warning(self, "读取失败", str(exc))
            return False
        crc = binascii.crc32(self.fw_data) & 0xFFFFFFFF
        self.info_label.setText(f"大小: {readable_size(len(self.fw_data))}\nCRC32: 0x{crc:08X}")
        self.status_label.setText("固件已加载")
        self._log(f"已加载固件: {path}")
        return True

    def generate_demo_firmware(self) -> None:
        self.fw_data = bytes((i * 7 + 3) & 0xFF for i in range(64 * 1024))
        self.file_edit.setText("DEMO_FIRMWARE_64KB.bin")
        crc = binascii.crc32(self.fw_data) & 0xFFFFFFFF
        self.info_label.setText(f"大小: {readable_size(len(self.fw_data))}\nCRC32: 0x{crc:08X}")
        self.status_label.setText("测试固件已生成")
        self._log("已生成 64KB 测试固件。")

    def start_upgrade(self) -> None:
        if self.can_send_callback and not self.can_send_callback():
            QMessageBox.warning(self, "串口未连接", "请先连接当前会话的串口，再开始固件升级。")
            return
        if not self.fw_data:
            path = self.file_edit.text().strip()
            if not path or not self.load_file(path):
                QMessageBox.warning(self, "未加载固件", "请先选择固件文件，或点击“生成测试固件”。")
                return
        self.offset = 0
        self.seq = 0
        self.running = True
        self.paused = False
        self.started_at = time.time()
        self.progress.setValue(0)
        self.pause_btn.setText("暂停")
        self.status_label.setText("升级中")
        self._log("开始升级...")
        if self.erase_check.isChecked():
            self.sendChunk.emit(self._wrap_control(0x10, len(self.fw_data).to_bytes(4, "big")))
            self._log("发送准备/擦除帧。")
        self.timer.start(self.interval_spin.value())

    def toggle_pause(self) -> None:
        if not self.running:
            return
        self.paused = not self.paused
        self.pause_btn.setText("继续" if self.paused else "暂停")
        self.status_label.setText("已暂停" if self.paused else "升级中")
        self._log("暂停升级。" if self.paused else "继续升级。")

    def stop_upgrade(self) -> None:
        if not self.running:
            return
        self.running = False
        self.paused = False
        self.timer.stop()
        self.status_label.setText("已停止")
        self.sendChunk.emit(self._wrap_control(0x12, b"ABORT"))
        self._log("升级已停止。")

    def _send_next_chunk(self) -> None:
        if not self.running or self.paused:
            return
        if self.offset >= len(self.fw_data):
            self._finish_upgrade()
            return
        chunk_size = self.chunk_spin.value()
        payload = self.fw_data[self.offset : self.offset + chunk_size]
        packet = payload if self.protocol_combo.currentText() == "原始二进制" else make_simple_frame(0x01, self.seq, payload)
        self.sendChunk.emit(packet)
        self.offset += len(payload)
        self.seq = (self.seq + 1) & 0xFFFF
        pct = int(self.offset * 100 / max(1, len(self.fw_data)))
        self.progress.setValue(pct)
        elapsed = max(0.001, time.time() - self.started_at)
        speed = self.offset / elapsed
        self.speed_label.setText(f"速度: {readable_size(int(speed))}/s    已发送: {readable_size(self.offset)} / {readable_size(len(self.fw_data))}")
        if self.seq % 20 == 0 or self.offset >= len(self.fw_data):
            self._log(f"已发送 seq={self.seq}, offset={self.offset}/{len(self.fw_data)}")

    def _finish_upgrade(self) -> None:
        self.running = False
        self.timer.stop()
        if self.verify_check.isChecked():
            crc = binascii.crc32(self.fw_data) & 0xFFFFFFFF
            self.sendChunk.emit(self._wrap_control(0x11, crc.to_bytes(4, "big")))
            self._log(f"发送 CRC32 校验帧: 0x{crc:08X}")
        self.progress.setValue(100)
        self.status_label.setText("升级完成")
        self._log("升级完成。")

    def _wrap_control(self, frame_type: int, payload: bytes) -> bytes:
        if self.protocol_combo.currentText() == "原始二进制":
            return payload
        return make_simple_frame(frame_type, 0, payload)

    def _log(self, text: str) -> None:
        self.log_edit.appendPlainText(f"[{now_str()}] {text}")
        self.log_edit.moveCursor(QTextCursor.MoveOperation.End)


# -----------------------------------------------------------------------------
# 功能页：多会话
# -----------------------------------------------------------------------------


class MultiSessionPage(QWidget):
    createRequested = pyqtSignal()
    activateRequested = pyqtSignal(str)
    connectRequested = pyqtSignal(str)
    disconnectRequested = pyqtSignal(str)
    duplicateRequested = pyqtSignal(str)
    deleteRequested = pyqtSignal(str)
    exportRequested = pyqtSignal()
    importRequested = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        toolbar = QFrame()
        toolbar.setObjectName("Card")
        tb = QHBoxLayout(toolbar)
        tb.setContentsMargins(12, 10, 12, 10)
        tb.addWidget(self._title("多会话", "可管理多个串口会话，支持切换、连接、断开、配置导入导出"))
        tb.addStretch(1)
        buttons = [
            ("新建当前配置", lambda: self.createRequested.emit(), "Primary"),
            ("激活", self._emit_activate, ""),
            ("连接", self._emit_connect, ""),
            ("断开", self._emit_disconnect, ""),
            ("复制", self._emit_duplicate, ""),
            ("删除", self._emit_delete, "Danger"),
            ("导出配置", lambda: self.exportRequested.emit(), ""),
            ("导入配置", lambda: self.importRequested.emit(), ""),
        ]
        for text, slot, obj in buttons:
            btn = QPushButton(text)
            if obj:
                btn.setObjectName(obj)
            btn.clicked.connect(slot)
            tb.addWidget(btn)
        root.addWidget(toolbar)

        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 12, 12, 12)
        self.table = QTableWidget(0, 11)
        self.table.setHorizontalHeaderLabels(["名称", "端口", "波特率", "格式", "状态", "时长", "TX", "RX", "TX包", "RX包", "备注"])
        for col in range(self.table.columnCount()):
            self.table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(10, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.doubleClicked.connect(lambda *_: self._emit_activate())
        layout.addWidget(self.table, 1)
        hint = QLabel("提示：真实多串口连接取决于系统端口是否被其他程序占用；DEMO 端口可用于无硬件测试。")
        hint.setObjectName("TinyMuted")
        layout.addWidget(hint)
        root.addWidget(card, 1)

    def _title(self, title: str, subtitle: str) -> QWidget:
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        t = QLabel(title)
        t.setObjectName("SectionTitle")
        s = QLabel(subtitle)
        s.setObjectName("TinyMuted")
        v.addWidget(t)
        v.addWidget(s)
        return box

    def selected_sid(self) -> Optional[str]:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if not item:
            return None
        sid = item.data(Qt.ItemDataRole.UserRole)
        return str(sid) if sid else None

    def _emit_activate(self) -> None:
        sid = self.selected_sid()
        if sid:
            self.activateRequested.emit(sid)

    def _emit_connect(self) -> None:
        sid = self.selected_sid()
        if sid:
            self.connectRequested.emit(sid)

    def _emit_disconnect(self) -> None:
        sid = self.selected_sid()
        if sid:
            self.disconnectRequested.emit(sid)

    def _emit_duplicate(self) -> None:
        sid = self.selected_sid()
        if sid:
            self.duplicateRequested.emit(sid)

    def _emit_delete(self) -> None:
        sid = self.selected_sid()
        if sid:
            self.deleteRequested.emit(sid)

    def refresh_sessions(self, sessions: Dict[str, SerialSession], active_id: str) -> None:
        selected = self.selected_sid()
        self.table.setRowCount(0)
        for session in sessions.values():
            row = self.table.rowCount()
            self.table.insertRow(row)
            fmt = f"{session.data_bits}{session.parity[0] if session.parity else 'N'}{session.stop_bits}"
            status = "已连接" if session.connected else "未连接"
            values = [
                ("● " if session.id == active_id else "") + session.name,
                session.port_name,
                str(session.baud),
                fmt,
                status,
                session.elapsed_text,
                readable_size(session.tx_bytes),
                readable_size(session.rx_bytes),
                str(session.tx_packets),
                str(session.rx_packets),
                session.note,
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, session.id)
                self.table.setItem(row, col, item)
            if session.id == selected:
                self.table.selectRow(row)


# -----------------------------------------------------------------------------
# 主窗口
# -----------------------------------------------------------------------------


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Embedded Serial Tool")
        # 默认窗口尺寸（调整为用户提供的截图大小）
        self._apply_initial_window_size()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self.sessions: Dict[str, SerialSession] = {}
        self.active_session_id = ""
        self.updating_controls = False
        self.log_paused = False
        self.auto_send_timer = QTimer(self)
        self.auto_send_timer.timeout.connect(self.send_auto_payload_once)
        self.demo_timer = QTimer(self)
        self.demo_timer.setInterval(1100)
        self.demo_timer.timeout.connect(self.simulate_demo_rx)
        self.stats_timer = QTimer(self)
        self.stats_timer.setInterval(1000)
        self.stats_timer.timeout.connect(self.update_stats_tick)

        self._build_ui()
        self.refresh_ports()
        first_port = self.port_combo.currentText() or "DEMO-COM6"
        self.create_session("主会话", first_port, activate=True)
        self.demo_timer.start()
        self.stats_timer.start()

    # ---------------- UI 构建 ----------------

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("WindowRoot")
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(0)

        shell = QFrame()
        shell.setObjectName("Shell")
        shadow = QGraphicsDropShadowEffect(shell)
        shadow.setBlurRadius(36)
        shadow.setOffset(0, 12)
        shadow.setColor(QColor(0, 0, 0, 140))
        shell.setGraphicsEffect(shadow)
        shell_layout = QVBoxLayout(shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)

        self.title_bar = TitleBar(self)
        shell_layout.addWidget(self.title_bar)

        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(14, 8, 14, 10)
        body_layout.setSpacing(10)
        body_layout.addWidget(self._build_top_bar())

        main_row = QHBoxLayout()
        main_row.setSpacing(10)
        main_row.addWidget(self._build_sidebar())
        main_row.addWidget(self._build_center(), 1)
        body_layout.addLayout(main_row, 1)
        body_layout.addWidget(self._build_status_bar())

        shell_layout.addWidget(body, 1)
        root_layout.addWidget(shell, 1)
        self.setCentralWidget(root)

    def _build_top_bar(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("TopBar")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(10)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        title = QLabel("嵌入式串口工具")
        title.setObjectName("Title")
        sub = QLabel("串口调试 · 数据曲线 · 包分析 · AT 指令 · 固件升级 · 多会话")
        sub.setObjectName("TinyMuted")
        title_box.addWidget(title)
        title_box.addWidget(sub)
        layout.addLayout(title_box)
        layout.addStretch(1)

        self.port_combo = QComboBox()
        self.port_combo.setEditable(True)
        self.port_combo.setMinimumWidth(130)
        self.baud_combo = QComboBox()
        self.baud_combo.setEditable(True)
        self.baud_combo.setMinimumWidth(120)
        self.baud_combo.addItems(["9600", "19200", "38400", "57600", "115200", "230400", "250000", "460800", "500000", "921600", "1000000", "1500000", "2000000", "3000000", "4000000"])
        self.baud_combo.setCurrentText("115200")
        if self.baud_combo.lineEdit():
            self.baud_combo.lineEdit().setValidator(QIntValidator(1, 10000000, self.baud_combo))
        self.data_bits_combo = QComboBox()
        self.data_bits_combo.addItems(["5", "6", "7", "8"])
        self.data_bits_combo.setCurrentText("8")
        self.stop_bits_combo = QComboBox()
        self.stop_bits_combo.addItems(["1", "1.5", "2"])
        self.parity_combo = QComboBox()
        self.parity_combo.addItems(["None", "Even", "Odd", "Mark", "Space"])

        for label, widget in [
            ("端口", self.port_combo),
            ("波特率", self.baud_combo),
            ("数据位", self.data_bits_combo),
            ("停止位", self.stop_bits_combo),
            ("校验位", self.parity_combo),
        ]:
            layout.addWidget(QLabel(label))
            layout.addWidget(widget)

        self.connection_dot = StatusDot(T.red)
        layout.addWidget(self.connection_dot)
        self.connect_btn = QPushButton("连接")
        self.connect_btn.setObjectName("Primary")
        self.connect_btn.clicked.connect(self.connect_active_session)
        layout.addWidget(self.connect_btn)
        self.disconnect_btn = QPushButton("断开")
        self.disconnect_btn.clicked.connect(self.disconnect_active_session)
        layout.addWidget(self.disconnect_btn)
        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self.refresh_ports)
        layout.addWidget(refresh_btn)

        for combo in [self.port_combo, self.baud_combo, self.data_bits_combo, self.stop_bits_combo, self.parity_combo]:
            combo.currentTextChanged.connect(self.apply_top_config_to_active)
        if self.baud_combo.lineEdit():
            self.baud_combo.lineEdit().editingFinished.connect(self.apply_top_config_to_active)
        return frame

    def _build_sidebar(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("Card")
        frame.setMinimumWidth(210)
        frame.setMaximumWidth(270)
        frame.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        head = QHBoxLayout()
        label = QLabel("设备列表")
        label.setObjectName("SectionTitle")
        head.addWidget(label)
        head.addStretch(1)
        layout.addLayout(head)
        self.device_list = QListWidget()
        self.device_list.itemClicked.connect(self._device_clicked)
        layout.addWidget(self.device_list, 2)

        recent = QLabel("最近连接")
        recent.setObjectName("SectionTitle")
        layout.addWidget(recent)
        self.recent_list = QListWidget()
        self.recent_list.addItems(["COM6    115200    刚刚", "COM3    921600    1小时前", "DEMO-COM6    115200    测试"])
        layout.addWidget(self.recent_list, 1)

        project = QLabel("项目配置")
        project.setObjectName("SectionTitle")
        layout.addWidget(project)
        self.project_list = QListWidget()
        self.project_list.addItems(["SmartDevice · 默认配置", "Bootloader · 升级配置", "SensorHub · 高速日志"])
        layout.addWidget(self.project_list, 1)

        new_session_btn = QPushButton("+ 新建会话")
        new_session_btn.setObjectName("SideButton")
        new_session_btn.clicked.connect(lambda: self.create_session_from_current(activate=True))
        layout.addWidget(new_session_btn)
        return frame

    def _build_center(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        tab_card = QFrame()
        tab_card.setObjectName("Card")
        tab_layout = QHBoxLayout(tab_card)
        tab_layout.setContentsMargins(10, 0, 10, 0)
        tab_layout.setSpacing(0)
        self.tab_buttons: List[QPushButton] = []
        tabs = ["串口调试", "数据曲线", "数据包分析", "AT指令调试", "固件升级", "多会话"]
        for idx, text in enumerate(tabs):
            btn = QPushButton(text)
            btn.setObjectName("TabButton")
            btn.setProperty("active", "true" if idx == 0 else "false")
            btn.clicked.connect(lambda checked=False, i=idx: self.set_tab(i))
            self.tab_buttons.append(btn)
            tab_layout.addWidget(btn)
        tab_layout.addStretch(1)
        layout.addWidget(tab_card)

        self.stack = QStackedWidget()
        self.serial_page = self._build_serial_debug_page()
        self.curve_page = DataCurvePage()
        self.packet_page = PacketAnalysisPage()
        self.at_page = ATCommandPage()
        self.firmware_page = FirmwareUpgradePage()
        self.multi_page = MultiSessionPage()
        self.stack.addWidget(self.serial_page)
        self.stack.addWidget(self.curve_page)
        self.stack.addWidget(self.packet_page)
        self.stack.addWidget(self.at_page)
        self.stack.addWidget(self.firmware_page)
        self.stack.addWidget(self.multi_page)
        layout.addWidget(self.stack, 1)

        self.at_page.sendCommand.connect(lambda text: self.send_bytes(text.encode("utf-8", errors="replace"), source="AT"))
        self.firmware_page.sendChunk.connect(lambda data: self.send_bytes(data, source="Firmware", show_warning=False))
        self.firmware_page.can_send_callback = self.has_active_connection
        self.multi_page.createRequested.connect(lambda: self.create_session_from_current(activate=True))
        self.multi_page.activateRequested.connect(self.set_active_session)
        self.multi_page.connectRequested.connect(self.connect_session_by_id)
        self.multi_page.disconnectRequested.connect(self.disconnect_session_by_id)
        self.multi_page.duplicateRequested.connect(self.duplicate_session)
        self.multi_page.deleteRequested.connect(self.delete_session)
        self.multi_page.exportRequested.connect(self.export_sessions)
        self.multi_page.importRequested.connect(self.import_sessions)

        layout.addWidget(self._build_dashboard())
        return widget

    def _build_serial_debug_page(self) -> QWidget:
        page = QWidget()
        root = QHBoxLayout(page)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        left = QFrame()
        left.setObjectName("Card")
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(12, 12, 12, 12)
        left_layout.setSpacing(8)

        controls = QHBoxLayout()
        clear_btn = QPushButton("清空")
        clear_btn.clicked.connect(self.clear_active_log)
        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self.save_active_log)
        self.pause_log_check = QCheckBox("暂停")
        self.pause_log_check.stateChanged.connect(lambda *_: setattr(self, "log_paused", self.pause_log_check.isChecked()))
        self.timestamp_check = QCheckBox("时间戳")
        self.timestamp_check.setChecked(True)
        self.timestamp_check.stateChanged.connect(self.refresh_log_view)
        self.wrap_check = QCheckBox("自动换行")
        self.wrap_check.setChecked(True)
        self.wrap_check.stateChanged.connect(self._apply_wrap)
        self.hex_display_check = QCheckBox("HEX显示")
        self.hex_display_check.stateChanged.connect(self.refresh_log_view)
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["全部", "TX", "RX", "ERR"])
        self.filter_combo.currentTextChanged.connect(self.refresh_log_view)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索日志")
        self.search_edit.textChanged.connect(self.refresh_log_view)
        for w in [clear_btn, save_btn, self.pause_log_check, self.timestamp_check, self.wrap_check, self.hex_display_check, QLabel("过滤"), self.filter_combo, self.search_edit]:
            controls.addWidget(w)
        left_layout.addLayout(controls)

        self.log_view = QTextEdit()
        self.log_view.setObjectName("LogView")
        self.log_view.setReadOnly(True)
        self.log_view.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        left_layout.addWidget(self.log_view, 1)

        send_card = QFrame()
        send_card.setObjectName("CardSoft")
        send_layout = QVBoxLayout(send_card)
        send_layout.setContentsMargins(10, 10, 10, 10)
        send_tabs = QHBoxLayout()
        send_tabs.addWidget(QLabel("发送"))
        send_tabs.addStretch(1)
        self.send_mode_combo = QComboBox()
        self.send_mode_combo.addItems(["ASCII", "HEX"])
        self.line_ending_combo = QComboBox()
        self.line_ending_combo.addItems(["无", "\\r", "\\n", "\\r\\n"])
        self.line_ending_combo.setCurrentText("\\r\\n")
        send_tabs.addWidget(QLabel("模式"))
        send_tabs.addWidget(self.send_mode_combo)
        send_tabs.addWidget(QLabel("结尾"))
        send_tabs.addWidget(self.line_ending_combo)
        send_layout.addLayout(send_tabs)
        row = QHBoxLayout()
        self.send_edit = QPlainTextEdit()
        self.send_edit.setObjectName("CodeEdit")
        self.send_edit.setPlaceholderText("输入要发送的数据，例如 AT+RESET 或 01 03 00 00 00 0A")
        self.send_edit.setFixedHeight(78)
        row.addWidget(self.send_edit, 1)
        send_btn = QPushButton("发送\nCtrl+Enter")
        send_btn.setObjectName("Primary")
        send_btn.setFixedWidth(110)
        send_btn.clicked.connect(self.send_from_editor)
        row.addWidget(send_btn)
        send_layout.addLayout(row)
        left_layout.addWidget(send_card)
        root.addWidget(left, 1)

        root.addWidget(self._build_right_tools())
        return page

    def _build_right_tools(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("Card")
        panel.setMinimumWidth(280)
        panel.setMaximumWidth(360)
        panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        title = QLabel("快捷工具")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)
        grid = QGridLayout()
        quicks = [
            ("自定义发送", self.custom_send_dialog),
            ("周期发送", self.enable_auto_send_quick),
            ("脚本命令", self.run_script_dialog),
            ("快捷指令", lambda: self.set_tab(3)),
            ("CRC计算", self.calculate_crc_from_panel),
            ("协议解析", lambda: self.set_tab(2)),
        ]
        for i, (text, slot) in enumerate(quicks):
            btn = QPushButton(text)
            btn.clicked.connect(slot)
            grid.addWidget(btn, i // 2, i % 2)
        layout.addLayout(grid)

        auto_card = QFrame()
        auto_card.setObjectName("CardSoft")
        auto = QVBoxLayout(auto_card)
        auto.setContentsMargins(10, 10, 10, 10)
        self.auto_check = QCheckBox("启用自动发送")
        self.auto_check.stateChanged.connect(self.toggle_auto_send)
        auto.addWidget(self.auto_check)
        self.auto_edit = QPlainTextEdit("AT+KEEPALIVE\\r\\n")
        self.auto_edit.setObjectName("CodeEdit")
        self.auto_edit.setFixedHeight(70)
        auto.addWidget(self.auto_edit)
        auto_row = QHBoxLayout()
        auto_row.addWidget(QLabel("周期"))
        self.auto_interval_spin = QSpinBox()
        self.auto_interval_spin.setRange(10, 3600000)
        self.auto_interval_spin.setValue(1000)
        auto_row.addWidget(self.auto_interval_spin)
        auto_row.addWidget(QLabel("ms"))
        self.auto_mode_combo = QComboBox()
        self.auto_mode_combo.addItems(["ASCII", "HEX"])
        auto_row.addWidget(self.auto_mode_combo)
        auto.addLayout(auto_row)
        auto_buttons = QHBoxLayout()
        stop_btn = QPushButton("停止")
        stop_btn.setObjectName("Danger")
        stop_btn.clicked.connect(lambda: self.auto_check.setChecked(False))
        once_btn = QPushButton("立即发送")
        once_btn.setObjectName("Primary")
        once_btn.clicked.connect(self.send_auto_payload_once)
        auto_buttons.addWidget(stop_btn)
        auto_buttons.addWidget(once_btn)
        auto.addLayout(auto_buttons)
        layout.addWidget(auto_card)

        crc_card = QFrame()
        crc_card.setObjectName("CardSoft")
        crc = QVBoxLayout(crc_card)
        crc.setContentsMargins(10, 10, 10, 10)
        crc_title = QLabel("校验计算")
        crc_title.setObjectName("SectionTitle")
        crc.addWidget(crc_title)
        self.crc_algo_combo = QComboBox()
        self.crc_algo_combo.addItems(["CRC-16/IBM", "CRC-16/MODBUS", "CRC-8", "CRC-32", "SUM16"])
        crc.addWidget(self.crc_algo_combo)
        self.crc_input = QLineEdit("01 03 00 00 00 0A")
        crc.addWidget(self.crc_input)
        self.crc_result = QLabel("结果: --")
        self.crc_result.setObjectName("Pill")
        crc.addWidget(self.crc_result)
        crc_btn_row = QHBoxLayout()
        calc_btn = QPushButton("计算")
        calc_btn.clicked.connect(self.calculate_crc_from_panel)
        copy_btn = QPushButton("复制")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.crc_result.text().replace("结果: ", "")))
        crc_btn_row.addWidget(calc_btn)
        crc_btn_row.addWidget(copy_btn)
        crc.addLayout(crc_btn_row)
        layout.addWidget(crc_card)

        modem_card = QFrame()
        modem_card.setObjectName("CardSoft")
        ml = QVBoxLayout(modem_card)
        ml.setContentsMargins(10, 10, 10, 10)
        modem_title = QLabel("线路控制")
        modem_title.setObjectName("SectionTitle")
        ml.addWidget(modem_title)
        line = QHBoxLayout()
        self.dtr_check = QCheckBox("DTR")
        self.rts_check = QCheckBox("RTS")
        self.dtr_check.stateChanged.connect(self.apply_dtr_rts)
        self.rts_check.stateChanged.connect(self.apply_dtr_rts)
        line.addWidget(self.dtr_check)
        line.addWidget(self.rts_check)
        ml.addLayout(line)
        self.pin_labels: Dict[str, QLabel] = {}
        pin_grid = QGridLayout()
        for i, name in enumerate(["CTS", "DSR", "RI", "DCD"]):
            dot = QLabel("●")
            dot.setStyleSheet(f"color: {T.muted_2}; font-size: 16px;")
            self.pin_labels[name] = dot
            pin_grid.addWidget(QLabel(name), i // 2, (i % 2) * 2)
            pin_grid.addWidget(dot, i // 2, (i % 2) * 2 + 1)
        ml.addLayout(pin_grid)
        layout.addWidget(modem_card)
        layout.addStretch(1)
        return panel

    def _build_dashboard(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("Card")
        frame.setFixedHeight(132)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)

        conn = self._metric_card("连接状态")
        self.conn_status = QLabel("未连接")
        self.conn_status.setObjectName("MetricValueRed")
        self.conn_detail = QLabel("--")
        self.conn_detail.setObjectName("Muted")
        self.elapsed_label = QLabel("连接时长: 00:00:00")
        self.elapsed_label.setObjectName("TinyMuted")
        conn.layout().addWidget(self.conn_status)
        conn.layout().addWidget(self.conn_detail)
        conn.layout().addWidget(self.elapsed_label)
        layout.addWidget(conn)

        stat = self._metric_card("收发统计")
        self.tx_label = QLabel("TX 0 B / 0包")
        self.tx_label.setObjectName("MetricValueBlue")
        self.rx_label = QLabel("RX 0 B / 0包")
        self.rx_label.setObjectName("MetricValueGreen")
        stat.layout().addWidget(self.tx_label)
        stat.layout().addWidget(self.rx_label)
        layout.addWidget(stat)

        err = self._metric_card("错误统计")
        self.err_label = QLabel("错误包 0")
        self.err_label.setObjectName("MetricValueRed")
        self.crc_err_label = QLabel("校验错误 0")
        self.crc_err_label.setObjectName("MetricValueOrange")
        err.layout().addWidget(self.err_label)
        err.layout().addWidget(self.crc_err_label)
        layout.addWidget(err)

        buf = self._metric_card("缓存状态")
        self.rx_buf_label = QLabel("接收缓存 0 B")
        self.rx_buf_label.setObjectName("Muted")
        self.tx_buf_label = QLabel("发送缓存 0 B")
        self.tx_buf_label.setObjectName("Muted")
        buf.layout().addWidget(self.rx_buf_label)
        buf.layout().addWidget(self.tx_buf_label)
        layout.addWidget(buf)

        chart = self._metric_card("数据速率")
        self.rate_label = QLabel("TX: 0 B/s    RX: 0 B/s")
        self.rate_label.setObjectName("TinyMuted")
        self.rate_chart = RateChartWidget(70)
        chart.layout().addWidget(self.rate_label)
        chart.layout().addWidget(self.rate_chart, 1)
        layout.addWidget(chart, 2)
        return frame

    def _metric_card(self, title: str) -> QFrame:
        card = QFrame()
        card.setObjectName("CardSoft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)
        label = QLabel(title)
        label.setObjectName("TinyMuted")
        layout.addWidget(label)
        return card

    def _build_status_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("Card")
        bar.setFixedHeight(34)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(10, 4, 6, 4)
        self.ready_label = QLabel("就绪")
        self.ready_label.setObjectName("Muted")
        layout.addWidget(self.ready_label)
        layout.addStretch(1)
        self.status_time = QLabel("系统时间: --")
        self.status_time.setObjectName("TinyMuted")
        layout.addWidget(self.status_time)
        layout.addWidget(QSizeGrip(self))
        return bar

    # ---------------- 窗口控制 ----------------

    def toggle_max_restore(self) -> None:
        if self.isMaximized():
            self.showNormal()
            self.title_bar.btn_max.setText("□")
        else:
            self.showMaximized()
            self.title_bar.btn_max.setText("❐")

    # ---------------- 会话管理 ----------------

    def create_session(self, name: str, port_name: str, activate: bool = False, baud: Optional[int] = None) -> str:
        sid = uuid.uuid4().hex[:10]
        session = SerialSession(
            id=sid,
            name=name,
            port_name=port_name or "DEMO-COM6",
            baud=baud or safe_int(self.baud_combo.currentText(), 115200),
            data_bits=safe_int(self.data_bits_combo.currentText(), 8),
            stop_bits=self.stop_bits_combo.currentText(),
            parity=self.parity_combo.currentText(),
        )
        self.sessions[sid] = session
        if activate or not self.active_session_id:
            self.set_active_session(sid)
        self.refresh_multi_page()
        return sid

    def create_session_from_current(self, activate: bool = True) -> None:
        base = f"会话{len(self.sessions) + 1}"
        name, ok = QInputDialog.getText(self, "新建会话", "会话名称：", text=base)
        if not ok:
            return
        self.create_session(name.strip() or base, self.port_combo.currentText().strip() or "DEMO-COM6", activate=activate)

    def duplicate_session(self, sid: str) -> None:
        src = self.sessions.get(sid)
        if not src:
            return
        new_id = self.create_session(src.name + " Copy", src.port_name, activate=False, baud=src.baud)
        dst = self.sessions[new_id]
        dst.data_bits = src.data_bits
        dst.stop_bits = src.stop_bits
        dst.parity = src.parity
        dst.note = src.note
        self.refresh_multi_page()

    def delete_session(self, sid: str) -> None:
        if sid not in self.sessions:
            return
        if len(self.sessions) <= 1:
            QMessageBox.information(self, "无法删除", "至少保留一个会话。")
            return
        self.close_session(self.sessions[sid])
        del self.sessions[sid]
        if self.active_session_id == sid:
            self.set_active_session(next(iter(self.sessions)))
        self.refresh_multi_page()

    def set_active_session(self, sid: str) -> None:
        if sid not in self.sessions:
            return
        self.active_session_id = sid
        session = self.sessions[sid]
        self.updating_controls = True
        self.port_combo.setCurrentText(session.port_name)
        self.baud_combo.setCurrentText(str(session.baud))
        self.data_bits_combo.setCurrentText(str(session.data_bits))
        self.stop_bits_combo.setCurrentText(session.stop_bits)
        self.parity_combo.setCurrentText(session.parity)
        self.updating_controls = False
        self.refresh_log_view()
        self.update_connection_visuals()
        self.refresh_multi_page()

    def active_session(self) -> Optional[SerialSession]:
        return self.sessions.get(self.active_session_id)

    def apply_top_config_to_active(self) -> None:
        if self.updating_controls:
            return
        session = self.active_session()
        if not session:
            return
        if session.connected:
            return
        session.port_name = self.port_combo.currentText().strip() or session.port_name
        session.baud = safe_int(self.baud_combo.currentText(), session.baud)
        session.data_bits = safe_int(self.data_bits_combo.currentText(), session.data_bits)
        session.stop_bits = self.stop_bits_combo.currentText()
        session.parity = self.parity_combo.currentText()
        self.refresh_multi_page()

    def refresh_multi_page(self) -> None:
        if hasattr(self, "multi_page"):
            self.multi_page.refresh_sessions(self.sessions, self.active_session_id)

    def export_sessions(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "导出会话配置", "serial_sessions.json", "JSON Files (*.json)")
        if not path:
            return
        data = []
        for s in self.sessions.values():
            data.append({
                "name": s.name,
                "port_name": s.port_name,
                "baud": s.baud,
                "data_bits": s.data_bits,
                "stop_bits": s.stop_bits,
                "parity": s.parity,
                "note": s.note,
            })
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        QMessageBox.information(self, "导出完成", f"已导出 {len(data)} 个会话配置。")

    def import_sessions(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "导入会话配置", "", "JSON Files (*.json);;All Files (*)")
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except Exception as exc:
            QMessageBox.warning(self, "导入失败", str(exc))
            return
        for item in data:
            sid = self.create_session(str(item.get("name", "导入会话")), str(item.get("port_name", "DEMO-COM6")), activate=False, baud=int(item.get("baud", 115200)))
            s = self.sessions[sid]
            s.data_bits = int(item.get("data_bits", 8))
            s.stop_bits = str(item.get("stop_bits", "1"))
            s.parity = str(item.get("parity", "None"))
            s.note = str(item.get("note", ""))
        self.refresh_multi_page()

    # ---------------- 串口管理 ----------------

    def refresh_ports(self) -> None:
        current = self.port_combo.currentText().strip() if hasattr(self, "port_combo") else ""
        ports: List[Tuple[str, str]] = []
        if HAS_QSERIAL and QSerialPortInfo is not None:
            try:
                for info in QSerialPortInfo.availablePorts():
                    desc = info.description() or "Serial Port"
                    ports.append((info.portName(), desc))
            except Exception:
                ports = []
        if not ports:
            ports = [("DEMO-COM6", "Demo USB-UART"), ("DEMO-COM8", "Demo CP210x"), ("DEMO-COM12", "Demo J-Link CDC")]
        self.port_combo.blockSignals(True)
        self.port_combo.clear()
        for name, _ in ports:
            self.port_combo.addItem(name)
        if current:
            self.port_combo.setCurrentText(current)
        self.port_combo.blockSignals(False)

        self.device_list.clear()
        for name, desc in ports:
            item = QListWidgetItem(f"{desc}\n{name}")
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.device_list.addItem(item)

    def _device_clicked(self, item: QListWidgetItem) -> None:
        port = item.data(Qt.ItemDataRole.UserRole)
        if port:
            self.port_combo.setCurrentText(str(port))
            self.apply_top_config_to_active()

    def is_demo_session(self, session: SerialSession) -> bool:
        return (not HAS_QSERIAL) or session.port_name.upper().startswith("DEMO")

    def has_active_connection(self) -> bool:
        session = self.active_session()
        return bool(session and session.connected)

    def connect_active_session(self) -> None:
        session = self.active_session()
        if not session:
            return
        self.apply_top_config_to_active()
        self.open_session(session)

    def disconnect_active_session(self) -> None:
        session = self.active_session()
        if session:
            self.close_session(session)

    def connect_session_by_id(self, sid: str) -> None:
        session = self.sessions.get(sid)
        if session:
            self.open_session(session)

    def disconnect_session_by_id(self, sid: str) -> None:
        session = self.sessions.get(sid)
        if session:
            self.close_session(session)

    def open_session(self, session: SerialSession) -> bool:
        if session.connected:
            self.append_log(session.id, "INFO", message="会话已连接。")
            return True
        if self.is_demo_session(session):
            session.connected = True
            session.connected_at = time.time()
            self.append_log(session.id, "INFO", message=f"DEMO 端口已连接：{session.port_name} @ {session.baud}")
            self.update_connection_visuals()
            self.refresh_multi_page()
            return True
        if not HAS_QSERIAL or QSerialPort is None:
            QMessageBox.warning(self, "QtSerialPort 不可用", "当前 PyQt6 环境没有 QtSerialPort，无法连接真实串口。")
            return False
        serial = QSerialPort(self)
        serial.setPortName(session.port_name)
        serial.setBaudRate(int(session.baud))
        try:
            serial.setDataBits({5: QSerialPort.DataBits.Data5, 6: QSerialPort.DataBits.Data6, 7: QSerialPort.DataBits.Data7, 8: QSerialPort.DataBits.Data8}.get(session.data_bits, QSerialPort.DataBits.Data8))
            serial.setStopBits({"1": QSerialPort.StopBits.OneStop, "1.5": QSerialPort.StopBits.OneAndHalfStop, "2": QSerialPort.StopBits.TwoStop}.get(session.stop_bits, QSerialPort.StopBits.OneStop))
            serial.setParity({"None": QSerialPort.Parity.NoParity, "Even": QSerialPort.Parity.EvenParity, "Odd": QSerialPort.Parity.OddParity, "Mark": QSerialPort.Parity.MarkParity, "Space": QSerialPort.Parity.SpaceParity}.get(session.parity, QSerialPort.Parity.NoParity))
            serial.setFlowControl(QSerialPort.FlowControl.NoFlowControl)
        except Exception:
            pass
        serial.readyRead.connect(lambda sid=session.id: self.read_serial_data(sid))
        try:
            serial.errorOccurred.connect(lambda err, sid=session.id: self.on_serial_error(sid, err))
        except Exception:
            pass
        if not serial.open(QIODevice.OpenModeFlag.ReadWrite):
            err = serial.errorString() if hasattr(serial, "errorString") else "未知错误"
            QMessageBox.warning(self, "连接失败", f"无法打开 {session.port_name}:\n{err}")
            return False
        session.serial = serial
        session.connected = True
        session.connected_at = time.time()
        session.rx_text_decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self.append_log(session.id, "INFO", message=f"串口已连接：{session.port_name} @ {session.baud}")
        self.apply_dtr_rts()
        self.update_connection_visuals()
        self.refresh_multi_page()
        return True

    def close_session(self, session: SerialSession) -> None:
        if session.serial is not None:
            try:
                session.serial.close()
                session.serial.deleteLater()
            except Exception:
                pass
        was_connected = session.connected
        session.serial = None
        session.connected = False
        session.connected_at = 0.0
        if was_connected:
            self.append_log(session.id, "INFO", message=f"串口已断开：{session.port_name}")
        self.update_connection_visuals()
        self.refresh_multi_page()

    def read_serial_data(self, sid: str) -> None:
        session = self.sessions.get(sid)
        if not session or not session.serial:
            return
        try:
            data = bytes(session.serial.readAll())
        except Exception as exc:
            self.append_log(sid, "ERR", message=f"读取失败：{exc}")
            return
        if data:
            self.receive_session_data(sid, data)

    def on_serial_error(self, sid: str, err) -> None:  # noqa: ANN001
        session = self.sessions.get(sid)
        if not session or not session.connected:
            return
        try:
            if QSerialPort is not None and err == QSerialPort.SerialPortError.NoError:
                return
        except Exception:
            pass
        err_text = session.serial.errorString() if session.serial and hasattr(session.serial, "errorString") else str(err)
        session.error_packets += 1
        self.append_log(sid, "ERR", message=f"串口错误：{err_text}")

    def apply_dtr_rts(self) -> None:
        session = self.active_session()
        if not session or not session.serial:
            return
        try:
            session.serial.setDataTerminalReady(self.dtr_check.isChecked())
            session.serial.setRequestToSend(self.rts_check.isChecked())
        except Exception:
            pass

    # ---------------- 收发 ----------------

    def send_from_editor(self) -> None:
        text = self.send_edit.toPlainText()
        try:
            data = parse_hex_bytes(text, allow_empty=False) if self.send_mode_combo.currentText() == "HEX" else text_to_bytes(text, self.line_ending_combo.currentText())
        except ValueError as exc:
            QMessageBox.warning(self, "发送失败", str(exc))
            return
        self.send_bytes(data, source="Manual")

    def send_bytes(self, data: bytes, source: str = "Manual", show_warning: bool = True) -> bool:
        session = self.active_session()
        if not session:
            return False
        if not data:
            return False
        if not session.connected:
            if show_warning:
                QMessageBox.warning(self, "串口未连接", "请先连接串口。")
            self.append_log(session.id, "ERR", message=f"发送失败：串口未连接，来源={source}")
            return False
        ok = True
        if session.serial is not None:
            try:
                written = int(session.serial.write(data))
                if written < 0:
                    ok = False
                try:
                    session.serial.flush()
                except Exception:
                    pass
            except Exception as exc:
                ok = False
                self.append_log(session.id, "ERR", message=f"发送异常：{exc}")
        else:
            QTimer.singleShot(160, lambda sid=session.id, payload=data: self.demo_echo(sid, payload))
        if ok:
            session.tx_bytes += len(data)
            session.tx_packets += 1
            session.current_tx += len(data)
            self.append_log(session.id, "TX", data=data, message=source)
            self.curve_page.feed_serial("TX", data)
            self.packet_page.feed_serial("TX", data)
            self.update_stats_visuals()
        return ok

    def receive_session_data(self, sid: str, data: bytes) -> None:
        session = self.sessions.get(sid)
        if not session:
            return
        session.rx_bytes += len(data)
        session.rx_packets += 1
        session.current_rx += len(data)
        if is_utf16_like(data) or invalid_utf8_ratio(data) >= 0.18:
            decoded = decode_serial_text(data)
        else:
            decoded = decode_utf8_stream(session.rx_text_decoder, data)
        self.append_log(sid, "RX", data=data, message=decoded)
        self.curve_page.feed_serial("RX", data)
        self.packet_page.feed_serial("RX", data)
        if len(data) >= 5 and data[1] in range(1, 0x80):
            got = int.from_bytes(data[-2:], "little")
            calc = crc16_lsb(data[:-2], init=0xFFFF)
            if got != calc and len(data) > 6:
                session.crc_errors += 1
        self.update_stats_visuals()

    def demo_echo(self, sid: str, payload: bytes) -> None:
        session = self.sessions.get(sid)
        if not session or not session.connected or not self.is_demo_session(session):
            return
        text = decode_serial_text(payload).strip().upper()
        if text.startswith("AT+VER"):
            resp = b"SmartDevice v1.2.3\r\n"
        elif text.startswith("AT+TEMP"):
            resp = f"+TEMP:{24 + random.random() * 5:.2f}\r\n".encode()
        elif text.startswith("AT+STATUS"):
            resp = b'+STATUS:{"run":"ok","mode":"demo"}\r\n'
        elif text.startswith("AT"):
            resp = b"OK\r\n"
        elif payload.startswith(b"\x55\xAA"):
            resp = make_simple_frame(0x7F, 0, b"ACK")
        else:
            resp = b"+ECHO:" + payload[:64] + b"\r\n"
        self.receive_session_data(sid, resp)

    def simulate_demo_rx(self) -> None:
        choices = [
            lambda: f"+TEMP:{24 + random.random() * 7:.2f}\r\n".encode(),
            lambda: f"{{\"id\":1,\"status\":\"ok\",\"value\":{random.uniform(10, 180):.2f}}}\r\n".encode(),
            lambda: bytes([0x01, 0x03, 0x02, random.randrange(0, 255), random.randrange(0, 255)]) + crc16_lsb(bytes([0x01, 0x03, 0x02, 0x12, 0x34]), init=0xFFFF).to_bytes(2, "little"),
            lambda: make_simple_frame(0x02, random.randrange(0, 65535), bytes(random.randrange(0, 255) for _ in range(8))),
        ]
        for sid, session in list(self.sessions.items()):
            if session.connected and self.is_demo_session(session) and random.random() < 0.55:
                self.receive_session_data(sid, random.choice(choices)())

    # ---------------- 日志 ----------------

    def append_log(self, sid: str, direction: str, data: bytes = b"", message: str = "") -> None:
        session = self.sessions.get(sid)
        if not session:
            return
        level = "ERR" if direction == "ERR" else "INFO"
        decoded_text = message if data and direction == "RX" else ""
        display_message = "" if decoded_text else message
        record = LogRecord(timestamp=now_str(), direction=direction, data=data, message=display_message, level=level, session_id=sid, decoded_text=decoded_text)
        session.log.append(record)
        if sid == self.active_session_id and not self.log_paused and self.record_matches(record):
            self.log_view.append(self.format_record_html(record))
            self.log_view.moveCursor(QTextCursor.MoveOperation.End)

    def record_matches(self, record: LogRecord) -> bool:
        filt = self.filter_combo.currentText() if hasattr(self, "filter_combo") else "全部"
        if filt != "全部" and record.direction != filt:
            return False
        key = self.search_edit.text().strip().lower() if hasattr(self, "search_edit") else ""
        if key:
            target = f"{record.direction} {record.message} {bytes_to_hex(record.data)} {bytes_to_log_text(record.data, decoded_text=record.decoded_text or None)}".lower()
            if key not in target:
                return False
        return True

    def format_record_html(self, record: LogRecord) -> str:
        if record.direction == "TX":
            color, arrow = T.blue, "→"
        elif record.direction == "RX":
            color, arrow = T.green, "←"
        elif record.direction == "ERR":
            color, arrow = T.red, "⚠"
        else:
            color, arrow = T.orange, "•"
        timestamp = f"<span style='color:{T.muted_2}'>{html.escape(record.timestamp)}</span> " if self.timestamp_check.isChecked() else ""
        tag = f"<span style='color:{color};font-weight:800'>{arrow} [{html.escape(record.direction)}]</span>"
        if record.data:
            payload = bytes_to_hex(record.data, 220) if self.hex_display_check.isChecked() else bytes_to_log_text(record.data, 220, record.decoded_text or None)
            if record.message and record.message not in {"Manual", "AT", "Firmware"}:
                payload = f"{record.message}: {payload}"
        else:
            payload = record.message
        return f"{timestamp}{tag} <span style='color:{html.escape(color)}'>{html.escape(payload)}</span>"

    def refresh_log_view(self) -> None:
        if not hasattr(self, "log_view"):
            return
        self.log_view.clear()
        session = self.active_session()
        if not session:
            return
        for record in session.log:
            if self.record_matches(record):
                self.log_view.append(self.format_record_html(record))
        self.log_view.moveCursor(QTextCursor.MoveOperation.End)

    def clear_active_log(self) -> None:
        session = self.active_session()
        if session:
            session.log.clear()
        self.log_view.clear()

    def save_active_log(self) -> None:
        session = self.active_session()
        if not session:
            return
        path, _ = QFileDialog.getSaveFileName(self, "保存日志", f"{session.name}_serial_log.txt", "Text Files (*.txt)")
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            for r in session.log:
                payload = bytes_to_hex(r.data) if r.data and not is_probably_printable(r.data) else bytes_to_ascii(r.data)
                f.write(f"{r.timestamp} [{r.direction}] {r.message} {payload}\n")
        QMessageBox.information(self, "保存完成", f"日志已保存：\n{path}")

    def _apply_wrap(self) -> None:
        self.log_view.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth if self.wrap_check.isChecked() else QTextEdit.LineWrapMode.NoWrap)

    # ---------------- 快捷工具 ----------------

    def custom_send_dialog(self) -> None:
        text, ok = QInputDialog.getMultiLineText(self, "自定义发送", "输入 ASCII 内容，支持 \\r \\n \\xHH：", "AT+VER?\\r\\n")
        if ok and text:
            self.send_bytes(text_to_bytes(text), source="Custom")

    def enable_auto_send_quick(self) -> None:
        self.auto_check.setChecked(True)

    def run_script_dialog(self) -> None:
        text, ok = QInputDialog.getMultiLineText(
            self,
            "脚本命令",
            "每行一条命令；可使用 sleep 500 表示等待 500ms：",
            "AT\nAT+VER?\nsleep 300\nAT+TEMP?",
        )
        if not ok or not text:
            return
        delay = 0
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.lower().startswith("sleep"):
                delay += safe_int(line.split(maxsplit=1)[1] if len(line.split()) > 1 else "0", 0)
                continue
            QTimer.singleShot(delay, lambda cmd=line: self.send_bytes(text_to_bytes(cmd, "\\r\\n"), source="Script"))
            delay += 100

    def toggle_auto_send(self) -> None:
        if self.auto_check.isChecked():
            self.auto_send_timer.start(self.auto_interval_spin.value())
            self.ready_label.setText("自动发送已启动")
        else:
            self.auto_send_timer.stop()
            self.ready_label.setText("自动发送已停止")

    def send_auto_payload_once(self) -> None:
        text = self.auto_edit.toPlainText()
        try:
            data = parse_hex_bytes(text, allow_empty=False) if self.auto_mode_combo.currentText() == "HEX" else text_to_bytes(text)
        except ValueError as exc:
            QMessageBox.warning(self, "自动发送失败", str(exc))
            self.auto_check.setChecked(False)
            return
        self.send_bytes(data, source="Auto")

    def calculate_crc_from_panel(self) -> None:
        try:
            data = parse_hex_bytes(self.crc_input.text(), allow_empty=False)
            result = calc_crc(self.crc_algo_combo.currentText(), data)
        except ValueError as exc:
            QMessageBox.warning(self, "CRC 计算失败", str(exc))
            return
        width = 2 if self.crc_algo_combo.currentText() == "CRC-8" else 8 if self.crc_algo_combo.currentText() == "CRC-32" else 4
        self.crc_result.setText(f"结果: 0x{result:0{width}X}")

    # ---------------- 页面切换与状态刷新 ----------------

    def set_tab(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.tab_buttons):
            btn.setProperty("active", "true" if i == index else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def update_stats_tick(self) -> None:
        for session in self.sessions.values():
            session.last_tx_rate = session.current_tx
            session.last_rx_rate = session.current_rx
            session.current_tx = 0
            session.current_rx = 0
        self.update_stats_visuals()
        self.update_pin_status()
        self.status_time.setText("系统时间: " + QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss"))
        self.refresh_multi_page()

    def update_stats_visuals(self) -> None:
        session = self.active_session()
        if not session:
            return
        self.conn_status.setText("已连接" if session.connected else "未连接")
        self.conn_status.setObjectName("MetricValueGreen" if session.connected else "MetricValueRed")
        self.conn_status.style().unpolish(self.conn_status)
        self.conn_status.style().polish(self.conn_status)
        self.conn_detail.setText(f"{session.port_name}  {session.baud}  {session.data_bits}{session.parity[0] if session.parity else 'N'}{session.stop_bits}")
        self.elapsed_label.setText(f"连接时长: {session.elapsed_text}")
        self.tx_label.setText(f"TX {readable_size(session.tx_bytes)} / {session.tx_packets}包")
        self.rx_label.setText(f"RX {readable_size(session.rx_bytes)} / {session.rx_packets}包")
        self.err_label.setText(f"错误包 {session.error_packets}")
        self.crc_err_label.setText(f"校验错误 {session.crc_errors}")
        self.rx_buf_label.setText(f"接收缓存 {readable_size(session.last_rx_rate)} / 秒")
        self.tx_buf_label.setText(f"发送缓存 {readable_size(session.last_tx_rate)} / 秒")
        self.rate_label.setText(f"TX: {readable_size(session.last_tx_rate)}/s    RX: {readable_size(session.last_rx_rate)}/s")
        self.rate_chart.add_rates(session.last_tx_rate, session.last_rx_rate)
        self.update_connection_visuals()

    def update_connection_visuals(self) -> None:
        session = self.active_session()
        connected = bool(session and session.connected)
        self.connection_dot.set_color(T.green if connected else T.red)
        self.connect_btn.setEnabled(not connected)
        self.disconnect_btn.setEnabled(connected)
        self.ready_label.setText(f"当前会话: {session.name if session else '--'}")

    def update_pin_status(self) -> None:
        session = self.active_session()
        pins = {"CTS": False, "DSR": False, "RI": False, "DCD": False}
        if session and session.connected:
            if session.serial is not None and QSerialPort is not None:
                try:
                    signals = session.serial.pinoutSignals()
                    pins["CTS"] = bool(signals & QSerialPort.PinoutSignal.ClearToSendSignal)
                    pins["DSR"] = bool(signals & QSerialPort.PinoutSignal.DataSetReadySignal)
                    pins["RI"] = bool(signals & QSerialPort.PinoutSignal.RingIndicatorSignal)
                    pins["DCD"] = bool(signals & QSerialPort.PinoutSignal.DataCarrierDetectSignal)
                except Exception:
                    pass
            else:
                pins = {"CTS": True, "DSR": True, "RI": random.random() < 0.05, "DCD": True}
        for name, active in pins.items():
            if name in self.pin_labels:
                self.pin_labels[name].setStyleSheet(f"color: {T.green if active else T.muted_2}; font-size: 16px;")

    def closeEvent(self, event) -> None:  # noqa: ANN001
        for session in list(self.sessions.values()):
            self.close_session(session)
        event.accept()


# -----------------------------------------------------------------------------
# 入口
# -----------------------------------------------------------------------------


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Embedded Serial Tool")
    app.setStyleSheet(APP_QSS)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
