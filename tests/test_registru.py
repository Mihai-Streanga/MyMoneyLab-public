"""Registrul de ordine: citirea fragmentului BVB, diferența bid-ask, ordinul prin registru și alegerea registrului
pentru ziua raportului (niciodată unul de după ea). Cifrele reale: R3202A, seara de 2.11.2026, refăcute de mână."""
import tempfile
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import raport, registru


def _rand(bv, b, a, av):
    return f'<tr><td>x</td><td align="right">{bv}</td><td align="right">{b}</td><td align="right">{a}</td>' \
           f'<td align="right">{av}</td><td>y</td></tr>'


HTML = ('<table id="gvMMOrderBook"><thead><tr><th>Bid Vol</th></tr></thead><tbody>'
        + _rand("10", "99,0000", "99,5000", "1.282") + _rand("20", "98,5000", "&nbsp;", "") + "</tbody></table>")


class Citirea(unittest.TestCase):
    def test_mii_si_celule_goale(self):
        n = registru.citeste(HTML)
        self.assertEqual(n[0], registru.Nivel(10, D("99"), D("99.5"), 1282))
        self.assertEqual(n[1], registru.Nivel(20, D("98.5"), None, None))

    def test_diferenta(self):
        r = registru.Registru("X", date(2026, 11, 2), registru.SEARA, "x", registru.citeste(HTML))
        self.assertEqual((r.bid, r.ask, r.mijloc, r.diferenta), (D(99), D("99.5"), D("99.25"), D("0.5")))
        self.assertAlmostEqual(r.diferenta_pc, D("0.5") / D("99.25") * 100, places=20)

    def test_fara_vanzatori(self):
        """B69 (auditul v2): R3011A, „ask 0,0000, 0 titluri”, dădea b-a % −200,00; o parte goală nu e un preț."""
        goala = HTML.replace(_rand("10", "99,0000", "99,5000", "1.282"), _rand("10", "99,0000", "0,0000", "0"))
        r = registru.Registru("R3011A", date(2026, 12, 11), registru.SEARA, "x", registru.citeste(goala))
        self.assertEqual((r.bid, r.ask, r.mijloc, r.diferenta_pc), (D(99), None, None, None))
        self.assertIsNone(registru.prin_registru(r, 10))


class Ordinul(unittest.TestCase):
    def test_vanzarea_partiala_pe_bid(self):
        r = registru.Registru("X", date(2026, 11, 2), registru.SEARA, "x", registru.citeste(HTML))
        x = registru.prin_registru(r, 40, registru.VANZARE)
        self.assertEqual((x.executat, x.complet, x.pasi), (30, False, ((D(99), 10), (D("98.5"), 20))))
        self.assertEqual(x.cost, abs(D(990) + D(1970) - 30 * D("99.25")))

    def test_r3202a_seara_din_2_noiembrie(self):
        # de mână: bid 98,0000 × 116, ask 98,2099 × 15 și 98,2100 × 100; mijlocul 98,10495;
        # 48 la cumpărare = 15 × 98,2099 + 33 × 98,21 = 4.714,0785; − 48 × 98,10495 = 4.709,0376 → 5,0409
        r = registru.incarca("R3202A", date(2026, 11, 2))
        self.assertEqual((r.bid, r.ask), (D("98.0000"), D("98.2099")))
        x = registru.prin_registru(r, 48)
        self.assertEqual(x.valoare, D("4714.0785"))
        self.assertEqual(x.cost, D("5.04090"))
        self.assertEqual(len(r.niveluri), 5)


class Alegerea(unittest.TestCase):
    def test_niciodata_de_dupa_ziua_raportului(self):
        with tempfile.TemporaryDirectory() as d:
            for zi, sub in (("2026-11-02", ""), ("2026-11-04", ""), ("2026-11-05", "dimineata/")):
                f = Path(d) / "descarcari" / zi / sub / "registru" / "X.html"
                f.parent.mkdir(parents=True)
                f.write_text(HTML, encoding="utf-8")
            alege = lambda zi: (r := registru.ultimul("X", zi, d)) and (r.zi, r.moment)
            self.assertEqual(alege(date(2026, 11, 3)), (date(2026, 11, 2), registru.SEARA))
            self.assertEqual(alege(date(2026, 11, 4)), (date(2026, 11, 4), registru.SEARA))
            # cel de dimineață nu se ia (raportul „după deschidere” a ieșit, 18.11.2026): rămâne cel de seară
            self.assertEqual(alege(date(2026, 11, 5)), (date(2026, 11, 4), registru.SEARA))
            self.assertIsNone(alege(date(2026, 11, 1)))


class InRaport(unittest.TestCase):
    def test_sectiunea_5_si_coloanele(self):
        zi, (r,) = raport.rapoarte(date(2026, 11, 2), ["R3202A"])
        t = "\n".join(raport.text(r))
        self.assertIn("bid (cel mai bun preț de cumpărare) 98,0000 (116 titluri), ask (cel mai bun preț de vânzare) "
                      "98,2099 (15 titluri); diferența = ask − bid = 0,2099 lei", t)
        # la 10.000 de lei (suma autorului din 8.11.2026; la 5.000: 48 de titluri, 15 + 33, 4714,0785, 5,0409 lei);
        # refăcut de mână: 15 × 98,2099 + 81 × 98,21 = 9428,1585; 96 × 98,10495 = 9418,0752; diferența 10,0833
        self.assertIn("96 de titluri la cumpărare, pe ask: 15 × 98,2099 + 81 × 98,2100 = 9.428,1585 lei", t)
        self.assertIn("= 10,0833 lei", t)
        _, (r_vechi,) = raport.rapoarte(date(2026, 10, 30), ["R3202A"])
        self.assertIsNone(r_vechi.registru)
        self.assertIn("Registrul de ordine: nedescărcat", "\n".join(raport.text(r_vechi)))
        (_, c), = raport.randuri_tabel([r])[0]
        i = raport.COLOANE.index("b-a %")
        self.assertEqual(c[i:i + 2], ("0,21", "10,08"))   # la 5.000: 5,04


if __name__ == "__main__":
    unittest.main()
