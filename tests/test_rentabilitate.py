"""Rentabilitatea și îndatorarea, într-un chenar („cifrele firmei”, propunerea 6): marjele pe 12 luni, culoarea numai
din rândurile scorului care au regula, aceleași cifre ca linia de sus; proba pe cele 13 din BET-NG."""
import re
import unittest
from decimal import Decimal as D
from types import SimpleNamespace as N

from mymoneylab import rentabilitate as rt, trimestre as tr

M = 10**6


def per(luni, venit, exploatare, amortizare, profit, sursa="raportul, p. 5"):
    return {"luni": luni, "venit": venit * M, "exploatare": exploatare * M, "amortizare": amortizare * M,
            "profit": profit * M, "sursa": sursa, "pdf": "r.pdf"}


C = {"2025-06-30": per(6, 400, 40, 10, 30), "2025-12-31": per(12, 1000, 100, 30, 80),
     "2026-06-30": per(6, 500, 60, 15, 45)}


def rand(punct, cifra="cifra", regula="regula"):
    return N(punct=punct, cifra=cifra, regula=regula, sursa="analiza, 6", zi="2025", baza="grupul")


CIFRE = {"fund": {"roe": 12.5, "datorii_ebitda": 2.46, "roa": 5.0, "profit_12": 50 * M, "active": 1000 * M,
                  "active_sursa": "raportul S1, p. 8", "zi_capitaluri": "2026-06-30"},
         "randuri_f": {28: rand(2), 29: rand(-1, "12,0% față de 10,0%"), 20: rand(0), 18: rand(1), 21: rand(-1)}}
JSON = {"20": {"valoare": 1.35}, "21": {"valoare": 0.9}}


class Pe12Luni(unittest.TestCase):
    def test_anul_trecut_plus_perioada_minus_aceeasi(self):
        x, cum, surse = tr.pe_12_luni(C)
        self.assertEqual((x["venit"], x["exploatare"], x["amortizare"], x["profit"]),
                         (D(1100 * M), D(120 * M), D(35 * M), D(95 * M)))
        self.assertEqual(cum, "anul 2025 + 6 luni 2026 − 6 luni 2025")
        self.assertEqual(len(surse), 3)

    def test_fara_perioada_de_anul_trecut(self):
        self.assertIsNone(tr.pe_12_luni({"2026-06-30": per(6, 500, 60, 15, 45)}))


class Chenar(unittest.TestCase):
    def setUp(self):
        self.ii = {i.nume: i for i in rt.calculeaza(CIFRE, C, "grupul", JSON)}

    def test_marjele_pe_12_luni(self):
        self.assertAlmostEqual(self.ii["marja EBITDA"].valoare, 155 * 100 / 1100)
        self.assertAlmostEqual(self.ii["marja din exploatare"].valoare, 120 * 100 / 1100)
        self.assertAlmostEqual(self.ii["marja netă"].valoare, 95 * 100 / 1100)

    def test_culoarea_numai_din_randurile_cu_regula(self):
        sens = {k: i.sens for k, i in self.ii.items()}
        self.assertEqual(sens, {"ROE": 0, "ROA": 0, "marja EBITDA": 0, "marja din exploatare": -1, "marja netă": 0,
                                "datoriile / averea netă": 0, "datoria netă / EBITDA": 1, "lichiditatea curentă": -1})
        for k in ("ROA", "marja EBITDA", "marja netă"):
            self.assertEqual(self.ii[k].regula, rt.FARA_REGULA)
        self.assertIn("rândul 29", self.ii["marja din exploatare"].regula)
        # ROE: punctul rândului 28 scris, culoarea nu (grupa C, ca în linie; pasul 0 al etapei F, 23.11.2026)
        self.assertIn("rândul 28", self.ii["ROE"].scurt)
        self.assertIn("ca în linie", self.ii["ROE"].scurt)

    def test_cifrele_din_linie_si_din_randuri(self):
        self.assertEqual((self.ii["ROE"].valoare, self.ii["datoria netă / EBITDA"].valoare), (12.5, 2.46))
        self.assertEqual((self.ii["datoriile / averea netă"].valoare, self.ii["lichiditatea curentă"].valoare), (1.35, 0.9))
        self.assertEqual(self.ii["ROA"].valoare, 5.0)
        self.assertIn("1.000,0 mil. lei activele totale la 30.06.2026", self.ii["ROA"].cum)
        self.assertIn("raportul S1, p. 8", self.ii["ROA"].cum)
        roa = rt.calculeaza({**CIFRE, "fund": {"roe": 12.5}}, C, "grupul", JSON)[1]
        self.assertIsNone(roa.valoare)
        self.assertIn("activele totale lipsesc", roa.cum)

    def test_fara_fisa(self):
        ii = rt.calculeaza({}, {}, "grupul", {})
        self.assertTrue(all(i.sens == 0 for i in ii))
        self.assertIn("la fișa firmei", ii[0].cum)


class PeBetNg(unittest.TestCase):
    BET_NG = "TGN SNN SNG TEL RRC H2O EL SNP PE GREEN COTE OIL PTR".split()

    def test_pe_toate_13(self):
        from mymoneylab import fisa_actiune as fa, pagina as pg
        for s in self.BET_NG:
            with self.subTest(s):
                c = pg.cifre_firmei(s)
                d = tr.incarca(s)
                t = d["pe_trimestre"]
                ii = {i.nume: i for i in rt.calculeaza(c, t["cumulate"], t.get("baza", "grupul"), d["randuri"])}
                self.assertEqual(ii["ROE"].valoare, c["fund"]["roe"])
                self.assertEqual(ii["datoria netă / EBITDA"].valoare, c["fund"]["datorii_ebitda"])
                # ROA: activele totale transcrise (autorul, 23.11.2026), din bilanțul averii nete, cu pagina
                cap = d["capitaluri"]
                self.assertGreater(cap["active"], cap["lei"])
                self.assertRegex(cap["active_sursa"], r"p\. \d+")
                self.assertAlmostEqual(ii["ROA"].valoare, c["fund"]["profit_12"] / cap["active"] * 100, 9)
                self.assertLess(ii["ROA"].valoare, ii["ROE"].valoare)
                # marja din exploatare = cea de acum din rândul 29 (aceleași perioade, la o zecimală)
                r29 = c["randuri_f"][29].cifra
                m = re.match(r"(-?−?[\d.]+,\d)%", r29)
                if m:
                    self.assertEqual(f"{ii['marja din exploatare'].valoare:.1f}".replace(".", ","),
                                     m.group(1).replace("−", "-"), r29)
                self.assertEqual(ii["ROE"].sens, 0)
                for k, nr in (("marja din exploatare", 29), ("datoriile / averea netă", 20),
                              ("datoria netă / EBITDA", 18), ("lichiditatea curentă", 21)):
                    p = c["randuri_f"][nr].punct
                    self.assertEqual(ii[k].sens, (p > 0) - (p < 0), k)
                h = pg.html_rentabilitate(fa.construieste(s, {}), c)
                self.assertEqual(h.count('<tr><td class="st">'), 8)


if __name__ == "__main__":
    unittest.main()
