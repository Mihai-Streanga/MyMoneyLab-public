import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import dividende_bvb, impozit_actiuni as ia, portofoliu_fictiv as pf

CURS = D("5")
FIX = D("0.3") * CURS                          # 1,50 lei pe ordin
Z1, Z2, Z3 = date(2026, 3, 2), date(2026, 5, 4), date(2026, 6, 1)
C, V = ia.CUMPARARE, ia.VANZARE


def preturi(tab):
    return lambda s: tab[s]


class Cumparare(unittest.TestCase):
    def setUp(self):
        self.tab = {"TVBETETF": {Z1: D("10"), Z3: D("12")}, "AAA": {Z1: D("50"), Z3: D("40")}}

    def r(self, ops, plati=None):
        return pf.calculeaza(ops, preturi(self.tab), plati or {}, lambda z: CURS)

    def test_aceeasi_suma_unitati_intregi_restul_numerar(self):
        r = self.r([pf.Operatie("AAA", Z1, C, 20, D("1005.30"))])
        x = r.randuri[0]
        # 1005,30 − 1,50 fix = 1003,80; / (10 × 1,0039) = 99,99 → 99 de unități; 99 × 10 × 1,0039 + 1,50 = 995,361
        self.assertEqual(x.unitati, 99)
        self.assertEqual(x.numerar_fictiv, D("1005.30") - D("995.361"))
        # azi: 99 × 12 = 1188, − 0,35% (4,158) − 1,50 = 1182,342; câștig 186,981 × 6% = 11,22; + restul 9,939
        self.assertEqual(x.fictiv_azi, D("1182.342") - D("11.22") + D("9.939"))
        # real: 20 × 40 = 800, − 0,38% (3,04) − 1,50 = 795,46; pierdere, fără impozit
        self.assertEqual(x.real_azi, D("795.46"))
        self.assertEqual(r.zi, Z3)
        self.assertEqual(r.diferenta, x.real_azi - x.fictiv_azi)

    def test_vanzarea_vinde_aceeasi_parte_din_etf(self):
        self.tab["TVBETETF"][Z2] = D("11")
        self.tab["AAA"][Z2] = D("60")
        ops = [pf.Operatie("AAA", Z1, C, 20, D("1005.30")), pf.Operatie("AAA", Z2, V, 7, D("418.00"))]
        x = self.r(ops).randuri[0]
        self.assertEqual(x.cantitate, 13)
        self.assertEqual(x.unitati, 99 - 99 * 7 // 20)            # 34 vândute, în jos
        vv, _, _ = ia.vanzari([ia.Operatie(Z1, C, 20, D("1005.30")), ia.Operatie(Z2, V, 7, D("418.00"))])
        self.assertEqual(vv[0].impozit, ((D("418.00") - D("1005.30") * 7 / 20) * D("0.06")).quantize(D("0.01")))
        vandut = [o for o in x.ordine_fictive if o[1] == V][0]
        self.assertEqual((vandut[2], vandut[3]), (34, D("11")))

    def test_vanzarea_intreaga_vinde_tot_etf(self):
        ops = [pf.Operatie("AAA", Z1, C, 20, D("1005.30")), pf.Operatie("AAA", Z3, V, 20, D("790.00"))]
        x = self.r(ops).randuri[0]
        self.assertEqual((x.cantitate, x.unitati), (0, 0))
        self.assertEqual(x.real_azi, D("790.00"))                 # pierdere: fără impozit

    def test_vanzare_peste_ce_tii_se_lasa_deoparte(self):
        r = self.r([pf.Operatie("AAA", Z1, C, 2, D("100")), pf.Operatie("AAA", Z3, V, 5, D("200"))])
        self.assertEqual(r.randuri, ())
        self.assertEqual(r.lipsa[0][0], "AAA")

    def test_dividendul_pe_cantitatea_dinainte_de_ziua_ex(self):
        ex = date(2026, 4, 15)
        plati = {"AAA": [dividende_bvb.Plata("AAA", ex, D("2"), 2025),
                         dividende_bvb.Plata("AAA", date(2026, 1, 5), D("9"), 2025)]}     # înainte de cumpărare
        x = self.r([pf.Operatie("AAA", Z1, C, 20, D("1005.30"))], plati).randuri[0]
        dupa = 20 * D("2") * (1 - D("0.16"))                     # 33,60
        com = max(dupa * D("0.01"), D("0.2") * CURS)              # minimum 1 leu
        self.assertEqual(x.dividende, dupa - com)
        self.assertEqual(x.real_azi, D("795.46") + dupa - com)


class Pagina(unittest.TestCase):
    def test_tabelul_si_propozitia(self):
        from mymoneylab import pagina
        tab = {"TVBETETF": {Z1: D("10"), Z3: D("12")}, "AAA": {Z1: D("50"), Z3: D("40")}}
        r = pf.calculeaza([pf.Operatie("AAA", Z1, C, 20, D("1005.30"))], preturi(tab), {}, lambda z: CURS)
        h = pagina.html_fata_de_piata(r, "", {"AAA": "Firma A"})
        self.assertIn('id="fata-de-piata"', h)
        self.assertIn("Firma A", h)
        self.assertIn("au pierdut", h)
        self.assertIn(pagina._f(r.real_azi, 0), h)
        self.assertIn(pagina._f(r.fictiv_azi, 0), h)
        self.assertIn("eroare", pagina.html_fata_de_piata(None, "jurnalul lipsește"))
        self.assertEqual(pagina.html_fata_de_piata(pf.Rezultat(Z3, (), D(0), D(0), D(0))), "")


class Lunar(unittest.TestCase):
    def test_numai_ultima_sedinta_si_o_data(self):
        from mymoneylab import pagina, zile_bursa
        cal = zile_bursa.incarca()
        r = lambda zi: pf.Rezultat(zi, (), D("100"), D("90"), D("95"))
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            f = Path(d) / "lunar.jsonl"
            self.assertFalse(pf.scrie_luna(r(date(2026, 11, 26)), f, cal))       # 27.11 mai e zi de bursă
            self.assertTrue(pf.scrie_luna(r(date(2026, 11, 27)), f, cal, date(2026, 11, 28)))
            self.assertFalse(pf.scrie_luna(r(date(2026, 11, 27)), f, cal))       # luna, scrisă deja
            ll = pf.citeste_lunile(f)
        self.assertEqual([(x["luna"], x["diferenta"]) for x in ll], [("2026-11", "-5.00")])
        h = pagina._fata_de_piata_lunar(ll)
        self.assertIn("27.11.2026", h)
        self.assertIn("La sfârșitul fiecărei luni", h)
        self.assertIn("--scrie", pagina._fata_de_piata_lunar([]))


class DinJurnal(unittest.TestCase):
    def test_adunate_pe_zi_fara_etf_si_fidelis(self):
        ex = lambda n, s, op, zi, q, a: {"fel": "executie", "vazut": "x", "executie": {
            "TranzNo": n, "Symbol": s, "OpType": op, "Date": f"{zi}T10:00:00.0", "Quantity": q, "Price": 1,
            "Comission": 0, "Ammount": a}}
        rr = [ex(1, "TEL", "Buy", "2026-11-25", 2, -198.66), ex(2, "TEL", "Buy", "2026-11-25", 38, -3744.2),
              ex(3, "TVBETETF", "Buy", "2026-11-16", 19, -1117.2), ex(4, "R2811A", "Buy", "2026-11-05", 5, -500),
              {"fel": "ordin", "stare": {"OrderId": 7}}, ex(5, "TEL", "Sell", "2026-11-27", 10, 990.5)]
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            f = Path(d) / "ordine.jsonl"
            f.write_text("\n".join(json.dumps(r) for r in rr), encoding="utf-8")
            oo = pf.din_jurnal(f, lista={})
        self.assertEqual(oo, [pf.Operatie("TEL", date(2026, 11, 25), C, 40, D("198.66") + D("3744.2")),
                              pf.Operatie("TEL", date(2026, 11, 27), V, 10, D("990.5"))])


if __name__ == "__main__":
    unittest.main()
