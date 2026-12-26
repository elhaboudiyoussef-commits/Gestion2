"""SQL for app_user."""
from database.db import row_to_dict, rows_to_dicts


def count(conn):
    return conn.execute("SELECT COUNT(*) FROM app_user").fetchone()[0]


def count_admins(conn):
    return conn.execute("SELECT COUNT(*) FROM app_user WHERE role='admin'").fetchone()[0]


def get_by_username(conn, username):
    return row_to_dict(conn.execute("SELECT * FROM app_user WHERE username=?", (username,)).fetchone())


def get_by_id(conn, user_id):
    return row_to_dict(conn.execute("SELECT * FROM app_user WHERE id=?", (user_id,)).fetchone())


def get_all(conn):
    return rows_to_dicts(conn.execute("SELECT id, username, role FROM app_user ORDER BY username COLLATE NOCASE"))


def insert(conn, username, password_hash, role):
    return conn.execute("INSERT INTO app_user(username, password_hash, role) VALUES(?,?,?)",
                        (username, password_hash, role)).lastrowid


def delete(conn, user_id):
    conn.execute("DELETE FROM app_user WHERE id=?", (user_id,))


def is_used(conn, user_id):
    for table in ("purchase", "sales_order", "payment", "stock_movement", "invoice"):
        if conn.execute("SELECT 1 FROM %s WHERE user_id=? LIMIT 1" % table, (user_id,)).fetchone():
            return True
    return False
