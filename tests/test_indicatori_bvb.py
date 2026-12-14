"""Indicatorii bvb.ro (decizia autorului, 15.11.2026: „etalonul e ce e pe BVB”): citirea tabelului „Indicatori”."""
import tempfile
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import indicatori_bvb as b

CAP = "".join(f'<th scope="col">{c}</th>' for c in b.CAP)
TGN = ('<td><a href="/x?s=TGN"><b>\n TGN </b></a></td><td>ROTGNTACNOR8</td><td align="right">16.389.190.848</td>'
       '<td align="right">4.980.786.595</td><td align="right">30.06.2026</td><td align="right">3,29</td>'
       '<td align="right">22,62</td><td align="right">30.06.2026</td><td align="right">2,45</td>'
       '<td align="right">2025</td><td align="center">C</td>')
EBS = ('<td><b>EBS</b></td><td>AT0000652011</td><td align="right">255.134.689.656</td>'
       + '<td align="right">&nbsp;</td>' * 7 + '<td align="center">I</td>')


def pagina(cap=CAP, randuri=(TGN, EBS)):
    return (f'<table id="gv"><thead><tr>{cap}</tr></thead><tbody>'
            + "".join(f"<tr>{r}</tr>" for r in randuri) + "</tbody></table>")


class Citirea(unittest.TestCase):

    def test_randul_tgn_cu_cifrele_bvb(self):
        t = b.din_rand("TGN", b.citeste(pagina())["TGN"])
        self.assertEqual((t.capitalizare, t.capitaluri, t.pbv, t.per, t.divy, t.an_dividend, t.tip),
                         (D(16389190848), D(4980786595), D("3.29"), D("22.62"), D("2.45"), 2025, "C"))
        self.assertEqual((t.data_capitaluri, t.data_per), (date(2026, 6, 30), date(2026, 6, 30)))
        self.assertEqual(round(t.profit), 724544246)          # capitalizarea / PER

    def test_celula_goala_ramane_goala(self):
        e = b.din_rand("EBS", b.citeste(pagina())["EBS"])
        self.assertIsNone(e.per)
        self.assertIsNone(e.profit)

    def test_capul_schimbat_sau_tabelul_lipsa_opresc(self):
        with self.assertRaisesRegex(ValueError, "capul tabelului"):
            b.citeste(pagina(cap=CAP.replace("PER", "P/E", 1)))
        with self.assertRaisesRegex(ValueError, "lipsește"):
            b.citeste("<html></html>")
        with self.assertRaisesRegex(ValueError, "niciun rând"):
            b.citeste(pagina(randuri=()))

    def test_pagina_stricata_nu_atinge_fisierul(self):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "i.json"
            self.assertEqual(b.descarca(cale, aduce=pagina), 2)
            vechi = cale.read_text(encoding="utf-8")
            with self.assertRaises(ValueError):
                b.descarca(cale, aduce=lambda: "<html></html>")
            self.assertEqual(cale.read_text(encoding="utf-8"), vechi)
            self.assertEqual(b.incarca(cale)[1]["TGN"].per, D("22.62"))
            self.assertEqual(b.incarca(Path(d) / "lipsa.json"), ("", {}))

    def test_scrie_si_cand_dosarul_lipseste(self):
        # instalarea v2, 13.12.2026: într-o clonă nouă `date/cache/` nu există, iar descărcarea cădea cu
        # FileNotFoundError; fișele companiilor rămâneau fără P/E
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "cache" / "i.json"
            self.assertEqual(b.descarca(cale, aduce=pagina), 2)
            self.assertTrue(cale.exists())


if __name__ == "__main__":
    unittest.main()
