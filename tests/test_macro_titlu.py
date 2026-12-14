"""Scorul macro pe titlu (`macro_titlu`; cererea autorului, 16.11.2026: macro individualizat pe TGN, în analiza lui;
„Macro” sus, în bara de navigare, înaintea lui „Manualul”)."""
import unittest

from mymoneylab import analize, macro_scor as m, macro_titlu as mt, pagina
from mymoneylab.macro_titlu import LA_FEL, ZERO, PeTitlu


class TestReguli(unittest.TestCase):
    def test_fiecare_rand_general_are_o_regula(self):
        for s, rr in mt.TITLURI.items():
            with self.subTest(titlu=s):
                self.assertEqual(sorted(r.ce for r in rr), sorted(f.ce for f in m.FACTORI))
                self.assertTrue(all(r.cum in (LA_FEL, ZERO) and r.motiv for r in rr))

    def test_la_fel_ia_punctul_general_zero_da_zero(self):
        for f in m.FACTORI:
            for i in range(len(m.COLOANE)):
                self.assertEqual(mt.punct(f, PeTitlu(f.ce, LA_FEL, "x"), i), m.punct(f, i)[0])
                self.assertEqual(mt.punct(f, PeTitlu(f.ce, ZERO, "x"), i), 0)

    def test_scorul_e_suma_si_diferentele_se_vad(self):
        st = mt.scor("TGN")
        dif = mt.diferite("TGN")
        for i in range(len(m.COLOANE)):
            delta = sum(t - g for _, d in dif for c, g, t in d if c == m.COLOANE[i])
            self.assertEqual(st[i], m.scor()[i] + delta)

    def test_tgn_acum(self):
        # ediția 16.11.2026: petrolul (+1) și gazele (−1) nu ating TGN; se anulează
        self.assertEqual({f.ce for f, _ in mt.diferite("TGN")}, {"petrolul Brent", "gazele în Europa (TTF)"})
        self.assertEqual(mt.scor("TGN"), m.scor())
        self.assertEqual(mt.maxim("TGN"), m.maxim() - 2)     # petrolul și gazele nu o ating: 22 − 1 − 1

    def test_cote_tarif_pe_tona(self):
        # Conpet încasează un tarif pe tonă, oricare ar fi prețul țițeiului; energia, 3% din venituri
        self.assertEqual({f.ce for f, _ in mt.diferite("COTE")}, {"petrolul Brent", "gazele în Europa (TTF)"})
        self.assertEqual((mt.scor("COTE"), mt.maxim("COTE")), (m.scor(), m.maxim() - 2))
        self.assertTrue(all("p. " in r.motiv or "rândul " in r.motiv or "nemăsurat" in r.motiv
                            for r in mt.TITLURI["COTE"]))

    def test_oil_tarif_si_credite_pe_robor(self):
        # Oil Terminal încasează tarife ANRM, oricare ar fi prețul produsului; utilitățile, 2,8% din venituri
        self.assertEqual({f.ce for f, _ in mt.diferite("OIL")}, {"petrolul Brent", "gazele în Europa (TTF)"})
        self.assertEqual((mt.scor("OIL"), mt.maxim("OIL")), (m.scor(), m.maxim() - 2))
        self.assertTrue(all("p. " in r.motiv or "rândul " in r.motiv or "nemăsurat" in r.motiv
                            for r in mt.TITLURI["OIL"]))
        self.assertIn("ROBOR", dict((r.ce, r.motiv) for r in mt.TITLURI["OIL"])["dobânda BNR"])

    def test_ptr_clientii_castiga_din_petrol_si_gaze(self):
        # Rompetrol Well Services lucrează la sondele OMV Petrom și Romgaz: petrolul și gazele scumpe îi ajută clienții
        self.assertEqual({f.ce for f, _ in mt.diferite("PTR")}, {"petrolul Brent", "gazele în Europa (TTF)"})
        self.assertEqual((mt.scor("PTR"), mt.maxim("PTR")), (m.scor(), m.maxim() - 2))
        self.assertTrue(all("p. " in r.motiv or "rândul " in r.motiv or "nemăsurat" in r.motiv
                            for r in mt.TITLURI["PTR"]))
        motive = dict((r.ce, r.motiv) for r in mt.TITLURI["PTR"])
        self.assertIn("cash pooling", motive["dobânda BNR"])
        self.assertIn("măsurile fiscale", motive["deficitul bugetar și guvernul"])


class TestPagina(unittest.TestCase):
    def test_tabelul_intra_in_analiza_tgn(self):
        self.assertIn("{{scor-macro}}", analize.cale("TGN").read_text(encoding="utf-8"))
        h = pagina.html_fundamentala("TGN")[1]
        self.assertNotIn("{{scor-macro}}", h)
        self.assertEqual(h.count('class="scor-macro"'), 2)   # scorul, apoi „cât contează” (pasul 7)
        self.assertIn("Scorul macro pe TGN", h)
        self.assertEqual(h.count("class=schimbat"), len(mt.diferite("TGN")))

    def test_titlu_fara_reguli(self):
        # planul fișelor pe firme, pasul 2: punctul general pe fiecare rând, marcat, nu tabel gol
        h = pagina.tabel_macro_titlu("XYZ")
        self.assertIn("nu e încă scris", h)
        self.assertEqual(h.count(mt.NESCRIS), len(mt.reguli("XYZ")))
        self.assertNotIn("class=schimbat", h)
        self.assertFalse(mt.scris("XYZ"))
        self.assertEqual(mt.scor("XYZ"), tuple(sum(m.punct(f, i)[0] for f in m.FACTORI) for i in range(len(m.COLOANE))))

    def test_analize_sus_inaintea_manualului(self):
        # autorul, 16.11.2026: „vreau sus, înainte de Manualul”; din 18.11.2026, „Analize” în locul lui „Macro”
        h = [x for x, _ in pagina.SECTIUNI]
        self.assertLess(h.index("/analize"), h.index("/manual"))
        self.assertEqual(h.index("/analize") + 1, h.index("/forecasturi"))   # „Forecast”, lângă analize (20.11.2026)
        self.assertNotIn(pagina.MACRO, h)
        _, corp = pagina.raspuns_capitol("macro")
        self.assertIn('<a href="/analize" class="activ">Analize</a>', corp)
        self.assertNotIn('<a href="/manual" class="activ">', corp)
        _, corp = pagina.raspuns_capitol("fundamentala")
        self.assertIn('<a href="/manual" class="activ">Manualul</a>', corp)


if __name__ == "__main__":
    unittest.main()


class TestDatoria31(unittest.TestCase):
    """Capitolul macro după datoria 31 (autorul, 17.11.2026; pasul 5 al analizei macro, 19.11.2026)."""

    def test_numele_standard_pe_fiecare_rand(self):
        self.assertEqual(set(m.STANDARD), {f.ce for f in m.FACTORI})
        self.assertTrue(all(f.standard for f in m.FACTORI))
        self.assertIn("VIX", next(f for f in m.FACTORI if f.ce == "indicele fricii (VIX)").standard)

    def test_ponderea_si_maximul_spuse_clar(self):
        h = pagina._tabel_scor_macro()
        self.assertIn("de la −3 la +3", h)
        self.assertIn("de la −1 la +1", h)
        self.assertIn(f"din maximum ±{m.maxim()}", h)
        self.assertIn("policy rate", h)
        self.assertNotIn('<td class="pct">3</td>', h)
        t = pagina.tabel_macro_titlu("TGN")
        self.assertIn(f"Scorul macro general</b>, din maximum ±{m.maxim()}", t)

    def test_capitolul_fara_exemple_pe_tgn(self):
        from mymoneylab import manual
        text = repr(manual.MACRO)
        # singura apariție rămasă: componența BET (un fapt despre indice, nu un exemplu pe o firmă)
        self.assertEqual(text.count("TGN"), 1)
        self.assertIn("SNP, SNG, H2O, EL, TGN, SNN, TEL", text)


class PasulSapte(unittest.TestCase):
    """Planul macro, pasul 7: proba șablonului pe TGN."""

    def test_scorul_trecut_pune_pe_zero_randurile_care_nu_o_ating(self):
        from mymoneylab import macro_scor as m
        zero = {r.ce for r in mt.TITLURI["TGN"] if r.cum == mt.ZERO}
        asteptat = tuple(sum(p[i] for ce, (p, _) in m.TRECUTA.items() if ce not in zero) for i in range(5))
        self.assertEqual(mt.scor_trecut("TGN"), asteptat)

    def test_fisa_are_editia_masuratoarea_si_stirile_numai_pe_randurile_atinse(self):
        from datetime import date
        from unittest import mock
        from mymoneylab import pagina
        stiri = {"petrolul Brent": [("2026-11-19", "Petrolul scade")],
                 "deficitul bugetar și guvernul": [("2026-11-19", "Necesarul de finantare scade")]}
        with mock.patch.object(pagina, "_stiri_pe_randuri", return_value=stiri):
            h = pagina.tabel_macro_titlu("TGN")
        self.assertIn("Față de ediția trecută", h)
        self.assertIn("Cât contează fiecare factor, pe TGN lângă BET", h)
        self.assertIn("Necesarul de finantare scade", h)
        self.assertNotIn("Petrolul scade", h)          # petrolul nu atinge TGN


class PeTitluMasurat(unittest.TestCase):
    def test_bet_si_titlul_pe_aceleasi_randuri(self):
        from datetime import date
        from mymoneylab import macro_factori as mf
        mm = mf.pe_titlu("TGN", date.today())
        self.assertTrue(mm)
        for x in mm:
            self.assertEqual({x.bet.ce, x.titlu.ce, x.titlu_fara_2020.ce}, {x.ce})
            self.assertEqual(x.titlu.ritm, "lunar")
            self.assertEqual(x.titlu_fara_2020.fara, "2020")
