
from ..storage import connect


def init_bookmarks():

    with connect() as con:

        con.execute("""
            CREATE TABLE IF NOT EXISTS bookmarks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                manga_id INTEGER NOT NULL,
                page_index INTEGER NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(manga_id, page_index)
            )
        """)


def add_bookmark(manga_id, page_index, note=""):

    with connect() as con:

        con.execute("""
            INSERT INTO bookmarks (
                manga_id,
                page_index,
                note
            )
            VALUES (?, ?, ?)

            ON CONFLICT(manga_id, page_index)
            DO UPDATE SET note = excluded.note

        """, (
            manga_id,
            page_index,
            note
        ))


def get_bookmarks(manga_id):

    with connect() as con:

        return con.execute("""
            SELECT *
            FROM bookmarks
            WHERE manga_id = ?
            ORDER BY page_index
        """, (
            manga_id,
        )).fetchall()


def has_bookmark(manga_id, page_index):

    with connect() as con:

        row = con.execute("""
            SELECT id
            FROM bookmarks
            WHERE manga_id = ?
            AND page_index = ?
        """, (
            manga_id,
            page_index
        )).fetchone()

        return row is not None


def remove_bookmark(manga_id, page_index):

    with connect() as con:

        con.execute("""
            DELETE FROM bookmarks
            WHERE manga_id = ?
            AND page_index = ?
        """, (
            manga_id,
            page_index
        ))


def remove_manga_bookmarks(manga_id):

    with connect() as con:

        con.execute("""
            DELETE FROM bookmarks
            WHERE manga_id = ?
        """, (
            manga_id,
        ))
