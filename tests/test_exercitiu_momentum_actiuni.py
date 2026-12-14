"""Momentum între acțiuni (`exercitiu_momentum_actiuni.py`): alegerea și o fereastră, refăcute de mână."""
import unittest
from datetime import date, timedelta
from decimal import Decimal as D

from mymoneylab import costuri, exercitiu_momentum_actiuni as em, istoric_actiuni as ia


def serie(de_la, pana, pret, valoare=1, pauza_dupa=None):
    zz, d = [], de_la
    while d <= pana:
        if not (pauza_dupa and d > pauza_dupa):
            zz.append(ia.Zi(data=d, deschidere=None, minim=None, maxim=None, inchidere=None, volum=None,
                            valoare=D(valoare), tranzactii=1, inchidere_ajustata=D(pret(d))))
        d += timedelta(days=1)
    return zz


class Alese(unittest.TestCase):
    def test_lichide_proaspete_apoi_randament(self):
        me, d0 = date(2026, 6, 30), date(2025, 1, 1)
        urca = lambda x: (lambda d: 10 if d <= date(2026, 3, 31) else 10 * x)
        serii = {
            "A": serie(d0, me, urca(1.10), valoare=100),          # +10% pe 3 luni
            "B": serie(d0, me, urca(1.30), valoare=90),           # +30%
            "C": serie(d0, me, urca(1.50), valoare=80, pauza_dupa=date(2026, 6, 15)),   # preț vechi: afară
            "D": serie(d0, me, urca(2.00), valoare=1),            # cel mai bun, dar nu e între cele 3 lichide
            "E": serie(d0, me, urca(0.90), valoare=70),           # −10%
        }
        # lichidele proaspete: A, B, E (C n-are tranzacții în ultimele 10 zile); D e a patra.
        self.assertEqual(em.alese(serii, me, 3, n=2, lichide=3), ["B", "A"])


class Fereastra(unittest.TestCase):
    def test_o_schimbare_trimestriala(self):
        # A: 10 lei tot timpul; B: 10 lei, 12 lei în ultima zi. Alegerea: A până în decembrie 2025, apoi B.
        # Trimestrial, luna începutului noiembrie 2025: reechilibrarea la sfârșitul lui ianuarie 2026 (k = 2),
        # executată pe 1.02.2026; apoi aprilie, iulie, octombrie (k = 5, 8, 11 > 10: nu), fără schimbare.
        inc, sf = date(2025, 11, 6), date(2026, 11, 6)
        serii = {"A": serie(date(2025, 1, 1), sf, lambda d: 10),
                 "B": serie(date(2025, 1, 1), sf, lambda d: 12 if d == sf else 10)}
        alegere = lambda s, me, L, n: ["A"] if me < date(2026, 1, 1) else ["B"]
        p = costuri.incarca_profiluri()["actiuni_bvb"]
        x, n = em.fereastra(serii, {"A": p, "B": p}, inc, sf, D(5), 3, 3, n=1, suma=D(10050), alegere=alegere)
        # A: q = int(10.050 / 10,05) = 1.000; plătit 10.000 + 38 + 6 + 1,50 = 10.045,50; rămân 4,50.
        # Vândut pe 1.02.2026 la 10: 10.000 − 38 − 1,50 = 9.960,50, fără câștig; numerar 9.965.
        # B: q = int(9.965 / 10,05) = 991, cumpărat la 10, vândut la 12 după 278 de zile → impozit 6%.
        cb = costuri.cumparare(p, 991, D(10), curs=D(5))
        vb = costuri.vanzare(p, 991, D(12), curs=D(5))
        final = D("9965") - cb.total + vb.total - D("0.06") * (vb.total - cb.total)
        self.assertAlmostEqual(x, float(final / D(10050) - 1), places=9)
        self.assertEqual(n, 4)


if __name__ == "__main__":
    unittest.main()
