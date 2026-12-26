"""SQL for setting."""


def get(conn, key, default=""):
    row = conn.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def set(conn, key, value):  # noqa: A001
    conn.execute("INSERT INTO setting(key, value) VALUES(?,?) "
                 "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
