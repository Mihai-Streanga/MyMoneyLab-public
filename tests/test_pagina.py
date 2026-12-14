"""Pagina locală: aceleași cifre și formule ca `raport.py`, puse în HTML; ruta de viață, portul ocupat, pornirile vechi."""
import html
import re
import threading
import time
import unittest
import urllib.error
import urllib.request
from datetime import date
from decimal import Decimal as D

from mymoneylab import calculator, dobanda, emisiuni, pagina, raport
from mymoneylab.forma import zi_ro

ZI = date(2026, 11, 2)


def _text(h: str) -> str:
    """HTML-ul fără etichete, cu entitățile desfăcute: ce citește autorul pe ecran."""
    return html.unescape(re.sub(r"<[^>]+>", "", h))


def _fara_explicatii(t: str) -> str:
    """Textul paginii fără explicațiile termenilor (B25), ca să se compare cu textul din terminal."""
    for _, x in pagina.TERMENI:
        t = t.replace(f" ({x})", "").replace(f", adică {x}", "").replace(f" ({x}; ", " (")
    return t


class Continutul(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zi, rez = pagina.rapoarte_zilei(ZI)
        cls.rez = rez
        cls.r = {r.simbol: r for r in rez}

    def test_emisiunea_are_fiecare_linie_a_raportului(self):
        h = _text(pagina.html_emisiune(self.r["R3606A"]))
        linii = [x.strip() for x in raport.text(self.r["R3606A"]) if x.strip()]
        self.assertGreater(len(linii), 40)
        for x in linii:
            self.assertIn(x, h)
        self.assertIn("2,7485 lei = 7,6000 × 132 / 365", h)
        self.assertIn("Cuponul următor: 25.06.2027", h)

    def test_fluxurile_raman_pe_coloane(self):
        h = pagina.html_emisiune(self.r["R3606A"])
        fluxuri = re.findall(r'<div class="cod">([^<]*)</div>', h)
        self.assertEqual(len(fluxuri), 12)   # capul, 10 plăți, Σ
        self.assertEqual(len({len(html.unescape(x)) for x in fluxuri[1:]}), 1, "aceeași lățime pe toate plățile")

    def test_toate_are_fiecare_celula_si_formulele(self):
        h = pagina.html_toate(self.zi, self.rez)
        randuri, refuzate = raport.randuri_tabel(self.rez)
        celule = [html.unescape(x) for x in re.findall(r"<td[^>]*>(?:<a [^>]*>)?([^<]*)", h)]
        for _, c in randuri:
            for x in c:
                self.assertIn(x, celule)
        self.assertEqual(h.count("<tr><td>"), len(randuri))
        t = _text(h)
        for f in raport.LEGENDA:
            self.assertIn(f, t)
        self.assertIn(f"Calendarul: {raport.NOTA_CALENDAR}", t)
        for r in refuzate:
            self.assertIn(f"{r.simbol} refuzat — {r.refuzat}", t)
        self.assertIn(f'href="/fidelis?simbol=R3606A&zi={ZI}"', h)

    def test_ordinea_dupa_randament(self):
        h = pagina.html_toate(self.zi, self.rez)
        simboluri = re.findall(r'<tr><td>\d+</td><td class="st"><a href="[^"]*">(R\w+)</a>', h)
        y = [self.r[s].y for s in simboluri]
        self.assertEqual(y, sorted(y, reverse=True))

    def test_raspunsurile(self):
        cod, h = pagina.raspuns(f"simbol=r3606a&zi={ZI}")
        self.assertEqual(cod, 200)
        self.assertIn("<title>Raportul pe R3606A — MyMoneyLab</title>", h)
        self.assertIn('<input type="text" name="simbol" value="R3606A" list="emisiuni-sus"', h)
        cod, h = pagina.raspuns(f"simbol=toate&zi={ZI}")
        self.assertEqual(cod, 200)
        self.assertIn("<title>Toate emisiunile — MyMoneyLab</title>", h)
        self.assertEqual(pagina.raspuns(f"simbol=R9999Z&zi={ZI}")[0], 404)
        self.assertEqual(pagina.raspuns("zi=2.11.2026")[0], 200)   # cum o scrie calendarul, ZZ.LL.AAAA
        cod, h = pagina.raspuns("zi=31.02.2026")
        self.assertEqual(cod, 400)
        self.assertIn("Ziua „31.02.2026” nu există în calendar.", _text(h))   # B46: forma e bună, ziua nu există
        cod, h = pagina.raspuns("zi=2026.11.02")
        self.assertEqual(cod, 400)
        self.assertIn("Ziua „2026.11.02” nu e scrisă ca ZZ.LL.AAAA (de pildă 12.11.2026).", _text(h))

    def test_vanzarea_in_2028(self):
        """B45: fără zilele libere pe 2028, mesajul spune ce înseamnă și ce poți face, fără fișier și fără adresă."""
        cod, h = pagina.raspuns_calculator("simbol=R3202A&cantitate=1&pret=98&zi=10.11.2026&zi_vanzare=17.01.2028")
        self.assertEqual(cod, 400)
        self.assertIn("o zi din 2028 nu se poate socoti încă: BVB n-a publicat zilele în care bursa e închisă în 2028 "
                      "(se verifică în decembrie). Alege o zi până la 31.12.2027.", _text(h))
        self.assertNotIn(".json", _text(h))
        self.assertNotIn("bvb.ro", _text(h))

    def test_calendarul_romanesc(self):
        # cererea autorului: ZZ.LL.AAAA, zilele fără bursă (lista BVB) în pagină, pentru roșu
        self.assertEqual(pagina.citeste_zi("2.11.2026"), date(2026, 11, 2))
        self.assertEqual(pagina.citeste_zi("2026-11-02"), date(2026, 11, 2))
        with self.assertRaisesRegex(ValueError, "ZZ.LL.AAAA"):
            pagina.citeste_zi("11/02/2026")
        self.assertEqual(pagina.zi_camp("2026-11-02"), "02.11.2026")
        self.assertEqual(pagina.zi_camp(date(2026, 11, 2)), "02.11.2026")
        self.assertEqual(zi_ro(date(2026, 1, 5)), "05.01.2026")
        self.assertIn('value="02.11.2026" placeholder="zz.ll.aaaa"', pagina.camp_zi("zi", "2026-11-02"))
        h = pagina.raspuns(f"simbol=toate&zi={ZI}")[1]
        self.assertNotIn('type="date"', h)
        self.assertIn('class="zi" name="zi" value="02.11.2026"', h)
        self.assertIn('"2026-11-30"', h)   # Sf. Andrei, din zile_nelucratoare.json
        self.assertIn("Cu roșu: zilele fără bursă", h)
        # cererea autorului: emisă și scadența în română; legătura rămâne ISO
        self.assertIn('<td class="st">18.02.2026</td><td>6</td><td class="st">18.02.2032</td>', h)
        self.assertIn(f"/fidelis?simbol=R3202A&zi={ZI}\"", h)
        h = pagina.raspuns_calculator("cantitate=1&pret=98&simbol=R3202A&zi=2.11.2026")[1]
        self.assertIn('name="zi" value="02.11.2026"', h)
        self.assertIn("Cumpărarea în 02.11.2026", h)

    def test_la_scadenta_din_ziua_vanzarii(self):
        # cererea autorului: sub calendarul zilei vânzării, „La scadență”; câmpul rămâne cu textul ales
        cod, h = pagina.raspuns_calculator("cantitate=2&pret=98&simbol=R3202A&zi=27.10.2026&zi_vanzare=la+scadență")
        self.assertEqual(cod, 200)
        self.assertIn('name="zi_vanzare" value="la scadență"', h)
        self.assertIn("La scadență, 18.02.2032", _text(h))
        self.assertIn('camp.name === "zi_vanzare"', h)
        self.assertIn('data-zi="la scadență"', h)

    def test_fara_dupa_deschidere(self):
        # autorul, 18.11.2026, „scoatem”: bara n-are alegerea momentului, tabelul n-are coloana „momentul”, iar o
        # legătură veche cu „moment=deschidere” dă raportul de seară, ca oricare
        cod, h = pagina.raspuns("simbol=toate&zi=2026-11-03&moment=deschidere")
        self.assertEqual(cod, 200)
        self.assertNotIn('name="moment"', h)
        self.assertNotIn("după deschidere", _text(h))
        self.assertIn("pe datele până la 03.11.2026 inclusiv", _text(h))
        self.assertNotIn("moment=", h)
        self.assertNotIn(">momentul<", h)
        self.assertNotIn('name="moment"', pagina.raspuns_rapoarte("")[1])

    def test_fara_verdicte_si_fara_html_strecurat(self):
        cod, h = pagina.raspuns(f"simbol=<script>&zi={ZI}")
        self.assertEqual(cod, 404)
        self.assertNotIn("<SCRIPT>", h)
        self.assertIn("&lt;SCRIPT&gt;", h)
        t = _text(pagina.raspuns(f"zi={ZI}")[1]).lower()
        self.assertNotIn("recomand", t.replace("fără recomandări", ""))

    def test_memoria_tine_cat_nu_se_schimba_fisierele(self):
        self.assertIs(pagina.rapoarte_zilei(ZI), pagina.rapoarte_zilei(ZI))


class LimbaOmului(unittest.TestCase):
    """B25 (auditul din 11.11.2026): pe ecran nu apar căi de fișier, comenzi de terminal, „datoria N”, „SPEC” sau nume
    de câmpuri din API. Plasa acoperă paginile de aici, fără Portofoliu și Istoric (citesc `date/personal/`); nu
    acoperă textul din `title` și nici paginile neîncărcate aici."""

    # un PDF numit pe ecran e raportul firmei, cu numele lui public de pe bvb.ro: sursa la vedere, nu o cale (B74);
    # o cale `docs/…pdf` o prinde tiparul dosarelor
    TIPARE = (r"[\w./-]*\.(?:jsonl?|py|md|csv|html?|xlsx)\b", r"\b(?:date|descarcari|docs|src)/", r"py -m",
              r"PYTHONPATH", r"datori(?:a|ile) \d+", r"\bSPEC\b", r"\bzona \d+", r"\betapa F\b", r"\betapa firmelor\b",
              r"\b(?:Activity|holdings|avgPrice|DailyValues|Trades|Level2|Ammount)\b")

    def test_paginile_fara_limba_depozitului(self):
        pagini = {
            "raportul": pagina.raspuns(f"simbol=R3202A&zi={ZI}"),
            "toate": pagina.raspuns(f"simbol=toate&zi={ZI}"),
            "dimineata, la raport": pagina.raspuns("simbol=toate&zi=2026-11-03&moment=deschidere"),
            "calculatorul": pagina.raspuns_calculator(f"simbol=R3202A&cantitate=2&pret=98,00&zi={ZI}"),
            "la scadență": pagina.raspuns_calculator("cantitate=2&pret=98&simbol=R3202A&zi=27.10.2026&zi_vanzare=la+scadență"),
            "fără emisiune": pagina.raspuns_calculator("simbol=R9999Z&cantitate=2&pret=98"),
            "manualul": pagina.raspuns_manual(""),
            # B74 (auditul v2): paginile v2, cu textele scrise de mână ale fișelor și ale analizelor
            "forecast": pagina.raspuns_forecasturi(""),
            "fișa TGN": pagina.raspuns_actiuni("simbol=TGN"),
            "BVB": pagina.raspuns_actiuni(""),
            "universul": pagina.raspuns_actiuni("ce=univers"),
            "BET-FI": pagina.raspuns_actiuni("indice=BET-FI"),
            **{f"analize {a}": pagina.raspuns_analize(f"ce={a}") for a in ("macro", "fundamentala", "tehnica")},
        }
        for nume, (_, h) in pagini.items():
            t = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
            t = html.unescape(re.sub(r"<[^>]+>", " ", t))
            for tip in self.TIPARE:
                self.assertEqual(re.findall(tip, t), [], (nume, tip))

    def test_acordul_data_si_mesajele_b73(self):
        """B73 (auditul v2): „1 tranzacție”, nu „1 tranzacții”; data în forma ZZ.LL.AAAA; fișa unui simbol necunoscut
        spune ce poți face, fără dosarul din cod; Istoricul are butonul de citire, care rămâne pe Istoric."""
        from mymoneylab import fisa_actiune, forma, zile_bursa
        self.assertEqual(forma.cu_de(1, "tranzacții"), "1 tranzacție")
        self.assertEqual(forma.cu_de(1, "zile de bursă"), "1 zi de bursă")
        self.assertEqual(forma.cu_de(1, "titluri", "titlu"), "1 titlu")
        self.assertEqual(forma.cu_de(30, "simboluri"), "30 de simboluri")
        self.assertEqual(forma.cu_de(1, "săptămâni"), "1 săptămâni")         # fără singular cunoscut: neschimbat
        with self.assertRaisesRegex(ValueError, r"^15\.01\.2028 nu e zi de bursă"):
            zile_bursa.incarca().decontare(date(2028, 1, 15))
        with self.assertRaises(ValueError) as e:
            fisa_actiune.construieste("XYZQ")
        self.assertNotIn("date/", str(e.exception))
        from unittest import mock
        with mock.patch.object(pagina, "istoricul_contului", side_effect=ValueError("fără operații")), \
                mock.patch.object(pagina.portofoliu, "la_zi", return_value=""):
            h = pagina.raspuns_istoric("")[1]
        self.assertIn('href="/istoric?api=acum"', h)
        self.assertNotIn("revino aici", h)


class TermeniiExplicati(unittest.TestCase):
    """B25, partea a doua: REGT, T+2, Macaulay, Nelson-Siegel, „ținta B”, „cohorte” primesc explicația la prima apariție
    din textul paginii, o singură dată."""

    def test_prima_aparitie_din_text_nu_din_tabel(self):
        h = pagina.explica_termeni("<table><tr><td>REGT</td></tr></table><p>pe REGT azi; iar REGT</p>")
        self.assertIn("<td>REGT</td>", h)
        self.assertIn("<p>pe REGT (piața obișnuită a bursei pentru cumpărări și vânzări) azi; iar REGT</p>", h)

    def test_in_paranteza_si_langa_paranteza(self):
        h = pagina.explica_termeni("<p>decontarea (T+2, calendarul BVB)</p><p>închiderea pe REGT (80 de titluri)</p>")
        self.assertIn("(T+2, adică banii și titlurile se schimbă la două zile de bursă după tranzacție, calendarul BVB)", h)
        self.assertIn("REGT (piața obișnuită a bursei pentru cumpărări și vânzări; 80 de titluri)", h)

    def test_raportul_explica_fiecare_termen_o_data(self):
        t = _text(pagina.raspuns(f"simbol=R3202A&zi={ZI}")[1])
        for termen, explicatie in (("REGT", "piața obișnuită a bursei"), ("T+2", "banii și titlurile se schimbă"),
                                   ("Durata Macaulay", "îți vin banii înapoi"), ("Nelson-Siegel", "o curbă netedă")):
            self.assertIn(termen, t)
            self.assertEqual(t.count(explicatie), 1, termen)


class Calculatorul(unittest.TestCase):
    def test_emisiunea_se_scrie_cu_propuneri(self):
        # proba fără agent (8.11.2026): în lista derulantă de ~80 de emisiuni autorul nu putea scrie
        h = pagina.raspuns_calculator("")[1]
        self.assertIn('<input type="text" name="simbol" value="" list="emisiuni-calc"', h)
        self.assertNotIn('<select name="simbol">', h)
        from mymoneylab import curba
        fara = curba.cupon_majorat(emisiuni.din_2025(emisiuni.incarca()))    # seriile „+1 p.”, scoase (18.11.2026)
        self.assertTrue({"R2706B", "R2712D", "R2810B"} <= fara)
        for s in emisiuni.incarca():
            (self.assertNotIn if s in fara else self.assertIn)(f'<option value="{s}">', h)
        cod, h = pagina.raspuns_calculator("simbol=R9999Z&cantitate=2&pret=98")
        self.assertEqual(cod, 400)
        self.assertIn("R9999Z: nu e în lista emisiunilor Fidelis", h)

    def test_are_fiecare_linie_a_calculului(self):
        cod, h = pagina.raspuns_calculator(f"simbol=r3202a&cantitate=2&pret=98,00&zi={ZI}")
        self.assertEqual(cod, 200)
        c = calculator.calculeaza(2, D(98), simbol="R3202A", zi=ZI)
        t = _fara_explicatii(_text(h))
        for x in calculator.text(c):
            self.assertIn(x.strip(), t)
        self.assertIn('name="simbol" value="R3202A" list="emisiuni-calc"', h)
        self.assertIn('<div class="card"><b>Pe scurt</b>', h)
        for e, v in calculator.pe_scurt(c):
            self.assertIn(f"{e}</dt><dd>{v}</dd>", html.unescape(h))

    def test_formularul_gol_si_greselile(self):
        cod, h = pagina.raspuns_calculator("")
        self.assertEqual(cod, 200)
        self.assertIn('<option value="fidelis_din_2025" selected>', h)
        for q, mesaj in (("cantitate=2,5&pret=98", "nu e un număr întreg"), ("cantitate=2&pret=abc", "„abc” nu e"),
                         ("cantitate=2&pret=inf", "„inf” nu e"), (f"simbol=R3202A&cantitate=2&pret=98&zi=2026-11-01",
                                                                 "nu e zi de bursă")):
            with self.subTest(q):
                cod, h = pagina.raspuns_calculator(q)
                self.assertEqual(cod, 400)
                self.assertIn(mesaj, _text(h))

    def test_legatura_din_raport(self):
        _, rez = pagina.rapoarte_zilei(ZI)
        r, = [r for r in rez if r.simbol == "R3606A"]
        legatura = f'href="/calculator?simbol=R3606A&amp;cantitate=1&amp;pret=98.6000&amp;zi={ZI}"'
        h = pagina.raspuns(f"simbol=R3606A&zi={ZI}")[1]
        self.assertIn(legatura, h)
        self.assertLess(h.index(legatura), h.index("Raportul pe R3606A, pe datele"), "sus, înaintea raportului")
        self.assertNotIn("/calculator?", pagina.html_emisiune(r), "nu și în PDF")
        # B26: prețul din legătură, „98.6000”, se arată în Calculator cu virgulă
        cod, h = pagina.raspuns_calculator(f"simbol=R3606A&cantitate=1&pret=98.6000&zi={ZI}")
        self.assertEqual(cod, 200)
        self.assertIn('name="pret" value="98,6000"', h)


class FormulareleGoale(unittest.TestCase):
    """IDEI 4 (audit, 11.11.2026): fiecare formular GET, cu fiecare câmp golit și apoi lipsă, dă pagina sau un mesaj
    (200 sau 400), nu o eroare de program (excepția ar ieși pe ecran ca „Raportul a căzut”)."""
    FORMULARE = (
        ("calculatorul", pagina.raspuns_calculator,
         f"simbol=R3202A&profil=fidelis_din_2025&cantitate=2&pret=98,00&zi={ZI}&vanzare=99,00"
         f"&zi_vanzare=2026-11-05&tinta=1"),
        ("calculatorul fără emisiune", pagina.raspuns_calculator,
         f"profil=fidelis_din_2025&cantitate=2&pret=98,00&zi={ZI}&vanzare=99,00&dobanda=1,5&dobanda_vanzare=1,6"
         f"&curs=5,0&tinta=1"),
        ("raportul", pagina.raspuns, f"simbol=R3606A&zi={ZI}"),
    )

    def test_fiecare_camp_gol_si_lipsa(self):
        for nume, raspuns, bun in self.FORMULARE:
            campuri = [p.split("=", 1) for p in bun.split("&")]
            for i, (camp, _) in enumerate(campuri):
                for fel, q in (("gol", "&".join(f"{c}={'' if j == i else v}" for j, (c, v) in enumerate(campuri))),
                               ("lipsă", "&".join(f"{c}={v}" for j, (c, v) in enumerate(campuri) if j != i))):
                    with self.subTest(formular=nume, camp=camp, fel=fel):
                        cod, h = raspuns(q)
                        self.assertIn(cod, (200, 400, 404), _text(h)[-300:])

    def test_pretul_gol_spune_ce_lipseste(self):
        cod, h = pagina.raspuns_calculator(f"simbol=R3202A&cantitate=2&pret=&zi={ZI}")
        self.assertEqual(cod, 400)
        self.assertIn("lipsește prețul de cumpărare", _text(h))


class Serverul(unittest.TestCase):
    def setUp(self):
        self.s = pagina.server(0)
        self.port = self.s.server_address[1]
        threading.Thread(target=self.s.serve_forever, daemon=True).start()

    def tearDown(self):
        self.s.shutdown()
        self.s.server_close()

    def _get(self, cale):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{cale}", timeout=60) as r:   # 60 s: sub încărcare, „Predicții” a trecut de 10 s (11.11.2026)
                return r.status, r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read().decode("utf-8")

    def test_ruta_de_viata(self):
        self.assertEqual(self._get("/viata"), (200, "viu"))

    def _cere(self, metoda, cale, antete, corp=None):
        import http.client
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            c.request(metoda, cale, body=corp, headers=antete)
            r = c.getresponse()
            return r.status, r.read().decode("utf-8")
        finally:
            c.close()

    def test_cererile_straine_refuzate(self):
        """B17: alt nume în `Host` (DNS rebinding) și un formular de pe alt site nu trec; pagina însăși trece."""
        acasa = f"127.0.0.1:{self.port}"
        cod, h = self._cere("GET", "/viata", {"Host": f"rau.exemplu:{self.port}"})
        self.assertEqual(cod, 403)
        self.assertIn("nu e a paginii", h)
        corp = "x=1"
        antete = {"Host": acasa, "Content-Type": "application/x-www-form-urlencoded"}
        for strain in ({"Origin": "https://rau.exemplu"}, {"Origin": "null"},
                       {"Origin": f"http://{acasa}", "Sec-Fetch-Site": "cross-site"}):
            with self.subTest(strain):
                cod, h = self._cere("POST", "/nu-exista", {**antete, **strain}, corp)
                self.assertEqual(cod, 403)
                self.assertIn("Cererea nu e primită", h)
        for bun in ({"Origin": f"http://{acasa}", "Sec-Fetch-Site": "same-origin"},
                    {"Origin": f"http://localhost:{self.port}"}, {}):
            with self.subTest(bun):
                cod, _ = self._cere("POST", "/nu-exista", {**antete, **bun, "Host": acasa}, corp)
                self.assertNotEqual(cod, 403)
        self.assertEqual(self._cere("GET", "/viata", {"Host": f"localhost:{self.port}"}), (200, "viu"))

    def test_legaturile_care_schimba_refuzate_de_pe_alt_site(self):
        """B66: `/pozitii?api=acum`, `/istoric`, `/forecasturi?actualizeaza=acum`, `?t3=` nu pornesc de pe alt site
        (un `<img src=…>`); paginile obișnuite, da. Refuzul vine înainte de orice conectare sau scriere."""
        acasa = {"Host": f"127.0.0.1:{self.port}"}
        for cale in ("/pozitii?api=acum", "/istoric", "/forecasturi?actualizeaza=acum", "/actiuni?t3=50&luni=6"):
            for strain in ({"Sec-Fetch-Site": "cross-site"}, {"Sec-Fetch-Site": "same-site"}):
                with self.subTest(cale=cale, antet=strain):
                    cod, h = self._cere("GET", cale, {**acasa, **strain})
                    self.assertEqual(cod, 403)
                    self.assertIn("alt site", h)
        self.assertEqual(self._cere("GET", "/viata", {**acasa, "Sec-Fetch-Site": "cross-site"}), (200, "viu"))
        self.assertTrue(pagina.get_schimba("/pozitii", "api=acum"))
        self.assertTrue(pagina.get_schimba("/actiuni", "simbol=TGN&t3=40&luni=3"))
        for cale, q in (("/pozitii", ""), ("/forecasturi", ""), ("/actiuni", "simbol=TGN"), ("/actiuni", "t3=40")):
            self.assertFalse(pagina.get_schimba(cale, q), (cale, q))

    def test_alta_cale(self):
        self.assertEqual(self._get("/nu-exista")[0], 404)
        cod, h = self._get("/calculator?profil=actiuni_bvb&cantitate=100&pret=10&curs=5.34")
        self.assertEqual(cod, 200)
        self.assertIn("10,1145 lei pe titlu", h)
        for scoasa in ("/seara", "/forecast", "/predictii", "/exercitii"):     # ieșite (autorul, 18.11.2026)
            self.assertEqual(self._get(scoasa)[0], 404, scoasa)

    def test_asculta_numai_pe_masina(self):
        self.assertEqual(self.s.server_address[0], "127.0.0.1")

    def test_portul_ocupat_se_vede(self):
        with self.assertRaises(OSError):
            pagina.server(self.port).server_close()


class BaraDeSus(unittest.TestCase):
    """B51: bara de sus arată emisiunea paginii, nu „toate”, în Calculator."""
    def _in_bara(self, html):
        return re.search(r'<header>.*?name="simbol" value="([^"]*)"', html, re.S).group(1)

    def test_calculatorul_pe_o_emisiune(self):
        self.assertEqual(self._in_bara(pagina.raspuns_calculator("simbol=r3202a")[1]), "R3202A")
        self.assertEqual(self._in_bara(pagina.raspuns_calculator("")[1]), pagina.TOATE)


class Pornirea(unittest.TestCase):
    def test_de_oprit(self):
        procese = [
            (1, 0, "explorer.exe", "explorer"),
            (10, 1, "wscript.exe", "wscript Porneste_MyMoneyLab.vbs"),
            (11, 10, "pyw.exe", "pyw -m mymoneylab.pagina"),            # lansatorul pornirii vechi
            (12, 11, "pythonw.exe", "pythonw.exe -m mymoneylab.pagina"),  # serverul vechi
            (13, 12, "chrome.exe", "chrome http://127.0.0.1:8790"),      # browserul pornit de el: rămâne
            (20, 1, "bash.exe", "bash -c 'py -m mymoneylab.pagina'"),    # o comandă care doar pomenește modulul
            (30, 1, "python.exe", "python -m mymoneylab.paginatie"),     # alt modul
            (40, 1, "pyw.exe", "pyw -m mymoneylab.pagina"),              # lansatorul de acum
            (41, 40, "pythonw.exe", "pythonw.exe -m mymoneylab.pagina --port 8790"),   # eu
        ]
        self.assertEqual(pagina.de_oprit(procese, 41), [11, 12])

    def test_de_oprit_numai_de_acelasi_fel(self):
        """B38: proba pe date sintetice nu închide pagina autorului, iar pornirea autorului nu închide proba."""
        procese = [
            (11, 1, "pythonw.exe", "pythonw.exe -m mymoneylab.pagina"),                           # a autorului
            (21, 1, "python.exe", "python -m mymoneylab.pagina --sintetic --fara-browser"),       # o probă veche
            (31, 1, "python.exe", "python -m mymoneylab.pagina --sintetic --port 8792"),          # eu, proba
            (41, 1, "pythonw.exe", "pythonw.exe -m mymoneylab.pagina --port 8790"),               # eu, a autorului
        ]
        self.assertEqual(pagina.de_oprit(procese, 31, sintetic=True), [21])
        self.assertEqual(pagina.de_oprit(procese, 41), [11])

    def test_nu_porneste_spune_pe_ecran(self):
        vazut = []
        self.assertEqual(pagina.nu_porneste("portul e ocupat", vazut.append), 1)
        self.assertEqual(vazut, ["portul e ocupat"])

    def test_browserul_dupa_cale(self):
        p = pagina.browserul()
        if p is not None:
            self.assertTrue(p.is_file())
            self.assertIn(p.name, ("chrome.exe", "msedge.exe"))

    def test_taburile_numai_ale_paginii(self):
        ps = (pagina.Path(pagina.__file__).parent / "inchide_taburi.ps1").read_text(encoding="utf-8")
        tipar = "(^| [—–-] )MyMoneyLab( - |$)"
        self.assertIn(f"-cmatch '{tipar}'", ps)
        self.assertNotIn("HarnessCraft", ps)
        unealta = (pagina.Path(pagina.__file__).parents[2] / ".claude" / "inchide-aplicatia.py").read_text(encoding="utf-8")
        self.assertIn(f'TITLU = r"{tipar}"', unealta)   # același tipar în unealta de închidere a sesiunii
        # pagina de start („MyMoneyLab”, fără „ — ”) nu era prinsă: tabul nou nu se vedea și nu se închidea nimic
        for titlu in ("MyMoneyLab", "Acasă — MyMoneyLab", "TGN — MyMoneyLab - Memory usage - 42 MB",
                      "MyMoneyLab - Memory usage - 61 MB"):
            self.assertRegex(titlu, tipar)
        for titlu in ("autor/MyMoneyLab: privat", "MyMoneyLab-v2-idei.md - Visual Studio Code", "MyMoneyLabX"):
            self.assertNotRegex(titlu, tipar)


if __name__ == "__main__":
    unittest.main()


class CalculatorulDinPortofoliu(unittest.TestCase):
    """Proba fără agent (8.11.2026), cererea autorului: „nu știu la ce preț am cumpărat și în ce dată; dacă dețin
    titlul, câmpurile trebuie completate automat”. Pe portofoliul sintetic, nu pe al autorului."""

    def setUp(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest import mock
        from mymoneylab import portofoliu
        from mymoneylab.sintetic import PORTOFOLIU
        d = tempfile.TemporaryDirectory(prefix="tmp-calc-")
        self.addCleanup(d.cleanup)
        f = Path(d.name) / "portofoliu.json"
        f.write_text(json.dumps(PORTOFOLIU), encoding="utf-8")
        m = mock.patch.object(portofoliu, "FISIER", f)
        m.start()
        self.addCleanup(m.stop)

    def test_completeaza_pozitia_detinuta(self):
        from datetime import datetime
        tale = pagina.detinute()
        self.assertEqual(tale, {"R3202A": {"cantitate": 2, "zi": "2026-10-28", "pret": "98.00"}})
        q = {"simbol": "R3202A"}
        nota = pagina.din_portofoliu(q, tale, datetime(2026, 11, 8, 12, 0))
        self.assertEqual(q, {"simbol": "R3202A", "pret": "98,0000", "zi": "28.10.2026", "cantitate": "2",
                             "zi_vanzare": "09.11.2026"})          # duminică: vânzarea, în ședința de luni
        self.assertIn("Completat din portofoliul tău", nota)
        q = {"simbol": "R3202A", "pret": "97,50"}               # prețul scris de autor rămâne
        self.assertEqual(pagina.din_portofoliu(q, tale), "")
        self.assertEqual(q, {"simbol": "R3202A", "pret": "97,50"})
        self.assertEqual(pagina.din_portofoliu({"simbol": "R3005A"}, tale), "")

    def test_ziua_omului_ramane(self):
        """B47: cu prețul gol și ziua scrisă de om, ziua rămâne; nota spune pe nume ce s-a luat din portofoliu."""
        from datetime import datetime
        q = {"simbol": "R3202A", "zi": "10.11.2026", "cantitate": "96"}
        nota = pagina.din_portofoliu(q, pagina.detinute(), datetime(2026, 11, 8, 12, 0))
        self.assertEqual(q, {"simbol": "R3202A", "pret": "98,0000", "zi": "10.11.2026", "cantitate": "96",
                             "zi_vanzare": "09.11.2026"})
        self.assertEqual(nota, "Completat din portofoliul tău (Brokerul, 2 titluri R3202A): prețul net 98,0000 "
                               "(cumpărat în 28.10.2026); vânzarea, în ședința din 09.11.2026. Ziua cumpărării ta, "
                               "10.11.2026, rămâne. Poți schimba oricare câmp și apeși „Calculează”.")

    def test_pagina_calculeaza_cu_tinta(self):
        # ziua vânzării, fixată: implicit e ședința de mâine, iar dobânda la vânzare, rotunjită la ban, mută ținta cu
        # 0,0002 de la o zi la alta (9.11.2026: 98,5214 cu vânzarea pe 9.11, 98,5216 pe 10.11)
        cod, h = pagina.raspuns_calculator("simbol=r3202a&vanzare=98,60&tinta=0,3&zi_vanzare=09.11.2026")
        self.assertEqual(cod, 200)
        t = _text(h)
        self.assertIn("Completat din portofoliul tău", t)
        self.assertIn("2 × 98,0000, R3202A", t)
        self.assertIn("Vânzarea la ținta 0,30%, la 98,5214", t)     # aceeași cu ținta din Portofoliu
        self.assertIn("în procente: 3 = 3%, 0,3 = 0,30%", t)       # autorul a scris 0.03 pentru 3%
        self.assertIn('<option value="R3202A">deții 2</option>', h)


class CuponulUrmator(unittest.TestCase):
    """Pe „Portofoliu”: data plății cuponului următor și, în paranteză, data de referință (ideea autorului, 9.11.2026)."""

    @staticmethod
    def lista(referinte=()):
        e = dobanda.Emisiune("R2706A", D("7.35"), date(2025, 6, 19), date(2027, 6, 19), referinte)
        return {"R2706A": emisiuni.Listare(e, date(2025, 6, 20), 3178072, "RON")}

    def test_referinta_cunoscuta_si_socotita(self):
        lista = self.lista((date(2026, 6, 10),))
        self.assertEqual(pagina._cupon_urmator("R2706A", lista, date(2026, 6, 1)), "19.06.2026 (10.06)")
        self.assertEqual(pagina._cupon_urmator("R2706A", lista, date(2026, 11, 9)), "19.06.2027 (~10.06)")

    def test_ziua_platii_trece_la_urmatorul_si_dupa_scadenta_nimic(self):
        lista = self.lista()
        self.assertEqual(pagina._cupon_urmator("R2706A", lista, date(2026, 6, 19)), "19.06.2027 (~10.06)")
        self.assertEqual(pagina._cupon_urmator("R2706A", lista, date(2027, 6, 19)), "—")
        self.assertEqual(pagina._cupon_urmator("R9999A", lista, date(2026, 6, 1)), "—")

    def test_coloana_langa_dobanda_ta(self):
        c = list(pagina.PORTOFOLIU_COLOANE)
        self.assertEqual(c.index("Acum: cuponul (referința)"), c.index("Acum: dobânda ta (lei)") + 1)


class CapulPozitiilor(unittest.TestCase):
    """Potrivirile tabelului pozițiilor (cererea autorului, 9.11.2026): coloanele egale, căsuțele egale, capul pe cel mult
    două rânduri; lățimea și celulele care ies le prinde `tests/test_latime.py`, prin unealta de capturi a depozitului privat."""

    def test_fara_grup_titlul_pe_ambele_randuri(self):
        cap = pagina._cap_grupat(pagina.POZ_GRUPURI)
        sus, jos = re.findall(r"<tr>(.*?)</tr>", cap)
        self.assertIn('<th rowspan="2" class="ambele g">locul după randament</th>', sus)
        self.assertNotIn("locul după randament", jos)
        self.assertNotIn('<th colspan="1"', sus)            # nicio celulă goală de grup deasupra
        self.assertEqual(len(re.findall(r"<th[ >]", jos)), len(pagina.PORTOFOLIU_COLOANE) - 1)

    def test_titlul_cu_paranteza_e_scurt_si_nu_repeta_grupul(self):
        for g, cc in pagina.POZ_GRUPURI:
            for c in cc:
                if "(" in c:
                    titlu = c.split(" (")[0]
                    self.assertLessEqual(len(titlu), 13, c)      # un rând, în coloana egală
                    if g:
                        self.assertNotIn(g.split()[0].lower(), c.lower(), c)

    def test_ordinul_pretul_cu_titlurile_dedesubt(self):
        col = "Ordinul tău de vânzare: titluri × preț"
        self.assertEqual(pagina.casuta(col, "2 × 98,5200")[1],
                         '<div class="cut"><b>98,5200</b><span class=sub>2 titluri</span></div>')
        self.assertIn("1\xa0titlu<", pagina.casuta(col, "1 × 98,5200")[1])
        self.assertEqual(pagina.casuta(col, "2 × 98,52; 1 × 99,00")[0], "")       # mai multe ordine: text simplu

    def test_coloanele_egale_in_css(self):
        self.assertIn("table.poz { width: 100%; table-layout: fixed; }", pagina.CSS)


class TermeniiDePeEcran(unittest.TestCase):
    """B52: fără comandă de terminal, bid și ask explicați, „fără lipitură” în loc de „din —”, contul lângă „API”."""

    def test_fara_comanda_de_terminal(self):
        zi, rez = pagina.rapoarte_zilei(ZI)
        t = raport.titlu_tabel(zi, rez) + "\n".join(raport.text(rez[0]))
        self.assertNotIn("raport SIMBOL", t)
        self.assertNotIn("terminal", t)
        self.assertIn("raportul pe fiecare emisiune arată fiecare cifră cu calculul ei", t)

    def test_bid_si_ask_explicati_in_legenda(self):
        self.assertTrue(any("bid = cel mai bun preț de cumpărare, ask = cel mai bun preț de vânzare" in x
                            for x in raport.LEGENDA))

    def test_fara_lipitura(self):
        from types import SimpleNamespace
        p = SimpleNamespace(copiat=None, sursa="lipit", zi_vanzare=ZI)
        t = pagina.titlu_portofoliu(p, D("1"))
        self.assertIn("pozițiile, fără lipitură;", t)
        self.assertNotIn("—", t)

    def test_api_cu_contul_la_prima_aparitie(self):
        h = pagina.explica_termeni("<button>Actualizează API</button><p>din API-ul brokerului; din API, lista; API</p>")
        self.assertIn("<button>Actualizează API</button>", h)
        self.assertEqual(h.count("(contul brokerului)"), 1)
        self.assertIn("din API (contul brokerului), lista", h)


class PeScurtCumparare(unittest.TestCase):
    """Fraza în cuvinte obișnuite din „Dacă mai cumperi” (autorul, 17.11.2026: „nu înțeleg ce vrei să zici aici”)."""

    def test_diferentele_din_cifrele_de_pe_ecran_si_limitele_trecute(self):
        from types import SimpleNamespace as N
        from mymoneylab import pagina as pg
        n = N(s_acum=954.6, s_a=1074.4, s_b=1051.7, parte_titlu=0.263, grup=(("SNN", "TGN"), 0.465),
              nota="concentrează")
        t = re.sub(r"<[^>]+>", "", pg.pe_scurt_cumparare("TGN", 2927.0, n))
        for x in ("de la 955 lei la 1.074 lei (+119 lei)", "la 1.052 lei (+97 lei)", "26,3% din acțiunile tale",
                  "(SNN, TGN) ar ajunge 46,5%", "De aici nota: concentrează."):
            self.assertIn(x, t)
        n2 = N(s_acum=100.0, s_a=90.0, s_b=110.0, parte_titlu=0.1, grup=None, nota="adaugă varietate")
        t2 = re.sub(r"<[^>]+>", "", pg.pe_scurt_cumparare("X", 50.0, n2))
        self.assertIn("(−10 lei)", t2)
        self.assertNotIn("În plus", t2)


class DividendeleCuZecimaleleBvb(unittest.TestCase):
    """Suma pe acțiune, cu zecimalele bvb.ro (verificarea cifrelor firmei, 22.11.2026: OIL 0,006839 apărea „0,0068”)."""

    def test_sase_zecimale_fara_zerourile_de_prisos(self):
        from types import SimpleNamespace as N
        from mymoneylab import fisa_actiune as fa, pagina as pg
        dd = (fa.Dividend(date(2026, 5, 28), 2025, D("0.006839"), D("0.16"), D("0.1225"), D("0.006839") / D("0.1225")),
              fa.Dividend(date(2026, 7, 9), 2025, D("0.480000"), D("0.16"), D("107.8"), D("0.48") / D("107.8")))
        t = re.sub(r"<[^>]+>", " ", pg.html_dividende(N(dividende=dd, pozitie=None)))
        for x in ("0,006839", "5,58%", "0,48 ", "107,80", "0,1225"):
            self.assertIn(x, t)
        self.assertNotIn("0,4800", t)


class CifreleFirmeiPeGrup(unittest.TestCase):
    """PE nu depune formularul MF: anii ei sunt ai grupului, din raportul anual (verificarea din 22.11.2026: tabelul
    scria „compania singură, din formularele MF”, cu legătura goală)."""

    def test_eticheta_si_legatura_raportului(self):
        from types import SimpleNamespace as N
        from mymoneylab import fisa_actiune as fa, pagina as pg
        s = fa.surse_pdf()
        self.assertTrue(s[("PE", 2025)][0].endswith(".pdf"))
        self.assertIn("grupul", s[("PE", 2025)][1])
        self.assertEqual(s[("TGN", 2025)][1], "")
        a = fa.An(2025, D("499653000"), D("2809273500"), None, None, None, date(2026, 4, 30), "x.pdf", s[("PE", 2025)][1])
        t = re.sub(r"<[^>]+>", " ", pg.html_cifre(N(ani=(a,), per_ani=())))
        for x in ("raportul anual", "(grupul)", "P/E-ul grupului", "5,0985", "nu depune formularul"):
            self.assertIn(x, t)
        self.assertNotIn("Cifrele companiei singure", t)
        b = fa.An(2025, D("1"), D("2"), D("1"), D("1"), D("1"), date(2026, 4, 30), "y.pdf")
        t2 = re.sub(r"<[^>]+>", " ", pg.html_cifre(N(ani=(b,), per_ani=())))
        self.assertIn("Cifrele companiei singure", t2)
        self.assertIn("formularul", t2)

    def test_anii_de_la_vechi_la_nou_in_ambele_tabele(self):
        # propunerea 8 (autorul, 22.11.2026, pe TEL): tabelul pe ani și dividendele erau în ordini opuse; acum amândouă
        # de la cel mai vechi la cel mai nou, cel mai nou la capăt și evidențiat
        from types import SimpleNamespace as N
        from mymoneylab import fisa_actiune as fa, pagina as pg
        ani = tuple(fa.An(a, D("1"), D("2"), D("1"), D("1"), D("1"), date(a + 1, 4, 30), "y.pdf") for a in (2023, 2024, 2025))
        h = pg.html_cifre(N(ani=ani, per_ani=()))
        self.assertLess(h.index(">2023<"), h.index(">2024<"))
        self.assertLess(h.index(">2024<"), h.index(">2025<"))
        self.assertEqual(h.count('class="ultimul"'), 1)
        self.assertIn('<tr class="ultimul"><td class="st">2025<', h)
        dd = tuple(fa.Dividend(date(a, 6, 1), a - 1, D("1"), None, None, None) for a in (2024, 2025, 2026))
        h = pg.html_dividende(N(dividende=dd, pozitie=None))
        self.assertLess(h.index("01.06.2024"), h.index("01.06.2025"))
        self.assertLess(h.index("01.06.2025"), h.index("01.06.2026"))
        self.assertEqual(h.count('class="ultimul"'), 1)
        self.assertIn('<tr class="ultimul"><td class="st">01.06.2026<', h)

    def test_datoriile_din_formularul_anului_urmator(self):
        # golurile de datorii (TEL 2016, COTE 2018, OIL 2016, PTR 2017), completate din formularul anului următor:
        # pagina spune de unde vin (hotărârea autorului, 22.11.2026)
        from types import SimpleNamespace as N
        from mymoneylab import fisa_actiune as fa, pagina as pg
        a = fa.An(2016, D("272361543"), D("3107714413"), D("1400000000"), D("170200000"), D("0.51"),
                  date(2017, 5, 1), "TEL_A_2016.pdf", "", "https://bvb.ro/Bilanturi/TEL/TEL_A_2017.pdf")
        h = pg.html_cifre(N(ani=(a,), per_ani=()))
        self.assertIn('href="https://bvb.ro/Bilanturi/TEL/TEL_A_2017.pdf"', h)
        t = re.sub(r"<[^>]+>", " ", h)
        self.assertIn("1.570,2", t)
        self.assertIn("formularul pe 2017 , coloana „începutul anului”", t)
        b = fa.An(2017, D("1"), D("2"), D("1"), D("1"), D("1"), date(2018, 5, 1), "y.pdf")
        self.assertNotIn("începutul anului", pg.html_cifre(N(ani=(b,), per_ani=())))


class LiniileTabelelor(unittest.TestCase):
    """Liniile din tabel, peste tot ca pe BET-NG (autorul, 25.11.2026); proba în browser, `docs/Stilul-intunecat.md`."""
    def test_regula_generala_e_cea_de_pe_bet_ng(self):
        linia = "1.5px solid rgba(90, 184, 204, .4)"
        self.assertIn(f"body.neon table.scor-macro td {{ border: {linia}; }}", pagina.CSS)   # tabelul BET-NG
        self.assertIn("body.neon td { border-width: 1.5px; border-color: rgba(90, 184, 204, .4); }", pagina.CSS)
        self.assertIn(f"body.neon .gt-putere td {{ border: {linia}; }}", pagina.CSS)
        self.assertNotIn("border-color: var(--margine); }\nbody.neon tbody", pagina.CSS)   # linia veche, ștearsă


class PeGrupPierdere(unittest.TestCase):
    """Planul F pe BET, pasul 0 (autorul, 4.12.2026, „da”): firma pe pierdere intră la F1 pe ultimul loc, cu P/E-ul
    negativ al scorului fundamental, nu iese „fără cifră”; linia rămâne cu „—”."""

    def test_pe_negativ_din_scorul_fundamental(self):
        from mymoneylab import pagina as pg
        self.assertEqual(pg.pe_grup({"pe": D("9.19"), "fund": {"pe": 9.19}}), D("9.19"))
        self.assertEqual(pg.pe_grup({"fund": {"pe": -20.32}}), -20.32)       # DIGI, 4.12.2026
        self.assertIsNone(pg.pe_grup({"fund": {"pe": 12.0}}))               # pozitiv numai în scor: nu se ia
        self.assertIsNone(pg.pe_grup({}))                                    # fără fișă: rămâne afară

    def test_pierderea_pe_ultimul_loc_la_f1(self):
        # de mână: A P/E 10, B 20, C pierdere (−20); P/BV 1 la toate. E/P: A 10, B 5, C −∞ → ranguri 1 · 0,5 · 0;
        # B/P egal: 0,5 la toate; F1 = A 0,75 · B 0,5 · C 0,25
        from mymoneylab import loc_grup as lg, pagina as pg
        cc = {s: {"pe": pg.pe_grup(c), "pbv": D("1")} for s, c in
              {"A": {"pe": D("10")}, "B": {"pe": D("20")}, "C": {"fund": {"pe": -20.0}}}.items()}
        r = lg.f1(cc)
        self.assertEqual({s: r[s].scor for s in "ABC"}, {"A": 0.75, "B": 0.5, "C": 0.25})
        self.assertEqual(r["C"].loc, 3)
        self.assertIn("pierdere", r["C"].cifra)


class FonduriNumaiPeBetFi(unittest.TestCase):
    """Autorul, 4.12.2026: „le scoatem de tot din BET și BET-XT, rămân doar în BET-FI”."""

    def test_fondurile_ies_din_bet_si_bet_xt(self):
        from mymoneylab import pagina as pg
        ss, nota = pg.fara_fonduri("BET", ["TLV", "FP", "SNP"])
        self.assertEqual(ss, ["TLV", "SNP"])
        self.assertIn("fără fondul FP", nota)
        self.assertIn("clasamentul lui", nota)
        ss, nota = pg.fara_fonduri("BET-XT", ["TLV", "FP", "LION", "SNP"])
        self.assertEqual(ss, ["TLV", "SNP"])
        self.assertIn("fondurile FP, LION", nota)
        self.assertEqual(pg.fara_fonduri("BET-FI", ["FP", "LION"]), (["FP", "LION"], ""))
        self.assertEqual(pg.fara_fonduri("BET-NG", ["SNP"]), (["SNP"], ""))

    def test_pagina_bet_fara_fp_si_fara_coloanele_vuan(self):
        from mymoneylab import pagina as pg
        comp = {"citit": "x", "indici": {"BET": ["TLV", "FP"]}}
        h = pg.html_indice("BET", comp, linii={"TLV": (False, None), "FP": (False, None)})
        self.assertIn("1 firme", h)
        self.assertIn("fără fondul FP", h)
        self.assertNotIn("?simbol=FP", h)

    def test_nota_bancilor(self):
        from mymoneylab import pagina as pg
        self.assertIn("TLV, BRD", pg.nota_banci(["TLV", "SNP", "BRD"]))
        self.assertEqual(pg.nota_banci(["SNP", "TGN"]), "")


class T4Fara250DeSedinte(unittest.TestCase):
    def test_eai_are_t4(self):
        # planul F pe BET, pasul 1 (4.12.2026): EAI, cu prețuri din 3.03.2026 (192 de ședințe), ieșea fără T4, fiindcă
        # T4 se socotea numai peste cele 250 de ședințe ale lui T2; T4 cere numai 6 luni
        from mymoneylab import pagina as pg
        c = pg.cifre_firmei("EAI")
        self.assertIsNotNone(c.get("t4"))
        self.assertEqual(c.get("t4_vecini"), ("SMTL", "ELMA"))


class ClasamentBetXt(unittest.TestCase):
    """Planul clasamentului pe BET-XT (autorul, 5.12.2026, „da”, varianta a): clasamentul numai pe firmele din grupul
    BET-XT al jurnalului; celelalte, la sfârșit, fără loc, cu motivul și nota; pe ceilalți indici, nimic în afară."""

    def test_bet_xt_are_clasament(self):
        from mymoneylab import pagina as pg
        self.assertEqual(pg.GRUP_LOC, ("BET-XT", "BET", "BET-NG", "BET-FI"))
        self.assertEqual(pg.in_afara_jurnalului("BET", ["TLV"]), {})

    def test_firma_din_afara_jurnalului_fara_loc(self):
        # de mână: A P/E 10, B 20, C 5 (cea mai ieftină, dar în afara jurnalului); P/BV 1 la toate. Fără C, F1: A
        # E/P 0,1 > B 0,05 → A locul 1 din 2, B 2 din 2; C la sfârșit, „fără loc · nu e în jurnal”
        from mymoneylab import pagina as pg
        c = lambda pe: {"pe": D(pe), "pbv": D(1), "scor_f": None, "max_f": None, "t4": None, "t4_sector": None,
                        "t4_vecini": None, "mediana_pbv": None}
        h = pg.html_loc_grup(["A", "B", "C"], {"A": c(10), "B": c(20), "C": c(5)}, linii={}, nume={}, tale={},
                             afara={"C": "la bursă din 3.03.2026: sub 2 ani de prețuri"})
        corp = h[:h.index("<h3>Cum se citește")]
        self.assertLess(corp.index("?simbol=A"), corp.index("?simbol=B"))
        self.assertLess(corp.index("?simbol=B"), corp.index("?simbol=C"))
        self.assertIn("<b>1 din 2</b>", corp)
        self.assertNotIn("din 3</b>", corp)
        self.assertIn("<b>fără loc</b> · nu e în jurnal", corp)
        self.assertIn("În afara jurnalului (1)", corp)
        self.assertIn("<b>C</b>: la bursă din 3.03.2026", corp)
        self.assertNotIn("În afara jurnalului", pg.html_loc_grup(["A", "B"], {"A": c(10), "B": c(20)}, linii={},
                                                                 nume={}, tale={}))


class PornireaCuActualizare(unittest.TestCase):
    """Autorul, 8.12.2026: „când deschid aplicația îmi arată rezultatul vechi… ar trebui să facă o actualizare la
    pornire”, apoi „cifre care se schimbă până se termină actualizarea și arată cifra corectă”."""
    R = {"pl": D("-1092.14"), "suma": "−1.092,14 lei", "procent": "−3,12%"}

    def test_cat_se_citeste_cifra_veche_stinsa_si_amestecata(self):
        from mymoneylab import pagina_start
        h = pagina_start.document(self.R, citeste=True)
        self.assertIn('<a class="rezultat vechi minus"', h)
        self.assertIn('<span class="act">se actualizează…</span></a>', h)
        self.assertIn("fetch('/rezultat-start'", h)
        self.assertIn(r"t.replace(/\d/g", h)                      # numai cifrele se amestecă
        self.assertIn("rez.innerHTML = nou.innerHTML", h)          # același element: scena îl ține în `REZ`
        fara = pagina_start.document(self.R)
        self.assertNotIn("/rezultat-start", fara)
        self.assertNotIn("rezultat vechi", fara)
        self.assertIn("se actualizează", pagina_start.document(None, citeste=True))   # fără cifră veche

    def test_prima_deschidere_dupa_pornire_citeste_contul_oricum(self):
        # autorul, 8.12.2026: „în continuare nu se actualizează suma pe pagina de start”
        from unittest import mock
        with mock.patch.dict(pagina._api, {"prima_deschidere": True}), \
                mock.patch.object(pagina, "rezultat_start", return_value=self.R), \
                mock.patch.object(pagina, "porneste_api") as porneste:
            pagina.raspuns_prima("")
            porneste.assert_called_once_with(fortat=True)
            pagina.raspuns_prima("")                    # a doua: numai regula de vechime, din `rezultat_start`
            porneste.assert_called_once_with(fortat=True)

    def test_pregatirea_de_dupa_citire_nu_tine_pagina_pe_loc(self):
        # autorul, 8.12.2026: „am numărat vreo 15 secunde”: citirea, 0,4 s; pregătirea paginilor, ~12–24 s
        import threading
        from unittest import mock
        gata = threading.Event()
        fir = threading.Thread(target=gata.wait, daemon=True)
        fir.start()
        try:
            with mock.patch.dict(pagina._api, {"fir": fir, "citeste": True}):
                self.assertTrue(pagina.api_ruleaza())
                pagina._api["citeste"] = False                 # citirea s-a terminat; firul mai pregătește
                self.assertFalse(pagina.api_ruleaza())
        finally:
            gata.set()

    def test_starea_nu_porneste_citiri_noi(self):
        from unittest import mock
        with mock.patch.object(pagina, "api_ruleaza", return_value=True):
            self.assertEqual(pagina.stare_rezultat_start(), {"citeste": True})
        with mock.patch.object(pagina, "api_ruleaza", return_value=False), \
                mock.patch.object(pagina, "rezultat_start", return_value=self.R) as r, \
                mock.patch.object(pagina, "porneste_api") as porneste:
            s = pagina.stare_rezultat_start()
            r.assert_called_once_with(recitire=False)
            porneste.assert_not_called()
        self.assertFalse(s["citeste"])
        self.assertIn("−1.092,14 lei", s["html"])
        self.assertNotIn("vechi", s["html"])


class Ajutorul(unittest.TestCase):
    def test_help_nu_porneste_serverul(self):
        """`pagina --help` pornea serverul, iar pornirea închidea serverul autorului (13.12.2026); acum doar scrie."""
        from unittest import mock
        with mock.patch.object(pagina, "opreste_vechi", side_effect=AssertionError("a pornit")), \
                mock.patch("sys.stdout", new=__import__("io").StringIO()) as iesire:
            self.assertEqual(pagina.main(["--help"]), 0)
        self.assertIn("--sintetic", iesire.getvalue())
