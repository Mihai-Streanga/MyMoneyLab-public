"""Zona 11, cititorul istoricului BVB; zona 2 verificată pe istoric.

Fișierele sintetice de aici sunt făcute anume: câte unul pe fiecare ramură de eroare a citirii.
Datele reale sunt cele patru fișiere din `date/piata/bvb/istoric/`, aduse de autor de pe bvb.ro
pentru analiza manuală (29 aprilie – 29 octombrie 2026). Datele emisiunilor: `docs/Investitii-trecere.md`.
R3606A, emisă 25.06.2026, e „dedus din date” acolo; aici o confirmă dobânda (abatere sub 0,005 lei).
Data de referință 10.06.2026 e scrisă pentru R2706A; pentru R2706B și R2906A, din aceeași ediție, analiza
spune numai „din 9 iunie fără cupon”: dacă data ar fi alta, zilele din iunie ar ieși diferite cu ~7 lei.
"""
import io
import unittest
import zipfile
from datetime import date
from decimal import Decimal as D

from mymoneylab import dobanda, emisiuni, istoric_bvb, zile_bursa
from mymoneylab.dobanda import DIFERIT, POTRIVIT, REFUZAT, Emisiune
from mymoneylab.istoric_bvb import ANTET

EMISIUNI = {
    "R2706A": Emisiune("R2706A", D("7.35"), date(2025, 6, 19), date(2027, 6, 19), (date(2026, 6, 10),)),
    "R2706B": Emisiune("R2706B", D("8.35"), date(2025, 6, 19), date(2027, 6, 19), (date(2026, 6, 10),)),
    "R2906A": Emisiune("R2906A", D("7.70"), date(2025, 6, 19), date(2029, 6, 19), (date(2026, 6, 10),)),
    "R3606A": Emisiune("R3606A", D("7.60"), date(2026, 6, 25), date(2036, 6, 25)),
}

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


def text(v):
    return f'<c t="inlineStr"><is><t>{v}</t></is></c>'


def numar(v, tip=None):
    t = f' t="{tip}"' if tip else ""
    return f'<c{t} s="63"><v>{v}</v></c>'


RAND_BUN = ("28.10.2026", "REGT", 5, 146, "15.054,38", 1005000, 1002000, 1005000, 1004322, 1002000, "-010")


def rand(valori=RAND_BUN, celule=None):
    if celule is None:
        celule = [text(valori[0]), text(valori[1]), numar(valori[2]), numar(valori[3]), text(valori[4])]
        celule += [numar(v) for v in valori[5:]]
    return "<row>" + "".join(celule) + "</row>"


def xlsx(randuri, antet=ANTET, foaia="xl/worksheets/sheet1.xml"):
    xml = (f'<worksheet xmlns="{NS}"><sheetData>' + "<row>" + "".join(text(a) for a in antet) + "</row>"
           + "".join(randuri) + "</sheetData></worksheet>")
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(foaia, xml)
    return b.getvalue()


class Citire(unittest.TestCase):
    def test_randul_bun(self):
        z = istoric_bvb.citeste(xlsx([rand()]), "X").zile[0]
        self.assertEqual((z.zi, z.volum, z.valoare, z.mediu, z.variatie),
                         (date(2026, 10, 28), 146, D("15054.38"), D("100.4322"), D("-0.10")))

    def test_formele_mici_si_mari(self):
        c = [text("09.10.2026"), text("REGT"), numar(1), numar(9), numar(92349)] + [numar(1002700)] * 5 + [numar(47)]
        self.assertEqual(istoric_bvb.citeste(xlsx([rand(celule=c)]), "X").zile[0].valoare, D("923.49"))
        c[3] = numar("1.169", "n")
        self.assertEqual(istoric_bvb.citeste(xlsx([rand(celule=c)]), "X").zile[0].volum, 1169)
        c[2] = numar("1.038", "n")     # tranzacțiile din ziua alocării din ofertă
        self.assertEqual(istoric_bvb.citeste(xlsx([rand(celule=c)]), "X").zile[0].tranzactii, 1038)

    def test_forme_necunoscute(self):
        for i, v in ((4, numar("923,49", "n")), (4, text("923,49")), (3, numar("1169", "n")),
                     (3, numar(1169)), (8, text("100,43"))):
            c = [text("09.10.2026"), text("REGT"), numar(1), numar(9), numar(92349)] + [numar(1002700)] * 5 + [numar(47)]
            c[i] = v
            with self.subTest(i=i, v=v), self.assertRaisesRegex(ValueError, "formă necunoscută"):
                istoric_bvb.citeste(xlsx([rand(celule=c)]), "X")

    def test_antet_strain(self):
        with self.assertRaisesRegex(ValueError, "antetul"):
            istoric_bvb.citeste(xlsx([rand()], antet=ANTET[:-1] + ("Var",)), "X")

    def test_nu_e_xlsx(self):
        with self.assertRaisesRegex(ValueError, "nu e un fișier xlsx"):
            istoric_bvb.citeste(b"Data;Piata", "X")
        with self.assertRaisesRegex(ValueError, "nu e un fișier xlsx"):
            istoric_bvb.citeste(xlsx([rand()], foaia="xl/worksheets/sheet2.xml"), "X")

    def test_celula_lipsa(self):
        c = [text("28.10.2026"), text("REGT")] + [numar(1)] * 8
        with self.assertRaisesRegex(ValueError, "10 celule"):
            istoric_bvb.citeste(xlsx([rand(celule=c)]), "X")

    def test_zi_dubla(self):
        with self.assertRaisesRegex(ValueError, "de două ori"):
            istoric_bvb.citeste(xlsx([rand(), rand()]), "X")

    def test_gardianul_numara_pe_alt_drum(self):
        # un rând într-un alt spațiu de nume: citirea pe celule nu-l vede, numărătoarea brută da
        strain = rand().replace("<row>", '<row xmlns="urn:alt">')
        with self.assertRaisesRegex(ValueError, "rânduri în XML"):
            istoric_bvb.citeste(xlsx([rand(), strain]), "X")


class DobandaPeIstoric(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cal = zile_bursa.incarca()

    def test_cele_patru_fisiere(self):
        zile = {"R2706A": 125, "R2706B": 126, "R2906A": 46, "R3606A": 68}
        for simbol, e in EMISIUNI.items():
            with self.subTest(simbol=simbol):
                v = dobanda.verifica_istoric(e, istoric_bvb.incarca(simbol), self.cal)
                self.assertEqual(len(v), zile[simbol])
                self.assertEqual([x for x in v if x.stare == DIFERIT], [])
                refuzate = [x for x in v if x.stare == REFUZAT]
                self.assertEqual([(x.zi, x.motiv) for x in refuzate],
                                 [(date(2026, 6, 23), "piața POFB, nu REGT")] if simbol == "R3606A" else [])

    def test_toate_fisierele_din_dosar(self):
        # emisiunile din paginile BVB, fără date de referință în afara celor trei: zilele dinaintea
        # cuponului se refuză, niciuna nu iese diferită
        lista = emisiuni.din_2025(emisiuni.incarca())
        fisiere = sorted(istoric_bvb.DOSAR.glob("*.xlsx"))
        self.assertGreaterEqual(len(fisiere), 20)
        for cale in fisiere:
            with self.subTest(simbol=cale.stem):
                v = dobanda.verifica_istoric(lista[cale.stem].emisiune, istoric_bvb.incarca(cale.stem), self.cal)
                self.assertEqual([x.zi for x in v if x.stare == DIFERIT], [])
                self.assertGreater(sum(x.stare == POTRIVIT for x in v), 0)

    def test_zilele_fara_cupon(self):
        v = {x.zi: x for x in dobanda.verifica_istoric(EMISIUNI["R2706A"], istoric_bvb.incarca("R2706A"),
                                                        self.cal)}
        self.assertGreater(v[date(2026, 6, 8)].observat, 7)    # decontat pe 10.06, cu cupon
        self.assertLess(v[date(2026, 6, 9)].observat, 0)       # decontat pe 11.06, fără cupon
        self.assertEqual(v[date(2026, 6, 9)].stare, POTRIVIT)

    def test_alta_data_de_referinta_iese_diferit(self):
        e = Emisiune("R2706A", D("7.35"), date(2025, 6, 19), date(2027, 6, 19), (date(2026, 6, 12),))
        v = dobanda.verifica_istoric(e, istoric_bvb.incarca("R2706A"), self.cal)
        self.assertEqual(sorted(x.zi for x in v if x.stare == DIFERIT), [date(2026, 6, 9), date(2026, 6, 10)])

    def test_fara_data_de_referinta_zilele_din_iunie_se_refuza(self):
        e = Emisiune("R2706A", D("7.35"), date(2025, 6, 19), date(2027, 6, 19))
        v = dobanda.verifica_istoric(e, istoric_bvb.incarca("R2706A"), self.cal)
        refuzate = [x for x in v if x.stare == REFUZAT]
        self.assertTrue(refuzate)
        self.assertTrue(all(date(2026, 5, 18) <= x.zi <= date(2026, 6, 18) for x in refuzate))
        self.assertTrue(all("trebuie data de referință" in x.motiv for x in refuzate))


if __name__ == "__main__":
    unittest.main()
