"""Lichiditatea acțiunilor și ETF-urilor (`lichiditate_actiuni.py`): pe zile sintetice, refăcute de mână, și pe
istoricul real, refăcută independent din CSV, fără modulul de citire."""
import csv
import unittest
from datetime import date, timedelta
from decimal import Decimal as D

from mymoneylab import istoric_actiuni as ia, lichiditate_actiuni as la, univers


def zi(d, valoare):
    return ia.Zi(data=d, deschidere=None, minim=D(1), maxim=D(1), inchidere=D(1), volum=1, valoare=D(valoare),
                 tranzactii=1, inchidere_ajustata=D(1))


PIATA = [date(2026, 11, 2) + timedelta(days=i) for i in range(5)]       # 5 zile de bursă (luni–vineri)


class Masoara(unittest.TestCase):
    def test_de_mana(self):
        # Tranzacții luni (10.000), miercuri (4.990) și vineri (5.000). Comision 0,38%:
        # 5.000 / 1,0038 = 4.981,07 → acoperă luni, miercuri, vineri; 10.000 / 1,0038 = 9.962,14 → numai luni.
        zz = [zi(PIATA[0], 10000), zi(PIATA[2], 4990), zi(PIATA[4], 5000)]
        x = la.masoara("X", "actiune", zz, PIATA, D("0.0038"), sume=(D(5000), D(10000)))
        self.assertEqual((x.zile_bursa, x.zile_cu_tranzactii, x.valoare_mediana, x.pauza), (5, 3, D(5000), 1))
        self.assertEqual(x.acoperite, {D(5000): 3, D(10000): 1})

    def test_comisionul_muta_pragul(self):
        # 4.981 lei: sub 5.000 / 1,0038 = 4.981,07; fără comision, nici atât.
        x = la.masoara("X", "actiune", [zi(PIATA[0], "4981.10")], PIATA, D("0.0038"), sume=(D(5000),))
        self.assertEqual(x.acoperite[D(5000)], 1)
        x = la.masoara("X", "actiune", [zi(PIATA[0], "4981.00")], PIATA, D("0.0038"), sume=(D(5000),))
        self.assertEqual(x.acoperite[D(5000)], 0)

    def test_titlul_listat_in_fereastra_porneste_de_la_prima_lui_zi(self):
        x = la.masoara("X", "etf", [zi(PIATA[3], 100)], PIATA, D("0.0035"), sume=(D(50),))
        self.assertEqual((x.inceput, x.zile_bursa, x.pauza), (PIATA[3], 2, 1))

    def test_pauza_la_sfarsit(self):
        x = la.masoara("X", "actiune", [zi(PIATA[0], 1)], PIATA, D(0), sume=(D(1),))
        self.assertEqual(x.pauza, 4)


FISIERE = sorted(ia.DOSAR.glob("*.csv")) if ia.DOSAR.exists() else []


@unittest.skipUnless(FISIERE and univers.FISIER.exists(), "istoricul acțiunilor nu e descărcat")
class PeIstoriculReal(unittest.TestCase):
    def test_tlv_la_10000_refacut_din_csv(self):
        rez = {x.simbol: x for x in la.lichiditate(2)}
        # Zilele de bursă: reuniunea zilelor din toate fișierele, după cea mai nouă zi minus 2 ani.
        toate = set()
        for f in FISIERE:
            with open(f, encoding="utf-8") as h:
                toate |= {r["data"] for r in csv.DictReader(h)}
        ultima = max(toate)
        de_la = f"{int(ultima[:4]) - 2}{ultima[4:]}"
        piata = sorted(d for d in toate if d > de_la)
        with open(ia.DOSAR / "TLV.csv", encoding="utf-8") as h:
            tlv = {r["data"]: D(r["valoare"]) for r in csv.DictReader(h) if r["data"] > de_la}
        acoperite = sum(1 for v in tlv.values() if v >= D(10000) / D("1.0038"))
        x = rez["TLV"]
        self.assertEqual((x.zile_bursa, x.zile_cu_tranzactii, x.acoperite[D(10000)]),
                         (len(piata), len(tlv), acoperite))

    def test_fiecare_titlu_o_data_si_zilele_acoperite_scad_cu_suma(self):
        rez = la.lichiditate(2)
        self.assertEqual(len(rez), len({x.simbol for x in rez}))
        for x in rez:
            a = [x.acoperite[s] for s in la.SUME]
            self.assertEqual(a, sorted(a, reverse=True), x.simbol)


if __name__ == "__main__":
    unittest.main()
