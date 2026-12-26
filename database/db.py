"""SQLite access: connections, transactions, schema init and migrations."""
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

from config import paths

SCHEMA_VERSION = 1

# version -> function(conn) that upgrades from version-1 to version.
# Version 1 is the schema in schema.sql. Add future migrations here.
MIGRATIONS = {}

_local = threading.local()


def connect(db_path=None):
    """Open a connection. DB path is read at call time (tests patch paths)."""
    path = Path(db_path) if db_path else Path(paths.DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def read():
    """Connection for read-only queries (closed afterwards)."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transaction():
    """BEGIN IMMEDIATE; commit on exit, rollback on exception. Not nestable."""
    if getattr(_local, "active", False):
        raise RuntimeError("Nested transaction() is forbidden.")
    conn = connect()
    _local.active = True
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
        except BaseException:
            try:
                conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        else:
            conn.execute("COMMIT")
    finally:
        _local.active = False
        conn.close()


def init_db():
    """Create the schema if needed and apply migrations."""
    conn = connect()
    try:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            sql = paths.resource_path("database/schema.sql").read_text(encoding="utf-8")
            conn.executescript(sql)
            version = 1
            conn.execute("PRAGMA user_version = 1")
        while version < SCHEMA_VERSION:
            version += 1
            conn.execute("BEGIN IMMEDIATE")
            try:
                MIGRATIONS[version](conn)
                conn.execute("PRAGMA user_version = %d" % version)
                conn.execute("COMMIT")
            except BaseException:
                conn.execute("ROLLBACK")
                raise
    finally:
        conn.close()


def row_to_dict(row):
    return dict(row) if row is not None else None


def rows_to_dicts(rows):
    return [dict(r) for r in rows]


def like(texte):
    """Escape a user string for LIKE ... ESCAPE '\\'."""
    t = (texte or "").strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return "%" + t + "%"
