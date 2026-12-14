"""Sarcina programată a acțiunilor (`descarca_actiuni.py`): ultima ședință a lunii, pașii serii care sar peste ce e
făcut, ordinea (fără prețurile zilei, jurnalul nu se scrie)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from datetime import date, datetime

from mymoneylab import descarca_actiuni as da


class Cal:
    """Luni–vineri, fără sărbători, plus zilele libere date."""
    def __init__(self, libere=()):
        self.libere = set(libere)

    def lucratoare(self, d):
        return d.weekday() < 5 and d not in self.libere


class UltimaSedinta(unittest.TestCase):
    def test_vinerea_de_la_sfarsitul_lunii(self):
        self.assertTrue(da.ultima_sedinta_a_lunii(date(2026, 10, 30), Cal()))    # 31.10 e sâmbătă
        self.assertFalse(da.ultima_sedinta_a_lunii(date(2026, 10, 29), Cal()))

    def test_cu_ultimele_zile_libere(self):
        self.assertTrue(da.ultima_sedinta_a_lunii(date(2026, 12, 29), Cal({date(2026, 12, 30), date(2026, 12, 31)})))

    def test_nu_cere_luna_urmatoare(self):
        class Strict(Cal):
            def lucratoare(self, d):
                if d.year == 2027:
                    raise AssertionError("a cerut 2027")
                return super().lucratoare(d)
        self.assertTrue(da.ultima_sedinta_a_lunii(date(2026, 12, 31), Strict()))


class Seara(unittest.TestCase):
    def setUp(self):
        self.chemari = []
        self.adus = False
        self.scris = False

    def preturi(self, argv):
        self.chemari.append(("preturi", argv))
        self.adus = True
        return 0

    def jurnal(self, argv):
        self.chemari.append(("jurnal", argv))
        return 0

    def ruleaza(self, acum, preturi=None):
        return da.seara(acum, Cal(), preturi=preturi or self.preturi, jurnal_pred=self.jurnal,
                        are=lambda z: self.adus, scris=lambda z: self.scris, bugete=lambda: "bugete: ok",
                        cursuri=lambda z: "cursuri BNR: ok", macro=lambda z: "serii macro: ok", stiri=lambda z: "știri macro: ok",
                        calendare=lambda z: "calendare bvb.ro: ok")

    def test_zi_obisnuita_numai_preturile_cu_azi(self):
        rez = self.ruleaza(datetime(2026, 11, 16, 18, 30))
        self.assertEqual(self.chemari, [("preturi", ["--cu-azi"])])
        self.assertEqual(rez[:5], ["bugete: ok", "cursuri BNR: ok", "serii macro: ok", "știri macro: ok",
                                   "calendare bvb.ro: ok"])
        self.assertIn("prețuri: cod 0", rez[5])

    def test_ultima_sedinta_scrie_jurnalul(self):
        self.ruleaza(datetime(2026, 11, 30, 18, 30))
        self.assertEqual([c[0] for c in self.chemari], ["preturi", "jurnal"])
        self.assertEqual(self.chemari[1][1], ["--scrie"])

    def test_reluarea_nu_mai_cere_nimic(self):
        self.adus, self.scris = True, True
        rez = self.ruleaza(datetime(2026, 11, 30, 19, 15))
        self.assertEqual(self.chemari, [])
        self.assertEqual(rez, ["bugete: ok", "cursuri BNR: ok", "serii macro: ok", "știri macro: ok",
                               "calendare bvb.ro: ok", "prețuri: ziua era deja adusă",
                               "jurnalul forecasturilor: deja scris pe ziua aceasta"])

    def test_fara_randul_zilei_jurnalul_nu_se_scrie(self):
        def fara_zi(argv):
            self.chemari.append(("preturi", argv))
            return 0
        rez = self.ruleaza(datetime(2026, 11, 30, 18, 30), preturi=fara_zi)
        self.assertEqual([c[0] for c in self.chemari], ["preturi"])
        self.assertIn("lipsește", rez[-1])

    def test_exceptia_comenzii_ajunge_in_jurnal(self):
        def cade(argv):
            raise ValueError("TLV: seriile nu se potrivesc")
        rez = self.ruleaza(datetime(2026, 11, 16, 18, 30), preturi=cade)
        self.assertIn("cod 1: ValueError: TLV: seriile nu se potrivesc", rez[5])

    def test_bugetele_cazute_nu_opresc_preturile(self):
        def cade():
            raise OSError("bvb.ro nu răspunde")
        rez = da.seara(datetime(2026, 11, 16, 18, 30), Cal(), preturi=self.preturi, jurnal_pred=self.jurnal,
                       are=lambda z: self.adus, scris=lambda z: self.scris, bugete=cade,
                       cursuri=lambda z: "cursuri BNR: ok", macro=lambda z: "serii macro: ok", stiri=lambda z: "știri macro: ok",
                        calendare=lambda z: "calendare bvb.ro: ok")
        self.assertEqual(rez[0], "bugete: nu merge: OSError: bvb.ro nu răspunde")
        self.assertEqual(self.chemari, [("preturi", ["--cu-azi"])])

    def test_cursurile_cazute_nu_opresc_preturile(self):
        def cade(azi):
            raise OSError("bnr.ro nu răspunde")
        rez = da.seara(datetime(2026, 11, 16, 18, 30), Cal(), preturi=self.preturi, jurnal_pred=self.jurnal,
                       are=lambda z: self.adus, scris=lambda z: self.scris, bugete=lambda: "bugete: ok", cursuri=cade,
                       macro=lambda z: "serii macro: ok", stiri=lambda z: "știri macro: ok",
                        calendare=lambda z: "calendare bvb.ro: ok")
        self.assertEqual(rez[1], "cursuri BNR: nu merge: OSError: bnr.ro nu răspunde")
        self.assertEqual(self.chemari, [("preturi", ["--cu-azi"])])

    def test_seriile_macro_cazute_nu_opresc_preturile(self):
        def cade(azi):
            raise OSError("eurostat nu răspunde")
        rez = da.seara(datetime(2026, 11, 16, 18, 30), Cal(), preturi=self.preturi, jurnal_pred=self.jurnal,
                       are=lambda z: self.adus, scris=lambda z: self.scris, bugete=lambda: "bugete: ok",
                       cursuri=lambda z: "cursuri BNR: ok", macro=cade, stiri=lambda z: "știri macro: ok",
                        calendare=lambda z: "calendare bvb.ro: ok")
        self.assertEqual(rez[2], "serii macro: nu merge: OSError: eurostat nu răspunde")
        self.assertEqual(self.chemari, [("preturi", ["--cu-azi"])])

    def test_stirile_cazute_nu_opresc_preturile_si_nu_spun_parola(self):
        def cade(azi):
            raise OSError("login refuzat pentru parola-secreta")
        rez = da.seara(datetime(2026, 11, 16, 18, 30), Cal(), preturi=self.preturi, jurnal_pred=self.jurnal,
                       are=lambda z: self.adus, scris=lambda z: self.scris, bugete=lambda: "bugete: ok",
                       cursuri=lambda z: "cursuri BNR: ok", macro=lambda z: "serii macro: ok", stiri=cade,
                       calendare=lambda z: "calendare bvb.ro: ok")
        self.assertEqual(rez[3], "știri macro: nu merge: OSError")
        self.assertEqual(self.chemari, [("preturi", ["--cu-azi"])])

    def test_calendarele_cazute_nu_opresc_preturile(self):
        def cade(azi):
            raise OSError("bvb.ro nu răspunde")
        rez = da.seara(datetime(2026, 11, 16, 18, 30), Cal(), preturi=self.preturi, jurnal_pred=self.jurnal,
                       are=lambda z: self.adus, scris=lambda z: self.scris, bugete=lambda: "bugete: ok",
                       cursuri=lambda z: "cursuri BNR: ok", macro=lambda z: "serii macro: ok",
                       stiri=lambda z: "știri macro: ok", calendare=cade)
        self.assertEqual(rez[4], "calendare bvb.ro: nu merge: OSError: bvb.ro nu răspunde")
        self.assertEqual(self.chemari, [("preturi", ["--cu-azi"])])

    def test_calendarele_o_data_pe_zi_pe_tot_universul(self):
        from mymoneylab import inventar_firme, rezultate_la_zi
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            cale = Path(d) / "c.json"
            cale.write_text(json.dumps({"citit": "2026-11-16T19:15:00", "calendare": {"TGN": [], "SNG": []}}),
                            encoding="utf-8")
            with (mock.patch.object(rezultate_la_zi, "CALENDAR", cale),
                  mock.patch.object(inventar_firme, "universul", return_value=("TGN", "SNG")),
                  mock.patch.object(rezultate_la_zi, "citeste_calendare", side_effect=AssertionError("a mai citit"))):
                self.assertEqual(da._calendare(date(2026, 11, 16)), "calendare bvb.ro: citite deja azi")
            with (mock.patch.object(rezultate_la_zi, "CALENDAR", cale),
                  mock.patch.object(inventar_firme, "universul", return_value=("TGN", "SNG", "SNN")),
                  mock.patch.object(rezultate_la_zi, "citeste_calendare", return_value=3) as c):
                self.assertEqual(da._calendare(date(2026, 11, 16)), "calendare bvb.ro: 3 din 3 citite")
                c.assert_called_once_with(("TGN", "SNG", "SNN"))

    def test_stirile_o_data_pe_zi(self):
        from mymoneylab import stiri_macro
        azi = {"citit": "2026-11-16", "zile": [{"zi": "2026-11-16", "macro": ["x"], "companii": []}]}
        with (mock.patch.object(stiri_macro, "incarca", return_value=azi),
              mock.patch.object(stiri_macro, "actualizeaza", side_effect=AssertionError("a mai citit"))):
            self.assertEqual(da._stiri_macro(date(2026, 11, 16)), "știri macro: citite deja azi")
        with (mock.patch.object(stiri_macro, "incarca", return_value=azi),
              mock.patch.object(stiri_macro, "actualizeaza", return_value="știri macro: 1 zile noi")):
            self.assertEqual(da._stiri_macro(date(2026, 11, 17)), "știri macro: 1 zile noi")

    def test_seriile_macro_o_data_pe_zi(self):
        from mymoneylab import serii_macro
        with mock.patch.object(serii_macro, "citite", return_value={k: "2026-11-16" for k in serii_macro.SURSE}),                 mock.patch.object(serii_macro, "actualizeaza", side_effect=AssertionError("a mai adus")):
            self.assertEqual(da._serii_macro(date(2026, 11, 16)), "serii macro: citite deja azi")
        with mock.patch.object(serii_macro, "citite", return_value={k: "2026-11-13" for k in serii_macro.SURSE}),                 mock.patch.object(serii_macro, "actualizeaza", return_value=({}, ["brent: OSError: x"])):
            self.assertEqual(da._serii_macro(date(2026, 11, 16)), "serii macro: 9 din 10 aduse; nu merge: brent: OSError: x")

    def test_inainte_de_ora_si_in_weekend(self):
        self.assertEqual(self.ruleaza(datetime(2026, 11, 16, 17, 0)), ["seara: înainte de 18:15, nedescărcat"])
        self.assertEqual(self.ruleaza(datetime(2026, 11, 15, 18, 30)), ["seara: nu e zi de bursă"])
        self.assertEqual(self.chemari, [])


class CursuriBnr(unittest.TestCase):
    """Pasul 4: fișierul anului se descarcă numai când nu are ziua; anul trecut, numai cât nu ajunge la 31.12."""

    def ruleaza(self, azi, acoperit):
        cerute = []

        class Fis:
            publicat_pana = azi

        def descarca(an):
            cerute.append(an)
            return Fis(), {}
        with mock.patch.object(da.curs_bnr, "incarca", return_value=mock.Mock(acoperit=acoperit)),                 mock.patch.object(da.curs_bnr, "descarca", side_effect=descarca):
            return da._cursuri_bnr(azi), cerute

    def test_fara_ziua_descarca_anul(self):
        text, cerute = self.ruleaza(date(2026, 11, 16), {2025: date(2025, 12, 31), 2026: date(2026, 11, 15)})
        self.assertEqual(cerute, [2026])
        self.assertEqual(text, "cursuri BNR: 2026 până la 2026-11-16")

    def test_cu_ziua_nu_cere_nimic(self):
        text, cerute = self.ruleaza(date(2026, 11, 16), {2025: date(2025, 12, 31), 2026: date(2026, 11, 16)})
        self.assertEqual(cerute, [])
        self.assertEqual(text, "cursuri BNR: fișierul avea deja ziua")

    def test_ianuarie_completeaza_anul_trecut(self):
        _, cerute = self.ruleaza(date(2027, 1, 4), {2026: date(2026, 12, 30)})
        self.assertEqual(cerute, [2026, 2027])


class NumaiCalendarele(unittest.TestCase):
    """`--calendare`: numai pasul 7, oricând, și duminica (instalarea v2, 13.12.2026: o clonă nouă n-avea calendarul
    până la prima seară de bursă)."""

    def test_numai_calendarele_si_in_zi_libera(self):
        jurnal = []
        with mock.patch.object(da, "_calendare", return_value="calendare bvb.ro: 33 din 33 citite") as c, \
                mock.patch.object(da, "_jurnal", jurnal.append), \
                mock.patch.object(da, "datetime", mock.Mock(now=lambda: datetime(2026, 12, 13, 21, 0))), \
                mock.patch.object(da, "seara", side_effect=AssertionError("seara nu se cheamă")):
            self.assertEqual(da.main(["--calendare"]), 0)
        c.assert_called_once_with(date(2026, 12, 13))
        self.assertEqual(jurnal, ["2026-12-13T21:00:00  calendare bvb.ro: 33 din 33 citite"])

    def test_bvb_cazut_se_spune(self):
        with mock.patch.object(da, "_calendare", side_effect=OSError("fără rețea")), \
                mock.patch.object(da, "_jurnal", lambda r: None):
            self.assertEqual(da.main(["--calendare"]), 1)


if __name__ == "__main__":
    unittest.main()
