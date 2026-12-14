"""Cât contează fiecare rând al scorului fundamental (`fundamental_factori`): măsurile, pe cifre făcute de mână."""
import unittest
from datetime import date

from mymoneylab import fundamental_factori as ff


class Masuri(unittest.TestCase):
    def test_spearman(self):
        self.assertAlmostEqual(ff.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1)
        self.assertAlmostEqual(ff.spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1)
        self.assertAlmostEqual(ff.spearman([1, 2, 3], [5, 50, 6]), 0.5)    # rangurile 0,1,2 față de 0,2,1
        self.assertIsNone(ff.spearman([1, 1, 1], [1, 2, 3]))                  # fără variație
        self.assertIsNone(ff.spearman([1, 2], [1, 2]))

    def test_treimile(self):
        # cifra 1..6: treimea de jos (1, 2) câștigă 0 și 0,1; cea de sus (5, 6), 0,3 și 0,5
        self.assertAlmostEqual(ff.treimi_dif([1, 2, 3, 4, 5, 6], [0, 0.1, 0.2, 0.2, 0.3, 0.5]), 0.35)

    def test_masoara_sensul_si_punctele(self):
        z1, z2 = date(2020, 1, 31), date(2020, 2, 29)
        randuri, castig = {}, {}
        for k in range(12):                       # luna 1: P/E față de mediană mai mic → câștig mai mare
            randuri[(f"S{k}", z1)] = ({14: 0.5 + k / 10}, {14: 1 if k < 3 else -1 if k > 8 else 0})
            castig[("E12", f"S{k}", z1)] = 0.3 - k / 50
        for k in range(5):                        # luna 2: sub MIN_TITLURI, nu intră la corelație
            randuri[(f"T{k}", z2)] = ({14: 1.0}, {14: 0})
            castig[("E12", f"T{k}", z2)] = 0.0
        m = ff.masoara(randuri, castig, 14, "E12")
        self.assertEqual((m.luni, m.pe_plus), (1, 1))
        self.assertAlmostEqual(m.ic, 1)           # cu minus (`SENS`), „mai ieftin” = „mai bine”
        self.assertAlmostEqual(m.dupa_plus[0], 0.3 - 1 / 50)       # k = 0, 1, 2
        self.assertEqual(m.dupa_plus[1], 3)
        self.assertEqual(m.dupa_minus[1], 3)       # k = 9, 10, 11
        self.assertGreater(m.treimi, 0)
        self.assertEqual(ff.masoara(randuri, castig, 14, "E6").luni, 0)   # fără câștig în 6 luni

    def test_punctele_din_cifre(self):
        x = {1: -11.7, 13: 3.92, 14: 2.17, 15: 3.57, 20: 1.35, 25: 2.46, 27: 200.0, 28: 13.27}
        p = ff.puncte(x, 7.95, False, True)       # ca în ediția TGN din 16.11.2026, cu reperul 7,95
        self.assertEqual(p, {1: -2, 13: -2, 14: -2, 15: -1, 20: 0, 25: -1, 27: 1, 28: 2})
        self.assertEqual(ff.puncte({**x, 20: None, 27: None}, 7.95, True, False)[20], -1)
        self.assertEqual(ff.puncte({**x, 27: None}, 7.95, False, False)[27], 0)
        self.assertIsNone(ff.puncte(x, None, False, True)[13])


if __name__ == "__main__":
    unittest.main()
