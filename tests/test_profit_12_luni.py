"""Profitul pe 12 luni „la data lui” și P/E-ul istoric (`docs/Cifre-la-data-lor.md`, „P/E-ul istoric”); date sintetice."""
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import profit_12_luni as p
from mymoneylab.fundamentale_mf import Cifre, anul_semestrului


class ZiuaSemestrului(unittest.TestCase):
    def test_titlurile_si_cel_mai_vechi(self):
        r = [(date(2022, 7, 28), "Raport semestrial S1&#160;2022"),       # entitatea HTML
             (date(2022, 8, 4), "Rezultate financiare semestriale S1 2022"),
             (date(2023, 8, 10), "Raport semestrial la 30.06.2023"),
             (date(2021, 8, 2), "Half-year report 2021"),
             (date(2024, 2, 20), "Raport semestrul II 2023"),             # semestrul II nu
             (date(2020, 8, 1), "Rezultate preliminare S1 2020"),         # preliminar nu
             (date(2019, 6, 30), "Raport semestrial S1 2019"),            # înainte de sfârșitul semestrului nu
             (date(2019, 12, 31), "Raport anual 2019")]
        z = p.zile_semestru(r)
        self.assertEqual({a: x[0] for a, x in z.items()},
                         {2022: date(2022, 7, 28), 2023: date(2023, 8, 10), 2021: date(2021, 8, 2)})

    def test_abrevieri_si_cifra_semestrului(self):
        # titluri reale de pe bvb.ro (ATB, OIL, IMP, TRP, BVB), 12.11.2026
        r = [(date(2022, 8, 16), "Raport Sem I 2022"), (date(2023, 8, 11), "Raport Sem. I 2023"),
             (date(2021, 8, 19), "Raport sem 1 2021"), (date(2020, 7, 27), "Rezultate financiare semestrul 1/2020"),
             (date(2018, 8, 10), "Rezultate financiare semestriale la 30 iunie 2018"),
             (date(2017, 11, 9), "Raport trim 3 2017"), (date(2019, 2, 20), "Raport sem 2 2018")]
        self.assertEqual({a: x[0] for a, x in p.zile_semestru(r).items()},
                         {2022: date(2022, 8, 16), 2023: date(2023, 8, 11), 2021: date(2021, 8, 19),
                          2020: date(2020, 7, 27), 2018: date(2018, 8, 10)})

    def test_dupa_sfarsitul_anului_opreste(self):
        with self.assertRaises(ValueError):
            p.zile_semestru([(date(2024, 1, 15), "Raport semestrial S1 2023")])

    def test_anul_formularului(self):
        self.assertEqual(anul_semestrului("Data raportarii\n30.06.2025\nAnul 2025"), {"2025"})


class La(unittest.TestCase):
    cifre = {("A", 2023): Cifre(D(100), D(10)), ("A", 2024): Cifre(D(100), D(20))}
    zile_pub = {"A": {2023: date(2024, 4, 20), 2024: date(2025, 4, 20)}}
    sem = {("A", 2024): (D(8), D(4)), ("A", 2025): (D(15), D(9))}
    zile_sem = {"A": {2024: date(2024, 8, 10), 2025: date(2025, 8, 12)}}

    def la(self, me):
        return p.la(self.cifre, self.zile_pub, {}, self.sem, self.zile_sem, "A", me)

    def test_de_la_anual_la_semestrial(self):
        self.assertEqual(self.la(date(2024, 8, 9)), (date(2023, 12, 31), D(10), "anual 2023"))
        # 10 pe 2023 + 8 pe S1 2024 − 4 pe S1 2023
        self.assertEqual(self.la(date(2024, 8, 10)), (date(2024, 6, 30), D(14), "semestrial 2024"))
        self.assertEqual(self.la(date(2025, 4, 19)), (date(2024, 6, 30), D(14), "semestrial 2024"))
        self.assertEqual(self.la(date(2025, 4, 20)), (date(2024, 12, 31), D(20), "anual 2024"))
        # 20 + 15 − 9
        self.assertEqual(self.la(date(2025, 8, 12)), (date(2025, 6, 30), D(26), "semestrial 2025"))

    def test_fara_ziua_raportului_semestrul_nu_se_foloseste(self):
        r = p.la(self.cifre, self.zile_pub, {}, self.sem, {}, "A", date(2024, 12, 1))
        self.assertEqual(r, (date(2023, 12, 31), D(10), "anual 2023"))

    def test_anul_dinainte_nepublicat_semestrul_nu_se_foloseste(self):
        zile_pub = {"A": {2023: date(2024, 9, 1), 2024: date(2025, 4, 20)}}
        r = p.la(self.cifre, zile_pub, {}, self.sem, self.zile_sem, "A", date(2024, 8, 20))
        self.assertNotEqual(r and r[2], "semestrial 2024")

    def test_fara_coloana_anului_trecut_din_formularul_dinainte(self):
        # RRC 2023–2025: formularul dinamic dă numai semestrul curent; S1 din A−1, din formularul A−1
        sem = {("A", 2024): (D(8), D(4)), ("A", 2025): (D(15), None)}
        r = p.la(self.cifre, self.zile_pub, {}, sem, self.zile_sem, "A", date(2025, 8, 12))
        self.assertEqual(r, (date(2025, 6, 30), D(27), "semestrial 2025"))        # 20 + 15 − 8
        fara = {("A", 2025): (D(15), None)}                                         # nici formularul A−1
        r = p.la(self.cifre, self.zile_pub, {}, fara, self.zile_sem, "A", date(2025, 8, 12))
        self.assertEqual(r, (date(2024, 12, 31), D(20), "anual 2024"))


class Per(unittest.TestCase):
    def test_per(self):
        self.assertEqual(p.per(D(140), D(14)), D(10))
        self.assertIsNone(p.per(D(140), D(0)))
        self.assertIsNone(p.per(D(140), D(-3)))
        self.assertIsNone(p.per(None, D(14)))

    def test_an_cu_an(self):
        sem = {("A", 2024): Cifre(D(0), D(8), profit_inainte=D(4)), ("A", 2025): Cifre(D(0), D(15), profit_inainte=D(7))}
        self.assertEqual(p.an_cu_an(sem), (0, [("A", 2025, D(8), D(7))]))


if __name__ == "__main__":
    unittest.main()
