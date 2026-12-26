"""SQL for invoice and payment."""
from database.db import like, row_to_dict, rows_to_dicts

_SELECT = ("SELECT i.*, o.customer_id, c.name AS customer_name, c.address AS customer_address, "
           "c.phone AS customer_phone FROM invoice i "
           "JOIN sales_order o ON o.id = i.order_id JOIN customer c ON c.id = o.customer_id")


def insert(conn, order_id, number, discount, user_id):
    return conn.execute("INSERT INTO invoice(order_id, invoice_number, discount, user_id) VALUES(?,?,?,?)",
                        (order_id, number, discount, user_id)).lastrowid


def last_number(conn, prefix):
    row = conn.execute("SELECT invoice_number FROM invoice WHERE invoice_number LIKE ? "
                       "ORDER BY invoice_number DESC LIMIT 1", (prefix + "%",)).fetchone()
    return row["invoice_number"] if row else None


def get(conn, facture_id):
    return row_to_dict(conn.execute(_SELECT + " WHERE i.id=?", (facture_id,)).fetchone())


def get_all(conn, texte="", mode=None):
    where, params = [], []
    if texte and texte.strip():
        where.append("(i.invoice_number LIKE ? ESCAPE '\\' OR c.name LIKE ? ESCAPE '\\')")
        params += [like(texte)] * 2
    if mode:
        where.append("EXISTS (SELECT 1 FROM payment p WHERE p.invoice_id = i.id AND p.method = ?)")
        params.append(mode)
    sql = _SELECT + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY i.id DESC"
    return rows_to_dicts(conn.execute(sql, params))


def paid_sum(conn, facture_id):
    return conn.execute("SELECT COALESCE(SUM(amount),0) FROM payment WHERE invoice_id=?", (facture_id,)).fetchone()[0]


def paid_sums(conn, ids):
    result = {i: 0 for i in ids}
    ids = list(ids)
    for k in range(0, len(ids), 500):
        chunk = ids[k:k + 500]
        q = ",".join("?" * len(chunk))
        for r in conn.execute("SELECT invoice_id, SUM(amount) AS s FROM payment WHERE invoice_id IN (%s) "
                              "GROUP BY invoice_id" % q, chunk):
            result[r["invoice_id"]] = r["s"]
    return result


def payments(conn, facture_id):
    return rows_to_dicts(conn.execute(
        "SELECT p.*, u.username AS username FROM payment p LEFT JOIN app_user u ON u.id = p.user_id "
        "WHERE p.invoice_id=? ORDER BY p.id", (facture_id,)))


def payment_insert(conn, facture_id, amount, method, user_id):
    return conn.execute("INSERT INTO payment(invoice_id, amount, method, user_id) VALUES(?,?,?,?)",
                        (facture_id, amount, method, user_id)).lastrowid


def of_month(conn, mois):
    """Invoices whose created_at starts with 'YYYY-MM'."""
    return rows_to_dicts(conn.execute(_SELECT + " WHERE substr(i.created_at,1,7)=? ORDER BY i.id", (mois,)))


def count_orders_of_month(conn, mois):
    return conn.execute("SELECT COUNT(*) FROM sales_order WHERE substr(created_at,1,7)=? AND status<>'cancelled'",
                        (mois,)).fetchone()[0]
