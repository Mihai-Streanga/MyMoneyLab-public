"""Graficul prețului (B30): desenul pe zile sintetice și locul lui în raportul unei emisiuni."""
import re
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import grafic, pagina
from mymoneylab.istoric_bvb import Zi


def zi(z: date, inchidere: str, minim: str, maxim: str, volum: int = 10) -> Zi:
    i = D(inchidere)
    return Zi(z, "REGT", 1, volum, i * volum, i, D(minim), D(maxim), i, i, D(0))


ZILE = [zi(date(2026, 10, 5), "98.50", "98.00", "99.00"), zi(date(2026, 10, 7), "99.10", "98.90", "99.20"),
        zi(date(2026, 10, 6), "98.80", "98.80", "98.80")]


class Desenul(unittest.TestCase):
    def setUp(self):
        self.s = grafic.svg(ZILE, "Prețul X")

    def test_un_punct_si_o_bara_pe_zi(self):
        self.assertEqual(self.s.count("<circle"), 3)
        self.assertEqual(len(re.search(r'<polyline points="([^"]+)"', self.s).group(1).split()), 3)
        self.assertEqual(self.s.count('<g stroke="#9bb"'), 1)
        self.assertEqual(len(re.findall(r"<line x1=[^>]+/>", self.s)), 3 + 1)    # barele și linia de 100

    def test_ordinea_in_timp_si_axele(self):
        xs = [float(p.split(",")[0]) for p in re.search(r'<polyline points="([^"]+)"', self.s).group(1).split()]
        self.assertEqual(xs, sorted(xs))
        self.assertEqual((xs[0], xs[-1]), (grafic.STANGA, grafic.LATIME - grafic.DREAPTA))
        for eticheta in ("05.10.2026", "07.10.2026", "98,00", "99,20", "100,00"):
            self.assertIn(f">{eticheta}</text>", self.s)

    def test_inchiderea_mai_mare_e_mai_sus(self):
        y = {re.search(r"<title>(\d\d\.\d\d)", m).group(1): float(re.search(r'cy="([\d.]+)"', m).group(1))
             for m in re.findall(r"<circle[^>]+><title>[^<]+", self.s)}
        self.assertLess(y["07.10"], y["06.10"])
        self.assertLess(y["06.10"], y["05.10"])

    def test_cifrele_zilei_la_mouse(self):
        self.assertIn("<title>05.10.2026: închiderea 98,50, minimul 98,00, maximul 99,00, 10 titluri</title>", self.s)

    def test_titlurile_cu_acordul(self):
        self.assertEqual([grafic._titluri(n) for n in (1, 10, 19, 20, 100, 101, 1100)],
                         ["1 titlu", "10 titluri", "19 titluri", "20 de titluri", "100 de titluri", "101 titluri",
                          "1.100 de titluri"])

    def test_fara_zile_nimic(self):
        self.assertEqual((grafic.svg([]), grafic.legenda([])), ("", ""))

    def test_o_singura_zi(self):
        self.assertEqual(grafic.svg(ZILE[:1]).count("<circle"), 1)

    def test_legenda(self):
        self.assertTrue(grafic.legenda(ZILE).startswith("Prețul, în 3 zile cu tranzacții pe REGT, 05.10.2026 – "
                                                       "07.10.2026"))
        self.assertIn("în 20 de zile", grafic.legenda([zi(date(2026, 9, d), "99", "99", "99") for d in range(1, 21)]))


class PeRaport(unittest.TestCase):
    def test_raportul_emisiunii_are_graficul(self):
        cod, html = pagina.raspuns("simbol=R3202A")
        self.assertEqual(cod, 200)
        self.assertEqual(html.count('<svg class="grafic"'), 1)
        self.assertLess(html.index('<svg class="grafic"'), html.index("1. "))      # deasupra cifrelor

    def test_toate_fara_grafic(self):
        _, html = pagina.raspuns("")
        self.assertNotIn('<svg class="grafic"', html)


if __name__ == "__main__":
    unittest.main()
