"""SQL for purchase and purchase_line."""
from database.db import rows_to_dicts


def insert(conn, supplier_id, user_id, total):
    return conn.execute("INSERT INTO purchase(supplier_id, user_id, total) VALUES(?,?,?)",
                        (supplier_id, user_id, total)).lastrowid


def insert_line(conn, purchase_id, product_id, quantity, unit_price):
    conn.execute("INSERT INTO purchase_line(purchase_id, product_id, quantity, unit_price) VALUES(?,?,?,?)",
                 (purchase_id, product_id, quantity, unit_price))


def get_all(conn, fournisseur_id=None):
    sql = ("SELECT a.*, s.name AS supplier_name, u.username AS username, "
           "(SELECT COUNT(*) FROM purchase_line l WHERE l.purchase_id = a.id) AS nb_lignes "
           "FROM purchase a JOIN supplier s ON s.id = a.supplier_id LEFT JOIN app_user u ON u.id = a.user_id")
    params = []
    if fournisseur_id is not None:
        sql += " WHERE a.supplier_id = ?"
        params.append(fournisseur_id)
    return rows_to_dicts(conn.execute(sql + " ORDER BY a.id DESC", params))


def lines(conn, purchase_id):
    return rows_to_dicts(conn.execute(
        "SELECT l.*, p.name AS product_name, p.reference AS product_reference, "
        "l.quantity * l.unit_price AS line_total "
        "FROM purchase_line l JOIN product p ON p.id = l.product_id WHERE l.purchase_id=? ORDER BY l.id",
        (purchase_id,)))
