"""Calendarul: faptele zilei pe emisiuni și zile alese, factorii refăcuți independent pe istoricul real."""
import unittest
from datetime import date
from decimal import Decimal as D
from statistics import median

from mymoneylab import calendar_studiu, emisiuni, istoric_lipit, zile_bursa
from mymoneylab.dobanda import Emisiune


class Fapte(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lista, cls.cal, cls.editii = emisiuni.incarca(), zile_bursa.incarca(), emisiuni.editii()

    def f(self, simbol, zi):
        return calendar_studiu.fapte(self.lista[simbol].emisiune, zi, self.cal, self.editii)

    def test_cuponul_si_editia_urmatoare(self):
        f = self.f("R2711A", date(2026, 11, 2))
        self.assertEqual((f.cupon, f.referinta), (date(2026, 11, 19), date(2026, 11, 10)))   # bvb.ro, din 9.11.2026
        self.assertEqual(f.editia_urmatoare.inceput, date(2026, 11, 6))
        self.assertIsNone(f.in_subscriere)
        # 30.11 (Sf. Andrei) e luni; între 2.11 și 30.11: 19 zile de bursă (3–27.11)
        self.assertEqual((f.sarbatoare, f.zile_bursa_pana), (date(2026, 11, 30), 19))

    def test_in_subscriere(self):
        f = self.f("R3202A", date(2026, 10, 5))
        self.assertEqual((f.in_subscriere.inceput, f.in_subscriere.sfarsit), (date(2026, 10, 2), date(2026, 10, 9)))

    def test_data_de_referinta_cunoscuta(self):
        e = Emisiune("X", D("7.00"), date(2025, 11, 19), date(2027, 11, 19), referinte=(date(2026, 11, 14),))
        f = calendar_studiu.fapte(e, date(2026, 11, 2), self.cal, self.editii)
        self.assertEqual(f.referinta, date(2026, 11, 14))
        self.assertIn("data de referință 14.11.2026", "\n".join(calendar_studiu.text_fapte(f)))

    def test_anul_fara_lista(self):
        f = self.f("R3202A", date(2027, 12, 28))
        self.assertEqual((f.sarbatoare, f.an_lipsa), (None, 2028))
        self.assertIn("lista BVB pe 2028 lipsește", "\n".join(calendar_studiu.text_fapte(f)))

    def test_inchiderea_din_31_decembrie_2026(self):
        # bvb.ro, citit 10.12.2026: 24 și 31.12.2026, „Nu se realizeaza tranzactii - Decizie a Bursei”
        f = self.f("R3202A", date(2026, 12, 28))
        self.assertEqual((f.sarbatoare, f.zile_bursa_pana), (date(2026, 12, 31), 2))


class Factori(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rezultat, cls.numarate = calendar_studiu.factori()

    def test_fiecare_factor_imparte_aceleasi_perechi(self):
        totaluri = {f: sum(g.perechi for g in grupuri) for f, grupuri in self.rezultat.items()}
        self.assertEqual(len(set(totaluri.values())), 1, totaluri)
        self.assertEqual(self.numarate, 80)      # 76 până la ediția din noiembrie 2026; cu ea, 4 cu tranzacții (20.11.2026)

    def test_luna_refacuta_independent(self):
        # toate perechile, direct din istoricul lipit, numai luna octombrie
        lista = emisiuni.din_2025(emisiuni.incarca())
        variatii = []
        for s in istoric_lipit.simboluri():
            if s not in lista:
                continue
            zile = sorted((z for z in istoric_lipit.incarca(s).zile if z.piata == "REGT" and z.volum >= 10),
                          key=lambda z: z.zi)
            variatii += [(z.inchidere / p.inchidere - 1) * 100 for p, z in zip(zile, zile[1:]) if z.zi.month == 10]
        g, = [g for g in self.rezultat["luna"] if g.nume == "octombrie"]
        self.assertEqual(g.perechi, len(variatii))
        self.assertEqual(g.mediana, D(median(variatii)))
        self.assertEqual(g.media, sum(variatii) / len(variatii))


if __name__ == "__main__":
    unittest.main()
