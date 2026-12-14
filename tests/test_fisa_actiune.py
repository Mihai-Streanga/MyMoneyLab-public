"""Fișa acțiunii (pasul 3 al planului v2) și paginile v2: „Acasă”, „Acțiuni”, „ETF-uri”.

Pe date sintetice pentru poziție (nimic din `date/personal/`); prețurile, cursurile, formularele și dividendele, de pe
disc (`date/piata/`), ca restul testelor."""
import unittest
from datetime import date, datetime
from decimal import Decimal as D

from mymoneylab import pagina_start
from mymoneylab import costuri, curs_bnr, dividende_bvb, fisa_actiune as fa, impozit_actiuni, istoric_actiuni
from mymoneylab import pagina
from tests.test_pagina import _text

ZI = date(2026, 11, 9)


def zi(d: date, p: str) -> istoric_actiuni.Zi:
    return istoric_actiuni.Zi(d, D(p), D(p), D(p), D(p), 1, D(p), 1, D(p))


class ContLaBan(unittest.TestCase):
    """Datoria 25: acțiunile și ETF-urile contului, refăcute din grilă față de suma din API; numai numărători.
    M: suma = grila (potrivită); TVBETETF: un ban în plus (nepotrivită); XYZ: execuțiile nu dau cantitatea."""

    def test_numara_executiile_si_pozitiile(self):
        cursuri, profiluri = curs_bnr.incarca(), costuri.incarca_profiluri()

        def op(s, zi, q, pret, ban=0):
            o = costuri.cumparare(profiluri[fa.profil_cost(s)], q, D(pret),
                                  curs=cursuri.curs("EUR", date.fromisoformat(zi), curs_bnr.IN_ZIUA).valoare)
            return {"simbol": s, "sens": "cumparare", "ora": f"{zi}T11:00:00", "cantitate": q, "net": pret,
                    "pret": pret, "suma": str(o.total.quantize(fa.BAN) + D(ban) / 100), "comision": str(o.comision)}
        d = {"holdings": [{"symbol": "TVBETETF", "quantity": 3}, {"symbol": "M", "quantity": 400},
                          {"symbol": "XYZ", "quantity": 5}],
             "operatii": [op("M", "2026-10-01", 400, "1.4"), op("TVBETETF", "2026-10-01", 3, "29.5", ban=1)]}
        t = fa.cont_la_ban(d, ["TVBETETF", "M", "XYZ"], {}, date(2026, 11, 4))
        self.assertTrue(t.endswith(": 1 din 2 execuții; 1 din 3 poziții; nerefăcute (execuțiile nu dau cantitatea): 1"),
                        t)
        self.assertNotRegex(t, r"\d+[.,]\d")              # nicio sumă și niciun preț, numai numărători


class Pozitia(unittest.TestCase):
    """Break-even-ul, costul refăcut și vânzarea, pe o cumpărare sintetică refăcută cu grila."""

    @classmethod
    def setUpClass(cls):
        cls.cursuri = curs_bnr.incarca()
        cls.profil = costuri.incarca_profiluri()[fa.PROFIL]
        c = cls.cursuri.curs("EUR", ZI, curs_bnr.IN_ZIUA).valoare
        cls.ordin = costuri.cumparare(cls.profil, 40, D("87"), curs=c)
        cls.ex = (fa.Executie(ZI, 40, D("87"), cls.ordin.total.quantize(fa.BAN), cls.ordin.comision),)

    def poz(self, pret: str, azi: date = ZI):
        return fa.pozitie(40, self.ex, fa.Pret(azi, D(pret), "sintetic"), self.cursuri, azi, self.profil)

    def test_tinta_pe_pagina_companiei(self):
        # autorul, 16.11.2026: „calculatorul de procente pentru vânzare, cum e pe prima pagină”: aceeași căutare
        from types import SimpleNamespace
        from mymoneylab import pagina, prima_pagina as pp
        p = self.poz("87")
        f = SimpleNamespace(simbol="TGN", pozitie=p, profil=self.profil)
        pret, dorit = pp.tinta_actiune(f, D(5), ZI)
        self.assertEqual(dorit, D(5) / 100 * p.platit)
        pl = pp._pl_actiune(f, ZI)
        self.assertGreaterEqual(pl(pret), dorit)
        self.assertLess(pl(pret - D("0.0001")), dorit)                    # cel mai mic preț pe grila de 0,0001
        self.assertEqual(pp.tinta_actiune(f, D(0), ZI)[0], p.break_even)   # ținta 0: break-even-ul
        self.assertEqual(pp.tinta_actiune(SimpleNamespace(pozitie=None), D(5)), (None, None))
        h = pagina.html_tinta(f, D(7))
        self.assertIn('<input type="hidden" name="simbol" value="TGN">', h)
        self.assertIn('value="7,00"', h)
        t = pagina.html_tinta(f, D(5), tipar=True)
        self.assertIn("<b>5,00</b>", t)
        self.assertNotIn("<input", t)

    def test_costul_refacut_pe_cursul_zilei_se_potriveste(self):
        p = self.poz("87")
        in_ziua = next(x for x in p.refacute[0] if x.regula == curs_bnr.IN_ZIUA)
        self.assertEqual(in_ziua.diferenta(self.ex[0]), 0)
        self.assertEqual(len(p.refacute[0]), len(curs_bnr.REGULI))

    def test_break_even_e_cel_mai_mic_pret_fara_pierdere(self):
        # la break-even, vânzarea aduce cel puțin cât ai plătit; cu un pas de preț mai jos, mai puțin
        p = self.poz("87")
        cv = p.curs_vanzare.valoare
        la_be = costuri.vanzare(self.profil, 40, p.break_even, curs=cv).total
        sub = costuri.vanzare(self.profil, 40, p.break_even - costuri.PAS_PRET, curs=cv).total
        self.assertGreaterEqual(la_be, p.platit)
        self.assertLess(sub, p.platit)
        self.assertGreater(p.break_even, D("87"))

    def test_pierderea_nu_are_impozit(self):
        p = self.poz("80")
        self.assertLess(p.castig_fiscal, 0)
        self.assertEqual(p.impozit, 0)
        self.assertEqual(p.net, p.castig_fiscal)

    def test_cota_dupa_vechimea_lotului(self):
        mica, mare = impozit_actiuni.cote(ZI)
        sub_an = self.poz("100")
        self.assertEqual(sub_an.cota, mare)
        self.assertEqual(sub_an.impozit, (sub_an.castig_fiscal * mare).quantize(fa.BAN, rounding="ROUND_HALF_UP"))
        dupa = date.fromordinal(ZI.toordinal() + impozit_actiuni.ZILE_AN)
        self.assertEqual(self.poz("100", dupa).cota, impozit_actiuni.cote(dupa)[0])

    def test_executia_de_azi_fara_cursul_zilei(self):
        # cumpărată în ziua de după ultimul curs știut: cursul zilei lipsește, regula aceea se sare, rândul rămâne;
        # două zile după, nicio regulă n-are curs: eroarea cursului
        dupa = date.fromordinal(self.cursuri.acoperit[max(self.cursuri.acoperit)].toordinal() + 1)
        ex = (fa.Executie(dupa, 40, D("87"), self.ex[0].suma, self.ex[0].comision),)
        p = fa.pozitie(40, ex, fa.Pret(dupa, D("87"), "sintetic"), self.cursuri, dupa, self.profil)
        self.assertEqual([x.regula for x in p.refacute[0]], [curs_bnr.ZIUA_PRECEDENTA])
        self.assertIsNotNone(p.break_even)
        tarziu = date.fromordinal(dupa.toordinal() + 1)
        ex = (fa.Executie(tarziu, 40, D("87"), self.ex[0].suma, self.ex[0].comision),)
        with self.assertRaisesRegex(ValueError, "se descarcă anul"):
            fa.pozitie(40, ex, None, self.cursuri, tarziu, self.profil)

    def test_fara_executii_fara_pozitie(self):
        self.assertIsNone(fa.pozitie(40, (), None, self.cursuri, ZI, self.profil))
        self.assertIsNone(fa.pozitie(0, self.ex, None, self.cursuri, ZI, self.profil))


class Bucatile(unittest.TestCase):
    def test_executiile_numai_cumpararile_simbolului(self):
        op = [{"simbol": "TGN", "sens": "cumparare", "ora": "2026-11-09T10:00:00", "cantitate": "40", "net": "87",
               "pret": "87", "suma": "1000.00", "comision": "5.00"},
              {"simbol": "TGN", "sens": "vanzare", "ora": "2026-11-10T10:00:00", "cantitate": "1", "net": "90",
               "pret": "90", "suma": "89", "comision": "1"},
              {"simbol": "SNN", "sens": "cumparare", "ora": "2026-11-08T10:00:00", "cantitate": "1", "net": None,
               "pret": "50", "suma": "51", "comision": "1"}]
        ex = fa.executii(op, "TGN")
        self.assertEqual([(e.zi, e.cantitate, e.suma) for e in ex], [(ZI, 40, D("1000.00"))])
        self.assertEqual(fa.executii(op, "SNN")[0].pret, D("50"))       # fără prețul net, prețul ordinului

    def test_ultimul_pret_din_api_numai_cand_e_mai_nou(self):
        zile = (zi(date(2026, 11, 12), "86"), zi(date(2026, 11, 13), "87"))
        nou = fa.ultimul_pret(zile, {"pret": "88", "ora": "2026-11-16T12:30:00"})
        self.assertEqual((nou.zi, nou.pret), (date(2026, 11, 16), D("88")))
        self.assertIn("API", nou.sursa)
        self.assertIn("12:30", nou.sursa)                         # citirea de dinainte de 18.11.2026, cu ora
        fara_ora = fa.ultimul_pret(zile, {"pret": "88", "zi": "2026-11-16"})     # din `Symbol`, fără oră
        self.assertEqual((fara_ora.zi, fara_ora.pret), (date(2026, 11, 16), D("88")))
        self.assertEqual(fara_ora.sursa, "API brokerului, 16.11.2026, ultima tranzacție a zilei")
        self.assertEqual(fa.ultimul_pret(zile, {"pret": "88", "zi": "2026-11-13"}).pret, D("87"))
        vechi = fa.ultimul_pret(zile, {"pret": "88", "ora": "2026-11-13T12:30:00"})
        self.assertEqual((vechi.zi, vechi.pret), (date(2026, 11, 13), D("87")))
        self.assertIsNone(fa.ultimul_pret((), None))

    def test_randamentul_dividendului_numai_pe_ziua_dinainte(self):
        zile = (zi(date(2026, 6, 1), "50"), zi(date(2026, 6, 29), "40"))
        plati = [dividende_bvb.Plata("X", date(2026, 6, 30), D("2"), 2025),
                 dividende_bvb.Plata("X", date(2026, 6, 20), D("1"), 2025)]     # ultima zi, cu 19 zile înainte
        d = fa.dividende(plati, zile)
        self.assertEqual([x.data_ex for x in d], [date(2026, 6, 20), date(2026, 6, 30)])
        self.assertIsNone(d[0].randament)
        self.assertEqual(d[1].randament, D("0.05"))
        self.assertIsNone(d[0].pe_azi)
        self.assertEqual(d[1].pe_azi, D("2"))

    def test_suma_pe_actiunea_de_azi_dupa_actiuni_gratuite(self):
        # TGN 2023: o acțiune veche, 16 noi; închiderea ajustată de dinainte = neajustata × 0,0625
        vechi = istoric_actiuni.Zi(date(2022, 6, 21), None, None, None, D("241.5"), 1, D("1"), 1, D("15.09375"))
        azi = zi(date(2026, 11, 20), "95")
        d = fa.dividende([dividende_bvb.Plata("TGN", date(2022, 6, 22), D("14.82"), 2021)], (vechi, azi))
        self.assertEqual(d[0].randament, D("14.82") / D("241.5"))      # randamentul, pe acțiunea de atunci
        self.assertEqual(d[0].pe_azi, D("0.92625"))                      # 14,82 × 0,0625


class AcelasiOrdin(unittest.TestCase):
    """Fixul o dată pe ordin: două execuții din aceeași zi, la același preț, care adunate dau un ordin din jurnal."""
    @classmethod
    def setUpClass(cls):
        # sintetic: 1.000 + 500 la 0,56; plătitul, cât spune grila, cu fixul numai pe prima bucată
        c = curs_bnr.incarca().curs("EUR", ZI, curs_bnr.IN_ZIUA).valoare
        pr = costuri.incarca_profiluri()[fa.PROFIL]
        o1, o2 = (costuri.cumparare(pr, q, D("0.56"), curs=c) for q in (1000, 500))
        cls.EX = (fa.Executie(ZI, 1000, D("0.56"), o1.total.quantize(fa.BAN), o1.comision, datetime(2026, 11, 9, 14, 39)),
                  fa.Executie(ZI, 500, D("0.56"), (o2.total - o2.fix).quantize(fa.BAN), o2.comision,
                              datetime(2026, 11, 9, 14, 51)))

    def ordin(self, cantitate=1500, pret="0.5600", simbol="FP", zi_="2026-11-09T10:00:00"):
        return {"1": {"Symbol": simbol, "OpType": "Buy", "Quantity": cantitate, "Price": pret, "Date": zi_}}

    def test_a_doua_executie_fara_fix(self):
        ex = fa.acelasi_ordin(self.EX, self.ordin(), "FP")
        self.assertEqual([e.continuare for e in ex], [False, True])
        cursuri, profil = curs_bnr.incarca(), costuri.incarca_profiluri()[fa.PROFIL]
        p = fa.pozitie(1500, ex, None, cursuri, ZI, profil)
        for e, rf in zip(p.executii, p.refacute):
            for x in rf:
                self.assertEqual(x.diferenta(e), 0, (e.cantitate, x.regula))
        self.assertEqual(p.refacute[1][0].ordin.fix, 0)

    def test_fara_ordinul_potrivit_fiecare_cu_fixul_ei(self):
        for o in (self.ordin(cantitate=1000), self.ordin(pret="0.5550"), self.ordin(simbol="TGN"),
                  self.ordin(zi_="2026-11-10T10:00:00"), {}):
            self.assertEqual([e.continuare for e in fa.acelasi_ordin(self.EX, o, "FP")], [False, False], o)


class Forecasturile(unittest.TestCase):
    def test_ultima_scriere_a_titlului(self):
        from mymoneylab import jurnal_forecast as jp
        P = lambda zi_, s, ev, p, r: jp.Forecast(zi_, zi_, s, ev, p, r, "1")
        jurnal = [P("2026-10-30", "TGN", "E6", "0.40", "reper_naiv"), P("2026-11-13", "TGN", "E6", "0.41", "reper_naiv"),
                  P("2026-11-13", "TGN", "E6", "0.45", jp.REGULA), P("2026-11-13", "SNN", "E6", "0.41", "reper_naiv")]
        det = [{"scris": "2026-11-13", "simbol": "TGN", "regula": jp.REGULA, "treime": 2}]
        zi_, pe_ev, d = fa.forecast("TGN", jurnal, det)
        self.assertEqual(zi_, date(2026, 11, 13))
        self.assertEqual(pe_ev, {"E6": {"reper_naiv": D("0.41"), jp.REGULA: D("0.45")}})
        self.assertEqual(d["treime"], 2)
        self.assertEqual(fa.forecast("M", jurnal, det), ())

    def test_fisa_in_text_arata_forecasturile(self):
        f = fa.construieste("TGN", {}, azi=date(2026, 11, 13))
        from dataclasses import replace
        g = replace(f, forecast=(date(2026, 11, 13), {"E6": {"reper_naiv": D("0.414")}},
                                  {"scor": 0.46, "treime": 1}))
        linia = fa.text(g)[-1]
        self.assertIn("forecasturi din jurnal (13.11.2026, exercițiu, netestat): E6 reper_naiv 41,4%", linia)
        self.assertIn("treimea de mijloc", linia)


class FisaPeDisc(unittest.TestCase):
    """TGN, alegerea autorului: fără portofoliu (testele nu-l citesc), fișa are prețul, cifrele și dividendele."""

    @classmethod
    def setUpClass(cls):
        cls.f = fa.construieste("tgn", {}, azi=date(2026, 11, 13))

    def test_fara_portofoliu_fara_pozitie(self):
        self.assertEqual(self.f.simbol, "TGN")
        self.assertIsNone(self.f.pozitie)
        self.assertIn("istoricul BVB", self.f.ultimul.sursa)

    def test_per_si_gradul_cu_data_lor(self):
        self.assertIsNotNone(self.f.per_azi.valoare)
        self.assertGreater(self.f.per_azi.valoare, 0)
        self.assertTrue(self.f.ani and all(a.publicat.year == a.an + 1 for a in self.f.ani))
        self.assertTrue(self.f.per_ani)

    def test_profilul_de_cost_dupa_simbol(self):
        self.assertEqual(self.f.profil.cheie, fa.PROFIL)
        self.assertEqual(fa.profil_cost("TVBETETF"), "tvbetetf")
        self.assertEqual(fa.profil_cost("NUEXISTA"), fa.PROFIL)

    def test_simbolul_fara_istoric_se_refuza(self):
        with self.assertRaises(ValueError):
            fa.construieste("NUEXISTA", {})


class PaginileV2(unittest.TestCase):
    def test_felul_pozitiei(self):
        lista = {}
        self.assertEqual(pagina.fel_pozitie("R3202A", lista), pagina.FIDELIS_)
        self.assertEqual(pagina.fel_pozitie("TVBETETF", lista), pagina.ETF_)
        self.assertEqual(pagina.fel_pozitie("TGN", lista), pagina.ACTIUNI_)

    def test_prima_pagina_e_marca_fara_acasa(self):
        # cererea autorului (15.11.2026): „MyMoneyLab” e prima pagină, fără „Acasă”; din 24.11.2026 portofoliul are
        # pagina lui, „Portofoliu”, întâi în bară; prima pagină e scena de start, fără bară („nu își mai are rostul”)
        cod, h = pagina.raspuns_acasa("")                               # portofoliul: neon, cu bara
        self.assertEqual(cod, 200)
        self.assertIn('<body class="neon">', h)
        self.assertIn('<a class="marca" href="/">MyMoneyLab</a>', h)
        bara = h[h.index("<header>"):h.index("</header>")]
        self.assertNotIn(">Acasă<", bara)
        self.assertIn('<a href="/pozitii" class="activ">Portofoliu</a><a href="/actiuni">', bara)
        for adresa in ("/actiuni", "/etf", "/fidelis", "/manual"):
            self.assertIn(f'href="{adresa}"', bara)
        h = pagina.raspuns_calculator("")[1]
        self.assertIn('href="/portofoliu">Pozițiile Fidelis</a>', h)    # „Portofoliu”, sub Fidelis

    def test_pagina_de_start(self):
        # autorul, 24.11.2026: sferele ca la Jasmine, numai cu numele („BVB”, „ETF”), fără bara de sus; apoi „renunțăm
        # la paranteze și facem sferele mai mari”, iar în centru „ceva interesant, ca un film SF”: holograma
        cod, h = pagina.raspuns_prima("")
        self.assertEqual(cod, 200)
        self.assertNotIn("<header>", h)
        # 25.11.2026: „renunțăm și la sfere, vom avea 8 proiecții ca cea din centru”; numele, în turcoazul hologramei
        self.assertEqual(h.count('<a class="proiectie"'), 8)
        self.assertNotIn("sfera", h)
        self.assertIn("function proiectie(n)", h)
        # apoi: „în loc de grafic e numele de ex. BVB”; raza îl rescrie în cealaltă culoare; eticheta, numai fără desen
        self.assertIn("nume: a.textContent.trim().toUpperCase()", h)
        self.assertIn("xc < scan ? CUL[1 - n.k] : CUL[n.k]", h)
        self.assertNotIn("serieMica", h)
        self.assertIn(".js a.proiectie b { clip-path: inset(50%)", h)
        # „lasă și data și ora sub MyMoneyLab — scrie-l mai mic”
        self.assertIn('<div class="hud-sus"><div class="marca">MyMoneyLab</div><span class="sub" id="data"></span></div>', h)
        self.assertIn("font-size: 15px; letter-spacing: .3em", h)
        self.assertIn('<a class="proiectie" href="/actiuni" data-x="0.13" data-y="0.4" style="left:13%;top:40%"><b>BVB</b></a>', h)
        self.assertIn('href="/etf"', h); self.assertIn("<b>ETF</b>", h)
        stanga, dreapta = pagina_start.PROIECTII[:4], pagina_start.PROIECTII[4:]
        self.assertEqual([x[1] for x in stanga], ["Portofoliu", "BVB", "ETF", "Fidelis"])
        # „nu mai facem zig-zag, le aliniem stânga și dreapta”
        self.assertEqual({x[2] for x in stanga}, {.13}); self.assertEqual({x[2] for x in dreapta}, {.87})
        self.assertEqual([x[3] for x in stanga], [x[3] for x in dreapta])                                  # în oglindă
        # cifrele din geamuri: „cam la jumătate”, „se lungească când ies, ca […] trase într-o gaură neagră”
        self.assertIn("(6 + st.b * 3).toFixed(1)", h)                    # apoi: „ai exagerat”, la mijloc
        self.assertIn("const fs = LITERA * R", h)    # „scrie-le citeț”; aceeași mărime la toate, după cel mai lung
        self.assertNotIn("strokeText", h)                                # fără contur, litere pline
        self.assertIn("cx.scale(1 + 9 * tras, 1 - .65 * ex)", h)
        self.assertNotIn("LINKS", h)                                                  # fără tuburile parantezelor
        self.assertIn("function holograma()", h)
        self.assertIn("cx.fillText(st.txt", h)                                       # cifrele zboară în geamuri, nu stele
        self.assertNotIn("<svg", h)                                                   # lumânările-personaje, scoase
        self.assertIn("font/woff2;base64,", h)                                        # fonturile, în pagină
        self.assertNotIn("http", h)                                                   # nicio cerere în afară

    def test_rezultatul_net_in_holograma(self):
        # autorul, 24.11.2026: „rezultatul meu net pe la mijlocul graficului, verde sau roșu după caz”
        r = {"pl": -12.5, "suma": "−12,50 lei", "procent": "−1,25%", "compunere": "deschise −20,00 · încheiate +7,50",
             "citit": "Contul brokerului citit la 24 noiembrie 2026, 18:13", "explicatie": "P/L CONT"}
        h = pagina_start.document(r)
        # apoi: „prea mare; fără explicație în cuvinte; un pic mai sus”: numai cifra; sursa, la mouse
        self.assertIn('<a class="rezultat minus" href="/pozitii" title="P/L CONT\ndeschise −20,00 · încheiate +7,50\n'
                      'Contul brokerului citit la 24 noiembrie 2026, 18:13"><b>−12,50 lei<span class="pc">−1,25%</span>'
                      '</b></a>', h)
        self.assertNotIn("Rezultatul net al contului", h)
        self.assertIn('class="rezultat plus"', pagina_start.document(dict(r, pl=3)))
        h = pagina_start.document(None)                                          # fără cont, fără cifră
        self.assertIn("contul necitit", h)                                     # B76: spune de ce, nu e gol
        self.assertNotIn("<b>", h.split('class="rezultat"', 1)[1].split("</a>", 1)[0])

    def test_legaturile_vechi_merg_la_fidelis(self):
        cod, h = pagina.raspuns_acasa("simbol=toate&zi=2026-11-02")
        self.assertEqual(cod, 200)
        self.assertIn("Toate emisiunile", h)

    def test_paginile_fidelis_au_bara_lor(self):
        h = pagina.raspuns_calculator("")[1]
        self.assertIn('<nav class="sub">', h)
        self.assertIn('href="/fidelis" class="activ"', h)

    def test_fisa_pe_pagina(self):
        cod, h = pagina.raspuns_actiuni("simbol=tgn&perioada=3")
        self.assertEqual(cod, 200)
        t = _text(h)
        for s in ("Prețul", "Poziția ta", "Cifrele firmei, la data lor", "Dividendele", "P/E-ul de azi",
                  "gradul de îndatorare", "Nu ții această acțiune"):
            self.assertIn(s, t)
        # un singur P/E de azi, în cap (regula autorului, 16.11.2026: „din ce e listat efectiv pe BVB”)
        self.assertNotIn("P/E pe 12 luni", t)
        self.assertIn('data-perioada="3A" class=ales', h)              # legătura veche „perioada=3”: 3 ani
        self.assertIn("<svg", h)

    def test_simbolul_necunoscut_404(self):
        self.assertEqual(pagina.raspuns_actiuni("simbol=NUEXISTA")[0], 404)
        self.assertEqual(pagina.raspuns_actiuni("")[0], 200)
        self.assertEqual(pagina.raspuns_etf("")[0], 200)


if __name__ == "__main__":
    unittest.main()
