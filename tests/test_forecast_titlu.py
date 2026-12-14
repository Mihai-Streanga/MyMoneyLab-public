"""„Acum” al forecasturilor tehnice pe un titlu (`forecast_titlu`): regulile planurilor T1–T4, refăcute pe serii
făcute de mână, unde rezultatul se știe dinainte."""
import math
import unittest
from datetime import date, timedelta
from statistics import NormalDist

from mymoneylab import forecast_titlu as ft, tehnic


def serie(tr: list, h: list | None = None) -> tehnic.Serie:
    zile, z = [], date(2015, 1, 1)
    while len(zile) < len(tr):
        if z.weekday() < 5:
            zile.append(z)
        z += timedelta(days=1)
    return tehnic.Serie("X", zile, list(tr), h or [x * 1.01 for x in tr], [x * 0.99 for x in tr], list(tr), list(tr),
                        [1000.0] * len(tr))


class Sansa(unittest.TestCase):
    def test_reflexia(self):
        # 2 × (1 − Φ(ln(ținta/preț) / (σ√T))), cel mult 1
        p = ft.sansa(110, 100, 0.02, 20)
        self.assertAlmostEqual(p, 2 * (1 - NormalDist().cdf(math.log(1.1) / (0.02 * math.sqrt(20)))))
        self.assertEqual(ft.sansa(100, 100, 0.02, 20), 1.0)
        self.assertGreater(ft.sansa(110, 100, 0.02, 60), p)          # mai mult timp, mai multă șansă


class Interval(unittest.TestCase):
    def test_interval_simetric_in_logaritm(self):
        tr = [100 * math.exp(0.01 * ((-1) ** i)) for i in range(400)]   # sus-jos, fără tendință
        s = serie(tr)
        b = ft.t2(s)
        self.assertAlmostEqual(math.log(b.sus / b.pret), -math.log(b.jos / b.pret))
        self.assertAlmostEqual(math.log(b.sus / b.pret), ft.Z80 * ft.sigma(tr) * math.sqrt(20))
        self.assertIsNone(b.reper_jos)                                  # sub 2 ani de istoric, fără reper
        self.assertIsNone(ft.t2(serie(tr[:200])))                       # sub un an, nimic


class Starea(unittest.TestCase):
    def test_varful(self):
        sus = [100 + i * 0.1 for i in range(300)]
        self.assertEqual(ft.t1(serie(sus)).varf, "la vârf")
        jos = sus + [sus[-1] * 0.6] * 5
        self.assertEqual(ft.t1(serie(jos)).varf, "departe de vârf")
        self.assertEqual(ft.t1(serie(sus + [sus[-1] * 0.85] * 5)).varf, "sub vârf")

    def test_agitatia_cere_24_de_luni(self):
        self.assertIsNone(ft.t1(serie([100 + math.sin(i) for i in range(300)])).agitatie)


class Tinta(unittest.TestCase):
    def test_fara_tinta_peste_pret(self):
        s = serie([100 * (1.001 ** i) for i in range(400)])
        self.assertIsNone(ft.t3(s, s.c[-1] * 0.9))
        t = ft.t3(s, s.c[-1] * 1.1)
        self.assertEqual(set(t.sanse), {20, 60})
        self.assertEqual(t.reper, {})                                   # sub 2 ani de istoric


if __name__ == "__main__":
    unittest.main()


class DividendulUrmator(unittest.TestCase):
    """F3 „acum” (autorul, 21.11.2026): profitul pe 12 luni × partea mediană dată ca dividend în ultimii 3 ani /
    acțiuni; cifrele, inventate, ca să se poată reface de mână."""
    CIFRE = {"actiuni": {"bucati": 100_000_000},
             "istoric": {"ani": {"2022": {"profit": 50.0}, "2023": {"profit": 100.0}, "2024": {"profit": 200.0},
                                 "2025": {"profit": 100.0}}},
             "perioade": {"despre": "…", "2025-09-30": {"luni": 9, "profit": 60_000_000},
                          "2025-12-31": {"luni": 12, "profit": 100_000_000},
                          "2026-09-30": {"luni": 9, "profit": 80_000_000}}}
    PLATI = [{"simbol": "XYZ", "an": 2023, "dividend": "0.50"},          # 50 mil. din 100: 50%
             {"simbol": "XYZ", "an": 2024, "dividend": "0.20"},          # 20 + 20 din 200: 20%, două plăți
             {"simbol": "XYZ", "an": 2024, "dividend": "0.20"},
             {"simbol": "ALT", "an": 2025, "dividend": "9"}]             # 2025, fără plată: 0%

    def test_regula_pe_douasprezece_luni(self):
        f = ft.f3("XYZ", self.CIFRE, self.PLATI, companie={})
        self.assertEqual(f.profit12, 120_000_000)                         # 100 + 80 − 60
        self.assertEqual([a for a, _ in f.ani], [2023, 2024, 2025])
        self.assertAlmostEqual(f.distribuire, 0.20)                       # mediana lui 50%, 20%, 0%
        self.assertAlmostEqual(f.estimare, 0.24)                          # 120 mil. × 20% / 100 mil. acțiuni
        self.assertEqual((f.reper, f.reper_an), (0.4, 2024))

    def test_partea_pe_profitul_companiei(self):
        # auditul TGN/SNN, constatarea 1: `istoric` poate fi pe grup; formularul MF al companiei are întâietate,
        # `istoric` rămâne numai pentru anii fără formular (aici 2023): 50%, 40/250 = 16%, 0% → mediana 16%
        f = ft.f3("XYZ", self.CIFRE, self.PLATI, companie={2024: 250_000_000.0, 2025: 80_000_000.0})
        self.assertEqual([a for a, _ in f.ani], [2023, 2024, 2025])
        self.assertAlmostEqual(f.ani[0][1], 0.50)
        self.assertAlmostEqual(f.distribuire, 0.16)
        self.assertAlmostEqual(f.estimare, 0.192)                         # 120 mil. × 16% / 100 mil. acțiuni

    def test_tgn_pe_compania_singura(self):
        # cifrele reale (formularele MF: 168,4; 392,0; 788,2 mil.): 39,1% / 51,9% / 50,9%, nu 32,9 / 50,3 / 46,8 (grupul)
        f = ft.f3("TGN")
        if f is None:
            self.skipTest("fără fișierul TGN")
        rate = {a: round(r * 100, 1) for a, r in f.ani}
        for an, parte in ((2024, 51.9), (2025, 50.9)):                   # 2023 iese din fereastră în 2027
            self.assertEqual(rate.get(an, parte), parte)

    def test_holdingul_pe_grup(self):
        # EL (rândul 26 „al grupului”): partea dată ca dividend, pe profitul grupului (5,2% / 12,8% / 8,2%), nu pe al
        # companiei singure, care e aproape numai dividendele filialelor (ar da 3,74 lei, față de 0,29 pe 2025)
        f = ft.f3("EL")
        if f is None:
            self.skipTest("fără fișierul EL")
        rate = {a: round(r * 100, 1) for a, r in f.ani}
        for an, parte in ((2024, 12.8), (2025, 8.2)):
            self.assertEqual(rate.get(an, parte), parte)
        self.assertLess(f.estimare, 2 * f.reper)

    def test_fara_fisier(self):
        self.assertIsNone(ft.f3("XYZ", {}, self.PLATI))
