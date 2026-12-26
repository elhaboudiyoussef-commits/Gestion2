"""Application paths. Always read these as module attributes (tests patch them)."""
import os
import sys # pour py instaler
from pathlib import Path

APP_NAME = "GestionCommerciale"


def _default_data_dir():
    base = os.environ.get("APPDATA") #on cas de windows
    if base:
        return Path(base) / APP_NAME
    return Path.home() / ".local" / "share" / APP_NAME


DATA_DIR = _default_data_dir()
DB_PATH = DATA_DIR / "gestion.db"



def logs_dir():
    return Path(DATA_DIR) / "logs"


def backups_dir():
    return Path(DATA_DIR) / "backups"


def resource_path(relative):
    """Path of a bundled resource (works in dev and inside PyInstaller)."""
    base = getattr(sys, "_MEIPASS", None)
    root = Path(base) if base else Path(__file__).resolve().parent.parent
    return root / relative
