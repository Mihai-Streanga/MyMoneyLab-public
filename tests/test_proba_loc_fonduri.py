"""Proba locului în grup pe BET-FI (`proba_loc_fonduri`), numai pe date sintetice: regulile fixate în plan
(un document de lucru privat, secțiunea 4)."""
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import proba_loc_fonduri as plf


def luni(prima: str, n: int) -> list:
    a, l, rez = int(prima[:4]), int(prima[5:7]), []
    for _ in range(n):
        rez.append(f"{a}-{l:02d}")
        a, l = (a + 1, 1) if l == 12 else (a, l + 1)
    return rez


class Scorul(unittest.TestCase):
    def test_raportul_pe_vuan_lunii_dinainte(self):
        pp = [("2020-01-15", 1.0), ("2020-01-31", 2.0), ("2020-02-28", 3.0)]
        r = plf.rapoarte(pp, {"2019-12": 4.0, "2020-01": 6.0})
        self.assertEqual(r, {"2020-01": 0.5, "2020-02": 0.5})   # ultima zi a lunii / VUAN-ul lunii t−1

    def test_luna_dinainte_si_ultima_zi(self):
        self.assertEqual(plf.luna_dinainte("2020-01"), "2019-12")
        self.assertEqual(plf.ultima_zi("2024-02"), date(2024, 2, 29))

    def test_cel_putin_36_de_luni_de_istorie(self):
        ll = luni("2017-01", 40)
        rr = {"A": {l: 1.0 for l in ll}, "B": {l: 1.0 for l in ll[5:]}, "C": {l: 1.0 for l in ll}}
        self.assertEqual(sorted(plf.scoruri_la(rr, ll[36])), ["A", "C"])     # B are numai 31 de luni înainte
        self.assertEqual(plf.scoruri_la(rr, ll[35]), {})                     # A și C au 35: nimeni

    def test_cel_mai_ieftin_ia_scorul_cel_mai_mare(self):
        ll = luni("2017-01", 37)
        rr = {"A": {l: 0.5 for l in ll}, "B": {l: 0.8 for l in ll}, "C": {l: 0.8 for l in ll}}
        rr["A"][ll[-1]] = 0.4          # A, cel mai mic P/VUAN și sub mediana proprie
        rr["C"][ll[-1]] = 1.0          # C, cel mai scump și peste mediana proprie
        sc = plf.scoruri_la(rr, ll[-1])
        self.assertEqual(sc["A"], (1.0, 1.0, 1.0))
        self.assertEqual(sc["C"], (0.0, 0.0, 0.0))
        self.assertEqual(sc["B"], (0.5, 0.5, 0.5))

    def test_istoria_tine_cel_mult_120_de_luni(self):
        ll = luni("2010-01", 131)
        rr = {s: {l: 1.0 for l in ll} for s in "ABC"}
        for l in ll[:10]:
            rr["A"][l] = 100.0          # lunile vechi, peste 120: nu mută mediana
        self.assertEqual(plf.scoruri_la(rr, ll[-1])["A"][2], 0.5)


class Dividendele(unittest.TestCase):
    def test_reinvestit_in_ziua_ex(self):
        pp = [("2020-01-02", 10.0), ("2020-01-03", 9.0), ("2020-01-06", 9.0)]
        s = plf.serie_cu_dividende(pp, [("2020-01-03", D("1")), ("2015-01-01", D("5"))])
        self.assertEqual([x.inchidere_ajustata for x in s], [D("10.0"), D("10.0"), D("10.0")])
        self.assertEqual(s[0].data, date(2020, 1, 2))

    def test_ex_intr_o_zi_fara_sedinta_trece_pe_urmatoarea(self):
        pp = [("2020-01-03", 10.0), ("2020-01-06", 9.0)]
        s = plf.serie_cu_dividende(pp, [("2020-01-04", D("1"))])
        self.assertEqual(s[1].inchidere_ajustata, D("10.0"))


class Masurile(unittest.TestCase):
    def test_corelatia(self):
        x = {"A": 3, "B": 2, "C": 1}
        self.assertAlmostEqual(plf.corelatie(x, {"A": 0.3, "B": 0.2, "C": 0.1}), 1.0)
        self.assertAlmostEqual(plf.corelatie(x, {"A": 0.1, "B": 0.2, "C": 0.3}), -1.0)
        self.assertIsNone(plf.corelatie({"A": 1, "B": 2}, {"A": 1, "B": 2}))
        self.assertIsNone(plf.corelatie(x, {"A": 1, "B": 1, "C": 1}))

    def test_locul_1_si_ultimul(self):
        self.assertEqual(plf.sus_jos({"A": 0.9, "B": 0.5, "C": 0.1, "D": 0.4, "E": 0.6}), ("A", "C"))

    def test_masuri_si_verdict(self):
        sc = {"A": 0.9, "B": 0.5, "C": 0.1}
        bun = {"A": 0.2, "B": 0.1, "C": 0.0}
        ll = ["2020-01", "2023-01"]               # câte una în fiecare jumătate
        m = plf.masuri({l: sc for l in ll}, {l: bun for l in ll})
        self.assertAlmostEqual(m["2020-01"][0], 1.0)
        self.assertAlmostEqual(m["2020-01"][1], 0.2)
        self.assertEqual(plf.verdict(m), (True, (True, True, True)))
        rau = {"A": 0.0, "B": 0.1, "C": 0.2}
        m2 = plf.masuri({"2020-01": sc, "2023-01": sc}, {"2020-01": bun, "2023-01": rau})
        trece, cc = plf.verdict(m2)
        self.assertFalse(trece)
        self.assertFalse(cc[2])                   # a doua jumătate, pe minus

    def test_fara_castig_luna_nu_se_judeca(self):
        m = plf.masuri({"2020-01": {"A": 1, "B": 0.5, "C": 0}}, {"2020-01": {"A": None, "B": 0.1, "C": 0.0}})
        self.assertEqual(m, {})

    def test_strategia_pe_an(self):
        ll = luni("2020-01", 24)
        sc = {l: {"A": 1.0, "B": 0.0, "C": 0.5} for l in ll}
        cs = {l: {"A": 0.21, "B": 0.0, "C": 0.0} for l in ll}
        st = plf.strategie(sc, cs, ll)
        a, b, n = st["2020-01"]
        self.assertEqual(n, 2)
        self.assertAlmostEqual(a, 0.21)
        self.assertAlmostEqual(b, 0.07)


if __name__ == "__main__":
    unittest.main()
