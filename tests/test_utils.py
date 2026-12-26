import unittest
from utils.money import calculer_lignes, format_dh, repartir_remise, to_centimes


class TestMoney(unittest.TestCase):
    def test_to_centimes(self):
        self.assertEqual(to_centimes("12,50"), 1250)
        self.assertEqual(to_centimes("12.505"), 1251)  # half up
        self.assertEqual(to_centimes(80), 8000)
        self.assertEqual(to_centimes(0.1), 10)
        for bad in ("", "abc", None, True):
            with self.assertRaises(ValueError):
                to_centimes(bad)

    def test_format(self):
        self.assertEqual(format_dh(123456), "1 234,56 DH")
        self.assertEqual(format_dh(5), "0,05 DH")
        self.assertEqual(format_dh(-250), "-2,50 DH")

    def test_remise_plus_grand_reste(self):
        parts = repartir_remise([100, 100, 100], 100)
        self.assertEqual(sum(parts), 100)
        self.assertEqual(sorted(parts), [33, 33, 34])
        self.assertEqual(sum(repartir_remise([333, 777, 1], 501)), 501)
        with self.assertRaises(ValueError):
            repartir_remise([100], 101)

    def test_exemple_chiffre(self):
        _, t = calculer_lignes([{"quantity": 3, "unit_price": 8000, "vat_rate": 20}], 1000)
        self.assertEqual((t["total_ht"], t["total_tva"], t["total_ttc"]), (23000, 4600, 27600))
