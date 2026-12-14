import json
import tempfile
import unittest
from pathlib import Path

from mymoneylab import macro_scor as m
from mymoneylab import prognoze_macro as pm


class Randuri(unittest.TestCase):
    def test_cele_20_din_editia_de_azi(self):
        rr = pm.randuri()
        self.assertEqual(len(rr), 20)
        self.assertEqual({r.cifra for r in rr}, set(pm.REAL))
        bnr = [r for r in rr if r.cifra == "dobânda BNR"]
        self.assertEqual([(r.perioada, r.prognoza, r.reper) for r in bnr],
                         [("T4 2026", 6.5, 6.5), ("T1 2027", 6.5, 6.5), ("T2 2027", 6.25, 6.5), ("T3 2027", 5.75, 6.5)])
        self.assertEqual({r.sursa for r in bnr}, {m.TE})
        inf = [r for r in rr if r.cifra == "inflația anuală"]
        self.assertEqual([(r.perioada, r.prognoza, r.sursa) for r in inf],
                         [(c, v, m.BNR_RAI) for c, v in zip(m.COLOANE[1:], (7.4, 6.7, 6.1, 4.9))])

    def test_sursa_fiecarui_rand_in_jurnal(self):
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            j = Path(d) / "j.jsonl"
            rr = [r for r in pm.randuri() if r.perioada == "T4 2026"]
            pm.scrie(rr, j, "2026-11-19", "e1")
            surse = {x["cifra"]: x["sursa"] for x in pm.citeste(j)}
            self.assertEqual(surse["inflația anuală"], m.BNR_RAI)
            self.assertEqual(surse["dobânda BNR"], m.TE)

    def test_fara_prognoza_nu_intra(self):
        f = m.Factor("secțiunea", "dobânda BNR", m.SCHIMBARE, "r", (6.5, None, 6.0, None, None), "z", "s")
        self.assertEqual([(r.perioada, r.prognoza) for r in pm.randuri((f,))], [("T1 2027", 6.0)])


class Jurnal(unittest.TestCase):
    def test_o_editie_o_singura_data_si_judecata(self):
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            j, r = Path(d) / "j.jsonl", Path(d) / "r.csv"
            self.assertEqual(pm.stare(j, r), "neînceput: planul se scrie înaintea primei scrieri")
            rr = [pm.Rand("dobânda BNR", "T4 2026", 6.25, 6.5, "%"), pm.Rand("inflația anuală", "T4 2026", 6.4, 6.9, "%")]
            self.assertEqual(pm.scrie(rr, j, "2026-11-18", "e1"), 2)
            with self.assertRaises(ValueError):
                pm.scrie(rr, j, "2026-11-19", "e1")
            self.assertEqual(json.loads(j.read_text(encoding="utf-8").splitlines()[0])["eveniment"], "M4")
            self.assertEqual(pm.stare(j, r), "2 scrise înainte; nejudecat încă")
            r.write_text("cifra,perioada,valoare,publicat,sursa\ndobânda BNR,T4 2026,6.5,2027-01-01,bnr.ro\n",
                         encoding="utf-8")
            jud = pm.judeca(pm.citeste(j), pm.reale(r))
            self.assertEqual(len(jud), 1)
            self.assertAlmostEqual(jud[0]["eroare"], 0.25)
            self.assertAlmostEqual(jud[0]["eroare_reper"], 0.0)
            self.assertIn("1 judecate: eroarea medie 0,25 puncte", pm.stare(j, r))

    def test_capul_tabelului_cifrelor_reale(self):
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            r = Path(d) / "r.csv"
            r.write_text("cifra,valoare\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                pm.reale(r)


if __name__ == "__main__":
    unittest.main()
