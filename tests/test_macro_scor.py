"""Scorul macro (`macro_scor`; cererea autorului, 16.11.2026: sinteza și un scor acum și pe trimestrele următoare,
unde există prognoze). Ține: cel puțin un rând pe secțiune, în ordinea capitolului, fiecare cu de când până când;
regulile pe cazurile lor (prag, sens, „la fel”, „fără prognoză”, cursul dinspre leu, bursa după inflație); scorul ediției din 19.11.2026, refăcut de mână din cifrele modulului. Nu acoperă: dacă
regulile sunt bune — exercițiu, netestat pe trecut — și dacă prognozele Trading Economics sunt încă la zi."""
import unittest

from mymoneylab import macro_scor as m, manual
from mymoneylab.macro_scor import Factor, NIVEL, PROCENT, SCHIMBARE, STARE


class Scorul(unittest.TestCase):
    def test_cel_putin_un_factor_pe_sectiune(self):
        titluri = [s.titlu for s in manual.MACRO.sectiuni]
        self.assertEqual(list(dict.fromkeys(f.sectiune for f in m.FACTORI)), titluri)   # toate, în ordinea capitolului
        self.assertEqual(len(m.FACTORI), 15)            # plus CDS-ul (autorul, 16.11.2026) și gazele TTF
        for f in m.FACTORI:
            self.assertEqual(len(f.valori), len(m.COLOANE), f.ce)
            self.assertTrue(f.sursa and f.regula and f.zi, f.ce)
            self.assertIn("→", m.de_ce(f))
            if f.fel in (m.SCHIMBARE, m.PROCENT):
                self.assertTrue(f.reper_zi, f.ce)        # de când până când

    def test_cursul_dinspre_leu(self):
        f = Factor("s", "leul", PROCENT, "", (5.3494,), "16.11", "", reper=5.2785, reper_zi="30.09", prag=1.0, din_leu=True)
        self.assertAlmostEqual(m.miscare(f, 0), (5.2785 / 5.3494 - 1) * 100)
        self.assertEqual(m.punct(f, 0), (-1, ""))
        self.assertIn("leul a pierdut 1,33% față de euro", m.de_ce(f))

    def test_bursa_dupa_inflatie(self):
        # +2% într-un trimestru, cu inflația 0,9%: +1,1% real, sub pragul de 3% → stagnare, 0 (autorul, 16.11.2026)
        f = Factor("s", "S&P", PROCENT, "", (102.0,), "z", "", reper=100.0, reper_zi="r", prag=3.0, minus=0.9)
        self.assertEqual(m.punct(f, 0), (0, ""))
        f = Factor("s", "S&P", PROCENT, "", (104.0,), "z", "", reper=100.0, reper_zi="r", prag=3.0, minus=0.9)
        self.assertEqual(m.punct(f, 0), (1, ""))

    def test_schimbarea_cu_prag_si_sens(self):
        f = Factor("s", "dobânda", SCHIMBARE, "", (6.5, 6.25, 6.5, None, 6.0), "z", "", reper=6.5, prag=0.01, sens=-1)
        self.assertEqual([m.punct(f, i) for i in range(5)],
                         [(0, ""), (1, ""), (-1, ""), (0, m.FARA), (0, m.FARA)])

    def test_procentul(self):
        f = Factor("s", "S&P", PROCENT, "", (97.9, 98.0, None, None, None), "z", "", reper=100.0, prag=2.0)
        self.assertEqual(m.punct(f, 0), (-1, ""))       # −2,1%
        self.assertEqual(m.punct(f, 1), (0, ""))        # +0,1%

    def test_nivelul_ramane_cand_lipseste_prognoza(self):
        f = Factor("s", "VIX", NIVEL, "", (30.0, None, 14.0, None, None), "z", "", praguri=(15.0, 25.0), sens=-1)
        L = m.LA_FEL
        self.assertEqual([m.punct(f, i) for i in range(5)], [(-1, ""), (-1, L), (1, ""), (1, L), (1, L)])

    def test_treptele(self):
        # BNR, pondere 3: −0,25 → +1, −0,50 → +2, −1,00 → +3 (cel mult ponderea); +0,50 → −2
        f = Factor("s", "BNR", SCHIMBARE, "", (6.25, 5.75, 4.75, 5.25), "z", "", reper=6.5, prag=0.01, sens=-1,
                   pondere=3, trepte=(0.25, 0.50, 0.75))
        self.assertEqual([m.punct(f, i)[0] for i in range(4)], [1, 2, 3, -2])
        # PIB, pondere 2, pe niveluri: 4,5 → +2, 2,5 → +1, 1 → 0, −1 → −1, −3 → −2
        f = Factor("s", "PIB", NIVEL, "", (4.5, 2.5, 1.0, -1.0, -3.0), "z", "", praguri=((0.0, -2.0), (2.0, 4.0)),
                   pondere=2)
        self.assertEqual([m.punct(f, i)[0] for i in range(5)], [2, 1, 0, -1, -2])
        # o stare cu pondere 2 dă ±2
        f = Factor("s", "rating", STARE, "", (None,), "z", "", puncte=(-1,), motive=("a",), pondere=2)
        self.assertEqual(m.punct(f, 0), (-2, ""))
        self.assertEqual(m.maxim(), sum(x.pondere for x in m.FACTORI))

    def test_starea_ramane(self):
        f = Factor("s", "rating", STARE, "", (None,) * 5, "z", "", puncte=(-1, None, 1, None, None), motive=("a",))
        L = m.LA_FEL
        self.assertEqual([m.punct(f, i) for i in range(5)], [(-1, ""), (-1, L), (1, ""), (1, L), (1, L)])

    def test_editia_19_11_2026(self):
        # Cu ponderile și treptele (autorul, 16.11.2026): BNR 3, inflația, deficitul, ratingul, PIB-ul, S&P 2.
        # acum: inflația HICP 6,5 → 7,0 = +0,5 (−1 din 2), deficitul (+2), ratingul (−2), CDS 167 → 144 (+1), leul
        # 5,2785 → 5,3459 = −1,26% (−1), S&P −4,29% − 0,93% = −5,22% (−1), Brent 115,91 → 92,94 = −19,8% (+1), gazele
        # 69,40 → 83,20 = +19,9% (−1), VIX 24,56 (0), OCDE (+1); restul 0 → 0. Total −1. CDS-ul și gazele, fără
        # prognoză, dau 0 pe trimestre.
        # Inflația pe trimestre, din prognoza BNR (Raportul asupra inflației, graficul 4.2; autorul, 19.11.2026):
        # 7,0 → 7,4 → 6,7 → 6,1 → 4,9. Cu Trading Economics (6,4; 5,5; 5,0; 4,5) scorul era (−1, 0, 2, 3, 5).
        # T4 2026: inflația 7,4 = +0,4 (−1), BCE 2,75 (−1), Fed 4,25 (−1), deficitul (+2), ratingul (−2), OCDE (+1) → −2.
        # T1 2027: inflația −0,7 (+1), BCE 3,00 (−1), deficitul (+2), ratingul (−2), PIB 2,1% (+1), OCDE (+1) → +2.
        # T2 2027: BNR 6,25 = −0,25 (+1), inflația −0,6 (+1), deficitul (+2), ratingul (−2), OCDE (+1) → +3.
        # T3 2027: BNR 5,75 = −0,50 (+2), inflația −1,2 (+2), deficitul (+2), ratingul (−2), PIB 2,5% (+1), OCDE (+1)
        # → +6.
        self.assertEqual(m.scor(), (-1, -2, 2, 3, 6))
        inf = next(f for f in m.FACTORI if f.ce == "inflația anuală")
        self.assertEqual(inf.prognoza, m.BNR_RAI)
        self.assertTrue(all(f.prognoza == m.TE for f in m.FACTORI if f is not inf))
        self.assertEqual(m.maxim(), 22)                  # 3 + 5 × 2 + 9 × 1
        self.assertEqual(m.prag(22), 4)                  # o cincime din maxim
        self.assertEqual(m.citire(4), "vânt din spate")
        self.assertEqual(m.citire(-4), "vânt din față")
        self.assertEqual(m.citire(3), "echilibru")
        self.assertEqual(m.citire(0), "echilibru")
        self.assertEqual(m.semn(-3), "−3")


if __name__ == "__main__":
    unittest.main()


class EditiaTrecuta(unittest.TestCase):
    """Planul macro, pasul 6: „ce s-a schimbat de la ediția trecută”."""

    def test_aceleasi_randuri_si_alta_editie(self):
        self.assertEqual(set(m.TRECUTA), {f.ce for f in m.FACTORI})
        self.assertNotEqual(m.EDITIA_TRECUTA, m.EDITIA)
        self.assertTrue(all(len(p) == len(c) == len(m.COLOANE) for p, c in m.TRECUTA.values()))

    def test_scorul_trecut_e_suma_randurilor(self):
        self.assertEqual(m.scor_trecut(), (0, 0, 2, 3, 5))

    def test_schimbarile_au_puncte_mutate_si_cifre_noi(self):
        ss = {s.ce: s for s in m.schimbari()}
        self.assertTrue(ss["inflația anuală"].s_au_mutat_punctele)
        self.assertTrue(ss["inflația anuală"].de_ce)
        self.assertFalse(ss["petrolul Brent"].s_au_mutat_punctele)
        self.assertNotIn("dobânda BNR", ss)
        mutat = sum(s.puncte_acum[i] - s.puncte_inainte[i] for s in ss.values() for i in range(len(m.COLOANE)))
        self.assertEqual(mutat, sum(m.scor()) - sum(m.scor_trecut()))

    def test_rand_nou_apare_cu_zero_inainte(self):
        f = m.replace(m.FACTORI[0], ce="rând nou de probă")
        s = m.schimbari((f,))[0]
        self.assertEqual(s.puncte_inainte, (0,) * len(m.COLOANE))
