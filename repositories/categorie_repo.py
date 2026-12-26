"""SQL for category."""
from database.db import row_to_dict, rows_to_dicts


def get_all(conn):
    return rows_to_dicts(conn.execute("SELECT id, name, description FROM category ORDER BY name COLLATE NOCASE"))


def get(conn, categorie_id):
    return row_to_dict(conn.execute("SELECT id, name, description FROM category WHERE id=?", (categorie_id,)).fetchone())


def get_by_name(conn, name):
    return row_to_dict(conn.execute("SELECT id, name, description FROM category WHERE name=? COLLATE NOCASE", (name,)).fetchone())


def insert(conn, name, description):
    return conn.execute("INSERT INTO category(name, description) VALUES(?,?)", (name, description)).lastrowid


def update(conn, categorie_id, name, description):
    conn.execute("UPDATE category SET name=?, description=? WHERE id=?", (name, description, categorie_id))


def delete(conn, categorie_id):
    conn.execute("DELETE FROM category WHERE id=?", (categorie_id,))


def count_products(conn, categorie_id):
    return conn.execute("SELECT COUNT(*) FROM product WHERE category_id=?", (categorie_id,)).fetchone()[0]


def move_products(conn, source_id, target_id):
    conn.execute("UPDATE product SET category_id=? WHERE category_id=?", (target_id, source_id))
