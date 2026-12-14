"""Strategia valorii (`exercitiu_valoare_actiuni.py`): cifrele publicate, capitalizarea și alegerea, refăcute de mână."""
import unittest
from datetime import date, timedelta
from decimal import Decimal as D

from mymoneylab import exercitiu_valoare_actiuni as ev, istoric_actiuni as ia
from mymoneylab.fundamentale_mf import Cifre


def serie(de_la, pana, neaj, aj, valoare=1, pauza_dupa=None):
    zz, d = [], de_la
    while d <= pana:
        if not (pauza_dupa and d > pauza_dupa):
            n = neaj(d)
            zz.append(ia.Zi(data=d, deschidere=None, minim=None, maxim=None, inchidere=None if n is None else D(n),
                            volum=None, valoare=D(valoare), tranzactii=1, inchidere_ajustata=D(aj(d))))
        d += timedelta(days=1)
    return zz


class CifrePublicate(unittest.TestCase):
    def test_ziua_publicarii_si_vechimea(self):
        cifre = {("A", 2023): Cifre(D(1), D(1)), ("A", 2024): Cifre(D(2), D(2)), ("B", 2022): Cifre(D(3), D(3))}
        zile = {"A": {2024: date(2025, 4, 24)}}       # B fără rând în listă: 1 mai al anului următor
        self.assertEqual(ev.cifre_la(cifre, zile, {}, "A", date(2025, 3, 31))[0], 2023)   # 2024 încă nepublicat
        self.assertEqual(ev.cifre_la(cifre, zile, {}, "A", date(2025, 4, 30))[0], 2024)
        self.assertIsNone(ev.cifre_la(cifre, zile, {}, "B", date(2023, 4, 30)))   # 2022 abia de la 1.05.2023
        self.assertEqual(ev.cifre_la(cifre, zile, {}, "B", date(2024, 12, 31))[0], 2022)  # an − 2: încă bune
        self.assertIsNone(ev.cifre_la(cifre, zile, {}, "B", date(2025, 6, 30)))   # an − 3: prea vechi
        # fișierul citit mai târziu decât lista (DIGI 2021): ziua cea mai târzie
        self.assertEqual(ev.cifre_la(cifre, zile, {("A", 2024): date(2025, 6, 1)}, "A", date(2025, 5, 31))[0], 2023)

    def test_datoriile_la_data_lor(self):
        # gradul de îndatorare al anului A intră din ziua publicării lui A, ca averea netă (docs/Cifre-la-data-lor.md)
        from mymoneylab.fundamentale_mf import grad_indatorare
        cifre = {("A", 2023): Cifre(D(10), D(1), datorii_scurt=D(3), datorii_lung=D(2)),
                 ("A", 2024): Cifre(D(10), D(1), datorii_scurt=D(8), datorii_lung=D(7))}
        zile = {"A": {2024: date(2025, 4, 24)}}
        self.assertEqual(grad_indatorare(ev.cifre_la(cifre, zile, {}, "A", date(2025, 4, 23))[1]), D("0.5"))
        self.assertEqual(grad_indatorare(ev.cifre_la(cifre, zile, {}, "A", date(2025, 4, 24))[1]), D("1.5"))


class Capitalizare(unittest.TestCase):
    def test_pret_neajustat_numar_cu_split_si_prospetime(self):
        # Split 2:1 pe 15.06.2025: neajustat 20, apoi 10; ajustat 10. Buletinul din mai: 1.000 de acțiuni.
        split = date(2025, 6, 15)
        zz = serie(date(2025, 1, 1), date(2025, 6, 30), lambda d: 20 if d < split else 10, lambda d: 10)
        numere = {(2025, 5): {"A": D(1000)}}
        # la 30.06: 10 lei × 2.000 de acțiuni (1.000 × factorul 1 / 0,5)
        self.assertEqual(ev.capitalizare(zz, numere, "A", date(2025, 6, 30)), D(20000))
        self.assertEqual(ev.capitalizare(zz, numere, "A", date(2025, 5, 31)), D(20000))   # 20 × 1.000
        self.assertIsNone(ev.capitalizare(zz, numere, "A", date(2025, 4, 30)))           # fără buletin până atunci
        vechi = serie(date(2025, 1, 1), date(2025, 6, 30), lambda d: 20, lambda d: 20, pauza_dupa=date(2025, 6, 10))
        self.assertIsNone(ev.capitalizare(vechi, numere, "A", date(2025, 6, 30)))        # preț de acum 20 de zile

    def test_fara_pret_neajustat_pretul_din_buletin(self):
        # Fondurile înainte de schimbarea numelui: seria are numai prețul ajustat; prețul real vine din buletinul lunii.
        zz = serie(date(2019, 1, 1), date(2019, 12, 31), lambda d: None, lambda d: 1)
        numere = {(2019, 11): {"F": D(1000)}, (2019, 12): {"F": D(1000)}}
        preturi = {(2019, 12): {"F": D("1.61")}}
        self.assertEqual(ev.capitalizare(zz, numere, "F", date(2019, 12, 31), preturi), D(1610))
        self.assertIsNone(ev.capitalizare(zz, numere, "F", date(2019, 11, 30), preturi))   # luna fără preț
        self.assertIsNone(ev.capitalizare(zz, numere, "F", date(2019, 12, 31)))            # fără buletin
        oprit = serie(date(2019, 1, 1), date(2019, 12, 1), lambda d: None, lambda d: 1)
        self.assertIsNone(ev.capitalizare(oprit, numere, "F", date(2019, 12, 31), preturi))  # fără tranzacții recente

    def test_masura_fara_sens(self):
        self.assertEqual(ev.masura("P/BV", D(300), Cifre(D(100), D(-5))), D(3))
        self.assertIsNone(ev.masura("P/E", D(300), Cifre(D(100), D(-5))))        # pierdere
        self.assertIsNone(ev.masura("P/E", D(300), Cifre(D(100), D(0))))
        self.assertIsNone(ev.masura("P/BV", D(300), Cifre(D(-1), D(10))))         # averea netă negativă
        self.assertEqual(ev.masura("P/E", D(300), Cifre(D(-1), D(10))), D(30))
        self.assertIsNone(ev.masura("P/BV", None, Cifre(D(1), D(1))))


class Alegere(unittest.TestCase):
    def test_lichide_apoi_cele_mai_ieftine_cu_cifre(self):
        me, d0 = date(2025, 6, 30), date(2024, 1, 1)
        zece = lambda d: 10
        brute = {s: serie(d0, me, zece, zece, valoare=v) for s, v in
                 (("A", 100), ("B", 90), ("C", 80), ("D", 70), ("E", 1))}
        numere = {k: {s: D(100) for s in "ABCDE"} for k in ((2025, 3), (2025, 6))}   # capitalizarea: 1.000 de lei
        cifre = {("A", 2024): Cifre(D(500), D(50)),     # P/BV 2,   P/E 20
                 ("B", 2024): Cifre(D(2000), D(-10)),   # P/BV 0,5, pierdere
                 ("C", 2024): Cifre(D(250), D(200)),    # P/BV 4,   P/E 5
                 ("E", 2024): Cifre(D(10000), D(1000))}  # P/BV 0,1, dar nu e între cele 4 lichide
        zile = {s: {2024: date(2025, 4, 1)} for s in "ABCDE"}          # D: fără cifre
        pb = ev.alegere(brute, cifre, zile, {}, numere, "P/BV", lichide=4)
        pe = ev.alegere(brute, cifre, zile, {}, numere, "P/E", lichide=4)
        self.assertEqual(pb(None, me, 12, 2), ["B", "A"])
        self.assertEqual(pb(None, me, 12, 10), ["B", "A", "C"])
        self.assertEqual(pe(None, me, 12, 5), ["C", "A"])
        self.assertEqual(pe.masura(me, "C"), D(5))
        # înainte de publicarea cifrelor pe 2024 (și fără 2023): nimic de ales
        self.assertEqual(pb(None, date(2025, 3, 31), 12, 5), [])


if __name__ == "__main__":
    unittest.main()
