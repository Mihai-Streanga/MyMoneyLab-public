"""Multiplii într-un singur loc („cifrele firmei”, propunerea 5): veniturile pe 12 luni, P/S, perechea pe buget și de
ce lipsește, aceleași cifre ca linia de sus; proba pe cele 13 din BET-NG."""
import re
import unittest
from datetime import date
from decimal import Decimal as D
from types import SimpleNamespace as N

from mymoneylab import bugete as bg, multipli as mu, trimestre as tr


def per(luni, venit, sursa="raportul, p. 5", pdf="r.pdf"):
    return {"luni": luni, "venit": venit, "exploatare": 0, "amortizare": 0, "profit": 0, "sursa": sursa, "pdf": pdf}


M = 10**6
C = {"2025-06-30": per(6, 400 * M), "2025-12-31": per(12, 1000 * M, "anual, p. 7"), "2026-06-30": per(6, 500 * M, "S1, p. 3")}


def buget(baza=bg.COMPANIA, venit=D(2000 * M), profit=D(100 * M), pe_fisa=False):
    return bg.Buget("X", 2026, venit, profit, "BVC, p. 4", date(2026, 4, 1), baza, "veniturile totale",
                    venit_ca_pe_fisa=pe_fisa)


CIFRE = {"capitalizare": 2200.0, "bvb_zi": "23.11.2026", "pe": 11.0, "pe_din": "raport", "zi_raport": date(2026, 6, 30),
         "pbv": 1.5, "pbv_din": "bvb.ro", "pe_fwd": D(22), "fund": {"ev_ebitda": 7.5},
         "randuri_f": {16: N(cifra="(2.200,0 capitalizarea + 100 datoriile nete) / 300 EBITDA = 7,67",
                             sursa="raportul S1, p. 9")}}


class Venit12(unittest.TestCase):
    def test_anul_trecut_plus_perioada_minus_aceeasi_de_anul_trecut(self):
        v, cum, surse = mu.venit_12(C)
        self.assertEqual(v, D(1100 * M))                 # 1000 + 500 − 400
        self.assertIn("anul 2025", cum)
        self.assertEqual([s for s, _ in surse], ["anul 2025: anual, p. 7", "6 luni 2026: S1, p. 3", "6 luni 2025: raportul, p. 5"])

    def test_anul_intreg_ca_atare(self):
        self.assertEqual(mu.venit_12({"2025-12-31": per(12, 1000)})[0], D(1000))

    def test_fara_perioada_de_anul_trecut_nimic(self):
        self.assertIsNone(mu.venit_12({"2025-12-31": per(12, 1000), "2026-06-30": per(6, 500)}))
        self.assertIsNone(mu.venit_12({}))


class Calcul(unittest.TestCase):
    def test_aceleasi_cifre_ca_linia_si_ps_nou(self):
        pe, pbv, ev, ps = mu.calculeaza(CIFRE, C, "grupul", buget())
        self.assertEqual((pe.pe_12, pe.pe_buget, pbv.pe_12, ev.pe_12), (11.0, D(22), 1.5, 7.5))
        self.assertAlmostEqual(ps.pe_12, 2.0)            # 2.200 mil. lei / 1.100 mil. lei
        self.assertAlmostEqual(ps.pe_buget, 1.1)         # 2.200 / 2.000
        self.assertIn("din raportul la 30.06.2026", pe.cum_12)
        self.assertIn("bvb.ro", pbv.cum_12)
        self.assertIn("7,67", ev.cum_12)
        self.assertIsNone(pbv.pe_buget)
        self.assertIsNone(ev.pe_buget)
        self.assertIn("averea netă", pbv.cum_buget)
        self.assertIn("EBITDA bugetat", ev.cum_buget)

    def test_baza_diferita_si_alt_rand_de_venituri_se_spun(self):
        pe, _, _, ps = mu.calculeaza(CIFRE, C, "grupul", buget())
        self.assertIn("bugetul e al companiei singure", pe.cum_buget)
        self.assertIn("nu se compară cu cel pe 12 luni", ps.cum_buget)
        pe, _, _, ps = mu.calculeaza(CIFRE, C, "grupul", buget(bg.GRUPUL, pe_fisa=True))
        self.assertNotIn("atenție", pe.cum_buget + ps.cum_buget)
        self.assertNotIn("nu se compară", ps.cum_buget)

    def test_pierdere_bugetata_fara_pe_pe_buget(self):
        pe, _, _, ps = mu.calculeaza({**CIFRE, "pe_fwd": None}, C, "grupul", buget(profit=D(-5 * M)))
        self.assertIsNone(pe.pe_buget)
        self.assertIn("pierdere", pe.cum_buget)
        self.assertIsNotNone(ps.pe_buget)

    def test_fara_buget_motivul_pe_fiecare_rand(self):
        mm = mu.calculeaza({**CIFRE, "pe_fwd": None}, C, "grupul", None, "nu supune un buget adunării")
        self.assertTrue(all(m.pe_buget is None and m.cum_buget == "nu supune un buget adunării" for m in mm))

    def test_fara_capitalizare_fara_ps(self):
        ps = mu.calculeaza({"fund": {}}, C, "grupul", buget())[3]
        self.assertEqual((ps.pe_12, ps.pe_buget), (None, None))


class PeBetNg(unittest.TestCase):
    """Pe datele de azi: P/E și P/E FWD din tabel sunt cele din linie, P/S pe 12 luni iese din capitalizare și
    veniturile din `pe_trimestre`, tabelul e pe fișă."""
    BET_NG = "TGN SNN SNG TEL RRC H2O EL SNP PE GREEN COTE OIL PTR".split()

    def test_pe_toate_13(self):
        from mymoneylab import fisa_actiune as fa, pagina as pg
        for s in self.BET_NG:
            with self.subTest(s):
                c = pg.cifre_firmei(s)
                f = fa.construieste(s, {})
                t = tr.incarca(s)["pe_trimestre"]
                b = None if f.buget is None or isinstance(f.buget, str) else f.buget.buget
                pe, pbv, ev, ps = mu.calculeaza(c, t["cumulate"], t.get("baza", "grupul"), b,
                                                f.buget if isinstance(f.buget, str) else "")
                self.assertEqual((pe.pe_12, pbv.pe_12, ev.pe_12), (c.get("pe"), c.get("pbv"), c["fund"]["ev_ebitda"]))
                self.assertEqual(pe.pe_buget, c.get("pe_fwd"))
                if b is not None and b.profit_net > 0:
                    self.assertAlmostEqual(float(pe.pe_buget), c["capitalizare"] * 1e6 / float(b.profit_net), 6)
                v = mu.venit_12(t["cumulate"])
                self.assertAlmostEqual(ps.pe_12, c["capitalizare"] * 1e6 / float(v[0]), 6)
                h = pg.html_multipli(f, c)
                self.assertIn("Multiplii", h)
                self.assertEqual(len(re.findall(r"<tr><td class=\"st\">", h)), 4)
        self.assertIsNone(mu.calculeaza(pg.cifre_firmei("PE"), {}, "grupul", None, bg.FARA_BUGET["PE"])[0].pe_buget)


if __name__ == "__main__":
    unittest.main()
