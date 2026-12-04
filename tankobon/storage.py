
import sqlite3

from pathlib import Path
from contextlib import contextmanager
from PySide6.QtCore import QStandardPaths


def app_data_dir():

    path = Path(
        QStandardPaths.writableLocation(
            QStandardPaths.AppDataLocation
        )
    )

    path.mkdir(parents=True, exist_ok=True)

    return path


DB_PATH = app_data_dir() / "tankobon.sqlite3"


@contextmanager
def connect():

    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row

    try:
        yield con
        con.commit()

    except Exception:
        con.rollback()
        raise

    finally:
        con.close()


def init_db():

    with connect() as con:

        con.execute("""
            CREATE TABLE IF NOT EXISTS manga (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                series TEXT NOT NULL DEFAULT '',
                page_count INTEGER NOT NULL DEFAULT 0,
                current_page INTEGER NOT NULL DEFAULT 0,
                added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        columns = {
            row["name"]
            for row in con.execute(
                "PRAGMA table_info(manga)"
            )
        }

        migrations = {
            "last_opened": "TEXT",
            "custom_cover": "BLOB",
            "favorite": "INTEGER NOT NULL DEFAULT 0",
            "completed": "INTEGER NOT NULL DEFAULT 0",
            "started": "INTEGER NOT NULL DEFAULT 0",
            "author": "TEXT NOT NULL DEFAULT ''",
            "tags": "TEXT NOT NULL DEFAULT ''",
        }

        for name, definition in migrations.items():

            if name not in columns:

                con.execute(
                    f"ALTER TABLE manga "
                    f"ADD COLUMN {name} {definition}"
                )

                if name == "started":
                    con.execute("""
                        UPDATE manga SET started = 1
                        WHERE current_page > 0
                    """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS collections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS collection_items (
                collection_id INTEGER NOT NULL,
                manga_id INTEGER NOT NULL,
                PRIMARY KEY(collection_id, manga_id)
            )
        """)


def add_manga(path, title, page_count, series=""):

    path = str(Path(path).resolve())

    with connect() as con:

        cursor = con.execute("""
            INSERT OR IGNORE INTO manga (
                path, title, series, page_count
            )
            VALUES (?, ?, ?, ?)
        """, (
            path,
            title,
            series or title,
            page_count
        ))

        return cursor.rowcount > 0


def all_manga():

    with connect() as con:

        return con.execute("""
            SELECT * FROM manga
            ORDER BY added_at DESC, id DESC
        """).fetchall()


def get_manga(manga_id):

    with connect() as con:

        return con.execute("""
            SELECT * FROM manga
            WHERE id = ?
        """, (manga_id,)).fetchone()


def update_progress(manga_id, page):

    with connect() as con:

        con.execute("""
            UPDATE manga
            SET current_page = ?, started = 1
            WHERE id = ?
        """, (page, manga_id))


def toggle_favorite(manga_id):

    with connect() as con:

        con.execute("""
            UPDATE manga
            SET favorite = 1 - favorite
            WHERE id = ?
        """, (manga_id,))


def set_completed(manga_id, completed=True):

    with connect() as con:

        con.execute("""
            UPDATE manga
            SET completed = ?
            WHERE id = ?
        """, (int(completed), manga_id))


def reset_progress(manga_id):

    with connect() as con:

        con.execute("""
            UPDATE manga
            SET current_page = 0,
                started = 0,
                completed = 0
            WHERE id = ?
        """, (manga_id,))


def remove_manga(manga_id):

    with connect() as con:
        if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='bookmarks'").fetchone():
            con.execute("DELETE FROM bookmarks WHERE manga_id = ?", (manga_id,))

        con.execute("""
            DELETE FROM collection_items
            WHERE manga_id = ?
        """, (manga_id,))

        con.execute("""
            DELETE FROM manga
            WHERE id = ?
        """, (manga_id,))


def update_metadata(
    manga_id,
    title,
    series,
    author,
    tags
):

    with connect() as con:

        con.execute("""
            UPDATE manga
            SET title = ?,
                series = ?,
                author = ?,
                tags = ?
            WHERE id = ?
        """, (
            title,
            series,
            author,
            tags,
            manga_id
        ))


def create_collection(name):

    with connect() as con:

        con.execute("""
            INSERT OR IGNORE INTO collections(name)
            VALUES (?)
        """, (name,))


def get_collections():

    with connect() as con:

        return con.execute("""
            SELECT * FROM collections
            ORDER BY name
        """).fetchall()


def add_to_collection(collection_id, manga_id):

    with connect() as con:

        con.execute("""
            INSERT OR IGNORE INTO collection_items
            VALUES (?, ?)
        """, (collection_id, manga_id))


def collection_manga(collection_id):

    with connect() as con:

        return con.execute("""
            SELECT manga.*
            FROM manga
            JOIN collection_items
                ON manga.id = collection_items.manga_id
            WHERE collection_items.collection_id = ?
        """, (collection_id,)).fetchall()


def record_open(manga_id):
    with connect() as con:
        con.execute("UPDATE manga SET last_opened = strftime('%Y-%m-%d %H:%M:%f', 'now') WHERE id=?", (manga_id,))


def reading_history():
    with connect() as con:
        return con.execute("SELECT * FROM manga WHERE last_opened IS NOT NULL ORDER BY last_opened DESC, id DESC").fetchall()


def set_custom_cover(manga_id, data):
    with connect() as con:
        con.execute("UPDATE manga SET custom_cover=? WHERE id=?", (data, manga_id))
