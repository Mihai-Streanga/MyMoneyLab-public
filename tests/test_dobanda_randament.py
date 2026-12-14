"""Zonele 2 și 3: dobânda acumulată și randamentul până la scadență; decontarea T+2.

Cifrele de referință sunt verificate pe R3202A, pe 2 noiembrie 2026 (`docs/Ghid-ordin-Fidelis.md`):
ordinul de probă, 98,00 + 5,14 = 103,14 pe titlu, decontat pe 4.11.2026; randamentul de pe pagina
titlului, brokerul 7,659% la ask (98,20), bvb.ro 7,71% la 98,00. R3202A: emisă 18.02.2026 (istoricul
de pe 10y începe în februarie 2026), cupon 7,25%, scadență 18.02.2032. R2706A: emisă 19.06.2025,
cupon 7,35%, data de referință 10.06.2026 (bvb.ro, „Detalii instrument”).
Calendarul e cel real: 2.11.2026 e luni, 27.11.2026 e vineri.
"""
import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import dobanda, randament, zile_bursa
from mymoneylab.dobanda import Emisiune

R3202A = Emisiune("R3202A", D("7.25"), date(2026, 2, 18), date(2032, 2, 18))
R2706A = Emisiune("R2706A", D("7.35"), date(2025, 6, 19), date(2027, 6, 19),
                  referinte=(date(2026, 6, 10),))


class Decontare(unittest.TestCase):
    def setUp(self):
        self.cal = zile_bursa.incarca()

    def test_ordinul_de_proba(self):
        self.assertEqual(self.cal.decontare(date(2026, 11, 2)), date(2026, 11, 4))

    def test_peste_weekend_si_sarbatori(self):
        # vineri 27.11; 28–29 weekend, 30.11 Sf. Andrei, 1.12 Ziua Națională
        self.assertEqual(self.cal.decontare(date(2026, 11, 27)), date(2026, 12, 3))
        self.assertEqual(self.cal.decontare(date(2026, 4, 9)), date(2026, 4, 15))

    def test_zi_fara_bursa(self):
        with self.assertRaisesRegex(ValueError, "nu e zi de bursă"):
            self.cal.decontare(date(2026, 12, 25))
        with self.assertRaisesRegex(ValueError, "nu e zi de bursă"):
            self.cal.decontare(date(2026, 11, 1))

    def test_anul_lipsa_nu_se_ghiceste(self):
        with self.assertRaisesRegex(ValueError, "o zi din 2028 nu se poate socoti încă: BVB n-a publicat"):
            self.cal.decontare(date(2027, 12, 30))
        with self.assertRaisesRegex(ValueError, "o zi din 2024 nu se poate socoti: zilele în care bursa a fost "
                                                "închisă în 2024 nu sunt în aplicație"):
            self.cal.decontare(date(2024, 11, 4))

    def test_2025_din_copia_paginii_bvb(self):
        """Datoria 21: 2025, din copia arhivei web a paginii BVB, verificat pe API (zilele fără niciun rând)."""
        self.assertEqual(len(self.cal.ani[2025]), 15)
        self.assertEqual(self.cal.decontare(date(2025, 12, 22)), date(2025, 12, 29))   # 24–26.12 închis

    def test_euro_tranzactionarea_pe_zilele_bvb_si_target2(self):
        eur = zile_bursa.incarca(moneda="EUR")
        self.assertTrue(self.cal.lucratoare(date(2026, 4, 3)))          # Vinerea Mare catolică: lei, da
        self.assertFalse(eur.lucratoare(date(2026, 4, 3)))              # euro, nu
        self.assertFalse(eur.lucratoare(date(2026, 4, 10)))             # Vinerea Mare ortodoxă: BVB închisă
        with self.assertRaisesRegex(ValueError, "nu e zi de bursă"):
            eur.decontare(date(2026, 4, 6))

    def test_euro_decontarea_pe_zilele_target2(self):
        """Decontarea în euro trece peste sărbătorile românești (dedus din valoarea tranzacțiilor, `zile_bursa`)."""
        eur = zile_bursa.incarca(moneda="EUR")
        for zi, lei, euro in ((date(2026, 4, 1), date(2026, 4, 3), date(2026, 4, 7)),     # 3, 6.04: TARGET2 închis
                              (date(2026, 4, 9), date(2026, 4, 15), date(2026, 4, 13)),    # 10, 13.04: numai BVB
                              (date(2026, 1, 5), date(2026, 1, 9), date(2026, 1, 7)),
                              (date(2026, 5, 29), date(2026, 6, 3), date(2026, 6, 2)),
                              (date(2026, 11, 27), date(2026, 12, 3), date(2026, 12, 1))):
            with self.subTest(zi):
                self.assertEqual(self.cal.decontare(zi), lei)
                self.assertEqual(eur.decontare(zi), euro)

    def test_alta_moneda_se_refuza(self):
        with self.assertRaises(ValueError):
            zile_bursa.incarca(moneda="USD")

    def test_fisier_cu_zi_din_alt_an(self):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "zile.json"
            cale.write_text(json.dumps({"sursa": "x", "citit": "y", "ani": {"2026": ["2027-01-01"]}}),
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "alt an"):
                zile_bursa.incarca(cale)


class Dobanda(unittest.TestCase):
    def test_ordinul_de_proba(self):
        d = dobanda.dobanda_acumulata(R3202A, date(2026, 11, 4))
        self.assertEqual(d, D("7.25") * 259 / 365)
        self.assertEqual(round(d, 5), D("5.14452"))
        self.assertEqual(D(98) + round(d, 2), D("103.14"))

    def test_de_la_ultimul_cupon(self):
        # R2706A: cuponul din 19.06.2026 plătit; pe 4.11.2026, 138 de zile
        self.assertEqual(dobanda.dobanda_acumulata(R2706A, date(2026, 11, 4)), D("7.35") * 138 / 365)
        self.assertEqual(dobanda.dobanda_acumulata(R2706A, date(2026, 6, 19)), 0)

    def test_fara_cupon_dupa_data_de_referinta(self):
        self.assertEqual(dobanda.dobanda_acumulata(R2706A, date(2026, 6, 10)), D("7.35") * 356 / 365)
        self.assertEqual(dobanda.dobanda_acumulata(R2706A, date(2026, 6, 11)), -D("7.35") * 8 / 365)

    def test_fara_data_de_referinta_nu_se_ghiceste(self):
        self.assertGreater(dobanda.dobanda_acumulata(R3202A, date(2027, 1, 19)), 0)
        with self.assertRaisesRegex(ValueError, "trebuie data de referință"):
            dobanda.dobanda_acumulata(R3202A, date(2027, 1, 20))

    def test_perioada_cu_29_februarie_se_imparte_la_366(self):
        # datoria 18: actual/actual, verificat pe API (R2612A, R2509A, R2704A; docstring-ul lui `dobanda`)
        self.assertEqual(dobanda.perioada(R3202A, date(2027, 11, 4)).zile, 365)
        self.assertEqual(dobanda.dobanda_acumulata(R3202A, date(2027, 11, 4)), D("7.25") * 259 / 365)
        self.assertEqual(dobanda.perioada(R3202A, date(2028, 3, 1)).zile, 366)
        self.assertEqual(dobanda.dobanda_acumulata(R3202A, date(2028, 3, 1)), D("7.25") * 12 / 366)
        # pe toată perioada, și înainte de 29 februarie; perioada dinainte, 18.02.2027–18.02.2028, are 365
        self.assertEqual(dobanda.dobanda_acumulata(R3202A, date(2028, 2, 25)), D("7.25") * 7 / 366)
        self.assertEqual(dobanda.dobanda_acumulata(R3202A, date(2028, 1, 11)), D("7.25") * 327 / 365)

    def test_366_pe_cifrele_din_api(self):
        # datoria 18: dobânda dedusă din DailyValues și Trades (API brokerului), la ban; 365 ar da altă cifră
        la_ban = lambda x: x.quantize(D("0.01"), rounding="ROUND_HALF_UP")
        cazuri = [(Emisiune("R2612A", D("7.25"), date(2023, 12, 20), date(2026, 12, 20)), date(2024, 11, 4), "6.34", "6.36"),
                  (Emisiune("R2509A", D("8"), date(2023, 9, 21), date(2025, 9, 21)), date(2023, 11, 27), "1.46", "1.47"),
                  (Emisiune("R2704A", D("6.85"), date(2024, 4, 22), date(2027, 4, 22)), date(2024, 12, 3), "4.22", None)]
        for e, decontare, observat, cu_365 in cazuri:
            with self.subTest(e.simbol):
                x = dobanda.dobanda_acumulata(e, decontare)
                self.assertEqual(la_ban(x), D(observat))
                if cu_365:
                    p = dobanda.perioada(e, decontare)
                    self.assertEqual(p.zile, 366)
                    self.assertEqual(la_ban(x * 366 / 365), D(cu_365))

    def test_in_afara_vietii_titlului(self):
        for zi in (date(2026, 2, 17), date(2032, 2, 18)):
            with self.assertRaisesRegex(ValueError, "nu e între emisiune"):
                dobanda.dobanda_acumulata(R3202A, zi)

    def test_cupoanele(self):
        self.assertEqual(R3202A.cupoane()[0], date(2027, 2, 18))
        self.assertEqual(len(R3202A.cupoane()), 6)
        with self.assertRaisesRegex(ValueError, "nu cade la o aniversare"):
            Emisiune("X", D(7), date(2026, 2, 18), date(2032, 2, 19)).cupoane()
        with self.assertRaises(TypeError):
            Emisiune("X", 7.25, date(2026, 2, 18), date(2032, 2, 18))


class Randament(unittest.TestCase):
    DECONTARE = date(2026, 11, 4)

    def test_broker_la_ask(self):
        self.assertEqual(round(randament.randament(R3202A, D("98.20"), self.DECONTARE), 4), D("7.6591"))

    def test_bvb_la_ultimul_pret(self):
        self.assertEqual(round(randament.randament(R3202A, D("98.00"), self.DECONTARE), 4), D("7.7070"))

    def test_pretul_din_randament(self):
        y = randament.randament(R3202A, D("98.20"), self.DECONTARE)
        self.assertEqual(round(randament.pret_net(R3202A, y, self.DECONTARE), 8), D("98.20"))

    def test_la_par_pe_ziua_cuponului(self):
        # pe ziua emisiunii, la 100, randamentul e chiar cuponul, dacă nicio perioadă nu are 366 de zile
        self.assertEqual(round(randament.randament(R2706A, D(100), date(2025, 6, 19)), 8), D("7.35"))
        # R3202A trece prin 29.02.2028: pe ACT/365, ziua în plus coboară randamentul sub cupon
        self.assertLess(randament.randament(R3202A, D(100), date(2026, 2, 18)), D("7.25"))

    def test_fara_cupon_fluxurile_sar_cuponul(self):
        zi = date(2026, 6, 11)
        self.assertEqual(randament.fluxuri(R2706A, zi), [(date(2027, 6, 19), D("107.35"))])
        y = randament.randament(R2706A, D(100), zi)
        brut = D(100) - D("7.35") * 8 / 365
        self.assertAlmostEqual(float(y), ((107.35 / float(brut)) ** (365 / 373) - 1) * 100, places=8)

    def test_pretul_nu_e_float(self):
        with self.assertRaises(TypeError):
            randament.randament(R3202A, 98.2, self.DECONTARE)

    def test_pret_absurd(self):
        with self.assertRaisesRegex(ValueError, "iese din"):
            randament.randament(R3202A, D(5), self.DECONTARE)


if __name__ == "__main__":
    unittest.main()
