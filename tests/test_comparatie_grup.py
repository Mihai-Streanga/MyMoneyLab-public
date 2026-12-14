"""Măsura comparației în grup (etapa F, pasul 5, 23.11.2026), pe cifre făcute de mână."""
import unittest
from datetime import date

from mymoneylab import comparatie_grup as cg


class Corelatie(unittest.TestCase):
    def test_aceeasi_ordine_si_intoarsa(self):
        self.assertAlmostEqual(cg.corelatie_rang({"A": 1, "B": 2, "C": 3}, {"A": 0.1, "B": 0.2, "C": 0.3}), 1.0)
        self.assertAlmostEqual(cg.corelatie_rang({"A": 1, "B": 2, "C": 3}, {"A": 0.3, "B": 0.2, "C": 0.1}), -1.0)

    def test_spearman_de_mana(self):
        # rangurile câștigului: B 1, A 2, D 3, C 4; d² = 1 + 1 + 1 + 1 = 4; ρ = 1 − 6 × 4 / (4 × 15) = 0,6
        self.assertAlmostEqual(cg.corelatie_rang({"A": 1, "B": 2, "C": 3, "D": 4},
                                                 {"A": 0.2, "B": 0.1, "C": 0.4, "D": 0.3}), 0.6)

    def test_prea_putine_sau_fara_variatie(self):
        self.assertIsNone(cg.corelatie_rang({"A": 1, "B": 2}, {"A": 0.1, "B": 0.2}))
        self.assertIsNone(cg.corelatie_rang({"A": 1, "B": 2, "C": 3}, {"A": 0.1, "B": None, "C": 0.3}))
        self.assertIsNone(cg.corelatie_rang({"A": 1, "B": 1, "C": 1}, {"A": 0.1, "B": 0.2, "C": 0.3}))

    def test_sus_minus_jos(self):
        # sus: A +30%, B +10% → 20%; jos: D −10%; diferența 30 de puncte; C (mijloc) nu contează
        self.assertAlmostEqual(cg.sus_minus_jos({"A": 2, "B": 2, "C": 1, "D": 0},
                                                {"A": 0.3, "B": 0.1, "C": 5.0, "D": -0.1}), 0.3)
        self.assertIsNone(cg.sus_minus_jos({"A": 2, "B": 1}, {"A": 0.3, "B": 0.1}))


def _r(z, s, scor, treime, grup="BET-NG"):
    return {"scris": z, "grup": grup, "simbol": s, "F5": {"scor": scor, "treime": treime}}


class Judecata(unittest.TestCase):
    """Două date scrise: 30.11.2026 (orizontul de 6 luni se încheie pe 30.05.2027) și 31.12.2026 (30.06.2027). La
    15.06.2027 numai prima e judecată. O firmă fără loc la F5 (greu de vândut) nu intră."""
    def setUp(self):
        self.rr = [_r("2026-11-30", "A", 0.9, 2), _r("2026-11-30", "B", 0.5, 1), _r("2026-11-30", "C", 0.1, 0),
                   {"scris": "2026-11-30", "grup": "BET-NG", "simbol": "D", "F5": {"lipsa": "greu de vândut"}},
                   _r("2026-12-31", "A", 0.9, 2), _r("2026-12-31", "B", 0.5, 1), _r("2026-12-31", "C", 0.1, 0),
                   _r("2026-11-30", "X", 0.9, 2, "BET-XT")]
        self.castig = lambda s, z, luni: {"A": 0.2, "B": 0.0, "C": -0.1, "D": 9.0}[s]

    def test_o_data_judecata(self):
        dd = cg.judeca(self.rr, "F5", "BET-NG", 6, self.castig, date(2027, 6, 15))
        self.assertEqual([x.scris for x in dd], [date(2026, 11, 30)])
        self.assertEqual(dd[0].firme, 3)
        self.assertAlmostEqual(dd[0].corelatie, 1.0)
        self.assertAlmostEqual(dd[0].sus_jos, 0.3)

    def test_rezumatul(self):
        r = cg.rezuma(self.rr, "F5", "BET-NG", 6, self.castig, date(2027, 7, 1))
        self.assertEqual((r.scrise, r.judecate, r.pe_plus), (2, 2, 2))
        self.assertAlmostEqual(r.corelatie, 1.0)
        self.assertFalse(r.poate_judeca)                            # 2 din 24
        self.assertEqual(cg.rezuma([], "T4", "BET-XT", 3, self.castig, date(2027, 7, 1)).judecate, 0)


class Stare(unittest.TestCase):
    def test_inainte_de_scriere(self):
        self.assertIn("prima scriere pe 30.11.2026", cg.stare("F1", "planul F1", [], date(2026, 11, 23)))

    def test_scris_nejudecat(self):
        rr = [_r("2026-11-30", s, v, t) for s, v, t in (("A", 0.9, 2), ("B", 0.5, 1), ("C", 0.1, 0))]
        t = cg.stare("F5", "planul F5", rr, date(2027, 1, 10))
        self.assertIn("o scriere (BET-NG), ultima 30.11.2026", t)
        self.assertIn("primele rezultate după 30.05.2027, la 6 luni", t)

    def test_judecat(self):
        rr = [_r("2026-11-30", s, v, t) for s, v, t in (("A", 0.9, 2), ("B", 0.5, 1), ("C", 0.1, 0))]
        t = cg.stare("F5", "planul F5", rr, date(2027, 6, 1), lambda s, z, l: {"A": 0.2, "B": 0.0, "C": -0.1}[s])
        self.assertIn("BET-NG, la 6 luni: 1 judecate, corelația medie +1,00 (1 pe plus), sus − jos +30,0 puncte", t)
        self.assertIn("informație până la 24", t)


if __name__ == "__main__":
    unittest.main()
