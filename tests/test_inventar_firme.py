import json
import re
import tempfile
import unittest
from pathlib import Path

from mymoneylab import inventar_firme as inv
from mymoneylab import pagina


class Universul(unittest.TestCase):
    def test_bet_xt_are_29_si_tgn(self):
        u = inv.universul()
        self.assertEqual(len(u), 29 + len(inv.IN_AFARA))
        self.assertIn("TGN", u)
        self.assertEqual(len(set(u)), len(u))

    def test_fisier_lipsa_da_univers_gol(self):
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            self.assertEqual(inv.universul(Path(d) / "nu.json"), tuple(inv.IN_AFARA))

    def test_in_afara_se_adauga_o_data(self):
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            p = Path(d) / "c.json"
            p.write_text(json.dumps({"indici": {"BET-XT": ["TGN", "SNG"]}}), encoding="utf-8")
            vechi = inv.IN_AFARA
            try:
                inv.IN_AFARA = ("RRC", "TGN")
                self.assertEqual(inv.universul(p), ("TGN", "SNG", "RRC"))
            finally:
                inv.IN_AFARA = vechi


class Inventarul(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rr = {r.simbol: r for r in inv.inventar()}

    def test_tgn_are_tot(self):
        self.assertEqual(self.rr["TGN"].lipsesc, ())
        self.assertEqual(self.rr["TGN"].familia, inv.OBISNUITA)

    def test_familiile(self):
        self.assertEqual(self.rr["BRD"].familia, inv.BANCA)
        self.assertEqual(self.rr["TLV"].familia, inv.BANCA)
        for s in ("EVER", "FP", "LION", "LONG", "TRANSI"):
            self.assertEqual(self.rr[s].familia, inv.FOND, s)

    def test_preturile_pe_toate(self):
        self.assertFalse([s for s, r in self.rr.items() if "prețuri" in r.lipsesc])

    def test_textul_numara_lipsurile(self):
        t = inv.text(list(self.rr.values()))
        self.assertIn(f"{29 + len(inv.IN_AFARA)} simboluri", t.splitlines()[-1])
        self.assertIn("fișier de cifre", t)


class Pagina(unittest.TestCase):
    def test_tabelul_fara_linii(self):
        rr = [inv.Rand("TGN", inv.OBISNUITA, {k: "da" for k in inv.SURSE}),
              inv.Rand("XYZ", inv.FOND, {k: "" for k in inv.SURSE})]
        h = pagina.html_inventar_firme(rr, {})
        self.assertIn('href="/actiuni?simbol=TGN"', h)
        self.assertIn("fond de investiții", h)
        self.assertIn("Lipsesc: prețuri la 1", h)
        self.assertIn("2 simboluri: 2 simboluri din BET-XT", h)            # B73: acordul și ce numără
        h = pagina.html_inventar_firme(rr + [inv.Rand("RRC", inv.OBISNUITA, {k: "da" for k in inv.SURSE})], {})
        self.assertIn("3 simboluri: 2 simboluri din BET-XT și RRC, cerut în afara lui", h)
        self.assertNotIn("un document de lucru privat", h)                                   # B74: fără căi pe ecran

    def test_ruta_univers(self):
        cod, h = pagina.raspuns_actiuni("ce=univers")
        self.assertEqual(cod, 200)
        self.assertIn("Universul fișelor", h)
        self.assertIn('href="/actiuni?simbol=SNG"', h)
        self.assertRegex(h, r"\d+ din 3\d")      # coloanele goale ale liniei, pe fiecare simbol (cu „Lichid”, 23.11.2026)


class Indicii(unittest.TestCase):
    """Indicii de pe „Acțiuni” (autorul, 21.11.2026): BET, BET-XT, BET-FI și BET-NG, cu firmele lor."""

    def test_cei_patru_indici(self):
        self.assertEqual([i for i, _ in pagina.INDICI_ACTIUNI], ["BET", "BET-XT", "BET-FI", "BET-NG"])

    def test_tabelul_in_ordinea_bvb_fara_cifre(self):
        comp = {"citit": "2026-11-17", "indici": {"BET-FI": ["LION", "XYZ"]}}
        h = pagina.html_indice("BET-FI", comp, {"LION": (False, None), "XYZ": (True, None)})
        self.assertLess(h.index('href="/actiuni?simbol=LION"'), h.index('href="/actiuni?simbol=XYZ"'))
        self.assertIn("fără cifre", h)
        self.assertIn("1 din 2", h)           # fișele complete

    def test_aceleasi_coloane_ca_fisa(self):
        # autorul, 21.11.2026: „ar trebui să fie la fel cele două”; capul fără bloc gol, grupele pe un rând
        ll = pagina.linia_standard(pagina.cifre_firmei("TEL"))
        h = pagina.html_indice("BET-FI", {"indici": {"BET-FI": ["TEL"]}}, {"TEL": (True, ll)})
        for x in ll:
            if x.nume not in pagina.IN_TEXT + pagina.COLOANE_FOND:     # TEL nu e fond: fără coloanele fondurilor
                self.assertIn(f">{pagina.titlu_coloana(x.nume)}</a></th>", h)
        self.assertNotIn(">P/VUAN</a></th>", h)
        # autorul, 21.11.2026: „FIRMA” peste primele coloane, nu simbolul, numele și fișa lângă ea, pe două rânduri
        self.assertEqual(h.count('rowspan="2"'), 0)
        # 23.11.2026, autorul: în „Firma”, numai simbolul și „Lichid”; numele, fișa și indicii, la mouse pe simbol
        self.assertIn('<th class="grup" colspan="2">Firma</th>', h)
        self.assertNotIn('<th colspan="3"></th>', h)
        self.assertIn('class="urmeaza-linie"', h)
        self.assertIn('title="Transelectrica; BET-FI"', h.replace("C.n.t.e.e. ", ""))
        self.assertNotIn(">Indici<", h)
        self.assertNotIn(">Fișa<", h)
        self.assertIn('class="scor-macro egale indici filtrabil"', h)
        self.assertIn('<th data-col="0"', h)
        # „Trend”, filtrabil, cu semnul și cuvântul lui
        i = [x.nume for x in ll if x.nume not in pagina.IN_TEXT].index("Trend") + len(pagina.LATIMI_FATA)
        self.assertIn(f'data-col="{i}"', h)
        self.assertRegex(h, r'data-f="[↗→↘] (urcare|fără direcție|scădere)"')

    def test_nume_scurt(self):
        self.assertEqual(pagina.nume_scurt("S.n.g.n. Romgaz"), "Romgaz")
        self.assertEqual(pagina.nume_scurt("C.n.t.e.e. Transelectrica"), "Transelectrica")
        self.assertEqual(pagina.nume_scurt("SC Bursa de Valori Bucuresti"), "Bursa de Valori Bucuresti")
        self.assertEqual(pagina.nume_scurt("Purcari Wineries Public Company Limited"), "Purcari Wineries")
        self.assertEqual(pagina.nume_scurt("ALRO S.A."), "ALRO")

    def test_indice_necitit(self):
        self.assertIn("nu e citită", pagina.html_indice("BET", {}, {}))

    def test_rutele(self):
        cod, h = pagina.raspuns_actiuni("indice=bet-fi")
        self.assertEqual(cod, 200)
        for s in ("EVER", "LION", "LONG", "FP", "TRANSI"):
            self.assertIn(f'href="/actiuni?simbol={s}"', h)
        self.assertEqual(pagina.raspuns_actiuni("indice=BETPlus")[0], 404)
        self.assertIn('href="/actiuni?indice=BET-NG"', pagina.raspuns_actiuni("")[1])

    def test_toate_paginile_intunecate_pdf_nu(self):
        # autorul, 24.11.2026: BET-NG, turcoazul cu roșul „Portofoliului”, apoi „fă peste tot în stilul ăsta”; bara, „BVB”
        # și „ETF”; PDF-ul rămâne deschis la culoare
        h = pagina.raspuns_actiuni("indice=bet-ng")[1]
        self.assertIn('<body class="neon">', h)
        bara = h[h.index("<header>"):h.index("</header>")]
        self.assertIn('<a href="/actiuni" class="activ">BVB</a><a href="/etf">ETF</a>', bara)
        self.assertIn('<body class="neon">', pagina.raspuns_actiuni("indice=bet-fi")[1])
        self.assertIn("body.neon { --neon-verde: rgb(62, 226, 196); --neon-rosu: #ff3b6b;", pagina.CSS)
        self.assertIn("<body><main>", pagina.de_tiparit("x", "y"))

    def test_primul_buton_firmele_cu_analiza(self):
        # autorul, 21.11.2026: „pe prima, numită «Acțiuni», vor fi toate la care avem analiza”; ale lui, pe prima pagină
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            for s in ("TGN", "ZZZ", "SNG"):
                (Path(d) / f"{s}.json").write_text("{}", encoding="utf-8")
            comp = {"indici": {"BET-XT": ["SNG", "TGN"]}}
            self.assertEqual(pagina.cu_analiza(comp, d), ["SNG", "TGN", "ZZZ"])
            h = pagina.html_cu_analiza(comp, {s: (True, None) for s in ("SNG", "TGN", "ZZZ")}, d)
        self.assertIn('href="/actiuni?simbol=ZZZ"', h)
        self.assertIn("Firmele cu analiza făcută: 3 (2 din BET-XT și ZZZ, în afara lui)", h)   # B73
        cod, h = pagina.raspuns_actiuni("")
        self.assertEqual(cod, 200)
        self.assertIn('>Acțiuni</a>', h)
        self.assertNotIn("Ale tale", h)
        self.assertIn('href="/actiuni?simbol=TGN"', h)


if __name__ == "__main__":
    unittest.main()


class Latimile(unittest.TestCase):
    def test_coloanele_egale(self):
        # autorul, 23.11.2026: „unele coloane sunt prea late față de altele, de ex. macro”; măsurate, toate încap în ~52 px
        ll = [x for x in pagina.linia_standard(pagina.cifre_firmei("TEL")) if x.nume not in pagina.IN_TEXT]
        w = [float(x) for x in re.findall(r'width:([\d.]+)%', pagina.latimi(ll, pagina.LATIMI_FATA))][1:]
        lat = {x.nume: v for x, v in zip(ll, w)}
        self.assertEqual(len(set(lat.values())), 1)          # și „Trend” (autorul: „fă și trend egal cu celelalte”)
        # ▾ mai mare (autorul: „e prea mic semnul de filtrare”)
        self.assertIn("className='filtru triunghi'", pagina.FILTRU_JS)
        self.assertIn("a.filtru.triunghi { font-size: 22px", pagina.CSS)


class PdfulTabelului(unittest.TestCase):
    # autorul, 24.11.2026: „buton de export PDF și pentru tabelul de pe BET-NG și ceilalți indici”
    def test_butonul_pe_indice_si_pe_actiuni(self):
        self.assertIn('href="/rapoarte/fisier?ce=indice&indice=BET-NG&format=pdf"', pagina.raspuns_actiuni("indice=bet-ng")[1])
        self.assertIn('href="/rapoarte/fisier?ce=indice&format=pdf"', pagina.raspuns_actiuni("")[1])

    def test_numai_pdf_si_numai_indicii_paginii(self):
        self.assertEqual(pagina.fisierul("ce=indice&indice=BET&format=xlsx")[0], 400)
        self.assertEqual(pagina.fisierul("ce=indice&indice=BETPlus&format=pdf")[0], 404)

    def test_tiparit_fara_scripturi_cu_explicatia_deschisa(self):
        from unittest import mock
        with mock.patch.object(pagina, "html_indice", return_value='<table></table><script>x()</script>'
                               '<details class="sectiune"><summary>Ce e</summary></details>'):
            h = pagina.tiparit_indice("BET-FI")
        self.assertNotIn("<script>", h)
        self.assertIn('<details class="sectiune" open>', h)
        self.assertIn("firmele din BET-FI", h)
        self.assertIn('class="t3-setare"', h)
