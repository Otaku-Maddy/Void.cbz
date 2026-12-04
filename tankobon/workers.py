import logging
from PySide6.QtCore import QObject, Signal, QRunnable, QThreadPool, Slot
from PySide6.QtGui import QImage
from .archive import read_page

class Signals(QObject):
    result = Signal(object)
    error = Signal(str)
    finished = Signal()

class Worker(QRunnable):
    def __init__(self, fn):
        super().__init__()
        self.fn = fn
        self.signals = Signals()
    @Slot()
    def run(self):
        try:
            self.signals.result.emit(self.fn())
        except Exception as exc:
            logging.getLogger(__name__).exception("Background task failed")
            self.signals.error.emit(str(exc))
        finally:
            self.signals.finished.emit()

def decode_pages(path, pages):
    result = []
    for index, name in pages:
        image = QImage.fromData(read_page(path, name))
        if image.isNull():
            raise ValueError(f'Cannot decode page {index + 1}')
        result.append((index, image))
    return result


def thumbnail_pages(path, pages):
    from PIL import Image
    from io import BytesIO
    result = []
    for index, name in pages:
        try:
            with Image.open(BytesIO(read_page(path, name))) as image:
                image.thumbnail((120, 160))
                buffer = BytesIO()
                image.convert('RGBA').save(buffer, format='PNG')
                result.append((index, QImage.fromData(buffer.getvalue())))
        except Exception:
            result.append((index, QImage()))
    return result
