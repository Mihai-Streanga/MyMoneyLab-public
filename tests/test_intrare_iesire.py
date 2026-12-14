# tests/test_intrare_iesire.py — prețul de intrare și de ieșire (regula validată de autor, 17.11.2026)
import unittest
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from mymoneylab import costuri, curs_bnr, fisa_actiune, intrare_iesire as ii, studiul_zilei, tehnic

ZI = date(2026, 11, 16)
AZI = date(2026, 11, 17)


def _cv():
    return curs_bnr.incarca().curs("EUR", ZI, curs_bnr.IN_ZIUA).valoare


class Grila(unittest.TestCase):
    def test_pasul_si_rotunjirile(self):
        s = tehnic.serie("TGN").pana(ZI)
        self.assertEqual(ii.pasul(s.c), 0.1)                       # toate închiderile ultimului an, din 10 în 10 bani
        self.assertEqual((ii.sus(86.0667, 0.1), ii.jos(82.5719, 0.1)), (86.1, 82.5))
        self.assertEqual((ii.sub(91.5667, 0.1), ii.sub(91.5, 0.1), ii.sub(0.1755, 0.0005)), (91.5, 91.4, 0.175))

    def test_pragul_pe_zile_e_cel_din_capitol(self):
        s = tehnic.serie("TGN").pana(ZI)
        ps = ii.prag_serie(s.h, s.l, s.c)
        self.assertAlmostEqual(ps[-1], tehnic.prag_iesire(s.h, s.l, s.c)[0], 9)
        for j in (600, 1500, 2300):                               # ce se știa la închiderea zilei j
            t = s.pana(s.zile[j])
            self.assertAlmostEqual(ps[j], tehnic.prag_iesire(t.h, t.l, t.c)[0], 9)


class Regula(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = tehnic.serie("TGN").pana(ZI)
        cls.niv = ii.niveluri(cls.s)
        cls.profil = costuri.incarca_profiluri()[fisa_actiune.PROFIL]
        cls.cv = _cv()

    def test_nivelurile_tgn(self):
        n = self.niv
        self.assertEqual((round(n.suport, 2), round(n.prag, 2), n.trend), (86.07, 82.57, tehnic.FARA))
        self.assertEqual([round(r, 2) for r in n.rezistente], [87.1, 89.0, 91.57, 93.3, 95.47, 99.45])

    def test_fara_cont_tinta_si_opririle(self):
        a = ii.intrare(self.niv, self.profil, self.cv, AZI)
        self.assertEqual((a.intrare, a.prag, a.cantitate, a.opriri), (86.1, 82.5, 174, ()))
        self.assertEqual(a.tinta.ordin, 99.4)                     # 95,40 dă sub 2 ori pierderea, după costuri
        self.assertTrue(all(t.raport < 2 for t in a.trepte if t.ordin < 99.4))
        b = ii.intrare(self.niv, self.profil, self.cv, AZI, pana_la_rezultate=4)
        self.assertIn("rezultatele vin peste 4 ședințe", b.opriri[0])
        jos_ = ii.intrare(ii.Niveluri(ZI, 86.6, 0.1, 86.07, (99.45,), 82.57, tehnic.JOS), self.profil, self.cv, AZI)
        self.assertIn("trendul e în coborâre", jos_.opriri)

    def test_cantitatea_in_limita_e_cea_mai_mare(self):
        poz = SimpleNamespace(cantitate=40, platit=Decimal("3496.91"), executii=(SimpleNamespace(zi=date(2026, 11, 9)),),
                              curs_vanzare=SimpleNamespace(valoare=self.cv))
        a = ii.intrare(self.niv, self.profil, self.cv, AZI, Decimal("34788.46"), poz)
        self.assertEqual(a.limita, Decimal("347.88"))
        pierd = lambda n: ii._pierdere_toata(self.profil, poz, n, a.intrare, a.prag, self.cv, AZI)
        self.assertLessEqual(pierd(a.cantitate), a.limita)
        self.assertGreater(pierd(a.cantitate + 1), a.limita)
        self.assertEqual(a.pierdere_toata, pierd(a.cantitate))
        self.assertLess(a.break_even_nou, Decimal("87.7965"))    # noile, sub prețul mediu: break-even-ul scade

    def test_daca_detii(self):
        poz = SimpleNamespace(cantitate=40, platit=Decimal("3496.91"), executii=(SimpleNamespace(zi=date(2026, 11, 9)),),
                              curs_vanzare=SimpleNamespace(valoare=self.cv))
        b = ii.iesire(self.s, self.niv, poz, self.profil, AZI, Decimal("92.4644"))
        self.assertEqual((b.prag, b.rezistenta, b.ordin, b.atins), (82.5, 93.3, 93.2, False))
        self.assertLess(b.pl_prag, 0)
        self.assertGreater(b.pl_ordin, b.pl_vanzare)              # 93,20 e peste 92,46


class Proba(unittest.TestCase):
    def test_tgn_si_cele_22_de_titluri(self):
        # cifrele din docs/Intrare-iesire-proba.md și de pe pagină (`pagina.PROBA_INTRARE`)
        cv, profiluri, toate = _cv(), costuri.incarca_profiluri(), []
        for sim in dict.fromkeys(("TGN",) + studiul_zilei.TITLURI):
            tr_ = ii.proba(tehnic.serie(sim).pana(ZI), ii.rezultate_lui(sim), profiluri[fisa_actiune.profil_cost(sim)],
                           cv, AZI)
            if sim == "TGN":
                self.assertEqual((len(tr_), sum(x.motiv == "țintă" for x in tr_)), (20, 3))
            toate += tr_
        self.assertEqual((len(toate), sum(x.net > 0 for x in toate), sum(x.motiv == "țintă" for x in toate)),
                         (296, 73, 46))
        self.assertTrue(all(x.intrare_zi > x.semnal and x.iesire_zi >= x.intrare_zi for x in toate))


if __name__ == "__main__":
    unittest.main()
