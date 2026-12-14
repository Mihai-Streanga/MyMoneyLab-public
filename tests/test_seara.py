"""Analiza de seară: limita și numărătoarea pe zile sintetice; pe datele reale, cifrele refăcute din istoric."""
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import istoric_lipit, randament, seara, zile_bursa
from mymoneylab.istoric_bvb import Zi


def zi(z: date, deschidere: str, minim: str, inchidere: str) -> Zi:
    p = D(100)
    return Zi(z, "REGT", 1, 10, D(0), D(deschidere), D(minim), p, p, D(inchidere), D(0))


class Regula(unittest.TestCase):
    def test_limita_taiata_in_jos(self):
        self.assertEqual(seara.limita(D("99.43"), D("0.0025")), D("99.1814"))   # 99,181425
        self.assertEqual(seara.limita(D("98.50"), D(0)), D("98.5000"))

    def test_zilele_fara_tranzactii_sunt_neatinse(self):
        z1, z2, z3, z4 = (date(2026, 11, d) for d in (2, 3, 4, 5))
        reg = [zi(z1, "100", "100", "100"), zi(z2, "99.80", "99.40", "99.60"), zi(z4, "99.70", "99.70", "99.70")]
        # 3.11: referința 100; 4.11: fără tranzacții; 5.11: referința 99,60 (ultima închidere)
        self.assertEqual(seara.atinse(reg, [z1, z2, z3, z4], D("0.005")), (1, 0, 3))   # 99,50: atinsă în zi pe 3.11
        self.assertEqual(seara.atinse(reg, [z1, z2, z3, z4], D(0)), (1, 1, 3))        # 5.11: 99,70 > 99,60

    def test_sedinta_urmatoare_sare_peste_sfarsitul_de_saptamana(self):
        self.assertEqual(seara.sedinta_urmatoare(date(2026, 10, 30), zile_bursa.incarca()), date(2026, 11, 2))


class DateleReale(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zi, cls.sedinta, cls.decontare, randuri = seara.analiza(date(2026, 11, 2))
        cls.r = {r.simbol: r for r in randuri}

    def test_ziua_si_decontarea(self):
        self.assertEqual((self.zi, self.sedinta, self.decontare), (date(2026, 11, 2), date(2026, 11, 3),
                                                                     date(2026, 11, 5)))

    def test_referinta_si_randamentul_r3202a(self):
        # închiderea din 2.11 (descarcari/2026-11-02/tranzactii/R3202A.csv, ultima execuție: 10 la 98,205)
        r = self.r["R3202A"]
        self.assertEqual((r.zi_referintei, r.referinta), (date(2026, 11, 2), D("98.2050")))
        e = __import__("mymoneylab.emisiuni", fromlist=["x"]).incarca()["R3202A"].emisiune
        for v in r.variante:
            with self.subTest(v.reducere):
                self.assertEqual(v.limita, seara.limita(D("98.2050"), v.reducere))
                self.assertEqual(v.y, randament.randament(e, v.limita, date(2026, 11, 5)))

    def test_numaratoarea_refacuta_independent(self):
        # pe R3610A, direct din istoricul lipit: fiecare zi cu tranzacții, față de închiderea precedentă
        reg = sorted((z for z in istoric_lipit.incarca("R3610A").zile if z.piata == "REGT" and z.zi <= self.zi),
                     key=lambda z: z.zi)
        perechi = list(zip(reg, reg[1:]))
        for v in self.r["R3610A"].variante:
            with self.subTest(v.reducere):
                in_zi = sum(z.minim <= seara.limita(p.inchidere, v.reducere) for p, z in perechi)
                self.assertEqual(v.in_zi, in_zi)

    def test_emiterea_si_anii_dupa_simbol(self):
        self.assertEqual(seara.coloane()[:4], ("simbol", "emisă", "ani", "scadența"))
        self.assertEqual(seara.celule(self.r["R3202A"])[:4], ["R3202A", "18.02.2026", "6", "18.02.2032"])

    def test_toate_si_refuzatele_la_urma(self):
        randuri = list(self.r.values())
        self.assertEqual(len(randuri), 59)        # 76 de emisiuni, fără cele 17 „+1 p.” (autorul, 18.11.2026)
        self.assertFalse({"R2706B", "R2712D", "R2810B"} & set(self.r))
        refuzate = [r for r in randuri if r.refuzat]
        self.assertTrue(all("data de referință" in r.refuzat for r in refuzate))


if __name__ == "__main__":
    unittest.main()
