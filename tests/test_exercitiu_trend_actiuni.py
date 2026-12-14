"""Trendul pe TVBETETF (`exercitiu_trend_actiuni.py`): semnalele și ferestrele refăcute de mână."""
import unittest
from datetime import date, timedelta
from decimal import Decimal as D

from mymoneylab import costuri, exercitiu_trend_actiuni as et, istoric_actiuni as ia


def zi(d, p):
    return ia.Zi(data=d, deschidere=None, minim=None, maxim=None, inchidere=None, volum=None, valoare=D(1),
                 tranzactii=1, inchidere_ajustata=D(p))


def serie(de_la, pana, pret):
    zz, d = [], de_la
    while d <= pana:
        zz.append(zi(d, pret(d)))
        d += timedelta(days=1)
    return zz


class Semnale(unittest.TestCase):
    def test_media_pe_3_luni(self):
        # Sfârșiturile de lună: 10, 13, 10, 7 → media pe 3 la martie (10+13+10)/3 = 11 > 10: afară; la aprilie
        # (13+10+7)/3 = 10 > 7: afară; la februarie, (10+13)/… nu există încă (numai 2 luni).
        preturi = {1: 10, 2: 13, 3: 10, 4: 7}
        zz = [zi(date(2026, m, 28), p) for m, p in preturi.items()]
        s = et.semnale(zz, 3)
        self.assertEqual(s, {date(2026, 3, 28): False, date(2026, 4, 28): False})
        zz.append(zi(date(2026, 5, 28), 12))     # (10+7+12)/3 = 9,67 < 12: în piață
        self.assertTrue(et.semnale(zz, 3)[date(2026, 5, 28)])

    def test_ultima_zi_a_lunii(self):
        zz = [zi(date(2026, 1, 5), 1), zi(date(2026, 1, 30), 2), zi(date(2026, 2, 2), 3)]
        self.assertEqual([z.data for z in et.sfarsituri_de_luna(zz)], [date(2026, 1, 30), date(2026, 2, 2)])
        self.assertTrue(all(et.semnale(zz, 0).values()))


class Fereastra(unittest.TestCase):
    def setUp(self):
        self.p = costuri.incarca_profiluri()["tvbetetf"]
        self.inc, self.sf = date(2025, 11, 6), date(2026, 11, 6)

    def test_mereu_in_piata_pret_constant(self):
        # 10.050 lei, prețul 10: q = int(10.050 / 10,05) = 1.000; plătit 10.000 + 35 (0,35%) + 4 (ASF 0,04%) + 1,50
        # = 10.040,50, rămân 9,50; vândut la 10: 10.000 − 35 − 1,50 = 9.963,50. Final 9.973.
        zz = serie(date(2025, 11, 1), self.sf, lambda d: 10)
        x, n = et.fereastra(zz, {date(2025, 10, 31): True}, self.inc, self.sf, self.p, D(5), D(0), D(10050))
        self.assertAlmostEqual(x, 9973 / 10050 - 1, places=9)
        self.assertEqual(n, 2)

    def test_mereu_afara_cu_dobanda(self):
        zz = serie(date(2025, 11, 1), self.sf, lambda d: 10)
        x, n = et.fereastra(zz, {date(2025, 10, 31): False}, self.inc, self.sf, self.p, D(5), D("0.077"), D(10050))
        self.assertAlmostEqual(x, 0.077, places=9)
        self.assertEqual(n, 0)

    def test_iesire_la_mijloc(self):
        # În piață la început (10 lei), semnal de ieșire la 31.03.2026, executat pe 1.04.2026 la 12 lei:
        # 12.000 − 42 − 1,50 = 11.956,50; câștig 11.956,50 − 10.040,50 = 1.916, ținut 146 de zile → 6% = 114,96;
        # numerar 9,50 + 11.956,50 − 114,96 = 11.851,04; ieșirea în Fidelis: × 0,998 = 11.827,33792; apoi
        # dobânda 7,7% pe 219 zile (1.04–6.11.2026).
        zz = serie(date(2025, 11, 1), self.sf, lambda d: 10 if d < date(2026, 4, 1) else 12)
        sem = {date(2025, 10, 31): True, date(2026, 3, 31): False}
        x, n = et.fereastra(zz, sem, self.inc, self.sf, self.p, D(5), D("0.077"), D(10050))
        self.assertAlmostEqual(x, 11827.33792 * 1.077 ** (219 / 365) / 10050 - 1, places=6)
        self.assertEqual(n, 2)


if __name__ == "__main__":
    unittest.main()
