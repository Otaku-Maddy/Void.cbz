"""SQLite online backup and validated restore; no archive files are copied."""
import sqlite3
from pathlib import Path
from contextlib import closing

def validate(con):
    if con.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
        raise ValueError('Database integrity check failed.')
    required = {'manga': {'id','path','title','page_count','current_page','series','added_at','favorite','completed','started','author','tags'}, 'collections': {'id','name'}, 'collection_items': {'collection_id','manga_id'}}
    for table, columns in required.items():
        actual = {row[1] for row in con.execute(f'PRAGMA table_info({table})')}
        if not columns <= actual:
            raise ValueError('Not a compatible Void.cbz database: ' + table)

def copy_database(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination:
        raise ValueError('Choose a different database file.')
    with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)) as src:
        validate(src)
        with closing(sqlite3.connect(destination)) as dst:
            src.backup(dst)
            validate(dst)
