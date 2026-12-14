"""Strategia dividendelor (`exercitiu_dividende_actiuni.py`): randamentul, cu split, și alegerea, refăcute de mână."""
import unittest
from datetime import date, timedelta
from decimal import Decimal as D

from mymoneylab import dividende_bvb as db, exercitiu_dividende_actiuni as ed, istoric_actiuni as ia


def serie(de_la, pana, neaj, aj, valoare=1, pauza_dupa=None):
    zz, d = [], de_la
    while d <= pana:
        if not (pauza_dupa and d > pauza_dupa):
            zz.append(ia.Zi(data=d, deschidere=None, minim=None, maxim=None, inchidere=D(neaj(d)), volum=None,
                            valoare=D(valoare), tranzactii=1, inchidere_ajustata=D(aj(d))))
        d += timedelta(days=1)
    return zz


def plata(s, ex, suma):
    return db.Plata(s, ex, D(suma), None)


class Randament(unittest.TestCase):
    def test_split_si_fereastra_de_12_luni(self):
        # Split 10:1 pe 1.03.2026: până atunci 100 lei neajustat, 10 ajustat (r = 10); de atunci 10 și 10 (r = 1).
        split = date(2026, 3, 1)
        zz = serie(date(2025, 1, 1), date(2026, 6, 30), lambda d: 100 if d < split else 10, lambda d: 10)
        pp = [plata("A", date(2025, 5, 15), "7"),        # mai vechi de 12 luni la 30.06.2026: afară
              plata("A", date(2025, 8, 20), "5"),        # înainte de split: 5 × 10 / 100 = 0,5 în unități ajustate
              plata("A", date(2026, 5, 20), "0.3"),      # după split: 0,3 × 10 / 10 = 0,3
              plata("A", date(2026, 7, 10), "1")]        # după ultima zi din istoric: lăsată deoparte
        div = ed.dividende_ajustate(zz, pp)
        self.assertEqual(div, [(date(2025, 5, 15), D("0.7")), (date(2025, 8, 20), D("0.5")),
                               (date(2026, 5, 20), D("0.3"))])
        # (0,5 + 0,3) / 10 = 8%; fără trecerea în unități ajustate ar fi ieșit (5 + 0,3) / 10 = 53%.
        self.assertEqual(ed.randament(zz, div, date(2026, 6, 30)), D("0.08"))
        # la 31.12.2025 intră plățile din mai și august 2025: (7 + 5) / 100 = 12% pe prețul neajustat; în unități
        # ajustate (0,7 + 0,5) / 10 = 12%, la fel, fiindcă r nu s-a schimbat încă.
        self.assertEqual(ed.randament(zz, div, date(2025, 12, 31)), D("0.12"))


class Alegere(unittest.TestCase):
    def test_lichide_proaspete_apoi_randamentul_peste_zero(self):
        me, d0 = date(2026, 6, 30), date(2025, 1, 1)
        zece = lambda d: 10
        brute = {
            "A": serie(d0, me, zece, zece, valoare=100),        # 0,5 / 10 = 5%
            "B": serie(d0, me, zece, zece, valoare=90),         # 0,8 / 10 = 8%
            "C": serie(d0, me, zece, zece, valoare=80, pauza_dupa=date(2026, 6, 15)),   # preț vechi: afară
            "D": serie(d0, me, zece, zece, valoare=1),          # 20%, dar nu e între cele 4 lichide
            "E": serie(d0, me, zece, zece, valoare=70),         # fără dividend: nu se alege
        }
        plati = {"A": [plata("A", date(2026, 5, 4), "0.5")], "B": [plata("B", date(2025, 9, 1), "0.8")],
                 "C": [plata("C", date(2026, 5, 4), "1.5")], "D": [plata("D", date(2026, 5, 4), "2")]}
        alege = ed.alegere(brute, plati, lichide=4)
        # lichidele proaspete: A, B, E, D (C n-are tranzacții în ultimele 10 zile); E nu plătește.
        self.assertEqual(alege(None, me, 12, 2), ["D", "B"])
        alege = ed.alegere(brute, plati, lichide=3)
        self.assertEqual(alege(None, me, 12, 5), ["B", "A"])


if __name__ == "__main__":
    unittest.main()
