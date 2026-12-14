"""Rezultatele pe trimestre („cifrele firmei”, propunerea 1): trimestrul din perioadele cumulate, gardianul față de
`perioade`, tabelul de pe fișă."""
import re
import unittest
from decimal import Decimal as D
from types import SimpleNamespace as N

from mymoneylab import trimestre as t


def per(luni, venit, exploatare, amortizare, profit, sursa="raportul, p. 5", pdf="r.pdf"):
    return {"luni": luni, "venit": venit, "exploatare": exploatare, "amortizare": amortizare, "profit": profit,
            "sursa": sursa, "pdf": pdf}


class Socoteala(unittest.TestCase):
    C = {"2025-09-30": per(9, 900, 90, 30, 60), "2025-12-31": per(12, 1300, 120, 40, 50),
         "2026-03-31": per(3, 350, 40, 11, 30, "T1, p. 5", "t1.pdf"), "2026-06-30": per(6, 700, 70, 21, 50),
         "2026-09-30": per(9, 1000, 60, 32, 45, "9 luni, p. 5", "9l.pdf")}

    def test_trimestrul_din_cumulate(self):
        tt = t.socoteste(self.C)
        # 2025-09-30 n-are 6 luni 2025 alături: nu se socotește T3 2025
        self.assertEqual([x.eticheta for x in tt], ["T4 2025", "T1 2026", "T2 2026", "T3 2026"])
        t4, t1, _, t3 = tt
        self.assertEqual((t4.venit, t4.exploatare, t4.ebitda, t4.profit), (D(400), D(30), D(40), D(-10)))
        self.assertEqual(t4.din, "anul − 9 luni")
        self.assertEqual((t1.venit, t1.ebitda, t1.din), (D(350), D(51), "3 luni"))
        self.assertEqual(t1.surse, (("3 luni 2026: T1, p. 5", "t1.pdf"),))
        self.assertEqual((t3.venit, t3.exploatare, t3.ebitda, t3.profit), (D(300), D(-10), D(1), D(-5)))
        self.assertEqual([x for x, _ in t3.surse], ["9 luni 2026: 9 luni, p. 5", "6 luni 2026: raportul, p. 5"])

    def test_fata_de_anul_trecut(self):
        x = t.fata_de_anul_trecut(self.C)               # 9 luni 2026 față de 9 luni 2025
        self.assertEqual((x.perioada, x.an), ("9 luni", 2026))
        self.assertEqual(x.acum, {"venit": D(1000), "ebitda": D(92), "profit": D(45)})
        self.assertEqual(x.inainte, {"venit": D(900), "ebitda": D(120), "profit": D(60)})
        self.assertEqual([s for s, _ in x.surse], ["9 luni 2026: 9 luni, p. 5", "9 luni 2025: raportul, p. 5"])
        self.assertEqual(t.marja(x.acum, "ebitda"), D("9.2"))
        self.assertEqual(t.variatia(D(45), D(60)), D(-25))
        self.assertIsNone(t.variatia(D(5), D(-10)))     # de la o pierdere, procentul n-are sens
        self.assertIsNone(t.variatia(D(5), D(0)))
        fara = {z: c for z, c in self.C.items() if z != "2025-09-30"}
        self.assertIsNone(t.fata_de_anul_trecut(fara))  # fără 9 luni 2025, nimic

    def test_ultimele_n_de_la_vechi_la_nou(self):
        self.assertEqual([x.eticheta for x in t.socoteste(self.C, 2)], ["T2 2026", "T3 2026"])

    def test_gardianul_fata_de_perioade(self):
        firma = {"perioade": {"2025-09-30": {"luni": 9, "venit": 900, "exploatare": 91, "profit": 60}},
                 "pe_trimestre": {"cumulate": self.C}}
        self.assertEqual(t.verifica(firma), [("2025-09-30", "exploatare", 91, 90)])

    def test_tel_din_rapoarte(self):
        # TEL, grupul, din situațiile consolidate OMFP 2844 (22.11.2026): T3 2025 cu pierdere, 187,3 − 257,6 mil.
        firma = t.incarca("TEL")
        self.assertEqual(t.verifica(firma), [])
        tt, baza, nota, _ = t.pe_fisa("TEL")
        self.assertEqual(len(tt), 8)
        self.assertEqual((tt[0].eticheta, tt[-1].eticheta, baza), ("T4 2024", "T3 2026", "grupul"))
        t3 = next(x for x in tt if x.eticheta == "T3 2025")
        self.assertEqual(t3.profit, D(187335000 - 257565000))
        self.assertEqual(tt[-1].ebitda, D(682157000 - 438695000 + 316527000 - 210694000))
        for x in tt:
            self.assertTrue(all(re.search(r", p\. \d+", s) and u.startswith("https://") for s, u in x.surse), x)
        self.assertIn("piața de echilibrare", nota)

    # Celelalte fișe din BET-NG (22.11.2026): gardianul, 8 trimestre până la T3 2026, fiecare cu pagina și legătura;
    # și câte un trimestru socotit (perioada − perioada de dinainte), comparat cu coloana „trimestru” tipărită de firmă.
    PROBE = {
        # H2O, coloana „trei luni încheiate la 30 iunie 2026”, raportul pe semestrul I 2026, p. 51 (mii lei)
        "H2O": ("T2 2026", "profit", 1263764 * 1000),
        # SNP, coloana „T4/25”, raportul pe trimestrul I 2026, p. 18 (mil. lei): rezultatul din exploatare −586,61
        "SNP": ("T4 2025", "exploatare", -58661 * 10**4),
        # SNG, EBIT-ul pe „T4 2024”, raportul anual 2025, p. 7 (mil. lei, o zecimală)
        "SNG": ("T4 2024", "exploatare", 8791 * 10**5),
        # SNN, trimestrul III 2026 cu pierdere: 1.047,2 − 1.079,6 mil. (rapoartele pe 9 luni, p. 73, și pe 6 luni, p. 88)
        "SNN": ("T3 2026", "profit", 1047231246 - 1079630144),
        # TGN, fără raportul pe trimestrul III 2026 (nepublicat pe 22.11.2026): T2 2026 cu pierdere, 285,0 − 366,6 mil.
        # (semestrul I 2026, p. 134, și trimestrul I 2026, p. 19)
        "TGN": ("T2 2026", "profit", 285001580 - 366550893),
        # EL, veniturile retratate pe „trei luni încheiate la 30 septembrie 2025”, raportul pe trimestrul III 2026, nota 5,
        # p. 109 (mii lei); socotite din 9 luni (același raport, p. 90) − 6 luni (semestrul I 2026, p. 107)
        "EL": ("T3 2025", "venit", 3142846 * 1000),
        # GREEN, coloana „T2 2026”, partea proprietarilor, raportul pe semestrul I 2026, p. 8 (mii lei): −95; socotit din
        # 6 luni (același raport, p. 7) − 3 luni (raportul pe trimestrul I 2026, situația capitalurilor, p. 12)
        "GREEN": ("T2 2026", "profit", -95 * 1000),
        # COTE nu tipărește coloane pe un trimestru: T3 2026, profitul, 33.084.308 − 12.345.793 lei (trimestrul III 2026,
        # p. 4, și semestrul I 2026, p. 4); EBITDA pe T1 2025 și T1 2026 se potrivește cu a firmei (31.628 și 22.321 mii, p. 8)
        "COTE": ("T3 2026", "profit", 33084308 - 12345793),
        # OIL nu tipărește coloane pe un trimestru: T2 2026 cu pierdere, 12.209.724 − 12.575.471 lei (semestrul I 2026, p. 5,
        # și trimestrul I 2026, p. 4)
        "OIL": ("T2 2026", "profit", 12209724 - 12575471),
        # PTR, coloana „Trim III 2026”, raportul pe trimestrul III 2026 (27.11.2026), p. 3 (lei): rezultatul din exploatare
        # 2.070.763 = 6.512.470 (9 luni, același raport) − 4.441.707 (semestrul I 2026, p. 9); până la raport, proba era
        # T3 2025, −1.380.593
        "PTR": ("T3 2026", "exploatare", 2070763),
        # PE, fără raportul pe trimestrul III 2026 (anunțat pe 24.11.2026): coloana „trei luni încheiată la 30 septembrie
        # 2025”, raportul pe trimestrul III 2025, p. 34: veniturile 398.165 mii euro = 1.233.705 (9 luni, același raport) −
        # 835.540 (6 luni, semestrul I 2025, p. 42); în lei, × 5,2438
        "PE": ("T3 2025", "venit", 6469302279 - 4381404652),
        # RRC, grupul: EBIT pe trimestrul III 2026, 180.171.457 USD (raportul pe trimestrul III 2026, 27.11.2026, p. 1) =
        # 242.299.617 (9 luni, același raport, p. 13) − 62.128.160 (6 luni, semestrul I 2026, p. 20); în lei, fiecare perioadă
        # × 4,6010, rotunjită la leu (egal cu 180.171.457 × 4,6010, rotunjit). Până la raport, proba era T3 2025 (58.216.219 USD)
        "RRC": ("T3 2026", "exploatare", 1114820538 - 285851664),
    }
    ULTIMUL = {}   # T3 2026 peste tot: PE și GREEN din 24.11.2026; PTR și RRC, din 27.11.2026
    CATE = {"GREEN": 7}     # listată pe 7.02.2025: fără 9 luni 2024 pe partea proprietarilor (6 până la trimestrul III 2026)

    def test_bet_ng(self):
        for simbol, (et, ce, cat) in self.PROBE.items():
            with self.subTest(simbol):
                self.assertEqual(t.verifica(t.incarca(simbol)), [])
                tt, baza, _, _ = t.pe_fisa(simbol)
                self.assertEqual(len(tt), self.CATE.get(simbol, 8))
                self.assertEqual(tt[-1].eticheta, self.ULTIMUL.get(simbol, "T3 2026"))
                for x in tt:
                    self.assertTrue(all(re.search(r", p\. \d+", s) and u.startswith("https://") for s, u in x.surse), x)
                self.assertEqual(getattr(next(x for x in tt if x.eticheta == et), ce), D(cat))

    def test_bet_ng_fata_de_anul_trecut(self):
        # propunerea 2: pe toate cele 13, perioada cea mai nouă din `pe_trimestre` față de aceeași de anul trecut
        for simbol in self.PROBE:
            with self.subTest(simbol):
                x = t.pe_fisa(simbol)[3]
                cum = t.incarca(simbol)["pe_trimestre"]["cumulate"]
                zi = max(z for z in cum if z[:1].isdigit())
                self.assertEqual((x.an, x.luni), (int(zi[:4]), cum[zi]["luni"]))
                self.assertEqual(x.acum["venit"], D(cum[zi]["venit"]))
                self.assertTrue(all(re.search(r", p\. \d+", s) and u.startswith("https://") for s, u in x.surse), x)
        # RRC, 9 luni 2026 față de 9 luni 2025 (trimestrul III 2026, p. 13): veniturile 4.245.426.240 față de 3.223.492.160
        # USD, +31,70%; profitul, din pierdere (−35.130.597 USD) în profit: fără procent (pe 6 luni: +21,56%, la fel fără)
        x = t.pe_fisa("RRC")[3]
        self.assertEqual(round(t.variatia(x.acum["venit"], x.inainte["venit"]), 2), D("31.70"))
        self.assertIsNone(t.variatia(x.acum["profit"], x.inainte["profit"]))

    def test_fara_trimestre(self):
        self.assertEqual(t.pe_fisa("NICIUNA"), ())


class PeFisa(unittest.TestCase):
    def test_tabelul(self):
        from mymoneylab import pagina as pg
        mil = {z: {k: v * 10**6 if isinstance(v, int) and k != "luni" else v for k, v in c.items()}
               for z, c in Socoteala.C.items()}
        tt = t.socoteste(mil)
        h = pg.html_trimestre(N(trimestre=(tt, "grupul", "nota firmei")))
        self.assertLess(h.index("T4 2025"), h.index("T3 2026"))
        self.assertIn('<th class=ultimul>T3 2026</th>', h)
        self.assertIn('<td class="minus">−10,0</td>', h)          # pierderea de 10 mil. pe T4 2025, cu roșu
        self.assertIn("nota firmei", h)
        self.assertIn('href="9l.pdf"', h)
        self.assertEqual(pg.html_trimestre(N(trimestre=())), "")
        h = pg.html_trimestre(N(trimestre=(tt, "grupul", "", t.fata_de_anul_trecut(mil))))
        self.assertLess(h.index("9 luni 2026 față de 9 luni 2025"), h.index("Rezultatele pe trimestre"))
        # culoarea variației (pasul 0 al etapei F, 23.11.2026): veniturile față de inflație, profitul pe ±5%; la mouse, regula
        self.assertRegex(h, r'<td>900,0</td><td class="ultimul">1\.000,0</td><td( class="(bine|rau)")? '
                            r'title="pragul rândului 2[^"]*">\+11,1%</td>')
        self.assertIn("<td>13,3%</td><td class=\"ultimul\">9,2%</td><td class=\"minus\">−4,1 p.p.</td>", h)
        self.assertRegex(h, r'<td class="minus rau" title="pragul rândului 1[^"]*">−25,0%</td>')   # profitul, 60 → 45
        self.assertIn('href="9l.pdf"', h)
        self.assertIn("Rezultatele pe trimestre", pg.html_cifre(N(ani=(), per_ani=(), trimestre=(tt, "grupul", ""))))



class CuloareaVariatiei(unittest.TestCase):
    """Pasul 0 al etapei F (autorul, 23.11.2026): pragurile rândurilor 1 și 2 ale scorului, aplicate perioadei."""

    def test_profitul_pe_plus_minus_5(self):
        f = lambda v: t.culoarea_variatiei("profit", v, 6.8)[0]
        self.assertEqual([f(5), f(4.9), f(-4.6), f(-5), f(234.5)], [1, 0, 0, -1, 1])

    def test_veniturile_fata_de_inflatie(self):
        f = lambda v: t.culoarea_variatiei("venit", v, 6.8)[0]
        self.assertEqual([f(11.8), f(11.7), f(6.8), f(6.7), f(-2.6)], [1, 0, 0, -1, -1])
        self.assertIn("6,8%", t.culoarea_variatiei("venit", 1, 6.8)[1])

    def test_celelalte_si_lipsa_fara_culoare(self):
        self.assertEqual(t.culoarea_variatiei("ebitda", 50, 6.8), (0, ""))
        self.assertEqual(t.culoarea_variatiei("profit", None, 6.8), (0, ""))
        self.assertEqual(t.culoarea_variatiei("venit", 20, None), (0, ""))


if __name__ == "__main__":
    unittest.main()
