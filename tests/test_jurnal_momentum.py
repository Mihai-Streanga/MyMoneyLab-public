"""Scrierea lunară S6 (`jurnal_momentum.py`): luna de scris, rândul și jurnalul, pe cifre făcute de mână."""
import tempfile
import unittest
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import istoric_actiuni as ia, jurnal_momentum as jm


def serie(de_la, pana, pret, valoare=1):
    zz, d = [], de_la
    while d <= pana:
        zz.append(ia.Zi(data=d, deschidere=None, minim=None, maxim=None, inchidere=None, volum=None,
                        valoare=D(valoare), tranzactii=1, inchidere_ajustata=D(pret(d))))
        d += timedelta(days=1)
    return zz


class Luna(unittest.TestCase):
    def test_ultima_saptamana_ia_luna_ei(self):
        self.assertEqual(jm.luna(date(2026, 12, 30)), date(2026, 12, 31))
        self.assertEqual(jm.luna(date(2026, 12, 25)), date(2026, 12, 31))    # 6 zile până la sfârșit

    def test_altfel_luna_dinainte(self):
        self.assertEqual(jm.luna(date(2026, 12, 24)), date(2026, 11, 30))    # 7 zile: nu e ultima săptămână
        self.assertEqual(jm.luna(date(2027, 1, 4)), date(2026, 12, 31))


class Rand(unittest.TestCase):
    def test_sase_titluri_cinci_alese(self):
        # Șase titluri, toate lichide (LICHIDE = 20); prețul 10 până la 30.06.2026, apoi 10 × (1 + k / 10).
        # Câștigul pe 6 luni la 31.12.2026: k / 10, deci F +50%, E +40%, D +30%, C +20%, B +10%, A 0%.
        me, d0 = date(2026, 12, 31), date(2025, 6, 1)
        ss = {s: serie(d0, me, (lambda k: lambda d: 10 if d <= date(2026, 6, 30) else 10 * (1 + k / 10))(k))
              for k, s in enumerate("ABCDEF")}
        x = jm.rand(ss, me, date(2026, 12, 31), date(2026, 12, 31))
        self.assertEqual(x["alese"], ["F", "E", "D", "C", "B"])
        self.assertEqual(list(x["lichide"]), ["F", "E", "D", "C", "B", "A"])
        self.assertAlmostEqual(x["lichide"]["F"], 0.5)
        self.assertFalse(x["refacuta"])
        self.assertTrue(jm.rand(ss, me, date(2027, 1, 8), me)["refacuta"])   # 8 zile după: refăcută


class Jurnal(unittest.TestCase):
    def test_luna_scrisa_o_singura_data(self):
        x = {"luna": "2026-12-31", "alese": list("ABCDE")}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m.jsonl"
            jm.adauga(x, p)
            with self.assertRaises(ValueError):
                jm.adauga(x, p)
            self.assertEqual(len(jm.citeste(p)), 1)

    def test_mai_putin_de_cinci_nu_se_scrie(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                jm.adauga({"luna": "2026-12-31", "alese": list("ABCD")}, Path(d) / "m.jsonl")


if __name__ == "__main__":
    unittest.main()
