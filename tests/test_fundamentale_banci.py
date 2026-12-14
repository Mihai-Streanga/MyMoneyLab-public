"""Averea netă și profitul băncilor din rapoartele anuale (`fundamentale_banci.py`), pe texte sintetice."""
import unittest
from decimal import Decimal

from mymoneylab import fundamentale_banci as b

TITLU = "Banca Transilvania S.A.\n \n4\nSituația consolidată și individuală a poziției financiare\nLa 31 decembrie\n"
BILANT = TITLU + ("Note\nGrup\nBanca\n2025\n2024\n2025\n2024\nTotal capitaluri proprii\n \n23.297.791\n17.436.573\n"
                  "20.092.025\n14.219.105\nTotal datorii și capitaluri proprii\n")
CONT = ("Banca Transilvania S.A.\n3\nSituația consolidată și individuală a profitului sau pierderii\n"
        "Exercițiul financiar încheiat la 31 decembrie\nGrup\nBanca\n2025\n2024\n2025\n2024\n"
        "Profitul net al exercițiului financiar\n4.660.721\n4.730.524\n4.095.290\n3.531.678\nAtribuibil\n")
CUPRINS = "CUPRINS\nSituația poziției financiare\n2\nSituația profitului sau pierderii\n3\n"


class Citire(unittest.TestCase):
    def test_tlv_patru_coloane(self):
        c, p = b.din_pagini([CUPRINS, CONT, BILANT], "TLV", 2025)
        self.assertEqual((c.capitaluri, c.profit), (Decimal("20092025000"), Decimal("4095290000")))
        self.assertEqual((c.capitaluri_inainte, c.profit_inainte), (Decimal("14219105000"), Decimal("3531678000")))
        self.assertEqual(p, {"profit": 2, "capitaluri": 3})

    def test_brd_retratat_sase_coloane_si_paranteze(self):
        bil = ("BRD – Groupe Société Générale S.A.\nSITUATIA CONSOLIDATA SI INDIVIDUALA A POZITIEI FINANCIARE\n"
               "la 31 decembrie 2024\n(Sume in mii lei)\nNote\n31 decembrie\n2024\n31 decembrie\n2023\n"
               "Total capitaluri proprii\n9,451,462\n8,862,006\n6,959,766\n9,023,941\n8,465,023\n6,577,036\nX\n")
        cont = ("BRD – Groupe Société Générale S.A.\nSITUATIA CONSOLIDATA SI INDIVIDUALA A PROFITULUI SAU PIERDERII\n"
                "pentru anul incheiat la 31 decembrie 2024\nNote\n2024\n2023\n2024\n2023\n"
                "Profitul net al perioadei financiare\n1,523,776\n1,655,829\n(1,474,824)\n1,634,180\nX\n")
        c, _ = b.din_pagini([bil, cont], "BRD", 2024)
        self.assertEqual((c.capitaluri, c.capitaluri_inainte), (Decimal("9023941000"), Decimal("8465023000")))
        self.assertEqual(c.profit, Decimal("-1474824000"))

    def test_bilant_imagine_din_modificarile_capitalurilor(self):
        # BRD 2016 și 2025: pagina bilanțului fără text; secțiunea „Banca”, ultima cifră a rândului
        mod = ("BRD – Groupe Société Générale S.A.\nSITUATIA CONSOLIDATA SI INDIVIDUALA A MODIFICARILOR CAPITALURILOR\n"
               "PROPRII\nGrup\n31 decembrie 2015\n1\n6,257,443\n31 decembrie 2016\n2\n6,673,833\nBanca\n"
               "31 decembrie 2015\n2,515,622\n5,981,189\nProfit, net\n728,281\n31 decembrie 2016\n2,515,622\n"
               "(4,650)\n6,367,183\nX\n")
        cont = CONT.replace("2025", "2016").replace("2024", "2015")
        c, p = b.din_pagini(["", cont, mod], "BRD", 2016)
        self.assertEqual((c.capitaluri, c.capitaluri_inainte), (Decimal("6367183000"), Decimal("5981189000")))
        self.assertEqual(p["capitaluri"], 3)

    def test_anul_din_cap_diferit_opreste(self):
        with self.assertRaisesRegex(ValueError, "anul 2025"):
            b.din_pagini([CONT, BILANT], "TLV", 2024)

    def test_numar_de_cifre_neasteptat_opreste(self):
        with self.assertRaisesRegex(ValueError, "nu 4 sau 6"):
            b.din_pagini([CONT.replace("3.531.678\n", "")], "TLV", 2025)


class Gardieni(unittest.TestCase):
    def test_an_cu_an(self):
        from mymoneylab.fundamentale_mf import Cifre
        c = {("TLV", 2024): Cifre(Decimal(10), Decimal(1)), ("TLV", 2025): Cifre(Decimal(20), Decimal(2),
                                                                                 Decimal(10), Decimal(5))}
        self.assertEqual(b.potrivire_an_cu_an(c), (1, [("TLV", 2024, "profit", Decimal(1), Decimal(5))]))

    def test_tabel_bvb(self):
        html = ('<table id="gvRapFinAnuale"><thead><tr><th>&nbsp;</th><th>2025</th><th>2024</th></tr></thead>'
                '<tbody><tr><td>Rezultat net </td><td>4.095.289.539</td><td>3.531.677.658</td></tr>'
                '<tr><td>Total capitaluri proprii</td><td>20.092.025.331</td><td>&nbsp;</td></tr></tbody></table>')
        t = b.tabel_text(html)
        self.assertEqual(t, {2025: {"profit": Decimal("4095289539"), "capitaluri": Decimal("20092025331")},
                             2024: {"profit": Decimal("3531677658")}})
        from mymoneylab.fundamentale_mf import Cifre
        cifre = {("TLV", 2025): Cifre(Decimal("20092025000"), Decimal("4095290000")),
                 ("TLV", 2024): Cifre(Decimal(0), Decimal("3531678000"))}
        self.assertEqual(b.verifica_tabel(cifre, {"TLV": t}), 3)
        cifre[("TLV", 2024)] = Cifre(Decimal(0), Decimal("3531679000"))
        with self.assertRaises(ValueError):
            b.verifica_tabel(cifre, {"TLV": t})


if __name__ == "__main__":
    unittest.main()
