from datetime import datetime

from services import commande_service as cs
from services import facture_service as fs
from services import client_service, produit_service, stock_service
from tests.base import BaseTestCase


class TestCommande(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.pid = self.make_product("P1", stock=10)
        self.cid = self.make_customer()

    def commande(self, qte=3):
        c = cs.creer(self.cid)
        cs.ajouter_ligne(c, self.pid, qte)
        return c

    def stock(self):
        return produit_service.get(self.pid)["stock"]

    def test_valider_deduit_stock(self):
        c = self.commande(3)
        cs.valider(c)
        self.assertEqual(self.stock(), 7)
        self.assertEqual(cs.get(c)["status"], "confirmed")
        m = stock_service.mouvements(self.pid, "out")
        self.assertEqual((len(m), m[0]["quantity"], m[0]["reason"]), (1, 3, "Commande #%d" % c))

    def test_valider_atomique(self):
        p2 = self.make_product("P2", stock=1)
        c = self.commande(3)
        cs.ajouter_ligne(c, p2, 5)
        with self.assertRaises(ValueError) as cm:
            cs.valider(c)
        self.assertIn("Stock insuffisant", str(cm.exception))
        self.assertEqual(self.stock(), 10)
        self.assertEqual(produit_service.get(p2)["stock"], 1)
        self.assertEqual(cs.get(c)["status"], "pending")
        self.assertEqual(len(stock_service.mouvements(type_mouvement="out")), 0)

    def test_valider_vide(self):
        with self.assertRaises(ValueError):
            cs.valider(cs.creer(self.cid))

    def test_annuler_restitue(self):
        c = self.commande(3)
        cs.valider(c)
        cs.annuler(c)
        self.assertEqual(self.stock(), 10)
        self.assertEqual(cs.get(c)["status"], "cancelled")
        self.assertEqual(len(stock_service.mouvements(self.pid, "in")), 2)

    def test_annuler_pending_sans_stock(self):
        c = self.commande(3)
        cs.annuler(c)
        self.assertEqual(self.stock(), 10)

    def test_annuler_refuse_si_facture(self):
        c = self.commande()
        cs.valider(c)
        fs.creer(c)
        with self.assertRaises(ValueError):
            cs.annuler(c)

    def test_annuler_refuse_si_livree(self):
        c = self.commande()
        cs.valider(c)
        cs.livrer(c)
        with self.assertRaises(ValueError):
            cs.annuler(c)

    def test_modification_hors_pending(self):
        c = self.commande()
        ligne = cs.lignes(c)[0]["id"]
        cs.valider(c)
        for f in (lambda: cs.ajouter_ligne(c, self.make_product("P2"), 1),
                  lambda: cs.modifier_qte(ligne, 1), lambda: cs.supprimer_ligne(ligne)):
            with self.assertRaises(ValueError):
                f()

    def test_produit_une_seule_fois(self):
        c = self.commande()
        with self.assertRaises(ValueError):
            cs.ajouter_ligne(c, self.pid, 1)

    def test_prix_figes(self):
        c = self.commande()
        produit_service.modifier(self.pid, "P1", "Produit P1", "50", "999", "20", 2, None)
        self.assertEqual(cs.lignes(c)[0]["unit_price"], 8000)

    def test_modifier_qte_et_totaux(self):
        c = self.commande(1)
        cs.modifier_qte(cs.lignes(c)[0]["id"], 3)
        self.assertEqual(cs.totaux(c), {"total_ht": 24000, "total_tva": 4800, "total_ttc": 28800})
        self.assertEqual(cs.lister()[0]["total"], 28800)

    def test_ajouter_lignes_tout_ou_rien(self):
        p2 = self.make_product("P2")
        c = cs.creer(self.cid)
        with self.assertRaises(ValueError):
            cs.ajouter_lignes(c, [(self.pid, 1), (p2, 0)])
        self.assertEqual(cs.lignes(c), [])

    def test_historique_client(self):
        self.commande()
        h = client_service.historique(self.cid)
        self.assertEqual((len(h), h[0]["nb_lignes"]), (1, 1))
        with self.assertRaises(ValueError):
            client_service.supprimer(self.cid)

    def test_seller_peut_commander(self):
        self.login_seller()
        c = self.commande()
        cs.valider(c)


class TestFacture(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.pid = self.make_product("P1", stock=10)
        self.cid = self.make_customer()

    def facturer(self, remise="10"):
        c = cs.creer(self.cid)
        cs.ajouter_ligne(c, self.pid, 3)
        cs.valider(c)
        return fs.creer(c, remise)

    def test_exemple_recette(self):
        f = self.facturer("10")
        d = fs.detail(f)
        self.assertEqual((d["total_ht"], d["total_tva"], d["total_ttc"]), (23000, 4600, 27600))
        self.assertEqual((d["statut"], d["reste"], d["customer_name"]), ("impaye", 27600, "Client A"))

    def test_numerotation(self):
        y = datetime.now().year
        f1 = self.facturer()
        c2 = cs.creer(self.cid)
        cs.ajouter_ligne(c2, self.pid, 1)
        cs.valider(c2)
        f2 = fs.creer(c2)
        self.assertEqual(fs.detail(f1)["invoice_number"], "FAC-%d-0001" % y)
        self.assertEqual(fs.detail(f2)["invoice_number"], "FAC-%d-0002" % y)

    def test_une_facture_par_commande(self):
        f = self.facturer()
        with self.assertRaises(ValueError):
            fs.creer(fs.detail(f)["order_id"])

    def test_commande_pending_refusee(self):
        c = cs.creer(self.cid)
        cs.ajouter_ligne(c, self.pid, 1)
        with self.assertRaises(ValueError):
            fs.creer(c)

    def test_remise_trop_grande(self):
        c = cs.creer(self.cid)
        cs.ajouter_ligne(c, self.pid, 1)
        cs.valider(c)
        with self.assertRaises(ValueError):
            fs.creer(c, "81")
        fs.creer(c, "80")  # == total HT: allowed

    def test_repartition_remise_lignes(self):
        ps = [self.make_product("Q%d" % i, vente="1") for i in range(3)]
        c = cs.creer(self.cid)
        for p in ps:
            cs.ajouter_ligne(c, p, 1)
        cs.valider(c)
        f = fs.creer(c, "1")  # 100 centimes over 3 lines of 100
        details = fs.lignes_detail(f)
        self.assertEqual(sum(l["remise_ligne"] for l in details), 100)
        self.assertEqual(sorted(l["remise_ligne"] for l in details), [33, 33, 34])
        self.assertEqual(fs.detail(f)["total_ht"], 200)

    def test_paiements_et_statuts(self):
        f = self.facturer("10")
        self.assertEqual(fs.statut(f), "impaye")
        self.assertEqual(fs.payer(f, "100", "cash"), 10000)
        self.assertEqual(fs.statut(f), "partiel")
        self.assertEqual(fs.reste_a_payer(f), 17600)
        fs.payer(f, "176", "card")
        self.assertEqual(fs.statut(f), "paye")
        with self.assertRaises(ValueError):
            fs.payer(f, "1", "cash")

    def test_paiement_invalides(self):
        f = self.facturer("10")
        for montant, mode in (("0", "cash"), ("-5", "cash"), ("277", "cash"), ("10", "bitcoin")):
            with self.assertRaises(ValueError):
                fs.payer(f, montant, mode)

    def test_lister_filtres(self):
        f = self.facturer("10")
        fs.payer(f, "50", "cheque")
        self.assertEqual(len(fs.lister(statut="partiel")), 1)
        self.assertEqual(len(fs.lister(statut="paye")), 0)
        self.assertEqual(len(fs.lister(mode="cheque")), 1)
        self.assertEqual(len(fs.lister(mode="cash")), 0)
        self.assertEqual(len(fs.lister(texte="client a")), 1)
        row = fs.lister()[0]
        for k in ("invoice_number", "customer_name", "total", "total_paye", "statut", "etat"):
            self.assertIn(k, row)
