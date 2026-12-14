"""Cupoanele încasate între cumpărare și vânzare (cererea autorului, 8.11.2026: „cât câștig din cupon de când dețin”):
`calculator.cupoane_incasate`, `calculator.dobanda_detinere`, `costuri.profit(cupoane=…)`. Proba independentă: dobânda
la vânzare − la cumpărare + cupoanele = cuponul × zilele deținute / 365, pe o emisiune sintetică cu data de referință."""
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import calculator, costuri, dobanda

# sintetică: cupon 8,25%, emisă 16.07.2025, scadența 16.07.2027, data de referință a cuponului din 16.07.2026: 10.07.2026
E = dobanda.Emisiune("XSINT", D("8.25"), date(2025, 7, 16), date(2027, 7, 16), referinte=(date(2026, 7, 10),))


def castig(dec, dec_v) -> D:
    return (dobanda.dobanda_acumulata(E, dec_v) - dobanda.dobanda_acumulata(E, dec)
            + E.cupon_lei * len(calculator.cupoane_incasate(E, dec, dec_v)))


class Regula(unittest.TestCase):
    def test_cazurile_si_totalul_pe_zilele_detinute(self):
        cazuri = [  # (decontarea cumpărării, a vânzării, cupoanele care îți revin)
            (date(2026, 3, 4), date(2026, 6, 1), ()),                       # aceeași perioadă
            (date(2026, 3, 4), date(2026, 9, 3), (date(2026, 7, 16),)),     # cuponul cade între ele
            (date(2026, 3, 4), date(2026, 7, 14), (date(2026, 7, 16),)),    # vânzarea după data de referință
            (date(2026, 7, 13), date(2026, 9, 3), ()),                      # cumpărarea după data de referință
            (date(2026, 7, 11), date(2026, 7, 14), ()),                     # amândouă după ea
        ]
        for dec, dec_v, asteptat in cazuri:
            with self.subTest(dec=dec, dec_v=dec_v):
                self.assertEqual(calculator.cupoane_incasate(E, dec, dec_v), asteptat)
                self.assertAlmostEqual(castig(dec, dec_v), E.cupon_lei * (dec_v - dec).days / 365, places=20)

    def test_vanzarea_inaintea_cumpararii_nimic(self):
        self.assertEqual(calculator.cupoane_incasate(E, date(2026, 9, 3), date(2026, 3, 4)), ())


class Costuri(unittest.TestCase):
    def test_cupoanele_intra_in_dobanda_si_net_nu_in_pret(self):
        p = costuri.incarca_profiluri()["fidelis_din_2025"]
        fara = costuri.profit(p, 10, D(100), D(100), dobanda_cumparare=D(5), dobanda_vanzare=D(1),
                              baza=costuri.BAZA_CU_DOBANDA)
        cu = costuri.profit(p, 10, D(100), D(100), dobanda_cumparare=D(5), dobanda_vanzare=D(1), cupoane=D("82.5"),
                            baza=costuri.BAZA_CU_DOBANDA)
        self.assertEqual(cu.net - fara.net, D("82.5"))
        self.assertEqual(cu.dobanda - fara.dobanda, D("82.5"))
        self.assertEqual(cu.din_pret, fara.din_pret)
        self.assertEqual((cu.cupoane, fara.cupoane), (D("82.5"), 0))


class Calculator(unittest.TestCase):
    def test_r2707b_cu_cuponul_din_16_iulie(self):
        # cumpărat 2.03.2026 (decontarea 4.03), vândut 1.09.2026 (decontarea 3.09): 183 de zile, cuponul din 16.07.2026
        c = calculator.calculeaza(10, D(100), D(100), simbol="R2707B", zi=date(2026, 3, 2), zi_vanzare=date(2026, 9, 1))
        self.assertEqual(c.cupoane_incasate, (date(2026, 7, 16),))
        self.assertEqual(c.refuz_profit, "")
        r = c.variante[0].rezultat
        self.assertAlmostEqual(r.dobanda, 10 * D("8.25") * 183 / 365, places=20)
        self.assertEqual(calculator.dobanda_detinere(c), r.dobanda)
        self.assertEqual(r.net, r.vanzare.total - r.cumparare.total + D("82.5"))
        t = "\n".join(calculator.text(c))
        self.assertIn("+ cupoanele încasate = 10 × (1,1075 − 5,2212) + 10 × 8,2500 × 1 (16.07.2026)", t)
        self.assertNotIn("cuponul încasat între cumpărare și vânzare", t)

    def test_fara_ziua_vanzarii_fara_dobanda_detinerii(self):
        c = calculator.calculeaza(1, D(100), simbol="R2707B", zi=date(2026, 3, 2))
        self.assertIsNone(calculator.dobanda_detinere(c))


if __name__ == "__main__":
    unittest.main()
