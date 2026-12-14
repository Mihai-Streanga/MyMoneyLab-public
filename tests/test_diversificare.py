"""`diversificare`: formulele din capul modulului, refăcute de mână pe conturi mici; nu citesc `date/personal/`."""
import unittest
from datetime import date, timedelta
from decimal import Decimal

from mymoneylab import diversificare as D
from mymoneylab.istoric_actiuni import Zi

PANA = date(2026, 11, 17)          # marți; ultima vineri încheiată: 13.11.2026


def zi(d: date, p: float) -> Zi:
    x = Decimal(str(p))
    return Zi(data=d, deschidere=x, minim=x, maxim=x, inchidere=x, volum=1, valoare=x, tranzactii=1,
              inchidere_ajustata=x)


def serie(randamente: list, pana: date = PANA) -> list:
    """Prețuri de vineri, cu randamentele date, care se termină pe ultima vineri încheiată."""
    v = D.vinerea(D.saptamani(pana)[-1])
    pp = [100.0]
    for r in randamente:
        pp.append(pp[-1] * (1 + r))
    n = len(pp)
    return [zi(v - timedelta(weeks=n - 1 - k), p) for k, p in enumerate(pp)]


class Parti(unittest.TestCase):
    def test_prin_fond_desparte_numai_etf_ul_pe_bet(self):
        r = D.prin_fond({"TGN": 100, "TVBETETF": 200, "ALTETF": 50}, {"TGN": 0.25, "TLV": 0.75})
        self.assertEqual(r, {"TGN": 150.0, "TLV": 150.0, "ALTETF": 50.0})

    def test_numar_efectiv(self):
        self.assertAlmostEqual(D.numar_efectiv(D.parti({"a": 1, "b": 1, "c": 1, "d": 1})), 4)
        self.assertAlmostEqual(D.numar_efectiv({"a": 0.5, "b": 0.25, "c": 0.25}), 1 / 0.375)
        self.assertIsNone(D.numar_efectiv({}))

    def test_depasiri(self):
        p = {"A": 0.25, "B": 0.20, "C": 0.30, "E": 0.25}
        self.assertEqual(D.depasiri(p, [["B", "C"], ["A", "E"]]),
                         (("titlu", "C", 0.30), ("titlu", "A", 0.25), ("titlu", "E", 0.25), ("grup", ("B", "C"), 0.5),
                          ("grup", ("A", "E"), 0.5)))


class Saptamani(unittest.TestCase):
    def test_numai_cele_incheiate(self):
        s = D.saptamani(PANA, 2)
        self.assertEqual([D.vinerea(x) for x in s], [date(2026, 10, 30), date(2026, 11, 6), date(2026, 11, 13)])
        self.assertEqual(D.vinerea(D.saptamani(date(2026, 11, 13), 0)[0]), date(2026, 11, 13))

    def test_pretul_ramane_fara_tranzactii_si_lipseste_fara_istoric(self):
        s = D.saptamani(PANA, 2)
        z = [zi(date(2026, 10, 28), 10), zi(date(2026, 11, 11), 12)]
        self.assertEqual(D.preturi(z, s), [10.0, 10.0, 12.0])
        self.assertIsNone(D.preturi([zi(date(2026, 11, 2), 10)], s))


class Risc(unittest.TestCase):
    def test_saptamana_proasta_a_sasea_din_104(self):
        r = [-(k + 1) / 1000 for k in range(104)]              # pierderile, pe 1.000 lei: 1, 2, …, 104 lei
        z = {"X": serie(r)}
        s, cea, scade, vin, lipsa = D.risc({"X": 1000.0}, z, PANA)
        self.assertEqual((round(s, 6), round(cea, 6), lipsa, vin), (99.0, 104.0, "", date(2026, 11, 13)))
        self.assertAlmostEqual(scade, 0)                       # un singur titlu: nimic nu se anulează

    def test_doua_titluri_care_se_anuleaza(self):
        r = [0.01 if k % 2 else -0.01 for k in range(104)]
        z = {"X": serie(r), "Y": serie([-x for x in r])}
        s, cea, scade, _, _ = D.risc({"X": 500.0, "Y": 500.0}, z, PANA)
        self.assertAlmostEqual(s, 0)
        self.assertAlmostEqual(scade, 1)

    def test_istoric_scurt(self):
        z = {"X": serie([0.0] * 50)}
        self.assertIn("104", D.risc({"X": 1.0}, z, PANA)[4])


class Nota(unittest.TestCase):
    def test_pragul_de_10_la_suta(self):
        self.assertEqual(D.noteaza(89, 100, False), D.VARIETATE)
        self.assertEqual(D.noteaza(90, 100, False), D.VARIETATE)
        self.assertEqual(D.noteaza(95, 100, False), D.PIATA)
        self.assertEqual(D.noteaza(110, 100, False), D.CONCENTREAZA)
        self.assertEqual(D.noteaza(50, 100, True), D.CONCENTREAZA)
        self.assertEqual(D.noteaza(-12, -10, False), D.VARIETATE)
        self.assertEqual(D.noteaza(0, 0, False), D.PIATA)
        self.assertEqual(D.noteaza(0, 0, True), D.CONCENTREAZA)     # |Δ_B| când riscul scade și cu ETF-ul

    def test_pe_un_cont_mic(self):
        r = [0.02 if k % 2 else -0.02 for k in range(104)]
        z = {"A": serie(r), "TVBETETF": serie([x / 2 for x in r]), "C": serie([-x for x in r]), "E": serie([0.0] * 104)}
        ponderi = {"A": 1.0}
        # acum: 1.000 lei în A și 2.000 într-un titlu fără mișcare; săptămâna proastă 20 lei. C (invers lui A) o scade la 10; ETF-ul o urcă la 25; A, peste 20%, nu e al cumpărării
        n = D.nota({"A": 1000, "E": 2000}, "C", 500, PANA, ponderi, [], z)
        self.assertEqual((round(n.s_acum, 6), round(n.s_a, 6), round(n.s_b, 6), n.nota), (20.0, 10.0, 25.0, D.VARIETATE))
        self.assertAlmostEqual(n.parte_titlu, 500 / 3500)
        n = D.nota({"A": 1000}, "A", 500, PANA, ponderi, [], z)
        self.assertEqual(n.nota, D.CONCENTREAZA)
        self.assertIsNone(D.nota({"A": 1000}, "TVBETETF", 500, PANA, ponderi, [], z).nota)

    def test_limita_grupului_concentreaza(self):
        r = [0.02 if k % 2 else -0.02 for k in range(104)]
        z = {"A": serie(r), "TVBETETF": serie(r), "B": serie([-x for x in r]), "E": serie([0.0] * 104)}
        cont = {"A": 300, "E": 300, "F": 0}
        z["F"] = serie([0.0] * 104)
        n = D.nota(cont, "B", 300, PANA, {"E": 1.0}, [["A", "B"]], z)
        self.assertEqual(n.grup, (("A", "B"), 600 / 900))
        self.assertEqual(n.nota, D.CONCENTREAZA)


class Imagine(unittest.TestCase):
    def test_imagine_si_textul(self):
        r = [0.01 if k % 3 else -0.03 for k in range(104)]
        z = {"A": serie(r), "TVBETETF": serie(r)}
        im = D.imagine({"A": 600, "TVBETETF": 400}, 500, 1000, PANA, {"A": 0.5, "B": 0.5}, [["A", "B"]], z)
        self.assertEqual(im.parti, {"A": 0.8, "B": 0.2})
        self.assertEqual(im.total, 2500)
        self.assertEqual(im.grupuri, [(("A", "B"), ("A", "B"), 1.0)])
        self.assertAlmostEqual(im.s, 30)
        self.assertTrue(any("grup" in x for x in D.text(im)))

    def test_standardul(self):
        # A pierde de două ori cât ETF-ul în fiecare săptămână proastă: pe 1.000 lei, S = 60 lei față de 30 de lei
        r = [0.01 if k % 3 else -0.03 for k in range(104)]
        z = {"A": serie([2 * x for x in r]), "TVBETETF": serie(r)}
        im = D.imagine({"A": 1000}, 0, 0, PANA, {"A": 1.0}, [], z)
        self.assertAlmostEqual(im.s, 60)
        self.assertAlmostEqual(im.s_standard, 30)
        self.assertAlmostEqual(im.atinge, 0.5)
        self.assertTrue(any("cât din standard atingi: 50,0%" in x for x in D.text(im)))
        tot_etf = D.imagine({"TVBETETF": 1000}, 0, 0, PANA, {"A": 1.0}, [], z)
        self.assertAlmostEqual(tot_etf.atinge, 1.0)                           # contul care e chiar standardul
        fara = D.imagine({"A": 1000}, 0, 0, PANA, {"A": 1.0}, [], {"A": z["A"]})
        self.assertIsNone(fara.atinge)                                        # ETF-ul fără istoric: nicio cifră

    def test_propozitia_pe_banda_marjei(self):
        self.assertEqual([D.propozitia(x) for x in (1.11, 1.1, 0.9, 0.89, None)],
                         [D.STANDARD[0], D.STANDARD[1], D.STANDARD[1], D.STANDARD[2], ""])


if __name__ == "__main__":
    unittest.main()


class Pagina(unittest.TestCase):
    """Chenarul de pe prima pagină și rândul „Dacă mai cumperi”, pe un cont închipuit (prețurile din `date/piata/`)."""

    @classmethod
    def setUpClass(cls):
        from types import SimpleNamespace as N
        from mymoneylab import pagina
        cls.pagina = pagina
        poz = [N(simbol="TGN", cantitate=10, pret_piata=Decimal("80"), cost_mediu=Decimal("70")),
               N(simbol="TVBETETF", cantitate=10, pret_piata=None, cost_mediu=Decimal("50")),
               N(simbol="R2709A", cantitate=5, pret_piata=Decimal("100"), cost_mediu=Decimal("100"))]
        cls.p = N(pozitii=poz, cash=Decimal("400"))

    def test_contul(self):
        act, fid, bani = self.pagina.cont_diversificare(self.p)
        self.assertEqual((act, fid, bani), ({"TGN": 800.0, "TVBETETF": 500.0}, 500.0, 400.0))
        self.assertIsNone(self.pagina.cont_diversificare(None))

    def test_pagina_ponderi(self):
        # mutată de pe prima pagină pe „Ponderi”, după Fidelis (autorul, 18.11.2026)
        h = self.pagina.html_ponderi(self.p)
        for x in ("Ce ai în cont", "Pe firme, cu ce ai prin ETF-ul pe BET", "Riscul tău față de piață",
                  "capitol=diversificare#s6", "Titluri de stat Fidelis", "Numerar", "o poziție",
                  "Numărul echivalent de firme", "Pierderea într-o săptămână rea", "⚠ peste",
                  "/manual?capitol=diversificare", self.pagina.PROBA_DIVERSIFICARE[0]):
            self.assertIn(x, h)
        self.assertNotIn("de săptămâni", h)
        self.assertNotIn("proast", h)   # „săptămâna proastă” nu se înțelegea (autorul, 18.11.2026)
        self.assertEqual(self.pagina.html_ponderi(None), "")
        nav = [u for u, _ in self.pagina.SECTIUNI]
        self.assertEqual(nav.index("/ponderi"), nav.index("/fidelis") + 1)

    def test_ce_poti_face(self):
        # autorul, 18.11.2026: „la ce folosește până la urmă?” — numai socoteală pe cifrele și limitele aprobate
        x = D.loc_pana_la(0.20, 100.0, 1000.0)
        self.assertAlmostEqual(x, 125.0)
        self.assertAlmostEqual((100 + x) / (1000 + x), 0.20)
        self.assertLess(D.loc_pana_la(0.20, 300.0, 1000.0), 0)          # peste limită: cât trebuie vândut
        # pierderea într-o săptămână rea scade exact în proporția în care se micșorează toate pozițiile
        from datetime import date
        act = {"TGN": 800.0, "TVBETETF": 500.0}
        zile = D.serii(act)
        s1 = D.risc(act, zile, date(2026, 11, 13))[0]
        s2 = D.risc({k: v * 0.4 for k, v in act.items()}, zile, date(2026, 11, 13))[0]
        self.assertAlmostEqual(s2, s1 * 0.4)
        self.assertAlmostEqual(D.actiuni_pentru(s1 * 0.4, s1, 1300.0), 520.0)
        h = self.pagina.html_ponderi(self.p, pierdere=Decimal("1"))
        for x in ("Ce poți face", "Cât mai poți cumpăra", "cel mult <b>1 lei</b>", 'name="pierdere"'):
            self.assertIn(x, h)
        self.assertNotIn('name="pierdere"', self.pagina.html_ponderi(self.p, tipar=True))

    def test_ponderi_in_pdf(self):
        # autorul, 18.11.2026: „nu pot exporta ponderile în PDF”; numai PDF
        h = self.pagina.raspuns_ponderi("")[1]
        self.assertIn(f'href="/rapoarte/fisier?ce={self.pagina.PONDERI}&format=pdf"', h)
        self.assertNotIn("din cont ()", h)    # B72: fără ora citirii contului, fără paranteze goale
        from types import SimpleNamespace as N
        from unittest import mock
        with mock.patch.object(self.pagina, "portofoliul_autorului", lambda: (None, N(copiat=None), "")), \
                mock.patch.object(self.pagina, "html_ponderi", lambda *a, **k: ""):
            self.assertIn("din pozițiile citite din cont.</p>", self.pagina.raspuns_ponderi("")[1])
        cod, _, tip, nume = self.pagina.fisierul(f"ce={self.pagina.PONDERI}&format=xlsx")
        self.assertEqual((cod, tip, nume), (400, None, None))
        # în PDF, procentul lui P/L CONT sub sumă, ca să nu iasă caseta din bandă
        self.assertIn(".banda.sus.pp.acasa .caseta b .pc { display: block; }", self.pagina.export.TIPAR)

    def test_daca_mai_cumperi(self):
        h = self.pagina.html_daca_mai_cumperi("ATB", self.p, None, True)
        self.assertIn("Regula de intrare nu dă o sumă acum", h)
        h = self.pagina.html_daca_mai_cumperi("ATB", self.p, 300.0, False)
        self.assertIn("suma scrisă de tine", h)
        self.assertTrue(any(f"<b>{n}</b>" in h for n in (D.VARIETATE, D.PIATA, D.CONCENTREAZA)), h)
        self.assertIn("Nota n-a trecut proba pe trecut", h)
        self.assertEqual(self.pagina.html_daca_mai_cumperi("ATB", None, 300.0, False), "")
