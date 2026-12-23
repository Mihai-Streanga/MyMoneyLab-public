"""Manualul coloanelor: fiecare titlu din tabelul pe „toate” și din analiza de seară are termen; formula fiecărui
termen e un rând din legenda modulului care calculează; pagina fiecărui termen se face, cu exemplul pe datele de
acum. Nu acoperă: dacă explicația în cuvinte e înțeleasă — o judecă autorul."""
import html
import re
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from mymoneylab import istoric_actiuni, manual, pagina, portofoliu, raport

# Forecastul citește portofoliul autorului; testele pornesc fără el (numai primele 10 după randament).
FARA_PORTOFOLIU = mock.patch.object(portofoliu, "FISIER", Path("tmp-nu-exista-portofoliu.json"))




def pe_ecran(x: str) -> str:
    """Textul capitolului cum se vede pe pagină: căile din depozit, cu numele lor pe înțeles (B74, `pagina.fara_cai`)."""
    return pagina._CALE.sub(lambda m: pagina._nume_cale(m.group(0)), x)

class Legaturile(unittest.TestCase):
    def test_fiecare_coloana_are_termen(self):
        for c in raport.COLOANE:
            self.assertIn(manual.cheie_raport(c), manual.TERMENI, c)
        self.assertEqual(manual.cheie_raport("y %"), "randament")
        for c in pagina.PORTOFOLIU_COLOANE:
            self.assertIn(manual.cheie_portofoliu(c), manual.TERMENI, c)
        # „profit net” e în două grupuri, cu înțelesuri diferite: fiecare cu termenul lui
        self.assertNotEqual(manual.cheie_portofoliu("Acum: profit net (lei)"),
                            manual.cheie_portofoliu("Ordinul tău de vânzare: profit net (lei)"))

    def test_formula_vine_din_legenda(self):
        for t in manual.TERMENI.values():
            if t.formula:
                self.assertIn(manual.formula(t), t.formula[0].LEGENDA, t.cheie)
        with self.assertRaises(KeyError):
            manual.formula(manual.Termen("x", "x", "x", "", "", (raport, "Nu există:")))

    def test_sectiunea(self):
        linii = ["Titlu.", "", "1. Prețul: 98.", "2. Dobânda: 5.", "   brut 103.", "3. y: 7.", "", "Nu acoperă."]
        self.assertEqual(manual.sectiune(linii, 2), ["2. Dobânda: 5.", "   brut 103."])
        self.assertEqual(manual.sectiune(linii, 3), ["3. y: 7."])


class Paginile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        FARA_PORTOFOLIU.start()

    @classmethod
    def tearDownClass(cls):
        FARA_PORTOFOLIU.stop()

    def test_cuprinsul_si_fiecare_termen(self):
        cod, h = pagina.raspuns_manual("")
        self.assertEqual(cod, 200)
        for k, t in manual.TERMENI.items():
            self.assertIn(f'href="/manual?c={k}"', h)
            cod, h_ = pagina.raspuns_manual(f"c={k}")
            self.assertEqual(cod, 200, k)
            text = html.unescape(re.sub(r"<[^>]+>", "", h_))
            self.assertIn(t.pe_scurt, text, k)
            if t.tabel == "portofoliu":         # fără portofoliu în teste: trimiterea spre pagină
                self.assertIn("Exemplu, pe portofoliul tău", text, k)
                self.assertIn('href="/portofoliu"', h_, k)
                continue
            if t.tabel == "acasa":              # fără portofoliu în teste: trimiterea spre „Acasă”
                self.assertIn("Fără portofoliu citit aici", text, k)
                self.assertIn('href="/"', h_, k)
                continue
            if t.tabel == "fisa":               # fără portofoliu: fișa TGN, acțiunea primei etape
                self.assertIn("Exemplu, pe TGN", text, k)
                self.assertIn('href="/actiuni?simbol=TGN"', h_, k)
                if t.formula:
                    self.assertIn(manual.formula(t), text, k)
                continue
            if t.tabel == "forecast":           # F5, F6: socotit pe loc, implicit pe TLV; F5-fond, pe FP
                self.assertIn("Exemplu, pe FP" if k == "f_f5_fond" else "Exemplu, pe TLV", text, k)
                self.assertIn("Locul ", text, k)
                continue
            self.assertIn("Exemplu, pe datele până la", text, k)
            self.assertIn('class=ales', h_, k)
            if t.sectiune:
                self.assertIn(f"{t.sectiune}. ", text, k)
        self.assertEqual(pagina.raspuns_manual("c=nu-exista")[0], 404)

    def test_f5_f6_legate_si_socotite(self):
        """F5 și F6 duc la manual din cele trei locuri (autorul, 24.11.2026: „unde sunt explicațiile astea pentru cineva
        care vede prima oară F6?”), iar nota din exemplul F6 e chiar ponderile înghețate × locurile."""
        from mymoneylab import model_f6
        nume = {k for k, *_ in pagina.CITIRE_LOC}
        self.assertLessEqual(set(pagina.MAN_CITIRE), nume)          # un rând redenumit pierde legătura
        for k in pagina.MAN_CITIRE:
            self.assertIn("/manual?c=f_f", pagina.MAN_CITIRE[k])
        self.assertIn('href="/manual?c=f_f6"', pagina.html_forecast_grupuri(componenta={"indici": {}}))
        m = model_f6.citeste()
        # „azi” e ultima zi cu preț: pe date oprite (copia publică), după 10 zile F6 nu mai are cifre, cum și spune pagina
        ultima = istoric_actiuni.citeste("TLV")[-1].data

        class Ziua(date):
            @classmethod
            def today(cls):
                return ultima
        ceas = mock.patch.object(pagina, "date", Ziua)
        ceas.start()
        self.addCleanup(ceas.stop)
        loc, din, nota, ll = model_f6.loc_pe_univers("TLV", ultima)
        w = [m["interceptul"]] + [m["ponderi"][k] for k in model_f6.INTRARI]
        self.assertAlmostEqual(nota, model_f6.nota(w, ll))
        text = html.unescape(re.sub(r"<[^>]+>", "", pagina.raspuns_manual("c=f_f6&simbol=TLV")[1]))
        self.assertIn(f"= {pagina.loc_grup._n(nota, 3)}", text)
        self.assertIn(f"Locul {loc} din {din}", text)
        self.assertIn("Exemplu, pe TLV", text)              # o firmă din afara celor 33: TLV, în loc
        self.assertIn("Exemplu, pe TLV", html.unescape(pagina.raspuns_manual("c=f_f6&simbol=XYZ")[1]))

    def test_f5_fond(self):
        """F5-fond (BET-FI, planul aprobat pe 2.12.2026): termenul, cu verdictul probei, și exemplul pe un fond, cu
        aceeași socoteală ca pe pagina BET-FI."""
        st, h = pagina.raspuns_manual("c=f_f5_fond")
        text = html.unescape(re.sub(r"<[^>]+>", "", h))
        self.assertEqual(st, 200)
        self.assertIn("Exemplu, pe FP", text)
        self.assertIn("n-a trecut", text)
        ss = pagina._componenta_indici()["indici"]["BET-FI"]
        f5 = pagina.loc_grup.fond(pagina.cifre_grup(ss))["F5-fond"]["LION"]
        self.assertIn(f"Locul {f5.loc} din {f5.din}", html.unescape(pagina.raspuns_manual("c=f_f5_fond&simbol=LION")[1]))
        self.assertIn("Exemplu, pe FP", html.unescape(pagina.raspuns_manual("c=f_f5_fond&simbol=TLV")[1]))
        self.assertIn('href="/manual?c=f_f5_fond"', pagina.html_forecast_grupuri(
            componenta={"indici": {"BET-FI": ss}}, azi=pagina.date(2026, 12, 2)))

    def test_capitolul_fundamental_la_zi_cu_etapa_g(self):
        """Pasul 1 al planului autorului (24.11.2026, „paginile teoretice la zi”): prețul obișnuit, conducerea din
        notificări cu proba C1 netrecută și istoria firmei stau în capitol; C1 e pe „Forecast”, cu decizia lui."""
        from mymoneylab import pagina_analize as pa
        text = html.unescape(re.sub(r"<[^>]+>", "", pagina.raspuns_capitol("fundamentala")[1]))
        for x in ("prețul obișnuit (valoarea corectă", "n-a trecut proba pe trecut (C1", "Istoria firmei (etapa G"):
            self.assertIn(x, text)
        self.assertIn("C1", pa.toate())
        self.assertIn("C1", pa.LINIA)
        self.assertIn("C1", pa.DECIZII)

    def test_alta_emisiune_si_una_fara_rand(self):
        _, h = pagina.raspuns_manual("c=durata&simbol=r3606a")
        self.assertIn('<input type="text" name="simbol" value="R3606A" list="emisiuni-manual"', h)
        self.assertIn("raportul pe R3606A", h)
        self.assertIn("R9999A nu are rând", pagina.raspuns_manual("c=durata&simbol=R9999A")[1])

    def test_titlurile_tabelelor_duc_la_manual(self):
        zi, rez = pagina.rapoarte_zilei()
        h = pagina.html_toate(zi, rez)
        for c in raport.COLOANE:
            self.assertIn(f'href="/manual?c={manual.cheie_raport(c)}"', h)

    def test_portofoliu_titlurile_si_exemplul(self):
        # cererea autorului (9.11.2026): titlul unei coloane din „Portofoliu” duce la explicație;
        # exemplul, pe o poziție a portofoliului (aici, cel sintetic)
        import json, tempfile
        from decimal import Decimal
        from mymoneylab.sintetic import PORTOFOLIU
        d = Path(tempfile.mkdtemp(prefix="tmp-manual-"))
        self.addCleanup(lambda: __import__("shutil").rmtree(d))
        (d / "portofoliu.json").write_text(json.dumps(PORTOFOLIU), encoding="utf-8")
        with mock.patch.object(portofoliu, "FISIER", d / "portofoliu.json"):
            p = portofoliu.calculeaza(portofoliu.incarca_complet())
            h = pagina.html_portofoliu(p, Decimal("0.3"))
            for c in pagina.PORTOFOLIU_COLOANE:
                self.assertIn(f'href="/manual?c={manual.cheie_portofoliu(c)}"', h, c)
            _, h = pagina.raspuns_manual("c=p_profit")
        self.assertIn("portofoliu", h)
        self.assertEqual(h.count("class=ales"), 2)          # capul și celula coloanei
        self.assertIn("<th class=ales>profit net (lei)</th>", h)


if __name__ == "__main__":
    unittest.main()


class Capitole(unittest.TestCase):
    """Capitolul „Analiza fundamentală” (cererea autorului, 16.11.2026): ordinea validată de autor, fiecare secțiune
    cu toate părțile ei, legat din cuprins. Nu acoperă: dacă textul e înțeles și dacă ordinea e bună — le judecă
    autorul."""

    def test_ordinea_validata_de_autor(self):
        titluri = [s.titlu for s in manual.FUNDAMENTALA.sectiuni]
        self.assertEqual(len(titluri), 11)
        self.assertTrue(titluri[0].startswith("Ce face firma"))
        self.assertTrue(titluri[2].startswith("Privirea înainte"))     # „de acord cu pasul 3”
        self.assertTrue(titluri[3].startswith("Încotro merge firma"))  # cererea autorului: planul de afaceri
        self.assertEqual(titluri[-1], "Riscurile")

    def test_pagina_capitolului(self):
        cod, h = pagina.raspuns_manual("")
        self.assertIn('href="/manual?capitol=fundamentala"', h)
        cod, h = pagina.raspuns_manual("capitol=fundamentala")
        self.assertEqual(cod, 200)
        text = html.unescape(re.sub(r"<[^>]+>", "", h))
        poz = [text.index(f"{i}. {s.titlu}") for i, s in enumerate(manual.FUNDAMENTALA.sectiuni, 1)]
        self.assertEqual(poz, sorted(poz))
        for s in manual.FUNDAMENTALA.sectiuni:
            # după datoria 31: fără exemple pe o firmă; exemplele stau în analiza firmei, pe pagina ei
            self.assertTrue(s.ce_e and s.de_ce and s.la_ce and s.semnale, s.titlu)
            self.assertEqual(s.pe_tgn, (), s.titlu)
            self.assertNotIn("TGN", repr(s), s.titlu)
            for x in (s.ce_e, *s.la_ce):
                self.assertIn(pe_ecran(x), text)
            for k in s.termeni:
                self.assertIn(f'href="/manual?c={k}"', h)
        self.assertEqual(text.count("Ce e bine, ce e semnal de alarmă"), 11)
        self.assertEqual(pagina.raspuns_manual("capitol=nu-exista")[0], 404)

    def test_scorurile_pe_larg(self):
        """Cererea autorului (16.11.2026): fiecare din cele 9 criterii Piotroski pe larg, la fel Beneish; Altman alături;
        ratingul de credit, regulă pentru toate firmele. Nu acoperă: dacă explicația se înțelege — o judecă autorul."""
        p, b = (dict(x[1]) for x in manual.FUNDAMENTALA.sectiuni[1].pe_larg)
        self.assertEqual(sum(k[0].isdigit() for k in p), 9)
        self.assertEqual({k.split(",")[0] for k in b} - {"Ce e", "Cum se citește"},
                         {"DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA"})
        self.assertEqual(sum(k.startswith("X") for k in dict(manual.FUNDAMENTALA.sectiuni[5].pe_larg[0][1])), 4)
        text = html.unescape(re.sub(r"<[^>]+>", "", pagina.raspuns_manual("capitol=fundamentala")[1]))
        for titlu, paragrafe in (*manual.FUNDAMENTALA.sectiuni[1].pe_larg, *manual.FUNDAMENTALA.sectiuni[5].pe_larg):
            self.assertIn(titlu, text)
            for cap, x in paragrafe:
                self.assertIn(f"{cap}. {x}", text)
        self.assertIn("ratingul de credit (Fitch, S&P, Moody's), la toate firmele", text)


class CapitolulTehnic(unittest.TestCase):
    """Capitolul „Analiza tehnică” (propunerea, ediția a doua, validată de autor pe 17.11.2026:
    un document de lucru privat). Ține: cele zece familii în ordinea validată, după
    capitolul fundamental, fiecare cu toate părțile ei, ideile autorului (Fibonacci, Parabolic SAR, DMI, stocasticul,
    capitularea) în text; după datoria 31 (planul tehnic, pasul 5): fără TGN, cu numele standard și cu proba pe BVB pe
    fiecare familie. Nu acoperă: dacă numele standard sunt cele potrivite (verificate pe surse, în plan) și dacă
    textul se înțelege — le judecă autorul."""

    def test_trendul_dupa_regula_din_cod(self):
        # auditul TGN/SNN, constatarea 16 (autorul, 21.11.2026: „Manualul după cod”): Manualul scrie regula din
        # `tehnic.trend`, cea probată, nu una mai strictă (media pe 50, ADX peste 25, confirmare)
        import inspect
        from mymoneylab import tehnic
        semnale = " ".join(manual.TEHNICA.sectiuni[0].semnale)
        p = inspect.signature(tehnic.trend).parameters
        self.assertIn(f"media pe {p['n'].default} de zile", semnale)
        self.assertIn(f"acum {p['inapoi'].default} de zile de bursă", semnale)
        self.assertIn(f"{p['n'].default + p['inapoi'].default} de zile de istoric", semnale)
        self.assertIn("ADX sub 20", semnale)
        self.assertIn("adx_ < 20", inspect.getsource(tehnic.trend))
        self.assertNotIn("ADX peste 25", semnale)
        self.assertIn("fără confirmare", semnale)

    def test_ordinea_validata(self):
        titluri = [s.titlu for s in manual.TEHNICA.sectiuni]
        self.assertEqual(len(titluri), 10)
        for i, inceput in enumerate(("Trendul", "Impulsul", "Riscul", "Piața din jur", "Evenimentele",
                                     "Nivelurile", "Volumul", "Figurile", "Oscilatorii", "Ce se pomenește")):
            self.assertTrue(titluri[i].startswith(inceput), titluri[i])
        self.assertEqual(list(manual.CAPITOLE)[-2:], ["tehnica", "diversificare"])   # diversificarea, după (17.11.2026)

    def test_pagina_capitolului(self):
        cod, h = pagina.raspuns_manual("")
        self.assertIn('href="/manual?capitol=tehnica"', h)
        for k in ("pp_pe", "pp_pe_fwd", "pp_pbv", "pp_dy"):     # termenii la care trimite capitolul, tot generali
            self.assertNotIn("TGN", repr(manual.TERMENI[k]), k)
        cod, h = pagina.raspuns_manual("capitol=tehnica")
        self.assertEqual(cod, 200)
        text = html.unescape(re.sub(r"<[^>]+>", "", h))
        poz = [text.index(f"{i}. {s.titlu}") for i, s in enumerate(manual.TEHNICA.sectiuni, 1)]
        self.assertEqual(poz, sorted(poz))
        for s in manual.TEHNICA.sectiuni:
            self.assertTrue(s.ce_e and s.de_ce and s.la_ce and s.semnale, s.titlu)
            for x in (*s.la_ce, *s.pe_bvb):
                self.assertIn(pe_ecran(x), text)
        self.assertNotIn("TGN", text)                       # datoria 31: exemplele pe o firmă, pe pagina ei (pasul 5)
        self.assertEqual(h.count("<h3>Ce a arătat proba pe BVB</h3>"), 9)   # toate familiile, afară de „Ce se pomenește”
        self.assertIn("(Relative Strength Index; overbought, oversold)", text)   # numele standard, lângă indicator
        for idee in ("Fibonacci", "Parabolic SAR", "DMI și ADX", "stocasticul", "capitularea", "exercițiu, netestat"):
            self.assertIn(idee, text)
        self.assertIn('href="/manual?capitol=fundamentala"', h)


class CapitolulMacro(unittest.TestCase):
    """Capitolul „Analiza macroeconomică pentru România” (cererea autorului, 16.11.2026; propunerea, cu observațiile
    lui: un document de lucru privat). Ține: locul înaintea celui fundamental, cele 13
    secțiuni cerute, în cinci grupuri (dobânzile din România, zona euro și SUA, una lângă alta; autorul, 16.11.2026), fiecare cifră de azi cu data citirii lângă ea și cele trei rânduri pentru tine (acțiuni, ETF-uri,
    Fidelis). Nu acoperă: dacă cifrele sunt încă la zi și dacă textul se înțelege — le judecă refacerea trimestrială și
    autorul."""

    def test_curba_dobanzilor(self):
        """Mutată din analiza tehnică (autorul, 17.11.2026): regula, semnalul și cifrele de azi, România și SUA."""
        s = manual.MACRO.sectiuni[0]
        self.assertTrue(any(x.startswith("curba dobânzilor = randamentul pe 10 ani") for x in s.la_ce))
        self.assertTrue(any("curba dobânzilor inversată" in x for x in s.semnale))
        self.assertEqual(sum(x.startswith("curba dobânzilor în ") for x in s.acum), 2)
        self.assertTrue(any("Curba dobânzilor (10 ani − 3 luni" in x for x in manual.MACRO.sinteza))  # vizibilă sus

    def test_inaintea_capitolului_fundamental(self):
        self.assertEqual(list(manual.CAPITOLE), ["macro", "fundamentala", "tehnica", "diversificare"])
        text = html.unescape(re.sub(r"<[^>]+>", "", pagina.raspuns_manual("")[1]))
        self.assertLess(text.index("Analiza macroeconomică pentru România"), text.index("Analiza fundamentală"))

    def test_sectiunile_cerute(self):
        titluri = [s.titlu for s in manual.MACRO.sectiuni]
        self.assertEqual(len(titluri), 13)
        self.assertEqual(titluri[:4], ["Dobânzile din România", "Inflația", "Dobânda și economia zonei euro (BCE)",
                                       "Dobânda din SUA (Fed)"])
        grupuri = [s.grup for s in manual.MACRO.sectiuni]
        self.assertTrue(all(grupuri))
        self.assertEqual(len(set(grupuri)), 5)
        self.assertEqual([g for i, g in enumerate(grupuri) if i == 0 or g != grupuri[i - 1]],
                         list(dict.fromkeys(grupuri)))  # fiecare grup, într-un singur bloc
        for cerut in ("Cursul leului", "Piața americană", "Energia, petrolul, gazele și războaiele", "Refugiile",
                      "Statutul pieței"):               # observațiile autorului pe prima propunere
            self.assertTrue(any(t.startswith(cerut) for t in titluri), cerut)

    def test_fiecare_sectiune_completa(self):
        data = re.compile(r"\d{1,2}\.\d{1,2}\.20\d\d")
        for s in manual.MACRO.sectiuni:
            self.assertTrue(s.ce_e and s.de_ce and s.la_ce and s.semnale and s.acum, s.titlu)
            self.assertEqual([x.split(":")[0] + ":" for x in s.pentru_tine],
                             ["Acțiunile de la BVB:", "ETF-urile:", "Fidelis:"], s.titlu)
            cu_data = [x for x in s.acum if data.search(x)]
            self.assertTrue(cu_data, s.titlu)           # cel puțin o cifră a secțiunii, cu ziua citirii lângă ea

    def test_pagina(self):
        cod, h = pagina.raspuns_manual("capitol=macro")
        self.assertEqual(cod, 200)
        text = html.unescape(re.sub(r"<[^>]+>", "", h))
        poz = [text.index(f"{i}. {s.titlu}") for i, s in enumerate(manual.MACRO.sectiuni, 1)]
        self.assertEqual(poz, sorted(poz))
        self.assertEqual(h.count("<h3>România acum</h3>"), 13)
        self.assertEqual(h.count("<h3>Ce înseamnă pentru tine</h3>"), 13)
        self.assertLess(text.index("Sinteza"), text.index("Scorul macro, acum"))
        self.assertLess(text.index("Scorul macro, acum"), text.index("Cuprins"))
        self.assertEqual(h.count('class="grup-capitol"'), 5)
        fara = lambda x: re.sub(r"\[\[[^|\]]+\|([^\]]+)\]\]", r"\1", x)   # textul legăturii, fără adresă
        for s in manual.MACRO.sectiuni:
            for x in (*s.acum, *s.pentru_tine):
                self.assertIn(pe_ecran(fara(x)), text)
        self.assertIn('href="/rapoarte/fisier?ce=capitol&capitol=macro&format=pdf"', h)

    def test_observatiile_autorului(self):
        """Autorul, 16.11.2026: nimic „necitit”; trimiterile, numai ca legături; TGN iese din capitol (va fi capitol
        în fundamentalele lui); VIX și CDS explicate; cursul spus la fel la euro și la dolar, dinspre leu."""
        c = manual.MACRO
        texte = [*c.intro, *c.sinteza, *c.incheiere]
        for s in c.sectiuni:
            self.assertEqual(s.pe_tgn, (), s.titlu)
            texte += [s.ce_e, s.de_ce, *s.la_ce, *s.semnale, *s.acum, *s.pentru_tine]
        for x in texte:
            self.assertNotIn("necitit", x)
            self.assertNotIn("(vezi", x)
            self.assertNotIn("docs/", x)
        legaturi = re.findall(r"\[\[([^|\]]+)\|", " ".join(texte))
        self.assertTrue(legaturi)
        for adresa in legaturi:               # fiecare legătură duce undeva care există
            if adresa.startswith("#s"):
                self.assertLessEqual(int(adresa[2:]), len(c.sectiuni))
            elif adresa.startswith("/manual?c="):
                self.assertIn(adresa.split("=", 1)[1], manual.TERMENI)
            else:
                self.assertIn(adresa.split("capitol=", 1)[1], manual.CAPITOLE)
        rating = next(s for s in c.sectiuni if s.titlu.startswith("Ratingul"))
        self.assertIn("asigurare", rating.ce_e)
        refugii = next(s for s in c.sectiuni if s.titlu.startswith("Refugiile"))
        self.assertIn("opțiunile pe S&P 500", refugii.ce_e)
        curs = next(s for s in c.sectiuni if s.titlu.startswith("Cursul"))
        self.assertTrue(any("leul a pierdut" in x and "față de euro" in x for x in curs.acum))
        self.assertTrue(any("leul a pierdut" in x and "față de dolar" in x for x in curs.acum))

    def test_capitolul_ca_pdf(self):
        self.assertEqual(pagina.fisierul("ce=capitol&capitol=macro&format=xlsx")[0], 400)
        self.assertEqual(pagina.fisierul("ce=capitol&capitol=nu-exista&format=pdf")[0], 404)
        self.assertNotIn("format=pdf", pagina.html_capitol(manual.MACRO, tipar=True))


class FreeFloat(unittest.TestCase):
    """Regula autorului (16.11.2026): free float-ul și partea persoanelor fizice, la toate firmele, mai ales la cele mici."""

    def test_regula_in_capitolul_fundamental(self):
        s = next(x for x in manual.FUNDAMENTALA.sectiuni if x.titlu == "Cine conduce și cine decide")
        self.assertTrue(any("persoanele fizice" in x and "regula autorului" in x for x in s.la_ce))
        self.assertTrue(any("firmele mici" in x for x in s.semnale))

    def test_cifrele_pe_tgn(self):
        t = (Path(__file__).resolve().parents[1] / "docs" / "TGN-analiza-fundamentala.md").read_text(encoding="utf-8")
        self.assertIn("Cât rămâne în piață pentru persoanele fizice", t)
        self.assertEqual(round(188381504 * 0.3334 / 1e6, 1), 62.8)        # ≈ 62,8 mil. acțiuni
        self.assertAlmostEqual(30863 / (188381504 * 0.3334) * 100, 0.05, places=2)   # 0,05% într-o ședință
