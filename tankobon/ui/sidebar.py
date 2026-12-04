
from PySide6.QtCore import Signal, QSize
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QButtonGroup,
)

from .icons import icon


class Sidebar(QFrame):

    navigation_requested = Signal(str)
    import_requested = Signal()
    settings_requested = Signal()
    collection_requested = Signal()
    collection_selected = Signal(int)

    def __init__(self):

        super().__init__()

        self.setObjectName("sidebar")
        self.setFixedWidth(240)

        self.buttons = {}

        self.build_ui()

    def build_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(10, 14, 10, 12)
        layout.setSpacing(3)

        add = QPushButton("Add Manga")

        add.setObjectName("primaryButton")

        add.setIcon(
            icon("plus", "#FFFFFF", 20)
        )

        add.clicked.connect(
            self.import_requested.emit
        )

        layout.addWidget(add)

        layout.addSpacing(14)

        library = QLabel("LIBRARY")

        library.setObjectName("sectionLabel")

        layout.addWidget(library)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)

        items = [
            ("Home", "home"),
            ("All Manga", "books"),
            ("Series", "layers"),
            ("Continue Reading", "book"),
            ("Unread", "circle"),
            ("Completed", "check"),
            ("Favorites", "heart"),
        ]

        for name, icon_name in items:

            button = QPushButton(name)

            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setIcon(icon(icon_name))
            button.setIconSize(QSize(19, 19))

            button.clicked.connect(
                lambda checked=False, n=name:
                    self.navigation_requested.emit(n)
            )

            self.group.addButton(button)
            self.buttons[name] = button

            layout.addWidget(button)

        layout.addSpacing(18)

        collection_header = QHBoxLayout()

        collection_title = QLabel("COLLECTIONS")

        collection_title.setObjectName(
            "sectionLabel"
        )

        plus = QPushButton()

        plus.setIcon(icon("plus", size=16))

        plus.clicked.connect(
            self.collection_requested.emit
        )

        collection_header.addWidget(collection_title)
        collection_header.addStretch()
        collection_header.addWidget(plus)

        layout.addLayout(collection_header)

        create = QPushButton("Create a collection")

        create.setObjectName("navButton")

        create.setIcon(icon("folder"))

        create.clicked.connect(
            self.collection_requested.emit
        )

        layout.addWidget(create)

        self.collections_layout = QVBoxLayout()

        layout.addLayout(
            self.collections_layout
        )

        layout.addStretch()

        settings = QPushButton("Settings")

        settings.setObjectName("navButton")

        settings.setIcon(icon("settings"))
        settings.setCheckable(True)
        self.group.addButton(settings)
        self.buttons["Settings"] = settings

        settings.clicked.connect(
            self.settings_requested.emit
        )

        layout.addWidget(settings)

        self.buttons["Home"].setChecked(True)

    def set_active(self, name):

        if name in self.buttons:
            self.buttons[name].setChecked(True)

    def update_counts(self, counts):

        for name, count in counts.items():

            if name in self.buttons:

                self.buttons[name].setText(
                    f"{name}    {count}"
                )

    def update_collections(self, collections):

        while self.collections_layout.count():

            item = self.collections_layout.takeAt(0)

            if item.widget():
                item.widget().deleteLater()

        for collection in collections:

            button = QPushButton(
                collection["name"]
            )

            button.setObjectName("navButton")
            button.setIcon(icon("folder"))

            button.clicked.connect(
                lambda checked=False,
                cid=collection["id"]:
                    self.collection_selected.emit(cid)
            )

            self.collections_layout.addWidget(button)
