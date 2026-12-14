"""Teste pentru `urmeaza`: evenimentele din calendar, ce se reface, ce forecast se judecă, restanțele."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from mymoneylab import jurnal_forecast as jf, urmeaza as u
from mymoneylab.rezultate_la_zi import Rezultat


def _cal(d: dict) -> Path:
    f = Path(tempfile.mkdtemp()) / "cal.json"
    f.write_text(json.dumps({"citit": "2026-11-19T12:25:59", "calendare": d}), encoding="utf-8")
    return f


CAL = {"TGN": [["2026-11-23", "Rezultate financiare trimestrul III 2026"],
               ["2026-11-26", "Teleconferinta – prezentare rezultate financiare trimestrul III"]]}
JURNAL = [jf.Forecast("2026-11-18", "2026-08-14", "TGN", "P9", "0.20", "s1_persistenta", "1"),
          jf.Forecast("2026-11-18", "2026-08-14", "TGN", "P9", "0.5462", "reper_naiv_p9", "1"),
          jf.Forecast("2026-11-18", "2026-08-14", "SNG", "P9", "0.30", "s1_persistenta", "1"),
          jf.Forecast("2026-11-24", "2026-11-23", "TGN", "P9", "0.90", "s1_persistenta", "1")]   # scris după: nu


def _rez(publicat: date) -> Rezultat:
    return Rezultat("TGN", date(2026, 6, 30), 6, 285, 503, 857, 4818, "C", "x", publicat)


class TestUrmeaza(unittest.TestCase):
    def test_intervale(self):
        self.assertEqual(u.intervale((1, 2, 13, 14, 15, 16, 18, 20, 28, 29)), "1, 2, 13–16, 18, 20, 28, 29")
        self.assertEqual(u.intervale(()), "")
        self.assertEqual(u.intervale((5,)), "5")

    def test_raportul_reface_si_judeca_numai_ce_s_a_scris_inainte(self):
        ee, citit = u.evenimente("TGN", JURNAL, _cal(CAL))
        self.assertEqual(citit, "2026-11-19")
        rap, tele = ee
        self.assertTrue(rap.raport)
        self.assertEqual(rap.randuri, u.SE_REFAC_RAPORT)
        self.assertEqual([(f[1], f[2]) for f in rap.forecast], [("s1_persistenta", "0.20"), ("reper_naiv_p9", "0.5462")])
        self.assertFalse(tele.raport)
        self.assertEqual((tele.randuri, tele.forecast), ((), ()))

    def test_raportul_anual_reface_si_randurile_anuale(self):
        ee, _ = u.evenimente("TGN", [], _cal({"TGN": [["2027-04-28", "Raport anual 2026"]]}))
        self.assertEqual(ee[0].randuri, tuple(sorted(u.SE_REFAC_RAPORT + u.SE_REFAC_ANUAL)))

    def test_adunarea_nu_e_raport_si_reface_bugetul_si_dividendul(self):
        # autorul, 21.11.2026, „da” (auditul TGN/SNN, observația 5): AGA intră în „Urmează”; nu e raport, chiar dacă
        # numele ei pomenește un raport, și reface rândurile bugetului și ale dividendului
        cal = {"SNN": [["2026-12-23", "AGA: Adunarea Generala Ordinara si Extraordinara a Actionarilor"],
                       ["2027-04-28", "AGA: Adunarea Generala Ordinara - aprobare raport anual"]]}
        vin, restante, _ = u.urmatoare("SNN", date(2026, 11, 21), [], _cal(cal), transcrise={})
        self.assertEqual(restante, [])
        self.assertEqual([(e.zi, e.raport, e.randuri) for e in vin],
                         [(date(2026, 12, 23), False, u.SE_REFAC_AGA), (date(2027, 4, 28), False, u.SE_REFAC_AGA)])

    def test_simbolul_necitit_nu_e_calendar_gol(self):
        self.assertEqual(u.calendar("SNP", _cal(CAL)), ([], None))
        self.assertEqual(u.calendar("TGN", _cal({"TGN": []})), ([], "2026-11-19"))
        self.assertEqual(u.calendar("TGN", Path(tempfile.mkdtemp()) / "lipsa.json"), ([], None))

    def test_restanta_dupa_zi_pana_la_transcriere(self):
        cal = _cal(CAL)
        vin, rest, _ = u.urmatoare("TGN", date(2026, 11, 19), JURNAL, cal, {"TGN": _rez(date(2026, 8, 13))})
        self.assertEqual([e.zi for e in vin], [date(2026, 11, 23), date(2026, 11, 26)])
        self.assertEqual(rest, [])
        vin, rest, _ = u.urmatoare("TGN", date(2026, 11, 24), JURNAL, cal, {"TGN": _rez(date(2026, 8, 13))})
        self.assertEqual([e.zi for e in rest], [date(2026, 11, 23)])
        self.assertEqual([e.zi for e in vin], [date(2026, 11, 26)])
        _, rest, _ = u.urmatoare("TGN", date(2026, 11, 24), JURNAL, cal, {"TGN": _rez(date(2026, 11, 23))})
        self.assertEqual(rest, [])

    def test_raportul_publicat_inainte_nu_mai_vine(self):
        cal = _cal(CAL)       # SNN, trimestrul III 2026: publicat pe 19.11, anunțat pe 20.11
        vin, rest, _ = u.urmatoare("TGN", date(2026, 11, 21), JURNAL, cal, {"TGN": _rez(date(2026, 11, 21))})
        self.assertEqual([e.zi for e in vin], [date(2026, 11, 26)])
        self.assertEqual(rest, [])



class Evenimente(unittest.TestCase):
    def test_fiecare_rand_are_un_eveniment(self):
        for nr in range(1, 33):
            self.assertTrue(u.pe_rand(nr), nr)
        self.assertEqual(u.EVENIMENTE[0][1], u.SE_REFAC_RAPORT)
        self.assertEqual(u.EVENIMENTE[1][1], u.SE_REFAC_ANUAL)
        self.assertEqual(u.pe_rand(17), ("prețul, în fiecare seară",))

if __name__ == "__main__":
    unittest.main()
