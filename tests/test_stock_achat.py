from services import achat_service, produit_service, stock_service
from tests.base import BaseTestCase


class TestStock(BaseTestCase):
    def test_sortie_superieure_refusee(self):
        pid = self.make_product(stock=3)
        with self.assertRaises(ValueError):
            stock_service.sortie(pid, 4)
        self.assertEqual(produit_service.get(pid)["stock"], 3)

    def test_entree_sortie(self):
        pid = self.make_product(stock=3)
        self.assertEqual(stock_service.entree(pid, 2), 5)
        self.assertEqual(stock_service.sortie(pid, 5), 0)
        with self.assertRaises(ValueError):
            stock_service.entree(pid, 0)

    def test_roles(self):
        pid = self.make_product()
        self.login_seller()
        with self.assertRaises(ValueError):
            stock_service.entree(pid, 1)
        with self.assertRaises(ValueError):
            stock_service.sortie(pid, 1)
        self.login_admin()
        stock_service.entree(pid, 1)


class TestAchat(BaseTestCase):
    def test_achat(self):
        pid, fid = self.make_product(stock=7, achat="50"), self.make_supplier()
        aid = achat_service.recevoir_achat(fid, [{"produit_id": pid, "quantite": 5, "prix_unitaire": "55"}])
        p = produit_service.get(pid)
        self.assertEqual((p["stock"], p["purchase_price"]), (12, 5500))
        self.assertEqual(stock_service.mouvements(pid, "in")[0]["reason"], "Achat #%d" % aid)
        self.assertEqual(achat_service.lister(fid)[0]["total"], 27500)
        self.assertEqual(achat_service.lignes(aid)[0]["unit_price"], 5500)

    def test_prix_en_centimes(self):
        pid, fid = self.make_product(), self.make_supplier()
        achat_service.recevoir_achat(fid, [{"produit_id": pid, "quantite": 1, "prix_unitaire_cents": 1234}])
        self.assertEqual(produit_service.get(pid)["purchase_price"], 1234)

    def test_atomique(self):
        pid, fid = self.make_product(), self.make_supplier()
        with self.assertRaises(ValueError):
            achat_service.recevoir_achat(fid, [{"produit_id": pid, "quantite": 1, "prix_unitaire": "5"},
                                               {"produit_id": 999, "quantite": 1, "prix_unitaire": "5"}])
        self.assertEqual(produit_service.get(pid)["stock"], 10)

    def test_seller_refuse(self):
        pid, fid = self.make_product(), self.make_supplier()
        self.login_seller()
        with self.assertRaises(ValueError):
            achat_service.recevoir_achat(fid, [{"produit_id": pid, "quantite": 1, "prix_unitaire": "5"}])
