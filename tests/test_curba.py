"""Curba de randament (zona 7): potrivirea pe puncte sintetice, abaterea, semnul „+1 p.”, ziua reală."""
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import curba, emisiuni
from mymoneylab.dobanda import Emisiune


def punct(simbol, t, y, pret=D(100)):
    return curba.Punct(simbol, D(t), D(y), pret, 100, date(2026, 11, 4))


class Potrivire(unittest.TestCase):
    def test_puncte_pe_o_curba_dau_coeficientii_ei(self):
        adevarata = curba.Curba(D("7.9"), D("-1.4"), D("0.35"), D(0), D(10))
        puncte = [punct(f"X{i}", t, adevarata(D(t))) for i, t in enumerate(("0.6", "1.5", "3", "5.3", "9.9"))]
        c = curba.potriveste(puncte)
        for gasit, dat in ((c.b0, "7.9"), (c.b1, "-1.4"), (c.b2, "0.35")):
            self.assertAlmostEqual(gasit, D(dat), places=12)
        self.assertEqual((c.t_min, c.t_max), (D("0.6"), D("9.9")))

    def test_capetele_formulei(self):
        # t → 0: f1 → 1, f2 → 0, deci y → b0 + b1; t mare: y → b0
        c = curba.Curba(D(8), D(-2), D(1), D(0), D(100))
        self.assertAlmostEqual(c(D("0.0001")), D(6), places=3)
        self.assertAlmostEqual(c(D(100)), D(8), places=1)

    def test_prea_putine_puncte_sau_durate(self):
        with self.assertRaisesRegex(ValueError, "3 emisiuni"):
            curba.potriveste([punct("A", 1, 7), punct("B", 2, 7), punct("C", 3, 7)])
        with self.assertRaisesRegex(ValueError, "2 durate"):
            curba.potriveste([punct(s, t, 7) for s, t in (("A", 1), ("B", 1), ("C", 2), ("D", 2))])


class Abatere(unittest.TestCase):
    def test_peste_curba_inseamna_mai_ieftin_in_lei(self):
        e = Emisiune("R2810A", D("6.6"), date(2026, 10, 14), date(2028, 10, 14), (), D(100))
        lista = {"R2810A": emisiuni.Listare(e, date(2026, 10, 15), 1, "RON")}
        c = curba.Curba(D(7), D(0), D(0), D(0), D(10))
        dec = date(2026, 11, 4)
        t = D((e.scadenta - dec).days) / 365
        for y, semn in ((D("7.5"), 1), (D("6.5"), -1)):
            pret = curba.randament.pret_net(e, y, dec)
            a, = curba.abateri([curba.Punct("R2810A", t, y, pret, 1, dec)], c, lista)
            self.assertAlmostEqual(a.puncte, (y - 7), places=12)
            self.assertEqual(a.lei > 0, semn > 0)


class CuponMajorat(unittest.TestCase):
    def test_pe_emisiunile_reale(self):
        m = curba.cupon_majorat(emisiuni.din_2025(emisiuni.incarca()))
        self.assertTrue({"R2706B", "R2707B", "R2712D", "R2805B", "R2810B"} <= m)
        # R2805A are cuponul 7,40 ca R2805B, dar altă scadență (21.05, nu 20.05)
        self.assertFalse({"R2706A", "R2707C", "R2805A", "R2805C", "R3606A"} & m)


class ZiuaReala(unittest.TestCase):
    def test_2_noiembrie(self):
        # recalculat independent, în float, cu regula lui Cramer: 7,954042 −1,324049 −0,085145, pe 50 de emisiuni
        # (46 până la datele de referință de pe bvb.ro, 9.11.2026: 7,89 −1,400281 +0,354936); R2810A la 100,29,
        # curba 7,2225 la 1,9452 ani (Cramer), deci −1,41 lei
        lista = emisiuni.din_2025(emisiuni.incarca())
        pe_zi, _ = curba.puncte_pe_zile()
        zi = date(2026, 11, 2)
        c = curba.potriveste(pe_zi[zi])
        self.assertEqual(len(pe_zi[zi]), 50)
        for gasit, dat in ((c.b0, "7.954042"), (c.b1, "-1.324049"), (c.b2, "-0.085145")):
            self.assertAlmostEqual(gasit, D(dat), places=5)
        a = next(a for a in curba.abateri(pe_zi[zi], c, lista) if a.punct.simbol == "R2810A")
        self.assertAlmostEqual(a.lei, D("-1.41"), places=2)


if __name__ == "__main__":
    unittest.main()


class ExemplulDinSpec(unittest.TestCase):
    """B14 (auditul din 11.11.2026), exemplul 7 din `SPEC.md`: R2805A 6,16% față de R2805B 7,18% și R2807A 6,01% față
    de R2807B 7,11% (Brokerul, data paginii necunoscută). Codul dă, pe închiderile REGT din zilele în care s-au
    tranzacționat amândouă, până la 2.11.2026 (`docs/Curba.md`, „Exemplul din SPEC”): diferența de ~1 punct apare în
    unele zile, nu pe mediană."""

    def test_perechile_a_b(self):
        from statistics import median
        from mymoneylab import istoric_lipit, randament, zile_bursa
        from mymoneylab.exercitiu_sub_piata import zile_bursa_reg
        lista, calendar, pana = emisiuni.incarca(), zile_bursa.incarca(), date(2026, 11, 2)
        for a, b, n, med, mic, mare, b_peste in (("R2805A", "R2805B", 37, "0.02", "-0.57", "4.93", 19),
                                                 ("R2807A", "R2807B", 45, "0.36", "-0.88", "2.18", 30)):
            y = {}
            for s in (a, b):
                ist = istoric_lipit.pana_la(istoric_lipit.incarca(s), pana)
                y[s] = {z.zi: randament.randament(lista[s].emisiune, z.inchidere, calendar.decontare(z.zi))
                        for z in zile_bursa_reg(ist)}
            d = [y[b][z] - y[a][z] for z in sorted(set(y[a]) & set(y[b]))]
            with self.subTest(pereche=(a, b)):
                self.assertEqual((len(d), round(median(d), 2), round(min(d), 2), round(max(d), 2),
                                  sum(x > 0 for x in d)), (n, D(med), D(mic), D(mare), b_peste))
