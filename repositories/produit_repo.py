"""SQL for product."""
from database.db import like, row_to_dict, rows_to_dicts

_SELECT = ("SELECT p.*, c.name AS category_name FROM product p "
           "LEFT JOIN category c ON c.id = p.category_id")


def get_all(conn):
    return rows_to_dicts(conn.execute(_SELECT + " ORDER BY p.name COLLATE NOCASE"))


def search(conn, texte="", categorie_id=None, filtre_stock=None):
    where, params = [], []
    if texte and texte.strip():
        where.append("(p.name LIKE ? ESCAPE '\\' OR p.reference LIKE ? ESCAPE '\\')")
        params += [like(texte), like(texte)]
    if categorie_id is not None:
        where.append("p.category_id = ?")
        params.append(categorie_id)
    if filtre_stock == "bas":
        where.append("p.stock > 0 AND p.stock <= p.threshold")
    elif filtre_stock == "rupture":
        where.append("p.stock = 0")
    sql = _SELECT + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY p.name COLLATE NOCASE"
    return rows_to_dicts(conn.execute(sql, params))


def get(conn, produit_id):
    return row_to_dict(conn.execute(_SELECT + " WHERE p.id=?", (produit_id,)).fetchone())


def get_by_reference(conn, reference):
    return row_to_dict(conn.execute(_SELECT + " WHERE p.reference=? COLLATE NOCASE", (reference,)).fetchone())


def insert(conn, reference, name, purchase_price, sale_price, vat_rate, stock, threshold, category_id):
    return conn.execute(
        "INSERT INTO product(reference, name, purchase_price, sale_price, vat_rate, stock, threshold, category_id) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (reference, name, purchase_price, sale_price, vat_rate, stock, threshold, category_id)).lastrowid


def update(conn, produit_id, reference, name, purchase_price, sale_price, vat_rate, threshold, category_id):
    conn.execute(
        "UPDATE product SET reference=?, name=?, purchase_price=?, sale_price=?, vat_rate=?, "
        "threshold=?, category_id=? WHERE id=?",
        (reference, name, purchase_price, sale_price, vat_rate, threshold, category_id, produit_id))


def set_purchase_price(conn, produit_id, purchase_price):
    conn.execute("UPDATE product SET purchase_price=? WHERE id=?", (purchase_price, produit_id))


def delete(conn, produit_id):
    conn.execute("DELETE FROM product WHERE id=?", (produit_id,))


def is_used(conn, produit_id):
    """Used = in a purchase, an order, or has a movement other than the initial stock."""
    if conn.execute("SELECT 1 FROM purchase_line WHERE product_id=? LIMIT 1", (produit_id,)).fetchone():
        return True
    if conn.execute("SELECT 1 FROM order_line WHERE product_id=? LIMIT 1", (produit_id,)).fetchone():
        return True
    return conn.execute("SELECT 1 FROM stock_movement WHERE product_id=? AND reason<>'Stock initial' LIMIT 1",
                        (produit_id,)).fetchone() is not None


def delete_initial_movements(conn, produit_id):
    conn.execute("DELETE FROM stock_movement WHERE product_id=? AND reason='Stock initial'", (produit_id,))
