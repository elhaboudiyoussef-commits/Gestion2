"""Categories."""
import sqlite3

from database.db import read, transaction
from repositories import categorie_repo as repo
from utils import validation as v

DEFAULT_NAME = "Autre"


def lister():
    with read() as conn:
        return repo.get_all(conn)


def compter_produits(categorie_id):
    with read() as conn:
        return repo.count_products(conn, categorie_id)


def ajouter(name, description=""):
    name = v.texte_requis(name, "Le nom de la catégorie", 100)
    description = v.texte_optionnel(description, "La description")
    with transaction() as conn:
        if repo.get_by_name(conn, name):
            raise ValueError("Cette catégorie existe déjà.")
        return repo.insert(conn, name, description)


def modifier(categorie_id, name, description=""):
    name = v.texte_requis(name, "Le nom de la catégorie", 100)
    description = v.texte_optionnel(description, "La description")
    with transaction() as conn:
        cat = repo.get(conn, categorie_id)
        if not cat:
            raise ValueError("Catégorie introuvable.")
        if cat["name"] == DEFAULT_NAME and name != DEFAULT_NAME:
            raise ValueError("La catégorie « Autre » ne peut pas être renommée.")
        other = repo.get_by_name(conn, name)
        if other and other["id"] != categorie_id:
            raise ValueError("Cette catégorie existe déjà.")
        repo.update(conn, categorie_id, name, description)


def supprimer(categorie_id, transfert_vers_id=None):
    with transaction() as conn:
        cat = repo.get(conn, categorie_id)
        if not cat:
            raise ValueError("Catégorie introuvable.")
        if cat["name"] == DEFAULT_NAME:
            raise ValueError("La catégorie « Autre » ne peut pas être supprimée.")
        if transfert_vers_id is not None:
            if transfert_vers_id == categorie_id or not repo.get(conn, transfert_vers_id):
                raise ValueError("Catégorie de destination invalide.")
            target = transfert_vers_id
        else:
            target = repo.get_by_name(conn, DEFAULT_NAME)["id"]
        repo.move_products(conn, categorie_id, target)
        try:
            repo.delete(conn, categorie_id)
        except sqlite3.IntegrityError:
            raise ValueError("Impossible de supprimer cette catégorie.")
