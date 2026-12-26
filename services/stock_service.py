"""Manual stock movements (admin only)."""
from database.db import read, transaction
from repositories import stock_repo as repo
from services import _mouvement, auth_service
from utils import validation as v


def entree(produit_id, quantite, motif=""):
    auth_service.exiger_admin()
    q = v.entier_positif(quantite, "La quantité")
    motif = v.texte_optionnel(motif, "Le motif", 200) or "Entrée manuelle"
    with transaction() as conn:
        return _mouvement.appliquer(conn, produit_id, "in", q, motif)


def sortie(produit_id, quantite, motif=""):
    auth_service.exiger_admin()
    q = v.entier_positif(quantite, "La quantité")
    motif = v.texte_optionnel(motif, "Le motif", 200) or "Sortie manuelle"
    with transaction() as conn:
        return _mouvement.appliquer(conn, produit_id, "out", q, motif)


def alertes():
    with read() as conn:
        return repo.alerts(conn)


def mouvements(produit_id=None, type_mouvement=None, texte=""):
    if type_mouvement not in (None, "in", "out"):
        raise ValueError("Type de mouvement invalide.")
    with read() as conn:
        return repo.movements(conn, produit_id, type_mouvement, texte)
