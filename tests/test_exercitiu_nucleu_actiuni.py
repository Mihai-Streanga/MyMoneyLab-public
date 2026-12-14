"""Nucleul plus partea activă (`exercitiu_nucleu_actiuni.py`): o fereastră, refăcută de mână."""
import unittest
from datetime import date, timedelta
from decimal import Decimal as D

from mymoneylab import costuri, exercitiu_nucleu_actiuni as en, istoric_actiuni as ia


def serie(de_la, pana, pret):
    zz, d = [], de_la
    while d <= pana:
        zz.append(ia.Zi(d, None, None, None, None, None, D(1), 1, D(pret)))
        d += timedelta(days=1)
    return zz


class Fereastra(unittest.TestCase):
    def test_jumatate_jumatate(self):
        # 15.000 lei: 7.500 în TVBETETF la 10 lei, vândut la 12 lei după 365 de zile (impozit 3%); 7.500 în partea
        # activă, care întoarce +20%. Nucleul, de mână: 750 de titluri; plătit = 7.500 + comisionul cumpărării,
        # primit = 9.000 − comisionul vânzării − 3% din (primit − plătit).
        inc, sf = date(2025, 1, 2), date(2026, 1, 2)
        etf = serie(inc, sf, "10")[:-1] + [ia.Zi(sf, None, None, None, None, None, D(1), 1, D(12))]
        prof = costuri.incarca_profiluri()[en.PROFIL]
        curs = D("5")
        c = costuri.cumparare(prof, 750, D(10), curs=curs).total
        v = costuri.vanzare(prof, 750, D(12), curs=curs).total
        primit = v - D("0.03") * (v - c)
        asteptat = (primit + (D(7500) - c) + D(7500) * D("1.2")) / D(15000) - 1
        activa = lambda serii, prof_, a, b, curs_, luni, f, n, suma: (0.2, 4)
        x = en.fereastra(etf, prof, {}, {}, inc, sf, curs, D("0.5"), (10, 6, 6), parte_activa=activa)
        self.assertAlmostEqual(x, float(asteptat), places=9)
        self.assertGreater(c, D(7500))                                  # comisionul se plătește
        self.assertLess(x, (0.2 * 0.97 + 0.2) / 2)                       # fără comisioane: media 19,4% și 20%


if __name__ == "__main__":
    unittest.main()
