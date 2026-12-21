"""python tools/make_icon.py   ->   src/kalendium/icon.png and packaging/kalendium.ico"""

import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QPainter

HERE = Path(__file__).resolve().parent.parent


def gradient(x1, y1, x2, y2, first, last):
    g = QLinearGradient(x1, y1, x2, y2)
    g.setColorAt(0, QColor(first))
    g.setColorAt(1, QColor(last))
    return g


def draw(size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 256, size / 256)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(gradient(0, 0, 256, 256, "#2a2f52", "#12141f"))
    p.drawRoundedRect(QRectF(8, 8, 240, 240), 58, 58)
    # a page of a calendar: a band on top, days below, today lit
    p.setBrush(gradient(56, 50, 200, 96, "#949edb", "#ba94db"))
    p.drawRoundedRect(QRectF(56, 56, 144, 40), 16, 16)
    p.drawRect(QRectF(56, 76, 144, 20))
    p.setBrush(QColor(255, 255, 255, 34))
    p.drawRoundedRect(QRectF(56, 96, 144, 104), 16, 16)
    for row in range(3):
        for column in range(4):
            x, y = 70 + column * 32, 108 + row * 30
            if (row, column) == (1, 2):
                p.setBrush(gradient(x, y, x + 22, y + 22, "#ba94db", "#f4c6d7"))
            else:
                p.setBrush(QColor(255, 255, 255, 60))
            p.drawEllipse(QRectF(x, y, 22, 22))
    p.end()
    return image


def png(size: int) -> bytes:
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    draw(size).save(buffer, "PNG")
    return bytes(buffer.data().data())


app = QGuiApplication(sys.argv)
draw(256).save(str(HERE / "src" / "kalendium" / "icon.png"))
sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
pictures = [png(size) for size in sizes]
header, offset = struct.pack("<HHH", 0, 1, len(sizes)), 6 + 16 * len(sizes)
for size, data in zip(sizes, pictures, strict=True):
    header += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset)
    offset += len(data)
(HERE / "packaging" / "kalendium.ico").write_bytes(header + b"".join(pictures))
