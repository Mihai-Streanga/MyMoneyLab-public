import json
import re
import tempfile
import unittest
from pathlib import Path

from mymoneylab import manual, pagina
from mymoneylab import pagina_analize as pa


class Stare(unittest.TestCase):
    def test_neinceput_fara_eveniment(self):
        f = next(x for x in pa.FORECASTURI["fundamentala"] if not x.eveniment)
        self.assertTrue(pa.stare(f).startswith("neînceput"))

    def test_f1_f3_f4_au_planul_scris(self):
        ff = {x.cod: x for x in pa.FORECASTURI["fundamentala"]}
        self.assertIn("planul scris (docs/Jurnal-forecast.md, „Planurile F1–F4”)", pa.stare(ff["F3"]))
        from mymoneylab import comparatie_grup       # F1, F4 înainte de prima scriere (scrise din 28.11.2026)
        for c in ("F1", "F4"):
            self.assertIn("Planurile F1–F4", comparatie_grup.stare(c, ff[c].plan, randuri=[]), c)
            s = pa.stare(ff[c])
            self.assertTrue("planul scris" in s or "scriere" in s or "scrieri" in s, (c, s))
        for x in pa.FORECASTURI["tehnica"]:            # planul tehnic, pasul 4, ideea 3
            self.assertIn("Planurile T1–T4", x.plan, x.cod)
            if not x.eveniment or x.eveniment != "T4":                 # T4 se scrie din 28.11.2026
                self.assertIn("Planurile T1–T4", pa.stare(x), x.cod)
            self.assertTrue(x.scriere, x.cod)
        self.assertEqual(pa.stare(pa.Forecast("X", "", "", "")), "neînceput: planul se scrie înaintea primei scrieri")

    def test_p9_scrise_si_judecate(self):
        f = next(x for x in pa.FORECASTURI["fundamentala"] if x.eveniment == "P9")
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            j, r, du = Path(d) / "j.jsonl", Path(d) / "r.csv", Path(d) / "d.jsonl"
            j.write_text('{"eveniment": "P9", "regula": "s1_persistenta", "simbol": "TGN"}\n'
                         '{"eveniment": "P9", "regula": "reper_naiv_p9", "simbol": "TGN"}\n'
                         '{"eveniment": "P9", "regula": "s1_persistenta", "simbol": "PE"}\n', encoding="utf-8")
            r.write_text("simbol,profit_9l\nTGN,1\nSNP,2\n", encoding="utf-8")
            self.assertEqual(pa.stare(f, j, r, du), "2 scrise înainte; 1 judecate")
            r.write_text("simbol,profit_9l\nSNP,2\n", encoding="utf-8")
            self.assertEqual(pa.stare(f, j, r, du), "2 scrise înainte; nejudecat încă")


class Pagina(unittest.TestCase):
    def test_trei_butoane_forecast_si_metoda(self):
        for ce, _ in pa.ANALIZE:
            cod, h = pagina.raspuns_analize(f"ce={ce}")
            self.assertEqual(cod, 200)
            self.assertIn('<a href="/analize" class="activ">Analize</a>', h)
            for k, _ in pa.ANALIZE:
                self.assertIn(f'href="/analize?ce={k}"', h)
            for parte in ('id="forecast"', 'id="metoda"'):
                self.assertIn(parte, h)
            self.assertIn(f'href="/manual?capitol={ce}"', h)

    def test_macro_numai_generala(self):
        """Pasul 6 al planului macro: sus sinteza, scorul, ce s-a schimbat; apoi secțiunile; jos, forecasturile
        generale; nicio firmă."""
        _, h = pagina.raspuns_analize("ce=macro")
        ordinea = [h.index(x) for x in ('id="sinteza"', 'id="scor"', 'id="regim"', 'id="schimbari"', 'id="cifre"', 'id="stiri"',
                                         'id="cat-conteaza"', 'id="sectiuni"', 'id="forecast"', 'id="metoda"')]
        self.assertEqual(ordinea, sorted(ordinea))
        self.assertNotIn("/actiuni?simbol=", h)
        self.assertNotIn("lipsește: regulile pe firmă", h)
        self.assertEqual([f.cod for f in pa.FORECASTURI["macro"]], ["M1", "M2", "M4", "M5"])
        self.assertEqual(h.count('<details class="sectiune"'), len(manual.CAPITOLE["macro"].sectiuni))
        self.assertIn(manual.CAPITOLE["macro"].sinteza[0][:60], h)
        from mymoneylab import macro_scor                 # B71: sinteza spune că e ediția, nu ziua de azi
        self.assertIn(f"Ediția din {macro_scor.EDITIA}, scrisă la raportul BNR", h)

    def test_fundamentala_numai_generala(self):
        """Pasul 6 al planului fundamental: sus, pe scurt, cu P/BV în față; bursa întreagă; grila; cât contează;
        secțiunile pliate; jos, F1–F4 cu planul și starea; nicio firmă."""
        from mymoneylab import fundamental_scor as fs
        _, h = pagina.raspuns_analize("ce=fundamentala")
        ordinea = [h.index(x) for x in ('id="sinteza"', 'id="bursa"', 'id="scor"', 'id="evenimente"',
                                         'id="cat-conteaza"', 'id="sectiuni"', 'id="forecast"', 'id="metoda"')]
        self.assertEqual(ordinea, sorted(ordinea))
        self.assertLess(h.index("În față: P/BV"), h.index('id="bursa"'))
        self.assertNotIn("/actiuni?simbol=", h)
        for s in fs.FIRME:                          # nicio firmă cu scor, nici în grilă
            jos = h.split('id="sinteza"', 1)[1]
            self.assertNotRegex(jos, rf">{s}<|simbol={s}\b", s)
            # „BVB” e și numele bursei („ultimul buletin BVB”; fișa BVB, 4.12.2026): rămâne numai verificarea de mai sus
            if len(s) > 1 and s != "BVB":           # „M” (MedLife) e și litera formulei Beneish: „M = −4,84 + …”
                # ca vorbă întreagă: „AQ” (Aquila) e și începutul lui „AQI”, indicele Beneish (fișa AQ, 3.12.2026)
                self.assertNotRegex(jos, rf"(?<![A-Za-z0-9]){s}(?![A-Za-z0-9])", s)
        c = manual.CAPITOLE["fundamentala"]
        self.assertEqual(h.count('<details class="sectiune"'), len(c.sectiuni))
        self.assertIn("".join(pagina.corp_sectiune(c.sectiuni[1])), h)     # același text ca Manualul
        self.assertIn('href="/forecasturi#fundamentala"', h)      # forecasturile, pe pagina lor (autorul, 20.11.2026)

    def test_tehnica_numai_generala(self):
        """Pasul 6 al planului tehnic: sus, pe scurt, cu proba pe BVB în față; piața întreagă; grila; cât contează;
        intrarea și ieșirea; familiile pliate; jos, T1–T4 cu planul și starea; nicio firmă."""
        _, h = pagina.raspuns_analize("ce=tehnica")
        ordinea = [h.index(x) for x in ('id="sinteza"', 'id="piata"', 'id="grila"', 'id="cat-conteaza"',
                                         'id="intrare-iesire"', 'id="sectiuni"', 'id="forecast"', 'id="metoda"')]
        self.assertEqual(ordinea, sorted(ordinea))
        self.assertLess(h.index("Ce a arătat proba pe trecut"), h.index('id="piata"'))
        self.assertNotIn("/actiuni?simbol=", h)
        self.assertNotIn("TGN", h.split('id="sinteza"', 1)[1])
        c = manual.CAPITOLE["tehnica"]
        self.assertEqual(h.count('<details class="sectiune"'), len(c.sectiuni))
        self.assertIn("".join(pagina.corp_sectiune(c.sectiuni[8])), h)     # același text ca Manualul
        self.assertIn('href="/forecasturi#tehnica"', h)
        self.assertNotIn("Urmează: întâi Macro", h)

    def test_grila_tehnica_zece_familii_cu_regula_din_capitol(self):
        from mymoneylab import analiza_tehnica as at
        c = manual.CAPITOLE["tehnica"]
        self.assertEqual([g.familia for g in at.GRILA], list(range(1, len(c.sectiuni) + 1)))
        h = pagina.html_grila_tehnic(c)
        self.assertEqual(h.count("<tr><td>"), len(c.sectiuni))
        for s in c.sectiuni:
            self.assertIn(pagina._e(s.semnale[0]), h)
        for x in ("golden / death cross", "market breadth", "PEAD", "selling climax", "Williams %R", "Elliott"):
            self.assertIn(x, h)

    def test_cat_conteaza_semn_toate_20_din_proba(self):
        """Pasul 4, ideea 2: aceleași 20 de semne ca proba, în ordinea ei; V3 n-are minus."""
        from mymoneylab import analiza_tehnica as at, scor_tehnic as st
        self.assertEqual([x[0] for x in at.PROBA], [r.cod for r in st.RANDURI])
        for x in at.PROBA:
            self.assertEqual(x[6] is None, st.COD[x[0]].doar_plus, x[0])
        h = pagina.html_cat_conteaza_tehnic(manual.CAPITOLE["tehnica"])
        self.assertEqual(h.count("<tr><td>"), 20)
        self.assertIn("<b>+4,4</b>", h)                 # O1, peste zgomot
        self.assertIn("<b>−10,3</b>", h)                # N1, invers
        self.assertEqual(sorted(k for _, _, cc in at.GRUPURI_PROBA for k in cc), sorted(r.cod for r in st.RANDURI))
        self.assertEqual(set(at.SEMNE_PE_INTELES), {r.cod for r in st.RANDURI})

    def test_piata_tehnic_cu_termen(self):
        from datetime import date
        from mymoneylab import piata_tehnic as pt
        z = [date(2025, 1, 1)]
        bet = pt.Seria("BET", date(2026, 10, 30), 110.0, "urcare", 100.0, 99.0, None, 0.1, 0.2, 0.01, 120.0,
                       date(2026, 8, 19), 120.0, date(2026, 8, 19))
        etf = pt.Seria("TVBETETF, cu dividende", date(2026, 11, 19), 58.0, "fără direcție", 54.0, 53.0,
                       ("urcare", date(2026, 11, 19), 58.0, 55.0), None, None, None, 62.0, date(2026, 7, 23),
                       60.0, date(2026, 9, 1))
        p = pt.Piata((bet, etf), (54, 89), (date(2026, 11, 19), 34, 35, 12))
        h = pagina.html_piata_tehnic(p, date(2026, 11, 20), date(2026, 11, 19))
        self.assertIn("la zi până la 30.11.2026", h)
        self.assertNotIn("de reactualizat", h)
        self.assertIn("54 din 89 de titluri", h)
        self.assertIn("<b>fără direcție</b>", h)          # seria de bază, ETF-ul
        self.assertIn("Urcarea e largă", h)
        self.assertIn("„urcă”", h)                      # BET alături
        h = pagina.html_piata_tehnic(p, date(2026, 12, 1), date(2026, 11, 30))
        self.assertEqual(h.count("de reactualizat"), 3)       # BET, ETF-ul și lățimea
        self.assertIn("Lipsește", pagina.html_piata_tehnic(None, date(2026, 11, 20), None))

    def test_intrare_iesire_un_singur_text(self):
        from mymoneylab import analiza_tehnica as at
        h = pagina.html_intrare_iesire_general()
        self.assertIn("<b>Proba pe trecut: n-a trecut.</b>", h)
        self.assertIn("<code>intrare_iesire.py</code>", h)
        self.assertTrue(at.REGULA_II.startswith("**Regula**"))

    def test_grila_32_de_randuri_cu_sursa_baza_si_evenimentele(self):
        from mymoneylab import fundamental_scor as fs, urmeaza as u
        h = pagina.html_grila_fundamental()
        # 32 de rânduri, evenimentele, apoi la bănci: 2, 15, 30 (altă definiție, altă pondere) și 33–35; la fonduri:
        # 2, 12, 25, 27, 28, 30 (altă definiție) și 36–38
        self.assertEqual(h.count("<tr><td>"), 32 + len(u.EVENIMENTE) + 6 + 9)
        for nr, nume in fs.STANDARD.items():
            self.assertIn(pagina._e(nume), h, nr)
        self.assertEqual(h.count("de la −3 la +3"), 5)                 # 1, 9, 13; la bănci, 33; la fonduri, 36
        self.assertIn("De aceea 14 din cele 32 de rânduri nu se aplică", h)
        self.assertIn("De aceea 20 din cele 32 de rânduri nu se aplică", h)
        self.assertIn("Maximul la un fond: ±20", h)
        self.assertIn("Maximul la o bancă: ±37", h)
        self.assertIn("din date, 11 rânduri, 19 puncte; din date, neadusă încă, 7 rânduri, 8 puncte; din documente, "
                      "14 rânduri, 22 puncte", h)       # pasul 1: 18, 8 și 23; rândul 32 din date: 19, 8, 22

    def test_bursa_intreaga_cu_termen(self):
        from datetime import date
        luni = {"2026-09": {"pe": 14.28, "pbv": 2.02, "dy": 2.13}, "2026-10": {"pe": 16.82, "pbv": 2.37, "dy": 1.99}}
        d = {"sursa": "buletinul", "citit": "2026-11-19", "luni": luni}
        h = pagina.html_bursa_intreaga(d, date(2026, 12, 31))
        self.assertIn("la zi până la 31.12.2026", h)
        self.assertIn("2 luni", h)
        self.assertLess(h.index("P/BV"), h.index("P/E (prețul"))
        self.assertIn("de reactualizat", pagina.html_bursa_intreaga(d, date(2027, 1, 1)))
        self.assertIn("Lipsește", pagina.html_bursa_intreaga({}, date(2026, 11, 19)))

    def test_luni(self):
        self.assertEqual([pagina._luni(n) for n in (2, 19, 20, 100, 118, 120)],
                         ["2 luni", "19 luni", "20 de luni", "100 de luni", "118 luni", "120 de luni"])

    def test_starea_pietei_explicata_pe_trei_intrebari(self):
        """Autorul, 19.11.2026: „trebuie explicat mai clar: față de ce, cum e gândită”."""
        h = pagina.html_regim()
        for x in ("Lumea caută risc sau fuge de el?", "urcă, coboară sau se plimbă?", "agitată sau liniștită?",
                  "Cum se hotărăște", "Cifrele de acum", "pragul de 20", "media pe 200 de ședințe", "mediana pe 5 ani"):
            self.assertIn(x, h)

    def test_m5_are_stare_din_jurnal(self):
        f = next(x for x in pa.FORECASTURI["macro"] if x.cod == "M5")
        self.assertFalse(pa.stare(f).startswith("neînceput"))

    def test_analiza_necunoscuta(self):
        self.assertEqual(pagina.raspuns_analize("ce=xyz")[0], 404)


if __name__ == "__main__":
    unittest.main()


class PaginaForecast(unittest.TestCase):
    """Pagina „Forecast” (decizia autorului, 20.11.2026): forecasturile ies din cele trei analize, într-o pagină a lor;
    „Acum”, refăcut la fiecare deschidere și la „Actualizează cifrele”, lângă jurnal, care nu se rescrie."""

    def test_in_bara_toate_forecasturile_acum_si_pe_firme(self):
        cod, h = pagina.raspuns_forecasturi("")
        self.assertEqual(cod, 200)
        self.assertIn('<a href="/forecasturi" class="activ">Forecast</a>', h)
        self.assertIn('href="/forecasturi?actualizeaza=acum"', h)
        ordinea = [h.index(x) for x in ('id="acum"', 'id="macro"', 'id="fundamentala"', 'id="tehnica"',
                                         'id="pe-firme"')]
        self.assertEqual(ordinea, sorted(ordinea))
        for ff in pa.FORECASTURI.values():
            for f in ff:
                self.assertIn(f"<td><b>{pagina.MAN_COD.get(f.cod, f.cod)}</b></td>", h)   # F5, F6: legătura la manual
        self.assertIn("Două lucruri diferite", h)
        self.assertNotIn("py -m", h)
        for f in pa.pe_firme():
            self.assertIn(f'href="/actiuni?simbol={f.simbol}"', h)

    def test_linia_pe_scurt_si_pliatele(self):
        """Pasul 3 al planului forecasturilor (aprobat 20.11.2026): sus, fiecare forecast pe un rând, întâi stările;
        E6 și E12 lângă F1, cu „n-a trecut proba”; „F2 · trim. III 2026” în loc de P9; pe fiecare analiză, „pe scurt”
        la vedere și restul pliat."""
        _, h = pagina.raspuns_forecasturi("")
        linia = h[h.index('id="acum"'):h.index('id="macro"')]
        coduri = re.findall(r'<td><b><a href="#[a-z]+">([A-Z0-9]+)</a></b></td>', linia)
        self.assertEqual(tuple(coduri), pa.LINIA)
        self.assertEqual(coduri[:2], ["M1", "T1"])
        self.assertEqual(set(coduri), set(pa.toate()))
        self.assertEqual(set(pa.DECIZII), set(pa.toate()))
        self.assertIn("La ce decizie ajută", linia)
        # așezarea analizelor (autorul, 21.11.2026): sinteza, acum, cât au nimerit, secțiunile, linia, metoda
        ordinea = [h.index(x) for x in ('id="sinteza"', 'id="acum"', 'id="judecate"', 'id="sectiuni"', 'id="ce-e"',
                                         'id="pe-firme"', 'id="linia"', 'id="metoda"')]
        self.assertEqual(ordinea, sorted(ordinea))
        self.assertIn("Pe scurt.", h[h.index('id="sinteza"'):h.index('id="acum"')])
        self.assertIn('href="/rapoarte/fisier?ce=forecast&format=pdf"', h)
        f = h[h.index('id="fundamentala"'):h.index('id="tehnica"')]
        self.assertLess(f.index("<td><b>F1</b></td>"), f.index("<td><b>E6</b></td>"))
        self.assertLess(f.index("<td><b>E12</b></td>"), f.index("<td><b>F2</b></td>"))
        self.assertIn("n-a trecut proba pe istoric", f)
        for i, (ce, t) in enumerate(pa.ANALIZE, 2):                     # secțiuni pliate, numerotate
            self.assertIn(f'<details class="sectiune" id="{ce}"><summary>{i}. {t}</summary><p><b>Pe scurt.</b>', h)
        self.assertIn('<details class="sectiune" id="pe-firme"><summary>5. Pe firme', h)
        p = h[h.index('id="pe-firme"'):]
        self.assertNotIn("<td>P9</td>", p)
        if pa.pe_firme():
            self.assertIn("<td>F2 · trim. III 2026</td>", p)
        self.assertNotIn("Din jurnalul vechi", h)

    def test_e6_e12_starea_din_jurnal(self):
        rand = lambda **x: json.dumps({"scris": "2026-11-13", "date_pana_la": "2026-11-13", "simbol": "AA", **x})
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            j = Path(d) / "j.jsonl"
            j.write_text("\n".join((rand(eveniment="E6", regula="reper_naiv", p="0.41"),
                                     rand(eveniment="E6", regula="ponderi_egale", p="0.5"),
                                     rand(eveniment="E6", regula="reper_naiv", p="0.41", simbol="BB"),
                                     rand(eveniment="P9", regula="s1_persistenta", p="0.8"))) + "\n", encoding="utf-8")
            self.assertEqual(pa.vechi_acum(j), {"E6": ("2026-11-13", 0.41, 2, 1)})
            self.assertEqual(pa.stare(pa.toate()["E6"], j), "3 scrise înainte, ultima scriere 13.11.2026 (2 cu reperul, "
                             "1 cu regula); nejudecat încă (primele rezultate după 13.05.2027)")
            self.assertEqual(pa.stare(pa.toate()["E12"], j), "nimic scris încă")

    def test_analizele_trimit_la_ea(self):
        for ce, _ in pa.ANALIZE:
            _, h = pagina.raspuns_analize(f"ce={ce}")
            self.assertIn(f'href="/forecasturi#{ce}"', h)
            self.assertNotIn("<th>Starea jurnalului</th>", h)

    def test_pe_firme_din_jurnal_cu_rezultatul(self):
        rand = lambda **x: json.dumps({"scris": "2026-11-18", "date_pana_la": "2026-08-27", "eveniment": "P9", **x})
        with tempfile.TemporaryDirectory() as d:
            j, r = Path(d) / "j.jsonl", Path(d) / "r.csv"
            j.write_text("\n".join((rand(simbol="AA", p="0.80", regula="s1_persistenta"),
                                    rand(simbol="AA", p="0.55", regula="reper_naiv_p9"),
                                    rand(simbol="BB", p="0.20", regula="s1_persistenta", date_pana_la="2026-08-20"),
                                    rand(simbol="BB", p="0.41", regula="reper_naiv", eveniment="E6",
                                         scris="2026-11-13"))) + "\n", encoding="utf-8")
            r.write_text("simbol,profit_9l,profit_9l_an_trecut\nAA,10,8\n", encoding="utf-8")
            ff = pa.pe_firme(j, r)
            self.assertEqual([(f.simbol, f.sanse, f.iesit) for f in ff],
                             [("AA", (("s1_persistenta", 0.8), ("reper_naiv_p9", 0.55)), True),
                              ("BB", (("s1_persistenta", 0.2),), None)])
            self.assertEqual(pa.vechi(j), (1, "2026-11-13"))


class ForecastPdf(unittest.TestCase):
    def test_pdf_fara_butoane_cu_sectiunile_deschise(self):
        t = pagina.corp_forecast(tipar=True)
        self.assertIn("<h1>MyMoneyLab — forecasturile</h1>", t)
        self.assertNotIn("/rapoarte/fisier", t)
        self.assertNotIn("actualizeaza=acum", t)
        self.assertNotIn('<details class="sectiune"', t)
        self.assertEqual(pagina.fisierul("ce=forecast&format=xlsx")[0], 400)
