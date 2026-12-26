"""Products."""
import sqlite3

from database.db import read, transaction
from repositories import categorie_repo, produit_repo as repo
from services import _mouvement
from utils import validation as v
from utils.money import to_centimes

FILTRES_STOCK = (None, "bas", "rupture")


def lister():
    with read() as conn:
        return repo.get_all(conn)


def chercher(texte="", categorie_id=None, filtre_stock=None):
    if filtre_stock not in FILTRES_STOCK:
        raise ValueError("Filtre de stock invalide.")
    with read() as conn:
        return repo.search(conn, texte, categorie_id, filtre_stock)


def get(produit_id):
    with read() as conn:
        return repo.get(conn, produit_id)


def get_by_reference(reference):
    with read() as conn:
        return repo.get_by_reference(conn, (reference or "").strip())


def _prix(valeur, champ):
    c = to_centimes(valeur)
    if c < 0:
        raise ValueError("%s ne peut pas être négatif." % champ)
    return c


def _categorie(conn, categorie_id):
    if categorie_id is None:
        return categorie_repo.get_by_name(conn, "Autre")["id"]
    if not categorie_repo.get(conn, categorie_id):
        raise ValueError("Catégorie introuvable.")
    return categorie_id


def ajouter(reference, name, prix_achat, prix_vente, taux_tva, stock_initial, seuil, categorie_id):
    """Prices are in DH. Initial stock > 0 creates an 'in' movement."""
    reference = v.texte_requis(reference, "La référence", 50)
    name = v.texte_requis(name, "Le nom du produit", 150)
    pa, pv = _prix(prix_achat, "Le prix d'achat"), _prix(prix_vente, "Le prix de vente")
    tva = v.taux_tva(taux_tva)
    stock = v.entier_positif_ou_zero(stock_initial, "Le stock initial")
    seuil = v.entier_positif_ou_zero(seuil, "Le seuil")
    with transaction() as conn:
        if repo.get_by_reference(conn, reference):
            raise ValueError("Cette référence existe déjà.")
        cat = _categorie(conn, categorie_id)
        pid = repo.insert(conn, reference, name, pa, pv, tva, 0, seuil, cat)
        if stock > 0:
            _mouvement.appliquer(conn, pid, "in", stock, "Stock initial")
        return pid


def modifier(produit_id, reference, name, prix_achat, prix_vente, taux_tva, seuil, categorie_id):
    reference = v.texte_requis(reference, "La référence", 50)
    name = v.texte_requis(name, "Le nom du produit", 150)
    pa, pv = _prix(prix_achat, "Le prix d'achat"), _prix(prix_vente, "Le prix de vente")
    tva = v.taux_tva(taux_tva)
    seuil = v.entier_positif_ou_zero(seuil, "Le seuil")
    with transaction() as conn:
        if not repo.get(conn, produit_id):
            raise ValueError("Produit introuvable.")
        other = repo.get_by_reference(conn, reference)
        if other and other["id"] != produit_id:
            raise ValueError("Cette référence existe déjà.")
        repo.update(conn, produit_id, reference, name, pa, pv, tva, seuil, _categorie(conn, categorie_id))


def supprimer(produit_id):
    with transaction() as conn:
        if not repo.get(conn, produit_id):
            raise ValueError("Produit introuvable.")
        if repo.is_used(conn, produit_id):
            raise ValueError("Impossible de supprimer un produit déjà utilisé (achat, commande ou mouvement).")
        repo.delete_initial_movements(conn, produit_id)
        try:
            repo.delete(conn, produit_id)
        except sqlite3.IntegrityError:
            raise ValueError("Impossible de supprimer un produit déjà utilisé.")
