
from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer


PATHS = {
    "home": """
        <path d="M3 10l9-7 9 7v10H3z"/>
        <path d="M9 20v-7h6v7"/>
    """,

    "books": """
        <rect x="3" y="4" width="4" height="16" rx="1"/>
        <rect x="9" y="4" width="4" height="16" rx="1"/>
        <path d="M16 4l4-1 4 16-4 1z"/>
    """,

    "layers": """
        <path d="M12 3l10 5-10 5L2 8z"/>
        <path d="M2 12l10 5 10-5"/>
        <path d="M2 16l10 5 10-5"/>
    """,

    "book": """
        <path d="M12 5v16"/>
        <path d="M12 5C8 2 4 3 2 4v15c4-2 7-1 10 2"/>
        <path d="M12 5c4-3 8-2 10-1v15c-4-2-7-1-10 2"/>
    """,

    "circle": """
        <circle cx="12" cy="12" r="9"/>
    """,

    "check": """
        <circle cx="12" cy="12" r="9"/>
        <path d="M8 12l3 3 5-6"/>
    """,

    "heart": """
        <path d="M20.8 5.6a5.5 5.5 0 0 0-7.8 0L12 6.7
        10.9 5.6a5.5 5.5 0 0 0-7.8 7.8L12 22l8.8-8.6
        a5.5 5.5 0 0 0 0-7.8z"/>
    """,

    "plus": """
        <path d="M12 5v14M5 12h14"/>
    """,

    "search": """
        <circle cx="10.5" cy="10.5" r="6.5"/>
        <path d="M16 16l5 5"/>
    """,

    "grid": """
        <rect x="3" y="3" width="7" height="7" rx="1"/>
        <rect x="14" y="3" width="7" height="7" rx="1"/>
        <rect x="3" y="14" width="7" height="7" rx="1"/>
        <rect x="14" y="14" width="7" height="7" rx="1"/>
    """,

    "list": """
        <path d="M8 5h13M8 12h13M8 19h13"/>
        <path d="M3 5h1M3 12h1M3 19h1"/>
    """,

    "folder": """
        <path d="M3 5h7l2 3h9v12H3z"/>
        <path d="M12 11v6M9 14h6"/>
    """,

    "sun": """
        <circle cx="12" cy="12" r="4"/>
        <path d="M12 2v2M12 20v2M2 12h2M20 12h2
        M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2"/>
    """,

    "settings": """
        <circle cx="12" cy="12" r="3"/>
        <path d="M10 2h4l1 4 3 1 4 3v4l-4 1-2 3
        -2 4h-4l-1-4-3-1-4-3v-4l4-1 2-3z"/>
    """,

    "chevron": """
        <path d="M9 5l7 7-7 7"/>
    """,

    "play": """
        <path d="M8 4l13 8-13 8z"/>
    """,

    "info": """
        <circle cx="12" cy="12" r="9"/>
        <path d="M12 11v6M12 7h.01"/>
    """,
}


def icon(name, color="#666666", size=20):

    path = PATHS.get(name, PATHS["circle"])

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="{size}"
         height="{size}"
         viewBox="0 0 24 24"
         fill="none"
         stroke="{color}"
         stroke-width="1.7"
         stroke-linecap="round"
         stroke-linejoin="round">
        {path}
    </svg>
    """

    renderer = QSvgRenderer(
        QByteArray(svg.encode("utf-8"))
    )

    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()

    return QIcon(pixmap)
