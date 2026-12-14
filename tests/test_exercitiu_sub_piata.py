"""Emisiunile din paginile BVB și exercițiul ordinului sub piață (exercițiu, netestat).

Calendarul e cel real: 5.06.2026 e vineri, 8.06.2026 luni, 10.06.2026 miercuri. R2706A: data de
referință 10.06.2026, cupon pe 19.06.2026.
"""
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import costuri, emisiuni, exercitiu_sub_piata as ex, randament, zile_bursa
from mymoneylab.istoric_bvb import Istoric, Zi


class Emisiuni(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.toate = emisiuni.incarca()

    def test_ziua_emisiunii_din_scadenta_si_listare(self):
        self.assertEqual(emisiuni.ziua_emisiunii(date(2032, 2, 18), date(2026, 2, 19)), date(2026, 2, 18))
        self.assertEqual(emisiuni.ziua_emisiunii(date(2028, 4, 24), date(2026, 4, 27)), date(2026, 4, 24))
        self.assertEqual(emisiuni.ziua_emisiunii(date(2030, 1, 3), date(2026, 1, 2)), date(2025, 1, 3))

    def test_r3202a_ca_in_testele_zonei_3(self):
        e = self.toate["R3202A"].emisiune
        self.assertEqual((e.cupon, e.emisa, e.scadenta), (D("7.25"), date(2026, 2, 18), date(2032, 2, 18)))

    def test_numai_cele_fara_fix(self):
        din_2025 = emisiuni.din_2025(self.toate)
        # cele 8 emisiuni de dinainte de 2025 nu mai intră nici în listă (decizia autorului, 11.11.2026)
        self.assertEqual((len(self.toate), len(din_2025)), (80, 80))   # cu ediția din noiembrie 2026
        self.assertNotIn("R2912A", self.toate)  # emisă 23.12.2024, cu fix de 0,3 euro
        self.assertIn("R2802A", din_2025)       # emisă 19.02.2025

    def test_referintele_cunoscute(self):
        # bvb.ro, „Detalii instrument”, „Informatii cupoane” (9.11.2026); 10.06.2026, ca în analiza manuală
        self.assertEqual(self.toate["R2706A"].emisiune.referinte, (date(2026, 6, 10), date(2027, 6, 10)))
        self.assertEqual(self.toate["R3202A"].emisiune.referinte[0], date(2027, 2, 9))

    def test_editiile(self):
        e = emisiuni.editii()
        self.assertEqual(len(e), 8)
        self.assertTrue(all(x.inceput < x.sfarsit for x in e))


def zi(z, minim, mediu, volum=20):
    return Zi(z, "REGT", 1, volum, mediu * volum, mediu, minim, mediu, mediu, mediu, D(0))


class Exercitiu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cal = zile_bursa.incarca()
        cls.profil = costuri.incarca_profiluri()[ex.PROFIL]
        cls.r2706a = emisiuni.incarca()["R2706A"].emisiune

    def test_cuponul_e_al_celui_care_tine_la_referinta(self):
        # cumpărat cu cupon (decontare 9.06), vândut fără (decontare 12.06), la același preț: cuponul
        # se încasează, deci rezultatul e aproape zero, nu −7%
        r = ex.rezultat(self.r2706a, self.profil, self.cal, date(2026, 6, 5), D(100), date(2026, 6, 10), D(100))
        self.assertGreater(r, D("-0.5"))
        self.assertLess(r, D("0.5"))

    def test_iesirea_si_plafonul(self):
        zile = [zi(date(2026, 10, 1), D(100), D(100)), zi(date(2026, 10, 9), D(100), D(100)),
                zi(date(2026, 10, 30), D(100), D(100))]
        self.assertEqual(ex.iesire(zile, 0, 7).zi, date(2026, 10, 9))
        self.assertIsNone(ex.iesire(zile, 1, 7))       # 30.10 e la 21 de zile, peste plafon

    def test_executia_si_reperul(self):
        z = [zi(date(2026, 10, 1), D(100), D(100)), zi(date(2026, 10, 2), D("99.50"), D(100)),
             zi(date(2026, 10, 5), D(100), D(100), volum=5), zi(date(2026, 10, 12), D(100), D(101))]
        ist = Istoric("R2706A", tuple(z), "sintetic")
        n = {}
        for reducere in (None, D("0.0025"), D("0.005"), D("0.01")):
            cz, ref = ex.cazuri(self.r2706a, ist, self.cal, [], reducere, 7, self.profil)
            self.assertEqual(ref, [])
            n[reducere] = [c.zi for c in cz]
        # 2.10: minimul 99,50 atinge 0,25% și 0,5% sub 100, nu și 1%; 5.10: sub 10 titluri, nu intră
        self.assertEqual(n[None], [date(2026, 10, 2)])
        self.assertEqual(n[D("0.0025")], [date(2026, 10, 2)])
        self.assertEqual(n[D("0.005")], [date(2026, 10, 2)])
        self.assertEqual(n[D("0.01")], [])

    def test_volumul_acopera_cantitatea(self):
        # zilele au 20 de titluri: la 1 titlu (pragul 10) și la 20 intră 2.10; la 21, nu
        z = [zi(date(2026, 10, 1), D(100), D(100), volum=20), zi(date(2026, 10, 2), D("99.50"), D(100), volum=20),
             zi(date(2026, 10, 12), D(100), D(101), volum=20)]
        ist = Istoric("R2706A", tuple(z), "sintetic")
        n = {q: len(ex.cazuri(self.r2706a, ist, self.cal, [], None, 7, self.profil, cantitate=q)[0]) for q in (1, 20, 21)}
        self.assertEqual(n, {1: 1, 20: 1, 21: 0})
        self.assertEqual((ex.volum_minim(1), ex.volum_minim(48)), (10, 48))

    def test_argumentele_din_terminal(self):
        self.assertEqual(ex.argumente(["R3202A", "--titluri", "5", "--tinere"]), (["R3202A"], 5))
        self.assertEqual(ex.argumente(["R3202A"]), (["R3202A"], 1))
        with self.assertRaises(ValueError):
            ex.argumente(["--titluri", "0"])

    def test_ordinul_pus_seara_la_deschidere(self):
        # referința = închiderea din 1.10 (101), nu media (100); 2.10 deschide la 100,70: 0,297% sub 101
        z = [Zi(date(2026, 10, 1), "REGT", 1, 20, D(2000), D(100), D(100), D(101), D(100), D(101), D(0)),
             Zi(date(2026, 10, 2), "REGT", 1, 20, D(2000), D("100.70"), D("99.50"), D(101), D(100), D(100), D(0)),
             zi(date(2026, 10, 12), D(100), D(101))]
        ist = Istoric("R2706A", tuple(z), "sintetic")
        n = {}
        for reducere in (D(0), D("0.0025"), D("0.005")):
            cz, _ = ex.cazuri(self.r2706a, ist, self.cal, [], reducere, 7, self.profil, la_deschidere=True)
            n[reducere] = [(c.zi, c.pret) for c in cz]
        self.assertEqual(n[D(0)], [(date(2026, 10, 2), D(101))])
        self.assertEqual(n[D("0.0025")], [(date(2026, 10, 2), D("100.7475"))])
        self.assertEqual(n[D("0.005")], [])       # 100,495 < 100,70: minimul 99,50 nu contează

    def test_pe_an_intre_decontari(self):
        # decontări 5.10 și 12.10: 7 zile; 1,001 ^ (365 / 7) − 1 = 5,3499%
        c = ex.Caz(date(2026, 10, 1), D(100), D("0.1"), False, date(2026, 10, 8))
        self.assertAlmostEqual(ex.pe_an(self.cal, c), D("5.3499"), places=4)

    def test_tinerea_cu_comisionul_de_cumparare(self):
        # R3202A la 98,00, decontare 4.11.2026: 7,7070% fără comision (zona 3); comisionul de ~0,10 lei
        # pe titlu, întins pe ~5 ani, scade ~0,025 puncte
        e = emisiuni.incarca()["R3202A"].emisiune
        t = ex.tinere(e, self.profil, self.cal, date(2026, 11, 2), D("98.00"))
        self.assertAlmostEqual(t, D("7.6823"), places=4)

    def test_pretul_la_prag_in_randament(self):
        # R3202A, referința 98,00 (7,7070%, zona 3): un punct peste e un preț cu ~4% mai mic
        e = emisiuni.incarca()["R3202A"].emisiune
        p = ex.pret_prag(e, self.cal, date(2026, 11, 2), D("98.00"), D(1))
        self.assertAlmostEqual(randament.randament(e, p, date(2026, 11, 4)), D("8.7070"), places=4)
        self.assertTrue(D(93) < p < D(95))

    def test_vanzarea_la_prag(self):
        # R3202A cumpărat la 98,00 pe 1.10.2026, decontat 5.10; ținta: randamentul de atunci − 0,25
        e = emisiuni.incarca()["R3202A"].emisiune
        tinta = randament.randament(e, D("98.00"), date(2026, 10, 5)) - D("0.25")
        z = [zi(date(2026, 10, 1), D(98), D(98)), zi(date(2026, 10, 2), D(98), D(100)),
             zi(date(2026, 10, 6), D(98), D("98.50")), zi(date(2026, 10, 7), D(98), D("99.10")),
             zi(date(2026, 10, 30), D(98), D("98.10"))]
        # 2.10 e înainte de decontare; 6.10, maximul 98,50 nu ajunge la ținta de ~99,07; 7.10, 99,10 ajunge
        zi_v, pret_v, la_prag = ex.vanzare_la_prag(e, self.cal, z, 0, D("98.00"), D("0.25"), z[4])
        self.assertEqual((zi_v, la_prag), (date(2026, 10, 7), True))
        self.assertAlmostEqual(pret_v, randament.pret_net(e, tinta, date(2026, 10, 9)), places=10)
        self.assertTrue(D(99) < pret_v < D("99.10"))
        # fără zi care să ajungă la țintă: ieșirea la prețul mediu din ziua plasei
        self.assertEqual(ex.vanzare_la_prag(e, self.cal, z[:3] + z[4:], 0, D("98.00"), D("0.25"), z[4]),
                         (date(2026, 10, 30), D("98.10"), False))

    def test_zilele_editiei(self):
        e = [emisiuni.Editie(date(2026, 10, 2), date(2026, 10, 9), "x")]
        self.assertTrue(ex.in_editie(date(2026, 9, 22), e))
        self.assertIsNone(ex.in_editie(date(2026, 9, 21), e))      # înaintea primei ediții cunoscute: necunoscut
        self.assertTrue(ex.in_editie(date(2026, 10, 9), e))
        self.assertIs(ex.in_editie(date(2026, 10, 10), e), False)
        doua = [emisiuni.Editie(date(2026, 8, 3), date(2026, 8, 10), "y"), *e]
        self.assertIs(ex.in_editie(date(2026, 9, 21), doua), False)


class InEuro(unittest.TestCase):
    """Datoria 21: același exercițiu pe emisiunile în euro, cu rezultatul și în lei la cursul BNR."""

    def test_piata_in_euro(self):
        pt = ex.piata("EUR")
        self.assertEqual(len(pt.lista), 63)
        self.assertTrue(all(s.endswith("E") for s in pt.lista))
        self.assertEqual(pt.profil.cheie, "fidelis_eur_din_2025")
        self.assertFalse(pt.calendar.lucratoare(date(2026, 4, 3)))
        with self.assertRaises(ValueError):
            ex.piata("USD")

    def test_in_lei_la_cursul_bnr(self):
        """(1 + r) × curs la vânzare / curs la cumpărare − 1; cursurile BNR din fișierul 2026."""
        from mymoneylab import curs_bnr
        k = curs_bnr.incarca()
        caz = ex.Caz(date(2026, 3, 2), D("100"), D("1"), False, date(2026, 3, 30))
        c, v = (k.curs("EUR", z, ex.REGULA_CURS).valoare for z in (caz.zi, caz.vanzare))
        r, pe_an = ex.in_lei(caz, k, ex.piata("EUR").calendar)
        self.assertEqual(r, (D("1.01") * v / c - 1) * 100)
        self.assertEqual(pe_an, ex.pe_an(ex.piata("EUR").calendar, ex.Caz(caz.zi, caz.pret, r, False, caz.vanzare)))

    def test_raportul_pe_o_emisiune(self):
        text = ex.raport(["R2702AE", "R2706A"], cantitate=1, moneda="EUR")
        self.assertIn("media, în lei BNR", text)
        self.assertIn("R2702AE (cupon 4.0000%", text)
        self.assertIn("R2706A: nu e emisiune în euro din 2025", text)
        self.assertNotIn("refuzate", text)


if __name__ == "__main__":
    unittest.main()
