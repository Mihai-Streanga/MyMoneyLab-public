"""Lichiditatea (zona 5): cifrele analizei manuale pe fișierele reale, regula pe zile sintetice."""
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import lichiditate
from mymoneylab.istoric_bvb import Zi
from tests import numai_xlsx


def zi(z: date, volum: int, valoare: str = "0", tranzactii: int = 1) -> Zi:
    p = D(100)
    return Zi(z, "REGT", tranzactii, volum, D(valoare), p, p, p, p, p, D(0))


class AnalizaManuala(unittest.TestCase):
    # docs/Investitii-trecere.md, „Lichiditate” la fiecare emisiune și tabelul „Cele patru, una lângă alta”:
    # zile cu tranzacții, volum median (rotunjit acolo), mediu, total, tranzacții median
    MANUAL = {
        "R2706A": (125, D(505), 1347, 168406, D(7)),
        "R2706B": (126, D(345), 600, 75651, D(8)),
        "R3606A": (67, D(80), 311, 20811, D(3)),
        "R2906A": (46, D(40), 102, 4675, D(2)),
    }

    @classmethod
    def setUpClass(cls):
        with numai_xlsx.dosar() as d:
            cls.rezultat = {l.simbol: l for l in lichiditate.lichiditate(dosar=__import__("pathlib").Path(d))}

    def test_refacerea_cifrelor_manuale(self):
        for simbol, (zile, median_, mediu, total, tranzactii) in self.MANUAL.items():
            with self.subTest(simbol):
                l = self.rezultat[simbol]
                self.assertEqual(l.zile_cu_tranzactii, zile)
                self.assertEqual(l.volum_median.to_integral_value(rounding="ROUND_HALF_UP"), median_)
                self.assertEqual(round(l.volum_mediu), mediu)
                self.assertEqual(l.volum_total, total)
                self.assertEqual(l.tranzactii_median, tranzactii)

    def test_toate_emisiunile_cu_fisier(self):
        self.assertEqual(len(self.rezultat), 20)


class PeIstoriculLipit(unittest.TestCase):
    def test_toate_cele_76(self):
        rezultat = {l.simbol: l for l in lichiditate.lichiditate(pana_la=date(2026, 11, 2))}
        self.assertEqual(len(rezultat), 76)
        l = rezultat["R2706A"]                  # xlsx de la 29.04, descărcarea până la 2.11
        self.assertEqual((l.inceput, l.sfarsit, l.zile_cu_tranzactii), (date(2026, 4, 29), date(2026, 11, 2), 126))
        self.assertEqual(rezultat["R2707B"].inceput, date(2026, 5, 4))   # numai descărcarea: 2.11 − 6 luni


class Regula(unittest.TestCase):
    def test_cantitatea_la_5000_de_lei(self):
        # Valoare / Volum = 103,14 lei pe titlu (preț + dobândă); × 1,001 = 103,24314; 5000 / 103,24314 = 48,4…
        self.assertEqual(lichiditate.cantitate(zi(date(2026, 10, 1), 2, "206.28"), D(5000), D("0.001")), 48)

    def test_zilele_fara_tranzactii_si_pauza(self):
        fereastra = [date(2026, 10, d) for d in (5, 6, 7, 8, 9, 12, 13)]
        zile = [zi(date(2026, 10, 5), 100, "10000"), zi(date(2026, 10, 9), 10, "1000", 3),
                zi(date(2026, 10, 13), 49, "4900", 2)]
        l = lichiditate.masoara("X", zile, fereastra, D(5000), D("0.001"))
        self.assertEqual((l.zile_bursa, l.zile_cu_tranzactii, l.zile_fara_tranzactii), (7, 3, 4))
        self.assertEqual(l.pauza_maxima, 3)           # 6, 7, 8 octombrie
        self.assertEqual((l.volum_median, l.volum_total, l.tranzactii_median), (D(49), 159, D(2)))
        self.assertEqual((l.cantitate_min, l.cantitate_max), (49, 49))  # 5000 / 100,1
        self.assertEqual(l.zile_acoperite, 2)         # 100 și 49; 10 nu

    def test_marimea_emisiunii(self):
        # B16 (un document de lucru privat): titlurile emise × nominalul; volumul total / titlurile emise
        l = lichiditate.masoara("X", [zi(date(2026, 10, 5), 300, "30000"), zi(date(2026, 10, 6), 200, "20000")],
                                [date(2026, 10, 5), date(2026, 10, 6)], D(5000), D(0), 1_000_000, D(100))
        self.assertEqual(l.marime, D(100_000_000))
        self.assertEqual(l.schimbat_din_emisiune, D("0.05"))
        fara = lichiditate.masoara("X", [zi(date(2026, 10, 5), 1, "100")], [date(2026, 10, 5)], D(5000), D(0))
        self.assertIsNone(fara.schimbat_din_emisiune)

    def test_marimea_din_pagina_bvb(self):
        # R2706A, „Instrumente emise” din emisiuni.json, pe istoricul lipit
        l = {x.simbol: x for x in lichiditate.lichiditate(pana_la=date(2026, 11, 2))}["R2706A"]
        self.assertEqual((l.emise, l.nominal), (3178072, D(100)))
        self.assertEqual(l.marime, D(317_807_200))

    def test_zi_in_afara_ferestrei_opreste(self):
        with self.assertRaises(ValueError):
            lichiditate.masoara("X", [zi(date(2026, 10, 10), 5, "500")], [date(2026, 10, 9)], D(5000), D(0))


if __name__ == "__main__":
    unittest.main()
