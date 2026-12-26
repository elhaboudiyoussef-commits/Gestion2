"""SQL for customer."""
from database.db import like, row_to_dict, rows_to_dicts


def get_all(conn):
    return rows_to_dicts(conn.execute("SELECT * FROM customer ORDER BY name COLLATE NOCASE"))


def search(conn, texte):
    t = like(texte)
    return rows_to_dicts(conn.execute(
        "SELECT * FROM customer WHERE name LIKE ? ESCAPE '\\' OR phone LIKE ? ESCAPE '\\' "
        "OR email LIKE ? ESCAPE '\\' ORDER BY name COLLATE NOCASE", (t, t, t)))


def get(conn, client_id):
    return row_to_dict(conn.execute("SELECT * FROM customer WHERE id=?", (client_id,)).fetchone())


def insert(conn, name, phone, email, address):
    return conn.execute("INSERT INTO customer(name, phone, email, address) VALUES(?,?,?,?)",
                        (name, phone, email, address)).lastrowid


def update(conn, client_id, name, phone, email, address):
    conn.execute("UPDATE customer SET name=?, phone=?, email=?, address=? WHERE id=?",
                 (name, phone, email, address, client_id))


def delete(conn, client_id):
    conn.execute("DELETE FROM customer WHERE id=?", (client_id,))


def has_orders(conn, client_id):
    return conn.execute("SELECT 1 FROM sales_order WHERE customer_id=? LIMIT 1", (client_id,)).fetchone() is not None
