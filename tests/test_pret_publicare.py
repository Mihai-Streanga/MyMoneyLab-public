import unittest
from datetime import date, datetime, time

from mymoneylab import pret_publicare as pp

# ședințe: luni 9.11 … vineri 13.11, luni 16.11
ZILE = [date(2026, 11, d) for d in (9, 10, 11, 12, 13, 16)]


class Ferestre(unittest.TestCase):
    def test_dimineata_reactioneaza_ziua_publicarii(self):
        self.assertEqual(pp.ferestre(ZILE, date(2026, 11, 11), time(8, 4)), (1, 2))

    def test_in_sedinta_ref_ieri_si_plus_unu_maine(self):
        self.assertEqual(pp.ferestre(ZILE, date(2026, 11, 11), time(13, 5)), (1, 3))

    def test_seara_ref_ziua_publicarii(self):
        self.assertEqual(pp.ferestre(ZILE, date(2026, 11, 11), time(17, 45)), (2, 3))

    def test_fara_ora_ca_in_sedinta(self):
        self.assertEqual(pp.ferestre(ZILE, date(2026, 11, 11), None), (1, 3))

    def test_in_weekend(self):
        self.assertEqual(pp.ferestre(ZILE, date(2026, 11, 14), None), (4, 5))
        self.assertEqual(pp.ferestre(ZILE, date(2026, 11, 14), time(8, 0)), (4, 5))

    def test_fara_sedinte_aproape(self):
        self.assertIsNone(pp.ferestre(ZILE, date(2026, 11, 16), None))        # nicio ședință după
        self.assertIsNone(pp.ferestre(ZILE, date(2026, 11, 9), None))         # nicio ședință înainte
        self.assertIsNone(pp.ferestre([date(2026, 1, 5), date(2026, 3, 2)], date(2026, 2, 10), None))


class Miscari(unittest.TestCase):
    def test_titlul_si_fata_de_piata(self):
        zile = [date(2026, 11, d) for d in range(2, 28)]
        x = [100.0 + i for i in range(len(zile))]
        m = pp.miscari(zile, x, 6, 7)
        self.assertAlmostEqual(m["inainte"], 106 / 101 - 1)
        self.assertAlmostEqual(m[1], 107 / 106 - 1)
        self.assertAlmostEqual(m[5], 111 / 106 - 1)
        self.assertIsNone(m[20])                                            # +20 = indicele 26, seria are 0 … 25
        piata = ([zile[0], zile[6], zile[7]], [50.0, 50.0, 51.0])            # după 7, fondul rămâne la ultima
        f = pp.miscari(zile, x, 6, 7, piata=piata)
        self.assertAlmostEqual(f[1], 107 / 106 - 1 - 0.02)
        self.assertAlmostEqual(f["inainte"], 106 / 101 - 1)


class Restul(unittest.TestCase):
    def test_ora_din_adresa(self):
        self.assertEqual(pp.moment("https://bvb.ro/infocont/infocont26/TEL_20261112170035_Pachet.pdf (9L)"),
                         datetime(2026, 11, 12, 17, 0, 35))
        self.assertIsNone(pp.moment("date/piata/rezultate/rezultate-la-zi.csv (FP, 9 luni)"))

    def test_treptele(self):
        self.assertEqual(pp.treapta(0.10, True), "≥ +10%")
        self.assertEqual(pp.treapta(0.0, False), "0 … +10%")
        self.assertEqual(pp.treapta(-0.10, False), "≤ −10%")
        self.assertEqual(pp.treapta(None, True), "anul trecut pierdere, mai bine")

    def test_rezumat(self):
        self.assertEqual(pp.rezumat([0.1, None, -0.2, 0.3]), (3, 0.1, 0.2 / 3, 2 / 3))
        self.assertIsNone(pp.rezumat([None]))

    def test_publicarile_p9_au_ora_si_sansa(self):
        pp9 = pp.p9()
        self.assertGreaterEqual(len(pp9), 14)
        self.assertTrue(all(x.ora is not None and x.p is not None for x in pp9))


if __name__ == "__main__":
    unittest.main()
