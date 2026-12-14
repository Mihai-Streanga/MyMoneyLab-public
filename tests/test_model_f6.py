import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from mymoneylab import model_f6 as m
from mymoneylab.dividende_bvb import Plata
from mymoneylab.istoric_actiuni import Zi


def zi(d, pret):
    return Zi(d, None, None, None, Decimal(pret), 1, Decimal(1), 1, Decimal(pret))


class Calculul(unittest.TestCase):
    def test_rezolva(self):
        self.assertEqual([round(x, 9) for x in m._rezolva([[2, 1], [1, 3]], [5, 10])], [1, 3])

    def test_potriveste_gaseste_ponderile_exacte(self):
        import random
        r = random.Random(1)
        rr = []
        for k in range(50):
            x = tuple(r.random() for _ in range(4))
            rr.append((date(2020, 1, 31), str(k), x, 0.1 + 0.5 * x[0] - 0.2 * x[1] + 0.3 * x[2] + 0.05 * x[3]))
        self.assertEqual([round(v, 6) for v in m.potriveste(rr)], [0.1, 0.5, -0.2, 0.3, 0.05])

    def test_dividendul_pe_12_luni_la_pretul_dinaintea_datei_ex(self):
        zz = [zi(date(2023, 12, 1), 10), zi(date(2024, 6, 3), 20), zi(date(2024, 6, 4), 19), zi(date(2024, 12, 30), 20)]
        pp = [Plata("X", date(2024, 6, 4), Decimal(1), 2023), Plata("X", date(2023, 6, 1), Decimal(5), 2022)]
        self.assertAlmostEqual(m.dividend_12(zz, pp, date(2024, 12, 31)), 1 / 20)
        self.assertIsNone(m.dividend_12(zz, pp, date(2024, 6, 30)))      # fără prețuri la începutul ferestrei

    def test_pretul_vechi_de_peste_10_zile_nu_se_ia(self):
        zz = [zi(date(2024, 1, 2), 10)]
        self.assertIsNotNone(m._la(zz, date(2024, 1, 12)))
        self.assertIsNone(m._la(zz, date(2024, 1, 13)))

    def test_sfarsiturile_de_luna(self):
        self.assertEqual(m.sfarsituri(date(2024, 1, 15), date(2024, 3, 31)), [date(2024, 1, 31), date(2024, 2, 29),
                                                                               date(2024, 3, 31)])


class OSinguraData(unittest.TestCase):
    def test_a_doua_antrenare_refuza(self):
        with tempfile.TemporaryDirectory() as t:
            cale = Path(t) / "model.json"
            cale.write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                m.antreneaza(d=object(), cale=cale)



class InJurnal(unittest.TestCase):
    def test_f6_pe_firmele_care_se_pot_vinde(self):
        from mymoneylab import jurnal_grup
        cl = lambda ss, zi: {s: (n, (0.5,) * 4, ()) for s, n in (("A", 0.6), ("B", 0.4), ("C", 0.5)) if s in ss}
        cc = {s: {} for s in ("A", "B", "C", "D", "E")}
        rr = {r["simbol"]: r["F6"] for r in jurnal_grup.randuri("BET-NG", cc, {"E"}, date(2026, 11, 30),
                                                                 date(2026, 11, 28), cl)}
        self.assertEqual((rr["A"]["loc"], rr["C"]["loc"], rr["B"]["loc"], rr["A"]["din"]), (1, 2, 3, 3))
        self.assertIn("fără una din cifrele F6", rr["D"]["lipsa"])
        self.assertEqual(rr["E"]["lipsa"], "greu de vândut: fără loc")


class PePagini(unittest.TestCase):
    def test_f6_pe_pagina_forecast(self):
        from mymoneylab import pagina_analize as pa
        self.assertIn("F6", pa.LINIA)
        self.assertEqual(pa.toate()["F6"].plan, "docs/Jurnal-forecast.md, „Planul F6”")

    def test_sectiunea_pe_grupuri_fara_grupuri(self):
        from mymoneylab import pagina
        h = pagina.html_forecast_grupuri(6, componenta={"indici": {}}, azi=date(2026, 11, 24))
        self.assertIn('id="pe-grupuri"', h)
        self.assertIn("6. Pe grupuri", h)
        self.assertNotIn("<table", h)


if __name__ == "__main__":
    unittest.main()
