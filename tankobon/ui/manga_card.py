
from PySide6.QtCore import Qt, Signal, QSize, Slot, QThreadPool
from PySide6.QtGui import QPixmap, QPainter, QPainterPath, QImage
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QFrame,
    QMenu,
    QStackedWidget,
)

from ..archive import read_cover
from ..workers import Worker
from pathlib import Path
from .icons import icon
from ..preferences import settings


from ..cache import PixmapCache
import logging

COVER_CACHE = PixmapCache(64 * 1024**2)


def get_cover(path):

    from pathlib import Path
    try:
        info = Path(path).stat()
        key = (path, info.st_size, info.st_mtime_ns)
    except OSError:
        return QPixmap()
    if key in COVER_CACHE:
        return COVER_CACHE[key]
    pixmap = QPixmap()
    try:
        data, _ = read_cover(path)
        if not pixmap.loadFromData(data):
            raise ValueError('Invalid cover')
    except Exception:
        logging.getLogger(__name__).exception('Cover load failed')
        return QPixmap()
    pixmap = pixmap.scaled(400, 600, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    COVER_CACHE[key] = pixmap
    return pixmap


def decode_cover(path):
    from PIL import Image
    from io import BytesIO
    data, _ = read_cover(path)
    with Image.open(BytesIO(data)) as image:
        image.thumbnail((400, 600))
        image = image.convert('RGBA')
        return QImage(image.tobytes(), image.width, image.height, image.width * 4, QImage.Format.Format_RGBA8888).copy()


class MangaCard(QWidget):

    read_requested = Signal(int)
    favorite_requested = Signal(int)
    details_requested = Signal(int)
    remove_requested = Signal(int)
    complete_requested = Signal(int)
    reset_requested = Signal(int)
    collection_requested = Signal(int)

    def __init__(self, manga, width=165):

        super().__init__()

        self.manga = manga
        self.cover_width = width

        self.setFixedWidth(width)

        self.setCursor(Qt.PointingHandCursor)

        self.build_ui()

    def build_ui(self):

        manga = self.manga
        width = self.cover_width
        height = int(width * 1.5)

        layout = QVBoxLayout(self)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        self.cover = QFrame()

        self.cover.setFixedSize(width, height)

        self.cover.setStyleSheet("""
            QFrame {
                background: #17151A;
                border-radius: 8px;
            }
        """)

        self.cover_image = QLabel(self.cover)

        self.cover_image.setGeometry(
            0, 0, width, height
        )

        self.cover_image.setAlignment(Qt.AlignCenter)
        self.cover_image.setText("Loading cover…")
        self.request_cover()

        if not manga["started"] and settings().value("appearance/badges", True, type=bool):

            badge = QLabel("NEW", self.cover)

            badge.setStyleSheet("""
                background: #E9433D;
                color: white;
                font-size: 10px;
                font-weight: 700;
                padding: 4px;
                border-radius: 3px;
            """)

            badge.move(8, 8)
            badge.adjustSize()

        self.overlay = QWidget(self.cover)

        self.overlay.setGeometry(
            0,
            height - 66,
            width,
            66
        )

        self.overlay.setStyleSheet("""
            QWidget {
                background-color: rgba(20, 19, 24, 225);
                color: white;
            }
        """)

        overlay_layout = QVBoxLayout(self.overlay)

        overlay_layout.setContentsMargins(
            7, 5, 7, 5
        )

        overlay_layout.setSpacing(3)

        name = QLabel(manga["title"])

        name.setStyleSheet("""
            color: white;
            font-size: 12px;
            font-weight: 700;
            background: transparent;
        """)

        name.setText(
            name.fontMetrics().elidedText(
                manga["title"],
                Qt.ElideRight,
                width - 14
            )
        )

        overlay_layout.addWidget(name)

        self.actions = QStackedWidget()

        normal = QLabel(
            "Completed"
            if manga["completed"]
            else f"{manga['page_count']} pages"
        )

        normal.setStyleSheet(
            "color:#B5B3BA;background:transparent;"
        )

        self.actions.addWidget(normal)

        hover = QWidget()

        buttons = QHBoxLayout(hover)

        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(3)

        read = QPushButton("Read")

        read.setIcon(icon("play", "#FFFFFF", 14))

        read.setStyleSheet("""
            background: #E9433D;
            color: white;
            border-radius: 12px;
            padding: 5px 8px;
        """)

        read.clicked.connect(
            lambda: self.read_requested.emit(
                manga["id"]
            )
        )

        favorite = QPushButton()

        favorite.setIcon(
            icon(
                "heart",
                "#E9433D" if manga["favorite"]
                else "#FFFFFF",
                18
            )
        )

        favorite.setToolTip("Toggle favorite")

        favorite.clicked.connect(
            lambda: self.favorite_requested.emit(
                manga["id"]
            )
        )

        details = QPushButton()

        details.setIcon(
            icon("info", "#FFFFFF", 17)
        )

        details.setToolTip("Manga details")

        details.clicked.connect(
            lambda: self.details_requested.emit(
                manga["id"]
            )
        )

        buttons.addWidget(read)
        buttons.addStretch()
        buttons.addWidget(favorite)
        buttons.addWidget(details)

        self.actions.addWidget(hover)

        overlay_layout.addWidget(self.actions)

        layout.addWidget(self.cover)

        title = QLabel()

        title.setStyleSheet(
            "font-weight:600;"
        )

        title.setText(
            title.fontMetrics().elidedText(
                manga["title"],
                Qt.ElideRight,
                width
            )
        )

        title.setToolTip(manga["title"])

        layout.addWidget(title)

        meta = QLabel()

        meta.setObjectName("muted")

        text = (
            f"{manga['series']} · "
            f"{manga['page_count']} pages"
        )

        meta.setText(
            meta.fontMetrics().elidedText(
                text,
                Qt.ElideRight,
                width
            )
        )

        layout.addWidget(meta)

    def request_cover(self):
        custom = self.manga['custom_cover']
        if custom:
            pixmap = QPixmap()
            if pixmap.loadFromData(custom):
                self.render_cover(pixmap)
                return
        path = self.manga['path']
        try:
            info = Path(path).stat()
            self.cover_key = (path, info.st_size, info.st_mtime_ns)
        except OSError:
            self.cover_image.setText('No cover')
            return
        if self.cover_key in COVER_CACHE:
            self.render_cover(COVER_CACHE[self.cover_key])
            return
        self.cover_worker = Worker(lambda: decode_cover(path))
        self.cover_worker.signals.result.connect(self.cover_ready, Qt.QueuedConnection)
        self.cover_worker.signals.error.connect(self.cover_failed, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self.cover_worker, -1)

    @Slot(object)
    def cover_ready(self, image):
        self.cover_worker = None
        pixmap = QPixmap.fromImage(image)
        COVER_CACHE[self.cover_key] = pixmap
        self.render_cover(pixmap)

    @Slot(str)
    def cover_failed(self, error):
        self.cover_worker = None
        self.cover_image.setText('No cover')

    def render_cover(self, pixmap):
        width = self.cover_width
        height = int(width * 1.5)
        if not pixmap.isNull():

            scaled = pixmap.scaled(
                width,
                height,
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation
            )

            x = max(0, (scaled.width() - width) // 2)
            y = max(0, (scaled.height() - height) // 2)

            cropped = scaled.copy(
                x, y, width, height
            )

            rounded = QPixmap(width, height)
            rounded.fill(Qt.transparent)

            painter = QPainter(rounded)

            painter.setRenderHint(
                QPainter.Antialiasing
            )

            path = QPainterPath()

            path.addRoundedRect(
                0, 0, width, height, 8, 8
            )

            painter.setClipPath(path)
            painter.drawPixmap(0, 0, cropped)
            painter.end()

            self.cover_image.setPixmap(rounded)

        else:

            self.cover_image.setText("No cover")
            self.cover_image.setAlignment(Qt.AlignCenter)

    def enterEvent(self, event):

        self.actions.setCurrentIndex(1)
        super().enterEvent(event)

    def leaveEvent(self, event):

        self.actions.setCurrentIndex(0)
        super().leaveEvent(event)

    def mouseDoubleClickEvent(self, event):

        if event.button() == Qt.LeftButton:

            self.read_requested.emit(
                self.manga["id"]
            )

    def contextMenuEvent(self, event):

        menu = QMenu(self)

        manga_id = self.manga["id"]

        menu.addAction(
            "Read",
            lambda: self.read_requested.emit(manga_id)
        )

        menu.addAction(
            "Toggle favorite",
            lambda: self.favorite_requested.emit(manga_id)
        )

        menu.addAction(
            "Edit information",
            lambda: self.details_requested.emit(manga_id)
        )

        menu.addAction(
            "Mark completed / incomplete",
            lambda: self.complete_requested.emit(manga_id)
        )

        menu.addAction(
            "Reset reading progress",
            lambda: self.reset_requested.emit(manga_id)
        )

        menu.addAction(
            "Add to collection",
            lambda: self.collection_requested.emit(manga_id)
        )

        menu.addSeparator()

        menu.addAction(
            "Remove from library",
            lambda: self.remove_requested.emit(manga_id)
        )

        menu.exec(event.globalPos())
