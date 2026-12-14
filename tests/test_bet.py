"""Componența BET și împărțirea în jumătăți (`bet.py`)."""
import unittest

from mymoneylab import bet, univers


class Imparte(unittest.TestCase):
    def test_sus_jos_cu_lipsa_la_sfarsit(self):
        sus, jos = bet.imparte({"A": 0.1, "B": 0.5, "C": None, "D": -0.2, "E": 0.5, "F": 0.0})
        self.assertEqual(sus, ["B", "E", "A"])
        self.assertEqual(jos, ["F", "D", "C"])


class Componenta(unittest.TestCase):
    def test_fisierul(self):
        data, p = bet.incarca()
        self.assertEqual(len(p), 20)
        self.assertAlmostEqual(sum(p.values()), 100, delta=0.05)     # 99,99 în pagina bvb.ro, din rotunjiri
        self.assertTrue(set(p) <= {t.simbol for t in univers.incarca()})


if __name__ == "__main__":
    unittest.main()
