"""Studiul zilei (`studiul_zilei.py`): cazurile pe definițiile din `docs/Studiul-zilei.md` — prețul la moment (ask-ul
ultimei execuții de dinainte), momentul fără preț, cele două orizonturi și cele cinci întrebări pe fiecare caz."""
import unittest
from datetime import date, time
from decimal import Decimal as D

from mymoneylab import costuri
from mymoneylab import studiul_zilei as s

PROFIL = costuri.incarca_profiluri()["actiuni_bvb"]
CURS = D("5")


def e(h, m, pret, ask=None):
    return s.Executie(time(h, m), D(pret), D(ask) if ask else D(pret))


class Cazuri(unittest.TestCase):
    def test_pragul_si_orizonturile(self):
        # la 10:30 se cumpără la ask 10,00; pragul în aceeași zi ~10,078, ținta +1% net ~10,179; urcă la 10,15
        zile = {date(2026, 11, 12): [e(10, 5, "9.98", "10.00"), e(11, 0, "10.15"), e(17, 50, "10.05")],
                date(2026, 11, 13): [e(10, 1, "9.80"), e(17, 50, "9.85")]}
        cc, fara = s.cazuri(zile, PROFIL, lambda z: CURS)
        a = {(c.zi, c.moment, c.orizont): c for c in cc}
        c = a[(date(2026, 11, 12), time(10, 30), "închidere")]
        prag = costuri.break_even(PROFIL, 1500, D("10.00"), curs=CURS, aceeasi_zi=True)
        self.assertTrue(D("10.05") < prag < D("10.15"))
        self.assertEqual((c.prag, c.plus1, c.minus1, c.inchidere), (True, False, False, False))
        n = a[(date(2026, 11, 12), time(10, 30), "a doua zi")]
        self.assertTrue(n.minus1)                                   # 9,80 ≤ 9,90, a doua zi
        self.assertFalse(n.inchidere)                               # închiderea orizontului: 9,85
        self.assertNotIn((date(2026, 11, 13), time(10, 30), "a doua zi"), a)   # ultima zi n-are ziua următoare
        self.assertEqual(fara, 0)

    def test_fara_executie_inainte_de_moment(self):
        zile = {date(2026, 11, 12): [e(12, 30, "10.00"), e(17, 50, "10.00")]}
        cc, fara = s.cazuri(zile, PROFIL, lambda z: CURS)
        self.assertEqual(fara, 2)                                   # 10:30 și 12:00
        self.assertEqual({c.moment for c in cc}, {time(13, 30), time(15, 0), time(16, 30)})

    def test_dupa_ultima_executie_nimic_atins(self):
        zile = {date(2026, 11, 12): [e(10, 0, "10.00")]}
        cc, _ = s.cazuri(zile, PROFIL, lambda z: CURS)
        self.assertTrue(all(not (c.prag or c.plus1 or c.minus1 or c.inchidere or c.oglinda) for c in cc))

    def test_oglinda_e_cat_urcarea_ceruta(self):
        tinta = costuri.pret_tinta(PROFIL, 1500, D("10.00"), D(1), curs=CURS, aceeasi_zi=True)
        jos = D("10.00") - (tinta - D("10.00"))
        for pret, asteptat in ((jos, True), (jos + D("0.01"), False)):
            zile = {date(2026, 11, 12): [e(10, 0, "10.00"), e(11, 0, str(pret)), e(17, 50, "10.00")]}
            cc, _ = s.cazuri(zile, PROFIL, lambda z: CURS)
            c = next(c for c in cc if c.moment == time(10, 30))
            self.assertEqual(c.oglinda, asteptat, pret)
            self.assertTrue(c.minus1 or not asteptat)               # oglinda e mai departe decât −1%


class Frecvente(unittest.TestCase):
    def test_procentele(self):
        cc = [s.Caz(date(2026, 1, 5), time(10, 30), "închidere", True, False, True, False, False),
              s.Caz(date(2026, 1, 6), time(10, 30), "închidere", False, False, True, False, True)]
        self.assertEqual(s.frecvente(cc), (2, 0.5, 0.0, 1.0, 0.0, 0.5))
        self.assertEqual(s.frecvente([]), (0, None, None, None, None, None))


if __name__ == "__main__":
    unittest.main()
