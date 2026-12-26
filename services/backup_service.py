"""Backups and restore."""
import os
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from config import paths
from database import db
from services import auth_service
from utils.logger import get_logger

log = get_logger(__name__)
KEEP_DAYS = 7
_REQUIRED_TABLES = {"app_user", "product", "sales_order", "invoice", "setting"}


def _copy_db(src_path, dst_path):
    """Consistent copy using SQLite's backup API."""
    src = sqlite3.connect(str(src_path))
    try:
        dst = sqlite3.connect(str(dst_path))
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()


def sauvegarder(chemin):
    """Write a consistent copy of the database to `chemin` (overwrites)."""
    chemin = Path(chemin)
    if not Path(paths.DB_PATH).exists():
        raise ValueError("Aucune base de données à sauvegarder.")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    tmp = chemin.with_name(chemin.name + ".tmp")
    try:
        _copy_db(paths.DB_PATH, tmp)
        os.replace(tmp, chemin)
    finally:
        if tmp.exists():
            tmp.unlink()
    return str(chemin)


def _verifier_fichier(chemin):
    if not Path(chemin).is_file():
        raise ValueError("Fichier de sauvegarde introuvable.")
    try:
        conn = sqlite3.connect("file:%s?mode=ro" % Path(chemin).as_posix(), uri=True)
        try:
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Le fichier de sauvegarde est corrompu.")
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            conn.close()
    except sqlite3.DatabaseError:
        raise ValueError("Ce fichier n'est pas une sauvegarde valide.")
    if not _REQUIRED_TABLES <= tables:
        raise ValueError("Ce fichier n'est pas une sauvegarde de Gestion Commerciale.")


def restaurer(chemin):
    """Replace the database with the backup (admin only). A safety copy is kept first."""
    auth_service.exiger_admin()
    _verifier_fichier(chemin)
    if Path(paths.DB_PATH).exists():
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        sauvegarder(paths.backups_dir() / ("avant_restauration_%s.db" % stamp))
    _copy_db(chemin, paths.DB_PATH)
    db.init_db()
    user = auth_service.current_user()
    if user:
        with db.read() as conn:
            exists = conn.execute("SELECT 1 FROM app_user WHERE id=? AND username=?",
                                  (user["id"], user["username"])).fetchone()
        if not exists:
            auth_service.logout()  # user absent from restored DB: reconnect needed
            log.warning("Restore: current user not in restored database, logged out.")


def _purger(dossier, aujourdhui):
    limite = aujourdhui - timedelta(days=KEEP_DAYS - 1)
    for f in dossier.glob("auto_*.db"):
        try:
            d = datetime.strptime(f.stem[len("auto_"):], "%Y%m%d").date()
        except ValueError:
            continue
        if d < limite:
            f.unlink()


def sauvegarde_auto_si_necessaire(force=False):
    """One backup per day (auto_YYYYMMDD.db), 7 days kept. force=True overwrites today's."""
    if not Path(paths.DB_PATH).exists():
        return None
    dossier = paths.backups_dir()
    dossier.mkdir(parents=True, exist_ok=True)
    aujourdhui = date.today()
    cible = dossier / ("auto_%s.db" % aujourdhui.strftime("%Y%m%d"))
    if cible.exists() and not force:
        return None
    sauvegarder(cible)
    _purger(dossier, aujourdhui)
    return str(cible)
