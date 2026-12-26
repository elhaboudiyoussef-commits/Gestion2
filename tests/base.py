"""Base test case: temporary database, admin logged in."""
import shutil
import tempfile
import unittest
from pathlib import Path

from config import paths
from database.db import init_db
from services import (auth_service, categorie_service, client_service, fournisseur_service,
                      produit_service)


class BaseTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.mkdtemp(prefix="gestion_test_")
        self._old = (paths.DATA_DIR, paths.DB_PATH, auth_service.ITERATIONS)
        paths.DATA_DIR = Path(self._tmp)
        paths.DB_PATH = Path(self._tmp) / "gestion.db"
        auth_service.ITERATIONS = 1000  # fast hashing in tests
        init_db()
        auth_service.creer_admin("admin", "admin1234")
        auth_service.login("admin", "admin1234")

    def tearDown(self):
        auth_service.logout()
        paths.DATA_DIR, paths.DB_PATH, auth_service.ITERATIONS = self._old
        shutil.rmtree(self._tmp, ignore_errors=True)

    # helpers
    def make_product(self, ref="P1", achat="50", vente="80", tva="20", stock=10, seuil=2, name=None):
        return produit_service.ajouter(ref, name or "Produit " + ref, achat, vente, tva, stock, seuil, None)

    def make_customer(self, name="Client A"):
        return client_service.ajouter(name, "0600000000", "", "")

    def make_supplier(self, name="Fournisseur A"):
        return fournisseur_service.ajouter(name, "0500000000", "")

    def login_seller(self):
        auth_service.creer_utilisateur("vendeur", "vend1234", "seller")
        auth_service.login("vendeur", "vend1234")

    def login_admin(self):
        auth_service.login("admin", "admin1234")
