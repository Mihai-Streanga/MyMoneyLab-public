"""Ținta pe istoric (`tinta_actiuni.py`): câștigul net refăcut de mână, ferestrele pe o serie sintetică și pe CSV."""
import csv
import unittest
from datetime import date, timedelta
from decimal import Decimal as D

from mymoneylab import costuri, istoric_actiuni as ia, tinta_actiuni as tt
from mymoneylab.trend_actiuni import _luni_inapoi


def zi(d, p):
    return ia.Zi(data=d, deschidere=None, minim=None, maxim=None, inchidere=None, volum=None, valoare=D(1),
                 tranzactii=1, inchidere_ajustata=D(p))


class CastigNet(unittest.TestCase):
    def setUp(self):
        self.p = costuri.incarca_profiluri()["actiuni_bvb"]

    def test_peste_un_an_impozit_3(self):
        # 1.500 de acțiuni la 10 lei, curs 5: plătit 15.000 + 57 (0,38%) + 9 (ASF 0,06%) + 1,50 fix = 15.067,50;
        # vândute la 13: 19.500 − 74,10 − 1,50 = 19.424,40; câștig 4.356,90, impozit 3% = 130,707.
        self.assertAlmostEqual(tt.castig_net(self.p, D(10), D(13), 365, D(5)),
                               (19424.40 - 130.707 - 15067.50) / 15067.50, places=9)

    def test_sub_un_an_impozit_6(self):
        self.assertAlmostEqual(tt.castig_net(self.p, D(10), D(13), 364, D(5)),
                               (19424.40 - 261.414 - 15067.50) / 15067.50, places=9)

    def test_pierdere_fara_impozit(self):
        # vândute la 9: 13.500 − 51,30 − 1,50 = 13.447,20.
        self.assertAlmostEqual(tt.castig_net(self.p, D(10), D(9), 400, D(5)),
                               (13447.20 - 15067.50) / 15067.50, places=9)


class Ferestre(unittest.TestCase):
    def test_serie_sintetica(self):
        # Prețul crește cu 0,01 pe zi lucrătoare de la 10, din 2.01.2023 până la 6.11.2026.
        zz, d, p = [], date(2023, 1, 2), D(10)
        while d <= date(2026, 11, 6):
            if d.weekday() < 5:
                zz.append(zi(d, p))
                p += D("0.01")
            d += timedelta(days=1)
        prof = costuri.incarca_profiluri()["actiuni_bvb"]
        t = tt.masoara("X", "actiune", zz, zz[-1].data, prof, D(5))
        # sfârșiturile 6.01.2024 … 6.11.2026: 12 + 12 + 11 = 35 de ferestre; 6.12.2023 ar începe în 6.12.2022,
        # înaintea seriei.
        self.assertEqual(len(t.ferestre), 35)
        self.assertEqual(t.prima, date(2023, 1, 6))
        a = [z for z in zz if z.data <= date(2025, 11, 6)][-1]
        self.assertAlmostEqual(t.ferestre[-1], tt.castig_net(prof, a.inchidere_ajustata, zz[-1].inchidere_ajustata,
                                                             (zz[-1].data - a.data).days, D(5)))
        self.assertEqual(t.parte(lambda v: v > 0), 1.0)

    def test_istoric_sub_un_an(self):
        zz = [zi(date(2026, 1, 5) + timedelta(days=i), 10) for i in range(30)]
        t = tt.masoara("X", "etf", zz, zz[-1].data, costuri.incarca_profiluri()["etf_bvb"], D(5))
        self.assertEqual(t.ferestre, [])
        self.assertIsNone(t.mediana)


class Cos(unittest.TestCase):
    def test_de_mana_fara_privire_in_viitor(self):
        # Zile calendaristice din 1.01.2024 până în 6.11.2026. A: 10 lei, valoare 100 pe zi; C: 10 lei, valoare 50,
        # 11 lei în ultima zi; B: 20 lei, valoare 1 până la 6.11.2025, apoi 1.000 (nu trebuie să conteze pentru
        # fereastra 6.11.2025–6.11.2026, aleasă pe anul de dinainte de 6.11.2025).
        def serie(pret, val, val_dupa=None, pret_final=None):
            zz, d = [], date(2024, 1, 1)
            while d <= date(2026, 11, 6):
                v = val_dupa if val_dupa and d > date(2025, 11, 6) else val
                p = pret_final if pret_final and d == date(2026, 11, 6) else pret
                zz.append(ia.Zi(data=d, deschidere=None, minim=None, maxim=None, inchidere=None, volum=None,
                                valoare=D(v), tranzactii=1, inchidere_ajustata=D(p)))
                d += timedelta(days=1)
            return zz
        serii = {"A": serie(10, 100), "B": serie(20, 1, 1000), "C": serie(10, 50, pret_final=11)}
        prof = costuri.incarca_profiluri()["actiuni_bvb"]
        t = tt.cos(serii, {s: prof for s in serii}, date(2026, 11, 6), D(5), 2)
        # Ultima fereastră: A și C, câte 7.500 lei (750 × 10). Plătit pe fiecare 7.500 + 28,50 + 4,50 + 1,50 = 7.534,50.
        # A vândut la 10: 7.500 − 28,50 − 1,50 = 7.470. C vândut la 11: 8.250 − 31,35 − 1,50 = 8.217,15; câștig 682,65,
        # impozit 3% = 20,4795. Net = (7.470 + 8.196,6705 − 15.069) / 15.069.
        self.assertAlmostEqual(t.ferestre[-1], (7470 + 8196.6705 - 15069) / 15069, places=9)
        # Celelalte ferestre: prețuri constante, numai costurile: (14.940 − 15.069) / 15.069.
        self.assertAlmostEqual(t.ferestre[0], -129 / 15069, places=9)
        # Prima fereastră începe după un an de istoric pe care să se aleagă: 6.01.2025 (6.01.2024 + 12 luni).
        self.assertEqual(t.prima, date(2025, 1, 6))


class Alege(unittest.TestCase):
    def test_criteriul_c(self):
        reper = tt.Tinta("piața", "", [-0.1, 0.1, 0.1, 0.25], None)                  # 25% sub 0
        riscanta = tt.Tinta("R", "", [-0.2, -0.1, 0.6, 0.7], None)                  # 75% peste 20%, dar 50% sub 0
        a = tt.Tinta("A", "", [-0.05, 0.1, 0.21, 0.3], None)                        # 50% peste 20%, 25% sub 0
        b = tt.Tinta("B", "", [0.01, 0.1, 0.22, 0.4], None)                         # 50% peste 20%, 0% sub 0
        # R iese pe minus mai des decât piața: afară. A și B la egalitate pe partea peste 20%; mediana: A 0,155,
        # B 0,16 → B.
        self.assertIs(tt.alege([riscanta, a, b], reper), b)
        self.assertIsNone(tt.alege([riscanta], reper))

    def test_egalitate_pe_mediana_apoi_sub_0(self):
        reper = tt.Tinta("piața", "", [-0.1, -0.1, 0.1, 0.1], None)
        a = tt.Tinta("A", "", [-0.1, 0.1, 0.1, 0.3], None)
        b = tt.Tinta("B", "", [0.0, 0.1, 0.1, 0.3], None)
        self.assertIs(tt.alege([a, b], reper), b)


class Raport(unittest.TestCase):
    def test_istoricul_scurt_sta_separat(self):
        lung = tt.Tinta("A", "actiune", [0.25] * tt.MIN_FERESTRE, date(2017, 1, 6))
        scurt = tt.Tinta("B", "etf", [0.6] * 6, date(2025, 6, 6))
        rr = tt.raport(date(2026, 11, 6), D("5.0"), [scurt, lung])
        i = next(i for i, r in enumerate(rr) if r.startswith("Cu istoric mai scurt"))
        self.assertTrue(any(r.startswith("| A |") for r in rr[:i]))
        self.assertTrue(any(r.startswith("| B |") for r in rr[i:]))
        self.assertIn("15.000 lei", rr[0])
        rand_a = next(r for r in rr if r.startswith("| A |"))
        self.assertIn("| 0% | 0% | 100% | 0% | 100% | +25,0% |", rand_a)


@unittest.skipUnless((ia.DOSAR / "TVBETETF.csv").exists(), "istoricul acțiunilor nu e descărcat")
class PeIstoriculReal(unittest.TestCase):
    def test_tvbetetf_ultima_fereastra_din_csv(self):
        azi, curs, _, tinte = tt.calculeaza()
        t = {x.simbol: x for x in tinte}["TVBETETF"]
        with open(ia.DOSAR / "TVBETETF.csv", encoding="utf-8") as h:
            rr = [r for r in csv.DictReader(h) if r["inchidere_ajustata"]]
        a = [r for r in rr if r["data"] <= _luni_inapoi(azi, 12).isoformat()][-1]
        b = rr[-1]
        zile = (date.fromisoformat(b["data"]) - date.fromisoformat(a["data"])).days
        prof = costuri.incarca_profiluri()["tvbetetf"]
        self.assertAlmostEqual(t.ferestre[-1], tt.castig_net(prof, D(a["inchidere_ajustata"]),
                                                             D(b["inchidere_ajustata"]), zile, curs))
        self.assertGreater(len(t.ferestre), 100)


if __name__ == "__main__":
    unittest.main()
