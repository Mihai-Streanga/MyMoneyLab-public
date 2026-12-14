"""Averea netă și profitul DIGI și PE din rapoartele anuale (`fundamentale_grupuri.py`), pe texte sintetice."""
import unittest
from datetime import date
from decimal import Decimal

from mymoneylab import fundamentale_grupuri as g
from mymoneylab.fundamentale_mf import Cifre

BILANT = ("DIGI COMMUNICATIONS N.V.\nCONSOLIDATED STATEMENT OF FINANCIAL POSITION\nAS AT 31 DECEMBER 2021\n"
          "(all amounts are in thousand EUR, unless specified otherwise)\nRetained earnings\n242,390\n199,029\n"
          "Equity attributable to equity\nholders of the parent\n217,286\n164,670\n154,813\nNon-controlling interest\n"
          "14.2\n11,595\n")
CONT = ("DIGI COMMUNICATIONS N.V.\nCONSOLIDATED STATEMENT OF PROFIT OR LOSS\nFOR THE YEAR ENDED 31 DECEMBER 2025\n"
        "(all amounts are in thousand EUR, unless specified otherwise)\nAttributable to non-controlling interests\n"
        "4,964\n35,259 *\nAttributable to owners (profit/(loss))\n(81,718)\n386,531 *\nAttributable to\n")


class Citire(unittest.TestCase):
    def test_eticheta_rupta_pe_doua_linii(self):
        self.assertEqual(g.citeste_pagina(BILANT, g._EQ_PARENT, 0, 1, g.MII, 2021),
                         (Decimal("217286000"), Decimal("164670000")))

    def test_pierdere_in_paranteza_si_steluta(self):
        self.assertEqual(g.citeste_pagina(CONT, r"Attributable to owners \(profit/\(loss\)\)", 0, 1, g.MII, 2025),
                         (Decimal("-81718000"), Decimal("386531000")))

    def test_coloane_continue_intrerupte_total(self):
        t = ("DIGI\nConsolidated Statement of profit or loss\nfor the year ended as at 31 December 2017\n"
             "(all amounts are in thousand EUR, unless specified otherwise)\nProfit / (Loss) attributable to:\n"
             "Equity holders of the parent\n58,268\n-\n58,268\n13,434\n(648)\n12,786\nNon-controlling interest\n")
        self.assertEqual(g.citeste_pagina(t, g._PR_PARENT, 2, 5, g.MII, 2017),
                         (Decimal("58268000"), Decimal("12786000")))

    def test_milioane(self):
        t = ("WWW.PREMIERENERGYGROUP.RO I Annual Report 2025\n25\n2025\n2024\nNote\nMEUR\nMEUR\nEQUITY\n"
             "Equity attributable to owners of the Company\n551\n478\nNon-controlling interests\n")
        self.assertEqual(g.citeste_pagina(t, g._EQ_OWNERS, 0, 1, g.MILIOANE, 2025),
                         (Decimal("551000000"), Decimal("478000000")))

    def test_anul_sau_unitatea_lipsa_opreste(self):
        with self.assertRaisesRegex(ValueError, "anul 2020"):
            g.citeste_pagina(BILANT, g._EQ_PARENT, 0, 1, g.MII, 2020)
        with self.assertRaisesRegex(ValueError, "unitatea"):
            g.citeste_pagina(BILANT, g._EQ_PARENT, 0, 1, g.MILIOANE, 2021)

    def test_prea_putine_cifre_opreste(self):
        with self.assertRaisesRegex(ValueError, "cel puțin 6"):
            g.citeste_pagina(BILANT, g._EQ_PARENT, 0, 5, g.MII, 2021)


class Gardieni(unittest.TestCase):
    def test_esef_scale_si_semn(self):
        x = ('<ix:nonFraction contextRef="c1" name="ifrs-full:EquityAttributableToOwnersOfParent" scale="3">971,493'
             '</ix:nonFraction><ix:nonFraction name="ifrs-full:EquityAttributableToOwnersOfParent" scale="3">'
             '1,041,014</ix:nonFraction><ix:nonFraction name="ifrs-full:ProfitLossAttributableToOwnersOfParent" '
             'scale="3" sign="-">81,718</ix:nonFraction><ix:nonFraction name="ifrs-full:'
             'ProfitLossAttributableToOwnersOfParent" scale="3">386,531</ix:nonFraction>')
        e = g.esef(x)
        c = Cifre(Decimal("971493000"), Decimal("-81718000"), Decimal("1041014000"), Decimal("386531000"))
        self.assertEqual(g.verifica_esef(c, e, "DIGI 2025"), 4)
        with self.assertRaisesRegex(ValueError, "ESEF"):
            g.verifica_esef(Cifre(c.capitaluri, Decimal("81718000"), c.capitaluri_inainte, c.profit_inainte), e, "x")

    def test_an_cu_an_la_precizia_grosiera(self):
        # PE: 2024 în mii (22,453 milioane), 2025 în milioane: 478 față de 477,889 e aceeași cifră, 23 față de 22,453 nu
        c = {("PE", 2024): Cifre(Decimal("477889000"), Decimal("22453000")),
             ("PE", 2025): Cifre(Decimal(1), Decimal(1), Decimal("478000000"), Decimal("23000000"))}
        u = {("PE", 2024): g.MII, ("PE", 2025): g.MILIOANE}
        self.assertEqual(g.potrivire_an_cu_an(c, u),
                         (1, [("PE", 2024, "profit", Decimal("22453000"), Decimal("23000000"))]))

    def test_anul_dinaintea_listarii_din_coloana_anterioara(self):
        c = {("DIGI", 2017): Cifre(Decimal(3), Decimal(4), Decimal(1), Decimal(2)),
             ("PE", 2024): Cifre(Decimal(7), Decimal(8), Decimal(5), Decimal(6))}
        t = g.cu_anul_dinainte(c)
        self.assertEqual((t[("DIGI", 2016)].capitaluri, t[("DIGI", 2016)].profit), (Decimal(1), Decimal(2)))
        self.assertEqual((t[("PE", 2023)].capitaluri, t[("PE", 2023)].profit), (Decimal(5), Decimal(6)))

    def test_rapoartele_publicate_dupa_anul_lor(self):
        for (s, a), r in g.RAPOARTE.items():
            self.assertGreater(r.publicat, date(a, 12, 31), (s, a))
        for (s, a), (sursa, ziua) in g.DIN_COLOANA_ANTERIOARA.items():
            self.assertEqual(sursa, (s, a + 1))
            self.assertLess(ziua, g.RAPOARTE[sursa].publicat)


if __name__ == "__main__":
    unittest.main()
