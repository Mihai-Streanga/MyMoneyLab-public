"""Numărul de acțiuni din buletinul lunar BVB (`numar_actiuni.py`), pe texte sintetice."""
import unittest
from datetime import date
from decimal import Decimal

from mymoneylab import numar_actiuni as na
from mymoneylab.istoric_actiuni import Zi


def zi(d, inch, adj):
    return Zi(d, None, None, None, Decimal(inch), None, Decimal(0), 1, Decimal(adj))


class Citire(unittest.TestCase):
    def test_tabelul_companiilor(self):
        tok = na.jetoane(["TLV\nBANCA\nTRANSILVANIA S.A.\n36,9000\n46.035.947.385,00 1.094.806.668,26\n3,74\n"])
        g, n = na.din_jetoane(tok, {"TLV"})
        self.assertEqual(g["TLV"], (Decimal("36.9"), Decimal("46035947385.00"), Decimal("1247586650")))
        self.assertEqual(n, {})

    def test_simbol_rupt_si_cifra_rupta(self):
        tok = na.jetoane(["INFINIT\nY\nINFINITY CAPITAL\nINVESTMENTS\nS.A.\n1,9000\n950.000.000,00\n",
                          "TLV\nBANCA\nTRANSILVANIA S.A.\n2,9000\n10.573.538.596,8\n0\n140.501.096,39\n"])
        g, _ = na.din_jetoane(tok, {"INFINITY", "TLV"})
        self.assertEqual(g["INFINITY"][2], Decimal("500000000"))
        self.assertEqual(g["TLV"][2], Decimal("3646047792"))

    def test_clasamentele_nu_se_iau(self):
        # capitalizarea cu procent; prețul de început și de sfârșit
        tok = na.jetoane(["TLV\n16.771.822.893,00\n6,15 %\nSNG\n", "TLV\n20,6000\n21,0000\n1,94 %\n"])
        self.assertEqual(na.din_jetoane(tok, {"TLV"}), ({}, {}))

    def test_fara_pret_si_neintreg(self):
        tok = na.jetoane(["EBS\nERSTE GROUP\nBANK AG\n-\n87.378.340.000,00\n", "WINE\nPURCARI\n14,3500\n100,00\n"])
        g, n = na.din_jetoane(tok, {"EBS", "WINE"})
        self.assertEqual(g, {})
        self.assertEqual(set(n), {"EBS", "WINE"})

    def test_aceeasi_luna_cifre_diferite_opreste(self):
        tok = na.jetoane(["TLV\nBANCA\n2,0000\n200,00\n", "TLV\nBANCA\n2,0000\n400,00\n"])
        with self.assertRaisesRegex(ValueError, "de două ori"):
            na.din_jetoane(tok, {"TLV"})


class Corectia(unittest.TestCase):
    # M: prețul împărțit la 6 în decembrie, numărul din buletin schimbat abia în februarie
    SERII = {"M": [zi(date(2020, 11, 30), "120", "20"), zi(date(2020, 12, 30), "20", "20"),
                   zi(date(2021, 1, 29), "21", "21"), zi(date(2021, 2, 26), "22", "22")]}
    NUMERE = {(2020, 11): {"M": Decimal(100)}, (2020, 12): {"M": Decimal(100)}, (2021, 1): {"M": Decimal(100)},
              (2021, 2): {"M": Decimal(600)}}

    def test_buletinul_in_urma_factorului(self):
        cor, c = na.corecteaza(self.NUMERE, self.SERII)
        self.assertEqual([cor[k]["M"] for k in sorted(cor)], [100, 600, 600, 600])
        self.assertEqual([x[1] for x in c], ["2020-12", "2021-01"])
        self.assertEqual(na.schimbari(cor, self.SERII), [])

    def test_schimbare_neexplicata(self):
        numere = {(2020, 11): {"M": Decimal(100)}, (2020, 12): {"M": Decimal(97)}}
        s = na.schimbari(numere, {"M": [zi(date(2020, 11, 2), "10", "10")]})
        self.assertEqual([(x[0], x[1], x[4]) for x in s], [("M", "2020-12", Decimal(97))])

    def test_la_o_zi_cu_split_dupa_buletin(self):
        numere = {(2020, 11): {"M": Decimal(100)}}
        self.assertEqual(na.la(numere, "M", date(2020, 12, 31), self.SERII["M"]), Decimal(600))
        self.assertEqual(na.la(numere, "M", date(2020, 12, 31)), Decimal(100))
        self.assertIsNone(na.la(numere, "M", date(2020, 11, 29)))


if __name__ == "__main__":
    unittest.main()
