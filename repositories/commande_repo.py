"""SQL for sales_order and order_line."""
from database.db import like, row_to_dict, rows_to_dicts

_SELECT = ("SELECT o.*, c.name AS customer_name, "
           "(SELECT COUNT(*) FROM order_line l WHERE l.order_id = o.id) AS nb_lignes "
           "FROM sales_order o JOIN customer c ON c.id = o.customer_id")


def insert(conn, customer_id, user_id):
    return conn.execute("INSERT INTO sales_order(customer_id, user_id) VALUES(?,?)", (customer_id, user_id)).lastrowid


def get(conn, commande_id):
    return row_to_dict(conn.execute(_SELECT + " WHERE o.id=?", (commande_id,)).fetchone())


def get_all(conn, statut=None, texte=""):
    where, params = [], []
    if statut:
        where.append("o.status = ?")
        params.append(statut)
    if texte and texte.strip():
        where.append("(c.name LIKE ? ESCAPE '\\' OR CAST(o.id AS TEXT) LIKE ? ESCAPE '\\')")
        params += [like(texte)] * 2
    sql = _SELECT + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY o.id DESC"
    return rows_to_dicts(conn.execute(sql, params))


def list_by_customer(conn, client_id):
    return rows_to_dicts(conn.execute(_SELECT + " WHERE o.customer_id=? ORDER BY o.id DESC", (client_id,)))


def set_status(conn, commande_id, status):
    conn.execute("UPDATE sales_order SET status=? WHERE id=?", (status, commande_id))


def lines(conn, commande_id):
    return rows_to_dicts(conn.execute(
        "SELECT l.*, p.name AS product_name, p.reference AS product_reference, "
        "l.quantity * l.unit_price AS line_total "
        "FROM order_line l JOIN product p ON p.id = l.product_id WHERE l.order_id=? ORDER BY l.id",
        (commande_id,)))


def lines_for_orders(conn, order_ids):
    """dict order_id -> list of lines (light)."""
    result = {oid: [] for oid in order_ids}
    ids = list(order_ids)
    for i in range(0, len(ids), 500):
        chunk = ids[i:i + 500]
        q = ",".join("?" * len(chunk))
        for r in conn.execute("SELECT * FROM order_line WHERE order_id IN (%s) ORDER BY id" % q, chunk):
            result[r["order_id"]].append(dict(r))
    return result


def line_get(conn, ligne_id):
    return row_to_dict(conn.execute("SELECT * FROM order_line WHERE id=?", (ligne_id,)).fetchone())


def line_by_product(conn, commande_id, produit_id):
    return row_to_dict(conn.execute("SELECT * FROM order_line WHERE order_id=? AND product_id=?",
                                    (commande_id, produit_id)).fetchone())


def line_insert(conn, commande_id, produit_id, quantite, unit_price, purchase_price, vat_rate):
    return conn.execute(
        "INSERT INTO order_line(order_id, product_id, quantity, unit_price, purchase_price, vat_rate) "
        "VALUES(?,?,?,?,?,?)", (commande_id, produit_id, quantite, unit_price, purchase_price, vat_rate)).lastrowid


def line_update_qty(conn, ligne_id, quantite):
    conn.execute("UPDATE order_line SET quantity=? WHERE id=?", (quantite, ligne_id))


def line_delete(conn, ligne_id):
    conn.execute("DELETE FROM order_line WHERE id=?", (ligne_id,))


def has_invoice(conn, commande_id):
    return conn.execute("SELECT 1 FROM invoice WHERE order_id=? LIMIT 1", (commande_id,)).fetchone() is not None
