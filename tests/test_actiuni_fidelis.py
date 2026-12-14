import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from mymoneylab import actiuni_fidelis as af

F = af.Fidelis


class Referinta(unittest.TestCase):
    def test_cea_mai_scurta_din_ultima_editie(self):
        ff = [F("A", 5.0, date(2024, 1, 10), date(2025, 1, 10)), F("B", 6.0, date(2024, 6, 5), date(2026, 6, 5)),
              F("C", 6.5, date(2024, 6, 12), date(2025, 6, 12)), F("D", 7.0, date(2024, 6, 12), date(2029, 6, 12))]
        self.assertEqual(af.referinta(date(2024, 6, 30), ff).simbol, "C")
        self.assertEqual(af.referinta(date(2024, 3, 1), ff).simbol, "A")
        self.assertIsNone(af.referinta(date(2023, 1, 1), ff))

    def test_donatorii_ies(self):
        ff = af.emisiuni()
        pe = {}
        for f in ff:
            pe.setdefault(f.scadenta, set()).add(f.cupon)
        self.assertFalse(any(f.cupon - 1 in pe[f.scadenta] for f in ff))
        self.assertEqual(ff[0].listare, date(2020, 8, 13))


class Eveniment(unittest.TestCase):
    def setUp(self):
        self.zile = [date(2024, 1, 1) + timedelta(days=i) for i in range(500)]
        self.tr = [100 * (1 + 0.0002 * i) for i in range(500)]     # ~7,3% pe an
        self.ff = [F("A", 6.0, date(2023, 12, 1), date(2025, 12, 1))]

    def test_peste_cupon_si_nestiut(self):
        self.assertTrue(af.s_a_intamplat(date(2024, 1, 31), 12, self.zile, self.tr, self.ff))
        self.ff = [F("A", 9.0, date(2023, 12, 1), date(2025, 12, 1))]
        self.assertFalse(af.s_a_intamplat(date(2024, 1, 31), 12, self.zile, self.tr, self.ff))
        self.assertIsNone(af.s_a_intamplat(date(2025, 1, 31), 12, self.zile, self.tr, self.ff))

    def test_reperul_numara_sfarsiturile_de_luna(self):
        fr, da, din = af.reper(3, self.zile, self.tr, self.ff)
        self.assertEqual((da, din, fr), (din, din, 1.0))
        self.assertEqual(din, len([z for z in af.sfarsituri_de_luna(self.zile, date(2020, 8, 1))
                                   if af._plus_luni(z, 3) <= self.zile[-1]]))


class Regula(unittest.TestCase):
    def test_treptele(self):
        self.assertEqual(af.p(0.79, "vânt din spate"), 0.89)
        self.assertEqual(af.p(0.79, "vânt din față"), 0.69)
        self.assertEqual(af.p(0.79, "echilibru"), 0.79)

    def test_citirea_pe_orizonturi(self):
        self.assertEqual(af.citirea(3, (0, 5, 0, 0, 0), 22), (5, "vânt din spate"))
        self.assertEqual(af.citirea(12, (0, 5, 5, 5, 0), 22), (15, "echilibru"))      # prag 4 × 4 = 16
        self.assertEqual(af.citirea(12, (0, -4, -4, -4, -4), 22), (-16, "vânt din față"))

    def test_o_zi_o_data(self):
        zile = [date(2020, 8, 1) + timedelta(days=i) for i in range(800)]
        tr = [100 * (1 + 0.0003 * i) for i in range(800)]
        ff = [F("A", 6.0, date(2020, 8, 1), date(2022, 8, 1))]
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            cale = Path(d) / "a.jsonl"
            self.assertEqual(af.scrie(cale, (zile, tr, ff), "2022-10-10"), 2)
            with self.assertRaises(ValueError):
                af.scrie(cale, (zile, tr, ff), "2022-10-10")
            x = json.loads(cale.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual((x["eveniment"], x["luni"], x["referinta"]), ("M2", 3, "A"))


if __name__ == "__main__":
    unittest.main()
