"""Firma cu tot sectorul (etapa F, pasul 2, 23.11.2026): mediana, locul și subsectorul pe cifre făcute de mână, apoi pe
fișa TGN."""
import re
import unittest

from mymoneylab import sector as se


class Mediana(unittest.TestCase):
    def test_mediana_si_locul(self):
        vv = {"A": {"pe": 10.0, "roe": 5.0}, "B": {"pe": 20.0, "roe": 15.0}, "C": {"pe": 600.0, "roe": None},
              "D": {"pe": -4.0, "roe": 10.0}}
        self.assertEqual(se.mediana(vv, "pe"), (15.0, 4))           # (10 + 20) / 2; 600 nu trage
        self.assertEqual(se.mediana(vv, "roe"), (10.0, 3))          # fără cifră, nu intră
        self.assertEqual(se.locul("A", vv, "pe", True), (1, 4))     # cel mai mic P/E, primul
        self.assertEqual(se.locul("D", vv, "pe", True), (4, 4))     # pierderea, ultimul
        self.assertEqual(se.locul("B", vv, "roe", False), (1, 3))   # cel mai mare ROE, primul
        self.assertIsNone(se.locul("C", vv, "roe", False))

    def test_egalitate(self):
        vv = {"A": {"pbv": 1.0}, "B": {"pbv": 1.0}, "C": {"pbv": 2.0}}
        self.assertEqual([se.locul(s, vv, "pbv", True)[0] for s in "ABC"], [1, 1, 3])

    def test_subsectorul(self):
        self.assertEqual(se.subsector("TGN"), "rețele și transport")
        self.assertEqual(se.subsector("SNP"), "petrol și gaze")
        self.assertIsNone(se.subsector("BRD"))
        toate = [s for ss in se.SUBSECTOARE.values() for s in ss]
        self.assertEqual(len(toate), 13)
        self.assertEqual(len(set(toate)), 13)

    def test_comparatia_pe_subsector(self):
        vv = {"TGN": {"pe": 25.0}, "TEL": {"pe": 9.0}, "SNP": {"pe": 22.0}}
        r = {x[0]: x for x in se.comparatie("TGN", vv)}
        self.assertEqual(r["P/E"][2], 25.0)
        self.assertEqual(r["P/E"][3], (22.0, 3))
        self.assertEqual(r["P/E"][4], (3, 3))
        self.assertEqual(r["P/E"][5], (17.0, 2))                    # TGN și TEL, nu SNP


class PeFisa(unittest.TestCase):
    def test_tgn(self):
        from mymoneylab import pagina as pg
        h = pg.html_sector("TGN")
        m = re.search(r'<table class="scor-macro sector-firma">(.*?)</table>', h, re.S)
        self.assertIsNotNone(m)
        for k in ("P/E", "P/BV", "EV/EBITDA", "ROE", "marja netă", "6 luni", "rețele și transport, 5 firme"):
            self.assertIn(k, m.group(1))
        self.assertRegex(m.group(1), r"\d+ din 13")
        self.assertEqual(pg.html_sector("FP"), "")                   # fondurile stau numai pe BET-FI
        self.assertEqual(pg.html_sector("WINE"), "")                 # nici în BET-NG, nici în BET

    def test_numar(self):
        from mymoneylab import pagina as pg
        self.assertEqual(pg._numar_linie("−1,7"), -1.7)
        self.assertEqual(pg._numar_linie("1.234,5"), 1234.5)
        self.assertIsNone(pg._numar_linie("—"))


def _serie(zile, c, tr):
    from mymoneylab import tehnic
    return tehnic.Serie("X", zile, c, c, c, c, tr, [0] * len(zile))


class FataDeIndice(unittest.TestCase):
    """Pasul 3: cifre făcute de mână. Firma 100 → 110 (fără dividende +10%), cu dividende 100 → 115 (+15%); indicele
    1000 → 1200 (+20%); diferența 10 − 20 = −10 puncte. Fereastra se oprește la ultima zi a indicelui (30.10), nu a
    firmei (20.11): prețul firmei din noiembrie (200) nu intră."""
    def setUp(self):
        from datetime import date
        self.d = date
        self.s = _serie([date(2026, 4, 30), date(2026, 7, 1), date(2026, 10, 30), date(2026, 11, 20)],
                        [100.0, 105.0, 110.0, 200.0], [100.0, 108.0, 115.0, 210.0])
        self.zi = [date(2026, 4, 29), date(2026, 4, 30), date(2026, 10, 30)]
        self.vi = [900.0, 1000.0, 1200.0]

    def test_cifrele(self):
        r = se.fata_de_indice(self.s, self.zi, self.vi)
        self.assertEqual((r.de_la, r.pana), (self.d(2026, 4, 30), self.d(2026, 10, 30)))
        self.assertAlmostEqual(r.firma, 0.10)
        self.assertAlmostEqual(r.firma_tr, 0.15)
        self.assertAlmostEqual(r.ind, 0.20)
        self.assertAlmostEqual(r.diferenta, -10.0)
        self.assertEqual(r.indice, "BET-NG")

    def test_firma_fara_istoric_la_inceput(self):
        s = _serie([self.d(2026, 6, 1), self.d(2026, 10, 30)], [1.0, 2.0], [1.0, 2.0])
        self.assertIsNone(se.fata_de_indice(s, self.zi, self.vi))   # listată după 30.04: nu se inventează

    def test_pe_fisa(self):
        from mymoneylab import pagina as pg
        h = pg.html_fata_de_indice("TGN", self.s, (self.zi, self.vi))
        for k in ("de la 30.04.2026 la 30.10.2026", "TGN +10,0%", "BET-NG +20,0%", "diferența <b>−10,0 puncte",
                  "fără dividende", "ca la T4, TGN +15,0%", "se oprește la 30.10.2026"):
            self.assertIn(k, h)
        self.assertEqual(pg.html_fata_de_indice("FP", self.s, (self.zi, self.vi)), "")    # fondul, nu pe BET
        self.assertEqual(pg.html_fata_de_indice("WINE", self.s, (self.zi, self.vi)), "")  # nici BET-NG, nici BET


class PeBet(unittest.TestCase):
    """Pașii 2 și 3 pe BET (planul F pe BET, 4.12.2026): cifre făcute de mână."""
    def test_cu_vecinii(self):
        vv = {"A": {"pe": 10.0, "roe": 20.0}, "B": {"pe": 30.0, "roe": 10.0}, "C": {"pe": -5.0, "roe": None}}
        vec = {"V1": {"pe": 12.0}, "V2": {}}
        r = {x[0]: x for x in se.comparatie_cu_vecinii("A", vv, vec)}
        self.assertEqual(r["P/E"][2:], (10.0, (10.0, 3), (1, 3), (12.0, None)))   # mediana: −5, 10, 30; pierderea ultima
        self.assertEqual(se.locul("C", vv, "pe", True), (3, 3))
        self.assertEqual(r["ROE"][3:], ((15.0, 2), (1, 2), (None, None)))          # fără cifră la vecini: „·” pe pagină

    def test_bancile(self):
        vv = {"TLV": {"pe": 9.0, "pbv": 1.9, "roe": 20.0, "r6": 15.0, "ev_ebitda": None},
              "BRD": {"pe": 14.0, "pbv": 2.0, "roe": 14.0, "r6": -1.0}}
        r = se.una_langa_alta(["BRD", "TLV"], vv)
        self.assertEqual([x[0] for x in r], ["P/E", "P/BV", "ROE", "6 luni"])     # EV/EBITDA și marja nu se aplică
        self.assertEqual(r[0][2], (14.0, 9.0))

    def test_fata_de_bet_tr(self):
        """Firma 100 → 110 fără dividende (+10%), 100 → 115 cu ele (+15%); BET 1000 → 1200 (+20%), BET-TR 2000 → 2300
        (+15%): diferența cu dividende 15 − 15 = 0 puncte, fără ele 10 − 20 = −10. Fereastra se oprește la 30.10."""
        from datetime import date
        from mymoneylab import pagina as pg
        s = _serie([date(2026, 4, 30), date(2026, 10, 30), date(2026, 11, 20)], [100.0, 110.0, 200.0],
                   [100.0, 115.0, 210.0])
        zi = [date(2026, 4, 30), date(2026, 10, 30)]
        r = se.fata_de_indice(s, zi, [1000.0, 1200.0], indice="BET", tr=(zi, [2000.0, 2300.0]))
        self.assertAlmostEqual(r.ind_tr, 0.15)
        self.assertAlmostEqual(r.diferenta_tr, 0.0)
        self.assertAlmostEqual(r.diferenta, -10.0)
        self.assertIsNone(se.fata_de_indice(s, zi, [1000.0, 1200.0]).diferenta_tr)   # BET-NG: fără variantă TR
        h = pg.html_fata_de_indice("BRD", s, (zi, [1000.0, 1200.0]), (zi, [2000.0, 2300.0]))
        for k in ("de la 30.04.2026 la 30.10.2026", "cu dividendele reinvestite la amândouă", "BRD +15,0%",
                  "BET-TR +15,0%", "diferența <b>+0,0 puncte", "BRD +10,0%, BET +20,0% (diferența −10,0 puncte)",
                  "se oprește la 30.10.2026"):
            self.assertIn(k, h)

    def test_pe_fisa(self):
        from mymoneylab import pagina as pg
        h = pg.html_sector("TLV")
        self.assertIn("<th>TLV</th><th>BRD</th>", h)
        self.assertNotIn("EV/EBITDA</b>", h)
        self.assertIn("n-are vecini pe fișă", pg.html_sector("M"))
        h = pg.html_sector("EAI")
        for k in ("mediana BET", "locul în BET", "SMTL", "ELMA", "„·” = cifra lipsește", "validați de autor"):
            self.assertIn(k, h)
        self.assertRegex(h, r"\d+ din 19")
        self.assertIn("lângă tot sectorul (BET-NG)", pg.html_sector("SNG"))     # energia păstrează tabelul BET-NG


class PeBetXt(unittest.TestCase):
    """Planul clasamentului pe BET-XT, pasul 2 (autorul, 5.12.2026, „da”): pe BVB, SFG, AROBS și IMP (în BET-XT, nu și
    în BET), tabelul cu mediana BET-XT și vecinii, și firma cu dividende față de BET-XT-TR; cifre făcute de mână."""

    def test_fata_de_bet_xt_tr(self):
        # ca la BRD pe BET: firma +10% fără dividende, +15% cu ele; BET-XT +20%, BET-XT-TR 2000 → 2300, +15%
        from datetime import date
        from mymoneylab import pagina as pg
        s = _serie([date(2026, 4, 30), date(2026, 10, 30)], [100.0, 110.0], [100.0, 115.0])
        zi = [date(2026, 4, 30), date(2026, 10, 30)]
        h = pg.html_fata_de_indice("IMP", s, (zi, [1000.0, 1200.0]), (zi, [2000.0, 2300.0]))
        for k in ("IMP +15,0%", "BET-XT-TR +15,0%", "diferența <b>+0,0 puncte", "BET-XT-TR e BET-XT cu dividendele",
                  "IMP +10,0%, BET-XT +20,0% (diferența −10,0 puncte)"):
            self.assertIn(k, h)
        self.assertNotIn("BET-TR", h.replace("BET-XT-TR", ""))

    def test_pe_fisa(self):
        from mymoneylab import pagina as pg
        h = pg.html_sector("IMP")
        for k in ("IMP lângă BET-XT", "mediana BET-XT", "locul în BET-XT", "ONE", "„·” = cifra lipsește"):
            self.assertIn(k, h)
        self.assertRegex(h, r"\d+ din 24")                                   # BET-XT fără cele cinci fonduri
        self.assertIn("n-are vecini pe fișă: rămâne numai lângă mediana BET-XT", pg.html_sector("BVB"))
        self.assertIn("EAI lângă BET și", pg.html_sector("EAI"))               # firmele din BET rămân pe BET


class SerieScurta(unittest.TestCase):
    """Cauza EAI fără „6 luni”: linia cerea 220 de ședințe pentru tot ce vine din prețuri. Pe o serie de 150 de ședințe
    (5.01–31.07.2026, prețul 100, 101, …, 249): „6 luni” = 249 / 119 − 1 (119 = prețul din 30.01, ultima ședință
    dinainte de 31.01); 12 luni și media pe 200, fără cifră."""
    def test_sase_luni(self):
        from datetime import date, timedelta
        from unittest import mock
        from mymoneylab import pagina as pg, tehnic
        zz = [date(2026, 1, 5) + timedelta(days=i) for i in range(300)]
        zile = [d for d in zz if d.weekday() < 5][:150]
        c = [100.0 + i for i in range(150)]
        s = tehnic.Serie("ZZZ", zile, c, c, c, c, c, [20000.0] * 150)
        with mock.patch.object(tehnic, "serie", return_value=s):
            r = pg.cifre_firmei("ZZZ")
        self.assertEqual(zile[-1], date(2026, 7, 31))
        self.assertAlmostEqual(r["r6"], 249 / 119 - 1)
        self.assertEqual(r["pret"], 249.0)
        self.assertEqual(r["val_zi"], 20000.0)
        self.assertNotIn("r12", r)
        self.assertNotIn("m200", r)


if __name__ == "__main__":
    unittest.main()
