import tempfile
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import forecast_rezultate as fr
from mymoneylab import jurnal_forecast as j
from mymoneylab.rezultate_la_zi import Rezultat


class Regula(unittest.TestCase):
    def test_treptele_cu_profit_anul_trecut(self):
        self.assertEqual(fr.p(D(110), D(100)), D("0.80"))     # +10% intră în treapta de sus
        self.assertEqual(fr.p(D(100), D(100)), D("0.60"))
        self.assertEqual(fr.p(D("90.5"), D(100)), D("0.40"))
        self.assertEqual(fr.p(D(90), D(100)), D("0.20"))      # −10% intră în treapta de jos

    def test_anul_trecut_cu_pierdere(self):
        self.assertEqual(fr.p(D("0.2"), D("-20.7")), D("0.70"))
        self.assertEqual(fr.p(D(-28), D(-3)), D("0.30"))
        self.assertEqual(fr.p(D(5), D(0)), D("0.70"))

    def test_intrarile_si_cele_doua_reguli(self):
        ff = fr.forecasturi()
        self.assertEqual(len(ff), 2 * len(fr.INTRARI))
        self.assertEqual(len({x.simbol for x in fr.INTRARI}), len(fr.INTRARI))
        self.assertTrue(all(x.eveniment == "P9" and x.scris == fr.SCRIS for x in ff))
        self.assertTrue(all(x.publicat_s1 < x.rezultate_t3 and x.sursa for x in fr.INTRARI))
        self.assertTrue(all(fr.SCRIS < x.rezultate_t3 for x in fr.INTRARI))   # scris înaintea rezultatelor

    def test_jurnalul_primeste_p9_si_refuza_alt_eveniment(self):
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            cale = Path(d) / "p.jsonl"
            self.assertEqual(j.adauga(fr.forecasturi()[:2], cale), 2)
            with self.assertRaises(ValueError):
                j.adauga([j.Forecast("2026-11-18", "2026-08-27", "X", "P3", "0.5", "r", "1")], cale)

    def test_aplicat_dupa_separat_o_singura_data(self):
        import json
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            cale = Path(d) / "dupa.jsonl"
            self.assertEqual(fr.scrie_dupa(fr.INTRARI_DUPA[:2], cale), 2)
            with self.assertRaises(ValueError):
                fr.scrie_dupa(fr.INTRARI_DUPA[:1], cale)
            rr = [json.loads(x) for x in cale.read_text(encoding="utf-8").splitlines()]
            self.assertTrue(all(r["aplicat_dupa_publicare"] and r["eveniment"] == "P9" for r in rr))
        self.assertTrue(all(x.rezultate_t3 <= fr.SCRIS for x in fr.INTRARI_DUPA))   # toate publicaseră deja
        self.assertFalse({x.simbol for x in fr.INTRARI} & {x.simbol for x in fr.INTRARI_DUPA})

    def test_judecata_numai_pe_raportul_pe_9_luni(self):
        def R(sfarsit, luni, acum, trecut):
            return Rezultat("X", sfarsit, luni, D(acum), D(trecut), D(0), D(1), "C", "s", date(2026, 11, 20))
        self.assertIsNone(fr.judeca("X", {}))
        self.assertIsNone(fr.judeca("X", {"X": R(date(2026, 6, 30), 6, 5, 1)}))
        self.assertTrue(fr.judeca("X", {"X": R(date(2026, 9, 30), 9, 5, 1)}))
        self.assertFalse(fr.judeca("X", {"X": R(date(2026, 9, 30), 9, 1, 1)}))   # egal nu e „peste”


if __name__ == "__main__":
    unittest.main()
