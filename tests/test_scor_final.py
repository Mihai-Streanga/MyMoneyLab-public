# tests/test_scor_final.py — scorul final pe trecut: mecanica probei din planul comis înainte
# (un document de lucru privat): fără privit în viitor, rapoartele la data lor, probabilitatea
# numai din perechile încheiate, regulile pe cazuri socotite de mână
import random
import unittest
from datetime import date, timedelta
from decimal import Decimal

from mymoneylab import jurnal_forecast as jp, publicare, scor_final as sf


class Reguli(unittest.TestCase):
    def test_maximele_si_pragurile(self):
        self.assertEqual(sf.maxim_fundamental(), 15)
        self.assertEqual(sf.maxim_macro(), 14)
        self.assertEqual(sf.maxim_macro("TGN"), 13)          # petrolul nu atinge TGN (`macro_titlu`)
        self.assertEqual((sf.prag(29), sf.prag(28), sf.prag(15), sf.prag(14)), (6, 6, 3, 3))
        self.assertEqual(sf.verdict(6, 29), sf.FAV)
        self.assertEqual(sf.verdict(5, 29), sf.MIJ)
        self.assertEqual(sf.verdict(-6, 29), sf.NEF)

    def test_trimestrul_dinainte(self):
        self.assertEqual(sf.trimestrul_dinainte(date(2026, 9, 30)), date(2026, 6, 30))
        self.assertEqual(sf.trimestrul_dinainte(date(2026, 11, 16)), date(2026, 9, 30))
        self.assertEqual(sf.trimestrul_dinainte(date(2026, 1, 31)), date(2025, 12, 31))

    def test_luna_stiuta_si_luna_lipsa(self):
        s = {"2025-08": 1.0, "2025-09": 2.0, "2025-11": 4.0}
        self.assertEqual(sf.lunar_stiut(s, date(2025, 10, 31)), 2.0)    # octombrie nu se știe la 31.10
        self.assertEqual(sf.lunar_stiut(s, date(2025, 11, 30)), 2.0)    # octombrie lipsește: rămâne septembrie
        self.assertEqual(sf.lunar_stiut(s, date(2025, 12, 31)), 4.0)

    def test_inflatia_americana_sare_luna_nepublicata(self):
        cpi = {"2024-09": 100.0, "2024-10": 101.0, "2025-09": 103.0}
        self.assertAlmostEqual(sf.inflatie_sua(cpi, date(2025, 11, 30)), 3.0)

    def test_pib_dupa_45_de_zile(self):
        s = {"2026-T2": 1.5, "2026-T3": 0.3}
        self.assertEqual(sf.pib_stiut(s, date(2026, 11, 13)), 1.5)   # 30.09 + 45 = 14.11
        self.assertEqual(sf.pib_stiut(s, date(2026, 11, 14)), 0.3)

    def test_macro_pe_cazuri_de_mana(self):
        sm = {"bnr": {"2026-01-01": 6.5, "2026-08-05": 6.0}, "bce": {"2026-01-01": 2.0}, "fed": {"2026-01-01": 4.0},
              "inflatie": {"2026-06": 8.0, "2026-07": 7.0}, "pib": {"2026-T1": 4.5},
              "sp500": {"2026-06-30": 100.0, "2026-08-31": 110.0}, "cpi_sua": {"2025-07": 100.0, "2026-07": 104.0},
              "brent": {"2026-06-30": 80.0, "2026-08-31": 90.0}, "vix": {"2026-08-31": 30.0}}
        curs = lambda z: 5.0 if z < date(2026, 7, 1) else 5.1
        m = {sf.MACRO[k]: v[0] for k, v in sf.macro_la(sm, curs, date(2026, 8, 31)).items()}
        # BNR −0,50: +2; inflația iulie 7,0 față de iunie 8,0, −1: +2; PIB 4,5%: +2;
        # S&P +10% − 4%/4 = +9%: +2; BCE, Fed neschimbate: 0; leul pierde ~1,96%: −1; Brent +12,5%: −1; VIX 30: −1
        self.assertEqual(m, {"bnr": 2, "inflatie": 2, "pib": 2, "sp500": 2, "bce": 0, "fed": 0, "curs": -1,
                             "brent": -1, "vix": -1})


class Probabilitatea(unittest.TestCase):
    def test_numai_perechile_incheiate_si_reperul_sub_30(self):
        z0 = date(2020, 1, 31)
        luni = jp.sfarsituri_de_luna(z0, date(2022, 12, 31))
        rez, cazuri = {}, {}
        for i, z in enumerate(luni):
            for k in range(3):
                s = f"T{k}"
                rez[("E6", s, z)] = (k == 0)
                cazuri[(s, z)] = sf.Caz(s, z, {nr: (3 if k == 0 else 0) for nr, *_ in sf.RANDURI}, {})
        pr = sf.forecast(cazuri, rez, lambda c: c.verdicte()["fundamental"])
        # prima lună cu 30 de perechi „favorabile” încheiate (T0, una pe lună): a 30-a pereche se încheie la Z+6 luni
        z_ok = jp._luni_inapoi(luni[29], -6)
        for (ev, s, z), (p, f, r) in pr.items():
            if s != "T0":
                continue
            if z < z_ok:
                self.assertEqual(p, f)              # sub 30: reperul
            else:
                self.assertEqual(p, 1.0)            # numai T0 e „favorabil”, și i s-a întâmplat mereu

    def test_criteriile(self):
        bun = {"n": 400, "castig": 0.01, sf.FAV: (60, 100), sf.NEF: (30, 100)}
        self.assertTrue(all(ok for _, ok in sf.criterii(bun, [bun, bun], 10)))
        invers = dict(bun, **{sf.FAV: (30, 100), sf.NEF: (60, 100)})
        self.assertEqual([ok for _, ok in sf.criterii(bun, [bun, invers], 10)], [True, False, True])
        self.assertFalse(sf.criterii(bun, [bun, bun], 7)[2][1])


class LaDataLor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d, cls.sm, cls.ctx, curs = sf.incarca()
        cls.curs = staticmethod(curs)

    def test_raportul_anual_din_ziua_publicarii(self):
        zi = publicare.ziua(self.ctx.zile_pub, "TGN", 2024, self.ctx.fisiere)
        c0, c1 = sf._avere(self.ctx, "TGN", zi - timedelta(days=1)), sf._avere(self.ctx, "TGN", zi)
        self.assertEqual(c0, self.ctx.cifre[("TGN", 2023)])
        self.assertEqual(c1, self.ctx.cifre[("TGN", 2024)])

    def test_datele_taiate_la_zi_dau_aceleasi_puncte(self):
        rnd = random.Random(7)
        titluri = ["TGN", "SNP", "SNG", "TEL", "EL", "M", "SNN", "TLV", "BRD", "TRP", "ONE", "AQ"]
        luni = jp.sfarsituri_de_luna(date(2019, 1, 1), date(2026, 10, 31))
        for s in titluri:
            z = rnd.choice(luni)
            tot = sf.fundamental_la(self.ctx, s, z)
            iso = z.isoformat()
            zile_pub = self.ctx.zile_pub
            cifre = {k: v for k, v in self.ctx.cifre.items()
                     if publicare.ziua(zile_pub, k[0], k[1], self.ctx.fisiere) <= z}
            zile_sem = {x: {a: d for a, d in v.items() if d <= z} for x, v in self.ctx.zile_sem.items()}
            taiat = sf.Context({k: [x for x in v if x.data <= z] for k, v in self.ctx.brute.items()}, self.ctx.numere,
                               cifre, zile_pub, self.ctx.fisiere, self.ctx.sem, zile_sem,
                               {k: [p for p in v if p.data_ex <= z] for k, v in self.ctx.plati.items()},
                               {k: v for k, v in self.ctx.titluri_10.items() if k < iso[:7]})
            self.assertEqual(sf.fundamental_la(taiat, s, z), tot, f"{s} {z}")
            def stiut(x):               # zi: până la Z; lună: înaintea lunii lui Z; trimestru: încheiat până la Z
                if "-T" in x:
                    a, t = x.split("-T")
                    return (int(a), 3 * int(t)) < (z.year, z.month) or (int(a), 3 * int(t)) == (z.year, z.month)
                return x <= iso if len(x) == 10 else x < iso[:7]
            sm = {k: {x: y for x, y in v.items() if stiut(x)} for k, v in self.sm.items()}
            self.assertEqual(sf.macro_la(sm, self.curs, z, s), sf.macro_la(self.sm, self.curs, z, s), f"{s} {z}")

    def test_tgn_pe_un_caz_socotit(self):
        # TGN la 30.06.2025: fiecare rând refăcut din cifrele lui, pe drumul de mână
        from mymoneylab import exercitiu_valoare_actiuni as ev, fundamental_scor as fs, profit_12_luni as p12
        z, c = date(2025, 6, 30), self.ctx
        cap = ev.capitalizare(c.brute["TGN"], c.numere, "TGN", z)
        pr = p12.la(c.cifre, c.zile_pub, c.fisiere, c.sem, c.zile_sem, "TGN", z)[1]
        pr0 = p12.la(c.cifre, c.zile_pub, c.fisiere, c.sem, c.zile_sem, "TGN", date(2024, 6, 30))[1]
        av = ev.cifre_la(c.cifre, c.zile_pub, c.fisiere, "TGN", z)[1]
        y10 = c.titluri_10["2025-05"]
        f = sf.fundamental_la(c, "TGN", z)
        self.assertEqual(f[1], fs.crestere(float(pr / pr0 - 1) * 100, 3))
        ep = float(pr / cap) * 100 / y10
        self.assertEqual(f[13], 3 if ep >= 1.25 else 2 if ep >= 1 else 1 if ep >= 0.85 else 0 if ep >= 0.65
                         else -1 if ep >= 0.5 else -2 if ep >= 0.35 else -3)
        roe = float(pr / av.capitaluri) * 100 - y10
        self.assertEqual(f[28], 2 if roe >= 5 else 1 if roe >= 2 else 0 if roe >= 0 else -1 if roe > -3 else -2)
        div = sum(p.dividend for p in c.plati["TGN"] if date(2024, 6, 30) < p.data_ex <= z)
        pret = next(x for x in reversed(c.brute["TGN"]) if x.data <= z and x.inchidere).inchidere
        dy = float(div / pret) * 100 / y10
        self.assertEqual(f[25], 2 if dy >= 1.25 else 1 if dy >= 1 else 0 if dy >= 0.5 else -1 if dy >= 0.25 else -2)
        self.assertIsInstance(div, Decimal)


class PePagina(unittest.TestCase):
    def test_mentiunea_probei_langa_scorul_fundamental(self):
        from mymoneylab import pagina
        t = pagina.tabel_fundamental("TGN")
        self.assertIn(pagina._e(pagina.PROBA_SCOR_FINAL[1]), t)
        self.assertLess(t.index("n-a trecut"), t.index("<table"))      # deasupra tabelului rândurilor


if __name__ == "__main__":
    unittest.main()
