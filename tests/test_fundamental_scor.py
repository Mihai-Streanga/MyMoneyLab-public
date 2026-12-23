"""Scorul fundamental (`fundamental_scor`; propunerea validată de autor, 16.11.2026,
un document de lucru privat). Ține: treptele și pragurile pe cazurile lor (marginile incluse),
32 de rânduri în 7 secțiuni, cu ponderile propuse (maximum 49), fiecare punct în ±ponderea lui; ediția TGN din
16.11.2026, refăcută de mână rând cu rând (−11 din 49, „slabă sau scumpă”); tabelul pe pagina companiei. Nu acoperă:
dacă regulile sunt bune — exercițiu, netestat pe trecut — și dacă cifrele transcrise din situațiile financiare sunt
încă cele mai noi."""
import unittest

from mymoneylab import fundamental_scor as fs


class Regulile(unittest.TestCase):
    def test_treptele_de_crestere(self):
        self.assertEqual([fs.crestere(x, 3) for x in (25, 20, 12, 5, 4.9, 0, -5, -11.7, -20, -40)],
                         [3, 3, 2, 1, 0, 0, -1, -2, -3, -3])
        self.assertEqual([fs.crestere(x, 2) for x in (25, 9.8, 10, -10, -20)], [2, 0, 1, -1, -2])
        self.assertEqual([fs.crestere(x, 1) for x in (200, 9, -10)], [1, 0, -1])

    def test_mare_si_mic_e_bine(self):
        # E/P / titluri: ≥ 1,25: +3; ≥ 1: +2; ≥ 0,85: +1; sub 0,65: −1; sub 0,5: −2; sub 0,35: −3
        r = lambda x: fs.mare_e_bine(x, plus=(0.85, 1, 1.25), minus=(0.65, 0.5, 0.35))
        self.assertEqual([r(x) for x in (1.3, 1.0, 0.9, 0.7, 0.6, 0.49, 0.3)], [3, 2, 1, 0, -1, -2, -3])
        # P/E față de mediană: ≤ 0,6: +2; ≤ 0,8: +1; ≥ 1,5: −1; ≥ 2: −2
        r = lambda x: fs.mic_e_bine(x, plus=(0.6, 0.8), minus=(1.5 - 1e-9, 2 - 1e-9))
        self.assertEqual([r(x) for x in (0.5, 0.8, 1.0, 1.5, 2.0, 2.17)], [2, 1, 0, -1, -2, -2])

    def test_da_nu_si_verdictul(self):
        self.assertEqual((fs.da_nu(True, 2), fs.da_nu(False, 2), fs.da_nu(None, 2)), (2, -2, 0))
        self.assertEqual(fs.verdict(10, 49), fs.SOLIDA)          # o cincime din 49, rotunjit: 10
        self.assertEqual(fs.verdict(9, 49), fs.MIJLOC)
        self.assertEqual(fs.verdict(-10, 49), fs.SLABA)
        self.assertEqual(fs.mediana((3, 1, 2)), 2)
        self.assertEqual(fs.mediana((5.8, 7.8, 7.5, 12.2, 19.0, 14.9, 8.9, 21.1, 11.3, 15.8)), 11.75)


class TGN(unittest.TestCase):
    def setUp(self):
        self.rr = fs.randuri("TGN", fs.EDITII["TGN"])     # intrările ediției din 16.11.2026, cifrele firmei de azi

    def test_forma(self):
        self.assertEqual([r.nr for r in self.rr], list(range(1, 33)))
        self.assertEqual(fs.maxim(self.rr), 49)
        self.assertEqual([r.pondere for r in self.rr if r.pondere == 3].__len__(), 3)     # rândurile 1, 9, 13
        for r in self.rr:
            self.assertIn(r.pondere, (1, 2, 3), r.nr)
            self.assertLessEqual(abs(r.punct), r.pondere, r.nr)
            self.assertTrue(r.ce and r.regula and r.cifra and r.sursa, r.nr)
        self.assertEqual([l for l, _, _ in fs.SECTIUNI], sorted({r.sectiune for r in self.rr}))
        with self.assertRaises(KeyError):
            fs.randuri("XYZ")

    def test_editia_16_11_2026(self):
        # intrările din preț ale ediției; cifrele din raport, la zi: de la trimestrul III 2026 (23.11.2026), rândurile
        # 1 (−2 → −3), 11, 16, 18 și 28 (+2 → 0); scorul ediției, cu raportul pe semestrul I, era −11.
        # 1: 431,5 / 921,4 − 1 = −53,2% → −3; 2: venituri −0,3% sub inflația 6,8% → −1; 3: 31,5% fără bani → −2;
        # 4: +1; 5: Piotroski 7 → +1; 6: 0; 7: retratare → −1; 8: buget +9,8% → 0; 9: 727,7 / 788,2 − 1 = −7,7%
        # → −1; 10: 0; 11: +14,9 − 6,8 = +8,1 puncte → +2; 12: −1; 13: 3,92 / 7,95 = 0,49 → −2; 14: 2,19 × → −2;
        # 15: 3,57 × → −1; 16: 16,38 → −1; 17: +26,7% → −1; 18: 3,07 → 0; 19–22: 0; 23: +2; 24: 0; 25: 0,31 → −1;
        # 26: −2; 27: +200% → +1; 28: 9,04 − 7,95 = +1,09 → 0; 29: 18,1% față de 29,8% → −1; 30: −1; 31, 32: 0.
        asteptat = [-3, -1, -2, 1, 1, 0, -1, 0, -1, 0, 2, -1, -2, -2, -1, -1, -1, 0, 0, 0, 0, 0, 2, 0, -1, -2, 1, 0,
                    -1, -1, 0, 0]
        self.assertEqual([r.punct for r in self.rr], asteptat)
        self.assertEqual(fs.scor(self.rr), -14)
        self.assertEqual(fs.verdict(-14, 49), fs.SLABA)
        self.assertEqual([(l, p, m) for l, _, _, p, m in fs.pe_sectiuni(self.rr)],
                         [("A", -5, 11), ("B", 0, 10), ("C", -7, 8), ("D", 2, 9), ("E", -2, 5), ("F", -1, 3),
                          ("G", -1, 3)])

    def test_cifrele_la_vedere(self):
        c = {r.nr: r.cifra for r in self.rr}
        self.assertIn("857,8 + 240,4 − 666,7", c[1])                # trimestrul III 2026; era 639,2 față de 724,3
        self.assertIn("921,4", c[1])
        self.assertIn("−53,2%", c[1])
        self.assertIn("−0,3%", c[2])
        self.assertIn("2.644,9", c[11])                              # ANRE pe 2026–2027, din raportul pe trimestrul III
        self.assertIn("0,49", c[13])
        self.assertIn("2,19", c[14])                               # pe grup (pasul 3, 19.11.2026); era 2,17
        self.assertIn("mediana 2016–2025, grupul", c[14])
        # compania singură, 2023–2025; 2023 retratat (audit; era +123,1); după filiale și asociați (secțiunea H):
        # −1.410,2 → −1.401,2, cu capitalul întors de Eurotransgaz în 2023 și Petrostar în 2025
        self.assertIn("2023: 238,2 + 13,5 = +251,7", c[26])
        self.assertIn("2025: −466,1 − 4,5 = −470,6", c[26])
        self.assertIn("pe 2023–2025, −1.401,2 mil.", c[26])
        self.assertIn("9,04%", c[28])                              # 431,5 / 4.774,8, la 30.09.2026; era 13,27%
        self.assertIn("16.389,2 capitalizarea", c[16])
        self.assertTrue(c[16].endswith("= 16,38"))                # (16.389,2 + 3.806,1 + 105,5) / 1.239,4, la 30.09.2026

    def test_baza_pe_fiecare_rand(self):
        # decizia autorului, 19.11.2026: grupul pe toate rândurile; compania singură la cât dividend se poate plăti
        b = {r.nr: r.baza for r in self.rr}
        self.assertTrue(all(b.values()), [n for n, x in b.items() if not x])
        for n in (2, 16, 18, 19, 21, 22, 29):                       # „din date, neaduse”: la TGN, din consolidate
            self.assertEqual(b[n], fs.GRUPUL, n)
        for n in (26, 30):
            self.assertEqual(b[n], fs.COMPANIA, n)
        # 14, 15, 26, 30, refăcute pe baza hotărâtă în pasul 3 (19.11.2026): niciun rând „de refăcut”
        self.assertEqual([r.nr for r in self.rr if r.de_refacut], [])


class SNN(unittest.TestCase):
    """Auditul pe SNN (21.11.2026, un document de lucru privat, secțiunea E): cifrele transcrise, refăcute
    din rapoartele firmei; patru rânduri reparate. Intrările, cele din ziua auditului (20.11.2026)."""
    def setUp(self):
        i = fs.Intrari("2026-11-21", 17797.0 / 1813.0, 17797.0 / 15781.5, "audit", 6.63, "bvb.ro", 6.60, "R2811A",
                       6.8, 2025, 17797.0 / 1813.0, (("H2O", 19.40), ("EL", 16.01)), "audit", 17796.99, "bvb.ro")
        self.rr = fs.randuri("SNN", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_dupa_audit(self):
        # +6 → +7 (rândul 30, −1 → 0) → +6 (rândul 25 net) → +5 (rândul 30, după filiale și asociați, secțiunea H)
        # → +9 (rândurile 8 și 9, +2 și +2: bugetul inițial, datoria 33)
        self.assertEqual(fs.scor(self.rr), 9)
        self.assertEqual([r.nr for r in self.rr if r.de_refacut], [])

    def test_randul_30_pe_compania_singura(self):
        r = self.r[30]
        self.assertEqual(r.baza, fs.COMPANIA)
        # numerarul liber al companiei (p. 851), minus împrumuturile date EnergoNuclear, FPCU și RoPower (asociat):
        # pozitiv în 2024, negativ în 2025 → −1 (autorul, 21.11.2026: „și asociații”)
        self.assertEqual(r.punct, -1)
        self.assertIn("2024: 1.602,2 − 648,5 = +953,7", r.cifra)
        self.assertIn("2025: 556,3 − 1.008,1 = −451,8", r.cifra)
        self.assertIn("2.812,9 − 8,6 − 2.248,0", r.sursa)
        self.assertIn("RoPower", r.sursa)

    def test_randurile_7_23_24(self):
        self.assertIn("p. 1031", self.r[7].sursa)                   # opinia pe situațiile consolidate (baza: grupul)
        self.assertEqual(self.r[7].punct, -1)
        self.assertIn("17.12.2025", self.r[23].cifra)               # data Fitch; 18.12, anunțul SNN
        self.assertEqual(self.r[23].zi, "17.12.2025")
        self.assertIn("în dolari, U.S. Exim", self.r[24].cifra)     # nu „toate în euro”
        self.assertIn("după data bilanțului", self.r[24].cifra)     # cei 540 mil. euro, trași pe 26.10.2026
        self.assertEqual(self.r[24].punct, -1)

    def test_randul_25_pe_dividendul_net(self):
        # constatarea 11 (autorul, 21.11.2026, „da”): Fidelis-ul nu se impozitează, dividendul da (16% în 2026):
        # 6,63% × 0,84 = 5,57%; / 6,60% = 0,84 → 0 puncte (pe brut, 1,005 → +1)
        r = self.r[25]
        self.assertIn("6,63% brut × 0,84 (impozitul pe dividende, 16%) = 5,57% / 6,60% = 0,84", r.cifra)
        self.assertEqual(r.punct, 0)
        self.assertEqual((fs.cota_impozit("2026-11-21"), fs.cota_impozit("2025-06-30")), (0.16, 0.10))
        self.assertEqual(fs.cota_impozit("2031-01-02"), 0.16)          # după ultimul an scris, cea mai nouă

    def test_randul_16_numerarul_net_cu_minus(self):
        # constatarea 3: „+ −361,3 datoriile nete” se citea greu; sub zero, „− 361,3 numerarul net”
        self.assertIn("capitalizarea − 361,3 numerarul net +", self.r[16].cifra)
        self.assertNotIn("+ −", self.r[16].cifra)
        self.assertEqual(fs._datorii_nete(1234.5), "+ 1.234,5 datoriile nete")
        self.assertEqual(fs._datorii_nete(0.0), "+ 0,0 datoriile nete")

    def test_randul_27_doua_zecimale_la_prag(self):
        # constatarea 2: +9,97% (0 puncte) afișat „+10%” părea pragul atins; și „1180” fără punctul miilor. Din
        # 21.11.2026, socotite din date (observația 4): 1.179,6 față de 1.073,1, +9,93%
        self.assertIn("1.179,6 față de 1.073,1 mil.", self.r[27].cifra)
        self.assertIn("+9,93%", self.r[27].cifra)
        self.assertEqual(self.r[27].punct, 0)
        self.assertEqual(self.r[27].sursa, fs.SURSA_27)


class RRC(unittest.TestCase):
    """Fișa RRC (21.11.2026, un document de lucru privat): grupul în USD, trecut în lei la 4,6010 pe toate
    perioadele; compania singură la 14–15, 26, 30. Intrările, cele din ziua fișei (prețul 0,63 pe 20.11.2026)."""
    def setUp(self):
        pe, pbv = 16732.3 / 497.213171, 16732.3 / 754.343305
        i = fs.Intrari("2026-11-21", pe, pbv, "fișa", 0.0, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("SNP", 29.41),), "fișa", 16732.3, "bvb.ro")
        self.i, self.rr = i, fs.randuri("RRC", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        # cifrele din raport, la zi: de la trimestrul III 2026 (27.11.2026), rândul 16 (−1 → 0); era −6
        self.assertEqual(fs.scor(self.rr), -5)
        self.assertEqual([r.nr for r in self.rr if r.necitit], [4, 5, 6, 9, 10, 12, 24, 27])
        self.assertIn("bugetele companiei sunt pierderi", self.r[9].cifra)

    def test_randul_1_perioadele_cu_pierdere_fara_semn_dublu(self):
        # „75,3 + 168,1 − −253,9” se citea greu; semnul termenului intră în operator
        r1 = self.r[1]
        # pe trimestrul III 2026 (27.11.2026); la 30.06.2026 erau 497,2 (75,3 + 168,1 + 253,9) și −224,7
        self.assertIn("1.071,0 mil. pe 12 luni la 30.09.2026 (75,3 + 834,1 + 161,6)", r1.cifra)
        self.assertIn("−166,8 la 30.09.2025 (−317,4 − 161,6 + 312,2)", r1.cifra)
        self.assertNotIn("− −", r1.cifra)
        self.assertNotIn("+ −", r1.cifra)
        self.assertEqual(r1.punct, 3)

    def test_cifrele_din_raport(self):
        # P/E 33,65 și P/BV 22,18 (intrările fișei); EV/EBITDA 9,99, datoriile nete / EBITDA 1,58, ROE 79,5% (umflat
        # de averea mică), la 30.09.2026 (erau 13,85, 2,09 și 65,9% la 30.06.2026)
        n = fs.numere("RRC", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 1)), (33.65, 22.18, 9.99, 1.58, 79.5))
        self.assertIn("5,8% la 30.09.2026 (1.443,6 / 24.965,4), față de 2,0%", self.r[29].cifra)   # era 4,0%
        self.assertEqual((self.r[8].punct, self.r[28].punct, self.r[29].punct), (-2, 2, 1))

    def test_compania_singura_si_dividendul(self):
        # mediana P/E numai pe cei 4 ani cu profit; numerarul liber negativ, fără dividend: 0 la 26, 0 la 30
        self.assertIn("4 ani cu profit din 10", self.r[14].cifra)
        self.assertEqual(self.r[14].punct, -2)
        self.assertIn("2023–2025, −536,5 mil.; dividende 0,0 mil. plătite", self.r[26].cifra)
        self.assertEqual((self.r[26].punct, self.r[30].punct, self.r[31].punct, self.r[11].punct), (0, 0, -1, 0))
        self.assertEqual(self.r[26].baza, fs.COMPANIA)


class H2O(unittest.TestCase):
    """Fișa H2O (21.11.2026, un document de lucru privat): grupul, IFRS-UE, ca rapoartele trimestriale;
    istoricul pe 3 ani (de la listare, 12.07.2023). Intrările, cele din ziua fișei (capitalizarea 84.472,9)."""
    def setUp(self):
        pe, pbv = 84472.922083 / 4163.410, 84472.922083 / 20982.197
        i = fs.Intrari("2026-11-21", pe, pbv, "fișa", 5.10, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("SNN", 9.82), ("EL", 16.01)), "fișa", 84472.922083, "bvb.ro")
        self.i, self.rr = i, fs.randuri("H2O", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        # (9, 36) → (8, 41): rândurile 8 și 9, 0 și −1 (bugetul inițial, datoria 33)
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (8, 41))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [4, 5, 6, 10, 12, 27])
        self.assertIn("2021 hotărăște între 0 și −1", self.r[4].cifra)

    def test_cifrele_din_raport(self):
        # P/E 20,29, P/BV 4,03, EV/EBITDA 14,73, numerar net (−0,64 × EBITDA), ROE 19,8%
        n = fs.numere("H2O", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 1)), (20.29, 4.03, 14.73, -0.64, 19.8))
        self.assertIn("4.163,4 mil. pe 12 luni la 30.09.2026 (3.369,7 + 3.107,7 − 2.314,0)", self.r[1].cifra)
        self.assertEqual((self.r[1].punct, self.r[2].punct, self.r[28].punct, self.r[29].punct), (3, 1, 2, 1))

    def test_pretul_si_istoricul_pe_3_ani(self):
        self.assertIn("mediana 2023–2025", self.r[14].cifra)
        self.assertEqual((self.r[13].punct, self.r[14].punct, self.r[15].punct, self.r[16].punct, self.r[17].punct),
                         (0, -1, -1, -1, -1))

    def test_dividendul_si_compania_singura(self):
        # dividendele pe 3 ani (14.673,0) întrec numerarul liber după filiale (14.609,0): nici +2, nici −2
        self.assertIn("2023–2025, 14.609,0 mil.; dividende 14.673,0 mil. plătite", self.r[26].cifra)
        self.assertIn("2024: 6.053,7 − 244,7 = +5.809,1", self.r[26].cifra)
        self.assertIn("2022, dinaintea listării", self.r[27].cifra)   # rândul 27 numai din date: 3 ani, nu 4
        self.assertEqual((self.r[24].punct, self.r[25].punct, self.r[26].punct, self.r[30].punct, self.r[31].punct,
                          self.r[11].punct), (-1, 0, 0, 0, -1, 0))
        self.assertEqual(self.r[26].baza, fs.COMPANIA)


class EL(unittest.TestCase):
    """Fișa EL (21.11.2026, un document de lucru privat): un holding, deci grupul peste tot, și la istoric
    (2017–2025) și la numerarul liber (rândurile 26 și 30). Intrările, cele din ziua fișei (capitalizarea 17.317,2)."""
    def setUp(self):
        pe, pbv = 17317.203204 / 1180.380, 17317.203204 / 7638.456
        i = fs.Intrari("2026-11-21", pe, pbv, "fișa", 0.58, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("TEL", 9.063842), ("TGN", 25.197388)), "fișa", 17317.203204, "bvb.ro")
        self.i, self.rr = i, fs.randuri("EL", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (2, 37))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [4, 5, 6, 8, 9, 10, 12])

    def test_cifrele_din_raport(self):
        # P/E 14,67, P/BV 2,27, EV/EBITDA 8,74, datoriile nete 1,34 × EBITDA, ROE 15,5%
        n = fs.numere("EL", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 1)), (14.67, 2.27, 8.74, 1.34, 15.5))
        self.assertIn("1.180,4 mil. pe 12 luni la 30.09.2026 (1.218,9 + 801,3 − 839,8)", self.r[1].cifra)
        self.assertEqual((self.r[1].punct, self.r[2].punct, self.r[3].punct, self.r[7].punct, self.r[11].punct,
                          self.r[28].punct, self.r[29].punct), (2, 1, 2, -1, -2, 2, 0))

    def test_pretul_si_istoricul_grupului(self):
        self.assertIn("mediana 2017–2025, 7 ani cu profit din 9", self.r[14].cifra)
        self.assertEqual((self.r[13].punct, self.r[14].punct, self.r[15].punct, self.r[16].punct, self.r[17].punct),
                         (2, 0, -1, 0, 0))

    def test_dividendul_si_numerarul_grupului(self):
        # numerarul liber al grupului pe 3 ani, negativ, cu dividende plătite: −2
        self.assertIn("numerarul liber al grupului, după filiale și asociați", self.r[26].cifra)
        self.assertIn("pe 2023–2025, −548,4 mil.; dividende 140,0 mil. plătite", self.r[26].cifra)
        self.assertEqual((self.r[24].punct, self.r[25].punct, self.r[26].punct, self.r[27].punct, self.r[30].punct,
                          self.r[31].punct), (-1, -2, -2, 1, -1, -1))

    def test_macro_pe_firma(self):
        # distribuția, reglementată ca TEL: numai petrolul nu o atinge
        from mymoneylab import macro_titlu as mt
        self.assertEqual([f.ce for f, _ in mt.diferite("EL")], ["petrolul Brent"])


class SNP(unittest.TestCase):
    """Fișa SNP (22.11.2026, un document de lucru privat): perioadele pe grup, istoricul și numerarul liber
    pe compania singură (nu e holding). Intrările, cele din ziua fișei (capitalizarea 81.503,7)."""
    def setUp(self):
        pe, pbv = 81503.660512 / 3682.150, 81503.660512 / 38667.300
        i = fs.Intrari("2026-11-21", pe, pbv, "fișa", 4.42, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("SNG", 21.469712557741946), ("RRC", 33.6521648719559)), "fișa", 81503.660512, "bvb.ro")
        self.i, self.rr = i, fs.randuri("SNP", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (4, 39))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 8, 9, 10])
        self.assertIn("nu se aplică", self.r[11].cifra)

    def test_cifrele_din_raport(self):
        # P/E 22,13, P/BV 2,11, EV/EBITDA 8,83, numerar net (−0,31 × EBITDA), ROE 9,5%
        n = fs.numere("SNP", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 1)), (22.13, 2.11, 8.83, -0.31, 9.5))
        self.assertIn("3.682,2 mil. pe 12 luni la 30.09.2026 (3.058,0 + 4.057,2 − 3.433,1)", self.r[1].cifra)
        self.assertEqual((self.r[1].punct, self.r[2].punct, self.r[3].punct, self.r[4].punct, self.r[7].punct,
                          self.r[28].punct, self.r[29].punct), (0, 1, 2, 1, 0, 1, 0))

    def test_pretul_si_istoricul_companiei(self):
        # mediana P/BV 9,79 (9,87 înainte de datoria 35: capitalizarea pe ani, cu acțiunile de atunci)
        self.assertIn("22,13 / 9,79 (mediana 2016–2025, compania singură", self.r[14].cifra)
        self.assertEqual((self.r[13].punct, self.r[14].punct, self.r[15].punct, self.r[16].punct, self.r[17].punct),
                         (0, -2, -1, 0, 1))

    def test_datoriile(self):
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [2, 1, 0, 0, 1, 0, 0])

    def test_dividendul_si_numerarul_companiei(self):
        # numerarul liber pe 3 ani, pozitiv, dar sub dividende: 0; 2024 negativ după filiale, cu dividend: −1
        self.assertIn("numerarul liber al companiei, după filiale și asociați", self.r[26].cifra)
        self.assertIn("2023: 6.067,9 + 25,7 = +6.093,6", self.r[26].cifra)
        self.assertIn("pe 2023–2025, 7.005,7 mil.; dividende 13.436,9 mil. plătite", self.r[26].cifra)
        self.assertEqual((self.r[25].punct, self.r[26].punct, self.r[27].punct, self.r[30].punct, self.r[31].punct),
                         (0, 0, -1, -1, -1))

    def test_macro_pe_firma(self):
        # le produce și le vinde: petrolul, gazele și leul o ating invers decât pe toată piața
        from mymoneylab import macro_titlu as mt
        self.assertEqual([f.ce for f, _ in mt.diferite("SNP")],
                         ["leul față de euro (cursul BNR)", "petrolul Brent", "gazele în Europa (TTF)"])


class PE(unittest.TestCase):
    """Fișa PE (22.11.2026, un document de lucru privat): un holding din Cipru, deci grupul peste tot, ca la
    EL; raportează în euro, trecut în lei la 5,2438 (BNR, 30.06.2026). Intrările, cele din ziua fișei (capitalizarea
    6.775,1)."""
    def setUp(self):
        pe, pbv = 6775.06775 / 310.84722, 6775.06775 / 2936.528
        i = fs.Intrari("2026-11-22", pe, pbv, "fișa", 1.10, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("EL", 14.670871417679052), ("H2O", 20.289359463276497)), "fișa", 6775.06775, "bvb.ro")
        self.i, self.rr = i, fs.randuri("PE", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        # cifrele din raport, la zi: de la trimestrul III 2026 (24.11.2026), rândurile 1 (−1 → −3), 2 (+1 → −1),
        # 16 (0 → −1), 18, 28 (+1 → −2) și 29 (0 → −1); cu raportul pe semestrul I, scorul era −3
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (-12, 34))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [4, 5, 6, 8, 9, 10, 11, 12, 27])

    def test_cifrele_din_raport(self):
        # P/E 21,80 și P/BV 2,31 (intrările fișei); EV/EBITDA 18,38, datoriile nete 3,46 × EBITDA, ROE 3,2%, la
        # 30.09.2026 (erau 11,87, 1,87 și 10,6% la 30.06.2026)
        n = fs.numere("PE", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 1)), (21.80, 2.31, 18.38, 3.46, 3.2))
        self.assertIn("90,7 mil. pe 12 luni la 30.09.2026 (513,9 + 57,7 − 480,9)", self.r[1].cifra)   # era 310,8
        self.assertIn("−80,9%", self.r[1].cifra)
        self.assertEqual((self.r[1].punct, self.r[2].punct, self.r[3].punct, self.r[7].punct, self.r[28].punct,
                          self.r[29].punct), (-3, -1, 2, 0, -2, -1))

    def test_pretul_si_istoricul_grupului(self):
        # numai 2024–2025: PE e la bursă din 28.05.2024
        self.assertIn("21,80 / 14,60 (mediana 2024–2025, grupul", self.r[14].cifra)
        self.assertEqual((self.r[13].punct, self.r[14].punct, self.r[15].punct, self.r[16].punct, self.r[17].punct),
                         (0, 0, -1, -1, -1))   # 16: 18,38 (era 11,87, 0)

    def test_datoriile(self):
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [0, 1, 0, 1, 1, 0, -1])

    def test_dividendul_si_numerarul_grupului(self):
        # numerarul liber pe 3 ani, negativ după cumpărări, cu dividende plătite: −2; rândul 30, −1
        self.assertIn("numerarul liber al grupului, după filiale și asociați", self.r[26].cifra)
        self.assertIn("pe 2023–2025, −832,5 mil.; dividende 249,5 mil. plătite", self.r[26].cifra)
        self.assertEqual((self.r[25].punct, self.r[26].punct, self.r[30].punct, self.r[31].punct), (-2, -2, -1, -1))

    def test_macro_pe_firma(self):
        # cumpără mai multă energie decât produce: numai petrolul nu o atinge
        from mymoneylab import macro_titlu as mt
        self.assertEqual([f.ce for f, _ in mt.diferite("PE")], ["petrolul Brent"])
        self.assertEqual(mt.maxim("PE"), 21)


class GREEN(unittest.TestCase):
    """Fișa GREEN (22.11.2026, un document de lucru privat): Green Tech International (geotermal), nu
    „Green Group”; grupul peste tot, ca la EL și PE; fluxurile de numerar din rapoarte nu se adună (rândurile 3, 4, 26
    necitite); un singur an la bursă (14, 15 necitite). Intrările, cele din ziua fișei (capitalizarea 1.039,0)."""
    def setUp(self):
        cap = 1038.974664
        i = fs.Intrari("2026-11-22", cap / 1.646, cap / 670.528, "fișa", 0.0, "bvb.ro: niciun dividend plătit", 6.60,
                       "R2811A", 6.8, 2025, cap / 1.646, (("H2O", 20.289359463276497), ("PE", 21.79549088455737)),
                       "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("GREEN", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (-14, 34))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [3, 4, 5, 6, 10, 12, 14, 15, 26, 27])
        self.assertIn("nu se adună", self.r[3].cifra)
        self.assertIn("un singur an la bursă", self.r[14].cifra)

    def test_cifrele_din_raport(self):
        # P/E 631, P/BV 1,55, EV/EBITDA 254,8, datoriile nete 3,88 × EBITDA, ROE 0,25%
        n = fs.numere("GREEN", self.i)
        self.assertEqual((round(n["pe"]), round(n["pbv"], 2), round(n["ev_ebitda"], 1), n["datorii_ebitda"],
                          round(n["roe"], 2)), (631, 1.55, 254.8, 3.88, 0.25))
        self.assertIn("1,6 mil. pe 12 luni la 30.06.2026 (0,7 + 1,5 − 0,6)", self.r[1].cifra)
        self.assertEqual((self.r[1].punct, self.r[2].punct, self.r[7].punct, self.r[28].punct, self.r[29].punct),
                         (1, 1, -1, -2, 0))

    def test_bugetul_ratat(self):
        # 0,53 realizat din 4,48 bugetat pe 2025; pe 2026, 1,79: −2 și −3
        self.assertEqual((self.r[8].punct, self.r[9].punct), (-2, -3))
        self.assertIn("1,8 × 0,12 = 0,2 mil.", self.r[9].cifra)
        self.assertIn("nu se aplică", self.r[11].cifra)

    def test_pretul_si_datoriile(self):
        self.assertEqual((self.r[13].punct, self.r[16].punct, self.r[17].punct), (-3, -1, -1))
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [-1, 0, 1, -1, 1, 0, 0])

    def test_fara_niciun_dividend(self):
        self.assertEqual((self.r[25].punct, self.r[30].punct, self.r[31].punct), (-2, 0, -1))
        self.assertIn("0,00% brut", self.r[25].cifra)

    def test_macro_pe_firma(self):
        # căldura geotermală e alternativa la gaze: petrolul și gazele nu o ating
        from mymoneylab import macro_titlu as mt
        self.assertEqual([f.ce for f, _ in mt.diferite("GREEN")], ["petrolul Brent", "gazele în Europa (TTF)"])
        self.assertEqual(mt.maxim("GREEN"), 20)


class COTE(unittest.TestCase):
    """Fișa COTE (22.11.2026, un document de lucru privat): Conpet SA, fără filiale, deci compania singură
    peste tot; numerarul liber cu încasările din cota de modernizare (validat de autor, 22.11.2026). Intrările, cele din
    ziua fișei (capitalizarea 642,4)."""
    def setUp(self):
        cap = 642.388578
        i = fs.Intrari("2026-11-22", 16.51506365636745, 0.9430618680989608, "fișa", 7.23, "bvb.ro", 6.6, "R2811A",
                       6.8, 2025, 16.51506365636745, (("TGN", 25.19738803388052), ("TEL", 9.063842459789274)),
                       "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("COTE", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (-1, 43))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 10, 12])

    def test_randul_32_din_date(self):
        # etapa G, pasul 2: vânzările nete ale Lion Capital (acționar legat de conducere), 11.2025–03.2026, dau −1
        r = self.r[32]
        self.assertEqual((r.punct, r.necitit, r.doar_acum), (-1, False, False))
        self.assertTrue(r.cifra.startswith("0 cumpărări, 753 vânzări, net −27.731.908 lei, 22.11.2025 – 22.11.2026"), r.cifra)

    def test_cifrele_din_raport(self):
        # P/E 16,52, P/BV 0,94, EV/EBITDA 4,00, numerar net (−0,99 × EBITDA), ROE 5,71%
        n = fs.numere("COTE", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 2)), (16.52, 0.94, 4.0, -0.99, 5.71))
        self.assertIn("38,9 mil. pe 12 luni la 30.09.2026 (53,8 + 33,1 − 47,9)", self.r[1].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7)], [-3, -1, 2, 1, 0])

    def test_bugetul_si_tariful(self):
        # bugetul pe 2026, −35,3%; × 1,05 (cel mai mic raport din 5 ani), −43,9%; tariful +6,5% sub inflația 6,8%
        self.assertEqual((self.r[8].punct, self.r[9].punct, self.r[11].punct), (-2, -3, -1))
        self.assertIn("28,6 × 1,05 = 30,2 mil.", self.r[9].cifra)
        self.assertIn("146,00 → 155,50 lei/tonă", self.r[11].cifra)

    def test_numerarul_liber_cu_cota_de_modernizare(self):
        # cu cota: 181,0 față de 171,4 dividende, +2 și 0; fără ea ar fi −2 și −1 (scorul −5)
        self.assertEqual((self.r[26].punct, self.r[30].punct, self.r[27].punct), (2, 0, -1))
        self.assertIn("pe 2023–2025, 181,0 mil.; dividende 171,4 mil. plătite", self.r[26].cifra)

    def test_datoriile_si_pretul(self):
        self.assertEqual([self.r[k].punct for k in range(13, 25)], [1, 0, 0, 1, 0, 2, 1, 1, 1, 1, 0, 0])

    def test_macro_pe_firma(self):
        # tarif pe tonă, oricare ar fi prețul țițeiului; energia, 3% din venituri
        from mymoneylab import macro_titlu as mt
        self.assertEqual([f.ce for f, _ in mt.diferite("COTE")], ["petrolul Brent", "gazele în Europa (TTF)"])
        self.assertEqual(mt.maxim("COTE"), 20)


class OIL(unittest.TestCase):
    """Fișa OIL (22.11.2026, un document de lucru privat): Oil Terminal SA, fără filiale, deci compania
    singură peste tot; rândul 11 pe tarifele din 2026, neschimbate din 01.01.2024 (validat de autor, 22.11.2026).
    Intrările, cele din ziua fișei (capitalizarea 407,6)."""
    def setUp(self):
        pe, cap = 14.527016207711025, 407.61609
        i = fs.Intrari("2026-11-22", pe, 0.6889517663456406, "fișa", 5.03, "bvb.ro", 6.6, "R2811A", 6.8, 2025, pe,
                       (("COTE", 16.51506365636745), ("TGN", 25.19738803388052)), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("OIL", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        # −1 (+1 înainte de datoria 35, 5.12.2026: rândurile 14 și 15, pe acțiunile de atunci)
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (-1, 43))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 10, 12])

    def test_cifrele_din_raport(self):
        # P/E 14,53, P/BV 0,69, EV/EBITDA 6,72, datoria netă 2,34 × EBITDA, ROE 4,74%
        n = fs.numere("OIL", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 2)), (14.53, 0.69, 6.72, 2.34, 4.74))
        # baza negativă: pierderea din trimestrul IV 2024, din reparații (raportul de cifre, secțiunea ei)
        self.assertIn("față de −5,0 la 30.09.2025 (19,2 + 21,1 − 45,3)", self.r[1].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7)], [3, -1, 2, 1, 0])

    def test_bugetul_si_tariful(self):
        # bugetul pe 2026, −42,0%; × 1,11 (cel mai mic raport din 3 ani), −42,0%; tarifele ANRM neschimbate, 0%
        self.assertEqual((self.r[8].punct, self.r[9].punct, self.r[11].punct), (-2, -3, -2))
        self.assertIn("12,9 × 1,11 = 14,3 mil.", self.r[9].cifra)
        self.assertIn("Ordinul ANRM 343/18.12.2023", self.r[11].cifra)

    def test_numerarul_liber_pe_credit(self):
        # −118,3 pe 2023–2025, cu 31,0 dividende plătite: −2; dividendul cerut de stat, fără numerar liber: −1
        self.assertEqual((self.r[26].punct, self.r[30].punct, self.r[27].punct), (-2, -1, 1))
        self.assertIn("pe 2023–2025, −118,3 mil.; dividende 31,0 mil. plătite", self.r[26].cifra)

    def test_datoriile_si_pretul(self):
        self.assertEqual([self.r[k].punct for k in range(13, 25)], [2, 1, -1, 0, 1, 0, 0, 0, 0, 1, 0, 0])
        # datoria 35: 582 mil. acțiuni până în 2021, 2.997 mil. din 2023; medianele 51,40 și 0,70 cu acțiunile de azi
        self.assertIn("14,53 / 18,54 (mediana 2016–2025", self.r[14].cifra)
        self.assertIn("0,69 / 0,27 (mediana 2016–2025", self.r[15].cifra)
        self.assertIn("Fără „alte rezerve” (59,4), 2,47, adică 0", self.r[22].cifra)

    def test_macro_pe_firma(self):
        # tarife ANRM, oricare ar fi prețul produsului; utilitățile, 2,8% din venituri; creditele pe ROBOR
        from mymoneylab import macro_titlu as mt
        self.assertEqual([f.ce for f, _ in mt.diferite("OIL")], ["petrolul Brent", "gazele în Europa (TTF)"])
        self.assertEqual(mt.maxim("OIL"), 20)


class PTR(unittest.TestCase):
    """Fișa PTR (22.11.2026, un document de lucru privat): Rompetrol Well Services SA, fără filiale, deci
    compania singură peste tot; banii din cash poolingul grupului ca numerar; rândul 26 cu dobânzile încasate din cash
    pooling (autorul, 22.11.2026, „a”). Intrările, cele din ziua fișei (capitalizarea 154,1)."""
    def setUp(self):
        pe, cap = 11.751173666679502, 154.117759
        i = fs.Intrari("2026-11-22", pe, 1.5598240700952135, "fișa", 10.85, "bvb.ro", 6.6, "R2811A", 6.8, 2025, pe,
                       (("SNP", 22.134801817416456), ("SNG", 21.469712557741946)), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("PTR", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        # rândul 27 din date de pe 22.11.2026 (numărul de acțiuni citit și pe PTR): +1; până atunci +15 din ±41
        # cifrele din raport, la zi: de la trimestrul III 2026 (27.11.2026), rândurile 2 (−1 → 0) și 29 (0 → +1); era 16
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (18, 43))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 10, 12])
        self.assertIn("nu se aplică", self.r[11].cifra)

    def test_cifrele_din_raport(self):
        # P/E 11,75 și P/BV 1,56 (intrările fișei); EV/EBITDA 8,72, numerar net (−2,33 × EBITDA), ROE 15,66%, la
        # 30.09.2026 (erau 10,08, −4,38 și 13,27% la 30.06.2026)
        n = fs.numere("PTR", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 2)), (11.75, 1.56, 8.72, -2.33, 15.66))
        # saltul de la rândul 1: dividendul Rompetrol Logistics (6,01 mil., trecut la venituri în 2026) și dividendele
        # prescrise; la 30.06.2026, +68,0%
        self.assertIn("15,8 mil. pe 12 luni la 30.09.2026 (3,9 + 13,1 − 1,2)", self.r[1].cifra)
        self.assertIn("+158,4%", self.r[1].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7)], [3, 0, 2, 0, -1])   # 2: +8,5% (era −3,6%, −1)

    def test_bugetul(self):
        # bugetul pe 2026, −45,4%; × 0,26 (2025, un sfert din buget), −45,5%
        self.assertEqual((self.r[8].punct, self.r[9].punct), (-2, -3))
        self.assertIn("8,2 × 0,26 = 2,1 mil.", self.r[9].cifra)

    def test_numerarul_liber_cu_dobanzile_din_cash_pooling(self):
        # 25,9 pe 2023–2025, cu dobânzile din cash pooling (fără ele, 14,7), față de 24,1 dividende plătite: +2
        self.assertEqual((self.r[26].punct, self.r[30].punct), (2, 0))
        self.assertIn("pe 2023–2025, 25,9 mil.; dividende 24,1 mil. plătite", self.r[26].cifra)

    def test_datoriile_si_pretul(self):
        self.assertEqual([self.r[k].punct for k in range(13, 25)], [3, 2, -1, 0, 1, 2, 1, 1, 1, 1, 0, 0])

    def test_macro_pe_firma(self):
        # clienții (OMV Petrom, Romgaz) câștigă din petrolul și gazele scumpe; energia, 0,8% din cifra de afaceri
        from mymoneylab import macro_titlu as mt
        self.assertEqual([f.ce for f, _ in mt.diferite("PTR")], ["petrolul Brent", "gazele în Europa (TTF)"])
        self.assertEqual(mt.maxim("PTR"), 20)


class TLV(unittest.TestCase):
    """Fișa TLV (25.11.2026, un document de lucru privat): prima bancă (`"familia": "banca"`), grupul, istoricul
    pe 10 ani din rapoartele anuale; cerința Pilonului 2 necitită, deci rândul 33 cântărește ±1. Intrările, cele din ziua
    fișei (capitalizarea 45.986,0)."""
    def setUp(self):
        pe, pbv, cap = 9.169505872657528, 1.8841485316553532, 45986.043919
        i = fs.Intrari("2026-11-25", pe, pbv, "fișa", 3.04, "bvb.ro", 6.6, "R2811A", 6.8, 2025, pe, (("BRD", 13.8),),
                       "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("TLV", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (14, 32))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [10, 12])
        self.assertEqual({r.nr for r in self.rr if r.nu_se_aplica}, set(fs.NU_SE_APLICA_BANCA))
        self.assertEqual((self.r[33].pondere, self.r[33].punct), (1, 1))

    def test_cifrele_din_raport(self):
        # profitul pe 12 luni 5.015,1 (+25,7%), ROE 20,55%, medianele pe 10 ani: P/E 7,35, P/BV 1,47
        self.assertIn("+25,7%", self.r[1].cifra)
        self.assertIn("= 20,55%", self.r[28].cifra)
        self.assertIn("1,88 / 1,47", self.r[15].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 8, 9, 13, 15, 34, 35)], [3, 1, 1, 1, 3, 0, 2, 1])
        n = fs.numere("TLV", self.i)
        self.assertIsNone(n["ev_ebitda"])
        self.assertEqual(round(n["roe"], 2), 20.55)


class BRD(unittest.TestCase):
    """Fișa BRD (25.11.2026, un document de lucru privat): a doua bancă, grupul, istoricul pe 10 ani din
    rapoartele anuale; bugetul necitit (BRD nu-l publică în cifre), deci 8 și 9 ies din maxim; cerința globală citită
    (Pilonul 3), deci rândul 33 cântărește ±3. Intrările, cele din ziua fișei (capitalizarea 21.603,9)."""
    def setUp(self):
        pe, pbv, cap = 13.81661352591197, 1.9861811921308639, 21603.947058
        i = fs.Intrari("2026-11-25", pe, pbv, "fișa", 3.47, "bvb.ro", 6.6, "R2811A", 6.8, 2025, pe,
                       (("TLV", 9.169505872657528),), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("BRD", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (-1, 29))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [8, 9, 10, 12])
        self.assertEqual({r.nr for r in self.rr if r.nu_se_aplica}, set(fs.NU_SE_APLICA_BANCA))
        self.assertEqual((self.r[33].pondere, self.r[33].punct), (3, 1))

    def test_cifrele_din_raport(self):
        # profitul pe 12 luni 1.563,6 (−1,4%), ROE 14,38%, medianele pe 10 ani: P/E 8,07, P/BV 1,28; surplusul de
        # capital 3,27 puncte, sub pragul de 3,7
        self.assertIn("−1,4%", self.r[1].cifra)
        self.assertIn("= 14,38%", self.r[28].cifra)
        self.assertIn("1,99 / 1,28", self.r[15].cifra)
        self.assertIn("13,82 / 8,07", self.r[14].cifra)
        self.assertIn("+3,27 puncte", self.r[33].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 13, 14, 15, 17, 23, 25, 27, 28, 30, 31, 34, 35)],
                         [0, -1, 2, -1, -1, -1, -2, -1, 0, 2, 0, -1, 2, 1])
        n = fs.numere("BRD", self.i)
        self.assertIsNone(n["ev_ebitda"])
        self.assertEqual(round(n["roe"], 2), 14.38)

    def test_istoricul_pe_grup(self):
        # anul trecut din fiecare raport = cifra raportului de dinainte (2021–2024): aceleași cifre, o singură dată
        ani = fs.CIFRE["BRD"]["istoric"]["ani"]
        self.assertEqual(sorted(ani), [str(a) for a in range(2016, 2026)])
        self.assertEqual((ani["2024"]["profit"], ani["2024"]["capitaluri"]), (1524.409, 9401.653))
        self.assertEqual(fs.CIFRE["BRD"]["perioade"]["2024-12-31"]["profit"], 1524409000)


class FP(unittest.TestCase):
    """Fișa FP (25.11.2026, un document de lucru privat): primul fond, pe rândurile fondurilor; 20 de rânduri nu
    se aplică, maximul ±20. Ziua, 24.11.2026 (ultimul preț din date la scrierea fișei: 0,572), ca prețul să nu se
    schimbe cu ziua de mâine; Fidelis-ul, R2811A (6,6%)."""
    def setUp(self):
        pe, pbv, cap = 2.8410586981409893, 0.7193651425867286, 1830.848743
        i = fs.Intrari("2026-11-24", pe, pbv, "fișa", 0.0, "bvb.ro: niciun dividend plătit", 6.6, "R2811A", 6.8, 2025,
                       pe, (("EVER", 8.43), ("LION", 3.3), ("LONG", 7.44), ("TRANSI", 7.02)), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("FP", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_familia(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (1, 20))
        self.assertEqual({r.nr for r in self.rr if r.nu_se_aplica}, set(fs.NU_SE_APLICA_FOND))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [])
        self.assertEqual([self.r[k].punct for k in (2, 7, 12, 20, 23, 24, 25, 27, 28, 30, 31, 32, 36, 37, 38)],
                         [0, 0, 0, 1, 0, 0, 1, -1, 2, 0, 0, 0, -1, 0, -1])

    def test_cifrele_din_rapoarte(self):
        # venitul care se repetă 191,5 față de 177,7 (+7,8%); VUAN-ul +32,89% pe 12 luni; P/VUAN 0,66 față de mediana
        # 0,72 și de media vecinilor 0,46; costul 1,80%; VUAN-ul pe 5 ani +19,73% pe an față de BET-TR +28,23%
        self.assertIn("191,5 mil. față de 177,7: +7,8%", self.r[2].cifra)
        self.assertIn("+26,29 puncte", self.r[28].cifra)
        self.assertIn("= 0,66, discount 33,8%", self.r[36].cifra)
        self.assertIn("120 de luni", self.r[36].cifra)
        self.assertIn("0,91 ×", self.r[36].cifra)
        self.assertIn("0,46: +44,8%", self.r[36].cifra)
        self.assertIn("= 1,80%", self.r[37].cifra)
        self.assertIn("BET-TR +28,23%: −8,50 puncte", self.r[38].cifra)

    def test_distributia_din_ultimele_12_luni(self):
        # bvb.ro nu dă randamentul la FP: rândul 25 se socotește din plăți; 0,0123 (ex 3.11.2025) e în afara ferestrei
        self.assertIn("0,0460 (ex 15.10.2026) lei pe acțiune în 12 luni / prețul 0,5720 = 8,04% brut", self.r[25].cifra)
        self.assertNotIn("0,0123", self.r[25].cifra)
        plati = [{"simbol": "FP", "data_ex": "2025-11-24", "dividend": "0.5"},     # exact cu un an înainte: afară
                 {"simbol": "FP", "data_ex": "2025-11-25", "dividend": "0.01"},
                 {"simbol": "FP", "data_ex": "2026-11-24", "dividend": "0.02"},    # ziua ediției: înăuntru
                 {"simbol": "EVER", "data_ex": "2026-06-01", "dividend": "1"}]
        r = fs._distributii_25("FP", self.i, 1.0, {}, plati)
        self.assertTrue(r["cifra"].startswith("0,0100 (ex 25.11.2025) + 0,0200 (ex 24.11.2026) lei"))
        self.assertIn("= 3,00% brut", r["cifra"])
        self.assertEqual(fs._distributii_25("FP", self.i, 1.0, {}, [])["punct"], -2)

    def test_luna_cu_distributia(self):
        # 08.2023: VAN-ul fără distribuția specială (1,7225), prețul încă cu ea; fără adaos, P/VUAN ar fi 3,08
        self.assertIn("08.2023 cu distribuția de 1,7225 adăugată la VUAN", self.r[36].cifra)
        r36 = fs.CIFRE["FP"]["randuri"]["36"]
        pp = fs.preturi("FP")
        self.assertGreater(fs.pret_la(pp, "2023-08") / r36["vuan_lunar"]["2023-08"], 3)
        self.assertLess(fs.pret_la(pp, "2023-08") / (r36["vuan_lunar"]["2023-08"] + 1.7225), 1)


class EVER(unittest.TestCase):
    """Fișa EVER (2.12.2026, un document de lucru privat): al doilea fond, prima din cele patru fișe BET-FI
    rămase; maximul ±20. Ziua, 27.11.2026 (ultimul preț din date la scrierea fișei: 3,45), ca prețul să nu se schimbe
    cu ziua de mâine; Fidelis-ul, R2811A (6,6%)."""
    def setUp(self):
        pe, pbv, cap = 9.454235484713088, 0.673608221234702, 2981.157882
        i = fs.Intrari("2026-11-27", pe, pbv, "fișa", 7.07, "bvb.ro", 6.6, "R2811A", 6.8, 2025, pe,
                       (("FP", 2.83), ("LION", 3.3), ("LONG", 7.59), ("TRANSI", 7.06)), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("EVER", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_familia(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (1, 20))
        self.assertEqual({r.nr for r in self.rr if r.nu_se_aplica}, set(fs.NU_SE_APLICA_FOND))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [])
        self.assertEqual([self.r[k].punct for k in (2, 7, 12, 20, 23, 24, 25, 27, 28, 30, 31, 32, 36, 37, 38)],
                         [1, 0, 0, 1, 0, -1, -1, 1, 2, 0, 0, 0, -1, 0, -1])

    def test_cifrele_din_rapoarte(self):
        # venitul grupului 238,3 față de 151,4 (+57,4%); VUAN-ul +43,14% pe 12 luni; P/VUAN 0,61 față de mediana 0,58 și
        # de media vecinilor 0,47; costul 2,03%; VUAN-ul pe 5 ani +19,86% pe an față de BET-TR +28,23%
        self.assertIn("238,3 mil. față de 151,4: +57,4%", self.r[2].cifra)
        self.assertIn("+36,54 puncte", self.r[28].cifra)
        self.assertIn("= 0,61, discount 38,8%", self.r[36].cifra)
        self.assertIn("120 de luni", self.r[36].cifra)
        self.assertIn("1,05 ×", self.r[36].cifra)
        self.assertIn("0,47: +29,5%", self.r[36].cifra)
        self.assertIn("= 2,03%", self.r[37].cifra)
        self.assertIn("BET-TR +28,23%: −8,37 puncte", self.r[38].cifra)

    def test_dividendul_sub_prag(self):
        # 3,29% net / 6,60% = 0,498: afișat „0,50”, dar sub pragul de 0,5, deci −1
        self.assertIn("0,1350 (ex 02.06.2026) lei pe acțiune în 12 luni / prețul 3,4500", self.r[25].cifra)
        self.assertEqual(self.r[25].punct, -1)

    def test_istoria_vuan_si_preturile_sif2(self):
        # 120 de luni; fiecare VUAN = activul net / acțiunile din același raport; prețurile de dinainte de 29.03.2021
        # (SIF2) din închiderea ajustată, egală cu prețul scris de fond în rapoartele VAN (05.2018: 1,2000)
        r36 = fs.CIFRE["EVER"]["randuri"]["36"]
        self.assertEqual(len(r36["vuan_lunar"]), 120)
        self.assertEqual((min(r36["vuan_lunar"]), max(r36["vuan_lunar"])), ("2016-11", "2026-10"))
        pp = fs.preturi("EVER")
        self.assertEqual(pp[0][0], "2016-11-17")
        self.assertEqual(fs.pret_la(pp, "2018-05"), 1.2)
        self.assertEqual(fs.pret_la(pp, "2021-03-26"), 1.43)      # ultima zi SIF2 din date, 24.03.2021


class LION(unittest.TestCase):
    """Fișa LION (2.12.2026, un document de lucru privat): al treilea fond, a doua din cele patru fișe BET-FI
    rămase; rândul 27 necitit (dividendul pe 2021 vine după trei ani fără), deci maximul ±19. Ziua, 27.11.2026 (ultimul
    preț din date la scrierea fișei: 4,70), ca prețul să nu se schimbe cu ziua de mâine; Fidelis-ul, R2811A (6,6%)."""
    def setUp(self):
        pe, pbv, cap = 3.4513920273811847, 0.3570168382821247, 2385.297263
        i = fs.Intrari("2026-11-27", pe, pbv, "fișa", 1.28, "bvb.ro", 6.6, "R2811A", 6.8, 2025, pe,
                       (("EVER", 9.45), ("FP", 2.83), ("LONG", 7.59), ("TRANSI", 7.06)), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("LION", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_familia(self):
        # rândul 27, −1 din 4.12.2026 (autorul, „b”: 2022–2024 fără plată intră cu zero); era necitit: +3 din ±19
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (2, 20))
        self.assertEqual({r.nr for r in self.rr if r.nu_se_aplica}, set(fs.NU_SE_APLICA_FOND))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [])
        self.assertEqual([self.r[k].punct for k in (2, 7, 12, 20, 23, 24, 25, 27, 28, 30, 31, 32, 36, 37, 38)],
                         [1, 0, 0, 1, 0, 0, -2, -1, 2, 0, 0, 0, 1, 1, -1])

    def test_cifrele_din_rapoarte(self):
        # venitul grupului 281,9 față de 187,7 (+50,2%); VUAN-ul +38,50% pe 12 luni; P/VUAN 0,33 față de mediana 0,39 și
        # de media vecinilor 0,54; costul 0,65%; VUAN-ul pe 5 ani +15,23% pe an față de BET-TR +28,23%
        self.assertIn("281,9 mil. față de 187,7: +50,2%", self.r[2].cifra)
        self.assertIn("+31,90 puncte", self.r[28].cifra)
        self.assertIn("= 0,33, discount 67,1%", self.r[36].cifra)
        self.assertIn("120 de luni", self.r[36].cifra)
        self.assertIn("0,85 ×", self.r[36].cifra)
        self.assertIn("0,54: −39,4%", self.r[36].cifra)
        self.assertIn("= 0,65%", self.r[37].cifra)
        self.assertIn("BET-TR +28,23%: −13,00 puncte", self.r[38].cifra)

    def test_fara_distributii(self):
        # nicio plată cu ziua ex în ultimele 12 luni (ultima, 0,06 lei, 11.07.2022): −2; rândul 27, 2024 fără plată
        # față de media 2021–2023 (30,9 mil. pe 2021): −1; din 2027 (2025 față de 2022–2024, toate zero), iar necitit
        self.assertTrue(self.r[25].cifra.startswith("nimic lei pe acțiune în 12 luni"))
        self.assertEqual(self.r[25].punct, -2)
        self.assertEqual(self.r[27].cifra, "0,0 față de 10,3 mil. (2021–2023): −100,00%")
        from dataclasses import replace
        r27 = {r.nr: r for r in fs.randuri("LION", replace(self.i, zi="2027-01-15"))}[27]
        self.assertIn("creșterea față de o medie zero nu e definită", r27.cifra)

    def test_istoria_vuan_si_preturile_sif1(self):
        # 120 de luni; prețurile de dinainte de 15.05.2023 (SIF1) din închiderea ajustată, egală cu prețul SIF1 din
        # buletinul lunar BVB în toate cele 78 de luni (rapoartele VAN LION nu scriu prețul acțiunii)
        from mymoneylab import numar_actiuni
        r36 = fs.CIFRE["LION"]["randuri"]["36"]
        self.assertEqual(len(r36["vuan_lunar"]), 120)
        self.assertEqual((min(r36["vuan_lunar"]), max(r36["vuan_lunar"])), ("2016-11", "2026-10"))
        pp = fs.preturi("LION")
        self.assertEqual(pp[0][0], "2016-11-17")
        self.assertEqual(fs.pret_la(pp, "2023-05-12"), 2.39)      # ultima zi SIF1 din date, 10.05.2023
        b = numar_actiuni.preturi()
        luni = [f"{a}-{l:02d}" for a in range(2016, 2024) for l in range(1, 13) if "2016-11" <= f"{a}-{l:02d}" < "2023-05"]
        self.assertEqual(len(luni), 78)
        self.assertEqual([m for m in luni if abs(float(b[(int(m[:4]), int(m[5:]))]["LION"]) - fs.pret_la(pp, m)) > 5e-5],
                         [])


class LONG(unittest.TestCase):
    """Fișa LONG (2.12.2026, un document de lucru privat): al patrulea fond, a treia din cele patru fișe
    BET-FI rămase; rândul 27 necitit (niciun dividend din 2018), deci maximul ±19. Ziua, 27.11.2026 (ultimul preț din
    date la scrierea fișei: 2,51), ca prețul să nu se schimbe cu ziua de mâine; Fidelis-ul, R2811A (6,6%)."""
    def setUp(self):
        pe, pbv, cap = 3.0075107474945173, 0.47402072799190287, 1869.307051
        i = fs.Intrari("2026-11-27", pe, pbv, "fișa", 1.5, "bvb.ro", 6.6, "R2811A", 6.8, 2025, pe,
                       (("EVER", 9.45), ("FP", 2.83), ("LION", 3.45), ("TRANSI", 7.06)), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("LONG", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_familia(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (1, 19))
        self.assertEqual({r.nr for r in self.rr if r.nu_se_aplica}, set(fs.NU_SE_APLICA_FOND))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [27])
        self.assertEqual([self.r[k].punct for k in (2, 7, 12, 20, 23, 24, 25, 27, 28, 30, 31, 32, 36, 37, 38)],
                         [1, 0, 0, 1, 0, 0, -2, 0, 2, 0, 0, 0, 1, -1, -1])

    def test_cifrele_din_rapoarte(self):
        # venitul 216,5 față de 116,8 (+85,3%); VUAN-ul +50,80% pe 12 luni; P/VUAN 0,43 față de mediana 0,47 și de media
        # vecinilor 0,52; costul 2,43% (comisionul lunar singur, 1,61%); VUAN-ul pe 5 ani +15,85% pe an față de BET-TR
        self.assertIn("216,5 mil. față de 116,8: +85,3%", self.r[2].cifra)
        self.assertIn("+44,20 puncte", self.r[28].cifra)
        self.assertIn("= 0,43, discount 57,2%", self.r[36].cifra)
        self.assertIn("120 de luni", self.r[36].cifra)
        self.assertIn("0,91 ×", self.r[36].cifra)
        self.assertIn("0,52: −17,5%", self.r[36].cifra)
        self.assertIn("= 2,43%; comisionul de bază singur, 1,61%", self.r[37].cifra)
        self.assertIn("BET-TR +28,23%: −12,38 puncte", self.r[38].cifra)

    def test_fara_distributii(self):
        # nicio plată cu ziua ex în ultimele 12 luni (ultima, sub SIF4, 18.09.2018): −2; rândul 27, media zero
        self.assertTrue(self.r[25].cifra.startswith("nimic lei pe acțiune în 12 luni"))
        self.assertEqual(self.r[25].punct, -2)
        self.assertIn("creșterea față de o medie zero nu e definită", self.r[27].cifra)

    def test_istoria_vuan_si_preturile_sif4(self):
        # 120 de luni, fiecare egală cu activul net / acțiunile; prețurile de dinainte de 21.10.2024 (SIF4) din
        # închiderea ajustată, egală cu prețul din buletinul lunar BVB în toate cele 93 de luni cu buletin citit (fără
        # 08–09.2023); rapoartele VAN ale LONG și SIF4 nu scriu prețul acțiunii
        from mymoneylab import numar_actiuni
        r36 = fs.CIFRE["LONG"]["randuri"]["36"]
        self.assertEqual(len(r36["vuan_lunar"]), 120)
        self.assertEqual((min(r36["vuan_lunar"]), max(r36["vuan_lunar"])), ("2016-11", "2026-10"))
        pp = fs.preturi("LONG")
        self.assertEqual(pp[0][0], "2016-11-17")
        self.assertEqual(fs.pret_la(pp, "2024-10-18"), 1.745)     # ultima zi SIF4 din date, 16.10.2024
        b = numar_actiuni.preturi()
        luni = [f"{a}-{l:02d}" for a in range(2016, 2025) for l in range(1, 13) if "2016-11" <= f"{a}-{l:02d}" < "2024-10"]
        cu = [m for m in luni if "LONG" in b.get((int(m[:4]), int(m[5:])), {})]
        self.assertEqual((len(luni), len(cu)), (95, 93))
        self.assertEqual([m for m in cu if abs(float(b[(int(m[:4]), int(m[5:]))]["LONG"]) - fs.pret_la(pp, m)) > 5e-5],
                         [])


class TRANSI(unittest.TestCase):
    """Fișa TRANSI (2.12.2026, un document de lucru privat): al cincilea fond, ultima din cele patru fișe
    BET-FI rămase; fondul plătește dividende, deci rândul 27 se citește din date și maximul e ±20. Ziua, 27.11.2026
    (ultimul preț din date la scrierea fișei: 0,694), ca prețul să nu se schimbe cu ziua de mâine; Fidelis-ul, R2811A
    (6,6%)."""
    def setUp(self):
        pe, pbv, cap = 6.742790677640399, 0.5351384326534421, 1356.913087
        i = fs.Intrari("2026-11-27", pe, pbv, "fișa", 2.38, "bvb.ro", 6.6, "R2811A", 6.8, 2025, pe,
                       (("EVER", 9.45), ("FP", 2.83), ("LION", 3.45), ("LONG", 3.01)), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("TRANSI", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_familia(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (3, 20))
        self.assertEqual({r.nr for r in self.rr if r.nu_se_aplica}, set(fs.NU_SE_APLICA_FOND))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [])
        self.assertEqual([self.r[k].punct for k in (2, 7, 12, 20, 23, 24, 25, 27, 28, 30, 31, 32, 36, 37, 38)],
                         [1, 0, 0, 1, 0, 0, -1, 1, 2, 0, 0, 0, 0, 0, -1])

    def test_cifrele_din_rapoarte(self):
        # venitul 90,4 față de 72,8 (+24,3%); VUAN-ul +46,51% pe 12 luni, cu dividendul; P/VUAN 0,47 față de mediana 0,49
        # și de media vecinilor 0,51; costul 2,15%; VUAN-ul pe 5 ani, cu dividendele, +17,88% pe an față de BET-TR
        self.assertIn("90,4 mil. față de 72,8: +24,3%", self.r[2].cifra)
        self.assertIn("+39,91 puncte", self.r[28].cifra)
        self.assertIn("= 0,47, discount 52,6%", self.r[36].cifra)
        self.assertIn("120 de luni", self.r[36].cifra)
        self.assertIn("0,97 ×", self.r[36].cifra)
        self.assertIn("0,51: −6,4%", self.r[36].cifra)
        self.assertIn("= 2,15%", self.r[37].cifra)
        self.assertIn("BET-TR +28,23%: −10,35 puncte", self.r[38].cifra)

    def test_dividendele(self):
        # în 12 luni, 0,0165 (ex 16.10.2026): sub jumătate din Fidelis, −1; pe 2025, 35,1 mil. față de media 2022–2024
        self.assertTrue(self.r[25].cifra.startswith("0,0165 (ex 16.10.2026) lei pe acțiune în 12 luni"))
        self.assertEqual(self.r[25].punct, -1)
        self.assertIn("35,1 față de 31,7 mil. (2022–2024): +10,84%", self.r[27].cifra)

    def test_istoria_vuan_si_preturile_sif3(self):
        # 120 de luni, fiecare egală cu activul net / acțiunile; prețurile de dinainte de 10.03.2022 (SIF3) din
        # închiderea ajustată, egală cu prețul din buletinul lunar BVB în toate cele 64 de luni (și cu prețul scris de
        # fond în rapoartele VAN: raportul fișei)
        from mymoneylab import numar_actiuni
        r36 = fs.CIFRE["TRANSI"]["randuri"]["36"]
        self.assertEqual(len(r36["vuan_lunar"]), 120)
        self.assertEqual((min(r36["vuan_lunar"]), max(r36["vuan_lunar"])), ("2016-11", "2026-10"))
        pp = fs.preturi("TRANSI")
        self.assertEqual(pp[0][0], "2016-11-17")
        self.assertEqual(fs.pret_la(pp, "2022-03-09"), 0.319)     # ultima zi SIF3 din date
        b = numar_actiuni.preturi()
        luni = [f"{a}-{l:02d}" for a in range(2016, 2023) for l in range(1, 13) if "2016-11" <= f"{a}-{l:02d}" < "2022-03"]
        cu = [m for m in luni if "TRANSI" in b.get((int(m[:4]), int(m[5:])), {})]
        self.assertEqual((len(luni), len(cu)), (64, 64))
        self.assertEqual([m for m in cu if abs(float(b[(int(m[:4]), int(m[5:]))]["TRANSI"]) - fs.pret_la(pp, m)) > 5e-5],
                         [])


class DIGI(unittest.TestCase):
    """Fișa DIGI (3.12.2026, un document de lucru privat): un holding din Olanda, deci grupul peste tot,
    ca la PE; raportează în euro, trecut în lei la 5,2785 (BNR, 30.09.2026). Pierde bani pe 12 luni: P/E negativ, deci
    rândurile 14 și 17 necitite (`PIERDERE`). Intrările, cele din ziua fișei (capitalizarea bvb.ro din 2.12.2026,
    17.210,8 mil.; 59,10 lei × 291.215.226 de acțiuni)."""
    def setUp(self):
        cap = 17210.819857
        pe, pbv = cap / -834.198305, cap / 6037.358274
        i = fs.Intrari("2026-12-03", pe, pbv, "fișa", 0.83, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe, (), "fișa", cap,
                       "bvb.ro")
        self.i, self.rr = i, fs.randuri("DIGI", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        # rândul 11 nu se aplică (prețurile pieței); 3 necitit pe pierdere; 14 și 17 pe P/E negativ; 17, și fără vecini
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (-17, 33))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [3, 5, 6, 8, 9, 10, 12, 14, 17])
        self.assertIn("pierdere pe 12 luni", self.r[14].cifra)
        self.assertIn("pe o pierdere ar ieși", self.r[3].cifra)

    def test_cifrele_din_raport(self):
        # P/E −20,63 (pierderea), P/BV 2,85, EV/EBITDA 6,77, datoriile nete 2,60 × EBITDA, ROE −13,8%, la 30.09.2026
        n = fs.numere("DIGI", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 1)), (-20.63, 2.85, 6.77, 2.60, -13.8))
        self.assertIn("−834,2 mil. pe 12 luni la 30.09.2026 (−431,3 − 286,1 − 116,8)", self.r[1].cifra)
        self.assertEqual((self.r[1].punct, self.r[2].punct, self.r[4].punct, self.r[7].punct, self.r[28].punct,
                          self.r[29].punct), (-3, 0, 1, -1, -2, -1))

    def test_pretul_si_istoricul_grupului(self):
        # istoricul 2017–2025 (la bursă din 16.05.2017); P/BV 2020 pe capitalurile publicate atunci, cu reevaluarea
        self.assertIn("2,85 / 2,22 (mediana 2017–2025, grupul", self.r[15].cifra)     # 2,23 înainte de datoria 35
        self.assertEqual((self.r[13].punct, self.r[15].punct, self.r[16].punct), (-3, 0, 0))

    def test_datoriile_si_randul_24(self):
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [0, -1, -1, -1, -1, 0, 0])
        # 24: 0, hotărârea autorului (3.12.2026): din iulie 2026 grupul lucrează în euro, iar datoria e în euro
        self.assertIn("Hotărârea autorului, 3.12.2026", self.r[24].cifra)
        self.assertIn("69,0%", self.r[24].cifra)

    def test_dividendul_si_numerarul_grupului(self):
        # numerarul liber negativ în toți cei trei ani, cu dividend plătit: 26, −2; 30, −1; 27 din date: 145,6 pe 2025
        self.assertIn("numerarul liber al grupului, după filiale și asociați", self.r[26].cifra)
        self.assertIn("145,6 față de 120,0 mil. (2022–2024)", self.r[27].cifra)
        self.assertEqual((self.r[25].punct, self.r[26].punct, self.r[27].punct, self.r[30].punct, self.r[31].punct),
                         (-2, -2, 1, -1, 0))

    def test_trimestrele(self):
        # trimestrul IV 2025: −81.718 − (+22.127) = −103.845 mii euro × 5,2785
        from mymoneylab import trimestre
        tr, baza, _, fata = trimestre.pe_fisa("DIGI")
        t4 = next(t for t in tr if (t.an, t.t) == (2025, 4))
        self.assertEqual((baza, round(float(t4.profit) / 1e6, 1), fata.luni), ("grupul", -548.1, 9))

    def test_macro_pe_firma(self):
        # nu vinde și nu cumpără petrol; gazele o ating prin prețul energiei electrice
        from mymoneylab import macro_titlu as mt
        self.assertEqual([f.ce for f, _ in mt.diferite("DIGI")], ["petrolul Brent"])
        self.assertEqual(mt.maxim("DIGI"), 21)


class ONE(unittest.TestCase):
    """Fișa ONE (3.12.2026, un document de lucru privat): un dezvoltator imobiliar, cu compania-mamă holding,
    deci grupul peste tot, și bugetul (8, 9), aprobat pe grup, ca la GREEN; raportează în lei. Intrările, cele din ziua
    fișei (capitalizarea bvb.ro din 3.12.2026, 3.482,1 mil.; IMP, vecinul, cu P/E 11,37 pe bvb.ro)."""
    def setUp(self):
        cap = 3482.1
        pe, pbv = cap / 103.486019, cap / 3171.929971
        i = fs.Intrari("2026-12-03", pe, pbv, "fișa", 5.71, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("IMP", 11.37),), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("ONE", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        # rândul 11 nu se aplică (prețurile pieței); 5, 6, 10 și 12, nefăcute
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (-18, 43))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 10, 12])

    def test_cifrele_din_raport(self):
        # P/E 33,65, P/BV 1,10, EV/EBITDA 19,41 (cu reevaluarea clădirilor), datoriile nete 5,93 × EBITDA, ROE 3,26%
        n = fs.numere("ONE", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 2)), (33.65, 1.10, 19.41, 5.93, 3.26))
        self.assertIn("103,5 mil. pe 12 luni la 30.09.2026 (394,6 + 53,0 − 344,1)", self.r[1].cifra)
        self.assertIn("90,3%", self.r[3].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7, 28, 29)], [-3, -1, -2, -1, 0, -2, 1])

    def test_bugetul_pe_grup(self):
        # 457,75 față de 393,53: +16,3%; × 0,71 (2024, cel mai mic din 2022–2025) = 324,8, față de 427,1: −24,0%
        self.assertIn("+16,3%", self.r[8].cifra)
        self.assertIn("457,8 × 0,71 = 324,8 mil., față de 427,1 pe 2025: −24,0%", self.r[9].cifra)
        self.assertEqual((self.r[8].punct, self.r[9].punct), (1, -3))

    def test_pretul_istoricul_si_vecinul(self):
        # istoricul 2021–2025 (la bursă din 12.07.2021); P/E 4,04 × mediana, P/BV 0,70 × (4,08 și 0,64 înainte de
        # datoria 35: majorările din 2021–2024, pe acțiunile de atunci); IMP, +195,9%
        self.assertIn("(mediana 2021–2025, grupul", self.r[14].cifra)
        self.assertIn("= 4,04 ×", self.r[14].cifra)
        self.assertIn("= 0,70 ×", self.r[15].cifra)
        self.assertIn("IMP (11,37)", self.r[17].cifra)
        self.assertEqual([self.r[k].punct for k in range(13, 18)], [-2, -2, 1, -1, -1])

    def test_datoriile(self):
        # 18: 5,93 (−2); 19: 3,83; 20: 1,09; 21: 3,53; 22: 4,46; 23: fără rating; 24: 89,8% în euro
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [-2, 0, 0, 1, 1, 0, -1])
        self.assertIn("fără reevaluarea clădirilor, 1,28", self.r[19].cifra)

    def test_dividendul_si_numerarul_grupului(self):
        # numerarul liber după filiale −105,1 mil. pe 2023–2025, cu 238,8 dividende: 26, −2; 2024 negativ: 30, −1;
        # 27 din date: 2026 (0,47 + 1,42 lei, ex 25.11.2026) × 109,5 mil. acțiuni = 207,0, față de 84,8
        self.assertIn("pe 2023–2025, −105,1 mil.", self.r[26].cifra)
        self.assertIn("207,0 față de 84,8 mil. (2023–2025)", self.r[27].cifra)
        self.assertEqual((self.r[25].punct, self.r[26].punct, self.r[27].punct, self.r[30].punct, self.r[31].punct),
                         (0, -2, 1, -1, 0))

    def test_trimestrele(self):
        # trimestrul III 2026: 52.996.918 − 49.224.621 = 3,8 mil. profitul atribuibil
        from mymoneylab import trimestre
        tr, baza, _, fata = trimestre.pe_fisa("ONE")
        t3 = next(t for t in tr if (t.an, t.t) == (2026, 3))
        self.assertEqual((baza, round(float(t3.profit) / 1e6, 1), fata.luni), ("grupul", 3.8, 9))

    def test_macro_pe_firma(self):
        # nu vinde și nu cumpără petrol; gazele ajung la ea prin materiale (rândul inflației), utilitățile se refacturează
        from mymoneylab import macro_titlu as mt
        self.assertEqual([f.ce for f, _ in mt.diferite("ONE")], ["petrolul Brent", "gazele în Europa (TTF)"])
        self.assertEqual(mt.maxim("ONE"), 20)


class CFH(unittest.TestCase):
    """Fișa CFH (3.12.2026, un document de lucru privat): Cris-Tim, fără filiale până la 27.11.2026, deci
    compania singură peste tot, ca la COTE; raportează în lei. La bursă din 26.11.2025: un singur an cu preț, deci fără
    `istoric` și rândurile 14 și 15 necitite (hotărârea autorului, ca la GREEN). Intrările, cele din ziua fișei
    (capitalizarea bvb.ro din 3.12.2026, 3.481,92 mil.; 43,20 × 80,6 mil. de acțiuni; vecinii WINE și BRM, cu P/E-ul
    bvb.ro)."""
    def setUp(self):
        cap = 3481.92
        pe, pbv = cap / 141.494723, cap / 444.368353
        i = fs.Intrari("2026-12-03", pe, pbv, "fișa", 2.23, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("WINE", 16.14), ("BRM", 27.46)), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("CFH", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        # 8 și 9: primul buget, fără unul anterior; 14 și 15: un singur an de preț; 27: o singură plată pe bvb.ro
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (9, 34))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 8, 9, 10, 12, 14, 15, 27])
        self.assertIn("până la al treilea an cu preț (hotărârea autorului, 3.12.2026)", self.r[14].cifra)
        self.assertIn("P/BV 3,64", self.r[15].cifra)

    def test_cifrele_din_raport(self):
        # P/E 24,61, P/BV 7,84, EV/EBITDA 15,86, datoriile nete 0,47 × EBITDA, ROE 31,84%, la 30.09.2026
        n = fs.numere("CFH", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 2)), (24.61, 7.84, 15.86, 0.47, 31.84))
        self.assertIsNone(n["mediana_pbv"])
        self.assertIn("141,5 mil. pe 12 luni la 30.09.2026 (110,8 + 113,3 − 82,6)", self.r[1].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7, 28, 29)], [3, -1, 2, 1, 0, 2, 1])

    def test_pretul_si_vecinii(self):
        # E/P 4,06% față de 6,60%; WINE și BRM, media 21,80: +12,9%
        self.assertIn("WINE (16,14) și BRM (27,46), 21,80: +12,9%", self.r[17].cifra)
        self.assertEqual([self.r[k].punct for k in (13, 16, 17)], [-1, -1, 0])

    def test_datoriile(self):
        # 18: 0,47 (+2); 19: 22,4; 20: 0,77; 21: 1,20; 22: 4,00; 23: fără rating; 24: 100% în euro, fără acoperire
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [2, 1, 0, 0, 1, 0, -1])

    def test_dividendul_si_numerarul(self):
        # 2023–2025: 232,1 numerar liber, 200,3 dividende (+2); 30: 0 pe anii întregi, 2026 scris (hotărârea autorului)
        self.assertIn("pe 2023–2025, 232,1 mil.; dividende 200,3 mil. plătite", self.r[26].cifra)
        self.assertIn("numai anii întregi", self.r[30].cifra)
        self.assertEqual((self.r[25].punct, self.r[26].punct, self.r[30].punct, self.r[31].punct, self.r[32].punct),
                         (-1, 2, 0, -1, 0))

    def test_pe_fwd_din_profitul_brut(self):
        # bugetul aprobat de AGOA (9.03.2026): profitul brut 146,6 mil. × 0,84 = 123,144 mil.; P/E FWD 28,28
        from datetime import date
        from decimal import Decimal
        from mymoneylab import bugete
        b = bugete.al_anului(bugete.incarca(), "CFH", date(2026, 12, 3))
        self.assertEqual((b.profit_net, b.baza), (Decimal(123144000), "compania singură"))
        self.assertEqual(round(float(bugete.pe_anticipat(Decimal("3481920000"), b)), 2), 28.28)

    def test_trimestrele(self):
        # trimestrul III 2026: 113.250.592 − 63.565.803 = 49,7 mil.
        from mymoneylab import trimestre
        tr, baza, _, fata = trimestre.pe_fisa("CFH")
        t3 = next(t for t in tr if (t.an, t.t) == (2026, 3))
        self.assertEqual((baza, round(float(t3.profit) / 1e6, 1), fata.luni), ("compania singură", 49.7, 9))

    def test_macro_pe_firma(self):
        # toate rândurile o ating: gazele și petrolul, prin costurile din bugetul actualizat (raportul curent 25/2026)
        from mymoneylab import macro_titlu as mt
        self.assertEqual(mt.diferite("CFH"), ())
        self.assertEqual(mt.maxim("CFH"), 22)


class AQ(unittest.TestCase):
    """Fișa AQ (3.12.2026, un document de lucru privat): Aquila, distribuitor de bunuri de larg consum, pe
    grup (tipul C); grupul pierde pe 12 luni (−0,49 mil. la 30.09.2026), deci P/E-ul e negativ și rândurile 14 și 17
    ies necitite, ca la M. Hotărârile autorului (3.12.2026): rândul 8 pe compania singură; la rândul 26, împrumutul de
    38,0 mil. plătit fostului proprietar Parmafood intră la filiale. Intrările, cele din ziua fișei (capitalizarea bvb.ro
    din 3.12.2026, 2.059,2 mil.; vecinii CFH, WINE și BRM)."""
    def setUp(self):
        cap = 2059.204118
        pe, pbv = cap / -0.491995, cap / 513.325261
        i = fs.Intrari("2026-12-03", pe, pbv, "fișa", 0.93, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("CFH", 24.61), ("WINE", 16.14), ("BRM", 27.46)), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("AQ", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        # 14 și 17: P/E negativ (pierderea pe 12 luni); 15 se citește, pe mediana P/BV 2021–2025
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (-27, 40))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 10, 12, 14, 17])
        self.assertIn(fs.PIERDERE, self.r[14].cifra)
        self.assertIn("4,01 / 2,32 (mediana 2021–2025", self.r[15].cifra)

    def test_cifrele_din_raport(self):
        # P/BV 4,01, EV/EBITDA 16,19, datoriile nete 2,97 × EBITDA, ROE −0,10%, la 30.09.2026
        n = fs.numere("AQ", self.i)
        self.assertEqual((round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"], round(n["roe"], 2)),
                         (4.01, 16.19, 2.97, -0.1))
        self.assertIn("−0,5 mil. pe 12 luni la 30.09.2026 (49,9 − 16,8 − 33,6)", self.r[1].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7, 28, 29)], [-3, -1, 0, -1, 0, -2, 0])

    def test_bugetul_pe_companie(self):
        # hotărârea autorului: compania, 23,0 față de 56,9 mil. (−59,6%); anticipat 23,0 × 0,68 față de 39,0
        self.assertIn("23,0 față de 56,9 mil.: −59,6%", self.r[8].cifra)
        self.assertIn("23,0 × 0,68 = 15,7 mil., față de 39,0 pe 2025", self.r[9].cifra)
        self.assertEqual((self.r[8].punct, self.r[9].punct), (-2, -3))

    def test_pretul(self):
        # E/P negativ: −3; P/BV 1,73 × mediana: −1; EV/EBITDA peste 12: −1
        self.assertEqual([self.r[k].punct for k in (13, 15, 16)], [-3, -1, -1])

    def test_datoriile(self):
        # 18: 2,97; 19: 3,04; 20: 1,84; 21: 1,36; 22: 2,25; 23: fără rating; 24: 87,5% în euro, fără acoperire
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [0, 0, -1, 0, 0, 0, -1])

    def test_dividendul_si_numerarul(self):
        # hotărârea autorului: împrumutul Parmafood (38,0) intră la filiale; pe 2023–2025, −7,5 mil. (fără el, +37,1: 0)
        self.assertIn("2024: 53,8 − 84,5 = −30,7", self.r[26].cifra)
        self.assertIn("pe 2023–2025, −7,5 mil.; dividende 193,6 mil. plătite", self.r[26].cifra)
        self.assertEqual([self.r[k].punct for k in (25, 26, 27, 30, 31, 32)], [-2, -2, -1, -1, -1, -1])

    def test_pe_fwd_pe_grup(self):
        # bugetul consolidat din agregatorul brokerului = nota AGOA: 43,5 mil.; P/E FWD 47,34
        from datetime import date
        from decimal import Decimal
        from mymoneylab import bugete
        b = bugete.al_anului(bugete.incarca(), "AQ", date(2026, 12, 3))
        self.assertEqual(b.profit_net, Decimal(43500666))
        self.assertEqual(round(float(bugete.pe_anticipat(Decimal("2059204118"), b)), 2), 47.34)

    def test_trimestrele(self):
        # trimestrul III 2026: −16.775.977 − (−21.092.608) = +4,3 mil., după pierderea din trimestrul II
        from mymoneylab import trimestre
        tr, baza, _, fata = trimestre.pe_fisa("AQ")
        t3 = next(t for t in tr if (t.an, t.t) == (2026, 3))
        self.assertEqual((baza, round(float(t3.profit) / 1e6, 1), fata.luni), ("grupul", 4.3, 9))

    def test_macro_pe_firma(self):
        # toate rândurile o ating: petrolul prin combustibil, cursul prin creditele în euro, PIB-ul prin consum
        from mymoneylab import macro_titlu as mt
        self.assertEqual(mt.diferite("AQ"), ())
        self.assertEqual(mt.maxim("AQ"), 22)


class TTS(unittest.TestCase):
    """Fișa TTS (3.12.2026, un document de lucru privat): Transport Trade Services, logistica de pe
    Dunăre și din portul Constanța, pe grup (tipul C); grupul trece din pierdere (−13,1 mil.) în profit (64,2 mil.) pe 12
    luni la 30.09.2026. Hotărârile autorului (3.12.2026): rândul 3 pe 12 luni (pe anul 2025, cu pierdere înainte de
    impozit, formula dă +3.655%, deci −2); rândul 12, Canopus, +1. Bugetul (8, 9) pe compania singură, ca la AQ.
    Intrările, cele din ziua fișei (capitalizarea bvb.ro din 3.12.2026, 1.422,0 mil.; vecinii SOCP și OIL)."""
    def setUp(self):
        cap = 1422.0
        pe, pbv = cap / 64.215489, cap / 938.523543
        i = fs.Intrari("2026-12-03", pe, pbv, "fișa", 0.95, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("SOCP", 14.02), ("OIL", 13.99)), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("TTS", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (3, 44))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 10])

    def test_profitul(self):
        # din pierdere în profit: +588,6%; rândul 3 pe 12 luni, −88,9% (banii depășesc profitul); 4 din 5 ani peste 1
        self.assertIn("64,2 mil. pe 12 luni la 30.09.2026 (−12,2 + 70,2 + 6,2), față de −13,1", self.r[1].cifra)
        self.assertIn("−69,0 / 77,6 mil. = −88,9%", self.r[3].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7, 28, 29)], [3, 1, 2, 1, 0, 0, 1])

    def test_bugetul_pe_companie(self):
        # bugetul față de bugetul de anul trecut (nu față de realizat): 33,1 față de 59,8 mil.; anticipat 33,1 × 0,48
        self.assertIn("33,1 față de 59,8 mil.: −44,5%", self.r[8].cifra)
        self.assertIn("33,1 × 0,48 = 16,0 mil., față de 28,9 pe 2025", self.r[9].cifra)
        self.assertEqual((self.r[8].punct, self.r[9].punct, self.r[12].punct), (-2, -3, 1))

    def test_pretul(self):
        # E/P 0,68 din Fidelis: 0; P/E 2,63 × mediana 8,41 (4 ani cu profit): −2; P/BV 1,36 ×: 0; EV/EBITDA 9,26: 0;
        # față de SOCP și OIL, +58,1%: −1
        self.assertIn("22,14 / 8,41 (mediana 2021–2025, 4 ani cu profit din 5", self.r[14].cifra)
        self.assertEqual([self.r[k].punct for k in (13, 14, 15, 16, 17)], [0, -2, 0, 0, -1])

    def test_datoriile(self):
        # 18: 0,27; 19: 9,87; 20: 0,29; 21: 2,35; 22: 5,65; 23: fără rating; 24: 84,4% în euro, fără acoperire
        n = fs.numere("TTS", self.i)
        self.assertEqual((n["datorii_ebitda"], round(n["ev_ebitda"], 2), round(n["roe"], 2)), (0.27, 9.26, 6.84))
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [2, 1, 1, 1, 1, 0, -1])

    def test_dividendul_si_numerarul(self):
        # pe 2023–2025, numerarul liber după filiale +8,8 mil. (Decirom în 2023), sub dividendele de 129,2: 0
        self.assertIn("2023: 120,9 − 132,9 = −12,0", self.r[26].cifra)
        self.assertIn("pe 2023–2025, 8,8 mil.; dividende 129,2 mil. plătite", self.r[26].cifra)
        self.assertEqual([self.r[k].punct for k in (25, 26, 27, 30, 31, 32)], [-2, 0, -1, 0, 0, 0])

    def test_pe_fwd_pe_grup(self):
        # bugetul consolidat (profitul total, cu minoritarii) din agregatorul brokerului = BVC 2026, p. 10: 45,3 mil.
        from datetime import date
        from decimal import Decimal
        from mymoneylab import bugete
        b = bugete.al_anului(bugete.incarca(), "TTS", date(2026, 12, 3))
        self.assertEqual(b.profit_net, Decimal(45289923))
        self.assertEqual(round(float(bugete.pe_anticipat(Decimal("1422000000"), b)), 2), 31.4)

    def test_trimestrele(self):
        # trimestrul III 2026: 70.226.592 − 4.363.353 = +65,9 mil.
        from mymoneylab import trimestre
        tr, baza, _, fata = trimestre.pe_fisa("TTS")
        t3 = next(t for t in tr if (t.an, t.t) == (2026, 3))
        self.assertEqual((baza, round(float(t3.profit) / 1e6, 1), fata.luni), ("grupul", 65.9, 9))

    def test_macro_pe_firma(self):
        # toate rândurile o ating: motorina flotei, creditele în euro, fondurile UE pe Dunăre și în porturi
        from mymoneylab import macro_titlu as mt
        self.assertEqual(mt.diferite("TTS"), ())
        self.assertEqual(mt.maxim("TTS"), 22)

    def test_stirile(self):
        # „TTS” ca vorbă întreagă prinde titlul din 2.12.2026 („TTS – profit de cinci ori mai mare”)
        from datetime import date
        stiri = {"zile": [{"zi": "2026-12-02", "companii": ["TTS – profit de cinci ori mai mare"]},
                          {"zi": "2026-12-01", "companii": ["Nuttsy SA – contract nou"]}]}
        rez = fs.stiri_firma("TTS", date(2026, 12, 3), stiri, 30)
        self.assertEqual([(z.isoformat(), rr) for z, _, rr in rez], [("2026-12-02", (1, 13, 14, 28, 29))])


class EAI(unittest.TestCase):
    """Fișa EAI (4.12.2026, un document de lucru privat): Electro-Alfa International, echipamente electrice și
    lucrări EPC, pe grup (tipul C); listată pe 3.03.2026, deci fără 9 luni 2024 și fără `istoric`. Hotărârile autorului
    (4.12.2026): rândurile 1, 2 și 29 pe 12 luni la 30.06 („a”, `crestere_la`); împrumuturile la firmele acționarului
    majoritar și la asociat, la filiale (26: 0; 30: −1); 12 și 27 necitite. Intrările, cele din ziua fișei
    (capitalizarea bvb.ro din 3.12.2026, 2.881,0 mil.; vecinii SMTL și ELMA, cu P/E-ul aplicației)."""
    def setUp(self):
        cap = 2880.957011
        pe, pbv = cap / 122.887155, cap / 781.525706
        i = fs.Intrari("2026-12-03", pe, pbv, "fișa", 1.37, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("SMTL", 29.68), ("ELMA", 146.60)), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("EAI", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        # 8, 9: fără buget public pe 2025; 12, 27: hotărârea autorului; 14, 15: niciun an la bursă
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (2, 34))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 8, 9, 10, 12, 14, 15, 27])

    def test_cresterea_la_30_iunie(self):
        # fără 9 luni 2024: 12 luni la 30.06.2026 față de 30.06.2025 (+62,1%, +30,7%, +1,88 puncte); ROE-ul pe 30.09
        self.assertIn("102,1 mil. pe 12 luni la 30.06.2026 (99,9 + 28,2 − 25,9), față de 63,0 la 30.06.2025 "
                      "(57,4 + 25,9 − 20,3): +62,1%", self.r[1].cifra)
        self.assertIn("887,5 mil. față de 678,9: +30,7%", self.r[2].cifra)
        self.assertIn("12,9% la 30.06.2026 (114,0 / 887,5), față de 11,0% la 30.06.2025", self.r[29].cifra)
        for k in (1, 2, 29):
            self.assertIn("9 luni 2024 nu sunt publice", self.r[k].cifra)
            self.assertEqual(self.r[k].zi, "30.06.2026")
        self.assertIn("122,9 / 781,5 = 15,72% pe 12 luni la 30.09.2026", self.r[28].cifra)
        self.assertEqual(self.r[28].zi, "30.09.2026")
        n = fs.numere("EAI", self.i)
        self.assertEqual((n["zi"], n["zi_crestere"], round(n["crestere_profit"], 1)), ("2026-09-30", "2026-06-30", 62.1))

    def test_fara_crestere_la_perioadele_ar_lipsi(self):
        # fără cheie, codul cere 9 luni 2024: rândurile din perioade ies necitite (golurile), nu o cifră greșită
        c = {k: v for k, v in fs.CIFRE["EAI"].items() if k != "crestere_la"}
        _, lipsa = fs._completat(c)
        self.assertTrue({1, 2, 28, 29} <= lipsa)

    def test_cifrele_din_raport(self):
        # P/E 23,44, P/BV 3,69, EV/EBITDA 17,36, numerar net (−2,53 × EBITDA), ROE 15,72%, la 30.09.2026
        n = fs.numere("EAI", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 2)), (23.44, 3.69, 17.36, -2.53, 15.72))
        self.assertIsNone(n["mediana_pbv"])
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7, 28, 29)], [3, 1, -2, 0, -1, 2, 0])

    def test_pretul_si_vecinii(self):
        # E/P 4,27% față de 6,60%: −1; EV/EBITDA peste 12: −1; sub SMTL și ELMA: +1 (numai cu SMTL, −21,0%: tot +1)
        self.assertIn("SMTL (29,68) și ELMA (146,60), 88,14: −73,4%", self.r[17].cifra)
        self.assertEqual([self.r[k].punct for k in (13, 16, 17)], [-1, -1, 1])

    def test_datoriile(self):
        # 18: numerar net (+2); 19: 38,81; 20: 0,53; 21: 2,84; 22: 6,32; 23: fără rating; 24: 99,7% în euro
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [2, 1, 0, 1, 1, 0, -1])

    def test_dividendul_si_imprumuturile(self):
        # hotărârea autorului: împrumuturile la părțile afiliate intră la filiale; pe 2023–2025, +17,1 mil., sub 27,4
        self.assertIn("2024: 1,2 − 14,7 = −13,5", self.r[26].cifra)
        self.assertIn("pe 2023–2025, 17,1 mil.; dividende 27,4 mil. plătite", self.r[26].cifra)
        self.assertEqual([self.r[k].punct for k in (25, 26, 30, 31, 32)], [-2, 0, -1, -1, 0])

    def test_pe_fwd_din_profitul_brut(self):
        # bugetul aprobat de AGOA (29.05.2026), pe grup: profitul brut 111 mil. × 0,84 = 93,24 mil.; P/E FWD 30,90
        from datetime import date
        from decimal import Decimal
        from mymoneylab import bugete
        b = bugete.al_anului(bugete.incarca(), "EAI", date(2026, 12, 3))
        self.assertEqual((b.profit_net, b.baza), (Decimal(93240000), "grupul"))
        self.assertEqual(round(float(bugete.pe_anticipat(Decimal("2880957011"), b)), 2), 30.9)

    def test_trimestrele(self):
        # trimestrul III 2026: 63.547.457 − 28.163.194 = 35,4 mil.; 2024 fără trimestre (3 și 9 luni nepublice)
        from mymoneylab import trimestre
        tr, baza, _, fata = trimestre.pe_fisa("EAI")
        t3 = next(t for t in tr if (t.an, t.t) == (2026, 3))
        self.assertEqual((baza, round(float(t3.profit) / 1e6, 1), fata.luni), ("grupul", 35.4, 9))
        self.assertNotIn(2024, {t.an for t in tr if t.t in (3, 4)})

    def test_macro_pe_firma(self):
        # toate rândurile o ating: banii publici și Fondul pentru Modernizare, creditele în euro, exportul
        from mymoneylab import macro_titlu as mt
        self.assertEqual(mt.diferite("EAI"), ())
        self.assertEqual(mt.maxim("EAI"), 22)

    def test_stirile(self):
        # „Electro-Alfa” prinde cele două titluri din „La Prima Oră” (23 și 27.11.2026)
        from datetime import date
        stiri = {"zile": [{"zi": "2026-11-27", "companii": ["Electro-Alfa – pastreaza bugetul"]},
                          {"zi": "2026-11-23", "companii": ["Electro-Alfa – profit in crestere sustinut de exporturi"]},
                          {"zi": "2026-11-20", "companii": ["Alfa Bank – rezultate"]}]}
        rez = fs.stiri_firma("EAI", date(2026, 12, 4), stiri, 30)
        self.assertEqual([(z.isoformat(), rr) for z, _, rr in rez],
                         [("2026-11-27", (8, 9)), ("2026-11-23", (1, 13, 14, 28, 29))])


class ATB(unittest.TestCase):
    """Fișa ATB (4.12.2026, un document de lucru privat): Antibiotice, medicamente generice, numai individual
    (tipul I, compania singură peste tot), cu statul acționar majoritar. Hotărârea autorului (4.12.2026): bugetul pe
    2026 rectificat (AGOA 29.10.2026: profitul net 11 mii lei) la rândurile 8–9 și la P/E FWD; rândul 8 pe brut (netul
    bugetat pe 2025 necitit). Intrările, cele din ziua fișei (capitalizarea bvb.ro din 3.12.2026, 1.174,8 mil.; vecinul
    RPH, cu P/E-ul aplicației)."""
    def setUp(self):
        cap = 1174.84157
        pe, pbv = cap / 9.378548, cap / 904.83402
        i = fs.Intrari("2026-12-03", pe, pbv, "fișa", 2.04, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("RPH", 12.43),), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("ATB", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (-21, 43))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 10, 12])

    def test_profitul_prabusit(self):
        # 12 luni la 30.09.2026 față de 30.09.2025 (9 luni 2024 există: fără `crestere_la`): −83,5%, −2,5%, −6,75 puncte
        self.assertNotIn("crestere_la", fs.CIFRE["ATB"])
        self.assertIn("9,4 mil. pe 12 luni la 30.09.2026 (51,8 + 0,2 − 42,6), față de 56,9 la 30.09.2025 "
                      "(102,2 + 42,6 − 87,9): −83,5%", self.r[1].cifra)
        self.assertIn("621,2 mil. față de 637,3: −2,5%", self.r[2].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7, 28, 29)], [-3, -1, 2, 1, -1, -2, -1])

    def test_cifrele_din_raport(self):
        # P/E 125,27, P/BV 1,30, EV/EBITDA 17,77, datoria netă 3,97 × EBITDA, ROE 1,04%; medianele 11,52 și 0,77
        n = fs.numere("ATB", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 2)), (125.27, 1.3, 17.77, 3.97, 1.04))
        self.assertIn("125,27 / 11,52 (mediana 2016–2025, compania singură", self.r[14].cifra)
        self.assertEqual([self.r[k].punct for k in (13, 14, 15, 16, 17)], [-3, -2, -1, -1, -1])

    def test_bugetul_rectificat_pe_brut(self):
        # 4,872 față de 115,128 mil. (brut): −95,8%; × 0,52 (2025, pe brut) față de 60,1 brut realizat: −95,8%
        self.assertIn("4,9 față de 115,1 mil.: −95,8%", self.r[8].cifra)
        self.assertIn("4,9 × 0,52 = 2,5 mil., față de 60,1 pe 2025", self.r[9].cifra)
        self.assertEqual((self.r[8].punct, self.r[9].punct), (-2, -3))

    def test_pe_fwd_rectificat_si_initial(self):
        # după 29.10.2026, bugetul rectificat (11 mii lei): ~106.804; înainte, cel inițial (61,287 mil.): 19,17
        from datetime import date
        from decimal import Decimal
        from mymoneylab import bugete
        b = bugete.incarca()
        cap = Decimal("1174841570")
        acum, iunie = bugete.al_anului(b, "ATB", date(2026, 12, 3)), bugete.al_anului(b, "ATB", date(2026, 6, 1))
        self.assertEqual((acum.profit_net, iunie.profit_net), (Decimal(11000), Decimal(61287000)))
        self.assertEqual(round(float(bugete.pe_anticipat(cap, acum))), 106804)
        self.assertEqual(round(float(bugete.pe_anticipat(cap, iunie)), 2), 19.17)

    def test_datoriile(self):
        # 18: 3,97 (−1); 19: 5,14; 20: 0,65; 21: 1,62; 22: 3,04; 23: fără rating; 24: 57,7% în euro
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [-1, 1, 0, 1, 1, 0, -1])

    def test_dividendul_peste_puterea_firmei(self):
        # numerarul liber pe 2023–2025, −66,8 mil., față de 69,5 plătite: −2; statul a cerut 90% pe 2025: −1
        self.assertIn("pe 2023–2025, −66,8 mil.; dividende 69,5 mil. plătite", self.r[26].cifra)
        self.assertIn("24,0 față de 24,9 mil. (2022–2024)", self.r[27].cifra)
        self.assertEqual([self.r[k].punct for k in (25, 26, 27, 30, 31, 32)], [-1, -2, 0, -1, 0, 0])

    def test_trimestrele(self):
        # trimestrul III 2026: 246.298 − 15.486.690 = −15,2 mil. (pierdere pe trimestru); compania singură
        from mymoneylab import trimestre
        tr, baza, _, _ = trimestre.pe_fisa("ATB")
        t3 = next(t for t in tr if (t.an, t.t) == (2026, 3))
        self.assertEqual((baza, round(float(t3.profit) / 1e6, 1)), ("compania singură", -15.2))

    def test_macro_pe_firma(self):
        # toate rândurile o ating: statul acționar și plătitor, creditele în euro, exportul
        from mymoneylab import macro_titlu as mt
        self.assertEqual(mt.diferite("ATB"), ())
        self.assertEqual(mt.maxim("ATB"), 22)

    def test_stirile(self):
        # „Antibiotice” prinde titlul din „La Prima Oră”; „atb” numai pe cuvânt întreg
        from datetime import date
        stiri = {"zile": [{"zi": "2026-11-27", "companii": ["Antibiotice – profit aproape zero"]},
                          {"zi": "2026-11-26", "companii": ["Patbox – rezultate"]}]}
        rez = fs.stiri_firma("ATB", date(2026, 12, 4), stiri, 30)
        self.assertEqual([z.isoformat() for z, _, _ in rez], ["2026-11-27"])


class BVB(unittest.TestCase):
    """Fișa BVB (4.12.2026, un document de lucru privat): bursa însăși, pe grup (tipul C, profitul și
    capitalurile acționarilor BVB), compania singură la 8–9, 26 și 30. Hotărârile autorului (4.12.2026): fără vecini
    (17 necitit), rândul 9 necitit ca la TEL, rândul 7 0. Intrările, cele din ziua fișei (capitalizarea bvb.ro,
    82,40 × 10.195.423 = 840,1 mil.; dividendul 1,49% pe bvb.ro)."""
    def setUp(self):
        cap = 840.102855
        pe, pbv = cap / 32.473851, cap / 182.807657
        i = fs.Intrari("2026-12-04", pe, pbv, "fișa", 1.49, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe, (), "fișa",
                       cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("BVB", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        # rândul 27, −1 (autorul, 4.12.2026, „b”: 2024 fără plată intră cu zero, față de media 2021–2023); era +1: +12
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (10, 40))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 9, 10, 17])
        self.assertEqual((self.r[27].punct, self.r[27].cifra), (-1, "0,0 față de 10,2 mil. (2021–2023): −100,00%"))

    def test_profitul_triplat(self):
        # 12 luni la 30.09.2026 față de 30.09.2025 (9 luni 2024 există: fără `crestere_la`): +208,3%, +44,7%, +21,9 puncte
        self.assertNotIn("crestere_la", fs.CIFRE["BVB"])
        self.assertIn("32,5 mil. pe 12 luni la 30.09.2026 (11,9 + 28,7 − 8,1), față de 10,5 la 30.09.2025 "
                      "(13,1 + 8,1 − 10,7): +208,3%", self.r[1].cifra)
        self.assertIn("115,4 mil. față de 79,7: +44,7%", self.r[2].cifra)
        self.assertIn("27,3% la 30.09.2026 (31,5 / 115,4), față de 5,4%", self.r[29].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7, 28, 29)], [3, 1, 2, 1, 0, 2, 1])

    def test_retratarea_numai_de_prezentare(self):
        # rândul 7: 0, hotărârea autorului; retratarea din raportul anual 2024 n-a schimbat profitul și capitalurile
        self.assertIn("Hotărârea autorului (4.12.2026): 0", self.r[7].cifra)

    def test_pretul_pe_grup(self):
        # P/E 25,87, P/BV 4,60, EV/EBITDA 18,69 (cu interesele fără control), numerar net 1,22 × EBITDA, ROE 17,76%
        n = fs.numere("BVB", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 2)), (25.87, 4.6, 18.69, -1.22, 17.76))
        self.assertIn("+ 61,1 interesele fără control", self.r[16].cifra)
        self.assertEqual([self.r[k].punct for k in (13, 14, 15, 16)], [-1, 0, -1, -1])

    def test_fara_vecini_si_rand_9_necitit(self):
        self.assertEqual(fs.VECINI["BVB"], ())
        self.assertIn("singura bursă listată la București", self.r[17].cifra)
        self.assertIn("Necitit, ca la TEL", self.r[9].cifra)
        self.assertIn("18,1 față de 9,8 mil.: +85,4%", self.r[8].cifra)
        self.assertEqual(self.r[8].punct, 2)

    def test_pe_fwd_pe_bugetul_companiei(self):
        # 840.102.855 / 18.112.000 = 46,38; bugetul din documentul AGA, aprobat pe 29.04.2026
        from datetime import date
        from decimal import Decimal
        from mymoneylab import bugete
        x = bugete.al_anului(bugete.incarca(), "BVB", date(2026, 12, 4))
        self.assertEqual((x.profit_net, x.baza), (Decimal(18112000), "compania singură"))
        self.assertEqual(round(float(bugete.pe_anticipat(Decimal("840102855"), x)), 2), 46.38)

    def test_datoriile(self):
        # 18: numerar net (+2); 19: 30,36; 20: 0,28; 21: 4,03; 22: 8,12; 23: fără rating; 24: niciun credit
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [2, 1, 1, 1, 1, 0, 0])

    def test_dividendul_si_actionarii(self):
        # 26: +5,6 mil. numerar liber pe 3 ani, după filiale (CCP.RO), față de 22,7 plătite: 0; 30: fără majoritar
        self.assertIn("pe 2023–2025, 5,6 mil.; dividende 22,7 mil. plătite", self.r[26].cifra)
        self.assertIn("n-are acționar majoritar", self.r[30].cifra)
        self.assertEqual([self.r[k].punct for k in (25, 26, 30, 31, 32)], [-2, 0, 0, 0, -1])

    def test_trimestrele(self):
        # trimestrul III 2026: 28.748.143 − 14.481.474 = 14,3 mil.; grupul
        from mymoneylab import trimestre
        tr, baza, _, _ = trimestre.pe_fisa("BVB")
        t3 = next(t for t in tr if (t.an, t.t) == (2026, 3))
        self.assertEqual((baza, round(float(t3.profit) / 1e6, 1)), ("grupul", 14.3))

    def test_macro_pe_firma(self):
        # bursa însăși: tot ce mișcă piața o atinge, deci toate rândurile „la fel”
        from mymoneylab import macro_titlu as mt
        self.assertEqual(mt.diferite("BVB"), ())
        self.assertEqual(mt.maxim("BVB"), 22)

    def test_stirile(self):
        # numai numele lung: „bvb” ar prinde orice știre de piață („… la BVB”)
        from datetime import date
        stiri = {"zile": [{"zi": "2026-11-18", "companii": ["Bursa de Valori Bucuresti – rezultate record la noua luni"]},
                          {"zi": "2026-11-17", "companii": ["Aquila – noi tinte de venituri dupa cinci ani la bursa"]},
                          {"zi": "2026-11-16", "companii": ["Electro-Alfa – prima zi la BVB"]}]}
        rez = fs.stiri_firma("BVB", date(2026, 12, 4), stiri, 30)
        self.assertEqual([z.isoformat() for z, _, _ in rez], ["2026-11-18"])


class SFG(unittest.TestCase):
    """Fișa SFG (4.12.2026, un document de lucru privat): restaurantele KFC, pe grup (tipul C, profitul și
    capitalurile acționarilor SFG), și la 8–9 (bugetul se aprobă numai pe grup, ca la ONE); compania singură la 26 și
    30. Hotărârea autorului (4.12.2026): vecinii AQ, CFH și WINE. Intrările, cele din ziua fișei (capitalizarea bvb.ro,
    31,80 × 38.673.462 = 1.229,8 mil.; dividendul 6,26% pe bvb.ro; P/E-urile vecinilor din aplicație, AQ fără P/E)."""
    def setUp(self):
        cap = 1229.816092
        pe, pbv = cap / 47.802, cap / 106.124
        i = fs.Intrari("2026-12-04", pe, pbv, "fișa", 6.26, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("CFH", 24.49), ("WINE", 16.14)), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("SFG", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (-7, 43))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 10, 12])
        self.assertIn("rândul nu se aplică", self.r[11].cifra)          # prețurile nu le aprobă o autoritate

    def test_profitul_scade(self):
        # 12 luni la 30.09.2026 față de 30.09.2025: −16,9%; vânzările +1,8%, sub inflație; marja −0,3 puncte
        self.assertNotIn("crestere_la", fs.CIFRE["SFG"])
        self.assertIn("47,8 mil. pe 12 luni la 30.09.2026 (56,3 + 22,6 − 31,2), față de 57,5 la 30.09.2025 "
                      "(96,8 + 31,2 − 70,4): −16,9%", self.r[1].cifra)
        self.assertIn("1.583,7 mil. față de 1.556,0: +1,8%", self.r[2].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7, 28, 29)], [-2, -1, 2, 1, 0, 2, 0])

    def test_bugetul_grupului(self):
        # 72,7 față de 105,2 (−30,9%): −2; × 0,6835 (2025) = 49,7 față de 71,9 realizat: −3; estimarea revizuită a
        # conducerii (22.09.2026) nu e buget aprobat
        self.assertIn("72,7 față de 105,2 mil.: −30,9%", self.r[8].cifra)
        self.assertIn("72,7 × 0,68 = 49,7 mil., față de 71,9 pe 2025: −30,9%", self.r[9].cifra)
        self.assertEqual((self.r[8].punct, self.r[9].punct), (-2, -3))
        self.assertIn("grupul", fs.BAZA["SFG"][8])
        self.assertIn("22.09.2026", self.r[8].sursa)

    def test_pretul_si_vecinii(self):
        # P/E 25,73, P/BV 11,59 (prima de capital −518,3 mil.), EV/EBITDA 7,11 cu leasingul, ROE 45,04%
        n = fs.numere("SFG", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 2)), (25.73, 11.59, 7.11, 1.87, 45.04))
        self.assertEqual(fs.VECINI["SFG"], ("AQ", "CFH", "WINE"))
        self.assertIn("20,31: +26,6%", self.r[17].cifra)
        self.assertIn("8 ani cu profit din 9", self.r[14].cifra)
        self.assertEqual([self.r[k].punct for k in (13, 14, 15, 16, 17)], [-1, 0, -1, 0, -1])

    def test_datoriile_cu_leasingul(self):
        # 18: 1,87 ani; 19: 4,68; 20: 6,04; 21: 0,34; 22: −0,26; 23: fără rating; 24: toate creditele în euro
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [0, 0, -1, -1, -1, 0, -1])
        self.assertIn("prima de capital negativă", self.r[20].cifra)

    def test_dividendul_si_actionarii(self):
        # 26: 245,1 numerar liber pe 3 ani față de 222,4 plătite: +2; 27: +10,51%, din date; 31: 3,00%;
        # 32: Wellkept (RC 18 și 21/2026, citite pe imagine) și iulie 2026: net +16,06 mil.
        self.assertIn("pe 2023–2025, 245,1 mil.; dividende 222,4 mil. plătite", self.r[26].cifra)
        self.assertEqual(self.r[27].cifra, "77,0 față de 69,7 mil. (2022–2024): +10,51%")
        self.assertIn("net +16.055.676 lei", self.r[32].cifra)
        self.assertEqual([self.r[k].punct for k in (25, 26, 27, 30, 31, 32)], [0, 2, 1, 0, -1, 1])

    def test_trimestrele(self):
        # trimestrul III 2026: 22.630 − 6.955 = 15,7 mil.; grupul
        from mymoneylab import trimestre
        tr, baza, _, _ = trimestre.pe_fisa("SFG")
        t3 = next(t for t in tr if (t.an, t.t) == (2026, 3))
        self.assertEqual((baza, round(float(t3.profit) / 1e6, 1)), ("grupul", 15.7))

    def test_macro_pe_firma(self):
        # consumul din România: toate rândurile „la fel”
        from mymoneylab import macro_titlu as mt
        self.assertEqual(mt.diferite("SFG"), ())
        self.assertEqual(mt.maxim("SFG"), 22)

    def test_stirile(self):
        # „sphera” prinde titlul din 2.12.2026; „kfc” ar prinde și știri despre alte țări
        from datetime import date
        stiri = {"zile": [{"zi": "2026-12-02", "companii": ["Sphera – revine pe crestere in T3"]},
                          {"zi": "2026-11-30", "companii": ["KFC deschide in Polonia"]}]}
        rez = fs.stiri_firma("SFG", date(2026, 12, 4), stiri, 30)
        self.assertEqual([z.isoformat() for z, _, _ in rez], ["2026-12-02"])

class AROBS(unittest.TestCase):
    """Fișa AROBS (4.12.2026, un document de lucru privat): software, pe grup (tipul C, profitul și
    capitalurile acționarilor AROBS), și la 8–9 (bugetul se aprobă numai pe grup, ca la ONE și SFG); compania singură la
    26 și 30, fără dividend (ca la M). Hotărârea autorului (4.12.2026): vecinul SAFE. Intrările, cele din ziua fișei
    (capitalizarea bvb.ro, 0,742 × 1.103.100.493 = 818,5 mil.; niciun dividend; P/E-ul SAFE din aplicație)."""
    def setUp(self):
        cap = 818.500566
        pe, pbv = cap / 47.335542, cap / 535.559639
        i = fs.Intrari("2026-12-04", pe, pbv, "fișa", 0.0, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("SAFE", 10.34),), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("AROBS", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (9, 40))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 10, 12, 26, 27])
        self.assertIn("rândul nu se aplică", self.r[11].cifra)          # prețurile software-ului nu le aprobă nimeni
        self.assertIn("august 2023", self.r[10].cifra)                  # rapoartele analiștilor, vechi

    def test_profitul_aproape_dublu(self):
        # 12 luni la 30.09.2026 față de 30.09.2025: +98,0%; veniturile +31,1%; marja +0,75 puncte (sub 2)
        self.assertIn("47,3 mil. pe 12 luni la 30.09.2026 (30,3 + 35,8 − 18,7), față de 23,9 la 30.09.2025 "
                      "(21,0 + 18,7 − 15,8): +98,0%", self.r[1].cifra)
        self.assertIn("572,5 mil. față de 436,6: +31,1%", self.r[2].cifra)
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7, 28, 29)], [3, 1, 2, 1, 0, 1, 0])

    def test_bugetul_grupului(self):
        # 35,0 față de 37,0 (−5,4%): 0; × 0,52 (2024, anul slab) = 18,2 față de 30,8 realizat: −3, deși profitul pe 9
        # luni a trecut deja de buget
        self.assertIn("35,0 față de 37,0 mil.: −5,4%", self.r[8].cifra)
        self.assertIn("35,0 × 0,52 = 18,2 mil., față de 30,8 pe 2025: −40,9%", self.r[9].cifra)
        self.assertEqual((self.r[8].punct, self.r[9].punct), (0, -3))
        self.assertIn("grupul", fs.BAZA["AROBS"][8])

    def test_pretul_si_vecinul(self):
        # P/E 17,29, P/BV 1,53, EV/EBITDA 7,86 cu numerarul net, ROE 8,84%; SAFE 10,34: +67,2%
        n = fs.numere("AROBS", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 2)), (17.29, 1.53, 7.86, -1.92, 8.84))
        self.assertEqual(fs.VECINI["AROBS"], ("SAFE",))
        self.assertIn("10,34: +67,2%", self.r[17].cifra)
        self.assertIn("mediana 2021–2025", self.r[14].cifra)
        self.assertEqual([self.r[k].punct for k in (13, 14, 15, 16, 17)], [1, 1, 1, 0, -1])

    def test_datoriile_mici(self):
        # 18: numerar net, −1,92 ani; 19: 26,06; 20: 0,36; 21: 2,94; 22: 6,48; 23: fără rating; 24: creditele în euro
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [2, 1, 1, 1, 1, 0, -1])

    def test_fara_dividend_si_conducerea_vinde(self):
        # 25: niciun dividend, −2; 26, 27: necitite, fără dividend (ca la M); 30: nimeni n-a cerut dividend; 31: 16,99%;
        # 32: RC 15 și 60/2026, citite pe imagine, plus RC 51/2026: 13 vânzări, net −3,91 mil.
        self.assertIn("fără dividend", self.r[26].cifra)
        self.assertIn("13 vânzări, net −3.913.832 lei", self.r[32].cifra)
        self.assertEqual([self.r[k].punct for k in (25, 26, 27, 30, 31, 32)], [-2, 0, 0, 0, 0, -1])

    def test_conducerea_citita_pe_imagine(self):
        # RC 15/2026: formularul scrie „26 Martie 2023”, ziua e 26.03.2026; RC 19, 33, 58: transferuri gratuite
        from mymoneylab import conducerea
        rc15 = conducerea.CITITE_PE_IMAGINE[
            "https://bvb.ro/infocont/infocont26/AROBS_20260330164239_AROBS-Raport-curent-15-2026-RO.pdf"]
        self.assertEqual([(t["fel"], t["pret"], t["volum"], t["zi"]) for t in rc15],
                         [("vânzare", 0.68, 1399753.0, "2026-03-26")])
        rc58 = conducerea.CITITE_PE_IMAGINE[
            "https://bvb.ro/infocont/infocont26/AROBS_20261016113938_AROBS-Raport-curent-58-2026-RO.pdf"]
        self.assertEqual({t["fel"] for t in rc58}, {conducerea.NU_INTRA})

    def test_trimestrele(self):
        # trimestrul III 2026: 35,75 − 22,59 = 13,2 mil.; grupul
        from mymoneylab import trimestre
        tr, baza, _, _ = trimestre.pe_fisa("AROBS")
        t3 = next(t for t in tr if (t.an, t.t) == (2026, 3))
        self.assertEqual((baza, round(float(t3.profit) / 1e6, 1)), ("grupul", 13.2))

    def test_forecastul_f2_judecat(self):
        # profitul pe 9 luni 2026, 35,75 mil., peste cel pe 9 luni 2025, 18,74
        from mymoneylab import forecast_rezultate as fr, rezultate_la_zi as rz
        self.assertTrue(fr.judeca("AROBS", rz.incarca()))

    def test_macro_pe_firma(self):
        # veniturile în valută: leul față de euro „nu o atinge” (un leu mai slab o ajută); restul „la fel”
        from mymoneylab import macro_titlu as mt
        self.assertEqual([r.ce for r in mt.TITLURI["AROBS"] if r.cum == mt.ZERO], ["leul față de euro (cursul BNR)"])
        self.assertEqual(mt.maxim("AROBS"), 21)

    def test_stirile(self):
        from datetime import date
        stiri = {"zile": [{"zi": "2026-12-01", "companii": ["AROBS – contract nou cu APIA"]},
                          {"zi": "2026-11-30", "companii": ["Bittnet – rezultate T3"]}]}
        rez = fs.stiri_firma("AROBS", date(2026, 12, 4), stiri, 30)
        self.assertEqual([z.isoformat() for z, _, _ in rez], ["2026-12-01"])


class IMP(unittest.TestCase):
    """Fișa IMP (5.12.2026, un document de lucru privat): dezvoltator imobiliar, pe grup (tipul C, profitul și
    capitalurile acționarilor IMP), și la 8–9 (bugetul se aprobă numai pe grup, în euro, fără reevaluări); compania
    singură la 26 și 30, fără dividend din 2020. Hotărârea autorului (5.12.2026): vecinul ONE. Intrările, cele din ziua
    fișei (capitalizarea bvb.ro, 3,69 × 118.247.071 = 436,3 mil.; randamentul bvb.ro 2,46%, „pe 2019”; P/E-ul ONE din
    aplicație)."""
    def setUp(self):
        cap = 436.331692
        pe, pbv = cap / 20.249, cap / 1031.006
        i = fs.Intrari("2026-12-05", pe, pbv, "fișa", 2.46, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe,
                       (("ONE", 34.07),), "fișa", cap, "bvb.ro")
        self.i, self.rr = i, fs.randuri("IMP", i)
        self.r = {r.nr: r for r in self.rr}

    def test_scorul_si_necititele(self):
        self.assertEqual((fs.scor(self.rr), fs.maxim(self.rr)), (-13, 40))
        self.assertEqual([r.nr for r in self.rr if r.necitit], [5, 6, 10, 12, 26, 27])
        self.assertIn("rândul nu se aplică", self.r[11].cifra)          # prețurile apartamentelor nu le aprobă nimeni
        self.assertIn("Cartierul Teilor", self.r[12].cifra)             # candidații, pe rând

    def test_profitul_prabusit(self):
        # 12 luni la 30.09.2026 față de 30.09.2025: −84,9% (9 luni 2024, −20,93, nu cifra semestrului din T3 2025);
        # veniturile −51,5%, sub inflație; marja −14,9 puncte
        self.assertIn("20,2 mil. pe 12 luni la 30.09.2026 (74,7 + 0,0 − 54,5), față de 134,2 la 30.09.2025 "
                      "(58,7 + 54,5 + 20,9): −84,9%", self.r[1].cifra)
        self.assertIn("218,8 mil. față de 451,0: −51,5%", self.r[2].cifra)
        self.assertIn("= 202,9%", self.r[3].cifra)                       # reevaluările, fără bani
        self.assertEqual([self.r[k].punct for k in (1, 2, 3, 4, 7, 28, 29)], [-3, -1, -2, 0, -1, -2, -1])

    def test_bugetul_in_euro_fara_reevaluari(self):
        # 9,03 față de 18,53 mil. euro (−51,2%): −2; × 0,15 (2025) = 1,4 față de 2,8 realizat: −3
        self.assertIn("9,0 față de 18,5 mil.: −51,2%", self.r[8].cifra)
        self.assertIn("9,0 × 0,15 = 1,4 mil., față de 2,8 pe 2025", self.r[9].cifra)
        self.assertEqual((self.r[8].punct, self.r[9].punct), (-2, -3))
        self.assertIn("în euro", fs.BAZA["IMP"][8])

    def test_pretul_si_vecinul(self):
        # P/E 21,55, P/BV 0,42, EV/EBITDA 11,08 (cu reevaluările în EBITDA), ROE 1,96%; ONE 34,07: −36,8%
        n = fs.numere("IMP", self.i)
        self.assertEqual((round(n["pe"], 2), round(n["pbv"], 2), round(n["ev_ebitda"], 2), n["datorii_ebitda"],
                          round(n["roe"], 2)), (21.55, 0.42, 11.08, 3.47, 1.96))
        self.assertEqual(fs.VECINI["IMP"], ("ONE",))
        self.assertIn("ONE (34,07), 34,07: −36,8%", self.r[17].cifra)
        self.assertIn("mediana 2016–2025", self.r[14].cifra)
        self.assertEqual([self.r[k].punct for k in (13, 14, 15, 16, 17)], [0, -2, 1, 0, 1])

    def test_datoriile(self):
        # 18: 3,47 ani; 19: 4,27; 20: 0,37; 21: 3,04; 22: 5,57; 23: fără rating; 24: 69,8% din credite în euro
        self.assertEqual([self.r[k].punct for k in range(18, 25)], [0, 0, 1, 1, 1, 0, -1])

    def test_dividendul_vechi_si_conducerea_cumpara(self):
        # 25: 2,46% de pe bvb.ro, dividendul pe 2019 (observația pe rând): −1; 26, 27: necitite, fără dividend; 30: nimeni
        # n-a cerut dividend; 31: 18,93%; 32: 12 formulare citite pe imagine, plus FDI Active Dinamic, net +1,70 mil.
        self.assertIn("2,46% brut", self.r[25].cifra)
        self.assertIn("pe 2019", fs.CIFRE["IMP"]["randuri"]["25"]["sursa"])
        self.assertIn("fără dividend", self.r[26].cifra)
        self.assertIn("10 cumpărări, 2 vânzări, net +1.701.434 lei", self.r[32].cifra)
        self.assertEqual([self.r[k].punct for k in (25, 26, 27, 30, 31, 32)], [-1, 0, 0, 0, 0, 1])

    def test_conducerea_citita_pe_imagine(self):
        # volumul în acțiuni peste tot; formularul inițial din 21.09.2026 („47.241,00”, în lei) nu intră: erata îl înlocuiește
        from mymoneylab import conducerea
        pe_imp = {u: tt for u, tt in conducerea.CITITE_PE_IMAGINE.items() if "/IMP_" in u}
        self.assertEqual(len(pe_imp), 12)
        initial = pe_imp["https://bvb.ro/infocont/infocont26/IMP_20260921114228_2026-09-21-Raport-curent-operatiuni-"
                         "Swiss-Capital-SA.pdf"]
        erata = pe_imp["https://bvb.ro/infocont/infocont26/IMP_20260921141250_2026-09-21-Raport-curent-operatiuni-"
                       "Swiss-Capital-SA-erata.pdf"]
        self.assertEqual([t["fel"] for t in initial], [conducerea.NU_INTRA])
        self.assertEqual([(t["fel"], t["pret"], t["volum"]) for t in erata], [("cumpărare", 3.62, 13050.0)])
        self.assertEqual(round(sum((1 if t["fel"] == "cumpărare" else -1) * t["pret"] * t["volum"]
                                   for tt in pe_imp.values() for t in tt if t["fel"] != conducerea.NU_INTRA)),
                         1661130)                                    # fără FDI Active Dinamic (40.304), citit din text

    def test_trimestrele(self):
        # trimestrul III 2026: 0,05 − 5,37 = −5,3 mil.; grupul
        from mymoneylab import trimestre
        tr, baza, _, _ = trimestre.pe_fisa("IMP")
        t3 = next(t for t in tr if (t.an, t.t) == (2026, 3))
        self.assertEqual((baza, round(float(t3.profit) / 1e6, 1)), ("grupul", -5.3))

    def test_forecastul_f2_judecat(self):
        # profitul pe 9 luni 2026, 0,05 mil., sub cel pe 9 luni 2025, 54,5: nu s-a întâmplat
        from mymoneylab import forecast_rezultate as fr, rezultate_la_zi as rz
        self.assertFalse(fr.judeca("IMP", rz.incarca()))

    def test_macro_pe_firma(self):
        # petrolul și gazele „nu o ating” (prinse în inflație), ca la ONE; restul „la fel”
        from mymoneylab import macro_titlu as mt
        self.assertEqual([r.ce for r in mt.TITLURI["IMP"] if r.cum == mt.ZERO],
                         ["petrolul Brent", "gazele în Europa (TTF)"])
        self.assertEqual(mt.maxim("IMP"), 20)

    def test_stirile(self):
        # „impact developer”, nu „impact” singur (un cuvânt obișnuit)
        from datetime import date
        stiri = {"zile": [{"zi": "2026-12-02", "companii": ["Impact Developer & Contractor – obligațiuni"]},
                          {"zi": "2026-12-01", "companii": ["Impactul TVA-ului asupra pieței"]}]}
        rez = fs.stiri_firma("IMP", date(2026, 12, 5), stiri, 30)
        self.assertEqual([z.isoformat() for z, _, _ in rez], ["2026-12-02"])


class PreturileDinainteDeRedenumire(unittest.TestCase):
    """`preturi`: zilele numai cu închiderea ajustată (înainte de redenumire) primesc prețul ei, adus la prima zi
    neajustată; după ea, o zi fără închidere n-are preț."""
    def test_factorul_primei_zile(self):
        from datetime import date
        from types import SimpleNamespace as Z
        from unittest import mock
        zile = [Z(data=date(2020, 1, 2), inchidere=None, inchidere_ajustata=2.0),
                Z(data=date(2020, 1, 3), inchidere=10.0, inchidere_ajustata=5.0),     # factorul: 10 / 5 = 2
                Z(data=date(2020, 1, 6), inchidere=None, inchidere_ajustata=5.0)]     # după prima zi: fără preț
        with mock.patch("mymoneylab.istoric_actiuni.citeste", return_value=zile):
            self.assertEqual(fs.preturi("XYZ"), [("2020-01-02", 4.0), ("2020-01-03", 10.0)])
        with mock.patch("mymoneylab.istoric_actiuni.citeste", return_value=[]):
            self.assertEqual(fs.preturi("XYZ"), [])


class FilialeleSiAsociatii(unittest.TestCase):
    """Rândurile 26 și 30: numerarul liber al companiei singure, după banii puși în filiale și asociați (autorul,
    21.11.2026, „da” și „și asociații”; un document de lucru privat, secțiunea H)."""
    def test_socoteala(self):
        r = {"numerar_liber": {"2025": 556.3, "2024": 1602.2}, "filiale": {"2025": 1008.1}}
        net = fs.numerar_liber_net(r)
        self.assertEqual(list(net), [2024, 2025])                     # în ordinea anilor
        self.assertEqual(net[2024], (1602.2, 0.0, 1602.2))           # fără filiale în anul acela
        self.assertAlmostEqual(net[2025][2], -451.8)
        self.assertEqual(fs._an_net(238.2, -13.504), "238,2 + 13,5 = +251,7")   # o sumă întoarsă adună
        self.assertEqual(fs._an_net(-1182.3, 0.025), "−1.182,3 − 0,025 = −1.182,3")
        self.assertEqual(fs._an_net(139.0, 0), "+139,0")

    def test_pe_cele_patru_firme(self):
        # punctul rândului 30 și scorul: TGN −1 (−13; −10 până la raportul pe trimestrul III), SNG −1 (−5; −4 până la fișa SNP, care i-a mutat rândul 17), TEL 0 (+13; +11 până la rândul 26, datoria 32), SNN −1 (+5); cu rândurile 8–9 (datoria 33, bugetul inițial):
        # SNG −10, TEL +15 (rândul 9 necitit), SNN +9
        # Intrările din 14.12.2026, scrise aici: cu ale zilei, totalul se mută cu bursa (SNG, rândul 13, la P/E 25).
        def intrari(pe, pbv, dy, vecini, cap):
            return fs.Intrari("2026-12-14", pe, pbv, "proba", dy, "bvb.ro", 6.60, "R2811A", 6.8, 2025, pe, vecini, "proba",
                              cap, "bvb.ro")
        for s, p30, total, i in (
                ("TGN", -1, -13, intrari(36.0618, 3.2589, 2.58, (("SNG", 22.8054), ("TEL", 9.2645)), 15560.31)),
                ("SNG", -1, -10, intrari(22.8054, 3.8360, 0.85, (("SNP", 22.4733),), 71071.89)),
                ("TEL", 0, 15, intrari(9.2645, 1.1107, 0.47, (("TGN", 36.0618), ("EL", 14.9585)), 7447.60)),
                ("SNN", -1, 9, intrari(9.3839, 1.0780, 6.93, (("H2O", 20.6999), ("EL", 14.9585)), 17012.72))):
            rr = fs.randuri(s, i)
            r30 = next(r for r in rr if r.nr == 30)
            self.assertEqual((r30.punct, r30.baza), (p30, fs.COMPANIA), s)
            self.assertIn("după filiale și asociați", r30.cifra, s)
            self.assertEqual(fs.scor(rr), total, s)

    def test_randul_26_pe_sng_tel_snn(self):
        # datoria 32: rândul 26 citit pe 3 ani, după filiale și asociați; dividendele plătite, din fluxul de finanțare
        for s, punct, total, dividende in (("SNG", 0, "1.731,0", "2.471,6"), ("TEL", 2, "506,6", "351,4"),
                                           ("SNN", 0, "1.411,5", "2.947,2")):
            r = next(r for r in fs.randuri(s) if r.nr == 26)
            self.assertFalse(r.necitit, s)
            self.assertEqual(r.punct, punct, s)
            self.assertIn(f"pe 2023–2025, {total} mil.; dividende {dividende} mil. plătite", r.cifra, s)

    def test_sng_si_tel_pe_compania_singura(self):
        # erau pe grup (−54,3 și 236,9 / 192,9); decizia din 19.11.2026: compania singură
        sng = next(r for r in fs.randuri("SNG") if r.nr == 30)
        self.assertIn("2025: 2.630,2 − 2.711,7 = −81,5", sng.cifra)    # Neptun Deep, prin Romgaz Black Sea
        self.assertIn("2024: 1.569,1 − 2.082,4 = −513,3", sng.cifra)
        self.assertNotIn("grupului", sng.cifra)
        tel = next(r for r in fs.randuri("TEL") if r.nr == 30)
        self.assertIn("2024: +139,0", tel.cifra)
        self.assertIn("2025: 140,0 − 3,8 = +136,2", tel.cifra)        # GECO Power Company, 25%
        self.assertNotIn("grupului", tel.cifra)


class DividendelePeAni(unittest.TestCase):
    """Rândul 27 socotit din date (autorul, 21.11.2026, „da”; auditul TGN/SNN, observația 4): fiecare plată × numărul
    de acțiuni din ziua ex; cifrele, inventate, ca să se poată reface de mână."""
    from datetime import date as _d
    NUMERE = {(2018, 12): {"XYZ": 1_000_000}, (2023, 12): {"XYZ": 10_000_000}}     # majorare 1 → 10 în 2023
    PLATI = [{"simbol": "XYZ", "an": 2016, "data_ex": "2017-06-01", "dividend": "9"},   # înaintea primului buletin
             {"simbol": "XYZ", "an": 2019, "data_ex": "2020-06-01", "dividend": "2"},
             {"simbol": "XYZ", "an": 2021, "data_ex": "2022-06-01", "dividend": "3"},
             {"simbol": "XYZ", "an": 2022, "data_ex": "2023-06-01", "dividend": "1"},
             {"simbol": "XYZ", "an": 2022, "data_ex": "2023-09-01", "dividend": "1"},   # două plăți pe același an
             {"simbol": "XYZ", "an": 2023, "data_ex": "2024-06-01", "dividend": "0.4"},  # după majorare
             {"simbol": "ALT", "an": 2023, "data_ex": "2024-06-01", "dividend": "50"}]

    def test_pe_ani_cu_numarul_din_ziua_ex(self):
        d = fs.dividende_pe_ani("XYZ", self.PLATI, self.NUMERE, zile=[], azi=self._d(2025, 12, 31))
        # mil. lei; 2016 iese (fără buletin), 2017–2018 și 2020 fără plată: 0; 2022, două plăți × 1 mil. acțiuni
        self.assertEqual(d, {2017: 0.0, 2018: 0.0, 2019: 2.0, 2020: 0.0, 2021: 3.0, 2022: 2.0, 2023: 4.0})

    def test_ani_incheiati_fara_plata_intra_cu_zero(self):
        # autorul, 4.12.2026, „b” (BVB): anul A intră cu 0 când A + 1 s-a încheiat fără nicio plată cu data ex în el
        d = lambda plati, z: fs.dividende_pe_ani("XYZ", plati, self.NUMERE, zile=[], azi=self._d(*z))
        self.assertEqual(max(d(self.PLATI, (2025, 12, 31))), 2023)             # 2025, neîncheiat: 2024 nu intră
        self.assertEqual({a: v for a, v in d(self.PLATI, (2026, 1, 2)).items() if a > 2022}, {2023: 4.0, 2024: 0.0})
        self.assertEqual(max(d(self.PLATI, (2027, 1, 2))), 2025)
        # o plată în 2025 pusă de bvb.ro pe alt an (EVER, iunie 2026: pe 2024): 2024 nu intră cu zero
        alt_an = self.PLATI + [{"simbol": "XYZ", "an": 2023, "data_ex": "2025-06-01", "dividend": "0.1"}]
        self.assertEqual(max(d(alt_an, (2026, 1, 2))), 2023)

    def test_randul_27_din_date_si_fara_date(self):
        c = {"randuri": {"27": {"dividende": {"2022": 99}, "sursa": "transcris"}}}
        r = fs._cu_dividende("XYZ", c, {2020: 1.0, 2021: 2.0, 2022: 3.0, 2023: 4.0})["randuri"]["27"]
        self.assertEqual((r["dividende"], r["zi"], r["sursa"]),
                         ({"2020": 1.0, "2021": 2.0, "2022": 3.0, "2023": 4.0}, "2023", fs.SURSA_27))
        self.assertIs(fs._cu_dividende("XYZ", c, {2022: 3.0, 2023: 4.0}), c)      # sub 4 ani: rămâne fișierul
        # dividend reluat după 3 ani fără (TRP, 25.11.2026): creșterea față de zero nu e definită, rămâne fișierul
        self.assertIs(fs._cu_dividende("XYZ", c, {2021: 9.0, 2022: 0.0, 2023: 0.0, 2024: 0.0, 2025: 5.1}), c)
        self.assertEqual(fs.dividende_pe_ani("XYZ", [], self.NUMERE, zile=[]), {})

    def test_fisierele_firmelor_nu_mai_transcriu_dividendele(self):
        self.assertEqual([s for s, c in fs.CIFRE.items() if "dividende" in c.get("randuri", {}).get("27", {})], [])


class Pagina(unittest.TestCase):
    def test_tabelul_pe_pagina_companiei(self):
        from mymoneylab import pagina
        h = pagina.tabel_fundamental("TGN")
        self.assertIn('id="scor-fundamental"', h)
        self.assertIn("din maximum ±49", h)
        self.assertIn("profitul −5, din maximum ±11", h)
        self.assertIn("de la −3 la +3", h)
        self.assertIn("Piotroski F-score (2000)", h)
        self.assertIn("Față de ediția din 16.11.2026", h)
        self.assertIn("cifra la 30.09.2026", h)
        self.assertIn("grupul; cifra la", h)
        self.assertNotIn("baza: numerarul liber e al grupului", h)
        self.assertIn("pe 2023–2025, −1.401,2 mil.", h)
        self.assertIn("exercițiu, netestat", h)
        self.assertEqual(h.count("<tr>"), 1 + 32)                   # capul și cele 32 de rânduri
        self.assertIn('href="#a7"', h)                              # prețul trimite la secțiunea 7 a analizei
        self.assertEqual(pagina.tabel_fundamental("XYZ"), "")

    def test_capitolul_din_manual(self):
        from mymoneylab import manual, pagina
        h = pagina.html_capitol(manual.FUNDAMENTALA)
        self.assertIn('<h2 id="scor">Scorul fundamental</h2>', h)
        self.assertIn("Ce rămâne afară", h)
        # după datoria 31: fără nicio firmă; ponderea și maximul spuse clar; numele standard sub rând
        self.assertNotIn("TGN", h)
        self.assertNotIn("Transgaz", h)
        self.assertIn("de la −3 la +3", h)
        self.assertIn("din maximum ±49", h)
        self.assertIn("A. profitul, ±11", h)
        self.assertIn("Piotroski F-score (2000)", h)
        self.assertIn("P/BV (price-to-book) relative to its 10-year median", h)
        self.assertLess(h.index("P/BV (price-to-book) = capitalizarea"), h.index("P/E = capitalizarea / profitul"))
        self.assertIn("10,8 puncte procentuale", h)
        self.assertNotIn('id="scor"', pagina.tabel_fundamental("TGN"))  # pe pagina companiei, alt id


class LaZi(unittest.TestCase):
    def test_intrarile_din_date_si_ce_s_a_mutat(self):
        from datetime import date
        from decimal import Decimal as D
        from mymoneylab import actiuni_fidelis as af, indicatori_bvb as ib
        ind = lambda s, per, divy: ib.Indicatori(s, D("16295000096"), D("4980786595"), date(2026, 6, 30), D("3.27"),
                                                 D(per), date(2026, 6, 30), D(divy), 2025, "C")
        bvb = ("2026-11-19T12:25:57", {"TGN": ind("TGN", "22.49", "2.46"), "SNG": ind("SNG", "20.10", "0.89"),
                                       "TEL": ind("TEL", "15.51", "0.48")})
        ff = [af.Fidelis("R2810A", 6.6, date(2026, 10, 15), date(2028, 10, 14))]
        i = fs.la_zi("TGN", date(2026, 11, 19), bvb, {}, ff, {2024: 5.8, 2025: 6.8})
        self.assertEqual((i.pe, i.dy, i.titluri, i.inflatia, i.inflatia_an), (22.49, 2.46, 6.6, 6.8, 2025))
        self.assertAlmostEqual(i.cap, 16_295.000096)
        self.assertIn("capitalizarea bvb.ro, 19.11.2026", i.cap_ce)
        self.assertIn("R2810A", i.titluri_ce)
        self.assertEqual(i.vecini, (("SNG", 20.10), ("TEL", 15.51)))
        rr = fs.randuri("TGN", i)
        self.assertEqual({r.nr: r.zi for r in rr}[13], "19.11.2026")
        self.assertEqual({r.nr: r.zi for r in rr}[16], "19.11.2026")
        self.assertIn("= 16,30", {r.nr: r.cifra for r in rr}[16])    # (16.295,0 + 3.806,1 + 105,5) / 1.239,4
        self.assertEqual({r.nr: r.zi for r in rr}[1], "30.09.2026")
        mutate = {a.nr for a, _ in fs.schimbari(rr, fs.trecuta("TGN"))}
        self.assertIn(13, mutate)                                   # 4,45% / 6,60% = 0,67: 0, era −2

    def test_fara_niciun_dividend_randamentul_e_zero(self):
        # fișa GREEN, 22.11.2026: bvb.ro nu dă nici randamentul, nici anul dividendului (`nicicand`): 0, cu motivul;
        # fără randament, dar cu anul dividendului, rămâne cifra ediției
        from datetime import date
        from decimal import Decimal as D
        from mymoneylab import actiuni_fidelis as af, indicatori_bvb as ib
        ind = lambda s, an: ib.Indicatori(s, D("1038974664"), D("670528000"), date(2026, 6, 30), D("1.55"),
                                          D("631.21"), date(2026, 6, 30), None, an, "C")
        ff = [af.Fidelis("R2811A", 6.6, date(2026, 11, 19), date(2028, 11, 18))]
        i = fs.la_zi("GREEN", date(2026, 11, 22), ("2026-11-22T10:00:00", {"GREEN": ind("GREEN", None)}), {}, ff,
                     {2025: 6.8})
        self.assertEqual(i.dy, 0.0)
        self.assertIn("niciun dividend plătit", i.dy_ce)
        self.assertEqual({r.nr: r.punct for r in fs.randuri("GREEN", i)}[25], -2)
        i = fs.la_zi("TGN", date(2026, 11, 22), ("2026-11-22T10:00:00", {"TGN": ind("TGN", 2025)}), {}, ff,
                     {2025: 6.8})
        self.assertEqual(i.dy, fs.EDITII["TGN"].dy)
        self.assertIn("din ediția", i.dy_ce)

    def test_fara_indicatori_spune_cum_se_aduc(self):
        # instalarea v2, 13.12.2026: pe o clonă nouă, fără `date/cache/indicatori_bvb.json`, fișa unei firme fără
        # ediție cădea cu „lipsește pe”, fără să spună de unde vine cifra
        from datetime import date
        from mymoneylab import actiuni_fidelis as af
        ff = [af.Fidelis("R2811A", 6.6, date(2026, 11, 19), date(2028, 11, 18))]
        fara = next(s for s in fs.CIFRE if s not in fs.EDITII)
        with self.assertRaisesRegex(ValueError, "indicatori_bvb"):
            fs.la_zi(fara, date(2026, 12, 13), ("", {}), {}, ff, {2025: 6.8})

    def test_pierderea_pe_12_luni_da_pe_negativ(self):
        # fișa M, 25.11.2026: pe pierdere, prima pagină arată „—”, dar fișa n-are ediție de rezervă; P/E-ul intră
        # negativ, E/P-ul rândului 13 arată pierderea (−3), iar comparațiile P/E-ului (14, 17) rămân necitite
        from datetime import date
        from decimal import Decimal as D
        from mymoneylab import actiuni_fidelis as af, indicatori_bvb as ib, rezultate_la_zi as rz
        ind = ib.Indicatori("M", D("4926837843"), D("432361268"), date(2026, 9, 30), D("11.40"),
                            None, date(2026, 9, 30), None, None, "C")
        rez = rz.Rezultat("M", date(2026, 9, 30), 9, D("-19721287"), D("4682747"), D("11266998"), D("432361268"),
                          "C", "", date(2026, 11, 20))
        ff = [af.Fidelis("R2811A", 6.6, date(2026, 11, 19), date(2028, 11, 18))]
        i = fs.la_zi("M", date(2026, 11, 25), ("2026-11-25T10:00:00", {"M": ind}), {"M": rez}, ff, {2025: 6.8})
        self.assertAlmostEqual(i.pe, 4926.837843 / -13.137036, 2)
        self.assertIn("pierdere pe 12 luni", i.pe_ce)
        rr = {r.nr: r for r in fs.randuri("M", i)}
        self.assertEqual(rr[13].punct, -3)
        for n in (14, 17):
            self.assertTrue(rr[n].necitit)
            self.assertIn(fs.PIERDERE, rr[n].cifra)

    def test_fara_date_ramane_editia_trecuta(self):
        from datetime import date
        i = fs.la_zi("TGN", date(2026, 11, 19), ("", {}), {}, [], {})
        v = fs.EDITII["TGN"]
        self.assertEqual((i.pe, i.titluri, i.vecini, i.inflatia, i.cap), (v.pe, v.titluri, v.vecini, v.inflatia, v.cap))
        self.assertIn("din ediția 16.11.2026", i.titluri_ce)

    def test_stirile_despre_firma(self):
        from datetime import date
        st = {"zile": [{"zi": "2026-11-18", "companii": ["Transgaz – profit in scadere la noua luni",
                                                          "Romgaz – dividend"]},
                       {"zi": "2026-11-01", "companii": ["Transgaz – rating confirmat"]}]}
        self.assertEqual(fs.stiri_firma("TGN", date(2026, 11, 19), st),
                         [(date(2026, 11, 18), "Transgaz – profit in scadere la noua luni", (1, 13, 14, 28, 29))])

    def test_stirea_despre_raportul_deja_citit(self):
        """TEL, 22.11.2026: „profit multiplicat la nouă luni” pe 16.11, după raportul din 12.11, deja în cifre."""
        from datetime import date
        from types import SimpleNamespace
        r = SimpleNamespace(publicat=date(2026, 11, 12))
        self.assertTrue(fs.din_raportul_citit(date(2026, 11, 16), (1, 13), r))
        self.assertFalse(fs.din_raportul_citit(date(2026, 11, 16), (25, 26), r))     # dividendul: altă cifră
        self.assertFalse(fs.din_raportul_citit(date(2026, 11, 20), (1,), r))         # peste 7 zile: poate fi altceva
        self.assertFalse(fs.din_raportul_citit(date(2026, 11, 10), (1,), r))         # înaintea raportului
        self.assertFalse(fs.din_raportul_citit(date(2026, 11, 16), (1,), None))



class Generala(unittest.TestCase):
    def test_sursa_si_baza_pe_toate_randurile(self):
        self.assertEqual(set(fs.SURSA), set(range(1, 39)))          # 33–35: numai la bănci; 36–38, la fonduri
        self.assertEqual(set(fs.BAZA_GENERALA), set(range(1, 39)))
        self.assertEqual(set(fs.STANDARD), set(range(1, 39)))
        self.assertEqual({k: v for k, v in fs.BAZA["TGN"].items() if k != 11},
                         {k: v for k, v in fs.BAZA_GENERALA.items() if k != 11})
        rr = fs.FIRME["TGN"](fs.EDITII["TGN"])
        puncte = {f: fs.maxim([r for r in rr if fs.SURSA[r.nr][0] == f])
                  for f in (fs.DIN_DATE, fs.NEADUSA, fs.DIN_DOCUMENTE)}
        self.assertEqual(puncte, {fs.DIN_DATE: 19, fs.NEADUSA: 8, fs.DIN_DOCUMENTE: 22})   # pasul 1; rândul 32 din date (etapa G, pasul 2)


class EditiaInghetata(unittest.TestCase):
    """Datoria 34 (hotărârea autorului „a”, 5.12.2026): ediția trecută, cum a dat-o ea, nu refăcută cu cifrele de azi."""

    def test_tgn_16_11_2026(self):
        # refăcută cu codul din ziua ei (commitul 7802d51c), pe raportul la 30.06.2026: −11 din 49, nu −14
        vechi = fs.trecuta("TGN")
        self.assertEqual([r.nr for r in vechi], list(range(1, 33)))
        self.assertEqual(fs.scor(vechi), -11)
        self.assertEqual(fs.scor_trecut("TGN"), (-11, 49))
        self.assertEqual((vechi[0].punct, vechi[27].punct), (-2, 2))
        self.assertIn("639,2 mil. pe 12 luni la 30.06.2026", vechi[0].cifra)
        self.assertEqual(fs.scor(fs.randuri("TGN", fs.EDITII["TGN"])), -14)      # pasul de la mijloc, nu ediția

    def test_de_ce(self):
        # rândul 1 din raportul pe trimestrul III; rândul 28, din raport (+2 → 0) și din Fidelis-ul de referință (→ +1)
        from dataclasses import replace
        mijloc = fs.randuri("TGN", fs.EDITII["TGN"])
        acum = tuple(replace(r, punct=1) if r.nr == 28 else r for r in mijloc)
        self.assertEqual({a.nr for a, _ in fs.schimbari(acum, fs.trecuta("TGN"))}, {1, 28})
        m = fs.de_ce("TGN", acum)
        self.assertEqual(m[1], "din raportul nou, la 30.09.2026")
        self.assertTrue(m[28].startswith("din raportul nou, la 30.09.2026 și din cifrele zilei"), m[28])

    def test_pagina(self):
        from mymoneylab import pagina
        h = pagina.html_schimbari_fundamental("TGN", fs.randuri("TGN", fs.EDITII["TGN"]))
        self.assertIn("−11 din 49 → −14 din 49", h)
        self.assertIn("din raportul nou, la 30.09.2026", h)

    def test_orice_editie_are_randurile(self):
        for s, c in fs.CIFRE.items():
            for e in c.get("editii", ()):
                self.assertTrue({"randuri", "scor", "maxim", "raport"} <= set(e), s)
                self.assertEqual(sum(p for p, _ in e["randuri"].values()), e["scor"], s)


class Istoricul(unittest.TestCase):
    def test_pe_si_pbv_pe_ani_din_preturi(self):
        c = {"simbol": "X", "actiuni": {"bucati": 2_000_000},
             "istoric": {"ani": {"2024": {"profit": 10.0, "capitaluri": 40.0}, "2025": {"profit": 8.0, "pbv": 0.5}}}}
        # {zi: (prețul, prețul ajustat)}; ultima ședință a anului; buletinele BVB: 2 mil. acțiuni în ambii ani
        preturi = {"2024-12-30": (50.0, 50.0), "2024-12-31": (60.0, 60.0), "2025-12-30": (40.0, 40.0)}
        numere = {(2024, 12): {"X": 2_000_000}, (2025, 12): {"X": 2_000_000}}
        self.assertEqual(fs.capitalizari("X", 2_000_000, preturi, numere), {2024: 120.0, 2025: 80.0})
        self.assertEqual(fs.istoric(c, preturi, numere), [(2024, 12.0, 3.0), (2025, 10.0, 0.5)])
        # fără buletin pe simbol, ca înainte de datoria 35: prețul ajustat × acțiunile de azi
        self.assertEqual(fs.capitalizari("X", 2_000_000, preturi, {}), {2024: 120.0, 2025: 80.0})

    def test_emisiunea_pentru_bani(self):
        """Datoria 35: 1 mil. acțiuni în 2024, 2 mil. în 2025, fără acțiuni gratuite (factorul rămâne 1). Anul 2024
        se socotește cu 1 mil., nu cu cele 2 mil. de azi: 60, nu 120."""
        preturi = {"2024-12-31": (60.0, 60.0), "2025-12-30": (40.0, 40.0)}
        # buletinul lunii contează de la sfârșitul ei: la ședința din 30 decembrie, cel din noiembrie
        numere = {(2024, 11): {"X": 1_000_000}, (2025, 11): {"X": 2_000_000}}
        self.assertEqual(fs.capitalizari("X", 2_000_000, preturi, numere), {2024: 60.0, 2025: 80.0})

    def test_anul_fara_buletin(self):
        """Datoria 35: primul buletin e din iunie 2025 (2 mil.), după acțiunile gratuite 1:1 din martie 2025 (prețul
        ajustat de dinainte, jumătate). Anul 2024 ia buletinul de după, adus înapoi cu factorul: 1 mil. acțiuni."""
        from datetime import date
        preturi = {"2024-12-31": (60.0, 30.0), "2025-03-10": (30.0, 30.0), "2025-12-30": (40.0, 40.0)}
        numere = {(2025, 6): {"X": 2_000_000}}
        self.assertEqual(fs.actiuni_la("X", date(2024, 12, 31), preturi, numere), 1_000_000)
        self.assertEqual(fs.actiuni_la("X", date(2025, 12, 30), preturi, numere), 2_000_000)
        self.assertIsNone(fs.actiuni_la("Y", date(2025, 12, 30), preturi, numere))
        self.assertEqual(fs.capitalizari("X", 2_000_000, preturi, numere), {2024: 60.0, 2025: 80.0})

    def test_tgn_pe_grup(self):
        ist = dict((a, (pe, pb)) for a, pe, pb in fs.istoric(fs.CIFRE["TGN"]))
        self.assertEqual(sorted(ist), list(range(2016, 2026)))
        self.assertAlmostEqual(ist[2025][1], 65.9 * 188_381_504 / 1e6 / 4919.6, places=6)    # P/BV 2025, grupul
        self.assertAlmostEqual(ist[2022][1], 0.837, places=3)      # capitalurile 2022 retratate, 3.874,9 (era 0,80)
        self.assertAlmostEqual(fs.mediana([pb for _, pb in ist.values()]), 0.95, places=2)


class Sablonul(unittest.TestCase):
    """Regulile merg pe orice firmă: o firmă inventată, din fișierul TGN schimbat, fără cod nou."""

    def firma(self, **schimbat):
        import copy
        c = copy.deepcopy(fs._cu_dividende("TGN", fs.CIFRE["TGN"]))     # rândul 27, din date (21.11.2026)
        for k, v in schimbat.items():
            c[k] = v
        return c

    def test_fara_venit_reglementat(self):
        c = self.firma()
        c["randuri"]["11"] = {"nu_se_aplica": True, "sursa": "nu are licență de la o autoritate"}
        r11 = fs._din_cifre(c, fs.EDITII["TGN"])[10]
        self.assertEqual((r11.nr, r11.punct, r11.necitit), (11, 0, False))
        self.assertIn("nu e firmă reglementată", r11.cifra)

    def test_randul_lipsa_e_necitit_si_iese_din_maxim(self):
        # planul fișelor pe firme, pasul 5: un rând negăsit nu oprește fișa
        c = self.firma(necitite={"10": "nicio agenție nu urmărește firma"})
        for n in ("10", "11", "16"):
            del c["randuri"][n]
        rr = fs._din_cifre(c, fs.EDITII["TGN"])
        tot = fs._din_cifre(self.firma(), fs.EDITII["TGN"])
        nec = {r.nr for r in rr if r.necitit}
        self.assertEqual(nec, {10, 11, 16, 18})                       # 18 își ia datoria și EBITDA din 16
        self.assertEqual(rr[9].cifra, "necitit: nicio agenție nu urmărește firma")
        self.assertEqual(rr[10].cifra, "necitit: " + fs.NECITIT)
        self.assertTrue(all(r.punct == 0 for r in rr if r.necitit))
        self.assertEqual(fs.maxim(rr), fs.maxim(tot) - sum(r.pondere for r in tot if r.nr in nec))
        self.assertEqual([r for r in rr if not r.necitit], [r for r in tot if r.nr not in nec])
        nn = fs._numere(c, fs.EDITII["TGN"])
        self.assertIsNone(nn["ev_ebitda"])
        self.assertIsNotNone(nn["roe"])

    def test_fisier_gol_numai_din_pret(self):
        rr = fs._din_cifre({"simbol": "XYZ"}, fs.EDITII["TGN"])
        self.assertEqual({r.nr for r in rr if not r.necitit}, {13, 17, 25})     # P/E, sectorul, DY: din date
        self.assertEqual(fs.maxim(rr), 3 + 1 + 2)

    def test_fisierele_firmelor_spun_de_ce_e_necitit(self):
        # planul fișelor pe firme, pasul 5: un rând necitit stă pe fișă cu motivul lui, nu cu cel implicit
        for s in fs.FIRME:
            rr = fs.randuri(s)
            fara = [r.nr for r in rr if r.necitit and r.cifra == "necitit: " + fs.NECITIT]
            self.assertEqual(fara, [], f"{s}: rânduri necitite fără motiv în „necitite”")
            self.assertTrue(set(fs._cu_dividende(s, fs.CIFRE[s]).get("necitite", {})) <=
                            {str(r.nr) for r in rr if r.necitit},
                            f"{s}: motiv scris pe un rând care are cifră")

    def test_fara_vecini_randul_17_e_necitit(self):
        from dataclasses import replace
        rr = fs._din_cifre(self.firma(), replace(fs.EDITII["TGN"], vecini=()))
        self.assertTrue(rr[16].necitit)

    def test_la_sfarsit_de_an_profitul_e_al_anului(self):
        per = {"2024-12-31": {"luni": 12, "profit": 100e6, "venit": 1000e6, "exploatare": 150e6},
               "2025-12-31": {"luni": 12, "profit": 130e6, "venit": 1100e6, "exploatare": 180e6}}
        rr = fs._din_cifre(self.firma(perioade=per), fs.EDITII["TGN"])
        self.assertEqual(rr[0].punct, 3)                                     # +30%
        self.assertIn("130,0 mil. pe 12 luni la 31.12.2025, față de 100,0 la 31.12.2024: +30,0%", rr[0].cifra)
        self.assertEqual(fs._zile(self.firma(perioade=per), fs.EDITII["TGN"])[1], "31.12.2025")

    def test_fisierul_tgn_da_editia_16_11(self):
        c = fs._cu_dividende("TGN", fs.CIFRE["TGN"])                    # fișierul + rândul 27 din date
        self.assertEqual(fs.scor(fs._din_cifre(c, fs.EDITII["TGN"])), fs.scor(fs.randuri("TGN", fs.EDITII["TGN"])))

class Banca(unittest.TestCase):
    """Rândurile băncilor (aprobate de autor, 25.11.2026: un document de lucru privat), pe o bancă inventată
    din fișierul TGN, cu `"familia": "banca"`: 14 rânduri nu se aplică (punct 0, în afara maximului, altceva decât
    necitit); 15 la pondere 2, cu treptele lui 14; 33–35 cu pragurile EBA, marginile incluse; maximul ±37. Nu acoperă:
    dacă pragurile sunt bune (exercițiu, netestat) și cifrele TLV sau BRD (testele fișelor lor)."""

    R33 = {"cet1": 16.57, "total": 22.67, "cerinta": 18.61, "sursa": "s", "zi": "30.09.2026"}
    R34 = {"npl": 2.47, "provizioane": 2849.686, "neperformante": 4150.278, "sursa": "s"}
    R35 = {"cir": 43.64, "cir_fara_taxa": 37.21, "sursa": "s"}

    def banca(self, **randuri):
        import copy
        c = copy.deepcopy(fs._cu_dividende("TGN", fs.CIFRE["TGN"]))
        c["familia"] = fs.BANCA
        c["randuri"].update({"33": self.R33, "34": self.R34, "35": self.R35})
        c["randuri"].update(randuri)
        c["randuri"] = {k: v for k, v in c["randuri"].items() if v is not None}
        return fs._din_cifre(c, fs.EDITII["TGN"])

    def pe_nr(self, **randuri):
        return {r.nr: r for r in self.banca(**randuri)}

    def test_forma_si_maximul(self):
        rr = self.banca()
        self.assertEqual([r.nr for r in rr], list(range(1, 36)))
        self.assertEqual({r.nr for r in rr if r.nu_se_aplica}, set(fs.NU_SE_APLICA_BANCA))
        self.assertEqual(sorted(fs.NU_SE_APLICA_BANCA), [3, 4, 5, 6, 11, 16, 18, 19, 20, 21, 22, 24, 26, 29])
        for r in rr:
            self.assertLessEqual(abs(r.punct), r.pondere, r.nr)
            if r.nu_se_aplica:
                self.assertEqual((r.punct, r.necitit), (0, False), r.nr)
                self.assertTrue(r.cifra.startswith("nu se aplică la o bancă: "), r.nr)
        self.assertEqual(fs.maxim(rr), 37)
        self.assertEqual({l: m for l, _, _, _, m in fs.pe_sectiuni(rr)},
                         {"A": 7, "B": 8, "C": 8, "D": 5, "E": 3, "F": 3, "G": 3})
        self.assertEqual(dict((l, t) for l, t, _, _, _ in fs.pe_sectiuni(rr))["D"], fs.CAPITALUL)
        self.assertEqual([r.sectiune for r in rr[32:]], ["D", "A", "F"])

    def test_firma_obisnuita_n_are_randurile_bancii(self):
        rr = fs.randuri("TGN", fs.EDITII["TGN"])
        self.assertEqual(len(rr), 32)
        self.assertFalse(any(r.nu_se_aplica for r in rr))
        self.assertNotEqual(dict((l, t) for l, t, _, _, _ in fs.pe_sectiuni(rr))["D"], fs.CAPITALUL)

    def test_randul_15_cu_treptele_lui_14(self):
        r = self.pe_nr()[15]
        obisnuit = fs.randuri("TGN", fs.EDITII["TGN"])[14]                       # 3,57 × mediana: −1 la pondere 1
        self.assertEqual((obisnuit.pondere, obisnuit.punct), (1, -1))
        self.assertEqual((r.pondere, r.punct), (2, -2))        # ≥ 2 ×: −2
        self.assertEqual(r.cifra, obisnuit.cifra)

    def test_randul_33_capitalul(self):
        r = self.pe_nr()[33]
        self.assertEqual((r.pondere, r.punct), (3, 3))          # 16,57 > 14: +1; 22,67 − 18,61 = 4,06 ≥ 3,7: +2
        self.assertIn("22,67% − cerința globală 18,61% = +4,06 puncte", r.cifra)
        p = lambda **x: self.pe_nr(**{"33": {**self.R33, **x}})[33].punct
        self.assertEqual(p(cet1=14.0), 2)                       # „peste 14%”: 14 nu ajunge
        self.assertEqual(p(cet1=11.0), 2)                       # „sub 11%”: 11 nu e sub
        self.assertEqual(p(cet1=10.99), 1)
        self.assertEqual(p(total=22.31), 3)                     # surplusul exact 3,7: +2
        self.assertEqual(p(total=22.30), 1)                     # 3,69: 0
        self.assertEqual(p(total=18.61), 1)                     # exact pe cerință: 0
        self.assertEqual(p(total=18.60), -1)                    # sub cerință: −2

    def test_randul_33_fara_cerinta_cantareste_numai_partea_intai(self):
        r33 = {k: v for k, v in self.R33.items() if k != "cerinta"} | {"cerinta_lipsa": "site-ul băncii refuză"}
        rr = self.banca(**{"33": r33})
        r = {x.nr: x for x in rr}[33]
        self.assertEqual((r.pondere, r.punct, r.necitit), (1, 1, False))
        self.assertIn("necitit: site-ul băncii refuză", r.cifra)
        self.assertEqual(fs.maxim(rr), 35)

    def test_randul_34_creditele_proaste(self):
        r = self.pe_nr()[34]
        self.assertEqual(r.punct, 2)                            # NPL 2,47 < 3; acoperirea 68,66% > 55
        self.assertIn("acoperirea 68,66% (2.849,7 / 4.150,3 mil.)", r.cifra)
        p = lambda **x: self.pe_nr(**{"34": {"npl": 2.0, "acoperire": 60.0, "sursa": "s", **x}})[34].punct
        self.assertEqual([p(npl=x) for x in (2.99, 3.0, 8.0, 8.01)], [2, 1, 1, 0])
        self.assertEqual([p(acoperire=x) for x in (55.0, 55.01, 40.0, 39.99)], [1, 2, 1, 0])

    def test_randul_35_cost_venit(self):
        r = self.pe_nr()[35]
        self.assertEqual(r.punct, 1)
        self.assertIn("43,64% cu taxa pe cifra de afaceri; fără ea, 37,21% (fără puncte)", r.cifra)
        p = lambda x: self.pe_nr(**{"35": {"cir": x, "sursa": "s"}})[35].punct
        self.assertEqual([p(x) for x in (49.99, 50.0, 60.0, 60.01)], [1, 0, 0, -1])

    def test_randul_lipsa_e_necitit(self):
        rr = self.banca(**{"35": None})
        r = {x.nr: x for x in rr}[35]
        self.assertEqual((r.necitit, r.punct, r.sectiune), (True, 0, "F"))
        self.assertEqual(fs.maxim(rr), 36)

    def test_numerele_fara_ev_ebitda(self):
        import copy
        c = copy.deepcopy(fs.CIFRE["TGN"])
        c["familia"] = fs.BANCA
        nn = fs._numere(c, fs.EDITII["TGN"])
        self.assertIsNone(nn["ev_ebitda"])
        self.assertIsNone(nn["datorii_ebitda"])
        self.assertIsNotNone(nn["roe"])


class Fond(unittest.TestCase):
    """Rândurile fondurilor (aprobate de autor, 25.11.2026: un document de lucru privat), pe un fond
    inventat din fișierul TGN, cu `"familia": "fond"` și prețurile FP de pe disc: 20 de rânduri nu se aplică; 28 pe
    VUAN; 36–38 cu pragurile lor, marginile incluse; maximul ±20. Nu acoperă: dacă pragurile sunt bune (exercițiu,
    netestat) și cifrele FP (testele fișei lui)."""

    R36 = {"vuan": 0.8644, "zi_vuan": "31.10.2026", "vuan_lunar": {"2025-12": 0.7944, "2024-12": 0.7029},
           "vecini": {"EVER": {"vuan": 2.0}}, "sursa": "s"}
    R37 = {"cheltuieli": 40.0, "activ_net": 2400.0, "baza": 25.0, "sursa": "s"}
    R38 = {"randament": 15.0, "de_la": "2021-10-29", "pana": "2026-10-30", "sursa": "s"}
    R28 = {"vuan": 20.0, "perioada": "31.10.2025 – 31.10.2026", "sursa": "s"}

    def fond(self, **randuri):
        import copy
        c = copy.deepcopy(fs._cu_dividende("TGN", fs.CIFRE["TGN"]))
        c["familia"], c["simbol"] = fs.FOND, "FP"
        c["randuri"].update({"28": self.R28, "36": self.R36, "37": self.R37, "38": self.R38})
        c["randuri"].update(randuri)
        c["randuri"] = {k: v for k, v in c["randuri"].items() if v is not None}
        return fs._din_cifre(c, fs.EDITII["TGN"])

    def pe_nr(self, **randuri):
        return {r.nr: r for r in self.fond(**randuri)}

    def test_forma_si_maximul(self):
        rr = self.fond()
        self.assertEqual([r.nr for r in rr], list(range(1, 33)) + [36, 37, 38])
        self.assertEqual(sorted(r.nr for r in rr if r.nu_se_aplica),
                         [1, 3, 4, 5, 6, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 21, 22, 26, 29])
        self.assertEqual(set(fs.NU_SE_APLICA_FOND), {r.nr for r in rr if r.nu_se_aplica})
        for r in rr:
            self.assertLessEqual(abs(r.punct), r.pondere, r.nr)
            if r.nu_se_aplica:
                self.assertEqual((r.punct, r.necitit), (0, False), r.nr)
                self.assertTrue(r.cifra.startswith("nu se aplică la un fond: "), r.nr)
        self.assertEqual(fs.maxim(rr), 20)
        self.assertEqual({l: m for l, _, _, _, m in fs.pe_sectiuni(rr)},
                         {"A": 3, "B": 1, "C": 3, "D": 4, "E": 3, "F": 3, "G": 3})
        self.assertEqual([r.sectiune for r in rr[32:]], ["C", "F", "A"])
        self.assertNotEqual(dict((l, t) for l, t, _, _, _ in fs.pe_sectiuni(rr))["D"], fs.CAPITALUL)

    def test_banca_si_firma_neatinse(self):
        self.assertEqual(len(fs.randuri("TGN", fs.EDITII["TGN"])), 32)
        self.assertFalse(set(fs.NU_SE_APLICA_FOND) == set(fs.NU_SE_APLICA_BANCA))
        self.assertEqual(fs.maxim(Banca().banca()), 37)

    def test_randul_28_pe_vuan(self):
        r = self.pe_nr()[28]
        self.assertEqual((r.pondere, r.punct, r.necitit), (2, 2, False))     # +20% față de 7,95%: peste cu ≥ 5
        self.assertIn("+20,00% pe 12 luni (31.10.2025 – 31.10.2026), față de 7,95%: +12,05 puncte", r.cifra)
        self.assertIn("VUAN", r.ce)
        r = self.pe_nr(**{"28": None})[28]                                   # fără VUAN: necitit, nu ROE-ul din profit
        self.assertEqual((r.necitit, r.punct), (True, 0))

    def test_randul_36_discountul(self):
        pp = fs.preturi("FP")
        pret = fs.pret_la(pp, fs.EDITII["TGN"].zi)
        r = self.pe_nr()[36]
        pv = pret / 0.8644
        med = fs.mediana([fs.pret_la(pp, "2024-12") / 0.7029, fs.pret_la(pp, "2025-12") / 0.7944])
        ever = fs.pret_la(fs.preturi("EVER"), fs.EDITII["TGN"].zi) / 2.0
        asteptat = (fs.mic_e_bine(pv / med, plus=(0.6, 0.8), minus=(1.5 - 1e-9, 2 - 1e-9))
                    + fs.mic_e_bine((pv / ever - 1) * 100, plus=(-15,), minus=(15,)))
        self.assertEqual((r.pondere, r.punct), (3, asteptat))
        self.assertIn("(VUAN la 31.10.2026)", r.cifra)
        self.assertIn("2 de luni, 2024-12–2025-12", r.cifra)
        fara = self.pe_nr(**{"36": {k: v for k, v in self.R36.items() if k not in ("vuan_lunar", "vecini")}})[36]
        self.assertEqual((fara.pondere, fara.punct, fara.necitit), (0, 0, False))
        self.assertIn("mediana pe 10 ani, necitită", fara.cifra)

    def test_randul_36_treptele(self):
        """VUAN-ul ales ca P/VUAN să cadă lângă trepte: sub 0,6 × mediana (+2), sub 0,8 × (+1), 1,5 × (−1), 2 × (−2)."""
        pret = fs.pret_la(fs.preturi("FP"), fs.EDITII["TGN"].zi)
        med = fs.pret_la(fs.preturi("FP"), "2025-12")                       # mediana: prețul din dec. 2025 / 1
        for raport, punct in ((0.5999, 2), (0.7999, 1), (0.81, 0), (1.5, -1), (2.0, -2)):
            r = self.pe_nr(**{"36": {"vuan": pret / (raport * med), "zi_vuan": "z", "vuan_lunar": {"2025-12": 1.0},
                                     "sursa": "s"}})[36]
            self.assertEqual(r.punct, punct, raport)

    def test_randul_37_costul(self):
        r = self.pe_nr()[37]
        self.assertEqual(r.punct, 0)                                         # 1,67%: între 1,32 și 2,3
        self.assertIn("40,0 / 2.400,0 mil. = 1,67%; comisionul de bază singur, 1,04% (fără puncte)", r.cifra)
        p = lambda x: self.pe_nr(**{"37": {"cheltuieli": x, "activ_net": 100.0, "sursa": "s"}})[37].punct
        self.assertEqual([p(x) for x in (1.31, 1.32, 2.3, 2.31)], [1, 0, 0, -1])

    def test_randul_38_fata_de_bet_tr(self):
        bet = fs._bet_tr_pe_an("2021-10-29", "2026-10-30")
        r = self.pe_nr()[38]
        self.assertEqual(r.punct, 1 if 15.0 > bet else -1)
        p = lambda x: self.pe_nr(**{"38": {**self.R38, "randament": x}})[38].punct
        self.assertEqual([p(bet + 0.01), p(bet - 0.01)], [1, -1])

    def test_randul_lipsa_e_necitit(self):
        rr = self.fond(**{"37": None, "38": None})
        r = {x.nr: x for x in rr}
        self.assertEqual((r[37].necitit, r[38].necitit, r[38].sectiune), (True, True, "A"))
        self.assertEqual(fs.maxim(rr), 18)

    def test_numerele_fara_roe_din_profit(self):
        import copy
        c = copy.deepcopy(fs.CIFRE["TGN"])
        c["familia"] = fs.FOND
        nn = fs._numere(c, fs.EDITII["TGN"])
        self.assertIsNone(nn["roe"])
        self.assertIsNone(nn["ev_ebitda"])
        self.assertIsNone(nn["mediana_pbv"])

    def test_grila_pe_analize(self):
        from mymoneylab import pagina
        h = pagina._grila_fonduri(fs.randuri("TGN", fs.EDITII["TGN"]))
        self.assertIn('id="fonduri"', h)
        self.assertIn("Maximul la un fond: ±20", h)
        self.assertEqual(h.count("<li>"), 20)
        for n in (2, 12, 25, 27, 28, 30, 36, 37, 38):
            self.assertIn(f"<tr><td>{n}</td>", h)
        self.assertEqual(set(fs.SURSA_FOND), {2, 12, 25, 27, 28, 30})         # cele cu altă definiție, toate
        self.assertIn("NAV total return față de randamentul fără risc", h)
        self.assertNotIn("neadusă", h)


if __name__ == "__main__":
    unittest.main()


class CresterePeBazaNegativa(unittest.TestCase):
    """Fișa RRC (21.11.2026): pe o pierdere, „nou / vechi − 1” întorcea semnul; schimbarea se împarte la |bază|."""

    def test_semnul_e_al_schimbarii(self):
        from mymoneylab.fundamental_scor import crestere, crestere_pct
        self.assertAlmostEqual(crestere_pct(497.2, -224.7), 321.27, places=2)    # din pierdere în profit: crește
        self.assertEqual(crestere(crestere_pct(497.2, -224.7), 3), 3)
        self.assertAlmostEqual(crestere_pct(-50.349, -23.918), -110.51, places=2)  # pierdere bugetată mai mare: scade
        self.assertEqual(crestere(crestere_pct(-50.349, -23.918), 2), -2)
        self.assertAlmostEqual(crestere_pct(110, 100), 10.0)                     # pe bază pozitivă, ca înainte


class MedianaPEFaraPierderi(unittest.TestCase):
    """Fișa RRC (21.11.2026): anii cu pierdere nu intră în mediana P/E (rândul 14); cifra spune câți au rămas."""

    def test_anii_cu_pierdere_ies(self):
        from unittest import mock
        ist = [(2022, 10.0, 1.0), (2023, -5.0, 1.1), (2024, 20.0, 1.2), (2025, -8.0, 0.9)]
        with open(fs.__file__, encoding="utf-8") as f:
            self.assertIn("cu_profit = [x[1] for x in ist if x[1] > 0]", f.read())
        self.assertEqual(fs.mediana([x[1] for x in ist if x[1] > 0]), 15.0)
        with mock.patch.object(fs, "istoric", return_value=ist):
            self.assertEqual(fs.mediana([x[1] for x in fs.istoric({}) if x[1] > 0]), 15.0)
