"""Istoricul dividendelor de pe bvb.ro și seria cu dividendele reinvestite (`dividende_bvb.py`)."""
import unittest
from datetime import date
from decimal import Decimal

from mymoneylab import dividende_bvb as d
from mymoneylab.istoric_actiuni import Zi

# cele trei forme ale tabelului: copiile până în 2019, cele din 2020–2023 și pagina în română
VECHE = """<table id="gv"><tr><th>Symbol / ISIN</th><th>Company</th><th>Year</th><th>Ex-dividend Date</th>
<th>Dividends Total</th><th>Dividend</th><th></th></tr>
<tr><td><a><strong>TLV</strong></a><p>ROTLVAACNOR1</p></td><td>BANCA TRANSILVANIA</td><td>2016</td><td>8/3/2017</td>
<td>200,000,000.00</td><td>0.0601</td><td>details</td></tr>
<tr><td>XYZ ROXYZ</td><td>X</td><td>2012</td><td></td><td>1,000.00</td><td>0.10</td><td></td></tr></table>"""
NOUA = """<table id="gv"><tr><th>Symbol / ISIN</th><th>Company</th><th>Dividend</th><th>DIVY</th>
<th>Ex-dividend Date</th><th>Payment date</th><th>Year</th></tr>
<tr><td>TLV ROTLVAACNOR1</td><td>BANCA TRANSILVANIA</td><td>0.060065</td><td></td><td>8/3/2017</td><td>8/24/2017</td>
<td>2016</td></tr></table>"""
ROMANA = """<table id="gv"><tr><th>Simbol / ISIN</th><th>Societate</th><th>Dividend</th><th>DIVY</th>
<th>Data ex dividend</th><th>Data platii</th><th>An</th></tr>
<tr><td>H2O RO4Q0Z5RO1B6</td><td>HIDROELECTRICA</td><td>7,348365</td><td>5,12</td><td>03.06.2026</td><td>25.06.2026</td>
<td>2025</td></tr></table>"""


class Citire(unittest.TestCase):
    def test_trei_forme(self):
        v, lasate = d.citeste_pagina(VECHE)
        self.assertEqual((v, lasate), ([d.Plata("TLV", date(2017, 8, 3), Decimal("0.0601"), 2016)], 1))
        self.assertEqual(d.citeste_pagina(NOUA)[0], [d.Plata("TLV", date(2017, 8, 3), Decimal("0.060065"), 2016)])
        self.assertEqual(d.citeste_pagina(ROMANA)[0], [d.Plata("H2O", date(2026, 6, 3), Decimal("7.348365"), 2025)])

    def test_fara_tabel(self):
        with self.assertRaises(ValueError):
            d.citeste_pagina("<html></html>")


class Unire(unittest.TestCase):
    def test_precizia_si_suma_mai_precisa(self):
        rez = d.uneste({"a": d.citeste_pagina(VECHE)[0], "b": d.citeste_pagina(NOUA)[0]})
        self.assertEqual([p.dividend for p in rez], [Decimal("0.060065")])

    def test_jumatatea_in_sus(self):
        a = [d.Plata("STIB", date(2016, 5, 3), Decimal("0.9411"), 2015)]
        b = [d.Plata("STIB", date(2016, 5, 3), Decimal("0.941050"), 2015)]
        self.assertEqual(d.uneste({"a": a, "b": b})[0].dividend, Decimal("0.941050"))

    def test_sume_diferite_opresc(self):
        a = [d.Plata("TLV", date(2017, 8, 3), Decimal("0.0601"), 2016)]
        b = [d.Plata("TLV", date(2017, 8, 3), Decimal("0.0603"), 2016)]
        with self.assertRaises(ValueError):
            d.uneste({"a": a, "b": b})


def _zi(z, inchidere, ajustata):
    return Zi(date(2026, 6, z), None, None, None, Decimal(inchidere), 0, Decimal(0), 1, Decimal(ajustata))


class Ajustare(unittest.TestCase):
    def test_de_mana(self):
        # H2O: 7,348365 brut, 16% impozit (2026), 1% comision: net 7,348365 × 0,84 × 0,99 = 6,11089033...;
        # reinvestit la închiderea zilei ex: r = 6,11089033 / 171 = 0,0357362...; din 3.06 închiderea ajustată × 1,0357362
        zile = [_zi(2, "177", "88.5"), _zi(3, "171", "85.5"), _zi(4, "171", "85.5")]
        rez, lasate = d.ajusteaza(zile, [d.Plata("H2O", date(2026, 6, 3), Decimal("7.348365"), 2025)])
        self.assertEqual(lasate, [])
        self.assertEqual(rez[0].inchidere_ajustata, Decimal("88.5"))
        self.assertAlmostEqual(float(rez[1].inchidere_ajustata), 85.5 * 1.0357362, places=4)
        self.assertEqual(rez[2].inchidere_ajustata, rez[1].inchidere_ajustata)

    def test_valoarea_in_ziua_ex_e_pretul_plus_dividendul(self):
        # brut 6 lei pe 177: ținut din 2.06, în ziua ex valorează 171 + 6 = 177, deci câștigul zilei e 0
        zile = [_zi(2, "177", "177"), _zi(3, "171", "171")]
        rez, _ = d.ajusteaza(zile, [d.Plata("X", date(2026, 6, 3), Decimal(6), 2025)], d.brut)
        self.assertAlmostEqual(rez[1].inchidere_ajustata / rez[0].inchidere_ajustata, Decimal(1), places=20)

    def test_la_pretul_ex_teoretic_ca_bvb(self):
        # BET-TR: câștigul zilei ex = prețul ex / (închiderea dinainte − dividendul) = 172 / (177 − 6)
        zile = [_zi(2, "177", "177"), _zi(3, "172", "172")]
        rez, _ = d.ajusteaza(zile, [d.Plata("X", date(2026, 6, 3), Decimal(6), 2025)], d.brut, la="teoretic")
        self.assertAlmostEqual(rez[1].inchidere_ajustata / rez[0].inchidere_ajustata, Decimal(172) / 171, places=20)

    def test_split_in_aceeasi_zi(self):
        # 2 acțiuni noi pe una veche în ziua ex (factorul 0,5 → 1) și 1 leu pe acțiunea veche: înainte 100, în ziua ex
        # 2 × 50 + 1 = 101, deci +1%
        zile = [_zi(2, "100", "50"), _zi(3, "50", "50")]
        rez, _ = d.ajusteaza(zile, [d.Plata("X", date(2026, 6, 3), Decimal(1), 2025)], d.brut)
        self.assertEqual(rez[1].inchidere_ajustata / rez[0].inchidere_ajustata, Decimal("1.01"))

    def test_doua_plati_in_aceeasi_zi_se_aduna(self):
        zile = [_zi(2, "100", "100"), _zi(3, "98", "98")]
        rez, _ = d.ajusteaza(zile, [d.Plata("X", date(2026, 6, 3), Decimal(1), 2025),
                                    d.Plata("X", date(2026, 6, 3), Decimal(1), 2025)], d.brut)
        self.assertEqual(rez[1].inchidere_ajustata, Decimal(100))

    def test_cotele_pe_ani(self):
        p = lambda a: d.Plata("X", date(a, 5, 1), Decimal(100), a - 1)
        self.assertEqual([d.net(p(a)) for a in (2016, 2022, 2023, 2025, 2026)],
                         [Decimal("94.05"), Decimal("94.05"), Decimal("91.08"), Decimal("89.10"), Decimal("83.16")])
        with self.assertRaises(ValueError):
            d.net(p(2027))

    def test_dupa_istoric_si_fara_neajustata(self):
        zile = [_zi(2, "10", "10"), Zi(date(2026, 6, 3), None, None, None, None, None, Decimal(0), 1, Decimal(10)),
                _zi(4, "10", "10")]
        _, lasate = d.ajusteaza(zile, [d.Plata("X", date(2026, 6, 4), Decimal(1), 2025),
                                       d.Plata("X", date(2026, 6, 9), Decimal(1), 2025)])
        self.assertEqual(len(lasate), 2)


class Fisierul(unittest.TestCase):
    def test_plati_cunoscute(self):
        p = d.incarca()
        self.assertIn(d.Plata("SNP", date(2026, 5, 14), Decimal("0.057800"), 2025), p["SNP"])     # = `Symbol.Dividend`
        self.assertIn(d.Plata("FP", date(2023, 9, 7), Decimal("1.722500"), 2023), p["FP"])        # distribuția din 2023


if __name__ == "__main__":
    unittest.main()
