"""Bugetele pe 2026, transcrise de agent din raportul brokerului („Agregator BVC 2026”, 21.04.2026) în
`date/piata/bugete/bugete-2026.csv`: proba transcrierii pe totalurile scrise în raport (pagina 2: cifra de afaceri
bugetată cumulată 86,7 mld. RON; pagina 3: profitul net bugetat cumulat 10,9 mld. RON).

Nu acoperă: două greșeli care se compensează, o cifră mutată pe alt rând."""
import csv
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

FISIER = Path(__file__).resolve().parents[1] / "date" / "piata" / "bugete" / "bugete-2026.csv"


class TestBugete2026(unittest.TestCase):
    def setUp(self):
        with open(FISIER, encoding="utf-8", newline="") as f:
            self.r = list(csv.DictReader(f))

    def test_31_de_companii_o_data(self):
        simboluri = [x["simbol"] for x in self.r]
        self.assertEqual(len(simboluri), 31)
        self.assertEqual(len(set(simboluri)), 31)

    def test_totalurile_raportului(self):
        ca = sum(int(x["cifra_afaceri_bugetata"]) for x in self.r)
        profit = sum(int(x["profit_net_bugetat"]) for x in self.r)
        self.assertAlmostEqual(ca / 1e9, 86.7, delta=0.05)
        self.assertAlmostEqual(profit / 1e9, 10.9, delta=0.05)

    def test_sursa_si_data_pe_fiecare_rand(self):
        for x in self.r:
            self.assertEqual((x["an"], x["sursa"], x["data_sursei"]),
                             ("2026", "broker-Agregator-BVC-2026.pdf", "2026-04-21"))

    def test_fara_tgn(self):
        """TGN nu e în raport: bugetul ei nu apăruse la 21.04.2026 (nota de pe pagina 1)."""
        self.assertNotIn("TGN", {x["simbol"] for x in self.r})


class TestBugeteleSiPerulAnticipat(unittest.TestCase):
    """`bugete.py`: cele două fișiere, bugetul anului și P/E FWD (cererea autorului, 15.11.2026)."""

    def setUp(self):
        from mymoneylab import bugete
        self.m = bugete
        self.b = bugete.incarca()

    def test_tgn_din_nota_bugetului_aprobat(self):
        # nota „Art.12” supusă adunării din 26–27.05.2026, aprobată prin HAGOA nr. 2 din 26.05.2026: 378.681 mii lei;
        # veniturile din exploatare înainte de echilibrare și construcții (IFRIC 12), 2.817.051 mii (p. 1)
        x = self.b[("TGN", 2026)]
        self.assertEqual((x.profit_net, x.data, x.cifra_afaceri), (D(378681000), date(2026, 5, 26), D(2817051000)))
        self.assertTrue((self.m.DOSAR / x.sursa.split(" ")[0]).exists())

    def test_raportul_broker_ramane_sub_bugetele_firmelor(self):
        # 31 din raport + TGN, RRC, SNG, H2O, GREEN, COTE, OIL, CFH, EAI, ATB (din documentele firmelor, nu sunt în raport);
        # BVB, SFG, AROBS și IMP, din documentele AGA, sunt și în raport, deci nu adaugă
        self.assertEqual(sum(1 for (s, a) in self.b if a == 2026), 41)
        snn = self.b[("SNN", 2026)]                     # rectificat pe 29.10.2026; cel din raport, dedesubt
        self.assertEqual((snn.profit_net, snn.inainte.profit_net), (D(1177864000), D(2064611000)))
        self.assertEqual(self.m.al_anului(self.b, "SNN", date(2026, 6, 1)).profit_net, D(2064611000))
        self.assertEqual(self.m.al_anului(self.b, "SNN", date(2026, 11, 23)).profit_net, D(1177864000))

    def test_bugetul_rrc_e_pierdere_fara_pe_anticipat(self):
        # BVC 2026, p. 31: −50.349 mii USD × 4,40 (cursul bugetului, p. 4); pe pierdere, P/E FWD n-are sens
        x = self.b[("RRC", 2026)]
        self.assertEqual((x.profit_net, x.cifra_afaceri, x.data), (D(-221535600), D(13434665200), date(2026, 4, 29)))
        self.assertTrue((self.m.DOSAR / x.sursa.split(" ")[0]).exists())
        self.assertIsNone(self.m.pe_anticipat(D(16732), x))

    def test_numai_bugetul_anului_publicat_pana_azi(self):
        self.assertIsNone(self.m.al_anului(self.b, "TGN", date(2026, 5, 25)))   # înainte de adunare
        self.assertIsNotNone(self.m.al_anului(self.b, "TGN", date(2026, 11, 16)))
        self.assertIsNone(self.m.al_anului(self.b, "TGN", date(2027, 1, 5)))    # bugetul de anul trecut nu se ia

    def test_per_anticipat_tgn(self):
        # capitalizarea bvb.ro 16.389.190.848 / 378.681.000 = 43,28 (propunerea, tabelul)
        pe = self.m.pe_anticipat(D(16389190848), self.b[("TGN", 2026)])
        self.assertEqual(round(pe, 2), D("43.28"))
        self.assertIsNone(self.m.pe_anticipat(None, self.b[("TGN", 2026)]))
        self.assertIsNone(self.m.pe_anticipat(D(1), None))

    def test_profit_bugetat_negativ_fara_per(self):
        x = self.m.Buget("X", 2026, None, D(-5), "s", date(2026, 1, 1))
        self.assertIsNone(self.m.pe_anticipat(D(100), x))

    def test_emitentul_bate_raportul_si_randul_stricat_opreste(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a.csv", Path(d) / "b.csv"
            cap = "simbol,an,cifra_afaceri_bugetata,profit_net_bugetat,sursa,data_sursei\n"
            a.write_text(cap + "X,2026,10,5,raport,2026-04-21\n", encoding="utf-8")
            b.write_text(cap + "X,2026,,7,firma,2026-05-26\n", encoding="utf-8")
            self.assertEqual(self.m.incarca((a, b))[("X", 2026)].profit_net, D(7))
            b.write_text(cap + "X,2026,,sapte,firma,2026-05-26\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "b.csv, rândul 2"):
                self.m.incarca((a, b))
            b.write_text(cap + "X,2026,,7,firma,2026-04-01\n", encoding="utf-8")     # publicat înaintea celui înlocuit
            with self.assertRaisesRegex(ValueError, "ordinea publicării"):
                self.m.incarca((a, b))


BET_NG = ("TGN", "SNN", "SNG", "TEL", "RRC", "H2O", "EL", "SNP", "PE", "GREEN", "COTE", "OIL", "PTR")
# firmele din afara BET-NG cu bugetul din documentele firmei, nu din raportul brokerului (fișa CFH, 3.12.2026: CFH nu e
# în agregator, iar bugetul ei are numai profitul brut)
ALTELE = ("CFH", "EAI", "ATB", "BVB", "SFG", "AROBS", "IMP")


class TestBugeteleFirmelor(unittest.TestCase):
    """`bugete-emitenti.csv`: bugetul pe 2026 din documentele firmei, pe toate 13 din BET-NG (propunerea 4), și pe
    firmele din `ALTELE`."""

    def setUp(self):
        from mymoneylab import bugete
        self.m = bugete
        self.b = bugete.incarca((bugete.FISIERE[1],))

    def test_toate_din_bet_ng_afara_de_pe_cu_documentul_langa_fisier(self):
        self.assertEqual({s for (s, a) in self.b if a == 2026}, (set(BET_NG) - {"PE"}) | set(ALTELE))
        self.assertIn("nu supune un buget", self.m.FARA_BUGET["PE"])
        for (s, _), x in self.b.items():
            with self.subTest(s):
                self.assertTrue((self.m.DOSAR / x.sursa.split(" ")[0]).exists(), x.sursa[:60])
                self.assertIn(x.baza, (self.m.COMPANIA, self.m.GRUPUL))
                self.assertIn("p. ", x.sursa)                                     # cu pagina

    def test_cifrele_din_documente(self):
        # (venitul, profitul net), în lei: rândurile 1 și 26 ale BVC-urilor de stat, tabelele celorlalte (sursa, pe rând)
        asteptat = {"SNN": (4964350000, 1177864000), "SNG": (7742264000, 1931298000), "TEL": (7591647000, 238649000),
                    "H2O": (11482569000, 3004305000), "EL": (12143000000, 281100000), "SNP": (30891000000, 2840000000),
                    "GREEN": (11828000, 1788000), "COTE": (581401000, 28648000), "OIL": (369720000, 12922000),
                    "PTR": (71531000, 8233000),
                    # CFH: veniturile totale; profitul net = profitul brut 146,6 mil. × 0,84 (hotărârea autorului, 3.12.2026)
                    "CFH": (1227000000, 123144000),
                    # EAI: cifra de afaceri, pe grup; profitul net = profitul brut 111 mil. × 0,84 (ca la CFH)
                    "EAI": (1014000000, 93240000),
                    # ATB: veniturile totale; bugetul rectificat de AGOA din 29.10.2026 (hotărârea autorului, 4.12.2026)
                    "ATB": (622423000, 11000),
                    # BVB: veniturile operaționale; bugetul individual, AGOA din 29.04.2026 (și în raportul brokerului)
                    "BVB": (50813000, 18112000),
                    # SFG: veniturile totale și profitul normalizat, fără IFRS 16; bugetul grupului, AGOA din 29.04.2026
                    "SFG": (1696400000, 72700000),
                    # AROBS: cifra de afaceri și profitul net, pe IFRS; bugetul grupului, AGOA din 27.04.2026
                    "AROBS": (552000000, 35000000),
                    # IMP: veniturile și rezultatul, fără reevaluări; bugetul grupului în euro, AGOA din 29.04.2026, în lei la
                    # cursul BNR din ziua adunării (5,1004)
                    "IMP": (432409265, 46073632)}
        for s, (v, p) in asteptat.items():
            self.assertEqual((self.b[(s, 2026)].cifra_afaceri, self.b[(s, 2026)].profit_net), (D(v), D(p)), s)

    def test_baza_companiei_probata_pe_formularul_mf(self):
        """Realizatul 2025 scris în documentele de buget e profitul din formularul MF al companiei singure (deci
        bugetul e al companiei, nu al grupului): TGN p. 2 („Achieved 2025” 788.156 mii), SNG referatul p. 8
        (3.138.316 mii), SNP p. 4 (3.068 mil.), SNN nota inițială p. 3 (2.064.611 + 334.020 mii)."""
        from mymoneylab import exercitiu_valoare_actiuni as ev
        mf = ev.incarca_cifre()
        for s, doc, unit in (("TGN", 788156, 1000), ("SNG", 3138316, 1000), ("SNP", 3068, 10**6),
                             ("SNN", 2064611 + 334020, 1000)):
            with self.subTest(s):
                self.assertEqual(self.b[(s, 2026)].baza, self.m.COMPANIA)
                self.assertLessEqual(abs(mf[(s, 2025)].profit - doc * unit), unit)


    def test_sfg_profitul_pe_alta_baza(self):
        # bugetul SFG e normalizat și fără IFRS 16, fișa e cu IFRS 16: gradul la profit nu se socotește (fișa SFG, 4.12.2026)
        from mymoneylab import fundamental_scor as fs
        x = self.b[("SFG", 2026)]
        self.assertIn("IFRS 16", x.profit_alta_baza)
        r = self.m.realizare(x, fs.CIFRE["SFG"]["pe_trimestre"]["cumulate"], self.m.GRUPUL)
        self.assertEqual((r.randuri[1].buget, r.randuri[1].realizat, r.randuri[1].anul_trecut),
                         (D(72700000), None, D(71900000)))

class An:
    def __init__(self, an, profit, grup="", pdf="mf.pdf"):
        self.an, self.profit, self.grup, self.pdf = an, D(profit), grup, pdf


class TestRealizarea(unittest.TestCase):
    """`bugete.realizare`: bugetul față de anul trecut și cât s-a făcut din el (propunerea 4)."""

    CUM = {"2025-12-31": {"luni": 12, "venit": "1000", "profit": "120", "sursa": "anul 2025", "pdf": "a.pdf"},
           "2026-06-30": {"luni": 6, "venit": "500", "profit": "60", "sursa": "S1", "pdf": "s.pdf"},
           "2026-09-30": {"luni": 9, "venit": "800", "profit": "90", "sursa": "9 luni 2026", "pdf": "t.pdf"},
           "despre": "text"}

    def setUp(self):
        from mymoneylab import bugete
        self.m = bugete

    def b(self, **k):
        return self.m.Buget("X", 2026, D(k.pop("venit", 1100)), D(k.pop("profit", 100)), "doc, p. 3",
                            date(2026, 5, 1), **k)

    def test_grupul_pe_grup_cu_venitul_comparabil(self):
        r = self.m.realizare(self.b(baza="grupul", venit_ca_pe_fisa=True), self.CUM, "grupul")
        v, p = r.randuri
        self.assertEqual((r.luni, v.realizat, p.realizat, p.anul_trecut), (9, D(800), D(90), D(120)))
        self.assertEqual((round(v.grad, 2), round(p.grad, 2), round(p.variatia, 2)), (D("72.73"), D(90), D("-16.67")))
        self.assertIsNone(r.grup_companie)

    def test_compania_pe_grup_profitul_din_mf_si_diferenta_bazelor(self):
        r = self.m.realizare(self.b(baza="compania singură", venit_ca_pe_fisa=True), self.CUM, "grupul",
                             (An(2025, 110), An(2024, 1)))
        v, p = r.randuri
        self.assertIsNone(v.realizat)                    # alt rând de venituri, altă bază: fără grad
        self.assertEqual((p.anul_trecut, p.sursa_anul_trecut[1], p.grad), (D(110), "mf.pdf", D(90)))
        self.assertEqual(r.grup_companie, (D(120), D(110), "mf.pdf"))

    def test_anul_trecut_din_document_bate_celelalte(self):
        r = self.m.realizare(self.b(baza="grupul", profit_anul_trecut=D(99), venit_anul_trecut=D(950),
                                    sursa_anul_trecut="doc, p. 5"), self.CUM, "grupul")
        self.assertEqual([(x.anul_trecut, x.sursa_anul_trecut) for x in r.randuri],
                         [(D(950), ("doc, p. 5", "")), (D(99), ("doc, p. 5", ""))])

    def test_pierderea_bugetata_fara_grad_si_fara_raport_pe_an_fara_realizat(self):
        r = self.m.realizare(self.b(profit=-50), self.CUM, "grupul")
        self.assertIsNone(r.randuri[1].grad)
        r = self.m.realizare(self.m.Buget("X", 2027, None, D(10), "s", date(2027, 1, 1)), self.CUM, "grupul")
        self.assertEqual((r.luni, r.randuri[1].realizat, r.sursa_realizat), (None, None, ()))

    def test_bugetul_aproape_zero_fara_grad(self):
        # anul trecut 120 (grupul, 12 luni 2025, din CUM); bugetul 1 = 0,83% din 120, sub 1%: fără grad, deși realizatul există
        r = self.m.realizare(self.b(profit=1), self.CUM, "grupul")
        p = r.randuri[1]
        self.assertTrue(p.aproape_zero)
        self.assertIsNone(p.grad)
        self.assertIsNotNone(p.realizat)
        # bugetul 2 = 1,67% din 120: gradul se socotește
        self.assertFalse(self.m.realizare(self.b(profit=2), self.CUM, "grupul").randuri[1].aproape_zero)

    def test_sng_pe_datele_reale(self):
        # 9 luni 2026, grupul: 2.217.677 mii / bugetul rectificat 1.931.298 mii = 114,8%
        r = self.m.pe_fisa("SNG", (An(2025, 3138315979),), date(2026, 11, 23))
        self.assertEqual((r.luni, round(r.randuri[1].grad, 1)), (9, D("114.8")))
        self.assertEqual(self.m.pe_fisa("PE", (), date(2026, 11, 23)), self.m.FARA_BUGET["PE"])
        self.assertIsNone(self.m.pe_fisa("NIMENI", (), date(2026, 11, 23)))

    def test_pe_pagina(self):
        from types import SimpleNamespace as N
        from mymoneylab import pagina as pg
        self.assertEqual(pg.html_buget(N(buget=None)), "")
        self.assertIn("nu supune", pg.html_buget(N(buget=self.m.FARA_BUGET["PE"])))
        r = self.m.realizare(self.b(baza="compania singură", venit_anul_trecut=D(1000), sursa_anul_trecut="doc"),
                             self.CUM, "grupul", (An(2025, 110),))
        h = pg.html_buget(N(buget=r))
        for x in ("Bugetul pe 2026", "realizat 9 luni 2026", "90,0%", "Bazele diferă", "+9,1%",
                  "gradul nu se socotește", 'href="t.pdf"', 'href="mf.pdf"'):
            self.assertIn(x, h)


if __name__ == "__main__":
    unittest.main()
