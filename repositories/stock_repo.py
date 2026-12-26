"""SQL for stock and stock_movement."""
from database.db import like, rows_to_dicts


def get_stock(conn, produit_id):
    row = conn.execute("SELECT stock FROM product WHERE id=?", (produit_id,)).fetchone()
    return row["stock"] if row else None


def adjust(conn, produit_id, delta):
    """Add delta to stock. Returns False if the result would be negative."""
    cur = conn.execute("UPDATE product SET stock = stock + ? WHERE id=? AND stock + ? >= 0",
                       (delta, produit_id, delta))
    return cur.rowcount == 1


def insert_movement(conn, produit_id, type_mouvement, quantite, motif, user_id):
    return conn.execute(
        "INSERT INTO stock_movement(product_id, type, quantity, reason, user_id) VALUES(?,?,?,?,?)",
        (produit_id, type_mouvement, quantite, motif, user_id)).lastrowid


def movements(conn, produit_id=None, type_mouvement=None, texte=""):
    where, params = [], []
    if produit_id is not None:
        where.append("m.product_id = ?")
        params.append(produit_id)
    if type_mouvement:
        where.append("m.type = ?")
        params.append(type_mouvement)
    if texte and texte.strip():
        where.append("(p.name LIKE ? ESCAPE '\\' OR p.reference LIKE ? ESCAPE '\\' OR m.reason LIKE ? ESCAPE '\\')")
        params += [like(texte)] * 3
    sql = ("SELECT m.*, p.name AS product_name, p.reference AS product_reference, u.username AS username "
           "FROM stock_movement m JOIN product p ON p.id = m.product_id "
           "LEFT JOIN app_user u ON u.id = m.user_id"
           + (" WHERE " + " AND ".join(where) if where else "")
           + " ORDER BY m.id DESC")
    return rows_to_dicts(conn.execute(sql, params))


def alerts(conn):
    return rows_to_dicts(conn.execute(
        "SELECT p.*, c.name AS category_name FROM product p LEFT JOIN category c ON c.id=p.category_id "
        "WHERE p.stock <= p.threshold ORDER BY p.stock, p.name COLLATE NOCASE"))


def count_alerts(conn):
    return conn.execute("SELECT COUNT(*) FROM product WHERE stock <= threshold").fetchone()[0]
