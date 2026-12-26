"""Purchases (admin only)."""
from database.db import read, transaction
from repositories import achat_repo as repo, fournisseur_repo, produit_repo
from services import _mouvement, auth_service
from utils import validation as v
from utils.money import to_centimes


def lister(fournisseur_id=None):
    with read() as conn:
        return repo.get_all(conn, fournisseur_id)


def lignes(achat_id):
    with read() as conn:
        return repo.lines(conn, achat_id)


def _prix_centimes(ligne):
    if ligne.get("prix_unitaire_cents") is not None:
        c = v.entier(ligne["prix_unitaire_cents"], "Le prix unitaire")
    elif ligne.get("prix_unitaire") is not None:
        c = to_centimes(ligne["prix_unitaire"])
    else:
        raise ValueError("Le prix unitaire est obligatoire.")
    if c < 0:
        raise ValueError("Le prix unitaire ne peut pas être négatif.")
    return c


def recevoir_achat(fournisseur_id, lignes):
    """lignes: [{produit_id, quantite, prix_unitaire (DH) | prix_unitaire_cents (int)}]."""
    auth_service.exiger_admin()
    if not lignes:
        raise ValueError("L'achat doit contenir au moins une ligne.")
    prepare = []
    for l in lignes:
        prepare.append((l["produit_id"], v.entier_positif(l.get("quantite"), "La quantité"), _prix_centimes(l)))
    user = auth_service.current_user()
    with transaction() as conn:
        if not fournisseur_repo.get(conn, fournisseur_id):
            raise ValueError("Fournisseur introuvable.")
        for pid, _, _ in prepare:
            if not produit_repo.get(conn, pid):
                raise ValueError("Produit introuvable.")
        total = sum(q * p for _, q, p in prepare)
        achat_id = repo.insert(conn, fournisseur_id, user["id"] if user else None, total)
        for pid, q, p in prepare:
            repo.insert_line(conn, achat_id, pid, q, p)
            _mouvement.appliquer(conn, pid, "in", q, "Achat #%d" % achat_id)
            produit_repo.set_purchase_price(conn, pid, p)
        return achat_id
