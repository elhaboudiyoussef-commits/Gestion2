"""Logging helper. File logging is enabled only by setup_file_logging() (main.py)."""
import logging
from logging.handlers import RotatingFileHandler

from config import paths

_FMT = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
_configured = False


def get_logger(name):
    return logging.getLogger(name)


def setup_file_logging():
    global _configured
    if _configured:
        return
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    try:
        d = paths.logs_dir()
        d.mkdir(parents=True, exist_ok=True)
        fh = RotatingFileHandler(d / "app.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
        fh.setFormatter(_FMT)
        root.addHandler(fh)
    except OSError:
        pass
    sh = logging.StreamHandler()
    sh.setFormatter(_FMT)
    root.addHandler(sh)
    _configured = True
