"""Analiza fundamentală în aplicație: pe pagina companiei (autorul, 16.11.2026), făcută din documentul din `docs/`."""
import html
import re
import unittest

from mymoneylab import analize, manual, pagina, prima_pagina as pp
from tests.test_prima_pagina import rand


class Convertorul(unittest.TestCase):
    def test_titluri_paragrafe_liste_tabele(self):
        text = ("# Titlul\n\n*cursiv · **gras***\n\n**Cum se citește.** rândul unu\nrândul doi\n\n---\n\n## 1. Ce face\n\n"
                "- primul, rupt\n  pe două rânduri\n- al doilea cu `cod` și <https://bvb.ro>\n\nSursele:\n- una\n\n"
                "| an | profit |\n|---|---|\n| 2025 | **880,7** |\n| total | −5% |\n")
        titlu, cuprins, h = analize.in_html(text)
        self.assertEqual((titlu, cuprins), ("Titlul", [("s1", "1. Ce face")]))
        self.assertIn("<p><i>cursiv · <b>gras</b></i></p>", h)
        self.assertIn("<p><b>Cum se citește.</b> rândul unu rândul doi</p>", h)
        self.assertIn('<hr><h2 id="s1">1. Ce face</h2>', h)
        self.assertIn("<li>primul, rupt pe două rânduri</li>", h)
        self.assertIn('<code>cod</code> și <a href="https://bvb.ro">https://bvb.ro</a>', h)
        self.assertIn("<p>Sursele:</p><ul><li>una</li></ul>", h)
        self.assertIn("<thead><tr><th>an</th><th>profit</th></tr></thead>", h)
        self.assertIn("<td class=nr>2025</td><td class=nr><b>880,7</b></td>", h)
        self.assertIn("<td>total</td><td class=nr>−5%</td>", h)

    def test_lista_numerotata(self):
        """Captura autorului, 8.12.2026: pe „Strategii”, „1. … 2. … 3. …” ieșeau lipite într-un singur paragraf."""
        text = ("Toate, exercițiu.\n\n1. **Ținta** de 2%,\n   ruptă pe două rânduri.\n2. Mărimea poziției.\n\n"
                "3. Stopul, după un rând gol.\n- apoi o listă cu liniuță\n\nUn paragraf rupt la anul\n2026. nu e listă.\n")
        _, _, h = analize.in_html(text)
        self.assertIn("<p>Toate, exercițiu.</p><ol><li><b>Ținta</b> de 2%, ruptă pe două rânduri.</li>"
                      "<li>Mărimea poziției.</li></ol>", h)
        self.assertIn('<ol start="3"><li>Stopul, după un rând gol.</li></ol><ul><li>apoi o listă cu liniuță</li></ul>', h)
        self.assertIn("<p>Un paragraf rupt la anul 2026. nu e listă.</p>", h)

    def test_subtitlul(self):
        """9.12.2026: pe „Strategii”, „### Câți câștigă pe CFD-uri” ieșea text, cu „###” în față."""
        titlu, cuprins, h = analize.in_html("## Strategia 6\n\ntext\n### Jurnalul **rezultatelor**\n\n| a |\n|---|\n| 1 |\n")
        self.assertEqual(cuprins, [("s1", "Strategia 6")])
        self.assertIn("<p>text</p><h3>Jurnalul <b>rezultatelor</b></h3>", h)
        self.assertNotIn("###", h)

    def test_html_din_document_e_scapat(self):
        self.assertEqual(analize.in_linie("a < b & <script>"), "a &lt; b &amp; &lt;script&gt;")
        self.assertEqual(analize.in_linie("2 × 3 * 4"), "2 × 3 * 4")

    def test_numai_simbolurile_cu_document(self):
        self.assertIsNotNone(analize.cale("TGN"))
        self.assertIsNotNone(analize.cale("tgn"))
        for s in ("XYZ", "../CLAUDE", "TGN/../x", ""):
            self.assertIsNone(analize.cale(s), s)


class Lista(unittest.TestCase):
    def test_simbolurile_cu_analiza_gata(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            for n in ("SNG-analiza-fundamentala.md", "TGN-analiza-fundamentala.md", "TGN-altceva.md", "a b-analiza-fundamentala.md"):
                (Path(d) / n).write_text("# x", encoding="utf-8")
            self.assertEqual(analize.simboluri(Path(d)), ["SNG", "TGN"])
        self.assertIn("TGN", analize.simboluri())


class PaginaCompaniei(unittest.TestCase):
    """Autorul, 16.11.2026: o singură pagină a companiei, în ordinea validată, cu predicțiile sub preț (locul analizei
    tehnice); analiza fundamentală, pe secțiuni închise."""

    @classmethod
    def setUpClass(cls):
        from datetime import date
        from mymoneylab import fisa_actiune
        cls.f = fisa_actiune.construieste("TGN", {}, azi=date(2026, 11, 13))
        cls.h = pagina.html_fisa(cls.f, cap=pp.capul(cls.f, {}, azi=date(2026, 11, 13)))

    def test_ordinea(self):
        # varianta A (aleasă de autor pe 20.11.2026): sinteza, graficul, apoi analizele, pliate
        ancore = [a for a, _ in pagina.PARTI_COMPANIE]
        self.assertEqual(ancore, ["linia", "sinteza", "pretul", "macro", "fundamentala", "tehnica", "istoria", "conducerea",
                                  "valoarea", "pozitia", "cifrele", "dividendele"])     # „istoria”, „conducerea”, „valoarea”: etapa G, pașii 1, 2 și 4
        locuri = [self.h.index(f'<section class="fisa" id="{a}">') for a in ancore]
        self.assertEqual(locuri, sorted(locuri))
        self.assertNotIn('class="card banda sus pp companie"', self.h)     # capul vechi, unit cu linia (20.11.2026)

    def test_linia_sus_cu_cifrele_capului(self):
        # autorul, 20.11.2026: „o singură linie din ambele ture de cifre”, sus, în locul capului vechi
        ll = pagina.linia_standard(pagina.cifre_firmei("TGN"))
        nume = [x.nume for x in ll]
        for t, k in (("MIN 52S", "pp_min_max"), ("MAX 52S", "pp_min_max"), ("P/E", "pp_pe"),
                     ("P/E FWD", "pp_pe_fwd"), ("P/BV", "pp_pbv"), ("DY", "pp_dy")):
            self.assertIn(t, nume)
            self.assertIn(f'<a href="/manual?c={k}">{pagina.titlu_coloana(t)}</a>', self.h)
        # LAST BID, în linie, dar pe rândul „Și:” (autorul, 23.11.2026: „scoatem și LAST BID”)
        self.assertIn("LAST BID", nume)
        self.assertNotIn(pagina.titlu_coloana("LAST BID"), self.h)
        self.assertEqual(len(nume), len(set(nume)))                  # o singură cifră pe indicator (16.11.2026)
        self.assertFalse([x for x in nume if "bvb.ro" in x])
        # zecimalele de prisos, scoase (21.11.2026); minimul însuși se mută cu bursa, deci se cere numai forma
        self.assertRegex(dict((x.nume, x.valoare) for x in ll)["MIN 52S"], r"^\d+,\d\d$")
        # grupele, în ordinea sintezei, fiecare coloană într-una
        grupe = [x.grup for x in ll]
        self.assertEqual(sorted(set(grupe), key=grupe.index), list(pagina.GRUPE_LINIE))
        self.assertEqual(grupe, sorted(grupe, key=pagina.GRUPE_LINIE.index))

    def test_analiza_pe_sectiuni_inchise(self):
        doc = analize.cale("TGN").read_text(encoding="utf-8")
        sectiuni = re.findall(r"^## (.+)$", doc, re.M)
        self.assertGreaterEqual(len(sectiuni), 12)                  # cele 11 și sursele
        for s in sectiuni:
            n = s.split(".", 1)[0]
            ident = f" id=a{n}" if n.isdigit() else ""                 # ținta legăturilor din scorul fundamental
            self.assertIn(f'<details class="sectiune"{ident}><summary>{analize.in_linie(s)}</summary>', self.h)
        tehnice = re.findall(r"^## (.+)$", pagina.document_tehnic("TGN"), re.M)
        # + „Ce e fiecare coloană” sub linia standard; + tabelul fundamental, cel tehnic și intrarea / ieșirea, pliate
        # (autorul, 20.11.2026: cele trei analize, la fel: „pe scurt” la vedere, restul pliat); + „De unde vine fiecare
        # trimestru”, sub tabelul pe trimestre („cifrele firmei”, propunerea 1, pe TGN din 22.11.2026); + cum se
        # socotește fiecare cifră, sub multipli și sub chenarul rentabilității (propunerile 5 și 6, 23.11.2026); + cazurile
        # istoriei firmei (etapa G, pasul 1, 23.11.2026); + raportul pe ani al prețului obișnuit (pasul 4, 24.11.2026)
        self.assertEqual(self.h.count('<details class="sectiune"'), len(sectiuni) + len(tehnice) + 9)
        self.assertIn("<summary>De unde vine fiecare trimestru</summary>", self.h)
        self.assertIn("<summary>Cum se socotește fiecare multiplu și de unde vine</summary>", self.h)
        self.assertIn("<summary>Cum se socotește fiecare cifră a chenarului și de unde vine</summary>", self.h)
        for a in ("tabel-fundamental", "tabel-tehnic", "pliat-intrare"):
            self.assertIn(f'<details class="sectiune" id={a}><summary>', self.h)
        self.assertIn("deschideLa", self.h)                          # un clic pe o trimitere deschide pliatul
        self.assertEqual(self.h.count("<details open"), 0)
        fund = self.h[self.h.index('id="fundamentala"'):self.h.index('id="tehnica"')]
        self.assertIn("<b>Fundamental, pe scurt.</b>", fund)
        self.assertNotIn("Pe scurt, pentru decizie", self.h)
        # secțiunea macro a analizei iese în partea „Macro”, cu aceeași ancoră (legăturile din scoruri)
        macro = self.h[self.h.index('id="macro"'):self.h.index('id="fundamentala"')]
        self.assertIn("<details class=\"sectiune\" id=a12>", macro)
        self.assertNotIn("id=a12>", fund)
        self.assertIn("Cât contează fiecare factor", macro)          # tabelul macro pe titlu, în secțiune
        doc_t = pagina.document_tehnic("TGN")
        self.assertEqual(self.h.count("<table class=analiza>"),
                         sum(1 for x in (doc + doc_t).splitlines() if re.fullmatch(r"\|[-|: ]+\|", x.strip())))
        self.assertNotIn("**", self.h)

    def test_pdf_cu_analiza_desfacuta(self):
        # autorul, 16.11.2026: „toată analiza trebuie să poată fi exportată în PDF, cu tot ce conține pagina”
        self.assertIn('href="/rapoarte/fisier?ce=companie&simbol=TGN&perioada=1A&format=pdf"', self.h)
        t = pagina.html_fisa(self.f, tipar=True)
        self.assertNotIn("/rapoarte/fisier", t)
        self.assertEqual(t.count('<details open class="sectiune"'), self.h.count('<details class="sectiune"'))
        self.assertIn('id="scor-fundamental"', t)                   # scorul intră și în PDF
        for a, _ in pagina.PARTI_COMPANIE:
            self.assertIn(f'id="{a}"', t)
        self.assertEqual(pagina.fisierul("ce=companie&simbol=TGN&format=xlsx")[0], 400)   # numai PDF

    def test_analiza_tehnica(self):
        # varianta A: graficul pe al doilea ecran; analiza tehnică, a treia, cu tabelul de azi și secțiunile închise
        doc = pagina.document_tehnic("TGN")
        grafic = self.h[self.h.index('id="pretul"'):self.h.index('id="macro"')]
        self.assertIn('class="gt-', grafic)
        self.assertNotIn('id="tehnic-azi"', grafic)
        pret = self.h[self.h.index('id="tehnica"'):self.h.index('id="pozitia"')]
        for t in re.findall(r"^## (.+)$", doc, re.M):
            nr = t.split(".", 1)[0]
            self.assertIn(f'<details class="sectiune"{" id=t" + nr if nr.isdigit() else ""}><summary>'
                          f'{analize.in_linie(t)}</summary>', pret)
        # observația 1 a autorului, 17.11.2026: tabelul puterii, în secțiunea 2, nu între grafic și tabelul de azi;
        # rândul 2 al tabelului de azi trimite la el
        self.assertEqual(pret.count('id="puterea"'), 1)
        s2 = pret[pret.index('<details class="sectiune" id=t2>'):]
        s2 = s2[:s2.index("</details>")]
        self.assertIn('<h3 id="puterea">Puterea față de piață și de sector</h3>', s2)
        self.assertNotIn("Puterea față de piață", pret[:pret.index('id="tehnic-azi"')])
        self.assertNotIn("{{puterea}}", pret)
        self.assertIn('href="#puterea"', tabel_azi := pret[pret.index('id="tehnic-azi"'):pret.index("</table>",
                                                                                    pret.index('id="tehnic-azi"'))])
        self.assertEqual(tabel_azi.count('href="#puterea"'), 1)
        # observația 4 (regula validată de autor, 17.11.2026): intrarea și ieșirea, sub tabelul de azi, cu proba la vedere
        self.assertLess(pret.index('id="tehnic-azi"'), pret.index('id="intrare-iesire"'))
        self.assertIn(pagina.PROBA_INTRARE[1], pret)
        self.assertIn(pagina.VARIANTE_INTRARE[1], pret)   # nici variantele (docs/Intrare-iesire-revizuita.md)
        self.assertIn(pagina.PROBA_SCOR_TEHNIC[1], pret)  # scorul tehnic n-a trecut (planul comis înainte)
        self.assertRegex(pret, r"Regula spune")
        # observația 2: frecvențele, ca număr de cazuri; niciun „62% mai sus”, care se citește creștere de 62%
        self.assertIsNone(re.search(r"\d+% (mai sus|după)", pret))
        tabel = pret[pret.index('id="tehnic-azi"'):]
        self.assertEqual(tabel[:tabel.index("</table>")].count("<tr><td>"), 9)    # un rând pe familie, cu BET
        # pasul 7 al planului tehnic: același limbaj ca „Analize” → Tehnică: întrebările din Manual, nu „familii”;
        # semnul în cuvinte; ce a arătat proba pe BVB, din Manual; secțiunile analizei, cu aceleași titluri
        tabel = tabel[:tabel.index("</table>")]
        self.assertIn("Azi, pe cele zece întrebări", tabel)
        self.assertNotIn("familii", tabel.lower())
        self.assertNotIn("Ce spun familiile", pret)
        for i, x in enumerate(manual.TEHNICA.sectiuni[:9], 1):
            self.assertIn(f"<td>{i}. {html.escape(x.titlu, quote=False)}</td>", tabel.replace("&#x27;", "'"))
            self.assertIn(f"<summary>{i}. {html.escape(x.titlu, quote=False)}</summary>", pret)
        self.assertIn("<th>Ce a arătat proba pe BVB</th>", tabel)
        self.assertIn(html.escape(pagina.proba_pe_rand(9)), tabel)            # RSI sub 30, a ajutat
        self.assertTrue(pagina.proba_pe_rand(9).startswith("„RSI sub 30”"))
        self.assertTrue(pagina.proba_pe_rand(7).startswith("„OBV în urcare”"))  # semnul rândului 7 e OBV
        self.assertEqual(pagina.proba_pe_rand(3), "—")
        self.assertIsNone(re.search(r'class="pct [a-z]+">[+−0—]<', tabel))     # semnul, în cuvinte
        self.assertIsNone(re.search(r"trimestrul iii|\b1 ședințe", pret))
        self.assertIn("<b>Tehnic, pe scurt.</b>", pret)
        self.assertIsNone(analize.cale("SNN", fel=analize.TEHNICA))
        with self.assertRaises(ValueError):
            analize.cale("TGN", fel="altceva")

    def test_primul_ecran(self):
        # varianta A: sinteza în cuvinte, linia standard, forecasturile pe titlu, ce urmează, poziția
        s = self.h[self.h.index('id="sinteza"'):self.h.index('id="pretul"')]
        # sinteza pe categorii (autorul, 20.11.2026): Firma, Macro, Fundamentală, Tehnică, în ordinea analizelor
        cat = ["<b>Firma.</b>", "<b>Macro.</b>", "<b>Fundamentală.</b>", "<b>Tehnică.</b>"]
        for x in cat + ['id="forecasturi-titlu"', 'id="urmeaza"', "<h3>Poziția ta</h3>"]:
            self.assertIn(x, s)
        self.assertEqual([s.index(x) for x in cat], sorted(s.index(x) for x in cat))
        self.assertLess(s.index("<b>Tehnică.</b>"), s.index('id="forecasturi-titlu"'))
        linia = self.h[self.h.index('id="linia"'):self.h.index('id="sinteza"')]
        # „Urmează” iese din coloane, pe un rând de text sub tabel (autorul, 21.11.2026)
        self.assertIn('<p class="urmeaza-linie"><b>Urmează:</b>', linia)
        linia = linia[:linia.index("</table>")]
        self.assertEqual([re.sub("&shy;|&#8203;", "", re.sub(r'<br><span class="um">.*?</span>', "", x)
                                                          .replace("<br>", " ").replace("/ ", "/"))
                          for x in re.findall(r'<th title="[^"]*">(?:<a [^>]+>)?(.*?)(?:</a>|</th>)', linia) if x],
                         [{"Persoane fizice": "Pers. fizice"}.get(x.nume, html.escape(x.nume, quote=False))   # scurtat în cap, la 1400 px
                          for x in pagina.linia_standard(pagina.cifre_firmei("TGN"))
                          if x.nume not in pagina.IN_TEXT + pagina.COLOANE_FOND   # ale fondurilor, numai la fonduri
                          and pagina.titlu_coloana(x.nume)])   # „Total”, numai sus
        # 23.11.2026, autorul: ies Capitalizarea, Persoane fizice, LAST BID, F2 și T2 (pe rândul „Și:”); 29 → 24, cu „Total”
        self.assertEqual(linia.count("<th title="), 24)
        si = self.h[self.h.index('id="linia"'):self.h.index('id="sinteza"')]
        si = si[si.index("<b>Și:</b>"):]
        si = si[:si.index("</p>")]
        for n in pagina.PE_FISA:
            self.assertIn(f">{n} <b>", si, n)
        # pasul 4 al forecasturilor (autorul, 20.11.2026): F2, F3, T2, T3, T4 în grupa „Forecast”, P9 numit F2
        ll = pagina.linia_standard(pagina.cifre_firmei("TGN"))
        self.assertEqual([x.nume for x in ll if x.grup == "Forecast"], ["F2", "F3", "T2", "T3", "T4"])
        self.assertNotIn("P9", [x.nume for x in ll])
        self.assertEqual(linia.count('<th class="grup"'), len(pagina.GRUPE_LINIE))
        f = s[s.index('id="forecasturi-titlu"'):]
        f = f[:f.index("</table>")]
        for cod in ("F2", "F1", "F3", "F4", "T1", "T2", "T3", "T4"):
            self.assertIn(f"<td><b>{cod}</b></td>", f)
        self.assertIn("Acum, pe cifrele cele mai noi", f)
        self.assertIn("Jurnalul", f)
        self.assertNotIn("PER", s)                          # un singur nume pe indicator: P/E (17.11.2026)

    def test_linia_pe_firma_fara_fisa(self):
        # SOCP: numai cifrele din prețuri și de pe bvb.ro; restul vine cu fișa firmei (SNG avea rolul ăsta până la fișa
        # lui, 20.11.2026, apoi TTS, până la fișa lui, 3.12.2026; SOCP, vecinul TTS, e în afara BET-XT, deci fără fișă)
        ll = pagina.linia_standard(pagina.cifre_firmei("SOCP"))
        self.assertEqual([x[0] for x in ll], [x[0] for x in pagina.linia_standard(pagina.cifre_firmei("TGN"))])
        din_preturi = ("Capitalizarea", "P/E", "P/BV", "DY", "Prețul", "LAST BID", "MIN 52S", "MAX 52S", "12 luni",
                       "Sub vârf", "Trend", "RSI", "T2", "T3", "1 lună", "3 luni", "6 luni")
        v = dict((x.nume, x.valoare) for x in ll)
        self.assertTrue(all(v[x] not in ("—", "la fișa firmei") for x in din_preturi))
        for nume in ("EV/EBITDA", "ROE", "Fundamental", "F3"):
            self.assertEqual(v[nume], "la fișa firmei")
        macro = next(x for x in ll if x.nume == "Macro")    # planul fișelor pe firme, pasul 2: punctul general, marcat
        self.assertNotIn(macro.valoare, ("—", "la fișa firmei"))
        self.assertIn("nescris încă pe firmă", macro.de)

    def test_free_float_si_captivitatea(self):
        # autorul, 21.11.2026: free float-ul după capitalizare; roșu când 15.000 de lei trec de o zi obișnuită de
        # tranzacții (captiv), verde până la o zecime din ea
        # pe 3 luni (autorul, 23.11.2026, „da, pe 3 luni”): RRC nu mai e captiv; GREEN, da
        for sim, sens in (("TGN", 1), ("RRC", 1), ("GREEN", -1)):
            c = pagina.cifre_firmei(sim)
            ll = pagina.linia_standard(c)
            # pasul 0 al etapei F (autorul, 23.11.2026): culoarea captivității, în coloana ei, „Lichid”, cu cifra la
            # vedere; „Persoane fizice”, fără culoare
            self.assertEqual([x.nume for x in ll][:3], ["Capitalizarea", "Persoane fizice", "Lichid"])
            self.assertEqual(ll[1].sens, 0)
            x = ll[2]
            parte = pagina.LICHID_SUMA / c["val_zi"]
            self.assertEqual(x.sens, -1 if parte > 1 else 1 if parte <= pagina.LICHID_VERDE else 0)
            self.assertEqual(x.sens, sens, sim)                # pe istoricul de azi: TGN ~1%, RRC ~3,5%, GREEN ~1.900%
            self.assertEqual(x.valoare, pagina._f(parte * 100, 1 if parte < 0.1 else 0))
        self.assertEqual(pagina.linia_standard(pagina.cifre_firmei("TGN"))[1].valoare, "33,34")   # rândul 31
        # 1.12.2026: la FP cifra rândului 31 începe cu text („persoanele fizice 48,23% …”); coloana ieșea goală
        self.assertEqual(pagina.linia_standard(pagina.cifre_firmei("FP"))[1].valoare, "48,23")
        self.assertIn("pe 3 luni", pagina.linia_standard(pagina.cifre_firmei("RRC"))[2].regula)

    def test_coloanele_fondurilor(self):
        # autorul, 1.12.2026, „da” (un document de lucru privat): cinci coloane proprii la fonduri,
        # șase „nu se aplică”; pe BET-FI în locul lor, pe tabelele amestecate alături, pe celelalte deloc
        fp = {x.nume: x for x in pagina.linia_standard(pagina.cifre_firmei("FP"))}
        self.assertEqual(fp["VUAN"].valoare, "0,8644")
        self.assertIn("discount", fp["P/VUAN"].ce)
        self.assertEqual(fp["P/VUAN"].regula[:9], "rândul 36")
        self.assertEqual(fp["VUAN 12 luni"].valoare, "+32,9")
        self.assertEqual(fp["Costuri"].valoare, "1,80")
        self.assertIn("restituiri de capital", fp["DY"].ce)       # DY cu restituirile, nu golul de pe bvb.ro
        for k in pagina.NU_SE_APLICA_FOND:
            self.assertEqual((fp[k].valoare, fp[k].sens), (pagina.NU_SE_APLICA, 0), k)
        ever = {x.nume: x for x in pagina.linia_standard(pagina.cifre_firmei("EVER"))}
        self.assertNotIn(ever["P/VUAN"].valoare, ("", "—", "la fișa firmei"))    # VUAN-ul vecinilor, din fișa FP
        tgn = pagina.linia_standard(pagina.cifre_firmei("TGN"))
        self.assertTrue(all(x.valoare == "" for x in tgn if x.nume in pagina.COLOANE_FOND))
        self.assertFalse(pagina.e_fond(tgn))
        self.assertEqual(pagina.ascunse([False, False]), set(pagina.COLOANE_FOND))
        self.assertEqual(pagina.ascunse([True, True]), set(pagina.NU_SE_APLICA_FOND))
        self.assertEqual(pagina.ascunse([True, False]), set())

    def test_f2_scurt_nimerit_sau_nu(self):
        # autorul, 21.11.2026: „→ sub” nu se înțelegea; ✓ când forecastul a nimerit, ✗ când nu
        from types import SimpleNamespace as N
        f = lambda p, iesit: pagina._sanse_p9_scurt(N(sanse=[("s1_persistenta", p)], iesit=iesit))
        self.assertEqual(f(0.8, None), "80")
        self.assertEqual(f(0.8, True), "80 ✓")
        self.assertEqual(f(0.8, False), "80 ✗")
        self.assertEqual(f(0.2, False), "20 ✓")
        self.assertEqual(f(0.2, True), "20 ✗")

    def test_linia_pe_firma_cu_fisa_rapida(self):
        # SNG și TEL, fișele rapide din grupul energiei, RRC, H2O, EL, SNP, PE, GREEN, COTE, OIL și PTR: cifrele fișei și macro scris pe firmă
        for simbol in ("SNG", "TEL", "RRC", "H2O", "EL", "SNP", "PE", "GREEN", "COTE", "OIL", "PTR"):
            v = {x.nume: x for x in pagina.linia_standard(pagina.cifre_firmei(simbol))}
            for nume in ("EV/EBITDA", "ROE", "Fundamental"):
                self.assertNotIn(v[nume].valoare, ("—", "la fișa firmei"), simbol)
            self.assertNotIn("nescris încă pe firmă", v["Macro"].de, simbol)

    def test_sinteza_fara_mediana_pe_ani(self):
        # GREEN, la bursă de un an: fără mediana P/BV, sinteza cădea (TypeError) și toată fișa cu ea (22.11.2026)
        s = pagina.html_sinteza_firmei(pagina.cifre_firmei("GREEN"))
        self.assertIn("istoricul la bursă e prea scurt pentru o mediană", s)
        self.assertIn("ori cât era de obicei în ultimii 10 ani", pagina.html_sinteza_firmei(pagina.cifre_firmei("TGN")))

    def test_fara_analiza_scrisa(self):
        scurt, corp = pagina.html_fundamentala("XYZ")
        self.assertIn("nu e încă scrisă", scurt)

    def test_clicul_de_pe_prima_pagina_duce_la_pagina_companiei(self):
        self.assertIn('href="/actiuni?simbol=TGN"', pagina._simbol_pp(rand()))
        self.assertNotIn("/analiza", pagina.CSS + pagina.tabel_pp([rand()]))


if __name__ == "__main__":
    unittest.main()


class TestForecasturileInLinie(unittest.TestCase):
    """Pasul 4 al planului forecasturilor: T3 numai cu PREȚ VÂNZARE; T2 în procente față de preț, lei la mouse."""

    def test_t3_cu_tinta_aleasa(self):
        # autorul, 21.11.2026: „pun ținta de ex. 5 sau 30 și vedem șansa; 5 la 2 luni e altceva decât 30 la 12 luni”
        c = pagina.cifre_firmei("TGN", t3_pct=(30, 12))
        v = dict((x.nume, x) for x in pagina.linia_standard(c))
        self.assertRegex(v["T2"].valoare, r"^−\d+/\+\d+$")          # pe un rând, „%” în titlu (autorul, 21.11.2026)
        self.assertIn(" lei", v["T2"].ce)
        self.assertRegex(v["T3"].valoare, r"^\d+ · \d+$")           # după mișcare · din istoria titlului
        self.assertIn("30% în 12 luni (250 de ședințe)", v["T3"].ce)
        self.assertEqual(v["T3"].sens, 0)                              # mișcarea, nu calitatea: fără culoare
        mic = dict((x.nume, x) for x in pagina.linia_standard(pagina.cifre_firmei("TGN", t3_pct=(5, 2))))["T3"]
        self.assertIn("5% în 2 luni (42 de ședințe)", mic.ce)
        self.assertGreater(int(mic.valoare.split(" ")[0]), int(v["T3"].valoare.split(" ")[0]))

    def test_t3_setarea_ramane(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "t3.json"
            self.assertEqual(pagina.t3_setare({}, f), pagina.T3_IMPLICIT)
            self.assertEqual(pagina.t3_setare({"t3": "5", "luni": "2"}, f), (5.0, 2))
            self.assertEqual(pagina.t3_setare({}, f), (5.0, 2))                       # ținută până la schimbare
            self.assertEqual(pagina.t3_setare({"t3": "900", "luni": "2"}, f), (5.0, 2))  # în afara marginilor: neschimbată

    def test_culorile_noi_si_totalul(self):
        # autorul, 21.11.2026, „da”: P/E FWD față de P/E și F3 față de dividendul de anul trecut, cu ±10% egal
        self.assertEqual([pagina.BANDA(x) for x in (1.2, 1.1, 1.05, 0.95, 1 / 1.1, 0.8)], [1, 1, 0, 0, -1, -1])
        ll = pagina.linia_standard(pagina.cifre_firmei("TEL"))
        v = {x.nume: x for x in ll}
        self.assertEqual(ll[-1].nume, "Total")
        n = sum(x.sens for x in ll[:-1])
        self.assertEqual(v["Total"].valoare, "0" if n == 0 else f"+{n}" if n > 0 else f"−{-n}")
        self.assertEqual(v["Total"].sens, (n > 0) - (n < 0))
        self.assertIn("F3", v["Total"].regula)                         # TEL: F3 1,07 față de 0,48, verde
        self.assertEqual(v["F3"].sens, 1)
        # 35,76 față de 9,06: bugetul prudent; de la 1 ianuarie până la bugetul anului nou, „—”, fără culoare
        self.assertEqual(v["P/E FWD"].sens, 0 if v["P/E FWD"].valoare == "—" else -1)


class TestSensulLiniei(unittest.TestCase):
    """Pașii 5–6 ai forecasturilor: sensul numai din reguli scrise; unde regula și bursa spun invers, fără culoare;
    legături pe toate coloanele."""

    def test_sensul_si_legaturile(self):
        c = pagina.cifre_firmei("TGN")
        ll = pagina.linia_standard(c)
        v = {x.nume: x for x in ll}
        self.assertTrue(all(x.manual or x.spre for x in ll))
        self.assertTrue(all(x.regula for x in ll))
        for nume, nr in (("P/E", 14), ("P/BV", 15), ("EV/EBITDA", 16), ("ND/EBITDA", 18)):
            p = c["puncte_f"][nr][0]
            self.assertEqual(v[nume].sens, (p > 0) - (p < 0), nume)
            self.assertIn(f"rândul {nr}", v[nume].regula)
        for nume in ("ROE", "DY", "Trend", "12 luni", "Sub vârf"):          # C: regula și bursa, invers
            self.assertEqual(v[nume].sens, 0, nume)
            self.assertIn("invers", v[nume].regula)
        for nume in ("Capitalizarea", "Prețul", "F2", "T2", "T3", "T4"):  # D: fără regulă de bine și rău
            self.assertEqual(v[nume].sens, 0, nume)
        h = pagina.html_linia_standard(c).split("</table>")[0]           # numai linia, fără tabelul pliat
        self.assertEqual(h.count('class="rau'), sum(x.sens == -1 for x in ll))
        self.assertEqual(h.count('class="bine'), sum(x.sens == 1 for x in ll))

    def test_f3_fara_dividend(self):
        # autorul, 21.11.2026, „da”: fără dividend pe anul trecut, roșu dacă nici estimarea nu dă; verde dacă începe
        from mymoneylab import forecast_titlu as ft
        f3 = lambda est, reper, an: {"f3": ft.F3(est, 1e8, "2026-09-30", 0.1, ((2025, 0.1),), 10**8, reper, an)}
        sens = lambda c: {x.nume: x for x in pagina.linia_standard(c)}["F3"].sens
        self.assertEqual(sens(f3(0.0, None, None)), -1)          # n-a dat niciodată (RRC)
        self.assertEqual(sens(f3(0.5, None, None)), 1)           # începe să plătească
        self.assertEqual(sens(f3(0.0, 0.7, 2019)), -1)           # ultimul dividend, demult
        self.assertEqual(sens(f3(0.5, 0.52, 2025)), 0)           # la ±10%, egal

    def test_linia_tiparita(self):
        # în PDF (autorul, 21.11.2026): 1, 3, 6 luni, pe un rând de text, cu indicii; T3, text, nu câmpuri; LAST BID și
        # indicii, pe rândul „Și:” și pe ecran (autorul, 23.11.2026)
        c = pagina.cifre_firmei("TGN")
        ecran, tipar = pagina.html_linia_standard(c), pagina.html_linia_standard(c, tipar=True)
        linie = tipar.split("</table>")[0]
        for nume in pagina.IN_TEXT_TIPAR:
            self.assertIn(pagina.titlu_coloana(nume), ecran.split("</table>")[0], nume)
            self.assertNotIn(pagina.titlu_coloana(nume), linie, nume)
        for h in (ecran, tipar):
            self.assertIn("<b>Și:</b> <span", h)
            self.assertIn(">LAST BID <b>", h)
            self.assertIn("indicii: <b>BET", h)
        self.assertIn("mișcarea prețului: în 1 lună", tipar)
        self.assertNotIn("mișcarea prețului", ecran)
        for n in pagina.PE_FISA:                     # explicația lor, în tabelul pliat (în PDF nu e mouse)
            self.assertIn(f'<b>{n}</b> <span class="um">(pe rândul „Și:”)</span>', tipar, n)
        self.assertNotIn("<input", tipar)
        self.assertIn("<input", ecran)


class TestLiniaPeAnalize(unittest.TestCase):
    """Paginile „Analize” arată coloanele analizei din linie, fără firme (ordinea autorului, 21.11.2026)."""

    def test_coloanele_fiecarei_analize(self):
        ll = {x.nume: x for x in pagina.linia_standard({})}
        for ce in ("macro", "fundamentala", "tehnica", "forecast"):
            h = pagina.html_linia_analizei(ce)
            ale = [n for n, x in ll.items() if (x.grup in pagina.COLOANE_ANALIZEI[ce] or n in pagina.COLOANE_ANALIZEI[ce])
                   and n not in pagina.IN_TEXT]
            self.assertTrue(ale, ce)
            for n in ale:
                self.assertIn(f"<b>{html.escape(n, quote=False)}</b>", h, (ce, n))
            self.assertNotIn("la fișa firmei", h, ce)                   # regula, spusă fără firmă
            self.assertNotIn("±…", h, ce)
        h = pagina.html_linia_analizei("fundamentala")
        self.assertNotIn("<b>Persoane fizice</b>", h)    # scoasă din tabel (autorul, 23.11.2026), pe rândul „Și:”
        self.assertNotIn("<b>F2</b>", pagina.html_linia_analizei("forecast"))
        self.assertEqual(h.count("fără culoare: invers"), 2)            # DY și ROE
        self.assertEqual(pagina.html_linia_analizei("tehnica").count("fără culoare: invers"), 3)

    def test_pdf_pe_analize(self):
        h = pagina.corp_analize("macro")
        self.assertIn('href="/rapoarte/fisier?ce=analiza&analiza=macro&format=pdf"', h)
        t = pagina.corp_analize("tehnica", tipar=True)
        self.assertNotIn("/rapoarte/fisier", t)                          # fără butoane în PDF
        self.assertNotIn('<details class="sectiune"', t)                 # secțiunile, deschise
        self.assertIn("<h1>MyMoneyLab — analiza tehnică</h1>", t)
        self.assertEqual(pagina.fisierul("ce=analiza&analiza=x&format=pdf")[0], 404)
        self.assertEqual(pagina.fisierul("ce=analiza&analiza=macro&format=xlsx")[0], 400)
