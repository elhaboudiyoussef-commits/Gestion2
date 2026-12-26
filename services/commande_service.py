"""Sales orders."""
from database.db import read, transaction
from repositories import client_repo, commande_repo as repo, produit_repo
from services import _mouvement, auth_service
from utils import validation as v
from utils.money import calculer_lignes

STATUTS = (None, "pending", "confirmed", "delivered", "cancelled")


def _user_id():
    u = auth_service.current_user()
    return u["id"] if u else None


def _get(conn, commande_id):
    cmd = repo.get(conn, commande_id)
    if not cmd:
        raise ValueError("Commande introuvable.")
    return cmd


def _enrichir(conn, commandes):
    lignes = repo.lines_for_orders(conn, [c["id"] for c in commandes])
    for c in commandes:
        _, t = calculer_lignes(lignes[c["id"]])
        c["total"] = t["total_ttc"]
        c["total_ht"] = t["total_ht"]
    return commandes


def lister(statut=None, texte=""):
    if statut not in STATUTS:
        raise ValueError("Statut invalide.")
    with read() as conn:
        return _enrichir(conn, repo.get_all(conn, statut, texte))


def lister_pour_client(client_id):
    with read() as conn:
        return _enrichir(conn, repo.list_by_customer(conn, client_id))


def get(commande_id):
    with read() as conn:
        return repo.get(conn, commande_id)


def lignes(commande_id):
    with read() as conn:
        return repo.lines(conn, commande_id)


def totaux(commande_id):
    with read() as conn:
        _get(conn, commande_id)
        _, t = calculer_lignes(repo.lines(conn, commande_id))
    return {"total_ht": t["total_ht"], "total_tva": t["total_tva"], "total_ttc": t["total_ttc"]}


def creer(client_id):
    with transaction() as conn:
        if not client_repo.get(conn, client_id):
            raise ValueError("Client introuvable.")
        return repo.insert(conn, client_id, _user_id())


def _ajouter_ligne(conn, commande_id, produit_id, quantite):
    cmd = _get(conn, commande_id)
    if cmd["status"] != "pending":
        raise ValueError("Seule une commande en attente peut être modifiée.")
    q = v.entier_positif(quantite, "La quantité")
    p = produit_repo.get(conn, produit_id)
    if not p:
        raise ValueError("Produit introuvable.")
    if repo.line_by_product(conn, commande_id, produit_id):
        raise ValueError("Le produit « %s » existe déjà dans la commande." % p["name"])
    return repo.line_insert(conn, commande_id, produit_id, q, p["sale_price"], p["purchase_price"], p["vat_rate"])


def ajouter_ligne(commande_id, produit_id, quantite):
    with transaction() as conn:
        return _ajouter_ligne(conn, commande_id, produit_id, quantite)


def ajouter_lignes(commande_id, lignes):
    """lignes: [(produit_id, quantite)] - all or nothing."""
    with transaction() as conn:
        for produit_id, quantite in lignes:
            _ajouter_ligne(conn, commande_id, produit_id, quantite)


def _ligne_modifiable(conn, ligne_id):
    ligne = repo.line_get(conn, ligne_id)
    if not ligne:
        raise ValueError("Ligne introuvable.")
    if _get(conn, ligne["order_id"])["status"] != "pending":
        raise ValueError("Seule une commande en attente peut être modifiée.")
    return ligne


def modifier_qte(ligne_id, quantite):
    q = v.entier_positif(quantite, "La quantité")
    with transaction() as conn:
        _ligne_modifiable(conn, ligne_id)
        repo.line_update_qty(conn, ligne_id, q)


def supprimer_ligne(ligne_id):
    with transaction() as conn:
        _ligne_modifiable(conn, ligne_id)
        repo.line_delete(conn, ligne_id)


def valider(commande_id):
    """pending -> confirmed. Checks ALL stock first, then deducts (all or nothing)."""
    with transaction() as conn:
        cmd = _get(conn, commande_id)
        if cmd["status"] != "pending":
            raise ValueError("Seule une commande en attente peut être validée.")
        lignes_ = repo.lines(conn, commande_id)
        if not lignes_:
            raise ValueError("La commande est vide.")
        manques = []
        for l in lignes_:
            stock = produit_repo.get(conn, l["product_id"])["stock"]
            if stock < l["quantity"]:
                manques.append("« %s » : demandé %d, disponible %d" % (l["product_name"], l["quantity"], stock))
        if manques:
            raise ValueError("Stock insuffisant :\n" + "\n".join(manques))
        for l in lignes_:
            _mouvement.appliquer(conn, l["product_id"], "out", l["quantity"], "Commande #%d" % commande_id)
        repo.set_status(conn, commande_id, "confirmed")


def livrer(commande_id):
    with transaction() as conn:
        if _get(conn, commande_id)["status"] != "confirmed":
            raise ValueError("Seule une commande validée peut être livrée.")
        repo.set_status(conn, commande_id, "delivered")


def annuler(commande_id):
    with transaction() as conn:
        cmd = _get(conn, commande_id)
        if cmd["status"] == "cancelled":
            raise ValueError("La commande est déjà annulée.")
        if cmd["status"] == "delivered":
            raise ValueError("Impossible d'annuler une commande livrée.")
        if repo.has_invoice(conn, commande_id):
            raise ValueError("Impossible d'annuler une commande facturée.")
        if cmd["status"] == "confirmed":
            for l in repo.lines(conn, commande_id):
                _mouvement.appliquer(conn, l["product_id"], "in", l["quantity"],
                                     "Annulation commande #%d" % commande_id)
        repo.set_status(conn, commande_id, "cancelled")
