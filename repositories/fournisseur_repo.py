"""SQL for supplier."""
from database.db import like, row_to_dict, rows_to_dicts


def get_all(conn):
    return rows_to_dicts(conn.execute("SELECT * FROM supplier ORDER BY name COLLATE NOCASE"))


def search(conn, texte):
    t = like(texte)
    return rows_to_dicts(conn.execute(
        "SELECT * FROM supplier WHERE name LIKE ? ESCAPE '\\' OR phone LIKE ? ESCAPE '\\' "
        "ORDER BY name COLLATE NOCASE", (t, t)))


def get(conn, fournisseur_id):
    return row_to_dict(conn.execute("SELECT * FROM supplier WHERE id=?", (fournisseur_id,)).fetchone())


def insert(conn, name, phone, address):
    return conn.execute("INSERT INTO supplier(name, phone, address) VALUES(?,?,?)", (name, phone, address)).lastrowid


def update(conn, fournisseur_id, name, phone, address):
    conn.execute("UPDATE supplier SET name=?, phone=?, address=? WHERE id=?", (name, phone, address, fournisseur_id))


def delete(conn, fournisseur_id):
    conn.execute("DELETE FROM supplier WHERE id=?", (fournisseur_id,))


def has_purchases(conn, fournisseur_id):
    return conn.execute("SELECT 1 FROM purchase WHERE supplier_id=? LIMIT 1", (fournisseur_id,)).fetchone() is not None
