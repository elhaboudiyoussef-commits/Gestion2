"""Private helper: apply a stock movement inside an existing transaction.
No role check here (internal flows such as order validation use it)."""
from repositories import produit_repo, stock_repo
from services import auth_service


def appliquer(conn, produit_id, type_mouvement, quantite, motif=""):
    p = produit_repo.get(conn, produit_id)
    if not p:
        raise ValueError("Produit introuvable.")
    delta = quantite if type_mouvement == "in" else -quantite
    if not stock_repo.adjust(conn, produit_id, delta):
        raise ValueError("Stock insuffisant pour « %s » (disponible : %d)." % (p["name"], p["stock"]))
    user = auth_service.current_user()
    stock_repo.insert_movement(conn, produit_id, type_mouvement, quantite, motif, user["id"] if user else None)
    return stock_repo.get_stock(conn, produit_id)
