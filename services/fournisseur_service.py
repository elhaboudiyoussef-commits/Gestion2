"""Suppliers."""
from database.db import read, transaction
from repositories import fournisseur_repo as repo
from utils import validation as v


def lister():
    with read() as conn:
        return repo.get_all(conn)


def chercher(texte):
    with read() as conn:
        return repo.search(conn, texte)


def get(fournisseur_id):
    with read() as conn:
        return repo.get(conn, fournisseur_id)


def _champs(name, phone, address):
    return (v.texte_requis(name, "Le nom du fournisseur", 150),
            v.texte_optionnel(phone, "Le téléphone", 40),
            v.texte_optionnel(address, "L'adresse"))


def ajouter(name, phone="", address=""):
    with transaction() as conn:
        return repo.insert(conn, *_champs(name, phone, address))


def modifier(fournisseur_id, name, phone="", address=""):
    champs = _champs(name, phone, address)
    with transaction() as conn:
        if not repo.get(conn, fournisseur_id):
            raise ValueError("Fournisseur introuvable.")
        repo.update(conn, fournisseur_id, *champs)


def supprimer(fournisseur_id):
    with transaction() as conn:
        if not repo.get(conn, fournisseur_id):
            raise ValueError("Fournisseur introuvable.")
        if repo.has_purchases(conn, fournisseur_id):
            raise ValueError("Impossible de supprimer un fournisseur ayant des achats.")
        repo.delete(conn, fournisseur_id)
