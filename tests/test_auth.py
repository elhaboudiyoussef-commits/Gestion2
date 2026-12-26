from services import auth_service as a
from services import achat_service
from tests.base import BaseTestCase


class TestAuth(BaseTestCase):
    def test_hash(self):
        h = a._hash("secret")
        self.assertTrue(a._verify("secret", h))
        self.assertFalse(a._verify("autre", h))
        self.assertNotEqual(h, a._hash("secret"))  # random salt

    def test_creer_admin_une_fois(self):
        self.assertFalse(a.besoin_admin())
        with self.assertRaises(ValueError):
            a.creer_admin("autre", "abcd1234")

    def test_login_faux(self):
        for u, p in (("admin", "faux"), ("inconnu", "admin1234")):
            with self.assertRaises(ValueError):
                a.login(u, p)

    def test_login_ok(self):
        u = a.login("admin", "admin1234")
        self.assertEqual(u["role"], "admin")
        self.assertTrue(a.est_admin())
        a.logout()
        self.assertIsNone(a.current_user())

    def test_mot_de_passe_court(self):
        with self.assertRaises(ValueError):
            a.creer_utilisateur("x", "123", "seller")

    def test_suppression_soi_meme(self):
        with self.assertRaises(ValueError):
            a.supprimer_utilisateur(a.current_user()["id"])

    def test_suppression_dernier_admin(self):
        a.creer_utilisateur("v", "vend1234", "seller")
        a.login("v", "vend1234")
        with self.assertRaises(ValueError):  # seller can't delete anyway
            a.supprimer_utilisateur(1)
        a.login("admin", "admin1234")
        a.creer_utilisateur("admin2", "admin5678", "admin")
        a.login("admin2", "admin5678")
        a.supprimer_utilisateur(1)  # allowed: 2 admins
        with self.assertRaises(ValueError):
            a.supprimer_utilisateur(a.current_user()["id"])

    def test_suppression_avec_historique(self):
        a.creer_utilisateur("v", "vend1234", "seller")
        uid = [u for u in a.lister_utilisateurs() if u["username"] == "v"][0]["id"]
        a.login("v", "vend1234")
        self.make_customer()  # no history for customer; create an order
        from services import commande_service
        commande_service.creer(1)
        a.login("admin", "admin1234")
        with self.assertRaises(ValueError) as cm:
            a.supprimer_utilisateur(uid)
        self.assertIn("historique", str(cm.exception))

    def test_suppression_sans_historique(self):
        a.creer_utilisateur("v", "vend1234", "seller")
        uid = [u for u in a.lister_utilisateurs() if u["username"] == "v"][0]["id"]
        a.supprimer_utilisateur(uid)
        self.assertEqual(len(a.lister_utilisateurs()), 1)

    def test_roles_seller_refuse(self):
        self.login_seller()
        with self.assertRaises(ValueError):
            a.creer_utilisateur("z", "zzzz1234", "seller")
        with self.assertRaises(ValueError):
            achat_service.recevoir_achat(1, [])
