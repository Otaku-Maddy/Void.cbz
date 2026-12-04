from io import BytesIO
from PIL import Image
import zipfile
from PySide6.QtCore import QEvent, QThreadPool, Slot
from PySide6.QtWidgets import QApplication, QInputDialog, QMenu, QStackedWidget
from .reader_engine.vertical import VerticalReader
from .reader_engine import bookmarks
from .reader_engine.adjustments import adjust_image
from .reader_engine.thumbnails import ThumbnailDialog
from pathlib import Path

from PySide6.QtCore import (
    Qt,
    QSettings,
    QTimer,
)

from PySide6.QtGui import (
    QPixmap, QColor, QImage,
    QShortcut,
    QKeySequence,
)

from PySide6.QtWidgets import (
    QDialog,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QComboBox,
    QSlider,
    QMessageBox,
    QCheckBox,
    QFrame,
    QStackedLayout,
)

from .archive import get_pages, read_page, image_size
from .cache import PixmapCache
from .workers import Worker, decode_pages
import logging
from . import storage

from .reader_engine.canvas import MangaCanvas
from .reader_engine.navigation import PageNavigator

from .ui.icons import icon
from .ui.theme import LIGHT_THEME, DARK_THEME
from .preferences import is_dark, ACCENTS


class ReaderDialog(QDialog):

    def __init__(self, manga, parent=None):

        super().__init__(parent)

        self.manga = manga

        self.pages = get_pages(manga["path"])

        if not self.pages:
            raise ValueError("No manga pages found.")

        self.settings = QSettings(
            "Tankobon",
            "Tankobon"
        )

        self.navigator = PageNavigator(
            total_pages=len(self.pages),

            current_page=manga["current_page"],

            mode=self.settings.value(
                "reader/mode",
                "double"
            ),

            direction=self.settings.value(
                "reader/direction",
                "rtl"
            ),

            separate_cover=self.settings.value(
                "reader/separate_cover",
                True,
                type=bool
            )
        )

        self.brightness = 100
        self.rotation = 0
        self.decode_worker = None
        self.prefetch_worker = None
        self.pending_pages = None
        self.reader_closed = False
        self.page_cache = PixmapCache(128 * 1024**2)
        self.adjusted_cache = PixmapCache(32 * 1024**2)
        bookmarks.init_bookmarks()
        self.auto_hide = self.settings.value("reader/auto_hide", False, type=bool)
        self.navigator.auto_landscape = self.settings.value("reader/auto_landscape", True, type=bool)
        self.page_ratios = {}
        self.detect_landscape_pages()

        self.toolbar_visible = True

        self.setWindowTitle(manga["title"])

        self.resize(1380, 860)

        self.setMinimumSize(800, 500)

        self.build_ui()
        self.apply_reader_theme()

        self.create_shortcuts()
        self.setup_auto_hide()

        self.load_pages()

    # -----------------------------------------
    # BUILD INTERFACE
    # -----------------------------------------

    def build_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.toolbar = QFrame()

        self.toolbar.setObjectName("topbar")

        toolbar_layout = QHBoxLayout(
            self.toolbar
        )

        toolbar_layout.setContentsMargins(
            10, 5, 10, 5
        )

        back = QPushButton("← Library")

        back.clicked.connect(self.accept)

        title = QLabel(self.manga["title"])

        title.setStyleSheet(
            "font-weight:600;"
        )

        toolbar_layout.addWidget(back)
        toolbar_layout.addWidget(title)
        toolbar_layout.addStretch()

        # Reading mode

        self.mode = QComboBox()

        self.mode.addItems([
            "Single page",
            "Double page",
            "Vertical scroll"
        ])

        self.mode.setCurrentIndex(
            {"single": 0, "double": 1, "vertical": 2}.get(self.navigator.mode, 1)
        )

        self.mode.currentIndexChanged.connect(
            self.change_mode
        )

        toolbar_layout.addWidget(self.mode)

        # Reading direction

        self.direction = QComboBox()

        self.direction.addItems([
            "Right to left",
            "Left to right"
        ])

        self.direction.setCurrentIndex(
            0 if self.navigator.direction == "rtl"
            else 1
        )

        self.direction.currentIndexChanged.connect(
            self.change_direction
        )

        toolbar_layout.addWidget(self.direction)

        # Fit mode

        self.fit = QComboBox()

        self.fit.addItems([
            "Fit page",
            "Fit width",
            "Actual size"
        ])

        toolbar_layout.addWidget(self.fit)

        # Separate cover

        self.cover_option = QCheckBox("Cover")

        self.cover_option.setToolTip(
            "Display the first page separately"
        )

        self.cover_option.setChecked(
            self.navigator.separate_cover
        )

        self.cover_option.toggled.connect(
            self.change_cover_option
        )

        toolbar_layout.addWidget(
            self.cover_option
        )

        # Zoom buttons

        zoom_out = QPushButton("−")
        zoom_in = QPushButton("+")
        reset = QPushButton("Reset")

        toolbar_layout.addWidget(zoom_out)
        toolbar_layout.addWidget(zoom_in)
        toolbar_layout.addWidget(reset)

        fullscreen = QPushButton("⛶")

        fullscreen.setToolTip("Fullscreen (F11)")

        fullscreen.clicked.connect(
            self.toggle_fullscreen
        )

        toolbar_layout.addWidget(fullscreen)
        self.bookmark_button = QPushButton("☆")
        self.bookmark_button.clicked.connect(self.toggle_bookmark)
        toolbar_layout.addWidget(self.bookmark_button)
        bookmark_list = QPushButton("Bookmarks")
        bookmark_list.clicked.connect(self.show_bookmarks)
        toolbar_layout.addWidget(bookmark_list)
        settings_button = QPushButton("⚙")
        settings_button.clicked.connect(self.show_reader_settings)
        toolbar_layout.addWidget(settings_button)
        self.theme_button = QPushButton("Theme")
        self.theme_button.setToolTip("Reader theme (Ctrl+T toggles light/dark)")
        self.theme_button.clicked.connect(self.show_theme_menu)
        toolbar_layout.addWidget(self.theme_button)

        layout.addWidget(self.toolbar)

        # Main rendering canvas

        self.canvas = MangaCanvas()

        self.canvas.direction = (
            self.navigator.direction
        )

        self.canvas.toggle_toolbar_requested.connect(
            self.toggle_toolbar
        )

        self.vertical_reader = VerticalReader(len(self.pages), self.get_pixmap)
        self.vertical_reader.source = (self.manga["path"], self.pages)
        self.vertical_reader.transform = self.adjust_pixmap
        self.vertical_reader.aspect_ratios.update(self.page_ratios)
        self.vertical_reader.page_changed.connect(self.vertical_page_changed)
        self.reader_stack = QStackedWidget()
        self.reader_stack.addWidget(self.canvas)
        self.reader_stack.addWidget(self.vertical_reader)
        layout.addWidget(self.reader_stack, 1)

        zoom_out.clicked.connect(
            self.active_zoom_out
        )

        zoom_in.clicked.connect(
            self.active_zoom_in
        )

        reset.clicked.connect(
            self.active_zoom_reset
        )

        self.fit.currentIndexChanged.connect(
            self.change_fit
        )

        saved_fit = self.settings.value(
            "reader/fit",
            "page"
        )

        fit_modes = ["page", "width", "actual"]

        if saved_fit not in fit_modes:
            saved_fit = "page"

        self.fit.setCurrentIndex(
            fit_modes.index(saved_fit)
        )

        self.canvas.fit_mode = saved_fit

        # Bottom navigation bar

        self.bottom_bar = QFrame()
        self.bottom_bar.setObjectName("topbar")

        bottom = QHBoxLayout(self.bottom_bar)

        bottom.setContentsMargins(
            14, 5, 14, 5
        )

        self.previous_button = QPushButton(
            "← Previous"
        )

        self.next_button = QPushButton(
            "Next →"
        )

        self.previous_button.clicked.connect(
            self.previous_page
        )

        self.next_button.clicked.connect(
            self.next_page
        )

        self.slider = QSlider(Qt.Horizontal)

        self.slider.setRange(
            0,
            len(self.pages) - 1
        )

        self.slider.setValue(
            self.navigator.current_page
        )

        self.slider.setTracking(False)

        self.slider.valueChanged.connect(
            self.jump_to_page
        )

        self.counter = QLabel()

        self.counter.setMinimumWidth(90)

        self.counter.setAlignment(
            Qt.AlignCenter
        )

        extras = QPushButton("Reader tools")
        extras.clicked.connect(self.show_tools)
        bottom.addWidget(extras)
        bottom.addWidget(self.previous_button)
        bottom.addWidget(self.slider, 1)
        bottom.addWidget(self.counter)
        bottom.addWidget(self.next_button)

        layout.addWidget(self.bottom_bar)

        # Floating page counter

        self.floating_counter = QLabel(
            self.canvas.viewport()
        )

        self.floating_counter.setAlignment(
            Qt.AlignCenter
        )

        self.floating_counter.setStyleSheet("""
            QLabel {
                background: rgba(30, 30, 30, 210);
                color: white;
                border-radius: 12px;
                padding: 5px 12px;
                font-size: 12px;
            }
        """)

        self.floating_counter.setAttribute(
            Qt.WA_TransparentForMouseEvents
        )

        self.floating_counter.hide()

    # -----------------------------------------
    # IMAGE LOADING AND CACHING
    # -----------------------------------------

    def get_pixmap(self, page_index):

        if page_index in self.page_cache:

            return self.adjust_pixmap(self.page_cache[page_index])

        data = read_page(
            self.manga["path"],
            self.pages[page_index]
        )

        pixmap = QPixmap()

        if not pixmap.loadFromData(data):

            raise ValueError(
                f"Cannot decode page {page_index + 1}"
            )

        self.page_cache[page_index] = pixmap

        return self.adjust_pixmap(pixmap)

    def load_pages(self):
        try:
            vertical = self.navigator.mode == "vertical"
            self.reader_stack.setCurrentWidget(self.active_reader())
            for widget in (self.fit, self.direction, self.cover_option):
                widget.setEnabled(not vertical)
            if vertical:
                self.pending_pages = None
                self.vertical_reader.jump_to(self.navigator.current_page)
            else:
                self.request_spread()
            self.update_navigation()
            self.update_bookmark_button()
            self.save_progress()
        except Exception as error:
            logging.getLogger(__name__).exception("Reader page failed")
            QMessageBox.warning(self, "Reader error", str(error))

    def apply_reader_theme(self):
        mode = self.settings.value('reader/theme', 'Follow application')
        self.reader_dark = mode == 'Dark' or (mode != 'Light' and is_dark(self.settings))
        accent = ACCENTS.get(self.settings.value('appearance/accent', 'Red'), ACCENTS['Red'])
        css = DARK_THEME if self.reader_dark else LIGHT_THEME
        self.setStyleSheet(css.replace('#E9433D', accent).replace('#D93631', accent))
        background = '#161618' if self.reader_dark else '#E7E5E0'
        self.canvas.setBackgroundBrush(QColor(background))
        self.vertical_reader.apply_theme(self.reader_dark)
        self.theme_button.setText('Dark' if self.reader_dark else 'Light')
        for item in self.canvas.scene_object.items():
            if hasattr(item, 'setDefaultTextColor'):
                item.setDefaultTextColor(QColor('#EEEEEE' if self.reader_dark else '#242326'))

    def set_reader_theme(self, mode):
        self.settings.setValue('reader/theme', mode)
        self.settings.sync()
        self.apply_reader_theme()

    def show_theme_menu(self):
        menu = QMenu(self)
        current = self.settings.value('reader/theme', 'Follow application')
        for mode in ('Follow application', 'Light', 'Dark'):
            action = menu.addAction(mode); action.setCheckable(True); action.setChecked(mode == current)
            action.triggered.connect(lambda checked=False, m=mode: self.set_reader_theme(m))
        menu.exec(self.theme_button.mapToGlobal(self.theme_button.rect().bottomLeft()))

    def toggle_reader_theme(self):
        self.set_reader_theme('Light' if self.reader_dark else 'Dark')

    def request_spread(self):
        indexes = tuple(self.navigator.visible_pages())
        if all(i in self.page_cache for i in indexes):
            self.pending_pages = None
            self.canvas.display_pages([self.adjust_pixmap(self.page_cache[i]) for i in indexes])
            self.prefetch_next()
            return
        self.pending_pages = indexes
        self.canvas.scene_object.clear()
        self.canvas.scene_object.addText('Loading pages…').setDefaultTextColor(QColor('#EEEEEE' if self.reader_dark else '#242326'))
        self.start_decode()

    def start_decode(self):
        if self.reader_closed or self.decode_worker is not None or self.pending_pages is None:
            return
        indexes = self.pending_pages
        self.pending_pages = None
        path = self.manga['path']
        pages = [(i, self.pages[i]) for i in indexes]
        self.decode_worker = Worker(lambda: (indexes, decode_pages(path, pages)))
        self.decode_worker.signals.result.connect(self.decoded, Qt.QueuedConnection)
        self.decode_worker.signals.error.connect(self.decode_error, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self.decode_worker)

    @Slot(object)
    def decoded(self, result):
        self.decode_worker = None
        if self.reader_closed:
            return
        indexes, images = result
        pixmaps = []
        for index, image in images:
            pixmap = QPixmap.fromImage(image)
            self.page_cache[index] = pixmap
            pixmaps.append(pixmap)
        if self.navigator.mode != 'vertical' and indexes == tuple(self.navigator.visible_pages()):
            self.canvas.display_pages([self.adjust_pixmap(p) for p in pixmaps])
            self.pending_pages = None
        self.start_decode()
        self.prefetch_next()

    def prefetch_next(self):
        if self.reader_closed or self.navigator.mode == 'vertical' or self.decode_worker is not None or self.prefetch_worker is not None:
            return
        spreads = self.navigator.spreads()
        pos = self.navigator.spread_index() + 1
        if pos >= len(spreads):
            return
        indexes = [i for i in spreads[pos] if i not in self.page_cache]
        if not indexes:
            return
        path = self.manga['path']
        pages = [(indexes[0], self.pages[indexes[0]])]
        self.prefetch_worker = Worker(lambda: decode_pages(path, pages))
        self.prefetch_worker.signals.result.connect(self.prefetch_ready, Qt.QueuedConnection)
        self.prefetch_worker.signals.error.connect(self.prefetch_failed, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self.prefetch_worker, -1)

    @Slot(object)
    def prefetch_ready(self, images):
        self.prefetch_worker = None
        if not self.reader_closed:
            for index, image in images:
                self.page_cache[index] = QPixmap.fromImage(image)

    @Slot(str)
    def prefetch_failed(self, error):
        self.prefetch_worker = None

    @Slot(str)
    def decode_error(self, error):
        self.decode_worker = None
        if self.reader_closed:
            return
        if self.pending_pages is None and self.navigator.mode != 'vertical':
            self.canvas.scene_object.clear()
            self.canvas.scene_object.addText('Page could not be loaded: ' + error).setDefaultTextColor(QColor('#EEEEEE' if self.reader_dark else '#242326'))
        self.start_decode()

    # -----------------------------------------
    # PAGE NAVIGATION
    # -----------------------------------------

    def next_page(self):

        self.navigator.next_page()

        self.load_pages()

    def previous_page(self):

        self.navigator.previous_page()

        self.load_pages()

    def jump_to_page(self, page):

        self.navigator.jump_to(page)

        self.load_pages()

    def update_navigation(self):

        text = self.navigator.counter()

        self.counter.setText(text)

        self.floating_counter.setText(text)

        self.floating_counter.adjustSize()

        self.position_counter()

        self.slider.blockSignals(True)

        self.slider.setValue(
            self.navigator.current_page
        )

        self.slider.blockSignals(False)

        self.previous_button.setEnabled(
            self.navigator.can_previous()
        )

        self.next_button.setEnabled(
            self.navigator.can_next()
        )

    def save_progress(self):

        storage.update_progress(
            self.manga["id"],
            self.navigator.current_page
        )

        visible = self.navigator.visible_pages()

        if visible and max(visible) == len(self.pages) - 1:

            storage.set_completed(
                self.manga["id"],
                True
            )

    # -----------------------------------------
    # READER SETTINGS
    # -----------------------------------------

    def change_mode(self, index):

        self.navigator.mode = (
            ["single", "double", "vertical"][index]
        )

        self.settings.setValue(
            "reader/mode",
            self.navigator.mode
        )

        self.load_pages()

    def change_direction(self, index):

        self.navigator.direction = (
            "rtl" if index == 0
            else "ltr"
        )

        self.canvas.direction = (
            self.navigator.direction
        )

        self.settings.setValue(
            "reader/direction",
            self.navigator.direction
        )

        self.load_pages()

    def change_fit(self, index):

        modes = [
            "page",
            "width",
            "actual"
        ]

        mode = modes[index]

        self.canvas.set_fit_mode(mode)

        self.settings.setValue(
            "reader/fit",
            mode
        )

    def change_cover_option(self, checked):

        self.navigator.separate_cover = checked

        self.settings.setValue(
            "reader/separate_cover",
            checked
        )

        self.load_pages()

    # -----------------------------------------
    # DISTRACTION-FREE MODE
    # -----------------------------------------

    def toggle_toolbar(self):

        self.toolbar_visible = (
            not self.toolbar_visible
        )

        self.toolbar.setVisible(
            self.toolbar_visible
        )

        self.bottom_bar.setVisible(
            self.toolbar_visible
        )

        self.floating_counter.setVisible(
            not self.toolbar_visible
        )

        QTimer.singleShot(
            0,
            self.position_counter
        )

    def position_counter(self):

        viewport = self.active_reader().viewport()
        if self.floating_counter.parent() is not viewport:
            self.floating_counter.setParent(viewport)
            self.floating_counter.setVisible(not self.toolbar_visible)

        x = (
            viewport.width()
            - self.floating_counter.width()
        ) // 2

        y = (
            viewport.height()
            - self.floating_counter.height()
            - 12
        )

        self.floating_counter.move(
            max(0, x),
            max(0, y)
        )

        self.floating_counter.raise_()

    def toggle_fullscreen(self):

        if self.isFullScreen():

            self.showNormal()

        else:

            self.showFullScreen()

        QTimer.singleShot(
            0,
            self.position_counter
        )

    # -----------------------------------------
    # KEYBOARD SHORTCUTS
    # -----------------------------------------

    def create_shortcuts(self):

        shortcuts = {
            "Right": self.right_arrow,
            "Left": self.left_arrow,
            "Space": self.next_page,
            "PageDown": self.next_page,
            "PageUp": self.previous_page,
            "F11": self.toggle_fullscreen,
            "Tab": self.toggle_toolbar,
            "Ctrl+T": self.toggle_reader_theme,
            "Ctrl+G": self.show_thumbnails,
            "Ctrl+R": lambda: self.set_adjustments(self.brightness, (self.rotation+90)%360),
            "Ctrl+Shift+R": lambda: self.set_adjustments(100, 0),
            "Ctrl++": self.active_zoom_in,
            "Ctrl+=": self.active_zoom_in,
            "Ctrl+-": self.active_zoom_out,
            "Ctrl+0": self.active_zoom_reset,
            "Escape": self.escape_action,
            "Ctrl+B": self.toggle_bookmark,
            "Ctrl+Shift+B": self.show_bookmarks,
            "1": lambda: self.mode.setCurrentIndex(0),
            "2": lambda: self.mode.setCurrentIndex(1),
            "3": lambda: self.mode.setCurrentIndex(2),
            "Home": lambda: self.jump_to_page(0),
            "End": lambda: self.jump_to_page(
                len(self.pages) - 1
            ),
        }

        self.shortcuts = []

        for key, callback in shortcuts.items():

            shortcut = QShortcut(
                QKeySequence(key),
                self
            )

            shortcut.activated.connect(
                callback
            )

            self.shortcuts.append(shortcut)

    def right_arrow(self):

        if self.navigator.direction == "rtl" and self.navigator.mode != "vertical":

            self.previous_page()

        else:

            self.next_page()

    def left_arrow(self):

        if self.navigator.direction == "rtl" and self.navigator.mode != "vertical":

            self.next_page()

        else:

            self.previous_page()

    def escape_action(self):

        if self.isFullScreen():

            self.showNormal()

        elif not self.toolbar_visible:

            self.toggle_toolbar()

        else:

            self.accept()

    def resizeEvent(self, event):

        super().resizeEvent(event)

        if hasattr(self, "floating_counter"):

            self.position_counter()

    def detect_landscape_pages(self):
        self.navigator.landscape_pages.clear()
        with zipfile.ZipFile(self.manga["path"]) as archive:
            for i, name in enumerate(self.pages):
                try:
                    with archive.open(name) as stream:
                        w, h = image_size(stream)
                        self.page_ratios[i] = h / max(1, w)
                        if w / max(1, h) >= 1.2:
                            self.navigator.landscape_pages.add(i)
                except Exception:
                    continue

    def active_reader(self):
        return self.vertical_reader if self.navigator.mode == "vertical" else self.canvas

    def active_zoom_in(self):
        self.active_reader().zoom_in()

    def active_zoom_out(self):
        self.active_reader().zoom_out()

    def active_zoom_reset(self):
        self.active_reader().reset_zoom()

    def vertical_page_changed(self, index):
        if self.navigator.mode == "vertical":
            self.navigator.jump_to(index)
            self.update_navigation()
            self.update_bookmark_button()
            self.save_progress()

    def toggle_bookmark(self):
        mid, page = self.manga["id"], self.navigator.current_page
        if bookmarks.has_bookmark(mid, page):
            bookmarks.remove_bookmark(mid, page)
        else:
            note, ok = QInputDialog.getText(self, "Add bookmark", f"Note for page {page + 1}:")
            if not ok:
                return
            bookmarks.add_bookmark(mid, page, note.strip())
        self.update_bookmark_button()

    def update_bookmark_button(self):
        exists = bookmarks.has_bookmark(self.manga["id"], self.navigator.current_page)
        self.bookmark_button.setText("★" if exists else "☆")
        self.bookmark_button.setStyleSheet("color:#E9433D;font-size:20px;" if exists else "font-size:20px;")

    def show_bookmarks(self):
        rows = bookmarks.get_bookmarks(self.manga["id"])
        if not rows:
            QMessageBox.information(self, "Bookmarks", "No bookmarks saved.")
            return
        menu = QMenu(self)
        for row in rows:
            page = row["page_index"]
            if 0 <= page < len(self.pages):
                text = f"Page {page + 1}"
                if row["note"]:
                    text += " — " + row["note"]
                menu.addAction(text, lambda checked=False, p=page: self.jump_to_page(p))
        menu.exec(self.mapToGlobal(self.rect().center()))

    def setup_auto_hide(self):
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.setInterval(max(1, min(30, self.settings.value("reader/hide_seconds", 3, type=int))) * 1000)
        self.hide_timer.timeout.connect(self.auto_hide_toolbar)
        QApplication.instance().installEventFilter(self)
        self.setMouseTracking(True)
        for widget in self.findChildren(QWidget):
            widget.setMouseTracking(True)
        if self.auto_hide:
            self.hide_timer.start()

    def eventFilter(self, watched, event):
        if hasattr(self, "hide_timer") and self.auto_hide and self.isVisible() and isinstance(watched, QWidget) and (watched is self or self.isAncestorOf(watched)):
            if event.type() == QEvent.Type.MouseMove:
                if not self.toolbar_visible:
                    self.toggle_toolbar()
                self.hide_timer.start()
            elif event.type() == QEvent.Type.MouseButtonPress:
                self.hide_timer.start()
        return super().eventFilter(watched, event)

    def auto_hide_toolbar(self):
        if not self.auto_hide or not self.isVisible():
            return
        if not self.isActiveWindow() or self.toolbar.underMouse() or self.bottom_bar.underMouse():
            self.hide_timer.start()
            return
        if self.toolbar_visible:
            self.toggle_toolbar()

    def done(self, result):
        self.reader_closed = True
        self.pending_pages = None
        if hasattr(self, "hide_timer"):
            self.hide_timer.stop()
        QApplication.instance().removeEventFilter(self)
        super().done(result)

    def show_reader_settings(self):
        menu = QMenu(self)
        hide = menu.addAction("Automatically hide toolbars")
        hide.setCheckable(True)
        hide.setChecked(self.auto_hide)
        landscape = menu.addAction("Detect landscape pages")
        landscape.setCheckable(True)
        landscape.setChecked(self.navigator.auto_landscape)
        selected = menu.exec(self.mapToGlobal(self.rect().center()))
        if selected == hide:
            self.auto_hide = hide.isChecked()
            self.settings.setValue("reader/auto_hide", self.auto_hide)
            if self.auto_hide:
                self.hide_timer.start()
            else:
                self.hide_timer.stop()
                if not self.toolbar_visible:
                    self.toggle_toolbar()
        elif selected == landscape:
            self.navigator.auto_landscape = landscape.isChecked()
            self.settings.setValue("reader/auto_landscape", self.navigator.auto_landscape)
            self.load_pages()

    def adjust_pixmap(self, pixmap):
        if self.brightness == 100 and self.rotation == 0:
            return pixmap
        key = (pixmap.cacheKey(), self.brightness, self.rotation)
        if key in self.adjusted_cache:
            return self.adjusted_cache[key]
        image = pixmap.toImage().convertToFormat(QImage.Format.Format_RGBA8888)
        source = Image.frombytes('RGBA', (image.width(), image.height()), bytes(image.constBits()), 'raw', 'RGBA', image.bytesPerLine())
        result = adjust_image(source, self.brightness, self.rotation)
        data = result.tobytes()
        adjusted = QPixmap.fromImage(QImage(data, result.width, result.height, result.width*4, QImage.Format.Format_RGBA8888).copy())
        self.adjusted_cache[key] = adjusted
        return adjusted

    def set_adjustments(self, brightness, rotation):
        self.brightness, self.rotation = brightness, rotation
        self.vertical_reader.aspect_ratios = {i: (1/r if rotation in (90,270) else r) for i,r in self.page_ratios.items()}
        self.vertical_reader.current_page = self.navigator.current_page
        self.vertical_reader.refresh_images()
        self.load_pages()

    def show_thumbnails(self):
        dialog = ThumbnailDialog(self.manga['path'], self.pages, self.navigator.current_page, self)
        dialog.exec()
        if dialog.selected_page is not None:
            self.jump_to_page(dialog.selected_page)
        dialog.deleteLater()

    def show_tools(self):
        menu = QMenu(self)
        menu.addAction('Page thumbnails (Ctrl+G)', self.show_thumbnails)
        menu.addAction(f'Brightness ({self.brightness}%)', self.choose_brightness)
        menu.addAction('Rotate clockwise (Ctrl+R)', lambda: self.set_adjustments(self.brightness, (self.rotation+90)%360))
        menu.addAction('Rotate anticlockwise', lambda: self.set_adjustments(self.brightness, (self.rotation-90)%360))
        menu.addAction('Reset image adjustments', lambda: self.set_adjustments(100, 0))
        menu.addSeparator()
        menu.addAction('Manga information', self.show_manga_info)
        menu.exec(self.mapToGlobal(self.rect().center()))

    def choose_brightness(self):
        value, ok = QInputDialog.getInt(self, 'Brightness', 'Brightness (%)', self.brightness, 50, 150, 5)
        if ok:
            self.set_adjustments(value, self.rotation)

    def show_manga_info(self):
        path = Path(self.manga['path'])
        size = path.stat().st_size / 1024**2 if path.exists() else 0
        QMessageBox.information(self, 'Manga information', f"{self.manga['title']}\nSeries: {self.manga['series']}\nPages: {len(self.pages)}\nCurrent page: {self.navigator.current_page+1}\nArchive size: {size:.1f} MiB\nPath: {path}")
