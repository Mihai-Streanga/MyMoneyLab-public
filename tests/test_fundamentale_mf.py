"""Averea netă și profitul din formularele MF (`fundamentale_mf.py`), pe texte sintetice în formele întâlnite."""
import unittest
from decimal import Decimal

from mymoneylab import fundamentale_mf as f

P1 = "Indicatori \nCampuri cu valori calculate\nCapitaluri - total\n27.560.118.459\nProfit/ pierdere\n2.399.947.986\n"
F10 = ("CAPITALURI PROPRII - TOTAL   \n(rd. 90 + 91 + 92 + 96 + 97 - 98 - 99 + 100 - 101 + 102 - 103 + 104 - \n"
       "105 + 106 - 107 -108)\n109\n26.000.813.309\n27.560.118.459\nPatrimoniul privat (ct. 1023)3\n110\n"
       "CAPITALURI - TOTAL (rd. 109 + 110 + 111)          \n112\n26.000.813.309\n27.560.118.459\nFORMULAR VALIDAT\n")
F20 = ("36 PROFITUL SAU PIERDEREA NET(Ă) A PERIOADEI DE \nRAPORTARE:\n- Profit (rd. 74  - 76 -77 + 78 - 79) \n80\n"
       "907.853.264\n2.399.947.986\n- Pierdere  \n           (rd. 75 + 76 + 77 - 78 + 79)          \n81\n0\n0\n")


class FormaCuText(unittest.TestCase):
    def test_snp_2017(self):
        c = f.din_texte([P1, F10, F20], "SNP")
        self.assertEqual((c.capitaluri, c.profit), (Decimal("27560118459"), Decimal("2399947986")))
        self.assertEqual((c.capitaluri_inainte, c.profit_inainte), (Decimal("26000813309"), Decimal("907853264")))
        self.assertEqual(c.prima_pagina, (c.capitaluri, c.profit))

    def test_pierdere_cu_numarul_randului_pe_eticheta(self):
        # FP 2024: anul trecut pierdere, anul curent profit
        f20 = ("D. PROFITUL SAU PIERDEREA NET/NETĂ A PERIOADEI DE\nRAPORTARE\n- profit (rd. 52 – 54 - 55 + 56 - 57)\n"
               "58\n0\n251.532.566\n- pierdere  (rd. 53 + 54 + 55 - 56 + 57) sau (54 + 55 + 57 - 52 - 56)   59\n"
               "904.097.086\n0\nFORMULAR VALIDAT\n")
        c = f.din_texte(["", "CAPITALURI PROPRII - TOTAL\n105\n1.000\n2.000\nX\n", f20], "FP")
        self.assertEqual((c.profit, c.profit_inainte), (Decimal("251532566"), Decimal("-904097086")))
        self.assertIsNone(c.prima_pagina)

    def test_doua_numerotari_si_randul_urmator_lipit(self):
        f10 = "CAPITALURI - TOTAL (rd.100+101+102)\n104\n103\n105.525.856\n184.707.715\nNota\n"
        f20 = ("23.  PROFITUL SAU PIERDEREA NET(Ă) A EXERCIŢIULUI FINANCIAR:\n- Profit (rd. 64 - 65)\n83\n69\n"
               "40.391.242\n43.199.268\n- Pierdere (rd. 65 - 64)\n84\n70\n0\n0\n")
        c = f.din_texte(["", f10 + f20], "AROBS")
        self.assertEqual((c.capitaluri, c.profit), (Decimal("184707715"), Decimal("43199268")))
        lipit = F20.replace("2.399.947.986\n- Pierdere", "2.399.947.986\n81\n- Pierdere")   # [80, v1, v2, 81]
        self.assertEqual(f.din_texte(["", F10, lipit], "X").profit, Decimal("2399947986"))

    def test_al_doilea_numar_cu_zero_in_fata(self):
        # GREEN 2024, forma prescurtată: „13”, „08”; „08” lua locul anului trecut (verificarea din 22.11.2026)
        f10 = "CAPITALURI - TOTAL (rd. 46+47+48) (rd.04+09+10-13-16-17-18)\n51\n49\n189.175.331\n617.742.447\nX\n"
        f20 = ("PROFITUL SAU PIERDEREA NET(Ă) A EXERCIŢIULUI FINANCIAR:\n- Profit (rd.01+02-03-04-05-06-07+07a)\n13\n"
               "08\n243.581\n795.185\n- Pierdere (rd.03+04+05+06+07-01-02-07a)\n14\n09\n0\n0\n*) Cont\n")
        c = f.din_texte(["", f10 + f20], "GREEN")
        self.assertEqual((c.profit, c.profit_inainte), (Decimal("795185"), Decimal("243581")))
        self.assertEqual(c.capitaluri, Decimal("617742447"))
        # o valoare zero urmată de numărul rândului următor rămâne valoare: [83, 0, 0, 81]
        self.assertFalse(f._e_rand("0"))
        self.assertTrue(f._e_rand("08"))

    def test_randul_rupt_pe_pagina_urmatoare(self):
        a, b = F20.split("- Pierdere")
        self.assertEqual(f.din_texte([P1, F10, a, "- Pierdere" + b], "BRK").profit, Decimal("2399947986"))

    def test_prima_pagina_diferita_nu_opreste(self):
        c = f.din_texte([P1.replace("2.399.947.986", "2.399.947.956"), F10, F20], "BRK")
        self.assertEqual((c.profit, c.prima_pagina[1]), (Decimal("2399947986"), Decimal("2399947956")))

    def test_forma_necunoscuta_opreste(self):
        with self.assertRaises(ValueError):
            f.din_texte([P1, F10], "X")
        with self.assertRaises(ValueError):
            f.din_texte([P1, F10.replace("27.560.118.459\nFORMULAR", "FORMULAR"), F20], "X")

    def test_anul(self):
        self.assertEqual(f.anul_textului("Raportări contabile anuale la 31 decembrie 2017 întocmite"), {"2017"})


class FormaDinamica(unittest.TestCase):
    XML = (b"<d><Indc><smnAdmin>741550823</smnAdmin><smnAdmin>-152901053</smnAdmin><smnAdmin>356889568</smnAdmin>"
           b"</Indc><F10><Table1><R01><C1/><C2/></R01><R99><C1>1223644535</C1><C2>741550823</C2></R99></Table1></F10>"
           b"<F20><Table1><R80><C1>225956817</C1><C2>0</C2></R80><R81><C1>0</C1><C2>152901053</C2></R81></Table1>"
           b"</F20><an_r>2019</an_r></d>")

    def test_alr_2019_pierdere(self):
        c = f.din_xfa(self.XML, "ALR")
        self.assertEqual((c.capitaluri, c.profit, c.capitaluri_inainte), (Decimal("741550823"), Decimal("-152901053"),
                                                                           Decimal("1223644535")))
        self.assertIsNone(c.profit_inainte)       # semnul s-a schimbat: rândul pierderii are 0 anul trecut
        self.assertEqual(f.anul_xfa(self.XML), {"2019"})

    def test_bloc_gol_opreste(self):
        with self.assertRaises(ValueError):
            f.din_xfa(b"<d><Indc/></d>", "BNET")


class Probe(unittest.TestCase):
    def test_tabelul_de_text(self):
        pagina = ("<table><tr><th>&nbsp;</th><th>2025</th><th>2024</th></tr>"
                  "<tr><td>Capitaluri proprii - Total</td><td>36.669.074.978</td><td>37.621.075.425</td></tr>"
                  "<tr><td>Rezultat net</td><td>3.067.559.914</td><td>&nbsp;</td></tr></table>")
        t = f.tabel_text(pagina)
        self.assertEqual(t[2025], {"capitaluri": Decimal("36669074978"), "profit": Decimal("3067559914")})
        self.assertEqual(t[2024], {"capitaluri": Decimal("37621075425")})

    def test_an_cu_an(self):
        c = {("X", 2017): f.Cifre(Decimal(10), Decimal(1)),
             ("X", 2018): f.Cifre(Decimal(12), Decimal(2), Decimal(10), Decimal(3))}
        egale, dif = f.potrivire_an_cu_an(c)
        self.assertEqual((egale, dif), (1, [("X", 2018, "profit", Decimal(1), Decimal(3))]))


class Datorii(unittest.TestCase):
    # ALT 2025, formularul 10: titlul secțiunii, primul rând al ei, apoi totalul; la fel pentru G
    D = ("D. DATORII: SUMELE CARE TREBUIE PLATITE INTR-O PERIOADA DE PANA LA UN AN\n46\n"
         "1. Împrumuturi din emisiunea de obligaţiuni\n(ct. 161 + 1681 - 169)\n48\n5.254.197\n5.200.000\n"
         "TOTAL (rd. 48 la 56)\n57\n27.166.615\n35.337.201\n"
         "E. ACTIVE CIRCULANTE NETE/DATORII CURENTE NETE\n(rd. 44 + 46 - 57 - 74 - 77 - 80)\n58\n13.718.929\n9.223.120\n")
    G = ("G. DATORII: SUMELE CARE TREBUIE PLĂTITE ÎNTR-O PERIOADĂ MAI MARE DE UN AN\n59\n"
         "1. Împrumuturi din emisiunea de obligaţiuni\n(ct. 161 + 1681 - 169)\n60\n60\n"
         "TOTAL (rd. 60 la 68)\n69\n7.914.655\n12.683.686\nH.PROVIZIOANE\n70\n")

    def test_alt_2025(self):
        c = f.din_texte([P1, self.D + self.G + F10, F20], "ALT")
        self.assertEqual((c.datorii_scurt_inainte, c.datorii_scurt, c.datorii_lung_inainte, c.datorii_lung),
                         (Decimal("27166615"), Decimal("35337201"), Decimal("7914655"), Decimal("12683686")))
        self.assertIsNone(c.datorii_motiv)
        self.assertEqual(f.grad_indatorare(c), (Decimal("35337201") + Decimal("12683686")) / c.capitaluri)

    def test_fara_total_nu_opreste_averea_si_profitul(self):
        c = f.din_texte([P1, self.D.replace("TOTAL (rd. 48 la 56)", "Subtotal") + self.G + F10, F20], "X")
        self.assertEqual(c.capitaluri, Decimal("27560118459"))
        self.assertIsNone(c.datorii_scurt)
        self.assertIn("D. DATORII", c.datorii_motiv)
        self.assertIsNone(f.grad_indatorare(c))

    def test_dinamic_115_randuri(self):
        randuri = "".join(f"<R{i:02d}><C1/><C2/></R{i:02d}>" for i in range(1, 116) if i not in (56, 69, 99))
        xml = (b"<d><Indc><a>741550823</a><a>-152901053</a></Indc><F10><T>" + randuri.encode()
               + b"<R56><C1>47942160</C1><C2>45571394</C2></R56><R69><C1>55673381</C1><C2>71236760</C2></R69>"
               + b"<R99><C1>1</C1><C2>741550823</C2></R99></T></F10><F20/></d>")
        c = f.din_xfa(xml, "AROBS")
        self.assertEqual((c.datorii_scurt, c.datorii_lung), (Decimal("45571394"), Decimal("71236760")))
        alta = f.din_xfa(FormaDinamica.XML, "ALR")                 # 2 rânduri în F10: formă neprobată
        self.assertIsNone(alta.datorii_scurt)
        self.assertIn("neprobată", alta.datorii_motiv)

    def test_averea_negativa_fara_grad(self):
        self.assertIsNone(f.grad_indatorare(f.Cifre(Decimal(-5), Decimal(1), datorii_scurt=Decimal(1),
                                                    datorii_lung=Decimal(1))))

    def test_tabelul_de_text_si_an_cu_an(self):
        pagina = ("<table><tr><th>&nbsp;</th><th>2025</th></tr>"
                  "<tr><td>Datorii ce trebuie platite intr-o perioada de un an - Total</td><td>35.337.201</td></tr>"
                  "<tr><td>Datorii ce trebuie platite intr-o perioada mai mare de un an - Total</td><td>12.683.686</td>"
                  "</tr><tr><td>Rezultat net</td><td>1</td></tr></table>")
        self.assertEqual(f.tabel_text(pagina)[2025]["datorii_lung"], Decimal("12683686"))
        c = {("X", 2024): f.Cifre(Decimal(10), Decimal(1), datorii_scurt=Decimal(5), datorii_lung=Decimal(7)),
             ("X", 2025): f.Cifre(Decimal(12), Decimal(2), Decimal(10), Decimal(1), datorii_scurt_inainte=Decimal(5),
                                  datorii_lung_inainte=Decimal(8))}
        self.assertEqual(f.potrivire_an_cu_an(c), (3, [("X", 2025, "datorii_lung", Decimal(7), Decimal(8))]))

    def test_golul_se_completeaza_din_anul_urmator(self):
        # TEL 2016: formularul dinamic cu 112 rânduri nu dă datoriile; le dă formularul pe 2017, coloana „începutul
        # anului” (sfârșitul lui 2016 = începutul lui 2017; hotărârea autorului, 22.11.2026)
        g16 = f.Cifre(Decimal(3107), Decimal(272), datorii_motiv="formular dinamic cu 112 rânduri")
        c17 = f.Cifre(Decimal(2717), Decimal(28), Decimal(3107), Decimal(272), datorii_scurt=Decimal(1025),
                      datorii_lung=Decimal(220), datorii_scurt_inainte=Decimal(1400), datorii_lung_inainte=Decimal(170))
        g15 = f.Cifre(Decimal(1), Decimal(1), datorii_motiv="lipsă")          # anul următor n-are nici el: rămâne gol
        g14 = f.Cifre(Decimal(1), Decimal(1), datorii_motiv="lipsă")
        cifre = {("TEL", 2014): g14, ("TEL", 2015): g15,
                 ("TEL", 2016): g16, ("TEL", 2017): c17}
        surse = {k: f"{k[0]}_A_{k[1]}.pdf" for k in cifre}
        rez = f.completeaza_datorii(cifre, surse)
        t = rez[("TEL", 2016)]
        self.assertEqual((t.datorii_scurt, t.datorii_lung, t.datorii_din), (Decimal(1400), Decimal(170), "TEL_A_2017.pdf"))
        self.assertEqual(t.datorii_motiv, "formular dinamic cu 112 rânduri")
        self.assertEqual(f.grad_indatorare(t), Decimal(1570) / Decimal(3107))
        self.assertIsNone(rez[("TEL", 2015)].datorii_scurt)                # nu se completează din alt gol
        self.assertIsNone(rez[("TEL", 2014)].datorii_scurt)
        self.assertIs(rez[("TEL", 2017)], c17)
        # gardianul 3 nu compară cifra completată cu ea însăși: numai averea și profitul, 2 egale
        self.assertEqual(f.potrivire_an_cu_an({k: rez[k] for k in (("TEL", 2016), ("TEL", 2017))}), (2, []))

    def test_completarea_se_scrie_si_se_citeste(self):
        import json
        import tempfile
        from datetime import date
        from pathlib import Path
        t = f.Cifre(Decimal(10), Decimal(1), datorii_scurt=Decimal(4), datorii_lung=Decimal(1),
                    datorii_motiv="dinamic", datorii_din="TEL_A_2017.pdf")
        with tempfile.TemporaryDirectory(prefix="tmp-mf-") as d:
            cale = Path(d) / "fundamentale.json"
            f.scrie({("TEL", 2016): t}, {("TEL", 2016): "TEL_A_2016.pdf"}, {}, date(2026, 11, 22), cale)
            x = json.loads(cale.read_text(encoding="utf-8"))["cifre"][0]
            self.assertEqual((x["datorii_scurt"], x["datorii_din"], x["datorii_lipsa_in_formular"]),
                             ("4", "TEL_A_2017.pdf", "dinamic"))
            self.assertNotIn("datorii_lipsa", x)
            c = f.incarca(cale)[("TEL", 2016)]
            self.assertEqual((c.datorii_scurt, c.datorii_lung, c.datorii_din), (Decimal(4), Decimal(1), "TEL_A_2017.pdf"))


if __name__ == "__main__":
    unittest.main()


class Adauga(unittest.TestCase):
    """`--adauga RRC`: numai simbolul nou se scrie; celelalte rămân; o a doua adăugare nu dublează numărătoarea."""

    def test_inlocuieste_numai_simbolul_nou(self):
        import json
        import tempfile
        from datetime import date
        from pathlib import Path
        with tempfile.TemporaryDirectory(prefix="tmp-mf-") as d:
            cale = Path(d) / "fundamentale.json"
            cale.write_text(json.dumps({"sursa": ["x"], "cifre": [
                {"simbol": "TGN", "an": 2025, "capitaluri": "1", "profit": "2", "pdf": "p"},
                {"simbol": "RRC", "an": 2024, "capitaluri": "9", "profit": "9", "pdf": "vechi"}],
                "necitite": [], "an_cu_an": {"egale": 10, "diferite": []}}), encoding="utf-8")
            c24 = f.Cifre(Decimal("100"), Decimal("-5"), datorii_scurt=Decimal("1"), datorii_lung=Decimal("2"))
            c25 = f.Cifre(Decimal("120"), Decimal("20"), capitaluri_inainte=Decimal("100"),
                          profit_inainte=Decimal("-5"), datorii_scurt=Decimal("1"), datorii_lung=Decimal("2"),
                          datorii_scurt_inainte=Decimal("1"), datorii_lung_inainte=Decimal("2"))
            cifre = {("RRC", 2024): c24, ("RRC", 2025): c25}
            surse = {k: f"{k[0]}_{k[1]}.pdf" for k in cifre}
            for _ in range(2):
                f.adauga(cifre, surse, {}, date(2026, 11, 21), cale)
            x = json.loads(cale.read_text(encoding="utf-8"))
            self.assertEqual([(r["simbol"], r["an"], r["capitaluri"]) for r in x["cifre"]],
                             [("RRC", 2024, "100"), ("RRC", 2025, "120"), ("TGN", 2025, "1")])
            self.assertEqual(x["an_cu_an"]["egale"], 14)          # 10 vechi + 4 ale RRC, o singură dată
            self.assertEqual(x["adaugate"], {"RRC": "2026-11-21"})
            self.assertEqual(f.incarca(cale)[("RRC", 2025)].profit, Decimal("20"))

    def test_simbolurile_citite_cuprind_fisele_adaugate(self):
        # ziua publicării, numărul de acțiuni și semestrele citeau numai SIMBOLURI: RRC, PTR, GREEN fără P/E și cu 1 mai
        import json
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory(prefix="tmp-mf-") as d:
            cale = Path(d) / "fundamentale.json"
            cale.write_text(json.dumps({"adaugate": {"RRC": "2026-11-21", "TGN": "2026-11-22"}}), encoding="utf-8")
            s = f.simboluri_citite(cale)
            self.assertEqual(s[:len(f.SIMBOLURI)], f.SIMBOLURI)
            self.assertEqual(s.count("TGN"), 1)
            self.assertIn("RRC", s)
            self.assertEqual(f.simboluri_citite(Path(d) / "lipsa.json"), f.SIMBOLURI)
