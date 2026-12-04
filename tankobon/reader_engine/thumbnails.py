from PySide6.QtCore import Qt, QSize, QThreadPool, Slot
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QPushButton, QLabel
from ..workers import Worker, thumbnail_pages


class ThumbnailDialog(QDialog):
    def __init__(self, path, pages, current, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Page thumbnails')
        self.resize(650, 480)
        self.path, self.pages = path, pages
        self.start = current // 24 * 24
        self.selected_page = None
        self.worker = None
        self.closed = False
        layout = QVBoxLayout(self)
        self.list = QListWidget()
        self.list.setViewMode(QListWidget.ViewMode.IconMode)
        self.list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list.setIconSize(QSize(120, 160))
        self.list.setGridSize(QSize(145, 190))
        self.list.itemActivated.connect(self.choose)
        layout.addWidget(self.list)
        bar = QHBoxLayout()
        self.prev = QPushButton('Previous 24')
        self.next = QPushButton('Next 24')
        self.status = QLabel()
        go = QPushButton('Go to page')
        go.clicked.connect(lambda: self.choose(self.list.currentItem()))
        self.prev.clicked.connect(lambda: self.show_batch(self.start - 24))
        self.next.clicked.connect(lambda: self.show_batch(self.start + 24))
        for widget in (self.prev, self.status, self.next, go):
            bar.addWidget(widget)
        layout.addLayout(bar)
        self.show_batch(self.start)
        self.list.setCurrentRow(current - self.start)

    def show_batch(self, start):
        if self.worker is not None or not 0 <= start < len(self.pages):
            return
        self.start = start
        self.list.clear()
        batch = list(enumerate(self.pages[start:start+24], start))
        for index, _ in batch:
            item = QListWidgetItem(f'Page {index+1}')
            item.setData(Qt.ItemDataRole.UserRole, index)
            self.list.addItem(item)
        self.status.setText('Loading thumbnails…')
        self.prev.setEnabled(False)
        self.next.setEnabled(False)
        path = self.path
        self.worker = Worker(lambda: thumbnail_pages(path, batch))
        self.worker.signals.result.connect(self.loaded, Qt.ConnectionType.QueuedConnection)
        self.worker.signals.error.connect(self.failed, Qt.ConnectionType.QueuedConnection)
        QThreadPool.globalInstance().start(self.worker)

    @Slot(object)
    def loaded(self, images):
        if not self.closed:
            for index, image in images:
                if not image.isNull():
                    self.list.item(index-self.start).setIcon(QIcon(QPixmap.fromImage(image)))
            self.finish_batch()

    @Slot(str)
    def failed(self, error):
        if not self.closed:
            self.finish_batch()
            self.status.setText('Thumbnail loading failed')

    def finish_batch(self):
        self.worker = None
        self.status.setText(f'{self.start+1}–{min(self.start+24,len(self.pages))} / {len(self.pages)}')
        self.prev.setEnabled(self.start > 0)
        self.next.setEnabled(self.start+24 < len(self.pages))

    def choose(self, item):
        if item is not None:
            self.selected_page = item.data(Qt.ItemDataRole.UserRole)
            self.accept()

    def done(self, result):
        self.closed = True
        super().done(result)
