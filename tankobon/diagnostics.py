"""Local diagnostic report; no network access or library content."""
import platform
import sys
from .version import APP_NAME, VERSION, MILESTONE


def report():
    import PySide6
    from PySide6.QtCore import qVersion
    from PIL import __version__ as pillow_version
    import sqlite3
    return '\n'.join((
        f'{APP_NAME} {VERSION} (Milestone {MILESTONE})',
        f'Python: {platform.python_version()}',
        f'PySide6: {PySide6.__version__}',
        f'Qt: {qVersion()}',
        f'Pillow: {pillow_version}',
        f'SQLite: {sqlite3.sqlite_version}',
        f'System: {platform.system()} {platform.release()}',
        f'Architecture: {platform.machine()}',
        f'Packaged: {bool(getattr(sys, "frozen", False))}',
    ))
