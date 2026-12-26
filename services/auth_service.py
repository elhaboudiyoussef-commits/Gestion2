"""Authentication and users. Imports no other service (avoids circular imports)."""
import hashlib
import hmac
import os
import sqlite3

from database.db import read, transaction
from repositories import utilisateur_repo as repo
from utils import validation as v

ITERATIONS = 200_000
MIN_PASSWORD = 4
ROLES = ("admin", "seller")

_current_user = None


def _hash(password):
    salt = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return "pbkdf2$%d$%s$%s" % (ITERATIONS, salt.hex(), h.hex())


def _verify(password, stored):
    try:
        _, it, salt, h = stored.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), int(it))
        return hmac.compare_digest(calc.hex(), h)
    except (ValueError, AttributeError):
        return False


def _check_password(password):
    if not isinstance(password, str) or len(password) < MIN_PASSWORD:
        raise ValueError("Le mot de passe doit contenir au moins %d caractères." % MIN_PASSWORD)


def besoin_admin():
    with read() as conn:
        return repo.count_admins(conn) == 0


def creer_admin(username, password):
    username = v.texte_requis(username, "Le nom d'utilisateur", 50)
    _check_password(password)
    with transaction() as conn:
        if repo.count_admins(conn) > 0:
            raise ValueError("Un administrateur existe déjà.")
        return repo.insert(conn, username, _hash(password), "admin")


def login(username, password):
    global _current_user
    with read() as conn:
        user = repo.get_by_username(conn, (username or "").strip())
    if not user or not _verify(password or "", user["password_hash"]):
        raise ValueError("Nom d'utilisateur ou mot de passe incorrect.")
    _current_user = {"id": user["id"], "username": user["username"], "role": user["role"]}
    return dict(_current_user)


def logout():
    global _current_user
    _current_user = None


def current_user():
    return dict(_current_user) if _current_user else None


def est_admin():
    return bool(_current_user and _current_user["role"] == "admin")


def exiger_admin():
    """Raise ValueError unless the logged-in user is admin."""
    if not est_admin():
        raise ValueError("Action réservée à l'administrateur.")


def creer_utilisateur(username, password, role):
    exiger_admin()
    username = v.texte_requis(username, "Le nom d'utilisateur", 50)
    _check_password(password)
    if role not in ROLES:
        raise ValueError("Rôle invalide.")
    with transaction() as conn:
        if repo.get_by_username(conn, username):
            raise ValueError("Ce nom d'utilisateur existe déjà.")
        return repo.insert(conn, username, _hash(password), role)


def lister_utilisateurs():
    with read() as conn:
        return repo.get_all(conn)


def supprimer_utilisateur(user_id):
    exiger_admin()
    if _current_user and user_id == _current_user["id"]:
        raise ValueError("Vous ne pouvez pas supprimer votre propre compte.")
    with transaction() as conn:
        user = repo.get_by_id(conn, user_id)
        if not user:
            raise ValueError("Utilisateur introuvable.")
        if user["role"] == "admin" and repo.count_admins(conn) <= 1:
            raise ValueError("Impossible de supprimer le dernier administrateur.")
        if repo.is_used(conn, user_id):
            raise ValueError("Impossible de supprimer un utilisateur ayant un historique.")
        try:
            repo.delete(conn, user_id)
        except sqlite3.IntegrityError:
            raise ValueError("Impossible de supprimer un utilisateur ayant un historique.")
