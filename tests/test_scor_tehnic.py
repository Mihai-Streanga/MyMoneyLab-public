# tests/test_scor_tehnic.py — scorul tehnic: mecanica probei din planul comis înainte
# (un document de lucru privat): fără privit în viitor, câștigul net, alegerea, verdictul
import math
import random
import unittest
from datetime import date, timedelta

from mymoneylab import intrare_iesire as ii, scor_tehnic as st, tehnic

ZI = date(2026, 11, 16)


def _zi(sim, semne, avantaj, buc="alegere"):
    s = {r.cod: 0 for r in st.RANDURI}
    s.update(semne)
    return st.Zi(sim, date(2019, 1, 1), buc, avantaj, avantaj, s)


class FaraViitor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = tehnic.serie("TGN").pana(ZI)
        cls.ext = (tehnic.bet_la_zi(), st.bet_tr(), ii.rezultate_lui("TGN"), st.Latimea())
        cls.tot = st.semne(cls.s, *cls.ext)

    def test_seria_taiata_da_aceleasi_semne(self):
        # pe zile alese la întâmplare: semnul socotit pe istoricul tăiat la zi = cel din calculul pe tot istoricul
        rnd = random.Random(5)
        zile = rnd.sample(range(tehnic.DE_LA, len(self.s.zile) - 1), 12)
        for i in zile:
            taiat = st.semne(self.s.pana(self.s.zile[i]), *self.ext)
            for c, v in self.tot.items():
                self.assertEqual(taiat[c][-1], v[i], f"{c} pe {self.s.zile[i]}")

    def test_tgn_azi_ca_in_analiza(self):
        # docs/TGN-analiza-tehnica.md, pe 16.11.2026: MA50 < MA200, MACD sub semnal, SAR peste preț, 12−1 pe plus,
        # 3 luni pe minus, lățimea 58 din 89, OBV pe 50 de ședințe în coborâre, stocasticul 13,3
        azi = {c: v[-1] for c, v in self.tot.items()}
        self.assertEqual({c: azi[c] for c in ("T1", "T2", "T3", "T4", "I1", "I3", "P2", "V1", "O1", "O2", "N1")},
                         {"T1": 0, "T2": -1, "T3": -1, "T4": -1, "I1": 1, "I3": -1, "P2": 1, "V1": -1, "O1": 0,
                          "O2": 1, "N1": 0})

    def test_latimea_ca_tehnic(self):
        lat = self.ext[3]
        for d in (ZI, date(2022, 6, 15), date(2019, 3, 1)):
            self.assertEqual(lat(d), tehnic.latimea(pana=d))


class Calcule(unittest.TestCase):
    def test_netul(self):
        self.assertAlmostEqual(st.net(1.10, 0.004, 0.004, 0.16), (0.996 * 1.10 - 1.004) / 1.004 * 0.84)
        self.assertAlmostEqual(st.net(0.95, 0.004, 0.004, 0.16), (0.996 * 0.95 - 1.004) / 1.004)

    def test_bucatile(self):
        self.assertEqual(st.bucata(date(2021, 9, 1), date(2021, 12, 31)), "alegere")
        self.assertIsNone(st.bucata(date(2021, 11, 1), date(2022, 1, 25)))
        self.assertEqual(st.bucata(date(2023, 12, 29), date(2024, 3, 1)), "J1")
        self.assertEqual(st.bucata(date(2024, 1, 3), date(2024, 4, 1)), "J2")

    def test_verdictul(self):
        self.assertEqual([st.verdict(x, 6) for x in (2, 1, 0, -1, -2)], [1, 0, 0, 0, -1])
        self.assertEqual([st.verdict(x, 5) for x in (1, -1)], [1, -1])      # o cincime din maxim, inclusiv

    def test_ponderea(self):
        self.assertEqual([st.pondere(x) for x in (0.001, 0.0149, 0.015, 0.0299, 0.03, 0.08)], [1, 1, 2, 2, 3, 3])

    def test_volatilitatea_ca_tehnic(self):
        s = tehnic.serie("TGN").pana(ZI)
        v = st.volatilitate_serie(s.tr)
        self.assertAlmostEqual(v[1000], tehnic.volatilitate(s.tr[:1001], tehnic.SEDINTE_AN))

    def test_treimile_volatilitatii(self):
        rnd = random.Random(3)
        zile = [date(2020, 1, 1) + timedelta(days=k) for k in range(300)]
        serii = {}
        for sim, sigma in (("A", 0.005), ("B", 0.02), ("C", 0.05)):
            x = [100.0]
            for _ in range(299):
                x.append(x[-1] * math.exp(rnd.gauss(0, sigma)))
            serii[sim] = tehnic.Serie(sim, zile, x, x, x, x, x, [1.0] * 300)
        r = st.volatilitati(serii)
        self.assertEqual((r["A"][-1], r["B"][-1], r["C"][-1]), (1, 0, -1))
        self.assertEqual(r["A"][tehnic.DE_LA - 1], 0)


class Alegerea(unittest.TestCase):
    def test_un_rand_pe_familie_ponderea_din_d(self):
        zile = []
        for t in "ABCDE":
            zile += [_zi(t, {"T1": 1, "T2": 1}, 0.01) for _ in range(40)]
            zile += [_zi(t, {"T1": -1, "T2": -1}, -0.01) for _ in range(40)]
            zile += [_zi(t, {"T2": 1}, -0.005) for _ in range(40)]       # T2: D = 0,0125 < T1: 0,02
            zile += [_zi(t, {"I1": 1}, 0.03) for _ in range(40)]
            zile += [_zi(t, {"I1": -1}, -0.01) for _ in range(40)]       # I1: D = 0,04
            zile += [_zi(t, {"O1": 1}, -0.01) for _ in range(40)]
            zile += [_zi(t, {"O1": -1}, 0.01) for _ in range(40)]        # O1: invers, nu intră
            zile += [_zi(t, {"V3": 1}, 0.005) for _ in range(40)]        # V3: numai plus
            zile += [_zi(t, {"N1": 1}, 0.05) for _ in range(10)]         # N1: 50 de zile < 100
            zile += [_zi(t, {"N1": -1}, -0.05) for _ in range(10)]
        self.assertEqual(st.alege(zile), {"T1": 2, "I1": 3, "V3": 1})
        self.assertEqual(st.alege([_zi("A", {"T1": 1}, 0.02, "J1")] * 200), {})   # numai alegerea contează

    def test_judecata_cere_fiecare_jumatate(self):
        zile = []
        for t in "ABCDEFGH":
            zile += [_zi(t, {"I1": 1}, 0.02, "J1") for _ in range(40)] + [_zi(t, {"I1": -1}, -0.02, "J1") for _ in range(40)]
            zile += [_zi(t, {"I1": 1}, -0.01, "J2") for _ in range(40)] + [_zi(t, {"I1": -1}, 0.01, "J2") for _ in range(40)]
        trece, lipsa, _ = st.judeca(zile, {"I1": 1})
        self.assertFalse(trece)
        self.assertTrue(any("2024–2026" in x for x in lipsa))
        self.assertFalse(any("pe toată" in x for x in lipsa))


class Rezultate(unittest.TestCase):
    """Rularea din 17.11.2026, pe istoricul până la 16.11.2026 (propunerea, „Rezultatele”)."""

    @classmethod
    def setUpClass(cls):
        from mymoneylab import studiul_zilei
        cls.zile = st.ruleaza(list(studiul_zilei.TITLURI), date(2026, 11, 17), pana=ZI)

    def test_alegerea(self):
        self.assertEqual(sum(x.bucata == "alegere" for x in self.zile), 13304)
        self.assertEqual(sum(x.bucata in ("J1", "J2") for x in self.zile), 21708)
        self.assertEqual(st.alege(self.zile), {"T3": 1, "I2": 2, "E2": 2, "V3": 3, "O1": 3})

    def test_judecata_nu_trece(self):
        trece, lipsa, cifre = st.judeca(self.zile, st.alege(self.zile))
        self.assertFalse(trece)
        self.assertEqual(len(lipsa), 6)              # avantajul și diferența, pe toată perioada și pe fiecare jumătate
        m, net_fav = cifre["toată"]
        self.assertEqual((m.n_plus, m.n_minus), (3571, 6299))
        self.assertAlmostEqual(m.a_plus, -0.010, delta=0.0005)
        self.assertAlmostEqual(m.a_plus - m.a_minus, -0.013, delta=0.0005)
        self.assertAlmostEqual(net_fav, 0.065, delta=0.0005)


if __name__ == "__main__":
    unittest.main()
