"""Corelația și grupurile (`corelatie_actiuni.py`): pe cifre sintetice refăcute de mână și, pe istoricul real, o
pereche recalculată independent cu numpy, din CSV."""
import csv
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import corelatie_actiuni as ca, istoric_actiuni as ia


def zi(d, p):
    return ia.Zi(data=d, deschidere=None, minim=None, maxim=None, inchidere=None, volum=None, valoare=D(1),
                 tranzactii=1, inchidere_ajustata=D(p))


class Saptamanal(unittest.TestCase):
    def test_ultima_zi_a_saptamanii(self):
        # 2–6.11.2026 e săptămâna 45; 9.11 e 46.
        zz = [zi(date(2026, 11, 2), 10), zi(date(2026, 11, 4), 11), zi(date(2026, 11, 9), 12)]
        p = ca.preturi_saptamanale(zz, date(2026, 1, 1))
        self.assertEqual(p, {(2026, 45): D(11), (2026, 46): D(12)})

    def test_randamentul_lipseste_unde_lipseste_un_pret(self):
        s = [(2026, 44), (2026, 45), (2026, 46), (2026, 47)]
        r = ca.randamente({(2026, 44): D(10), (2026, 45): D(11), (2026, 47): D(12)}, s)
        self.assertEqual(len(r), 3)
        self.assertAlmostEqual(r[0], 0.1)
        self.assertEqual(r[1:], [None, None])


class Pearson(unittest.TestCase):
    def test_de_mana(self):
        # x = 1,2,3,4; y = 2,4,5,4: medii 2,5 și 3,75; sab = 3,5; saa = 5; sbb = 4,75 → 3,5 / √23,75 = 0,7182
        self.assertAlmostEqual(ca.pearson([1, 2, 3, 4], [2, 4, 5, 4], minim=4), 3.5 / 23.75 ** 0.5)

    def test_perechile_lipsa_si_minimul(self):
        self.assertAlmostEqual(ca.pearson([1, None, 2, 3], [2, 9, 4, 6], minim=3), 1.0)
        self.assertIsNone(ca.pearson([1, None, 2, 3], [2, 9, 4, 6], minim=4))
        self.assertIsNone(ca.pearson([1, 1, 1], [1, 2, 3], minim=3))          # fără variație


class Grupuri(unittest.TestCase):
    def test_legarea_medie(self):
        c = {}
        def pune(a, b, v):
            c[(a, b)] = c[(b, a)] = v
        # A–B 0,9; C se leagă de A 0,6 și de B 0,5 → media 0,55 ≥ 0,5: intră; D slab cu toți.
        pune("A", "B", 0.9); pune("A", "C", 0.6); pune("B", "C", 0.5)
        for x in "ABC":
            pune(x, "D", 0.1)
        self.assertEqual(ca.grupuri(list("ABCD"), c, 0.5), [["A", "B", "C"], ["D"]])
        self.assertEqual(ca.grupuri(list("ABCD"), c, 0.6), [["A", "B"], ["C"], ["D"]])


def randuri(f):
    with open(f, encoding="utf-8") as h:
        return list(csv.DictReader(h))


FISIERE = ia.DOSAR.exists() and (ia.DOSAR / "SNP.csv").exists() and (ia.DOSAR / "SNG.csv").exists()


@unittest.skipUnless(FISIERE, "istoricul acțiunilor nu e descărcat")
class PeIstoriculReal(unittest.TestCase):
    def test_snp_sng_cu_numpy_din_csv(self):
        import numpy as np
        alese, c, _ = ca.calculeaza(2)
        self.assertIn("SNP", alese)
        self.assertIn("SNG", alese)

        def sapt(f, de_la):
            p = {}
            for r in randuri(ia.DOSAR / f):
                if r["data"] > de_la:
                    p[date.fromisoformat(r["data"]).isocalendar()[:2]] = float(r["inchidere_ajustata"])
            return p
        toate_r = [r for f in ia.DOSAR.glob("*.csv") for r in randuri(f)]
        ultima = max(r["data"] for r in toate_r)
        de_la = f"{int(ultima[:4]) - 2}{ultima[4:]}"
        a, b = sapt("SNP.csv", de_la), sapt("SNG.csv", de_la)
        toate = sorted({date.fromisoformat(r["data"]).isocalendar()[:2] for r in toate_r if r["data"] > de_la})
        x, y = [], []
        for k0, k1 in zip(toate, toate[1:]):
            if k0 in a and k1 in a and k0 in b and k1 in b:
                x.append(a[k1] / a[k0] - 1)
                y.append(b[k1] / b[k0] - 1)
        self.assertAlmostEqual(c[("SNP", "SNG")], float(np.corrcoef(x, y)[0, 1]), places=9)

    def test_simetrica(self):
        alese, c, _ = ca.calculeaza(2)
        for (a, b), v in c.items():
            self.assertEqual(v, c[(b, a)])


if __name__ == "__main__":
    unittest.main()
