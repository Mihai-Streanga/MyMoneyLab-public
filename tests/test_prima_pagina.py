"""Prima pagină (`prima_pagina.py` și HTML-ul ei din `pagina.py`): cererea autorului din 15.11.2026, macheta validată."""
import re
import unittest
from types import SimpleNamespace
from datetime import date, datetime
from decimal import ROUND_CEILING, Decimal as D

from mymoneylab import costuri, fisa_actiune, manual, pagina, portofoliu, prima_pagina as pp


class Curs:
    valoare = D("5.3426")


def rand(simbol="TGN", fel=pp.ACTIUNE, cant=40, total="3496.91", bid="87", bid_cant=100, valoare="3465.17", **k):
    return pp.Rand(simbol, k.pop("nume", "Transgaz"), fel, cant, D(total), D(bid) if bid else None, bid_cant,
                   "bid" if bid_cant else "ultimul preț, 13.11.2026", D(valoare) if valoare else None,
                   D("87.7966"), D(5), D("92.4644"), **k)


class Cautarea(unittest.TestCase):
    def test_cel_mai_mic_pret_pe_grila(self):
        pl = lambda s: s * 100 - D(1000)                         # zero la 10, exact
        self.assertEqual(pp.cel_mai_mic(pl, D(0), D(3)), D("10.0000"))
        self.assertEqual(pp.cel_mai_mic(pl, D("0.005"), D(50)), D("10.0001"))
        self.assertEqual(pp.cel_mai_mic(lambda s: D(1), D(0), None), pp.PAS)

    def test_break_even_actiune_ca_pe_fisa(self):
        # aceeași cifră ca fișa: (plătit + fixul) / (cantitatea × (1 − comisionul)), în sus la 0,0001
        profil = costuri.incarca_profiluri()["actiuni_bvb"]
        platit, q, zi = D("3496.91"), 40, date(2026, 11, 9)
        pl = lambda s: fisa_actiune.vanzarea(profil, q, platit, zi, Curs, s, date(2026, 11, 13), date(2026, 11, 13))[4]
        fisa = ((platit + profil.fix_eur * Curs.valoare) / (q * (1 - profil.rata(False)))).quantize(
            costuri.PAS_PRET, rounding=ROUND_CEILING)
        self.assertEqual(pp.cel_mai_mic(pl, D(0), D(80)), fisa)

    def test_tinta_e_neta_dupa_impozit(self):
        profil = costuri.incarca_profiluri()["actiuni_bvb"]
        platit, q, zi, azi = D("3496.91"), 40, date(2026, 11, 9), date(2026, 11, 13)
        pl = lambda s: fisa_actiune.vanzarea(profil, q, platit, zi, Curs, s, azi, azi)[4]
        s = pp.cel_mai_mic(pl, D("0.05") * platit, D(87))
        self.assertGreaterEqual(pl(s), D("0.05") * platit)
        self.assertLess(pl(s - pp.PAS), D("0.05") * platit)
        _, castig, cota, imp, net = fisa_actiune.vanzarea(profil, q, platit, zi, Curs, s, azi, azi)
        self.assertEqual(cota, D("0.06"))                        # sub un an: cota mare
        self.assertEqual(net, castig - imp)
        self.assertGreater(imp, 0)


class Tintele(unittest.TestCase):
    def test_randul_bate_caseta_de_sus_care_bate_pornirea(self):
        self.assertEqual(pp.tinta_rand("TGN", pp.ACTIUNE, {}, None), D(5))
        self.assertEqual(pp.tinta_rand("R3202A", pp.FIDELIS, {}, None), D("0.30"))
        self.assertEqual(pp.tinta_rand("R3202A", pp.FIDELIS, {}, D(2)), D(2))
        self.assertEqual(pp.tinta_rand("TGN", pp.ACTIUNE, {"TGN": D(7)}, D(2)), D(7))

    def test_interogarea(self):
        self.assertEqual(pagina.tinte_din({"tinta": "5,5", "t_TGN": "7", "api": "acum"}), (D("5.5"), {"TGN": D(7)}))
        self.assertEqual(pagina.tinte_din({}), (None, {}))
        with self.assertRaises(ValueError):
            pagina.tinte_din({"tinta": "cinci"})


class Tabelul(unittest.TestCase):
    def test_capul_cu_majuscule_si_legat_de_manual(self):
        h = pagina.tabel_pp([rand()])
        cap = re.findall(r'<th[^>]*><a href="/manual\?c=(\w+)" title="[^"]+">([^<]+)</a></th>', h)
        self.assertEqual([t for _, t in cap], [pagina._e(t) for t, _ in pagina.COLOANE_PP])
        for cheie, titlu in cap:
            self.assertEqual(titlu, titlu.upper())
            self.assertEqual(manual.TERMENI[cheie].tabel, "acasa")

    def test_fara_randuri_de_categorii_si_fara_nume_in_tabel(self):
        h = pagina.tabel_pp([rand(), rand("R3202A", pp.FIDELIS, 12, "1238.42", "98.0975", 50, "1241.00", nume="")])
        self.assertNotIn("grupa", h)
        self.assertNotIn("poziții", h)
        self.assertNotIn(">Transgaz<", h)
        self.assertIn('title="Transgaz">TGN</a>', h)
        self.assertIn('<tr class="total"><td class="st">TOTAL</td>', h)

    def test_bid_marcat(self):
        self.assertIn("87,0000*</td>", pagina.tabel_pp([rand(bid_cant=None)]))       # fără bid: ultimul preț
        self.assertIn("87,0000‹</td>", pagina.tabel_pp([rand(bid_cant=10)]))         # bid-ul cere mai puțin
        self.assertIn('title="cantitatea la bid: 100">87,0000</td>', pagina.tabel_pp([rand()]))

    def test_pl_colorat_si_tinta_pe_rand(self):
        h = pagina.tabel_pp([rand()])
        self.assertIn('<td class="minus">−31,74</td>', h)
        self.assertIn('<td class="minus">−0,91</td>', h)
        self.assertIn('<input form="tinte" name="t_TGN" value="5,00"', h)
        self.assertIn("<td>92,4644</td></tr>", h)

    def test_pe_anticipat_langa_pe(self):
        # propunerea validată (15.11.2026): „P/E FWD” lângă P/E, anul bugetului la mouse, „—” fără buget
        titluri = [t for t, _ in pagina.COLOANE_PP]
        self.assertEqual(titluri.index("P/E FWD"), titluri.index("P/E") + 1)
        h = pagina.tabel_pp([rand(pe=D("22.62"), pe_fwd=D("43.2797"), an_fwd=2026)])
        self.assertIn('<td>22,62</td><td title="pe bugetul 2026 al companiei; exercițiu, netestat">43,28</td>', h)
        self.assertIn('<td title="fără buget aprobat pe anul în curs">—</td>', pagina.tabel_pp([rand()]))
        self.assertIn('<td colspan="7"></td>', h)               # totalul: până la CÂȘTIG ȚINTĂ (cu ZILE; AZI și BREAK-EVEN, lângă LAST BID)

    def test_castigul_la_tinta_in_lei(self):
        # cererea autorului (17.11.2026): după ținta, suma netă câștigată cu ea; jos, suma rândurilor
        titluri = [t for t, _ in pagina.COLOANE_PP]
        self.assertEqual(titluri.index("CÂȘTIG ȚINTĂ"), titluri.index("ȚINTĂ (%)") + 1)
        self.assertEqual(titluri.index("PREȚ VÂNZARE"), titluri.index("CÂȘTIG ȚINTĂ") + 1)
        h = pagina.tabel_pp([rand(castig_tinta=D("174.87")), rand(simbol="SNN", castig_tinta=D("10.05"))])
        self.assertIn('<td class="plus">+174,87</td><td>92,4644</td></tr>', h)
        self.assertIn('rândurile">+184,92</td><td></td></tr>', h)
        self.assertIn("—</td><td>92,4644</td></tr>", pagina.tabel_pp([rand()]))      # fără câștig: liniuță
        self.assertEqual(pagina.celule_pp(rand(castig_tinta=D("174.87")))[titluri.index("CÂȘTIG ȚINTĂ")], "+174,87")
        self.assertIn("pp_castig_tinta", manual.TERMENI)

    def test_semnalul_tintei_atinse(self):
        # cererea autorului (17.11.2026): ținta atinsă și bid pentru toată deținerea
        self.assertEqual(rand().tinta_atinsa, "")                                   # bid 87 < 92,4644
        self.assertEqual(rand(bid="93").tinta_atinsa, pp.ATINSA)                    # 100 la bid ≥ 40 ale tale
        self.assertEqual(rand(bid="93", bid_cant=10).tinta_atinsa, pp.ATINSA_PARTIAL)
        self.assertEqual(rand(bid="93", bid_cant=None).tinta_atinsa, "")            # ultimul preț: nimeni nu cumpără
        self.assertEqual(rand(bid="92.4644").tinta_atinsa, pp.ATINSA)               # egal ajunge
        h = pagina.tabel_pp([rand(bid="93")])
        self.assertIn('<tr class="atinsa">', h)
        self.assertIn("92,4644 ✓</td>", h)
        self.assertIn("92,4644 ✓‹</td>", pagina.tabel_pp([rand(bid="93", bid_cant=10)]))
        self.assertEqual(pagina.semnal_pp([rand()]), "")
        s = pagina.semnal_pp([rand(bid="93", castig_tinta=D("174.87")), rand(simbol="SNN")])
        self.assertIn("<b>TGN</b>: LAST BID 93,0000 ≥ PREȚ VÂNZARE 92,4644, pentru toate cele 40", s)
        self.assertNotIn("SNN", s)

    def test_pe_anticipat_pe_capitalizarea_bvb(self):
        from types import SimpleNamespace as N
        from mymoneylab import bugete
        x = bugete.Buget("TGN", 2026, None, D(378681000), "nota", date(2026, 5, 26))
        rez = pp.anticipat(N(capitalizare=D(16389190848)), x)
        self.assertEqual((round(rez["pe_fwd"], 2), rez["an_fwd"]), (D("43.28"), 2026))
        # cheile intră în rândul primei pagini: una în plus a căzut prima pagină cu TypeError (16.11.2026)
        from dataclasses import fields
        self.assertLessEqual(set(rez), {c.name for c in fields(pp.Rand)})
        self.assertEqual(pp.anticipat(None, x), {})
        self.assertEqual(pp.anticipat(N(capitalizare=D(1)), None), {})

    def test_cererile_de_pe_pagina_construita(self):
        # autorul, 15.11.2026: „LAST BID”; ținta pe rând se aplică și la Enter, fără clic în afară
        self.assertIn(("LAST BID", "pp_bid"), pagina.COLOANE_PP)
        h = pagina.tabel_pp([rand()])
        self.assertIn('onkeydown="if (event.key === &quot;Enter&quot;)', h)
        self.assertIn("table.pp th { font-size: 11.5px; letter-spacing: .05em; text-align: center; vertical-align: middle;",
                      pagina.CSS)

    def test_fisierul_are_aceleasi_coloane_si_tinta_ca_text(self):
        # macheta validată: Excel și PDF lângă „Istoricul meu”; în fișier, ce se vede pe pagină
        r = rand(pe=D("25.6394"), pe_fwd=D("43.2797"), an_fwd=2026, pe_din=pp.DIN_RAPORT, zi_raport=date(2026, 6, 30))
        c = pagina.celule_pp(r)
        self.assertEqual(len(c), len(pagina.COLOANE_PP))
        self.assertEqual((c[0], c[5], c[7], c[8], c[13], c[14]), ("TGN", "87,0000", "—", "—", "25,64", "43,28"))   # o singură cifră
        self.assertIn('<td title="din raportul la 30.06.2026, partea acționarilor companiei-mamă">25,64</td>',
                      pagina.tabel_pp([r]))
        self.assertEqual(pagina.celule_pp(rand(bid_cant=None))[5], "87,0000*")
        tabel = pagina.fara_casute(pagina.tabel_pp([r]))
        self.assertNotIn("<input", tabel)
        self.assertIn("<td>5,00</td>", tabel)

    def test_manualul_are_fiecare_coloana_si_caseta(self):
        for _, cheie in pagina.COLOANE_PP + pagina.CASETE_PP:
            t = manual.TERMENI[cheie]
            if t.formula:
                self.assertTrue(manual.formula(t))
            cod, h = pagina.raspuns_manual(f"c={cheie}")
            self.assertEqual(cod, 200)
            self.assertIn("prima pagină", h)


class PeDateleSintetice(unittest.TestCase):
    """Un titlu Fidelis pe datele de piață din depozit, cu un portofoliu inventat (nu al autorului)."""

    def setUp(self):
        self.d = {"holdings": [{"symbol": "R3112A", "quantity": 10, "avgPrice": 106.6966, "type": "ASSET",
                                "marketPrice": 100},
                               {"symbol": "RON", "quantity": 500, "avgPrice": 1, "type": "CASH"}],
                  "cumparari": {"R3112A": {"zi": "2026-11-04", "pret": "104.0000"}}, "copiat": "2026-11-13T12:00:00",
                  "sursa": "api", "depuneri": "1600", "bid": {"R3112A": {"pret": "99.5000", "cantitate": 5}}}
        self.p = portofoliu.calculeaza(self.d, acum=datetime(2026, 11, 13, 12, 0))

    def test_fidelis_la_bid(self):
        r, = pp.randuri(self.d, self.p, azi=date(2026, 11, 13))
        self.assertEqual((r.fel, r.bid, r.bid_cant, r.bid_partial), (pp.FIDELIS, D("99.5000"), 5, True))
        x = self.p.pozitii[0]
        from mymoneylab import calculator
        c = calculator.calculeaza(10, x.pret, D("99.5"), simbol="R3112A", zi=x.zi, zi_vanzare=self.p.zi_vanzare)
        rz = c.variante[0].rezultat                               # sumele la ban, cum sunt banii din cont
        ban = D("0.01")
        self.assertEqual(r.pl, (rz.vanzare.total + rz.cupoane).quantize(ban) - rz.cumparare.total.quantize(ban))
        self.assertLessEqual(abs(r.pl - rz.net), ban)
        self.assertEqual(r.tinta, D("0.30"))

    def test_break_even_si_tinta_pe_aceeasi_functie(self):
        """La Fidelis, break-even-ul și ținta sunt din preț (operaționale), fără dobânda strânsă și fără cupoane
        (deciziile închise (private), 2.11.2026): R3610A, vândut pe 18.11.2026 la ținta socotită cu dobânda, a lăsat 0,00 lei din
        preț. Același preț ca în calculator, la ținta dată."""
        r, = pp.randuri(self.d, self.p, {"R3112A": D(1)}, azi=date(2026, 11, 13))
        x = self.p.pozitii[0]
        from mymoneylab import calculator

        def calc(s=None, tinta=None):
            return calculator.calculeaza(10, x.pret, s, simbol="R3112A", zi=x.zi, zi_vanzare=self.p.zi_vanzare,
                                         tinta=tinta)

        def din_pret(s):
            return calc(s).variante[0].rezultat.din_pret
        ban = D("0.01")
        self.assertGreaterEqual(din_pret(r.break_even).quantize(ban), 0)
        self.assertLess(din_pret(r.break_even - pp.PAS).quantize(ban), 0)
        self.assertGreaterEqual(din_pret(r.pret_tinta).quantize(ban), r.total / 100)
        self.assertLess(din_pret(r.pret_tinta - pp.PAS).quantize(ban), r.total / 100)
        self.assertGreater(calc(r.pret_tinta).variante[0].rezultat.dobanda, 0)     # dobânda era, și n-a intrat
        v = calc(tinta=D(1)).variante[0]
        self.assertLessEqual(abs(r.break_even - v.break_even), pp.PAS)             # ca în calculator
        self.assertLessEqual(abs(r.pret_tinta - v.pret_tinta), pp.PAS)
        self.assertEqual(r.castig_tinta, r.det["din_pret"](r.pret_tinta))          # câștigul din preț, în lei
        self.assertGreaterEqual(r.castig_tinta, r.total / 100)
        self.assertEqual(pp.pas_cu_pas("pp_castig_tinta", r)[-2][:15], "CÂȘTIG ȚINTĂ = ")

    def test_rezumatul(self):
        rr = pp.randuri(self.d, self.p, azi=date(2026, 11, 13))
        z = pp.rezumat(self.p, rr)
        self.assertEqual(z.valoare, D(500) + rr[0].valoare)
        self.assertEqual(z.pl, z.valoare - D(1600))
        h = pagina.html_prima_pagina(self.p, rr, z)
        for et in ("CASH", "CASH BLOCAT", "INVESTIT", "VALOARE NETĂ", "DEPUNERI", "RETRAGERI", "P/L CONT"):
            self.assertIn(f'<span class="et">{et}</span>', h)
        self.assertIn('<form class="tinta-sus" method="get" action="/pozitii">', h)   # pagina lui (24.11.2026)
        self.assertIn('<form id="tinte" method="get" action="/pozitii">', h)
        self.assertNotIn("bani liberi", h)

    def test_pas_cu_pas_pe_fiecare_coloana(self):
        # cererea autorului (15.11.2026): „văzut cifrele în formulă” — fiecare coloană își are calculul pe cifre
        r, = pp.randuri(self.d, self.p, azi=date(2026, 11, 13))
        for _, cheie in pagina.COLOANE_PP:
            self.assertTrue(pp.pas_cu_pas(cheie, r), cheie)
        total = "\n".join(pp.pas_cu_pas("pp_total", r))
        self.assertIn("comisionul brokerului 0,10%", total)
        self.assertIn("dobânda strânsă", total)
        valoare = pp.pas_cu_pas("pp_valoare", r)
        self.assertEqual(valoare[-1], f"VALOARE NETĂ = {pagina.raport._n(r.valoare, 2)} lei")
        # cererea autorului (15.11.2026): „nu văd cifrele, cum ai calculat” — P/L arată și cele două cifre ale scăderii
        pl = pp.pas_cu_pas("pp_pl", r)
        for rand in (*pp.pas_cu_pas("pp_total", r), *valoare):
            self.assertIn(rand, pl)
        self.assertTrue(pl[-1].startswith("P/L NET = "))
        self.assertIn("profit (câștig)", manual.TERMENI["pp_pl"].pe_scurt)
        self.assertIn("loss (pierdere)", manual.TERMENI["pp_pl"].pe_scurt)
        z = pp.rezumat(self.p, [r])
        for _, cheie in pagina.CASETE_PP:
            self.assertTrue(pp.pas_cu_pas_sus(cheie, self.p, [r], z), cheie)

    def test_indicatorii_au_explicatia_pe_larg(self):
        for cheie in ("pp_pe", "pp_pe_fwd", "pp_pbv", "pp_de", "pp_dy"):
            self.assertGreaterEqual(len(manual.TERMENI[cheie].pe_larg), 4)
            h = pagina.raspuns_manual(f"c={cheie}")[1]
            self.assertIn("Ce înseamnă, pe larg", h)
            self.assertNotIn("<h2>Pe scurt</h2>", h)

    def test_p_l_cont_desfacut_in_deschise_si_incheiate(self):
        # propunerea validată (16.11.2026): „P/L CONT”, cu pozițiile deschise și operațiile încheiate sub cifră
        rr = pp.randuri(self.d, self.p, azi=date(2026, 11, 13))
        z = pp.rezumat(self.p, rr)
        self.assertEqual(z.pl_deschise, sum(r.valoare for r in rr) - sum(r.total for r in rr))   # totalul tabelului
        self.assertEqual(z.pl_deschise + z.pl_incheiate, z.pl)
        self.assertEqual(z.pl_incheiate, z.numerar + z.investit - z.depuneri)
        h = pagina.casete_pp(self.p, z)
        nb = chr(160)
        self.assertIn(f"<span class=c>deschise{nb}{pagina.raport._n(z.pl_deschise, 2, True)} · încheiate{nb}"
                      f"{pagina.raport._n(z.pl_incheiate, 2, True)}</span>", h)
        # în PDF (autorul, 16.11.2026: rândul ieșea din casetă), cele două părți pe rânduri separate
        t = pagina.casete_pp(self.p, z, True)
        self.assertIn(f"<span class=c>deschise{nb}{pagina.raport._n(z.pl_deschise, 2, True)}</span>"
                      f"<span class=c>încheiate{nb}{pagina.raport._n(z.pl_incheiate, 2, True)}</span>", t)
        self.assertIn("table.pp td { padding: 3px 4px; overflow: visible; white-space: nowrap; }", pagina.export.TIPAR)
        # în PDF, toate cele 7 casete: tiparul ascunde butoanele, deci DEPUNERI și RETRAGERI nu sunt butoane acolo
        self.assertEqual(t.count('class="caseta"'), 7)
        self.assertNotIn("<button", t)
        self.assertEqual(h.count("<button"), 2)
        # la mouse, fiecare casetă cu explicația ei; DEPUNERI și RETRAGERI, fundal deschis (autorul, 18.11.2026)
        for _, k in pagina.CASETE_PP:
            self.assertIn(f'title="{pagina._e(manual.TERMENI[k].pe_scurt)}"', h)
        self.assertNotIn("Sus: CASH", h)
        self.assertIn("button.caseta.clic:hover { background: #f3f7fc;", pagina.CSS)
        culoare = ' style="color:#c62828"' if z.pl < 0 else ' style="color:#2e7d32"'
        # procentul, în paranteza sumei, pe același rând (autorul, 18.11.2026)
        self.assertIn(f'<b{culoare}>{pagina.raport._n(z.pl, 2, True)} lei <span class="pc">'
                      f'({pagina.raport._n(z.pl_pc, 2, True)}%)</span></b>', h)
        self.assertNotIn("% din depuneri</span>", h)   # rândul de sub sumă a ieșit; formula, la mouse, îl păstrează
        self.assertEqual(h.count("<span class=c>"), 7)   # câte un singur rând mic sub fiecare cifră
        sus = pp.pas_cu_pas_sus("pp_pl_total", self.p, rr, z)
        self.assertTrue(sus[-1].startswith("P/L CONT = ") and sus[-1].endswith(f"{pagina.raport._n(z.pl, 2, True)} lei"))
        self.assertEqual(manual.TERMENI["pp_pl_total"].titlu, "P/L CONT")

    def test_fara_bid_ultimul_pret(self):
        d = {**self.d, "bid": {}}
        r, = pp.randuri(d, self.p, azi=date(2026, 11, 13))
        self.assertIsNone(r.bid_cant)
        self.assertTrue(r.bid_sursa.startswith(pp.FARA_BID))
        self.assertEqual(r.bid, self.p.pozitii[0].ultimul[1])


if __name__ == "__main__":
    unittest.main()


class MinMax52(unittest.TestCase):
    """MIN / MAX 52S (propunerea validată, 16.11.2026): minimele și maximele ședințelor, ajustate ca la bvb.ro."""

    @staticmethod
    def zi(z, lo, hi, inch, aj=None):
        from mymoneylab.istoric_actiuni import Zi
        return Zi(z, None, D(lo), D(hi), D(inch), 1, D(1), 1, D(aj or inch))

    def test_fereastra_de_364_de_zile_pe_minimele_si_maximele_zilei(self):
        zile = [self.zi(date(2025, 11, 14), "1", "500", "2"),          # cu 364 de zile înainte: în afară
                self.zi(date(2025, 11, 15), "60.9", "62", "61.4"),
                self.zi(date(2026, 7, 6), "98", "102", "99.8"),
                self.zi(date(2026, 11, 13), "86", "87.6", "87")]
        e = pp.extreme_52(zile)
        self.assertEqual((e.minim, e.zi_minim, e.maxim, e.zi_maxim), (D("60.9"), date(2025, 11, 15), D(102), date(2026, 7, 6)))
        self.assertEqual((e.sedinte, e.ajustate, e.de_la, e.pana), (3, 0, date(2025, 11, 15), date(2026, 11, 13)))
        self.assertEqual(pp.extreme_52(zile, azi=date(2026, 7, 6)).maxim, D(500))   # fereastra se mută cu ziua

    def test_preturile_vechi_ajustate_ca_la_bvb(self):
        # acțiuni gratuite 1:1: înainte, prețul și închiderea ajustată stau în raportul 2
        zile = [self.zi(date(2026, 3, 2), "90", "120", "100", "50"), self.zi(date(2026, 11, 13), "48", "55", "52")]
        e = pp.extreme_52(zile)
        self.assertEqual((e.minim, e.maxim, e.ajustate), (D("45.0000"), D("60.0000"), 1))
        self.assertEqual((e.brut_minim, e.factor_minim), (D(90), D("0.5")))
        r = rand(extreme=e)
        # autorul, 16.11.2026 („b”): MIN și MAX pe coloane separate, pe pagină și în PDF
        self.assertIn('<td title="minim pe 02.03.2026; preț ajustat">45,0000</td>'
                      '<td title="maxim pe 02.03.2026; preț ajustat">60,0000</td>', pagina.tabel_pp([r]))
        self.assertEqual(pagina.celule_pp(r)[7:9], ["45,0000", "60,0000"])
        linii = pp._extreme(r)
        self.assertIn("MIN = cel mai mic minim = 90,0000 lei pe 02.03.2026 × factorul de ajustare 0,500000 = 45,0000 lei", linii)
        self.assertTrue(linii[-1].startswith("LAST BID 87,0000 e cu 93,33% peste minim"))

    def test_dupa_last_bid_si_cu_termen_in_manual(self):
        titluri = [t for t, _ in pagina.COLOANE_PP]
        self.assertEqual(titluri.index("MIN 52S"), titluri.index("BREAK-EVEN") + 1)   # BREAK-EVEN între ele (25.11.2026)
        self.assertEqual(titluri.index("MAX 52S"), titluri.index("MIN 52S") + 1)
        self.assertIn("pp_min_max", manual.TERMENI)
        self.assertEqual(pp.pas_cu_pas("pp_min_max", rand(fel=pp.FIDELIS))[0][:31], "la titlurile de stat, „—”: preț")
        self.assertEqual(pagina._extreme_pp(rand()), "<td>—</td><td>—</td>")
        h = pagina.tabel_pp([rand()])
        rand_ = re.search(r"<tbody><tr>(.*?)</tr>", h).group(1)
        self.assertEqual(len(re.findall(r"<td", rand_)), len(pagina.COLOANE_PP))      # o celulă pe coloană
        total = re.search(r'<tr class="total">(.*?)</tr>', h).group(1)
        self.assertEqual(len(re.findall(r"<td", total)) + 6, len(pagina.COLOANE_PP))  # colspan="7" ține 7

    def test_tgn_ca_pe_bvb(self):
        # proba din 16.11.2026: pe istoricul până la 13.11.2026, bvb.ro arată 60,9000 / 102,0000
        from mymoneylab import istoric_actiuni
        e = pp.extreme_52(istoric_actiuni.citeste("TGN"), azi=date(2026, 11, 13))
        self.assertEqual((e.minim, e.maxim), (D("60.9000"), D("102.0000")))


class ColoaneleNoi(unittest.TestCase):
    """AZI (%), BREAK-EVEN colorat și ZILE DEȚINUTE (cererea autorului, 24.11.2026)."""

    def test_variatia_fata_de_sedinta_dinainte(self):
        inchideri = [(date(2026, 11, 20), D("80")), (date(2026, 11, 21), D("85")), (date(2026, 11, 24), D("99"))]
        v = pp.variatia_zilei(date(2026, 11, 24), D("86.70"), inchideri)
        self.assertEqual((v.zi_ref, v.ref), (date(2026, 11, 21), D("85")))       # nu închiderea zilei înseși
        self.assertEqual(v.pc, D("2.00"))
        self.assertIsNone(pp.variatia_zilei(date(2026, 11, 20), D("80"), inchideri))   # fără ședință dinainte
        self.assertIsNone(pp.variatia_zilei(None, None, inchideri))

    def test_azi_pe_pagina_gri_cand_nu_e_de_azi(self):
        v = pp.Variatie(date(2026, 11, 24), D("86.70"), date(2026, 11, 21), D("85"))
        h = pagina._azi_pp(rand(azi=v, zi_calcul=date(2026, 11, 24)))
        self.assertTrue(h.startswith('<td class="plus" data-f="+2,00" title="86,7000 pe 24.11.2026 față de închiderea '
                                     '85,0000'))
        self.assertIn(">+2,00</td>", h)
        h = pagina._azi_pp(rand(azi=v, zi_calcul=date(2026, 11, 25)))
        self.assertIn('class="plus vechi"', h)
        self.assertIn("nu e ședința de azi", h)
        self.assertIn('>+2,00<span class="zi-azi">24.11</span></td>', h)   # ziua ședinței, la vedere (datoria 35)
        self.assertEqual(pagina._azi_pp(rand()), '<td title="fără ultimul preț sau fără o închidere dinainte">—</td>')

    def test_break_even_verde_sau_rosu(self):
        self.assertTrue(pagina._be_pp(rand(bid="87")).startswith('<td class="minus"'))       # 87 < 87,7966
        self.assertTrue(pagina._be_pp(rand(bid="87.7966")).startswith('<td class="plus"'))   # atins: verde
        self.assertEqual(pagina._be_pp(rand(bid=None)), "<td>87,7966</td>")

    def test_fidelis_sub_break_even_dar_pe_castig(self):
        # autorul, 7.12.2026: „de ce pe 2709 am profit, deși nu ating nici măcar break-even-ul?”: break-even-ul Fidelis
        # e numai din preț (deciziile închise (private), 2.11.2026), P/L NET are și dobânda; textul de la mouse le spune pe amândouă,
        # cu cifrele care se adună la P/L-ul din coloană (cifrele lui R2709A, 7.12.2026)
        rez = SimpleNamespace(dobanda=D("6.7068"), net=D("5.2743"))
        r = SimpleNamespace(fel=pp.FIDELIS, bid=D("100.0101"), pl=D("5.27"), break_even=D("100.1577"),
                            peste_break_even=False,
                            det={"calcul": lambda pret: SimpleNamespace(variante=[SimpleNamespace(rezultat=rez)])})
        h = pagina._be_pp(r)
        self.assertIn("din preț, vânzarea acum e pe pierdere (−1,44 lei, după comisioane)", h)
        self.assertIn("dobânda strânsă cât ai ținut titlul aduce +6,71 lei, deci P/L NET = +5,27 lei (câștig)", h)
        self.assertNotIn("(câștig)", pagina._sub_be_fidelis(SimpleNamespace(**{**vars(r), "pl": D("-4.56")})))

    def test_zilele_si_anul_impozitului(self):
        azi = date(2026, 11, 24)
        r = rand(cumparari=((date(2025, 11, 24), 10),), zi_calcul=azi)
        self.assertEqual((r.zile, r.peste_an), (365, True))                      # 365 de zile: cota mică
        self.assertIn('<td class="plus" title="10 din 24.11.2025; toate loturile peste un an: impozit 3%">365</td>',
                      pagina._zile_pp(r))
        r = rand(cumparari=((date(2025, 11, 25), 10),), zi_calcul=azi)
        self.assertEqual((r.zile, r.peste_an), (364, False))
        r = rand(cumparari=((date(2026, 10, 20), 5), (date(2025, 1, 6), 30)), zi_calcul=azi)
        self.assertEqual((r.zile_loturi, r.peste_an), ((687, 35), None))
        self.assertIn(">687–35</td>", pagina._zile_pp(r))
        self.assertIn("o parte peste un an (3%), o parte sub (6%)", pagina._zile_pp(r))
        self.assertIn("fără impozit pe câștig", pagina._zile_pp(rand(fel=pp.FIDELIS, cumparari=((azi, 1),), zi_calcul=azi)))
        self.assertEqual(pp.pas_cu_pas("pp_zile", r)[0], "30 bucăți cumpărate pe 06.01.2025: 687 zile până pe "
                                                        "24.11.2026 — cel puțin un an, cota mică")

    def test_fidelis_pe_datele_sintetice(self):
        s = PeDateleSintetice()
        s.setUp()
        r, = pp.randuri(s.d, s.p, azi=date(2026, 11, 13))
        self.assertEqual((r.cumparari, r.zile), (((date(2026, 11, 4), 10),), 9))
        self.assertTrue(r.azi is None or r.azi.zi_ref < r.azi.zi)
        # datoria 35: PREȚ ACHIZIȚIE la Fidelis e netul, fără dobânda strânsă (ca LAST BID și BREAK-EVEN); cel cu
        # dobânda și comisionul rămâne TOTAL ACHIZIȚIE / cantitate, la mouse
        self.assertEqual(r.pret_afisat, r.det["x"].pret)
        self.assertLess(r.pret_afisat, r.pret_achizitie)
        h = pagina._pret_ach_pp(r)
        self.assertIn(f">{pagina._f(r.pret_net, 4)}</td>", h)
        self.assertIn(f"cu ele, {pagina._f(r.pret_achizitie, 4)} lei", h)
        self.assertEqual(pagina._pret_ach_pp(rand()), "<td>87,4228</td>")              # acțiunile: neschimbat

    def test_pretul_net_pe_transe(self):
        x = SimpleNamespace(loturi=((date(2026, 1, 5), D("99"), 10), (date(2026, 2, 5), D("101"), 30)), pret=None)
        self.assertEqual(pp._pret_net(x), D("100.5"))

    def test_termenii_in_manual(self):
        for k in ("pp_azi", "pp_zile"):
            self.assertIn(k, manual.TERMENI)
            self.assertIn(k, [c for _, c in pagina.COLOANE_PP])
        t = [x for x, _ in pagina.COLOANE_PP]
        self.assertEqual(t.index("LAST BID"), t.index("AZI (%)") + 1)   # autorul, 25.11.2026
        self.assertEqual(t.index("BREAK-EVEN"), t.index("LAST BID") + 1)
        self.assertEqual(t.index("ZILE DEȚINUTE"), t.index("P/L NET (%)") + 1)


class FiltrulPortofoliului(unittest.TestCase):
    """▾ pe simbol și ⇅ pe cifre, ca la BET-NG (autorul, 24.11.2026); numai pe pagină, nu în PDF și nici în Manual."""

    def test_capul_si_totalul(self):
        rr = [rand(), rand(simbol="R2709A", fel=pp.FIDELIS)]
        h = pagina.tabel_pp(rr, filtre=True)
        k = [c for _, c in pagina.COLOANE_PP]
        self.assertIn('<table class="pp filtrabil" data-unitate="poziții">', h)
        self.assertIn('<th class=st data-col="0">', h)
        self.assertIn(f'<th data-ordine="{k.index("pp_azi")}">', h)
        self.assertNotIn(f'data-ordine="{k.index("pp_bid")}"', h)          # prețurile nu se ordonează
        self.assertIn('<tfoot><tr class="total">', h)                     # totalul nu se filtrează, nu se mută
        self.assertIn('data-f="R2709A|Fidelis"', h)
        simplu = pagina.tabel_pp(rr)
        self.assertNotIn("data-col", simplu)
        self.assertNotIn("<tfoot>", simplu)
        self.assertIn("t.dataset.unitate||'firme'", pagina.FILTRU_JS)
