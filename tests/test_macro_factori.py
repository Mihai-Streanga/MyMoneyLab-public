import unittest
from datetime import date

from mymoneylab import macro_factori as mf
from mymoneylab import macro_scor as m


def _bet_lunar(randamente: list[float], start=(2020, 1)) -> dict:
    """O ședință pe lună (ziua 15), cu randamentele date (%), plus una de pornire."""
    a, l = start
    v, rez = 100.0, {date(a, l, 15): 100.0}
    for r in randamente:
        l += 1
        if l > 12:
            a, l = a + 1, 1
        v *= 1 + r / 100
        rez[date(a, l, 15)] = v
    return rez


class Luni(unittest.TestCase):
    def test_bet_pe_luni_si_luna_urmatoare(self):
        bl = mf.bet_pe_luni(_bet_lunar([10.0, -5.0]))
        self.assertEqual(sorted(bl), ["2020-02", "2020-03"])
        self.assertAlmostEqual(bl["2020-02"], 10.0)
        self.assertAlmostEqual(bl["2020-03"], -5.0)
        self.assertEqual(mf._luna_plus("2026-11", 2), "2027-01")

    def test_inflatia_pe_luna_in_care_se_afla(self):
        mis, niv = mf.factor_pe_luni("inflatie", {"2026-09": 6.5, "2026-10": 7.0}, [])
        self.assertEqual(mis, {"2026-11": 0.5})          # octombrie se află în noiembrie
        self.assertEqual(niv["2026-10"], 6.5)

    def test_pib_in_a_doua_luna_dupa_trimestru(self):
        mis, _ = mf.factor_pe_luni("pib", {"2026-T2": -1.9, "2026-T3": 0.3}, [])
        self.assertEqual(list(mis), ["2026-11"])
        self.assertAlmostEqual(mis["2026-11"], 2.2)

    def test_cursul_spus_dinspre_leu(self):
        self.assertAlmostEqual(mf._miscare("curs", 5.0, 4.0), 25.0)    # leul a câștigat
        self.assertAlmostEqual(mf._miscare("sp500", 100, 110), 10.0)
        self.assertAlmostEqual(mf._miscare("bnr", 6.5, 6.25), -0.25)


class Masuri(unittest.TestCase):
    def test_factor_care_merge_cu_bet_si_unul_care_il_anunta(self):
        r = [3.0, -2.0, 4.0, -1.0, 2.0, -3.0, 1.0, 5.0, -4.0, 2.0, 0.5, -2.5]
        bet = _bet_lunar(r)
        zile = sorted(bet)
        acelasi = {z.isoformat(): bet[z] * 2 for z in zile}                      # aceeași mișcare
        inainte = {zile[i].isoformat(): bet[zile[i + 1]] for i in range(len(zile) - 1)}   # luna de mâine, azi
        bl = mf.bet_pe_luni(bet)
        x = mf.lunar("a", "sp500", acelasi, bl, 1)
        self.assertAlmostEqual(x.r, 1.0)
        self.assertEqual(x.citire(x.r), "în sensul regulii")
        y = mf.lunar("b", "sp500", inainte, bl, -1)
        self.assertGreater(y.r_urm, 0.99)
        self.assertEqual(y.citire(y.r_urm), "invers decât regula")

    def test_fara_un_an_scoate_perechile_lui(self):
        bet = _bet_lunar([1.0, -1.0] * 12, start=(2019, 1))
        s = {z.isoformat(): v for z, v in bet.items()}
        bl = mf.bet_pe_luni(bet)
        tot, fara = mf.lunar("a", "sp500", s, bl, 1), mf.lunar("a", "sp500", s, bl, 1, fara="2020")
        self.assertEqual(tot.n - fara.n, 12)
        self.assertEqual(fara.fara, "2020")

    def test_zgomotul_si_prea_putine(self):
        x = mf.Masura("a", "lunar", 100, 100, 0.1, None, None, 1)
        self.assertAlmostEqual(x.prag, 0.2)
        self.assertEqual(x.citire(0.1), "nu se deosebește de zgomot")
        self.assertEqual(x.citire(None), "prea puține date")
        self.assertEqual(mf.Masura("a", "lunar, nivelul", 5, 5, None, None, None, 1).citire(None), "nu se aplică")
        self.assertIsNone(mf._corel([1, 1, 1], [1, 2, 3]))

    def test_zilnic_ziua_urmatoare(self):
        bet = {date(2026, 1, d): v for d, v in zip(range(5, 12), (100, 101, 99, 102, 100, 103, 101))}
        zile = sorted(bet)
        # factorul de ieri: mișcarea lui din ziua i e mișcarea BET din ziua i+1
        f = {zile[i].isoformat(): bet[zile[i + 1]] for i in range(len(zile) - 1)}
        x = mf.zilnic("a", "sp500", f, bet, 1)
        self.assertGreater(x.r_urm, 0.99)

    def test_numai_randurile_cu_serie(self):
        serii = {"sp500": {z.isoformat(): v for z, v in _bet_lunar([1.0, 2.0, -1.0, 3.0]).items()}}
        mm = mf.masoara(serii, _bet_lunar([1.0, 2.0, -1.0, 3.0]))
        self.assertEqual({x.ce for x in mm}, {"S&P 500, câștigul peste inflația americană"})
        self.assertEqual([x.ritm for x in mm], ["lunar", "zilnic"])
        self.assertTrue(all(f.ce in {x.ce for x in m.FACTORI} for f in mm))

    def test_tabelul(self):
        rr = mf.tabel([mf.Masura("dobânda BNR", "lunar", 117, 20 - 15, 0.01, -0.08, -0.12, -1, -0.06)])
        self.assertIn("(puține cazuri)", rr[2])
        self.assertIn("+0,01: nu se deosebește de zgomot", rr[2])
        self.assertIn("| 0,18 |", rr[2])


if __name__ == "__main__":
    unittest.main()
