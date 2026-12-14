"""Graficul paginii companiei (`grafic_tehnic.py`): cererea din adresă și înapoi, barele și fereastra (perioada,
apropierea, mutarea), bara în care cade o zi sau un moment, desenul pe TGN la 16.11.2026 (straturile, intrarea,
pragul de ieșire, comparația), 1 zi și 5 zile pe tranzacții de probă, și pagina cu adresa `/grafic`.

Nu acoperă: JavaScript-ul (crucea, rotița, trasul, captura, ecranul întreg): probat pe serverul autorului, cu
capturi (unealta de capturi a depozitului privat); cum arată desenul, judecat de ochi."""
import html
import json
import math
import re
import unittest
from datetime import date, datetime
from urllib.parse import parse_qs

from mymoneylab import grafic_tehnic as gt, pagina, tehnic, tranzactii_zilei as tz


def q(text: str) -> dict:
    return {k: v[-1] for k, v in parse_qs(text).items()}


class Cererea(unittest.TestCase):
    def test_implicit(self):
        c = gt.din_interogare({"simbol": "tgn"})
        self.assertEqual((c.simbol, c.perioada, c.interval_ales, c.felul, c.log), ("TGN", "1A", "Z", "lumanari", False))
        self.assertEqual((c.straturi, c.panouri, c.generate, c.cmp), (gt.IMPLICIT_S, gt.IMPLICIT_P, frozenset(), ()))

    def test_legaturile_vechi_si_intervalul_nepotrivit(self):
        self.assertEqual(gt.din_interogare({"simbol": "TGN", "perioada": "3"}).perioada, "3A")
        c = gt.din_interogare({"simbol": "TGN", "perioada": "5Z", "interval": "S"})   # săptămâni pe 5 zile: implicitul
        self.assertEqual(c.interval_ales, "15m")

    def test_refuzate(self):
        for d in ({"simbol": ""}, {"simbol": "TGN", "perioada": "7A"}, {"simbol": "TGN", "felul": "puncte"},
                  {"simbol": "TGN", "g": "elliott"}, {"simbol": "TGN", "cmp": "B<T"}):
            with self.subTest(d), self.assertRaises(ValueError):
                gt.din_interogare(d)

    def test_trecerea_pe_1_zi_si_5_zile_nu_strica_perioada(self):
        """Autorul, 20.11.2026: „graficul pe o zi și 5 nu se generează”. Butonul reîncărca pagina cu
        `location.search = "…&perioada=1Z#pretul"`; în `search`, „#” devine „%23”, iar perioada „1Z#pretul” e refuzată.
        Ancora merge acum în `href`."""
        self.assertIsNone(re.search(r"location\.search\s*=[^;]*#", gt.JS))
        self.assertIn('"&perioada=" + b.dataset.perioada + "#pretul"', gt.JS)
        with self.assertRaises(ValueError):                 # ce primea serverul înainte
            gt.din_interogare({"simbol": "TGN", "perioada": "1Z#pretul"})

    def test_comparatia_fara_dubluri_si_fara_titlul_insusi(self):
        self.assertEqual(gt.din_interogare({"simbol": "TGN", "cmp": "bet, sng,BET,TGN"}).cmp, ("BET", "SNG"))

    def test_dus_intors(self):
        c = gt.Cerere("TGN", "5A", "L", True, "bare", frozenset({"ma", "sar"}), frozenset({"macd"}),
                      frozenset({"fib", "trend"}), ("BET", "SNG"), 80, 12)
        self.assertEqual(gt.din_interogare(q(c.interogare())), c)
        self.assertEqual(gt.din_interogare({"simbol": "TGN", "bare": "3"}).bare, 10)   # cel puțin 10 bare


class Barele(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.z = tehnic.serie("TGN").pana(date(2026, 11, 16))

    def test_perioada_un_an(self):
        b = gt.bare(gt.Cerere("TGN"), self.z)
        self.assertEqual((b.s.zile[b.i0], b.s.zile[b.i1 - 1], b.i1), (date(2025, 11, 17), date(2026, 11, 16), len(self.z.zile)))

    def test_apropierea_si_mutarea(self):
        b = gt.bare(gt.Cerere("TGN", bare=60, sfarsit=20), self.z)
        self.assertEqual((b.i1, b.i1 - b.i0), (len(self.z.zile) - 20, 60))

    def test_saptamanile(self):
        b = gt.bare(gt.Cerere("TGN", "3A"), self.z)
        self.assertEqual(b.s.zile[-1], date(2026, 11, 16))       # săptămâna în curs se termină în ultima ședință
        self.assertTrue(all(d.weekday() <= 4 for d in b.s.zile))

    def test_bara_unei_zile(self):
        zile = [date(2026, 11, 6), date(2026, 11, 13)]           # săptămâni
        self.assertEqual((gt._bara(zile, date(2026, 11, 9)), gt._bara(zile, date(2026, 11, 6)), gt._bara(zile, date(2026, 11, 14))),
                         (1, 0, None))
        m = [datetime(2026, 11, 16, 10, 0), datetime(2026, 11, 16, 10, 15), datetime(2026, 11, 17, 10, 0)]
        self.assertEqual(gt._bara(m, datetime(2026, 11, 16, 10, 20)), 1)    # bara de la 10:15
        self.assertEqual(gt._bara(m, date(2026, 11, 17)), 2)                # o zi: prima bară a ei
        self.assertIsNone(gt._bara(m, datetime(2026, 11, 16, 9, 0)))        # înainte de prima bară a zilei

    def test_scara_logaritmica(self):
        y = gt._Scara(10, 1000, True, 0, 100)
        self.assertEqual([round(y(v), 9) for v in (1000, 100, 10)], [0, 50, 100])      # media geometrică, la mijloc
        self.assertEqual(gt._Scara(10, 30, False, 0, 100)(20), 50)


class Desenul(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.z = tehnic.serie("TGN").pana(date(2026, 11, 16))
        cls.ctx = gt.Context(executii=((datetime(2026, 11, 9, 16, 42), 40, 87.0, 3496.91),), pret_mediu=87.0,
                             break_even=87.7965, ordine=(("vânzare", 40, 92.5),),
                             ex_div=((date(2026, 7, 1), 2.13),), viitoare=((date(2026, 11, 23), "Rezultate T3"),))

    def deseneaza(self, c):
        return gt.deseneaza(c, self.ctx, gt.bare(c, self.z))

    def test_straturile_bifate_si_ascunse(self):
        h = self.deseneaza(gt.Cerere("TGN"))
        self.assertRegex(h, r'<g class="gt-strat s-ma">')
        self.assertRegex(h, r'<g class="gt-strat s-bollinger" style="display:none">')
        self.assertRegex(h, r'<div class="gt-panou p-macd" style="display:none">')
        self.assertIn('<div class="gt-gasit g-iesire" style="display:none">', h)
        d = json.loads(re.search(r'class="gt-date">(.*?)</script>', h).group(1))
        self.assertEqual(len(d), int(re.search(r'data-n="(\d+)"', h).group(1)))
        self.assertEqual((d[-1]["d"], d[-1]["c"]), ("16.11.2026", 86.6))

    def test_intrarea_ordinul_si_evenimentele(self):
        h = self.deseneaza(gt.Cerere("TGN"))
        self.assertIn("ai cumpărat 40 la 87,0000 lei, pe 9.11.2026 16:42; plătit cu comisioanele 3.496,91 lei", h)
        self.assertIn("ordin de vânzare: 40 × 92,5000", h)
        self.assertIn("data ex: dividend 2,1300 lei brut, 1.07.2026", h)
        self.assertIn("R 23.11 →", h)
        for et in ("87,80", "87,00", "86,60"):                   # break-even, prețul mediu, ultimul preț, pe axă
            self.assertIn(f">{et}</text>", h)

    def test_pragul_de_iesire_si_trendul(self):
        h = self.deseneaza(gt.Cerere("TGN", generate=frozenset({"iesire", "trend"})))
        self.assertIn("= <b>82,57</b>", h)
        self.assertIn("<b>Trendul: fără direcție</b>", h)
        self.assertIn("urcare, prin 29.09.2026 și 28.10.2026, <b>ruptă pe", h)

    def test_comparatia(self):
        h = self.deseneaza(gt.Cerere("TGN", cmp=("BET", "NUEXISTA")))
        self.assertIn('class="gt-cmp"', h)
        self.assertNotIn('class="gt-pret"', h)
        self.assertIn("Fără istoric de comparat: NUEXISTA.", h)
        self.assertIn("Se opresc mai devreme: BET la ", h)             # indicii, până la ultimul buletin lunar
        d = json.loads(re.search(r'class="gt-date-cmp">(.*?)</script>', h).group(1))
        self.assertEqual(d["TGN"]["0"], 0.0)                       # procentele pornesc de la 0 în prima bară

    def test_lumanarile_cu_nume(self):
        h = self.deseneaza(gt.Cerere("TGN", "6L", generate=frozenset({"lum"})))
        z = self.z
        toate = tehnic.lumanari(z.o, z.h, z.l, z.c)
        b = gt.bare(gt.Cerere("TGN", "6L"), z)
        vazute = [m for m in toate if m.i >= b.i0]
        self.assertEqual(h.count('class="lum '), len(vazute))
        self.assertGreater(len(vazute), 0)
        self.assertIn('class="gt-strat s-lum">', h)                  # apăsat: vizibil
        cic = [m for m in toate if m.nume == "CI" and m.i + 20 < len(z.c)]
        sus = sum(z.tr[m.i + 20] > z.tr[m.i] for m in cic)
        self.assertIn(f"ciocanul {sus} din {len(cic)}", h)           # TGN, 16.11.2026: 32 din 76
        self.assertIn("Descriere, nu semnal", h)
        ascuns = self.deseneaza(gt.Cerere("TGN", "6L"))
        self.assertIn('class="gt-strat s-lum" style="display:none"', ascuns)

    def test_lista_compara_numai_indicii_si_companiile_cu_analiza(self):
        # cererea autorului, 17.11.2026: în „Compară”, numai companiile cu analiza gata; fără caseta liberă
        ctx = gt.Context(indici=("BET", "BET-NG"), analizate=("SNG",), sector=("SNG", "TEL", "SNN"))
        h = gt.html(gt.Cerere("TGN", cmp=("BET",)), ctx, "Transgaz", gt.bare(gt.Cerere("TGN"), self.z))
        meniu = h[h.index("Compară ▾"):h.index("gt-cmp-off")]
        bife = re.findall(r'class="gt-cmp-bifa" value="([^"]+)"( checked)?', meniu)
        self.assertEqual(bife, [("BET", " checked"), ("BET-NG", ""), ("SNG", "")])
        self.assertNotIn("gt-cmp-text", h)
        self.assertNotIn("TEL", meniu)                               # sectorul nu mai e în listă
        gol = gt.html(gt.Cerere("TGN"), gt.Context(), "", gt.bare(gt.Cerere("TGN"), self.z))
        self.assertIn("încă niciuna în afară de titlul acesta", gol)

    def test_prea_putine_bare(self):
        z = self.z.pana(self.z.zile[0])                              # o singură bară, oricare ar fi prima zi
        self.assertIn("Prea puține bare", gt.deseneaza(gt.Cerere("TGN"), gt.Context(), gt.bare(gt.Cerere("TGN"), z)))


class Desenele(unittest.TestCase):
    """Desenele tale pe grafic (`_desenele`): ziua → bara pe orice interval, prețul → înălțimea, ce nu se poate pune."""
    @classmethod
    def setUpClass(cls):
        cls.z = tehnic.serie("TGN").pana(date(2026, 11, 16))
        f = "2026-11-17"
        cls.d = (
            {"id": "a", "fel": "linie", "puncte": [["2026-07-06", 102.0], ["2026-08-31", 91.0]], "culoare": "#1f5fbf",
             "facut": f, "prelungita": True},
            {"id": "b", "fel": "orizontala", "puncte": [["2026-11-16", 86.07]], "culoare": "#8a3ab0", "facut": f},
            {"id": "c", "fel": "fib", "puncte": [["2026-09-29", 70.0], ["2026-10-20", 92.9]], "culoare": "#c07a00",
             "facut": f},
            {"id": "d", "fel": "dreptunghi", "puncte": [["2026-10-29", 90.0], ["2026-11-16", 85.0]], "culoare": "#2a7a3a",
             "facut": f},
            {"id": "e", "fel": "text", "puncte": [["2026-08-03", 100.0]], "culoare": "#1f5fbf", "facut": f,
             "text": "ține <86>?"},
            {"id": "f", "fel": "linie", "puncte": [["2010-01-04", 50.0], ["2026-08-31", 91.0]], "culoare": "#1f5fbf",
             "facut": f})

    def zona(self, c):
        return gt.deseneaza(c, gt.Context(desene=self.d), gt.bare(c, self.z))

    @staticmethod
    def grup(h, id_):
        return re.search(r'<g class="desen d-\w+" data-id="' + id_ + r'" data-desen="([^"]*)">(.*?)</g>', h)

    def test_ziua_si_pretul_pe_zile_si_pe_saptamani(self):
        for c in (gt.Cerere("TGN", "6L"), gt.Cerere("TGN", "1A", "S"), gt.Cerere("TGN", "6L", log=True)):
            b = gt.bare(c, self.z)
            h = self.zona(c)
            m = self.grup(h, "a")
            d = json.loads(html.unescape(m.group(1)))
            k = [gt._bara(b.s.zile, date(2026, 7, 6)), gt._bara(b.s.zile, date(2026, 8, 31))]
            self.assertEqual(d["idx"], k)                                 # pe săptămâni: bara care cuprinde ziua
            svg = re.search(r'class="gt-pret"[^>]*data-sus="([^"]+)" data-jos="([^"]+)" data-log="(\d)" '
                            r'data-top="([^"]+)" data-hp="([^"]+)"', h)
            sus, jos, log, top, hp = float(svg[1]), float(svg[2]), svg[3] == "1", float(svg[4]), float(svg[5])
            f = math.log if log else (lambda v: v)
            y = lambda p: top + hp * (sus - f(p)) / (sus - jos)
            x = lambda i: gt.L + (i - b.i0 + 0.5) * (gt.W - gt.L - gt.R) / (b.i1 - b.i0)
            cerc = re.findall(r'class="maner" data-k="(\d)" cx="([^"]+)" cy="([^"]+)"', m.group(2))
            self.assertAlmostEqual(float(cerc[0][1]), x(k[0]), places=0)
            self.assertAlmostEqual(float(cerc[0][2]), y(102.0), places=0)
            self.assertAlmostEqual(float(cerc[1][2]), y(91.0), places=0)
            # prelungită: linia merge până la marginea din dreapta, prin aceleași două puncte
            ln = re.search(r'<line x1="([^"]+)" y1="([^"]+)" x2="([^"]+)" y2="([^"]+)" stroke="#1f5fbf"', m.group(2))
            self.assertEqual(float(ln[3]), gt.W - gt.R)

    def test_fiecare_fel_si_ce_nu_se_poate_pune(self):
        h = self.zona(gt.Cerere("TGN", "6L"))
        self.assertEqual(h.count('<g class="desen '), 5)
        self.assertIn("1 desen cu puncte în afara barelor încărcate", h)  # punctul din 2010, înaintea istoricului
        self.assertIn(">86,07</text>", self.grup(h, "b").group(2))        # eticheta pe axa prețului
        fib = self.grup(h, "c").group(2)
        for et in ("0,0% · 92,90", "61,8% · 78,75", "100,0% · 70,00"):        # 92,9 + (70 − 92,9) × 0,618 = 78,75
            self.assertIn(et, fib)
        self.assertIn("ține &lt;86&gt;?", self.grup(h, "e").group(2))
        self.assertIn('class="gt-timpi"', h)                               # momentele barelor, pentru mutare
        self.assertNotIn('class="gt-timpi"', gt.deseneaza(gt.Cerere("TGN", "6L"), gt.Context(),
                                                          gt.bare(gt.Cerere("TGN", "6L"), self.z)))

    def test_in_comparatie_nu_se_deseneaza(self):
        h = self.zona(gt.Cerere("TGN", "6L", cmp=("BET",)))
        self.assertNotIn('<g class="desen ', h)
        self.assertIn("Desenele tale (6) se văd pe preț, nu în comparație", h)

    def test_bara_uneltelor_si_sabloanele(self):
        ctx = gt.Context(sabloane=(("Zilnic", "s=ma&p=vol", True), ("Oscilatori", "p=rsi,sto", False)))
        h = gt.html(gt.Cerere("TGN"), ctx, "", gt.bare(gt.Cerere("TGN"), self.z))
        self.assertEqual(re.findall(r'data-unealta="(\w+)"', h),
                         ["cursor", "linie", "orizontala", "fib", "dreptunghi", "text", "masura"])
        self.assertEqual(re.findall(r'data-comut="(\w+)"', h), ["magnet", "ascunde"])
        self.assertIn('class="gt-sab-aplica" data-q="s=ma&amp;p=vol">Zilnic</button>', h)
        self.assertIn('class="gt-sab-implicit activ" data-nume="Zilnic"', h)
        self.assertIn("Fără șablon implicit", h)
        self.assertIn("Niciun șablon încă.", gt.html(gt.Cerere("TGN"), gt.Context(), "", gt.bare(gt.Cerere("TGN"), self.z)))


class PeMinute(unittest.TestCase):
    TR = tz.Tranzactii([tz.Tranzactie(datetime(2026, 11, 16, 10, 1), 86.6, 10),
                        tz.Tranzactie(datetime(2026, 11, 16, 10, 7), 86.8, 5),
                        tz.Tranzactie(datetime(2026, 11, 17, 10, 2), 86.4, 3),
                        tz.Tranzactie(datetime(2026, 11, 17, 10, 21), 86.3, 4)], "API, adus la 10:30")

    def test_cinci_zile_si_o_zi(self):
        z = tehnic.serie("TGN").pana(date(2026, 11, 16))
        b5 = gt.bare(gt.Cerere("TGN", "5Z"), z, self.TR)            # 15 minute: 10:00 (2 tranzacții), 10:00, 10:15
        self.assertEqual((b5.i0, b5.i1, b5.s.o, b5.s.c), (0, 3, [86.6, 86.4, 86.3], [86.8, 86.4, 86.3]))
        b1 = gt.bare(gt.Cerere("TGN", "1Z", "5m"), z, self.TR)      # numai 17.11: 10:00 și 10:20
        self.assertEqual([b1.s.zile[i] for i in range(b1.i0, b1.i1)],
                         [datetime(2026, 11, 17, 10, 0), datetime(2026, 11, 17, 10, 20)])
        h = gt.deseneaza(gt.Cerere("TGN", "1Z", "5m"), gt.Context(), b1)
        self.assertIn("5 minute · 17.11.2026 10:00 – 17.11.2026 10:20 · 2 de bare", h)
        self.assertIn("sursa: tranzacțiile din API, adus la 10:30", h)


class Pagina(unittest.TestCase):
    def test_pagina_companiei_are_graficul(self):
        cod, h = pagina.raspuns_actiuni("simbol=TGN&perioada=6L&g=fib")
        self.assertEqual(cod, 200)
        self.assertIn('<div class="gt" data-simbol="TGN">', h)
        self.assertIn('data-perioada="6L" class=ales', h)
        self.assertIn('<button type="button" class="gen activ" data-g="fib">', h)
        self.assertIn("fetch(\"/grafic?\"", h)

    def test_adresa_grafic_da_numai_zona(self):
        cod, h = pagina.raspuns_grafic("simbol=TGN&perioada=1L&p=vol,obv")
        self.assertEqual(cod, 200)
        self.assertTrue(h.startswith('<div class="gt-zona"'))
        self.assertNotIn("<html", h)
        self.assertEqual(pagina.raspuns_grafic("simbol=TGN&perioada=2Z")[0], 400)
        self.assertEqual(pagina.raspuns_grafic("simbol=NUEXISTA")[0], 400)

    def test_sablonul_implicit_numai_la_deschiderea_simpla(self):
        import unittest.mock as mock
        with mock.patch.object(pagina.desene, "sablon_implicit", return_value={"p": "rsi", "g": "trend"}):
            self.assertEqual(pagina.cu_sablon({"simbol": "TGN"}), {"p": "rsi", "g": "trend", "simbol": "TGN"})
            self.assertEqual(pagina.cu_sablon({"simbol": "TGN", "s": "ma"}), {"simbol": "TGN", "s": "ma"})

    def test_adresele_desene_si_sabloane(self):
        import tempfile
        import unittest.mock as mock
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d, mock.patch.object(pagina.desene, "DOSAR", Path(d)):
            desen = json.dumps({"id": "x1", "fel": "orizontala", "puncte": [["2026-11-16", 86.07]]})
            with mock.patch.object(pagina.desene, "factori", return_value={}):
                self.assertEqual(pagina.posteaza_desene("/desene", {"simbol": "TGN", "actiune": "pune", "desen": desen}),
                                 (200, '{"desene": 1}'))
            cod, j = pagina.posteaza_desene("/desene", {"simbol": "TGN", "actiune": "pune", "desen": "{"})
            self.assertEqual((cod, json.loads(j)), (400, {"eroare": "desenul nu e JSON"}))
            cod, j = pagina.posteaza_desene("/sabloane", {"actiune": "salveaza", "nume": "Z", "cerere": "s=ma&bare=9"})
            self.assertEqual((cod, json.loads(j)), (200, {"sabloane": 1, "implicit": None}))

    def test_pagina_refuza_graficul_gresit(self):
        cod, h = pagina.raspuns_actiuni("simbol=TGN&felul=puncte")
        self.assertEqual(cod, 400)
        self.assertIn("Graficul: felul „puncte” nu există", h)


if __name__ == "__main__":
    unittest.main()
