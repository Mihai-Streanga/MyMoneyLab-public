"""Analiza tehnică scrisă de program (`analiza_tehnica.py`; planul tehnic, pasul 2, aprobat de autor, 19.11.2026).

Ține: forma documentelor (titlul, „Pe scurt”, cele 11 secțiuni și sursele, citite de `analize.parti`); frecvențele
spuse ca număr de cazuri (observația autorului, 17.11.2026); „de reactualizat” la prețuri și la BET; piața pe ETF-ul
pe BET când BET întârzie; sectorul din fișierul firmei. Nu acoperă: dacă propozițiile sună bine pe orice titlu (se
citesc pe fișa TGN, la pasul 7)."""
import re
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from mymoneylab import analiza_tehnica as at
from mymoneylab import analize, tehnic


class Mici(unittest.TestCase):
    def test_de(self):
        self.assertEqual([at.de(n) for n in (1, 19, 20, 101, 119, 120, 200, 0)],
                         ["", "", "de ", "", "", "de ", "de ", ""])

    def test_sedinte_la_singular(self):
        # 24.11.2026, TGN, a doua zi după raport: „în 1 ședințe”
        self.assertEqual([at.sedinte(n) for n in (1, 3, 20)], ["o ședință", "3 ședințe", "20 de ședințe"])

    def test_cazuri_ca_numar(self):
        self.assertEqual(at.cazuri(tehnic.Urmare(2224, 1256, 0.01)), "în 1.256 din 2.224 de cazuri (56 din 100)")
        self.assertEqual(at.cazuri(tehnic.Urmare(9, 7, 0.07)), "în 7 din 9 cazuri")       # sub 20, fără „din 100”
        self.assertEqual(at.cazuri(tehnic.Urmare(0, 0, None)), "fără orizont întreg")

    def test_fata_si_stare(self):
        self.assertEqual(at.fata(-0.025), "cu 2,5% sub")
        self.assertEqual(at.fata(0.121), "cu 12,1% peste")
        self.assertEqual(at.stare(tehnic.SUS), "în urcare")
        self.assertEqual(at.stare(tehnic.FARA), "fără direcție")

    def test_sectorul_din_fisierul_firmei(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "AAA.json").write_text('{"vecini": ["BBB", "CCC"]}', encoding="utf-8")
            self.assertEqual(at.sectorul("aaa", Path(d)), ("BBB", "CCC"))
            self.assertEqual(at.sectorul("ZZZ", Path(d)), ())
        self.assertEqual(at.sectorul("TGN"), ("SNG", "TEL"))


class PeTGN(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = tehnic.serie("TGN").pana(date(2026, 11, 19))
        cls.bet = tehnic.bet_la_zi()
        cls.d = at.Date(bet=cls.bet, etf=tehnic.serie(at.ETF_BET).pana(date(2026, 11, 19)),
                        rapoarte=tuple(tehnic.rapoarte_publicate("TGN")), sector=("SNG", "TEL"), pret_vanzare=92.46)
        cls.text = at.document(cls.s, cls.d)

    def test_forma(self):
        titlu, scurt, _, sectiuni = analize.parti(self.text)
        self.assertEqual(titlu, "TGN, analiza tehnică")
        self.assertTrue(scurt)
        self.assertEqual([t.split(".")[0] for t, _ in sectiuni], [str(i) for i in range(1, 12)] + ["Sursele"])
        self.assertIn("{{puterea}}", self.text)                     # locul tabelului puterii, în secțiunea 2

    def test_frecvente_ca_numar_de_cazuri(self):
        self.assertIsNone(re.search(r"\d+% (mai sus|după|din cazuri)", self.text))
        self.assertIn("în 1.256 din 2.224 de cazuri (56 din 100)", self.text)    # reperul, pe 19.11.2026

    def test_cifrele_din_modul(self):
        self.assertIn("crucea morții", self.text)
        self.assertIn("pe 14.10.2026", self.text)
        self.assertIn("publicat pe 13.08.2026", self.text)
        self.assertIn("PREȚ VÂNZARE de pe prima pagină e **92,46**: peste rezistența de 91,57, sub cea de 93,30.",
                      self.text)
        self.assertIn("SNG, TEL", self.text)
        self.assertNotIn("capitulare", self.text.split("---")[0])  # capitularea nu e un semn al zilei: nu în „Pe scurt”
        self.assertIn("n-a trecut proba", self.text)

    def test_piata_pe_etf_cand_bet_intarzie(self):
        self.assertIn("acum e cu 14 ședințe în urmă. Mai la zi e TVBETETF", self.text)   # BET la 30.10, titlul la 19.11
        # autorul, 22.11.2026: „a crescut BET azi cu 12%?”: procentul e distanța față de medie, iar ziua nu e „azi”
        self.assertIn("nu e o creștere dintr-o zi", self.text)
        self.assertNotIn("**Azi.** BET", self.text)
        scurt = {d: v for d, v in self.bet.items() if d <= date(2026, 11, 13)}
        s = self.s.pana(date(2026, 11, 13))
        bet_proaspat = {d: v for d, v in scurt.items()} | {d: 1.0 for d in s.zile[-3:]}   # BET cu 0 ședințe în urmă
        t = at.document(s, at.Date(bet=bet_proaspat, etf=self.d.etf))
        self.assertNotIn("Mai la zi e TVBETETF", t)

    def test_de_reactualizat(self):
        self.assertNotIn("De reactualizat", self.text)
        t = at.document(self.s, at.Date(bet=self.bet, zi_bursa=date(2026, 11, 20)))
        self.assertIn("**De reactualizat:** prețurile titlului, la 19.11.2026.", t)
        vechi = {d: v for d, v in self.bet.items() if d <= date(2026, 9, 30)}
        t = at.document(self.s, at.Date(bet=vechi))
        self.assertIn("BET, la 30.09.2026", t)
        self.assertIn("**De reactualizat**: BET e la 30.09.2026", t)


if __name__ == "__main__":
    unittest.main()
