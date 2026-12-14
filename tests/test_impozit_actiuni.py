"""Netul fiscal pe acțiuni (`docs/Netul-fiscal.md`, proba 1 și 2); date sintetice, refăcute de mână în comentarii."""
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import costuri, tinta_actiuni
from mymoneylab import impozit_actiuni as ia
from mymoneylab.impozit_actiuni import CUMPARARE, GRATUITE, VANZARE, Operatie


class CostMediu(unittest.TestCase):
    def test_doua_cumparari_gratuite_si_loturi_de_varste_diferite(self):
        ops = [Operatie(date(2025, 3, 1), CUMPARARE, 100, D("1005")),     # 10 lei + costuri
               Operatie(date(2025, 9, 1), CUMPARARE, 100, D("1407")),     # 14 lei + costuri
               Operatie(date(2026, 1, 15), GRATUITE, 40, D(0)),            # fără cost
               Operatie(date(2026, 4, 1), VANZARE, 150, D("2250"))]       # 15 lei, după costuri
        (v,), q, cost = ia.vanzari(ops)
        # costul mediu = 2.412 / 240 = 10,05; vândut 150 × 10,05 = 1.507,5; câștigul 742,5
        self.assertEqual(v.cost, D("1507.5"))
        self.assertEqual(v.castig, D("742.5"))
        # loturi: 100 din 1.03.2025 (396 de zile, 3%), 50 din 1.09.2025 (212 zile, 6%)
        self.assertEqual(v.parti, ((100, 396, D("0.03")), (50, 212, D("0.06"))))
        # 742,5 × 100/150 × 3% + 742,5 × 50/150 × 6% = 14,85 + 14,85 = 29,70
        self.assertEqual(v.impozit, D("29.70"))
        self.assertEqual(v.net, D("2220.30"))
        # rămân 90 (50 din septembrie, 40 gratuite), cu costul 2.412 − 1.507,5 = 904,5 (tot 10,05 pe acțiune)
        self.assertEqual((q, cost), (90, D("904.5")))

    def test_pierderea_nu_se_compenseaza(self):
        ops = [Operatie(date(2026, 1, 5), CUMPARARE, 100, D("1000")),
               Operatie(date(2026, 2, 5), VANZARE, 50, D("400")),          # pierdere 100
               Operatie(date(2026, 3, 5), VANZARE, 50, D("600"))]          # câștig 100, impozit 6
        v1, v2 = ia.vanzari(ops)[0]
        self.assertEqual((v1.castig, v1.impozit), (D(-100), D(0)))
        self.assertEqual((v2.castig, v2.impozit), (D(100), D("6.00")))

    def test_cota_dupa_ziua_vanzarii(self):
        ops = [Operatie(date(2024, 1, 5), CUMPARARE, 10, D("100")), Operatie(date(2025, 12, 30), VANZARE, 10, D("200"))]
        self.assertEqual(ia.vanzari(ops)[0][0].impozit, D("1.00"))          # 2025: 1% pe 100
        ops[1] = Operatie(date(2026, 1, 5), VANZARE, 10, D("200"))
        self.assertEqual(ia.vanzari(ops)[0][0].impozit, D("3.00"))          # 2026: 3% pe 100
        with self.assertRaises(ValueError):
            ia.vanzari([Operatie(date(2021, 1, 5), CUMPARARE, 10, D("100")),
                        Operatie(date(2022, 6, 1), VANZARE, 10, D("200"))])

    def test_un_an_de_zile_exact_e_cota_mica(self):
        ops = [Operatie(date(2026, 1, 5), CUMPARARE, 10, D("100")), Operatie(date(2027, 1, 5), VANZARE, 10, D("200"))]
        self.assertEqual(ia.vanzari(ops)[0][0].parti, ((10, 365, D("0.03")),))

    def test_vanzare_peste_cat_e_tinut_opreste(self):
        with self.assertRaises(ValueError):
            ia.vanzari([Operatie(date(2026, 1, 5), CUMPARARE, 10, D("100")),
                        Operatie(date(2026, 2, 5), VANZARE, 11, D("200"))])


class Platforma(unittest.TestCase):
    def test_precizia_avgprice(self):
        # float pe 32 de biți, apoi 4 zecimale: 10,05 rămâne 10,0500; 1.234,56785 nu are 9 cifre exacte în float32
        self.assertEqual(ia.la_precizia_platformei(D("10.05")), D("10.0500"))
        self.assertEqual(ia.la_precizia_platformei(D("1234.56785")), D("1234.5679"))


class CaExercitiile(unittest.TestCase):
    def test_un_lot_acelasi_impozit_ca_tinta_actiuni(self):
        prof = costuri.incarca_profiluri()["actiuni_bvb"]
        for zile, p1 in ((200, D("12.5")), (400, D("12.5")), (400, D("9"))):
            platit, primit_net = tinta_actiuni._lei(prof, D(10), p1, zile, D(5), D(15000))
            q = int(D(15000) / D(10))
            primit = costuri.vanzare(prof, q, p1, curs=D(5)).total
            z0 = date(2026, 1, 5)
            (v,), _, _ = ia.vanzari([Operatie(z0, CUMPARARE, q, platit),
                                     Operatie(date.fromordinal(z0.toordinal() + zile), VANZARE, q, primit)])
            self.assertLessEqual(abs(v.net - primit_net), D("0.005"), (zile, p1))


if __name__ == "__main__":
    unittest.main()
