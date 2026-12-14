"""Locul în grup (etapa F, pasul 1, 23.11.2026): F1, F4 și T4 pe cifre făcute de mână, apoi pe BET-NG."""
import re
import unittest
from decimal import Decimal as D

from mymoneylab import loc_grup as lg


def firma(pe=None, pbv=None, scor_f=None, max_f=None, t4=None, t4_sector=None, vecini=()):
    return {"pe": None if pe is None else D(str(pe)), "pbv": None if pbv is None else D(str(pbv)), "scor_f": scor_f,
            "max_f": max_f, "t4": t4, "t4_sector": t4_sector, "t4_vecini": vecini}


class F1(unittest.TestCase):
    def test_media_rangurilor_lui_ep_si_bp(self):
        # E/P: A 10, B 5, C 20 → ranguri 0,5 · 0 · 1; B/P: A 1, B 0,5, C 0,25 → 1 · 0,5 · 0
        cc = {"A": firma(10, 1), "B": firma(20, 2), "C": firma(5, 4)}
        r = lg.f1(cc)
        self.assertEqual({s: r[s].scor for s in cc}, {"A": 0.75, "B": 0.25, "C": 0.5})
        self.assertEqual({s: r[s].treime for s in cc}, {"A": 2, "B": 0, "C": 1})   # 3 firme: 1 · 1 · 1

    def test_pierderea_are_rangul_cel_mai_mic(self):
        cc = {"A": firma(-5, 1), "B": firma(30, 1), "C": firma(10, 1)}
        r = lg.f1(cc)
        self.assertEqual(r["A"].scor, 0.5 * 0 + 0.5 * 0.5)          # E/P cel mai mic; B/P egal la toate: 0,5
        self.assertIn("pierdere", r["A"].cum)

    def test_fara_cifre_nu_intra(self):
        r = lg.f1({"A": firma(10, 1), "B": firma(None, 1)})
        self.assertIsNone(r["B"].treime)
        self.assertEqual(r["A"].scor, 0.5)                           # singur în rang


class F4(unittest.TestCase):
    def test_scorul_pe_maximul_firmei(self):
        # punctele brute ar pune B sus (+10); pe maxim, A (+8 din 20 = 40%) e peste B (+10 din 49 ≈ 20%)
        cc = {"A": firma(scor_f=8, max_f=20), "B": firma(scor_f=10, max_f=49), "C": firma(scor_f=-5, max_f=33)}
        r = lg.f4(cc)
        self.assertEqual([r[s].treime for s in "ABC"], [2, 1, 0])
        self.assertEqual(r["A"].scor, 0.4)
        self.assertIn("+8 din ±20", r["A"].cum)


class T4(unittest.TestCase):
    def test_doua_ranguri_si_fara_vecini_numai_primul(self):
        cc = {"A": firma(t4=0.10, t4_sector=0.05, vecini=("B",)), "B": firma(t4=0.20, t4_sector=-0.05, vecini=("A",)),
              "C": firma(t4=-0.10)}
        r = lg.t4(cc)
        # (a): C 0, A 0,5, B 1; (b) numai A și B: B 0, A 1
        self.assertEqual(r["A"].scor, (0.5 + 1) / 2)
        self.assertEqual(r["B"].scor, (1 + 0) / 2)
        self.assertEqual(r["C"].scor, 0)
        self.assertIn("fără vecini", r["C"].cum)

    def test_fara_sase_luni(self):
        self.assertIsNone(lg.t4({"A": firma(t4=0.1), "B": firma()})["B"].scor)


class LoculSiCifra(unittest.TestCase):
    """Observația 2 a autorului (23.11.2026): locul și cifrele la vedere, nu numai la mouse."""

    def test_locul_1_e_scorul_cel_mai_mare_iar_egalitatea_imparte_locul(self):
        cc = {"A": firma(scor_f=8, max_f=20), "B": firma(scor_f=4, max_f=10), "C": firma(scor_f=-5, max_f=33)}
        r = lg.f4(cc)
        self.assertEqual({s: (r[s].loc, r[s].din) for s in cc}, {"A": (1, 3), "B": (1, 3), "C": (3, 3)})
        self.assertEqual(r["C"].cifra, "−5 din ±33")
        self.assertEqual(lg.f4({"A": firma(scor_f=0, max_f=42)})["A"].cifra, "0 din ±42")

    def test_cifrele_pe_scurt(self):
        cc = {"A": firma(10, 1), "B": firma(-20, 2)}
        self.assertEqual(lg.f1(cc)["A"].cifra, "P/E 10,00 · P/BV 1,00")
        self.assertEqual(lg.f1(cc)["B"].cifra, "P/E −20,00 pierdere · P/BV 2,00")
        cc = {"A": firma(t4=0.123, t4_sector=-0.031, vecini=("B",)), "B": firma(t4=0.2, t4_sector=0.031, vecini=("A",)),
              "C": firma(t4=-0.05)}
        r = lg.t4(cc)
        self.assertEqual(r["A"].cifra, "+12,3% · față de vecini −3,1 p.")
        self.assertEqual(r["C"].cifra, "−5,0%")
        self.assertEqual([r[s].loc for s in "BAC"], [1, 2, 3])

    def test_fara_cifre_fara_loc(self):
        self.assertIsNone(lg.f1({"A": firma(10, 1), "B": firma(None, 1)})["B"].loc)


class Treimile(unittest.TestCase):
    def test_13_firme_4_5_4(self):
        cc = {f"S{i:02d}": firma(scor_f=i, max_f=40) for i in range(13)}
        tt = [x.treime for x in lg.f4(cc).values()]
        self.assertEqual((tt.count(0), tt.count(1), tt.count(2)), (4, 5, 4))


class Istorie(unittest.TestCase):
    """P/BV față de istoria firmei (F5, componenta 2): mai mic raport, loc mai bun; fără mediană, în afara rangului."""

    def test_raportul_mai_mic_e_primul(self):
        cc = {"A": firma(pbv=1, **{}), "B": firma(pbv=3), "C": firma(pbv=2)}
        for s, m in (("A", 2), ("B", 1), ("C", 4)):          # rapoarte: A 0,5, B 3, C 0,5 → A și C la egalitate
            cc[s]["mediana_pbv"] = D(m)
        r = lg.istorie(cc)
        self.assertEqual({s: r[s].loc for s in cc}, {"A": 1, "C": 1, "B": 3})
        self.assertEqual(r["B"].cifra, "de 3,00 ori mediana")

    def test_fara_mediana(self):
        cc = {"A": {**firma(pbv=1), "mediana_pbv": None}}
        self.assertIsNone(lg.istorie(cc)["A"].loc)


class F5(unittest.TestCase):
    """Clasamentul după ce a mers (`docs/Jurnal-forecast.md`, „Planul F5”): ½ × F1 + ½ × istoria; fără mediană, F1."""

    def test_media_si_fara_mediana(self):
        cc = {"A": {**firma(10, 1), "mediana_pbv": D(2)}, "B": {**firma(20, 2), "mediana_pbv": D(1)},
              "C": {**firma(5, 4), "mediana_pbv": None}}
        # F1 (din testul de sus): A 0,75, B 0,25, C 0,5; istoria: A 0,5 (1), B 2 (0) → ranguri A 1, B 0
        r = lg.f5(cc)
        self.assertEqual(r["A"].scor, (0.75 + 1) / 2)
        self.assertEqual(r["B"].scor, (0.25 + 0) / 2)
        self.assertEqual(r["C"].scor, 0.5)
        self.assertIn("numai F1", r["C"].cum)
        self.assertEqual([r[s].loc for s in "ACB"], [1, 2, 3])


class PeBetNg(unittest.TestCase):
    """Pe datele de azi: clasamentul pe pagina BET-NG, sub tabelul firmelor, cu toate 13 firmele, în ordinea lui."""

    def test_tabelul(self):
        from mymoneylab import pagina as pg
        h = pg.html_indice("BET-NG")
        m = re.search(r'<table class="scor-macro loc-grup filtrabil">(.*?)</table>', h, re.S)
        self.assertIsNotNone(m)
        rr = re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(1))[1:]
        self.assertEqual(len(rr), 13)
        capt = pg.captive(pg.linii_indici(pg._componenta_indici()["indici"]["BET-NG"]))
        vand = [r for r in rr if "fără loc" not in r]
        self.assertEqual(len(vand), 13 - len(capt))                  # greu de vândut: fără loc (adaosul F5)
        locuri = [int(re.findall(r'<td data-f="(\d+)" title=', r)[0]) for r in vand]
        self.assertEqual(locuri, sorted(locuri))                     # în ordinea clasamentului
        self.assertEqual(locuri[0], 1)
        self.assertEqual(rr[len(vand):], [r for r in rr if "fără loc" in r])   # la sfârșit
        self.assertTrue(all(re.search(r'<b>\d+ din ' + str(len(vand)) + '</b>', r) for r in vand))
        for k in ("Clasamentul", "cât de ieftină în grup", "P/BV față de istoria ei", "RSI"):
            self.assertIn(k, m.group(1))
        self.assertNotIn(">F4<", m.group(1))                         # scoase: nemăsurate sau amestecate
        self.assertNotIn(">T4<", m.group(1))
        self.assertIn('<th data-col="0">Simbolul</th>', m.group(1))  # ▾ pe simbol
        self.assertIn('data-ordine="2"', m.group(1))                 # ⇅
        self.assertIn('<a href="/actiuni?simbol=SNN"><b>SNN</b></a>', m.group(1))
        self.assertIn("Nuclearelectrica", m.group(1))
        self.assertIn("Ce nu intră în clasament", h)
        self.assertIn("Planul F5", h)
        self.assertGreater(h.index("loc-grup filtrabil"), h.index("indici filtrabil"))   # sub tabelul firmelor
        self.assertNotIn("loc-fond", h)                                   # tabelul fondurilor, numai pe BET-FI
        self.assertNotIn("loc-grup filtrabil", pg.html_indice("BET-FI"))   # pe BET-FI, cel al fondurilor (`PeBetFi`)

    def test_dividendul_ca_informatie(self):
        """DY, lângă RSI, ca informație (autorul, 23.11.2026: „măcar să iau dividend pe ea”): cifra din linie, fără loc."""
        from mymoneylab import pagina as pg
        h = pg.html_indice("BET-NG")
        m = re.search(r'<table class="scor-macro loc-grup filtrabil">(.*?)</table>', h, re.S)
        self.assertIn('data-ordine="7"', m.group(1))
        self.assertRegex(m.group(1), r'>DY<br><span class="um">informație</span>')
        rr = re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(1))[1:]
        self.assertTrue(all(len(re.findall(r"<td", r)) == 8 for r in rr))   # simbol, firmă, 3 locuri, F6, RSI, DY
        linia = dict((c.nume, c.valoare) for c in pg.linii_indici(["TEL"])["TEL"][1])
        tel = next(r for r in rr if "simbol=TEL" in r)
        self.assertTrue(tel.endswith(f'<td data-f="{linia["DY"]}">{linia["DY"]}%</td>'))
        self.assertIn("pentru ce primești cât ții acțiunea", h)                # „Cum se citește”


def fond(pvuan=None, mediana=None):
    return {"pvuan": pvuan, "mediana_pvuan": mediana}


class Fond(unittest.TestCase):
    """Locul în grup pe BET-FI (planul aprobat pe 2.12.2026, secțiunea 2): ½ × rangul P/VUAN în grup + ½ × rangul
    P/VUAN / mediana proprie pe 10 ani; pe cifre făcute de mână."""

    def test_doua_ranguri_si_media(self):
        # P/VUAN: A 0,3, B 0,6, C 0,5 → în grup A 1, C 0,5, B 0; față de istorie: A 0,3/0,25 = 1,2, B 0,6/0,8 = 0,75,
        # C 0,5/0,5 = 1 → B 1, C 0,5, A 0
        r = lg.fond({"A": fond(0.3, 0.25), "B": fond(0.6, 0.8), "C": fond(0.5, 0.5)})
        self.assertEqual({s: r["grup"][s].scor for s in "ABC"}, {"A": 1, "B": 0, "C": 0.5})
        self.assertEqual({s: r["istorie"][s].scor for s in "ABC"}, {"A": 0, "B": 1, "C": 0.5})
        self.assertEqual({s: r["F5-fond"][s].scor for s in "ABC"}, {"A": 0.5, "B": 0.5, "C": 0.5})
        self.assertEqual(r["istorie"]["B"].cifra, "de 0,75 ori mediana")
        self.assertEqual(r["grup"]["A"].cifra, "P/VUAN 0,30")
        self.assertIn("½ × P/VUAN în grup 1,00 + ½ × P/VUAN față de istorie 0,00 = 0,50", r["F5-fond"]["A"].cum)

    def test_cinci_fonduri_1_3_1(self):
        r = lg.fond({s: fond(0.3 + i / 10, 0.5) for i, s in enumerate("ABCDE")})["F5-fond"]
        self.assertEqual([r[s].loc for s in "ABCDE"], [1, 2, 3, 4, 5])
        self.assertEqual([r[s].treime for s in "ABCDE"], [2, 1, 1, 1, 0])
        self.assertEqual(r["A"].din, 5)

    def test_fara_mediana_numai_grupul_si_fara_pvuan_fara_loc(self):
        r = lg.fond({"A": fond(0.3, None), "B": fond(0.6, 0.6), "C": fond(None, 0.5)})
        self.assertEqual(r["F5-fond"]["A"].scor, 1)
        self.assertIn("numai P/VUAN în grup", r["F5-fond"]["A"].cum)
        self.assertIsNone(r["istorie"]["A"].loc)
        self.assertIsNone(r["F5-fond"]["C"].loc)
        self.assertIn("fără P/VUAN", r["F5-fond"]["C"].cum)

    def test_aceeasi_regula_ca_proba_pe_istoric(self):
        """Pe pagină, aceeași socoteală ca în proba pe istoric (`proba_loc_fonduri.scoruri_la`), pe o lună cu 36 de luni
        de istorie constantă (mediana = cifra lunilor de dinainte)."""
        from mymoneylab import proba_loc_fonduri as plf
        inainte = {"A": 0.40, "B": 0.70, "C": 0.50, "D": 0.45, "E": 0.60}
        azi = {"A": 0.35, "B": 0.66, "C": 0.52, "D": 0.40, "E": 0.48}
        luni = [f"{2020 + i // 12}-{i % 12 + 1:02d}" for i in range(37)]
        rr = {s: {**{l: inainte[s] for l in luni[:-1]}, luni[-1]: azi[s]} for s in azi}
        p = plf.scoruri_la(rr, luni[-1])
        r = lg.fond({s: fond(azi[s], inainte[s]) for s in azi})
        for s in azi:
            self.assertAlmostEqual(r["F5-fond"][s].scor, p[s][0])
            self.assertAlmostEqual(r["grup"][s].scor, p[s][1])
            self.assertAlmostEqual(r["istorie"][s].scor, p[s][2])


class PeBetFi(unittest.TestCase):
    """Pe datele de azi: tabelul fondurilor pe pagina BET-FI, cu verdictul probei lângă el."""

    def test_tabelul(self):
        from mymoneylab import fundamental_scor as fs, pagina as pg
        h = pg.html_indice("BET-FI")
        m = re.search(r'<table class="scor-macro loc-grup loc-fond filtrabil">(.*?)</table>', h, re.S)
        self.assertIsNotNone(m)
        rr = re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(1))[1:]
        ss = pg._componenta_indici()["indici"]["BET-FI"]
        self.assertEqual(len(rr), len(ss))
        capt = pg.captive(pg.linii_indici(ss))
        vand = [r for r in rr if "fără loc" not in r]
        locuri = [int(re.findall(r'<td data-f="(\d+)" title=', r)[0]) for r in vand]
        self.assertEqual(locuri, sorted(locuri))
        self.assertEqual(len(vand), len(ss) - len(capt))
        self.assertTrue(all("nu se aplică" in r for r in rr))           # F6
        self.assertTrue(all(len(re.findall(r"<td", r)) == 8 for r in rr))   # simbol, fond, 3 locuri, F6, RSI, DY
        for k in ("Clasamentul", "P/VUAN în grup", "P/VUAN față de istoria lui", "rândul 36"):
            self.assertIn(k, m.group(1))
        self.assertIn("n-a trecut: e descriere, nu semnal", h)          # verdictul, lângă tabel
        self.assertIn("secțiunea 6", h)
        self.assertIn('href="/manual?c=f_f5_fond"', h)
        self.assertLess(h.index("verdict-fond"), h.index("loc-fond filtrabil"))
        self.assertGreater(h.index("loc-fond filtrabil"), h.index("indici filtrabil"))   # sub tabelul fondurilor
        # cifrele, fără una nouă: P/VUAN = coloana P/VUAN, mediana = cea din rândul 36
        cc = pg.cifre_grup(ss)
        for s in ss:
            linia = dict((c.nume, c.valoare) for c in pg.linii_indici([s])[s][1])
            self.assertEqual(pg._f(cc[s]["pvuan"]), linia["P/VUAN"])
            r36 = next(r for r in fs.randuri(s) if r.nr == 36)
            self.assertIn(f"față de mediana {fs._n(cc[s]['mediana_pvuan'])} (", r36.cifra)


class Semne(unittest.TestCase):
    """O deții: celula simbolului în violet metalic (clasa „detii-celula”, 25.11.2026); ⚠ greu de vândut, lângă simbol, pe ambele
    tabele; ▾ pe simbol în tabelul mare."""

    def test_semnele(self):
        from mymoneylab import pagina as pg
        from mymoneylab.pagina import Coloana
        ll = (Coloana("Lichid", "150", "x", "y", "Firma", sens=-1, regula="r"),)
        linii = {"AAA": (True, ll), "BBB": (True, (Coloana("Lichid", "0,5", "x", "y", "Firma", sens=1, regula="r"),))}
        self.assertEqual(set(pg.captive(linii)), {"AAA"})
        s = pg.semne_firma("AAA", {"AAA": {"cantitate": 10}}, pg.captive(linii))
        self.assertNotIn("detii", s)                                             # nu mai e un semn
        self.assertIn('class="captiv"', s)
        self.assertIn('<a class="detii" href="/actiuni?simbol=AAA" title="o deții: 10 titluri"><b>AAA</b></a>',
                      pg.simbol_firma("AAA", {"AAA": {"cantitate": 10}}))
        self.assertEqual(pg.simbol_firma("BBB", {}), '<a href="/actiuni?simbol=BBB"><b>BBB</b></a>')
        self.assertEqual(pg.semne_firma("BBB", {}, pg.captive(linii)), "")
        h = pg.tabel_firme(["AAA", "BBB"], linii, {}, tale={"BBB": {"cantitate": 1}})
        self.assertIn('<th data-col="0"', h)
        self.assertRegex(h, r'<td class="st" data-f="AAA" title="[^"]*"><a [^>]+><b>AAA</b></a><span class="captiv"')
        self.assertRegex(h, r'<td class="st detii-celula" data-f="BBB\|\(acțiunile mele\)" title="[^"]*"><a class="detii" [^>]+><b>BBB</b></a></td>')
        self.assertNotIn("●", h)
        self.assertIn("(celula în violet metalic): o deții", h)
        self.assertEqual(pg.detii_celula("BBB", {}), "")
        self.assertIn('<td class="st" data-f="AAA"', h)                          # AAA, nedeținută: fără violet


if __name__ == "__main__":
    unittest.main()
