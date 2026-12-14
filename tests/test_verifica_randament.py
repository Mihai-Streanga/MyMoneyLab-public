"""Zona 3, verdictul cu trei stări față de broker (B12): instantaneul `Symbol` din 11.11.2026, și regula pe
rânduri sintetice."""
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import emisiuni, verifica_randament as v

INSTANTANEU = v.DOSAR / "symbol-2026-11-11.json"
DECONTARE = date(2026, 11, 13)      # T+2 din 11.11.2026


class Instantaneul(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.verdicte = {x.simbol: x for x in v.judeca_instantaneu(INSTANTANEU)}

    def test_numaratorile(self):
        stari = [x.stare for x in self.verdicte.values()]
        self.assertEqual((len(stari), stari.count(v.POTRIVIT), stari.count(v.DIFERIT), stari.count(v.REFUZAT)),
                         (76, 65, 11, 0))   # 84 / 69 / 15 cu emisiunile de dinainte de 2025, scoase (decizia autorului)
        self.assertTrue(all(x.stare_dobanda == v.POTRIVIT for x in self.verdicte.values()))

    def test_r3202a(self):
        # Ask 98,0989, YTM 7,685662 (API); calculul 7,685654 (zona 3, verificată pe 7,6591 și 7,7070)
        x = self.verdicte["R3202A"]
        self.assertEqual(x.stare, v.POTRIVIT)
        self.assertEqual(round(x.calculat, 6), D("7.685654"))

    def test_cea_mai_mare_abatere(self):
        x = max(self.verdicte.values(), key=lambda x: abs(x.abatere))
        self.assertEqual((x.simbol, x.stare, round(x.abatere, 6)), ("R2912C", v.DIFERIT, D("0.033206")))

    def test_textul(self):
        rez = v.text(list(self.verdicte.values()))
        self.assertIn("65 potrivite, 11 diferite, 0 refuzate, din 76", rez[0])
        self.assertIn("76 potrivite", rez[1])


class Regula(unittest.TestCase):
    L = emisiuni.incarca()["R3202A"]

    def rand(self, **k):
        return {"Symbol": "R3202A", "Ask": 98.0989, "YTM": 7.685661988391916, "Dirty": 103.42218767123288} | k

    def test_potrivit_si_diferit_la_prag(self):
        calc = v.judeca(self.L, self.rand(), DECONTARE).calculat
        self.assertEqual(v.judeca(self.L, self.rand(YTM=float(calc + v.ADMIS_RANDAMENT / 2)), DECONTARE).stare,
                         v.POTRIVIT)
        self.assertEqual(v.judeca(self.L, self.rand(YTM=float(calc + 2 * v.ADMIS_RANDAMENT)), DECONTARE).stare,
                         v.DIFERIT)

    def test_dobanda_diferita(self):
        self.assertEqual(v.judeca(self.L, self.rand(Dirty=103.43), DECONTARE).stare_dobanda, v.DIFERIT)

    def test_refuzat_fara_ask_sau_ytm(self):
        x = v.judeca(self.L, self.rand(Ask=None), DECONTARE)
        self.assertEqual((x.stare, x.stare_dobanda), (v.REFUZAT, v.REFUZAT))
        self.assertIn("Ask", x.motiv)
        self.assertEqual(v.judeca(self.L, self.rand(YTM=None), DECONTARE).stare, v.REFUZAT)

    def test_refuzat_cand_calculul_se_opreste(self):
        # decontarea după scadență (18.02.2032): dobânda refuză
        x = v.judeca(self.L, self.rand(), date(2032, 3, 1))
        self.assertEqual(x.stare, v.REFUZAT)
        self.assertTrue(x.motiv)

    def test_alt_simbol_opreste(self):
        with self.assertRaises(ValueError):
            v.judeca(self.L, self.rand(Symbol="R3203A"), DECONTARE)


if __name__ == "__main__":
    unittest.main()
