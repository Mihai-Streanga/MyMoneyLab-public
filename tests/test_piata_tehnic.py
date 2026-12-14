"""Piața întreagă, tehnic, acum (`piata_tehnic.py`; planul tehnic, pasul 4, ideea 1).

Ține: căderea de la vârf și vârful ultimului an pe un exemplu socotit de mână; cifrele pe datele de azi (BET la
30.10.2026, TVBETETF la 19.11.2026), refăcute din aceleași funcții ale capitolului; la lățime, numai forma (se
socotește la ultima ședință, deci se schimbă zilnic). Nu acoperă: dacă bvb.ro schimbă buletinele."""
import unittest
from datetime import date, timedelta

from mymoneylab import piata_tehnic as pt, tehnic


class DeMana(unittest.TestCase):
    def test_varful(self):
        zile = [date(2024, 1, 1) + timedelta(days=i) for i in range(600)]
        x = [100.0] * 600
        x[10] = 200.0                       # vârful din istoric, mai vechi de un an
        x[400] = 150.0                      # vârful ultimului an
        s = pt.seria("X", zile, x)
        self.assertEqual((s.varf, s.zi_varf, s.varf_an, s.zi_varf_an), (200.0, zile[10], 150.0, zile[400]))
        self.assertEqual(s.valoare / s.varf - 1, -0.5)
        self.assertEqual(s.trend, tehnic.FARA)


class PeDateleDeAzi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        bet = {d: v for d, v in tehnic.bet_la_zi().items() if d <= date(2026, 10, 30)}
        cls.p = pt.acum(bet, tehnic.serie(pt.ETF_BET).pana(date(2026, 11, 19)))

    def test_bet_si_etf(self):
        b, e = self.p.serii
        self.assertEqual((b.nume, b.zi, b.trend), ("BET", date(2026, 10, 30), tehnic.SUS))
        self.assertEqual((b.zi_varf, round(b.valoare / b.varf - 1, 3)), (date(2026, 8, 19), -0.037))
        self.assertEqual((e.zi, e.trend, e.saptamani[0]), (date(2026, 11, 19), tehnic.SUS, tehnic.SUS))
        self.assertEqual((e.zi_varf, round(e.valoare / e.varf - 1, 3)), (date(2026, 7, 23), -0.065))

    def test_textul(self):
        t = "\n".join(pt.linii(self.p))
        self.assertIn("BET, la 30.10.2026", t)
        self.assertIn("TVBETETF, cu dividende, la 19.11.2026", t)
        self.assertRegex(t, r"lățimea, la [\d.]+: \d+ din \d+ (de )?titluri peste propria medie")   # se schimbă zilnic
