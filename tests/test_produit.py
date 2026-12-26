from services import categorie_service, produit_service, stock_service
from tests.base import BaseTestCase


class TestProduit(BaseTestCase):
    def test_reference_unique(self):
        self.make_product("P1")
        with self.assertRaises(ValueError):
            self.make_product("p1")

    def test_stock_initial_mouvement(self):
        pid = self.make_product(stock=10)
        self.assertEqual(produit_service.get(pid)["stock"], 10)
        m = stock_service.mouvements(pid)
        self.assertEqual((len(m), m[0]["type"], m[0]["quantity"]), (1, "in", 10))

    def test_prix_en_centimes(self):
        p = produit_service.get(self.make_product(achat="50", vente="80,50"))
        self.assertEqual((p["purchase_price"], p["sale_price"]), (5000, 8050))

    def test_categorie_par_defaut(self):
        p = produit_service.get(self.make_product())
        self.assertEqual(p["category_name"], "Autre")

    def test_suppression_produit_neuf_ok(self):
        pid = self.make_product()
        produit_service.supprimer(pid)
        self.assertIsNone(produit_service.get(pid))

    def test_suppression_refusee_si_utilise(self):
        pid = self.make_product()
        stock_service.sortie(pid, 1)
        with self.assertRaises(ValueError):
            produit_service.supprimer(pid)

    def test_filtres(self):
        self.make_product("A", stock=1, seuil=2)
        self.make_product("B", stock=0, seuil=2)
        self.make_product("C", stock=9, seuil=2)
        self.assertEqual([p["reference"] for p in produit_service.chercher(filtre_stock="bas")], ["A"])
        self.assertEqual([p["reference"] for p in produit_service.chercher(filtre_stock="rupture")], ["B"])
        self.assertEqual(len(stock_service.alertes()), 2)
        self.assertEqual(len(produit_service.chercher("c")), 1)

    def test_get_by_reference(self):
        self.make_product("XY9")
        self.assertEqual(produit_service.get_by_reference("xy9")["reference"], "XY9")
        self.assertIsNone(produit_service.get_by_reference("nope"))

    def test_categorie_suppression_vers_autre(self):
        cid = categorie_service.ajouter("Boissons")
        pid = produit_service.ajouter("B1", "Eau", "1", "2", "20", 0, 0, cid)
        categorie_service.supprimer(cid)
        self.assertEqual(produit_service.get(pid)["category_name"], "Autre")
        autre = [c for c in categorie_service.lister() if c["name"] == "Autre"][0]
        with self.assertRaises(ValueError):
            categorie_service.supprimer(autre["id"])

    def test_nombre_produits_categorie(self):
        cid = categorie_service.ajouter("X")
        produit_service.ajouter("Z", "Z", "1", "2", "20", 0, 0, cid)
        self.assertEqual(categorie_service.compter_produits(cid), 1)
