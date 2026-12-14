import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from mymoneylab import surpriza_bnr as sb

SED = ("2027-01-19", "2027-02-17")


class Scrierea(unittest.TestCase):
    def test_inainte_o_data_si_numai_inainte(self):
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            j = Path(d) / "j.jsonl"
            r = sb.scrie_inainte(date(2027, 1, 19), 6.5, "sondaj, presă", j, date(2027, 1, 15), SED)
            self.assertEqual((r["eveniment"], r["asteptarea"]), ("M5", 6.5))
            with self.assertRaises(ValueError):                 # scrisă deja
                sb.scrie_inainte(date(2027, 1, 19), 6.25, "alta", j, date(2027, 1, 16), SED)
            with self.assertRaises(ValueError):                 # în ziua ședinței
                sb.scrie_inainte(date(2027, 2, 17), 6.5, "s", j, date(2027, 2, 17), SED)
            with self.assertRaises(ValueError):                 # nu e în calendar
                sb.scrie_inainte(date(2027, 3, 1), 6.5, "s", j, date(2027, 2, 20), SED)
            with self.assertRaises(ValueError):                 # fără sursă
                sb.scrie_inainte(date(2027, 2, 17), 6.5, " ", j, date(2027, 2, 10), SED)
            self.assertEqual(len(sb.citeste(j)), 1)


class Judecata(unittest.TestCase):
    def _bet(self):
        z = [date(2027, 1, 18) + timedelta(days=i) for i in range(8)]
        return {d: 100.0 + i for i, d in enumerate(z)}         # 18.01: 100; 19.01: 101; ...

    def test_surpriza_si_bet(self):
        j = [{"sedinta": "2027-01-19", "asteptarea": 6.5, "sursa": "s"}]
        bnr = {"2024-08-08": 6.5, "2027-01-20": 6.25, "2027-01-30": 6.25}
        x = sb.judeca(j, bnr, self._bet())[0]
        self.assertTrue(x["judecat"])
        self.assertEqual((x["decizia"], x["abaterea"], x["surpriza"]), (6.25, -0.25, True))
        self.assertAlmostEqual(x["bet_ziua_1"], 1.0)           # 101 / 100
        self.assertAlmostEqual(x["bet_ziua_5"], 5.0)           # a 5-a ședință de la 19.01: 23.01, 105
        self.assertEqual(sb.stare([x]), "M5: 1 ședințe scrise înainte; 1 judecate, dintre care 1 cu surpriză")

    def test_fara_surpriza_si_nejudecat(self):
        j = [{"sedinta": "2027-01-19", "asteptarea": 6.5, "sursa": "s"}]
        x = sb.judeca(j, {"2024-08-08": 6.5, "2027-01-30": 6.5}, self._bet())[0]
        self.assertFalse(x["surpriza"])
        self.assertFalse(sb.judeca(j, {"2024-08-08": 6.5, "2027-01-20": 6.5}, self._bet())[0]["judecat"])
        self.assertIn("nimic scris", sb.stare([]))


if __name__ == "__main__":
    unittest.main()
