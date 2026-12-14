"""Bursa întreagă (`bursa_intreaga`): citirea rândurilor din buletin, gardianul și comparația, pe texte făcute de mână."""
import unittest

from mymoneylab import bursa_intreaga as bi

# Așa iese textul din buletinul 10.2026 cu pymupdf: eticheta pe un rând, numerele pe rândurile de după.
TEXT = ("Capitalizare bursiera / Market capitalization 523.106,01 102.644,27\n"
        "PER piata / Market P/E Ratio (PER) \n12,69 \n16,82 \n"
        "Pret piata / Valoare contabila / Price/Book value (P/BV) \n1,73 \n2,37 \n"
        "Randamentul dividendului / Dividend yield (DIVY) \n2,91 \n1,99 \n")


class Citire(unittest.TestCase):
    def test_pe_randuri_separate(self):
        self.assertEqual(bi.din_texte([TEXT]), {"pe": (12.69, 16.82), "pbv": (1.73, 2.37), "dy": (2.91, 1.99)})

    def test_pe_acelasi_rand(self):          # cum îl scoate pypdf
        t = ("PER piata / Market P/E Ratio (PER) 12,69 16,82\nPrice/Book value (P/BV) 1,73 2,37\n"
             "Randamentul dividendului / Dividend yield (DIVY) 2,91 1,99\n")
        self.assertEqual(bi.din_texte([t])["pe"], (12.69, 16.82))

    def test_firmele(self):                  # a doua coloană: luna buletinului
        self.assertEqual(bi.firme(["Numar societati / Number of companies  \n86 \n89 \nCapitalizare"]), 89)
        self.assertIsNone(bi.firme([TEXT]))

    def test_lipsa(self):
        with self.assertRaises(ValueError):
            bi.din_texte(["PER piata / Market P/E Ratio (PER) \n12,69 \nPret piata"])
        with self.assertRaises(ValueError):
            bi.din_texte(["nimic"])


class Gardian(unittest.TestCase):
    def test_prima_coloana_e_decembrie(self):
        luni = {"2025-12": {"pe": (8.0, 12.69), "pbv": (1.0, 1.73), "dy": (3.0, 2.91)},
                "2026-10": {"pe": (12.69, 16.82), "pbv": (1.73, 2.37), "dy": (2.90, 1.99)}}
        self.assertEqual(bi.verifica(luni), [("2026-10", "dy", 2.90, 2.91)])


class Acum(unittest.TestCase):
    def test_comparatia(self):
        luni = {"2026-08": {"pe": 10.0, "pbv": 1.0, "dy": 5.0}, "2026-09": {"pe": 12.0, "pbv": 2.0, "dy": 3.0},
                "2026-10": {"pe": 20.0, "pbv": 3.0, "dy": 2.0}}
        a = bi.acum(luni, 6.6)
        self.assertEqual(a["luna"], "2026-10")
        self.assertEqual((a["pe"]["mediana"], a["pe"]["mai_ieftin"]), (12.0, 2))
        self.assertEqual(a["dy"]["mai_ieftin"], 2)                  # randament mai mare = mai ieftin
        self.assertAlmostEqual(a["ep"], 5.0)
        self.assertAlmostEqual(a["ep_fidelis"], 5.0 / 6.6)
        self.assertAlmostEqual(a["dy_fidelis"], 2.0 / 6.6)
        self.assertNotIn("ep_fidelis", bi.acum(luni, None))



class Termen(unittest.TestCase):
    def test_pana_la(self):
        from datetime import date
        self.assertEqual(bi.pana_la("2026-10"), date(2026, 12, 31))
        self.assertEqual(bi.pana_la("2026-11"), date(2027, 1, 31))
        self.assertEqual(bi.pana_la("2026-12"), date(2027, 2, 28))

if __name__ == "__main__":
    unittest.main()
