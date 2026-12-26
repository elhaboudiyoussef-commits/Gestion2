"""Customers."""
from database.db import read, transaction
from repositories import client_repo as repo, commande_repo
from utils import validation as v


def lister():
    with read() as conn:
        return repo.get_all(conn)


def chercher(texte):
    with read() as conn:
        return repo.search(conn, texte)


def get(client_id):
    with read() as conn:
        return repo.get(conn, client_id)


def _champs(name, phone, email, address):
    return (v.texte_requis(name, "Le nom du client", 150),
            v.texte_optionnel(phone, "Le téléphone", 40),
            v.email_optionnel(email),
            v.texte_optionnel(address, "L'adresse"))


def ajouter(name, phone="", email="", address=""):
    with transaction() as conn:
        return repo.insert(conn, *_champs(name, phone, email, address))


def modifier(client_id, name, phone="", email="", address=""):
    champs = _champs(name, phone, email, address)
    with transaction() as conn:
        if not repo.get(conn, client_id):
            raise ValueError("Client introuvable.")
        repo.update(conn, client_id, *champs)


def supprimer(client_id):
    with transaction() as conn:
        if not repo.get(conn, client_id):
            raise ValueError("Client introuvable.")
        if repo.has_orders(conn, client_id):
            raise ValueError("Impossible de supprimer un client ayant des commandes.")
        repo.delete(conn, client_id)


def historique(client_id):
    """Orders of the customer, with nb_lignes and total (TTC, centimes)."""
    from services import commande_service
    return commande_service.lister_pour_client(client_id)
