"""Indicii BVB pentru comparațiile graficului (`indici_bvb.py`): compoziția din pagina unui indice, tabelul D.2.1 al
buletinului lunar citit după numele coloanelor, indicii și sectorul unui titlu, și comparația graficului cu un indice
scris cu alte litere.

Nu acoperă: paginile bvb.ro reale (proba, la mână, pe 17.11.2026: BET 20 de titluri, BET-NG 13, TGN în 6 indici;
BET din buletinul pe octombrie, 35.129,76 pe 30.10.2026, egal cu fila „Valori închidere” a paginii indicelui)."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from mymoneylab import grafic_tehnic, indici_bvb as ib

PAGINA = """<table><tr><th>Simbol</th><th>Societate</th><th>Acțiuni</th></tr>
<tr><td><a href="x">SNP</a></td><td>OMV PETROM S.A.</td><td>62.311.667.058</td></tr>
<tr><td>TGN</td><td>S.N.T.G.N. TRANSGAZ S.A.</td><td>188.381.504</td></tr>
<tr><td>Total</td><td></td></tr></table>"""

# capul: trei indici, BET și BET-NG cu lei și euro, ROTX numai în lei → 5 valori pe rând
BULETIN = ["D.2.1. Indici bursieri / Indices\nDATA / DATE\nBET\nBET-NG\nROTX\nRON\nEUR\nRON\nEUR\nRON\n"
           "01.10.2026\n31.772,78\n20.947,93\n2.446,87\n1.604,49\n71.920,47\n"
           "02.10.2026\n32.330,90\n21.048,69\n-\n1.617,53\n72.000,00\nD.2.2. Altceva"]


class Componenta(unittest.TestCase):
    def test_simbolurile_din_tabel(self):
        self.assertEqual(ib.componenta(PAGINA), ["SNP", "TGN"])

    def test_indicii_si_sectorul_unui_titlu(self):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "c.json"
            ib.citeste_componente(("BET", "BET-NG"), cale, lambda i: PAGINA if i == "BET-NG" else PAGINA.replace("SNP", "TLV"),
                                  date(2026, 11, 17))
            self.assertEqual(json.loads(cale.read_text(encoding="utf-8"))["citit"], "2026-11-17")
            self.assertEqual(ib.ai_lui("TGN", cale), ["BET", "BET-NG"])
            self.assertEqual(ib.ai_lui("TLV", cale), ["BET"])
            self.assertEqual(ib.sectorul("TGN", cale), ["SNP"])
            self.assertEqual(ib.sectorul("TLV", cale), [])           # în afara BET-NG: fără sector

    def test_pagina_goala_se_refuza(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            ib.citeste_componente(("BET",), Path(d) / "c.json", lambda i: "<table></table>")


class Buletinul(unittest.TestCase):
    def test_coloanele_dupa_nume(self):
        v = ib.valori_tabel(BULETIN)
        self.assertEqual(v["BET"], {date(2026, 10, 1): 31772.78, date(2026, 10, 2): 32330.90})
        self.assertEqual(v["BET-NG"], {date(2026, 10, 1): 2446.87})      # „-”: indicele lipsește în ziua aceea
        self.assertEqual(v["ROTX"], {date(2026, 10, 1): 71920.47, date(2026, 10, 2): 72000.0})

    def test_un_rand_scurt_se_refuza(self):
        with self.assertRaises(ValueError):
            ib.valori_tabel([BULETIN[0].replace("71.920,47\n", "")])

    def test_data_rupta_si_monedele_amestecate(self):
        # 1.2017–6.2018: anul pe rândul următor și rândul monedelor amestecat, cu numărul lor bun (2 × 3 − 1 = 5)
        text = ["\n".join(["D.2.1. Indici bursieri / Indices", "DATA", "/", "DATE", "BET", "BET-NG", "ROTX",
                           "RON", "EUR", "RON", "RON", "EUR",
                           "03.01.", "2017", "7.164,35", "5.521,08", "651,28", "498,65", "30.078,78"])]
        v = ib.valori_tabel(text)
        self.assertEqual((v["BET"], v["BET-NG"], v["ROTX"]), ({date(2017, 1, 3): 7164.35}, {date(2017, 1, 3): 651.28},
                                                             {date(2017, 1, 3): 30078.78}))

    def test_fara_tabel(self):
        with self.assertRaises(ValueError):
            ib.valori_tabel(["altceva"])


@unittest.skipUnless(ib.ZILNIC.is_file(), "fișierul indicilor lipsește")
class FisierulReal(unittest.TestCase):
    def test_bet_ca_in_bet_indici(self):
        # aceeași sursă, alt cititor: BET egal la ban în toate zilele comune; lipsesc numai 8–9.2023 (tabelul e desenat)
        from mymoneylab import tehnic
        z, v = ib.zilnic("BET")
        nou, vechi = dict(zip(z, v)), tehnic.bet_zilnic()
        comune = [d for d in vechi if d in nou]
        self.assertGreater(len(comune), 2400)
        self.assertEqual([d for d in comune if abs(nou[d] - vechi[d]) > 0.005], [])
        self.assertEqual({(d.year, d.month) for d in vechi if d not in nou}, {(2023, 8), (2023, 9)})

    def test_bet_tr_si_bet_trn_ca_in_bet_indici(self):
        # coloanele 2 și 3 ale capului: verifică așezarea pe poziții, nu numai prima coloană
        d = json.loads((ib.DOSAR / "bet-indici.json").read_text(encoding="utf-8"))["zile"]
        for k, n in ((1, "BET-TR"), (2, "BET-TRN")):
            z, v = ib.zilnic(n)
            nou = dict(zip(z, v))
            com = [x for x in d if d[x][k] and date.fromisoformat(x) in nou]
            with self.subTest(n):
                self.assertGreater(len(com), 1000)
                self.assertEqual([x for x in com if abs(nou[date.fromisoformat(x)] - float(d[x][k])) > 0.005], [])


class Comparatia(unittest.TestCase):
    def test_numele_indicelui_fara_litere_mari(self):
        vechi = ib.zilnic
        ib.zilnic = lambda i: ([date(2026, 10, 1)], [4605.41]) if i == "BETPlus" else None
        try:
            self.assertEqual(grafic_tehnic.serie_comparata("BETPLUS"), ([date(2026, 10, 1)], [4605.41]))
            self.assertIsNone(grafic_tehnic.serie_comparata("BET-FI"))
        finally:
            ib.zilnic = vechi


if __name__ == "__main__":
    unittest.main()
