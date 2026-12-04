from PySide6.QtGui import QPixmap, QPainter, QColor, QFont, QIcon
from PySide6.QtCore import Qt

def brand_pixmap(size=128):
    pix = QPixmap(size, size)
    pix.fill(QColor('#E9433D'))
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor('white'))
    for x in (0.18, 0.52):
        painter.drawRoundedRect(int(size*x), int(size*.24), int(size*.30), int(size*.52), int(size*.04), int(size*.04))
    painter.end()
    return pix


def splash_pixmap():
    from .version import APP_NAME, VERSION
    pix = QPixmap(480, 280)
    pix.fill(QColor('#202126'))
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.drawPixmap(192, 30, brand_pixmap(96))
    painter.setPen(QColor('#FFFFFF'))
    painter.setFont(QFont('Sans Serif', 27, QFont.Weight.Bold))
    painter.drawText(0, 135, 480, 50, Qt.AlignmentFlag.AlignCenter, APP_NAME)
    painter.setFont(QFont('Sans Serif', 11))
    painter.setPen(QColor('#C5C5CC'))
    painter.drawText(0, 185, 480, 30, Qt.AlignmentFlag.AlignCenter, f'Manga reader  •  {VERSION}')
    painter.fillRect(0, 276, 480, 4, QColor('#E9433D'))
    painter.end()
    return pix
