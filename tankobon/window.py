
import re
import logging

from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, QSettings, QThreadPool, Slot
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QScrollArea,
    QStackedWidget,
    QLineEdit,
    QComboBox,
    QSlider,
    QFileDialog,
    QMessageBox,
    QInputDialog,
    QDialog,
    QFormLayout,
    QDialogButtonBox,
    QCheckBox,
    QProgressBar,
)

from .version import APP_NAME
from . import storage
from .library_tools import discover_archives, encode_cover
from .archive import read_cover
from .workers import Worker
from .fingerprint import fingerprint
from .reader import ReaderDialog

from .ui.theme import LIGHT_THEME, DARK_THEME
from .preferences import ACCENTS, is_dark
from .ui.settings_dialog import SettingsPage
from .ui.icons import icon
from .ui.sidebar import Sidebar
from .ui.manga_card import MangaCard
from .ui.polish import EmptyState, PageTransition


class MainWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        storage.init_db()

        self.settings = QSettings(
            "Tankobon",
            "Tankobon"
        )

        self.dark_mode = self.settings.value(
            "dark_mode",
            False,
            type=bool
        )

        self.import_worker = None
        self.selected_ids = set()
        self.current_section = "Home"
        self.collection_id = None
        self.cover_width = max(130, min(230, self.settings.value("library/cover_width", 165, type=int)))
        self.list_mode = self.settings.value("library/list_mode", False, type=bool)

        self.setWindowTitle(APP_NAME)
        self.resize(1380, 860)
        self.setMinimumSize(950, 650)

        self.build_ui()

        self.apply_theme()

        self.resize_timer = QTimer(self)
        self.resize_timer.setSingleShot(True)

        self.resize_timer.timeout.connect(
            self.refresh_library
        )

        self.load_library_preferences()
        if self.settings.value("general/remember_size", True, type=bool):
            geometry = self.settings.value("general/geometry")
            if geometry: self.restoreGeometry(geometry)
        startup = self.settings.value("general/startup", "Home")
        self.navigate(startup if startup in ("Home", "All Manga", "Continue Reading") else "Home")
        self.refresh_all()
        self.setAcceptDrops(True)
        self.scan_timer = QTimer(self)
        self.scan_timer.setInterval(300000)
        self.scan_timer.timeout.connect(self.scan_folders)
        self.scan_timer.start()
        QTimer.singleShot(1000, self.scan_folders)

    # -----------------------------------------
    # MAIN WINDOW
    # -----------------------------------------

    def build_ui(self):

        root = QWidget()

        self.setCentralWidget(root)

        outer = QVBoxLayout(root)

        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        outer.addWidget(self.create_topbar())

        body = QHBoxLayout()

        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self.sidebar = Sidebar()

        self.sidebar.navigation_requested.connect(
            self.navigate
        )

        self.sidebar.import_requested.connect(
            self.import_manga
        )

        self.sidebar.settings_requested.connect(
            self.open_settings
        )

        self.sidebar.collection_requested.connect(
            self.create_collection
        )

        self.sidebar.collection_selected.connect(
            self.open_collection
        )

        body.addWidget(self.sidebar)

        self.stack = QStackedWidget()

        self.home_page = self.create_home()
        self.library_page = self.create_library()

        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.library_page)
        self.settings_page = None

        body.addWidget(self.stack, 1)

        outer.addLayout(body, 1)

        self.create_shortcuts()
        self.page_transition = PageTransition(self.stack)
        self.import_progress = QProgressBar()
        self.import_progress.setRange(0, 0)
        self.import_progress.setTextVisible(False)
        self.import_progress.setFixedWidth(110)
        self.import_progress.setFixedHeight(8)
        self.statusBar().addPermanentWidget(self.import_progress)
        self.import_progress.hide()

    # -----------------------------------------
    # TOP BAR
    # -----------------------------------------

    def create_topbar(self):

        bar = QFrame()

        bar.setObjectName("topbar")
        bar.setFixedHeight(38)

        layout = QHBoxLayout(bar)

        layout.setContentsMargins(12, 0, 12, 0)

        logo = QLabel("本")

        logo.setFixedSize(22, 22)
        logo.setAlignment(Qt.AlignCenter)

        logo.setStyleSheet("""
            background:#E9433D;
            color:white;
            font-weight:bold;
            border-radius:5px;
        """)

        name = QLabel(APP_NAME)

        name.setStyleSheet(
            "font-weight:700;"
        )

        self.top_title = QLabel("Home")
        self.top_title.setObjectName("muted")

        theme = QPushButton()
        theme.setIcon(icon("sun"))
        theme.setToolTip("Toggle light / dark mode")
        theme.clicked.connect(self.toggle_theme)

        settings = QPushButton()
        settings.setIcon(icon("settings"))
        settings.clicked.connect(self.open_settings)

        layout.addWidget(logo)
        layout.addWidget(name)
        layout.addStretch()
        layout.addWidget(self.top_title)
        layout.addStretch()
        folders = QPushButton("Library folders")
        folders.clicked.connect(self.manage_folders)
        layout.addWidget(folders)
        layout.addWidget(theme)
        layout.addWidget(settings)

        return bar

    # -----------------------------------------
    # HOME DASHBOARD
    # -----------------------------------------

    def create_home(self):

        page = QWidget()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(30, 20, 30, 20)
        layout.setSpacing(18)

        header = QHBoxLayout()

        title = QLabel("Home")
        title.setObjectName("heading")

        hour = datetime.now().hour

        if hour < 12:
            greeting = "Good morning"
        elif hour < 18:
            greeting = "Good afternoon"
        else:
            greeting = "Good evening"

        greeting_label = QLabel(greeting)
        greeting_label.setObjectName("muted")

        header.addWidget(title)
        header.addWidget(greeting_label)
        header.addStretch()

        layout.addLayout(header)

        self.home_search = QLineEdit()

        self.home_search.setPlaceholderText(
            "Search title, series, author, tag..."
        )

        self.home_search.setMaximumWidth(370)

        self.home_search.addAction(
            icon("search"),
            QLineEdit.LeadingPosition
        )

        self.home_search.returnPressed.connect(
            self.search_from_home
        )

        layout.addWidget(self.home_search)

        layout.addWidget(self.separator())

        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(12)

        self.stat_values = {}

        stats = [
            ("volumes", "Volumes in library", "books"),
            ("series", "Series", "layers"),
            ("completed", "Completed", "check"),
            ("pages", "Pages read", "book"),
        ]

        for key, label, icon_name in stats:

            card = self.create_stat_card(
                key,
                label,
                icon_name
            )

            stats_layout.addWidget(card, 1)

        layout.addLayout(stats_layout)

        layout.addSpacing(10)

        section = QHBoxLayout()

        recent = QLabel("Recently added")

        recent.setObjectName("sectionTitle")

        view_all = QPushButton("View all  ›")

        view_all.clicked.connect(
            lambda: self.navigate("All Manga")
        )

        section.addWidget(recent)
        section.addStretch()
        history = QPushButton("Reading history")
        history.clicked.connect(self.show_reading_history)
        section.addWidget(history)
        section.addWidget(view_all)

        layout.addLayout(section)

        self.recent_scroll = QScrollArea()

        self.recent_scroll.setWidgetResizable(True)

        self.recent_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.recent_scroll.setFixedHeight(310)

        recent_host = QWidget()

        self.recent_layout = QHBoxLayout(recent_host)

        self.recent_layout.setContentsMargins(
            0, 0, 0, 0
        )

        self.recent_layout.setSpacing(18)

        self.recent_layout.setAlignment(
            Qt.AlignTop | Qt.AlignLeft
        )

        self.recent_scroll.setWidget(recent_host)

        layout.addWidget(self.recent_scroll)

        layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(page)
        return scroll

    def create_stat_card(self, key, label, icon_name):

        card = QFrame()

        card.setObjectName("statCard")
        card.setMinimumHeight(72)

        layout = QHBoxLayout(card)

        layout.setContentsMargins(14, 10, 14, 10)

        image = QLabel()

        image.setFixedSize(38, 38)
        image.setAlignment(Qt.AlignCenter)

        image.setStyleSheet("""
            background:#FCEAE8;
            border-radius:8px;
        """)

        image.setPixmap(
            icon(
                icon_name,
                "#E9433D",
                22
            ).pixmap(22, 22)
        )

        text = QVBoxLayout()
        text.setSpacing(2)

        value = QLabel("0")
        value.setObjectName("statValue")

        description = QLabel(label)
        description.setObjectName("statDescription")

        text.addWidget(value)
        text.addWidget(description)

        self.stat_values[key] = value

        layout.addWidget(image)
        layout.addLayout(text)
        layout.addStretch()

        return card

    # -----------------------------------------
    # LIBRARY PAGE
    # -----------------------------------------

    def create_library(self):

        page = QWidget()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(30, 20, 30, 20)
        layout.setSpacing(14)

        header = QHBoxLayout()

        self.library_title = QLabel("All Manga")
        self.library_title.setObjectName("heading")

        self.library_count = QLabel("0 titles")
        self.library_count.setObjectName("muted")

        header.addWidget(self.library_title)
        header.addWidget(self.library_count)
        header.addStretch()

        layout.addLayout(header)

        toolbar = QHBoxLayout()

        self.search = QLineEdit()

        self.search.setPlaceholderText(
            "Search title, series, author, tag..."
        )

        self.search.setMaximumWidth(350)

        self.search.addAction(
            icon("search"),
            QLineEdit.LeadingPosition
        )

        self.search.textChanged.connect(
            self.refresh_library
        )

        toolbar.addWidget(self.search)
        toolbar.addStretch()

        self.sort = QComboBox()

        self.sort.addItems([
            "Title",
            "Recently added",
            "Page count",
            "Reading progress"
        ])

        self.sort.currentIndexChanged.connect(
            self.save_sort
        )

        toolbar.addWidget(self.sort)

        self.reverse_sort = QPushButton("↑")

        self.reverse_sort.setCheckable(True)
        self.reverse_sort.setObjectName("toolButton")

        self.reverse_sort.clicked.connect(
            self.change_sort_direction
        )

        toolbar.addWidget(self.reverse_sort)

        grid = QPushButton()
        grid.setIcon(icon("grid"))
        grid.setObjectName("toolButton")
        grid.setToolTip("Grid view")

        grid.clicked.connect(
            lambda: self.set_view(False)
        )

        list_button = QPushButton()

        list_button.setIcon(icon("list"))
        list_button.setObjectName("toolButton")
        list_button.setToolTip("List view")

        list_button.clicked.connect(
            lambda: self.set_view(True)
        )

        toolbar.addWidget(grid)
        toolbar.addWidget(list_button)

        self.size_slider = QSlider(Qt.Horizontal)

        self.size_slider.setRange(130, 230)
        self.size_slider.setValue(self.cover_width)
        self.size_slider.setFixedWidth(100)

        self.size_slider.valueChanged.connect(
            self.change_cover_size
        )

        toolbar.addWidget(self.size_slider)

        layout.addLayout(toolbar)
        bulk = QHBoxLayout()
        self.select_mode = QCheckBox('Multi-select')
        self.select_mode.toggled.connect(self.selection_mode_changed)
        bulk.addWidget(self.select_mode)
        for label, action in [('Favorite', 'favorite'), ('Unfavorite', 'unfavorite'), ('Complete', 'complete'), ('Remove', 'remove')]:
            button = QPushButton(label)
            button.clicked.connect(lambda checked=False, a=action: self.bulk_action(a))
            bulk.addWidget(button)
        bulk.addStretch()
        layout.addLayout(bulk)

        layout.addWidget(self.separator())

        self.library_scroll = QScrollArea()

        self.library_scroll.setWidgetResizable(True)

        self.library_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        host = QWidget()

        self.library_grid = QGridLayout(host)

        self.library_grid.setContentsMargins(
            0, 0, 0, 0
        )

        self.library_grid.setSpacing(18)

        self.library_grid.setAlignment(
            Qt.AlignTop | Qt.AlignLeft
        )

        self.library_scroll.setWidget(host)

        layout.addWidget(self.library_scroll, 1)

        return page

    # -----------------------------------------
    # NAVIGATION
    # -----------------------------------------

    def navigate(self, section):

        if section == "Settings":
            self.open_settings()
            return

        self.selected_ids.clear()
        self.current_section = section
        self.collection_id = None

        self.sidebar.set_active(section)
        self.top_title.setText(section)

        if section == "Home":

            self.stack.setCurrentWidget(
                self.home_page
            )

            self.refresh_home()

        else:

            self.stack.setCurrentWidget(
                self.library_page
            )

            self.library_title.setText(section)

            self.search.clear()

            self.refresh_library()

    def search_from_home(self):

        query = self.home_search.text()

        self.navigate("All Manga")

        self.search.setText(query)
        self.search.setFocus()

    # -----------------------------------------
    # IMPORT MANGA
    # -----------------------------------------

    def import_manga(self):
        if self.import_worker is not None:
            return

        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Add Manga",
            "",
            "Manga Archives (*.cbz *.zip)"
        )

        self.import_paths(paths)

    def import_paths(self, paths):
        if not paths or self.import_worker is not None:
            return
        existing = [row['path'] for row in storage.all_manga()]
        def prepare():
            known = {str(Path(p).resolve()) for p in existing}
            candidates = discover_archives(paths)
            pending = [p for p in candidates if p not in known]
            if not pending:
                return [], [], len(candidates)
            hashes = set()
            for path in existing:
                try:
                    hashes.add(fingerprint(path))
                except (OSError, ValueError):
                    pass
            ready, errors, duplicates = [], [], len(candidates) - len(pending)
            for path in pending:
                try:
                    digest = fingerprint(path)
                    if digest in hashes:
                        duplicates += 1
                        continue
                    _, count = read_cover(path)
                    title = Path(path).stem
                    series = re.sub(r"(?i)[\s._-]*(?:vol(?:ume)?|v|ch(?:apter)?)[\s._-]*\d+.*$", "", title).strip()
                    ready.append((path, title, count, series or title))
                    hashes.add(digest)
                except Exception as exc:
                    errors.append(f"{Path(path).name}: {exc}")
            return ready, errors, duplicates
        self.import_worker = Worker(prepare)
        self.import_worker.signals.result.connect(self.finish_import, Qt.QueuedConnection)
        self.import_worker.signals.error.connect(self.import_error, Qt.QueuedConnection)
        self.import_progress.show()
        self.statusBar().showMessage('Validating and fingerprinting manga…')
        QThreadPool.globalInstance().start(self.import_worker)

    @Slot(object)
    def finish_import(self, result):
        self.import_worker = None
        self.import_progress.hide()
        ready, errors, duplicates = result
        added = 0
        for args in ready:
            try:
                if storage.add_manga(*args): added += 1
                else: duplicates += 1
            except Exception as exc:
                errors.append(str(exc))
        self.refresh_all()
        self.statusBar().showMessage(f'Import complete — {added} added · {duplicates} duplicates', 8000)
        if errors:
            QMessageBox.warning(self, 'Import errors', '\n'.join(errors[:20]))

    @Slot(str)
    def import_error(self, error):
        self.import_worker = None
        self.import_progress.hide()
        self.statusBar().showMessage("Import failed", 8000)
        QMessageBox.warning(self, 'Import failed', error)

    # -----------------------------------------
    # REFRESH UI
    # -----------------------------------------

    def refresh_all(self):

        rows = storage.all_manga()

        self.sidebar.update_counts({
            "All Manga": len(rows),

            "Series": len({
                row["series"] or row["title"]
                for row in rows
            }),

            "Continue Reading": sum(
                bool(row["started"])
                and not row["completed"]
                for row in rows
            ),

            "Unread": sum(
                not row["started"]
                and not row["completed"]
                for row in rows
            ),

            "Completed": sum(
                row["completed"]
                for row in rows
            ),

            "Favorites": sum(
                row["favorite"]
                for row in rows
            ),
        })

        self.sidebar.update_collections(
            storage.get_collections()
        )

        self.refresh_home()
        self.refresh_library()

    def refresh_home(self):

        rows = storage.all_manga()

        self.stat_values["volumes"].setText(
            str(len(rows))
        )

        self.stat_values["series"].setText(
            str(len({
                row["series"] or row["title"]
                for row in rows
            }))
        )

        self.stat_values["completed"].setText(
            str(sum(
                row["completed"]
                for row in rows
            ))
        )

        pages = sum(
            row["page_count"]
            if row["completed"]
            else row["current_page"] + 1
            if row["started"]
            else 0
            for row in rows
        )

        self.stat_values["pages"].setText(
            str(pages)
        )

        self.clear_layout(
            self.recent_layout
        )

        if not rows:

            empty = EmptyState("Your manga library awaits", "Add a CBZ archive to start reading.", "Add Manga", self.import_manga)
            self.recent_layout.addWidget(empty)

        for manga in rows[:20]:

            card = self.make_card(manga, 165)

            self.recent_layout.addWidget(card)

        self.recent_layout.addStretch()

    def refresh_library(self):

        if not hasattr(self, "library_grid"):
            return

        if self.current_section in ("Home", "Settings"):
            return

        self.clear_layout(
            self.library_grid
        )

        rows = list(storage.all_manga())

        section = self.current_section

        if section == "Continue Reading":

            rows = [
                row for row in rows
                if row["started"]
                and not row["completed"]
            ]

        elif section == "Unread":

            rows = [
                row for row in rows
                if not row["started"]
                and not row["completed"]
            ]

        elif section == "Completed":

            rows = [
                row for row in rows
                if row["completed"]
            ]

        elif section == "Favorites":

            rows = [
                row for row in rows
                if row["favorite"]
            ]

        elif self.collection_id is not None:

            rows = list(
                storage.collection_manga(
                    self.collection_id
                )
            )

        query = self.search.text().lower().strip()

        if query:

            rows = [
                row for row in rows
                if query in " ".join([
                    row["title"],
                    row["series"],
                    row["author"],
                    row["tags"]
                ]).lower()
            ]

        sort_index = self.sort.currentIndex()

        keys = [
            lambda row: row["title"].lower(),
            lambda row: (row["added_at"], row["id"]),
            lambda row: row["page_count"],
            lambda row: (
                row["current_page"]
                / max(1, row["page_count"])
            )
        ]

        reverse = self.reverse_sort.isChecked()

        if sort_index == 1:
            reverse = not reverse

        rows.sort(
            key=keys[sort_index],
            reverse=reverse
        )

        if section == "Series":

            self.show_series(rows)
            return

        self.library_count.setText(
            f"{len(rows)} titles"
        )

        if not rows:

            if query:
                empty = EmptyState("No matching manga", "Try another title, series, author or tag.", "Clear search", self.search.clear)
            elif section == "All Manga":
                empty = EmptyState("No manga yet", "Import a CBZ archive to build your library.", "Add Manga", self.import_manga)
            else:
                empty = EmptyState("Nothing here yet", "Manga matching this section will appear here.", "Browse library", lambda: self.navigate("All Manga"))
            self.library_grid.addWidget(empty, 0, 0)

            return

        if self.list_mode:

            for index, manga in enumerate(rows):

                self.library_grid.addWidget(
                    self.selection_wrapper(self.create_list_item(manga), manga),
                    index,
                    0
                )

        else:

            available = (
                self.library_scroll.viewport().width()
            )

            columns = max(
                1,
                (available + 18)
                // (self.cover_width + 18)
            )

            for index, manga in enumerate(rows):

                card = self.make_card(
                    manga,
                    self.cover_width
                )

                self.library_grid.addWidget(
                    self.selection_wrapper(card, manga),
                    index // columns,
                    index % columns
                )

    # -----------------------------------------
    # MANGA COMPONENTS
    # -----------------------------------------

    def selection_mode_changed(self, enabled):
        self.selected_ids.clear()
        self.refresh_library()

    def selection_wrapper(self, widget, manga):
        if not self.select_mode.isChecked():
            return widget
        host = QWidget()
        layout = QVBoxLayout(host)
        layout.setContentsMargins(0, 0, 0, 0)
        check = QCheckBox('Select')
        mid = manga['id']
        check.setChecked(mid in self.selected_ids)
        check.toggled.connect(lambda value: self.selected_ids.add(mid) if value else self.selected_ids.discard(mid))
        layout.addWidget(check)
        layout.addWidget(widget)
        return host

    def bulk_action(self, action):
        ids = set(self.selected_ids)
        if not ids:
            return
        if action == 'remove' and QMessageBox.question(self, 'Remove manga', f'Remove {len(ids)} selected entries? Original files are not deleted.') != QMessageBox.Yes:
            return
        for mid in ids:
            if action == 'remove': storage.remove_manga(mid)
            elif action == 'complete': storage.set_completed(mid, True)
            else:
                with storage.connect() as con:
                    con.execute('UPDATE manga SET favorite=? WHERE id=?', (int(action == 'favorite'), mid))
        self.selected_ids.clear()
        self.refresh_all()

    def make_card(self, manga, width):

        card = MangaCard(manga, width)

        card.read_requested.connect(
            self.open_reader
        )

        card.favorite_requested.connect(
            self.toggle_favorite
        )

        card.details_requested.connect(
            self.edit_manga
        )

        card.remove_requested.connect(
            self.remove_manga
        )

        card.complete_requested.connect(
            self.toggle_completed
        )

        card.reset_requested.connect(
            self.reset_manga
        )

        card.collection_requested.connect(
            self.add_to_collection
        )

        return card

    def create_list_item(self, manga):

        row = QFrame()

        row.setObjectName("statCard")

        layout = QHBoxLayout(row)

        title = QLabel(manga["title"])

        title.setStyleSheet(
            "background:transparent;font-weight:600;"
        )

        details = QLabel(
            f"{manga['page_count']} pages"
        )

        details.setObjectName("statDescription")

        read = QPushButton("Read")

        read.setObjectName("primaryButton")

        read.clicked.connect(
            lambda: self.open_reader(manga["id"])
        )

        favorite = QPushButton()

        favorite.setIcon(
            icon(
                "heart",
                "#E9433D"
                if manga["favorite"]
                else "#666666"
            )
        )

        favorite.clicked.connect(
            lambda: self.toggle_favorite(manga["id"])
        )

        edit = QPushButton("Details")

        edit.clicked.connect(
            lambda: self.edit_manga(manga["id"])
        )

        layout.addWidget(title, 1)
        layout.addWidget(details)
        layout.addWidget(favorite)
        layout.addWidget(edit)
        layout.addWidget(read)

        return row

    def show_series(self, rows):

        groups = {}

        for manga in rows:

            name = manga["series"] or manga["title"]

            groups.setdefault(name, []).append(manga)

        self.library_count.setText(
            f"{len(groups)} series"
        )

        for index, (name, volumes) in enumerate(
            groups.items()
        ):

            button = QPushButton(
                f"{name} — {len(volumes)} volumes"
            )

            button.setIcon(icon("layers"))
            button.setObjectName("toolButton")

            button.clicked.connect(
                lambda checked=False, n=name:
                    self.open_series(n)
            )

            self.library_grid.addWidget(
                button,
                index,
                0
            )

    def open_series(self, name):

        self.navigate("All Manga")
        self.search.setText(name)

    # -----------------------------------------
    # READER
    # -----------------------------------------

    def open_reader(self, manga_id):

        manga = storage.get_manga(manga_id)

        if manga is None:
            return

        if not Path(manga["path"]).exists():

            replacement, _ = QFileDialog.getOpenFileName(self, "Locate missing manga", "", "Manga Archives (*.cbz *.zip)")
            if not replacement:
                return
            try:
                _, count = read_cover(replacement)
                if count != manga["page_count"]:
                    raise ValueError("Replacement must have the same page count to preserve bookmarks and progress.")
                with storage.connect() as con:
                    con.execute("UPDATE manga SET path=? WHERE id=?", (replacement, manga_id))
                manga = storage.get_manga(manga_id)
            except Exception as error:
                QMessageBox.warning(self, "Relink failed", str(error))
                return

        try:

            reader = ReaderDialog(manga, self)

            storage.record_open(manga_id)
            reader.exec()

        except Exception as error:

            QMessageBox.warning(
                self,
                "Reader error",
                str(error)
            )

        self.refresh_all()

    # -----------------------------------------
    # LIBRARY ACTIONS
    # -----------------------------------------

    def toggle_favorite(self, manga_id):

        storage.toggle_favorite(manga_id)
        self.refresh_all()

    def toggle_completed(self, manga_id):

        manga = storage.get_manga(manga_id)

        storage.set_completed(
            manga_id,
            not manga["completed"]
        )

        self.refresh_all()

    def reset_manga(self, manga_id):

        storage.reset_progress(manga_id)
        self.refresh_all()

    def remove_manga(self, manga_id):

        answer = QMessageBox.question(
            self,
            "Remove manga",
            "Remove this manga from the library?\n\n"
            "The original CBZ file will not be deleted."
        )

        if answer == QMessageBox.Yes:

            storage.remove_manga(manga_id)

            self.refresh_all()

    def edit_manga(self, manga_id):

        manga = storage.get_manga(manga_id)

        dialog = QDialog(self)

        dialog.setWindowTitle("Manga information")
        dialog.setMinimumWidth(420)

        layout = QFormLayout(dialog)

        title = QLineEdit(manga["title"])
        series = QLineEdit(manga["series"])
        author = QLineEdit(manga["author"])
        tags = QLineEdit(manga["tags"])

        layout.addRow("Title", title)
        layout.addRow("Series", series)
        layout.addRow("Author", author)
        layout.addRow("Tags", tags)
        cover_state = [manga['custom_cover']]
        cover_label = QLabel("Custom cover" if cover_state[0] else "Archive cover")
        choose_cover = QPushButton("Choose cover…")
        reset_cover = QPushButton("Reset cover")
        def choose():
            path, _ = QFileDialog.getOpenFileName(dialog, "Choose cover", "", "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
            if path:
                try:
                    cover_state[0] = encode_cover(path)
                    cover_label.setText("Custom cover selected")
                except Exception as exc:
                    QMessageBox.warning(dialog, "Invalid cover", str(exc))
        def reset():
            cover_state[0] = None
            cover_label.setText("Archive cover")
        choose_cover.clicked.connect(choose)
        reset_cover.clicked.connect(reset)
        layout.addRow(cover_label)
        layout.addRow(choose_cover, reset_cover)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Save
            | QDialogButtonBox.Cancel
        )

        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        layout.addRow(buttons)

        if dialog.exec() == QDialog.Accepted:

            storage.set_custom_cover(manga_id, cover_state[0])
            storage.update_metadata(
                manga_id,
                title.text().strip() or manga["title"],
                series.text().strip(),
                author.text().strip(),
                tags.text().strip()
            )

            self.refresh_all()

    # -----------------------------------------
    # COLLECTIONS
    # -----------------------------------------

    def create_collection(self):

        name, accepted = QInputDialog.getText(
            self,
            "Create collection",
            "Collection name:"
        )

        if accepted and name.strip():

            storage.create_collection(
                name.strip()
            )

            self.refresh_all()

    def open_collection(self, collection_id):

        self.sidebar.set_active("All Manga")

        self.current_section = "Collection"
        self.collection_id = collection_id

        name = next(
            (
                row["name"]
                for row in storage.get_collections()
                if row["id"] == collection_id
            ),
            "Collection"
        )

        self.stack.setCurrentWidget(
            self.library_page
        )

        self.library_title.setText(name)
        self.top_title.setText(name)

        self.search.clear()

        self.refresh_library()

    def add_to_collection(self, manga_id):

        collections = storage.get_collections()

        if not collections:

            self.create_collection()

            collections = storage.get_collections()

        if not collections:
            return

        names = [
            row["name"]
            for row in collections
        ]

        name, accepted = QInputDialog.getItem(
            self,
            "Add to collection",
            "Choose collection:",
            names,
            0,
            False
        )

        if accepted:

            collection_id = next(
                row["id"]
                for row in collections
                if row["name"] == name
            )

            storage.add_to_collection(
                collection_id,
                manga_id
            )

            self.refresh_all()

    # -----------------------------------------
    # SETTINGS
    # -----------------------------------------

    def apply_theme(self):
        self.dark_mode = is_dark(self.settings)
        accent = ACCENTS.get(self.settings.value("appearance/accent", "Red"), ACCENTS["Red"])
        css = DARK_THEME if self.dark_mode else LIGHT_THEME
        size = self.settings.value("appearance/font_size", 13, type=int)
        self.setStyleSheet(css.replace("#E9433D", accent).replace("#D93631", accent).replace("font-size: 13px;", f"font-size: {size}px;"))

    def toggle_theme(self):
        self.settings.setValue("appearance/theme", "Light" if self.dark_mode else "Dark")
        self.apply_theme()

    def open_settings(self):
        if self.current_section == "Settings":
            return
        self.settings_return_section = self.current_section
        self.settings_return_collection = self.collection_id
        if self.settings_page is not None:
            self.stack.removeWidget(self.settings_page)
            self.settings_page.deleteLater()
        self.settings_page = SettingsPage(self)
        self.settings_page.saved.connect(self.apply_saved_settings)
        self.settings_page.cancelled.connect(self.close_settings_page)
        self.stack.addWidget(self.settings_page)
        self.current_section = "Settings"
        self.sidebar.set_active("Settings")
        self.top_title.setText("Settings")
        self.stack.setCurrentWidget(self.settings_page)

    def apply_saved_settings(self):
        self.apply_theme()
        self.load_library_preferences()
        self.create_shortcuts()
        self.refresh_all()
        self.close_settings_page()

    def close_settings_page(self):
        if self.settings_return_section == "Collection" and self.settings_return_collection is not None:
            self.open_collection(self.settings_return_collection)
        else:
            self.navigate(self.settings_return_section)

    def load_library_preferences(self):
        self.cover_width = max(130, min(230, self.settings.value("library/cover_width",165,type=int)))
        self.list_mode = self.settings.value("library/list_mode",False,type=bool)
        self.size_slider.setValue(self.cover_width)
        self.sort.setCurrentText(self.settings.value("library/sort_name","Title"))
        self.reverse_sort.setChecked(self.settings.value("library/reverse",False,type=bool))
        self.change_sort_direction()

    def save_sort(self, *_):
        self.settings.setValue("library/sort_name",self.sort.currentText())
        self.refresh_library()

    def closeEvent(self,event):
        if self.import_worker is not None:
            QMessageBox.information(self, "Import running", "Wait for the current import to finish.")
            event.ignore()
            return
        if self.settings.value("general/remember_size",True,type=bool):
            self.settings.setValue("general/geometry",self.saveGeometry())
        super().closeEvent(event)

    # -----------------------------------------
    # UTILITY METHODS
    # -----------------------------------------

    def change_sort_direction(self):

        self.settings.setValue("library/reverse", self.reverse_sort.isChecked())

        self.reverse_sort.setText(
            "↓"
            if self.reverse_sort.isChecked()
            else "↑"
        )

        self.refresh_library()

    def change_cover_size(self, value):

        self.cover_width = value
        self.settings.setValue("library/cover_width", value)

        self.resize_timer.start(150)

    def set_view(self, list_mode):

        self.list_mode = list_mode
        self.settings.setValue("library/list_mode", list_mode)

        self.refresh_library()

    def create_shortcuts(self):

        for action in getattr(self, "library_actions", []):
            self.removeAction(action)
            action.deleteLater()
        self.library_actions = []
        shortcuts = [
            (self.settings.value("keys/import", "Ctrl+O"), self.import_manga),
            (self.settings.value("keys/search", "Ctrl+F"), self.focus_search),
            (self.settings.value("keys/home", "Ctrl+H"), lambda: self.navigate("Home")),
            (self.settings.value("keys/library", "Ctrl+L"), lambda: self.navigate("All Manga")),
        ]

        for key, callback in shortcuts:

            action = QAction(self)

            action.setShortcut(
                QKeySequence(key)
            )

            action.triggered.connect(callback)

            self.addAction(action)
            self.library_actions.append(action)

    def focus_search(self):

        if self.current_section == "Settings":
            self.navigate("All Manga")

        if self.current_section == "Home":
            self.home_search.setFocus()
        else:
            self.search.setFocus()

    def separator(self):

        line = QFrame()

        line.setFrameShape(QFrame.HLine)

        line.setStyleSheet(
            "color:#DEDDD8;"
        )

        return line

    def clear_layout(self, layout):

        while layout.count():

            item = layout.takeAt(0)

            if item.widget():

                item.widget().hide()
                item.widget().deleteLater()

    def resizeEvent(self, event):

        super().resizeEvent(event)

        if hasattr(self, "resize_timer"):

            self.resize_timer.start(150)

    def show_reading_history(self):
        from PySide6.QtWidgets import QListWidget, QListWidgetItem
        dialog = QDialog(self)
        dialog.setWindowTitle('Reading history')
        dialog.resize(650, 420)
        layout = QVBoxLayout(dialog)
        listing = QListWidget()
        for row in storage.reading_history():
            item = QListWidgetItem(f"{row['title']} — Page {row['current_page']+1} / {row['page_count']} — {row['last_opened']} UTC")
            item.setData(Qt.ItemDataRole.UserRole, row['id'])
            listing.addItem(item)
        if not listing.count():
            layout.addWidget(QLabel('No reading history yet.'))
        layout.addWidget(listing)
        button = QPushButton('Open selected manga')
        layout.addWidget(button)
        selected = []
        def choose(item):
            if item is not None:
                selected.append(item.data(Qt.ItemDataRole.UserRole))
                dialog.accept()
        listing.itemActivated.connect(choose)
        button.clicked.connect(lambda: choose(listing.currentItem()))
        dialog.exec()
        if selected:
            self.open_reader(selected[0])

    def library_folders(self):
        return self.settings.value("library/folders", [], type=list)

    def scan_folders(self):
        if self.settings.value("library/auto_scan", False, type=bool):
            self.import_paths(self.library_folders())

    def manage_folders(self):
        from PySide6.QtWidgets import QListWidget
        dialog = QDialog(self)
        dialog.setWindowTitle("Library folders")
        layout = QVBoxLayout(dialog)
        folders = QListWidget()
        folders.addItems(self.library_folders())
        layout.addWidget(folders)
        auto = QCheckBox("Scan at startup and every five minutes")
        auto.setChecked(self.settings.value("library/auto_scan", False, type=bool))
        layout.addWidget(auto)
        add = QPushButton("Register folder")
        remove = QPushButton("Remove selected folder")
        once = QPushButton("Import folder once")
        def register():
            path = QFileDialog.getExistingDirectory(dialog, "Register library folder")
            if path and path not in [folders.item(i).text() for i in range(folders.count())]:
                folders.addItem(path)
        def remove_selected():
            if folders.currentRow() >= 0:
                folders.takeItem(folders.currentRow())
        def import_once():
            path = QFileDialog.getExistingDirectory(dialog, "Import folder")
            if path:
                self.import_paths([path])
        add.clicked.connect(register)
        remove.clicked.connect(remove_selected)
        once.clicked.connect(import_once)
        for button in (add, remove, once):
            layout.addWidget(button)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.Accepted:
            paths = [folders.item(i).text() for i in range(folders.count())]
            self.settings.setValue("library/folders", paths)
            self.settings.setValue("library/auto_scan", auto.isChecked())
            self.import_paths(paths)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() and any(u.isLocalFile() for u in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        if self.import_worker is not None:
            self.statusBar().showMessage("Import already running; try again shortly", 5000)
            return
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        if paths:
            self.import_paths(paths)
            event.acceptProposedAction()
