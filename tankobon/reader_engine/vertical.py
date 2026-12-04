
from collections import OrderedDict

from PySide6.QtCore import Qt, Signal, QTimer, Slot, QThreadPool
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QSizePolicy,
)


from ..workers import Worker, decode_pages
from PySide6.QtGui import QPixmap


class VerticalReader(QScrollArea):

    page_changed = Signal(int)

    def __init__(self, total_pages, image_loader, parent=None):

        super().__init__(parent)

        self.total_pages = total_pages
        self.image_loader = image_loader

        self.current_page = 0
        self.zoom_factor = 1.0
        self.fit_mode = "width"

        self.labels = []
        self.loaded = OrderedDict()
        self.aspect_ratios = {}
        self.wanted = set()
        self.worker = None
        self.source = None
        self.failed = set()
        self.transform = lambda p: p

        self.setWidgetResizable(True)

        self.setAlignment(
            Qt.AlignHCenter
        )

        self.setFrameShape(
            QScrollArea.NoFrame
        )

        self.host = QWidget()

        self.host.setStyleSheet(
            "background: #E7E5E0;"
        )

        self.layout = QVBoxLayout(self.host)

        self.layout.setContentsMargins(
            0, 8, 0, 8
        )

        self.layout.setSpacing(4)

        self.layout.setAlignment(
            Qt.AlignTop | Qt.AlignHCenter
        )

        self.setWidget(self.host)

        self.timer = QTimer(self)
        self.timer.setSingleShot(True)

        self.timer.timeout.connect(
            self.load_visible_pages
        )

        self.build_placeholders()

        self.verticalScrollBar().valueChanged.connect(
            self.schedule_update
        )

    # -----------------------------------------
    # PAGE PLACEHOLDERS
    # -----------------------------------------

    def build_placeholders(self):

        for index in range(self.total_pages):

            label = QLabel(
                f"Page {index + 1}"
            )

            label.setAlignment(
                Qt.AlignCenter
            )

            label.setSizePolicy(
                QSizePolicy.Fixed,
                QSizePolicy.Fixed
            )

            label.setStyleSheet("""
                background: #D6D4CF;
                color: #777777;
            """)

            label.setFixedSize(650, 975)

            self.labels.append(label)

            self.layout.addWidget(
                label,
                alignment=Qt.AlignHCenter
            )

    def apply_theme(self, dark):
        background = '#161618' if dark else '#E7E5E0'
        placeholder = '#303038' if dark else '#D6D4CF'
        text = '#BDBDC4' if dark else '#555555'
        self.host.setStyleSheet(f'background: {background};')
        self.viewport().setStyleSheet(f'background: {background};')
        for label in self.labels:
            label.setStyleSheet(f'background: {placeholder}; color: {text};')

    def page_width(self):

        width = max(
            100,
            self.viewport().width() - 24
        )

        return int(
            min(width, 1100)
            * self.zoom_factor
        )

    def resize_placeholders(self):

        width = self.page_width()

        for index, label in enumerate(self.labels):

            ratio = self.aspect_ratios.get(
                index, 1.5
            )

            label.setFixedSize(
                width,
                max(1, int(width * ratio))
            )

        self.layout.activate()

    # -----------------------------------------
    # LAZY LOADING
    # -----------------------------------------

    def schedule_update(self, *_):

        self.timer.start(80)

    def load_visible_pages(self):

        if not self.isVisible():
            return

        scroll_y = self.verticalScrollBar().value()

        viewport_height = self.viewport().height()

        visible_top = scroll_y

        visible_bottom = (
            scroll_y + viewport_height
        )

        buffer_size = viewport_height

        wanted = set()

        for index, label in enumerate(self.labels):

            top = label.y()

            bottom = top + label.height()

            if (
                bottom >= visible_top - buffer_size
                and top <= visible_bottom + buffer_size
            ):

                wanted.add(index)

        self.wanted = wanted

        # Release images outside the visible area.

        for index in list(self.loaded):

            if index not in wanted:

                self.labels[index].clear()

                self.labels[index].setText(
                    f"Page {index + 1}"
                )

                self.loaded.pop(index)

        self.start_visible_decode()
        self.layout.activate()
        self.detect_current_page()

    def start_visible_decode(self):
        if not self.isVisible() or self.worker is not None or self.source is None:
            return
        candidates = self.wanted - self.loaded.keys() - self.failed
        if not candidates:
            return
        index = min(candidates, key=lambda i: abs(i-self.current_page))
        path, pages = self.source
        self.active_index = index
        self.worker = Worker(lambda: decode_pages(path, [(index, pages[index])]))
        self.worker.signals.result.connect(self.page_ready, Qt.QueuedConnection)
        self.worker.signals.error.connect(self.page_failed, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self.worker, 1)

    @Slot(object)
    def page_ready(self, images):
        self.worker = None
        for index, image in images:
            if self.isVisible() and index in self.wanted:
                pixmap = self.transform(QPixmap.fromImage(image))
                scaled = pixmap.scaledToWidth(self.page_width(), Qt.SmoothTransformation)
                self.aspect_ratios[index] = pixmap.height() / max(1, pixmap.width())
                self.labels[index].setFixedSize(scaled.width(), scaled.height())
                self.labels[index].setPixmap(scaled)
                self.loaded[index] = True
        self.schedule_update()

    @Slot(str)
    def page_failed(self, error):
        self.worker = None
        index = self.active_index
        self.failed.add(index)
        self.labels[index].setText(f'Unable to load page {index+1}')
        self.schedule_update()

    # -----------------------------------------
    # READING POSITION
    # -----------------------------------------

    def detect_current_page(self):

        if not self.labels:
            return

        center = (
            self.verticalScrollBar().value()
            + self.viewport().height() // 2
        )

        index = min(
            range(len(self.labels)),
            key=lambda i: abs(
                self.labels[i].y()
                + self.labels[i].height() // 2
                - center
            )
        )

        if index != self.current_page:

            self.current_page = index

            self.page_changed.emit(index)

    def jump_to(self, index):

        if not self.labels:
            return

        index = max(
            0,
            min(index, self.total_pages - 1)
        )

        self.current_page = index

        self.resize_placeholders()
        self.host.adjustSize()
        self.layout.activate()
        label = self.labels[index]
        self.verticalScrollBar().setValue(max(0, label.y() + label.height() // 2 - self.viewport().height() // 2))

        self.schedule_update()

    # -----------------------------------------
    # ZOOM
    # -----------------------------------------

    def refresh_images(self):

        current = self.current_page

        for index in list(self.loaded):

            self.labels[index].clear()

        self.loaded.clear()
        self.failed.clear()

        self.resize_placeholders()

        self.jump_to(current)

    def zoom_in(self):

        self.zoom_factor = min(
            3.0,
            self.zoom_factor * 1.15
        )

        self.refresh_images()

    def zoom_out(self):

        self.zoom_factor = max(
            0.4,
            self.zoom_factor / 1.15
        )

        self.refresh_images()

    def reset_zoom(self):

        self.zoom_factor = 1.0

        self.refresh_images()

    def wheelEvent(self, event):

        if event.modifiers() & Qt.ControlModifier:

            if event.angleDelta().y() > 0:
                self.zoom_in()
            else:
                self.zoom_out()

            event.accept()

        else:

            super().wheelEvent(event)

    def resizeEvent(self, event):

        super().resizeEvent(event)

        if hasattr(self, "timer"):

            self.refresh_images()

    def showEvent(self, event):

        super().showEvent(event)

        self.schedule_update()
