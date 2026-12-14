"""Raportul pe o emisiune și pe toate: cifrele recalculate independent, potrivirea cu modulele, formulele la vedere."""
import re
import unittest
from datetime import date
from decimal import Decimal as D

from unittest import mock

from mymoneylab import emisiuni, istoric_lipit, raport
from tests import fara_referinte
from mymoneylab.istoric_bvb import Istoric

ZI = date(2026, 11, 2)


class PeZiuaReala(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zi, rez = raport.rapoarte(ZI)
        cls.r = {r.simbol: r for r in rez}

    def test_dobanda_si_pretul_brut(self):
        r = self.r["R3606A"]
        # 7,60 lei × zilele de la emisiune (25.06.2026) la decontare (4.11.2026) / 365
        self.assertEqual(r.decontare, date(2026, 11, 4))
        self.assertAlmostEqual(float(r.dobanda), 7.6 * (date(2026, 11, 4) - date(2026, 6, 25)).days / 365, places=10)
        self.assertEqual(r.pret.inchidere, D("98.6000"))
        self.assertEqual(r.brut, r.pret.inchidere + r.dobanda)

    def test_randamentul_si_durata_recalculate_in_float(self):
        r = self.r["R3606A"]
        dec, y = date(2026, 11, 4), float(r.y) / 100
        plati = [(date(an, 6, 25), 7.6 + (100 if an == 2036 else 0)) for an in range(2027, 2037)]
        vp = [((zi - dec).days / 365, f / (1 + y) ** ((zi - dec).days / 365)) for zi, f in plati]
        self.assertAlmostEqual(sum(v for _, v in vp), float(r.brut), places=6)
        d = sum(t * v for t, v in vp) / sum(v for _, v in vp)
        self.assertAlmostEqual(float(r.macaulay), d, places=8)
        self.assertAlmostEqual(float(r.modificata), d / (1 + y), places=8)
        self.assertEqual(len(r.fluxuri), 10)

    def test_ca_modulele_luate_separat(self):
        # `py -m mymoneylab.curba 2026-11-02`, `lichiditate`, `durata R3606A`, rulate pe 2.11.2026
        r = self.r["R3606A"]
        zi_c, _, a, n = r.curba
        # 50 de emisiuni pe curbă de la datele de referință de pe bvb.ro (9.11.2026; înainte 46: 7,742, 0,054, 0,35);
        # curba și abaterea, refăcute independent cu regula lui Cramer, în float: 7,7544, +0,0409
        self.assertEqual((zi_c, n), (ZI, 50))
        self.assertEqual((round(a.pe_curba, 3), round(a.puncte, 3), round(a.lei, 2)),
                         (D("7.754"), D("0.041"), D("0.27")))
        l = r.lichiditate
        self.assertEqual((l.zile_cu_tranzactii, l.zile_bursa, l.volum_median, l.zile_acoperite), (69, 92, 80, 31))
        # acoperite: 42 la 5.000 de lei, 31 la 10.000 (suma autorului din 8.11.2026); renumărate din istoricul lipit,
        # zi cu zi, fără `lichiditate.py`
        octombrie, = [pe for pe in r.editii if pe.editie.inceput == date(2026, 10, 2)]
        x = octombrie.efect
        self.assertEqual((round(x.estimat(x.delta_editie), 2), round(x.observat[0], 2)), (D("-1.68"), D("-1.82")))

    def test_fiecare_cifra_cu_formula_si_calendarul(self):
        t = raport.text(self.r["R3606A"])
        for i in range(1, 9):
            self.assertTrue(any(x.startswith(f"{i}. ") for x in t), i)
        linia = {x[:2]: x for x in t if x[:1].isdigit()}
        for i in "23456":
            self.assertIn("=", linia[f"{i}."], i)
        self.assertIn("2,7485 lei = 7,6000 × 132 / 365", "\n".join(t))
        # proba fără agent (8.11.2026): autorul a citit dobânda titlului ca dobânda lui
        self.assertIn("   E dobânda titlului, nu a ta: de la emisiune (25.06.2026), oricine l-ar fi ținut", t[t.index(
            next(x for x in t if x.startswith("2. "))) + 1])     # R3606A, emisă 25.06.2026: niciun cupon încă
        cu_cupon = raport.text(self.r["R2709A"])                     # cuponul plătit în 17.09.2026
        self.assertIn("nu a ta: de la ultimul cupon (17.09.2026)", "\n".join(cu_cupon))
        self.assertIn("ipoteză, netestată", linia["8."])
        self.assertIn("   Cuponul următor: 25.06.2027, peste 235 de zile calendaristice", "\n".join(t))
        self.assertFalse([x for x in t if re.search(r"\d\.\d{4}", re.sub(r"\d\d\.\d\d\.\d{4}", "", x))],
                         "numerele se scriu cu virgulă; zilele, ZZ.LL.AAAA")
        self.assertNotIn("recomand", "\n".join(t).lower().replace("fără recomandări", ""))

    def test_pretul_din_ultima_zi_si_curba_ei(self):
        r = self.r["R2709A"]
        self.assertEqual((r.pret.zi, r.curba[0]), (date(2026, 10, 29), date(2026, 10, 29)))
        self.assertEqual(round(r.curba[2].puncte, 3), D("0.784"))   # Cramer, pe 29.10: +0,7845 (+0,780 înainte)
        self.assertIn("nu s-a tranzacționat în 02.11.2026", "\n".join(raport.text(r)))

    def test_refuzul_se_spune_nu_se_ghiceste(self):
        # R2711A, fără data de referință (din 9.11.2026, `emisiuni.json` o are; aici scoasă)
        lista = fara_referinte(emisiuni.incarca(), "R2711A")
        with mock.patch.object(raport.emisiuni, "incarca", return_value=lista):
            _, (r,) = raport.rapoarte(ZI, ["R2711A"])
        self.assertIsNone(r.y)
        self.assertIn("data de referință", r.refuzat)
        self.assertTrue(any(x.startswith("2–4. ") and "refuzate" in x for x in raport.text(r)))

    def test_emiterea_si_anii_dupa_simbol(self):
        # R3202A: emisă 18.02.2026, scadența 18.02.2032 (emisiuni.json: scadența și listarea din 19.02.2026)
        (_, c), = [x for x in raport.randuri_tabel(self.r.values())[0] if x[0].simbol == "R3202A"]
        self.assertEqual(raport.COLOANE[:4], ("simbol", "emisă", "ani", "scadența"))
        self.assertEqual(c[:4], ("R3202A", "18.02.2026", "6", "18.02.2032"))

    def test_tabelul_pe_toate(self):
        t = raport.tabel(self.zi, list(self.r.values()))
        randuri = [x for x in t if re.match(r"\s*\d+ R\d", x)]
        cu_y = [r for r in self.r.values() if r.y is not None]
        self.assertEqual(len(randuri), len(cu_y))
        y = [D(x.split()[1 + raport.COLOANE.index("y %")].replace(",", ".").replace("−", "-")) for x in randuri]
        self.assertEqual(y, sorted(y, reverse=True))
        self.assertIn("Formulele:", t)
        self.assertFalse(any("refuzat" in x for x in t))           # din 9.11.2026, toate au data de referință
        with mock.patch.object(raport.emisiuni, "incarca", return_value=fara_referinte(emisiuni.incarca(), "R2711A")):
            _, (refuzat,) = raport.rapoarte(ZI, ["R2711A"])
        t = raport.tabel(self.zi, [r for r in self.r.values() if r.simbol != "R2711A"] + [refuzat])
        self.assertTrue(any("R2711A  refuzat" in x for x in t))
        self.assertTrue(any(f"Calendarul: {raport.NOTA_CALENDAR}" in x for x in t))


class ZiuaTrecuta(unittest.TestCase):
    def test_nu_vede_ce_a_urmat(self):
        _, (r,) = raport.rapoarte(date(2026, 10, 30), ["R3606A"])
        self.assertLessEqual(r.pret.zi, date(2026, 10, 30))
        self.assertEqual(r.lichiditate.sfarsit, date(2026, 10, 30))
        self.assertEqual(r.decontare, date(2026, 11, 3))

    def test_emisiune_necunoscuta(self):
        with self.assertRaisesRegex(ValueError, "R9999Z"):
            raport.rapoarte(ZI, ["R9999Z"])

    def test_pana_la(self):
        zile = tuple(type("Z", (), {"zi": date(2026, 10, d)})() for d in (31, 30, 29))
        self.assertEqual([z.zi.day for z in istoric_lipit.pana_la(Istoric("X", zile, "s"), date(2026, 10, 30)).zile],
                         [30, 29])


if __name__ == "__main__":
    unittest.main()
