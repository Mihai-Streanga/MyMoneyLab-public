"""Trendul și costul dus-întors (`trend_actiuni.py`), pe cifre refăcute de mână și pe istoricul real, din CSV."""
import csv
import unittest
from datetime import date, timedelta
from decimal import Decimal as D

from mymoneylab import costuri, istoric_actiuni as ia, trend_actiuni as ta


def zi(d, p):
    return ia.Zi(data=d, deschidere=None, minim=None, maxim=None, inchidere=None, volum=None, valoare=D(1),
                 tranzactii=1, inchidere_ajustata=D(p))


class Calendar(unittest.TestCase):
    def test_luni_inapoi(self):
        self.assertEqual(ta._luni_inapoi(date(2026, 11, 6), 12), date(2025, 11, 6))
        self.assertEqual(ta._luni_inapoi(date(2026, 3, 31), 1), date(2026, 2, 28))
        self.assertEqual(ta._luni_inapoi(date(2026, 1, 15), 3), date(2025, 10, 15))

    def test_pretul_din_ultima_zi_de_dinainte(self):
        zz = [zi(date(2026, 1, 2), 10), zi(date(2026, 1, 5), 11), zi(date(2026, 1, 7), 12)]
        self.assertEqual(ta.pret_la(zz, date(2026, 1, 6)), D(11))
        self.assertIsNone(ta.pret_la(zz, date(2026, 1, 1)))


class ScadereaMaxima(unittest.TestCase):
    def test_de_mana(self):
        # 10 → 12 → 9 → 11 → 8,4: din vârful 12, minimul 8,4 → −30%.
        self.assertAlmostEqual(ta.scadere_maxima([D(10), D(12), D(9), D(11), D("8.4")]), -0.30)
        self.assertEqual(ta.scadere_maxima([D(1), D(2), D(3)]), 0.0)


class Masoara(unittest.TestCase):
    def test_serie_sintetica(self):
        # Prețul crește cu 0,01 pe zi lucrătoare de la 10, timp de 400 de zile lucrătoare.
        zz, d, p = [], date(2025, 3, 3), D(10)
        while len(zz) < 400:
            if d.weekday() < 5:
                zz.append(zi(d, p))
                p += D("0.01")
            d += timedelta(days=1)
        azi = zz[-1].data
        t = ta.masoara("X", "actiune", zz, azi)
        p12 = ta.pret_la(zz, ta._luni_inapoi(azi, 12))
        self.assertAlmostEqual(t.randament[12], float(zz[-1].inchidere_ajustata / p12 - 1))
        self.assertEqual(t.scadere_maxima, 0.0)
        ultimele = [z.inchidere_ajustata for z in zz[-200:]]
        self.assertAlmostEqual(t.fata_de_medie, float(zz[-1].inchidere_ajustata / (sum(ultimele) / 200) - 1))
        self.assertIsNotNone(t.volatilitate)

    def test_istoric_scurt(self):
        zz = [zi(date(2026, 10, 1) + timedelta(days=i), 10) for i in range(30)]
        t = ta.masoara("X", "etf", zz, zz[-1].data)
        self.assertIsNone(t.randament[12])
        self.assertIsNone(t.volatilitate)
        self.assertIsNone(t.fata_de_medie)


class CostDusIntors(unittest.TestCase):
    def test_actiuni_1500_de_lei(self):
        # 150 de acțiuni la 10 lei, curs 5: cumpărare 1.500 + 5,70 + 0,90 ASF + 1,50 fix = 1.508,10;
        # vânzare 1.500 − 5,70 − 1,50 = 1.492,80; diferența 15,30 / 1.500 = 1,02%.
        p = costuri.incarca_profiluri()["actiuni_bvb"]
        self.assertAlmostEqual(float(ta.cost_dus_intors(p, D(1500), D(5))), 0.0102, places=6)

    def test_ordinul_mare_costa_mai_putin_in_procente(self):
        p = costuri.incarca_profiluri()["actiuni_bvb"]
        self.assertLess(ta.cost_dus_intors(p, D(15000), D(5)), ta.cost_dus_intors(p, D(1500), D(5)))


@unittest.skipUnless((ia.DOSAR / "TLV.csv").exists(), "istoricul acțiunilor nu e descărcat")
class PeIstoriculReal(unittest.TestCase):
    def test_tlv_pe_12_luni_din_csv(self):
        azi, tr = ta.calculeaza()
        tlv = {t.simbol: t for t in tr}["TLV"]
        with open(ia.DOSAR / "TLV.csv", encoding="utf-8") as h:
            rr = list(csv.DictReader(h))
        acum = D(rr[-1]["inchidere_ajustata"])
        prag = ta._luni_inapoi(azi, 12).isoformat()
        inainte = D([r for r in rr if r["data"] <= prag][-1]["inchidere_ajustata"])
        self.assertAlmostEqual(tlv.randament[12], float(acum / inainte - 1))


if __name__ == "__main__":
    unittest.main()
