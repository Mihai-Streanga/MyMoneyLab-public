"""Istoria firmei (etapa G, pasul 1): pragurile din plan, pe date făcute de mână."""
import unittest
from datetime import date, timedelta
from decimal import Decimal

from mymoneylab import istoria_firmei as ist
from mymoneylab import pagina
from mymoneylab.dividende_bvb import Plata


class Pragurile(unittest.TestCase):
    def test_pragurile_din_plan(self):
        # un document de lucru privat, „Pasul 1: pragurile” (d910748), fixate înaintea codului
        self.assertEqual((ist.ORIZONTURI, ist.MIN_CAZURI, ist.DIFERENTA_MARE, ist.LUNA, ist.PRAG_LUNA),
                         ((20, 60), 5, 0.20, 20, 0.10))
        self.assertEqual((ist.RULARI, ist.SAMANTA, ist.PIATA), (1000, 2026, "BET-TR"))
        self.assertEqual(ist.BANDA, 1.1)
        self.assertEqual(pagina.BANDA(ist.BANDA), 1)          # aceeași bandă ca aplicația
        self.assertEqual(pagina.BANDA(1 / ist.BANDA), -1)

    def test_universul(self):
        u = ist.universul()
        self.assertEqual(len(u), 33)
        self.assertTrue(set(ist.IN_PLUS) <= set(u))


class Dividendul(unittest.TestCase):
    def test_banda(self):
        f = ist.felul_dividendului
        self.assertEqual(f(110, 100, 2020), ist.MARIT)
        self.assertIsNone(f(109, 100, 2020))
        self.assertEqual(f(100 / 1.1, 100, 2020), ist.TAIAT)
        self.assertIsNone(f(92, 100, 2020))                    # −8%: în banda „egal”
        self.assertEqual(f(None, 100, 2024), ist.OPRIT)
        self.assertIsNone(f(None, 100, 2025))                  # plățile pe 2025 pot fi necitite
        self.assertIsNone(f(50, None, 2020))                   # fără dividend pe N−1: nu e întâmplare

    def test_divizarea_nu_iese_taiat(self):
        # TGN, 2022: 11,8 mil. → 188,4 mil. de acțiuni; pe acțiune, −95%; pe total, −24%
        numere = {(2022, 5): {"X": Decimal(100)}, (2023, 5): {"X": Decimal(1600)}}
        pl = [Plata("X", date(2022, 6, 22), Decimal("16"), 2021), Plata("X", date(2023, 6, 27), Decimal("0.95"), 2022)]
        t = ist.totaluri_dividend(pl, numere, "X")
        self.assertEqual(t, {2021: 1600.0, 2022: 1520.0})
        self.assertIsNone(ist.felul_dividendului(t[2022], t[2021], 2022))      # −5% pe total: egal, deși −94% pe acțiune
        numere[(2023, 5)]["X"] = Decimal(1000)
        t = ist.totaluri_dividend(pl, numere, "X")
        self.assertEqual(ist.felul_dividendului(t[2022], t[2021], 2022), ist.TAIAT)

    def test_numarul_lipsa_scoate_anul(self):
        pl = [Plata("X", date(2015, 6, 1), Decimal("1"), 2014)]
        self.assertEqual(ist.totaluri_dividend(pl, {(2016, 11): {"X": Decimal(5)}}, "X"), {})


class Lunile(unittest.TestCase):
    def test_caderile_nu_se_suprapun(self):
        zile = [date(2017, 1, 2) + timedelta(days=i) for i in range(100)]
        tr = [100.0] * 30 + [85.0] * 70                        # o singură cădere, ținută 20 de ședințe
        c = ist.cazuri_luna(zile, tr)
        self.assertEqual([(x[0], x[2]) for x in c], [(ist.CADERE, 30)])
        tr = [100.0] * 30 + [85.0] * 20 + [100.0] * 20 + [80.0] * 30
        c = [x for x in ist.cazuri_luna(zile, tr) if x[0] == ist.CADERE]
        self.assertEqual([x[2] for x in c], [30, 70])          # a doua, după alte 20 de ședințe

    def test_inainte_de_bet_tr_nu_se_numara(self):
        zile = [date(2016, 9, 1) + timedelta(days=i) for i in range(40)]
        tr = [100.0] * 25 + [80.0] * 15
        self.assertEqual(ist.cazuri_luna(zile, tr), [])


class Masurile(unittest.TestCase):
    def test_miscarea_si_piata(self):
        zile = [date(2020, 1, 1) + timedelta(days=i) for i in range(30)]
        tr = [100.0 + i for i in range(30)]
        pz = ([date(2020, 1, 1), date(2020, 1, 21)], [1000.0, 1100.0])
        r, b = ist.miscare(zile, tr, 0, 1, 20, pz)
        self.assertAlmostEqual(r, 0.20)
        self.assertAlmostEqual(b, 0.10)
        self.assertIsNone(ist.miscare(zile, tr, 0, 1, 40, pz))                 # fără 40 de ședințe după
        self.assertIsNone(ist.miscare(zile, tr, 5, 6, 20, pz)[1])              # după ultima zi a indicelui

    def test_diferenta_mare(self):
        rp = {"n": 2000, "sus": 0.60}
        self.assertTrue(ist.mare({"n": 5, "sus": 0.40}, rp))
        self.assertFalse(ist.mare({"n": 4, "sus": 0.0}, rp))                   # prea puține
        self.assertFalse(ist.mare({"n": 9, "sus": 0.45}, rp))

    def test_norocul_se_reface(self):
        sus = [i % 2 == 0 for i in range(200)]
        m = lambda n, s: {"n": n, "sus": s, "mediana": 0, "n_bet": 0, "peste_bet": None, "mediana_bet": None}
        f = {"masuri": {ist.OARECARE: {k: m(200, 0.5) for k in ist.ORIZONTURI},
                        **{fel: {k: (m(6, 0.9) if fel == ist.PESTE else None) for k in ist.ORIZONTURI} for fel in ist.FELURI}},
             "sus_toate": {k: sus for k in ist.ORIZONTURI}}
        a, b = ist.noroc({"X": f}, 200), ist.noroc({"X": f}, 200)
        self.assertEqual(a, b)                                                 # sămânța fixă
        n, mari, e = a[20]
        self.assertEqual((n, mari), (1, 1))
        self.assertGreater(e, 0.1)                                             # cu 6 cazuri, 20 de puncte vin des din noroc
        self.assertLess(e, 0.9)


class PeFisa(unittest.TestCase):
    def test_sectiunea(self):
        self.assertIn(("istoria", "Istoria firmei"), pagina.PARTI_COMPANIE)
        d = ist.citeste()
        self.assertIsNotNone(d)
        h = pagina.html_istoria("TGN", d)
        for x in ("o zi oarecare", ist.PESTE, ist.CADERE, "Din noroc", "d910748", "Cazurile, pe fiecare fel"):
            self.assertIn(x, h)
        self.assertNotIn('class="bine"', h)                                    # fără culori (planul)
        self.assertNotIn('class="rau"', h)
        self.assertIn("nu e printre ele", pagina.html_istoria("BRK", d))
