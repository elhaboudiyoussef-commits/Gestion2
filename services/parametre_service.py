"""Company settings."""
from database.db import read, transaction
from repositories import parametre_repo as repo
from services import auth_service
from utils import validation as v

_KEYS = {"nom": "societe_nom", "adresse": "societe_adresse", "telephone": "societe_telephone",
         "ice": "societe_ice", "if_": "societe_if"}


def get_societe():
    with read() as conn:
        return {k: repo.get(conn, dbk) for k, dbk in _KEYS.items()}


def save_societe(nom, adresse="", telephone="", ice="", if_=""):
    auth_service.exiger_admin()
    values = {
        "nom": v.texte_requis(nom, "Le nom de la société", 150),
        "adresse": v.texte_optionnel(adresse, "L'adresse"),
        "telephone": v.texte_optionnel(telephone, "Le téléphone", 40),
        "ice": v.texte_optionnel(ice, "L'ICE", 40),
        "if_": v.texte_optionnel(if_, "L'IF", 40),
    }
    with transaction() as conn:
        for k, dbk in _KEYS.items():
            repo.set(conn, dbk, values[k])
