
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPainter, QColor
from PySide6.QtWidgets import (
    QGraphicsView,
    QGraphicsScene,
)


class MangaCanvas(QGraphicsView):

    navigation_requested = Signal(int)
    toggle_toolbar_requested = Signal()

    def __init__(self, parent=None):

        super().__init__(parent)

        self.scene_object = QGraphicsScene(self)
        self.setScene(self.scene_object)

        self.fit_mode = "page"
        self.zoom_factor = 1.0
        self.direction = "rtl"

        self.setRenderHints(
            QPainter.Antialiasing
            | QPainter.SmoothPixmapTransform
        )

        self.setBackgroundBrush(
            QColor("#E7E5E0")
        )

        self.setFrameShape(
            QGraphicsView.NoFrame
        )

        self.setAlignment(Qt.AlignCenter)

        self.setDragMode(
            QGraphicsView.ScrollHandDrag
        )

        self.setTransformationAnchor(
            QGraphicsView.AnchorUnderMouse
        )

        self.setResizeAnchor(
            QGraphicsView.AnchorViewCenter
        )

    def display_pages(self, pixmaps):

        self.scene_object.clear()

        valid = [
            pixmap
            for pixmap in pixmaps
            if not pixmap.isNull()
        ]

        if not valid:
            return

        target_height = max(
            pixmap.height()
            for pixmap in valid
        )

        x = 0

        for pixmap in valid:

            scaled = pixmap.scaledToHeight(
                target_height,
                Qt.SmoothTransformation
            )

            item = self.scene_object.addPixmap(
                scaled
            )

            item.setPos(x, 0)

            x += scaled.width()

        self.scene_object.setSceneRect(
            self.scene_object.itemsBoundingRect()
        )

        self.apply_fit()

    def apply_fit(self):

        rect = self.scene_object.sceneRect()

        if rect.isEmpty():
            return

        self.resetTransform()

        if self.fit_mode == "page":

            self.fitInView(
                rect,
                Qt.KeepAspectRatio
            )

        elif self.fit_mode == "width":

            factor = (
                max(1, self.viewport().width() - 8)
                / rect.width()
            )

            self.scale(factor, factor)

        elif self.fit_mode == "actual":

            self.resetTransform()

        self.zoom_factor = 1.0

        self.centerOn(rect.center())

    def set_fit_mode(self, mode):

        self.fit_mode = mode
        self.apply_fit()

    def zoom_in(self):

        if self.zoom_factor >= 5:
            return

        self.scale(1.2, 1.2)
        self.zoom_factor *= 1.2

    def zoom_out(self):

        if self.zoom_factor <= 0.25:
            return

        self.scale(1 / 1.2, 1 / 1.2)
        self.zoom_factor /= 1.2

    def reset_zoom(self):

        self.apply_fit()

    def wheelEvent(self, event):

        if event.modifiers() & Qt.ControlModifier:

            if event.angleDelta().y() > 0:
                self.zoom_in()
            else:
                self.zoom_out()

            event.accept()

        else:

            super().wheelEvent(event)

    def mouseDoubleClickEvent(self, event):

        if event.button() == Qt.LeftButton:

            self.toggle_toolbar_requested.emit()
            event.accept()

        else:

            super().mouseDoubleClickEvent(event)

    def resizeEvent(self, event):

        super().resizeEvent(event)

        if self.zoom_factor == 1.0:
            self.apply_fit()
