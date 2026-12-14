import unittest
from datetime import date

from mymoneylab import valoarea_corecta as vc


class Regula(unittest.TestCase):
    """Regula scrisă înaintea cifrelor (planul etapei G, „Pasul 4: decizia autorului și regula”)."""

    def test_pretul_de_azi_ori_mediana_pe_azi(self):
        v = vc.valoare(vc.PE, 20.0, [(2016 + k, x) for k, x in enumerate((8, 9, 10, 11, 12))], 5, 15.0, "")
        self.assertEqual(v.mediana, 10)
        self.assertAlmostEqual(v.valoare, 20 * 10 / 15)
        self.assertAlmostEqual(v.fata_de_azi, (10 / 15 - 1) * 100)

    def test_mediana_cu_numar_par_de_ani(self):
        v = vc.valoare(vc.PBV, 1.0, [(2016 + k, x) for k, x in enumerate((1, 2, 3, 4, 5, 6))], 6, 2.0, "")
        self.assertEqual(v.mediana, 3.5)

    def test_sub_cinci_ani_niciun_pret(self):
        v = vc.valoare(vc.PE, 20.0, [(2016 + k, 10.0) for k in range(4)], 10, 15.0, "")
        self.assertIsNone(v.valoare)
        self.assertIn("prea puțini ani: 4 (anii cu profit, din 10 citiți), pragul e 5", v.motiv)

    def test_azi_pe_pierdere_niciun_pret(self):
        ani = [(2016 + k, 10.0) for k in range(5)]
        self.assertIn("pierdere", vc.valoare(vc.PE, 20.0, ani, 5, -3.0, "").motiv)
        self.assertIn("negativă", vc.valoare(vc.PBV, 20.0, ani, 5, None, "").motiv)


class DinAnuale(unittest.TestCase):
    def test_anii_cu_pierdere_ies_din_pe_dar_nu_din_pbv(self):
        from decimal import Decimal
        from mymoneylab.fundamentale_mf import Cifre
        from mymoneylab.istoric_actiuni import Zi
        zile = [Zi(date(a, 12, 30), None, None, None, Decimal(10), 1, Decimal(1), 1, Decimal(10)) for a in range(2016, 2026)]
        numere = {(a, 12): {"X": Decimal(1_000_000)} for a in range(2016, 2026)}
        cifre = {("X", a): Cifre(Decimal(5_000_000), Decimal(-1 if a == 2018 else 1_000_000)) for a in range(2016, 2026)}
        pe, pb = vc.din_anuale("X", 10.0, cifre, zile, numere, {}, 12.0, "cap")
        self.assertEqual(len(pe.ani), 9)                      # 2018, cu pierdere, iese
        self.assertEqual(pe.mediana, 10)                      # 10 mil. lei / 1 mil. lei
        self.assertEqual((len(pb.ani), pb.mediana), (10, 2))  # 10 / 5
        self.assertAlmostEqual(pe.azi, 12)                    # 12 mil. lei azi / profitul 2025
        self.assertAlmostEqual(pe.valoare, 10 * 10 / 12)
        self.assertAlmostEqual(pb.valoare, 10 * 2 / 2.4)


class PeFisa(unittest.TestCase):
    def test_in_afara_celor_33(self):
        from mymoneylab import pagina
        self.assertIn("nu e printre ele", pagina.html_valoarea_corecta("ALR", universul=["SNP"]))

    def test_socoteala_la_vedere(self):
        from mymoneylab import pagina
        ani = [(2016 + k, x) for k, x in enumerate((8.0, 9.0, 10.0, 11.0, 12.0))]
        d = {"pret": 20.0, "zi": date(2026, 11, 23), "din": "cifrele anuale",
             "pe": vc.valoare(vc.PE, 20.0, ani, 5, 16.0, "azi"),
             "pbv": vc.valoare(vc.PBV, 20.0, ani[:3], 5, 1.0, "azi")}
        h = pagina.html_valoarea_corecta("X", d, universul=["X"])
        self.assertIn("20,00 × 10,00 / 16,00", h)
        self.assertIn("<b>12,50 lei după P/E</b> (−38% față de azi)", h)
        self.assertIn("prea puțini ani: 3", h)


if __name__ == "__main__":
    unittest.main()
