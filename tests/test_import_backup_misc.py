import sqlite3
from datetime import date, timedelta

from config import paths
from services import (ai_service, backup_service, categorie_service, commande_service,
                      dashboard_service, facture_service, import_service, parametre_service,
                      pdf_service, produit_service)
from tests.base import BaseTestCase


class TestImport(BaseTestCase):
    def csv(self, text):
        p = paths.DATA_DIR / "import.csv"
        p.write_text(text, encoding="utf-8")
        return p

    def test_importer_stock_partiel(self):
        a, b = self.make_product("A", stock=0), self.make_product("B", stock=0)
        r = import_service.importer_stock(self.csv("reference;quantite\nA;5\nZZZ;2\nB;x\nB;3\n"))
        self.assertEqual(r["importes"], 2)
        self.assertEqual([n for n, _ in r["erreurs"]], [3, 4])
        self.assertEqual(produit_service.get(a)["stock"], 5)
        self.assertEqual(produit_service.get(b)["stock"], 3)

    def test_importer_stock_seller_refuse(self):
        self.login_seller()
        with self.assertRaises(ValueError):
            import_service.importer_stock(self.csv("reference,quantite\nA,1\n"))

    def test_colonnes_manquantes(self):
        with self.assertRaises(ValueError):
            import_service.importer_stock(self.csv("ref,qty\nA,1\n"))

    def test_importer_lignes_ok(self):
        a, b = self.make_product("A"), self.make_product("B")
        c = commande_service.creer(self.make_customer())
        self.assertEqual(import_service.importer_lignes(c, self.csv("reference,quantite\nA,2\nB,1\n")), 2)
        self.assertEqual(len(commande_service.lignes(c)), 2)

    def test_importer_lignes_tout_ou_rien(self):
        self.make_product("A")
        c = commande_service.creer(self.make_customer())
        with self.assertRaises(ValueError):
            import_service.importer_lignes(c, self.csv("reference,quantite\nA,2\nNOPE,1\n"))
        self.assertEqual(commande_service.lignes(c), [])


class TestBackup(BaseTestCase):
    def test_aller_retour(self):
        categorie_service.ajouter("Avant")
        f = paths.DATA_DIR / "b.db"
        backup_service.sauvegarder(f)
        categorie_service.ajouter("Apres")
        backup_service.restaurer(f)
        noms = [c["name"] for c in categorie_service.lister()]
        self.assertIn("Avant", noms)
        self.assertNotIn("Apres", noms)
        self.assertTrue(list(paths.backups_dir().glob("avant_restauration_*.db")))

    def test_restaurer_fichier_invalide(self):
        bad = paths.DATA_DIR / "bad.db"
        bad.write_text("pas une base")
        with self.assertRaises(ValueError):
            backup_service.restaurer(bad)
        sq = paths.DATA_DIR / "autre.db"
        c = sqlite3.connect(sq)
        c.execute("CREATE TABLE x(a)")
        c.close()
        with self.assertRaises(ValueError):
            backup_service.restaurer(sq)

    def test_restaurer_seller_refuse(self):
        f = paths.DATA_DIR / "b.db"
        backup_service.sauvegarder(f)
        self.login_seller()
        with self.assertRaises(ValueError):
            backup_service.restaurer(f)

    def test_auto_une_fois_par_jour_et_force(self):
        p1 = backup_service.sauvegarde_auto_si_necessaire()
        self.assertTrue(p1)
        categorie_service.ajouter("Nouvelle")
        self.assertIsNone(backup_service.sauvegarde_auto_si_necessaire())
        backup_service.sauvegarde_auto_si_necessaire(force=True)
        conn = sqlite3.connect(p1)
        noms = [r[0] for r in conn.execute("SELECT name FROM category")]
        conn.close()
        self.assertIn("Nouvelle", noms)

    def test_purge_7_jours(self):
        d = paths.backups_dir()
        d.mkdir(parents=True)
        vieux = d / ("auto_%s.db" % (date.today() - timedelta(days=10)).strftime("%Y%m%d"))
        recent = d / ("auto_%s.db" % (date.today() - timedelta(days=3)).strftime("%Y%m%d"))
        vieux.write_text("x")
        recent.write_text("x")
        backup_service.sauvegarde_auto_si_necessaire()
        self.assertFalse(vieux.exists())
        self.assertTrue(recent.exists())


class TestDivers(BaseTestCase):
    def facture(self):
        p, c = self.make_product("P1"), self.make_customer("A&B <test>")
        cmd = commande_service.creer(c)
        commande_service.ajouter_ligne(cmd, p, 3)
        commande_service.valider(cmd)
        return facture_service.creer(cmd, "10")

    def test_societe(self):
        parametre_service.save_societe("Ma Société", "Rue 1", "0600", "123", "456")
        self.assertEqual(parametre_service.get_societe()["nom"], "Ma Société")
        with self.assertRaises(ValueError):
            parametre_service.save_societe("")
        self.login_seller()
        with self.assertRaises(ValueError):
            parametre_service.save_societe("X")

    def test_pdf_caracteres_speciaux(self):
        try:
            import reportlab  # noqa: F401
        except ImportError:
            self.skipTest("reportlab non installé")
        parametre_service.save_societe("Dupont & <Fils>", "1 rue <A>&B")
        out = paths.DATA_DIR / "f.pdf"
        pdf_service.generer_facture(self.facture(), out)
        self.assertTrue(out.read_bytes().startswith(b"%PDF"))

    def test_dashboard(self):
        f = self.facture()
        facture_service.payer(f, "100", "cash")
        r = dashboard_service.resume_mois()
        self.assertEqual(r["chiffre_affaires_ht_cents"], 23000)
        self.assertEqual(r["total_ttc_mois_cents"], 27600)
        self.assertEqual(r["encaisse_ttc_cents"], 10000)
        self.assertEqual(r["reste_a_encaisser_cents"], 17600)
        self.assertEqual(r["marge_cents"], 23000 - 3 * 5000)
        self.assertEqual(r["chiffre_affaires_ht"], 230.0)
        self.assertEqual(len(r["ventes_par_jour"]), 1)
        self.assertEqual(dashboard_service.resume_mois("2000-01-15")["nb_factures"], 0)

    def test_ai_non_configuree(self):
        with self.assertRaises(ValueError):
            ai_service.analyser()
