"""Jurnalul forecasturilor și reperul naiv (`docs/Jurnal-forecast.md`); date sintetice."""
import subprocess
import tempfile
import unittest
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import costuri
from mymoneylab import jurnal_forecast as j
from mymoneylab.istoric_actiuni import Zi


def serie(de_la, pana, pret, valoare=20000):
    zz, d = [], de_la
    while d <= pana:
        zz.append(Zi(data=d, deschidere=None, minim=None, maxim=None, inchidere=D(pret(d)), volum=None,
                     valoare=D(valoare), tranzactii=1, inchidere_ajustata=D(pret(d))))
        d += timedelta(days=1)
    return zz


def P(scris="2026-11-12", simbol="A", ev="E6", p="0.4", regula="reper_naiv", v="1"):
    return j.Forecast(scris, scris, simbol, ev, p, regula, v)


class Jurnal(unittest.TestCase):
    def test_adauga_si_refuza_dublura_si_probabilitatea_gresita(self):
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            cale = Path(d) / "p.jsonl"
            self.assertEqual(j.adauga([P(), P(ev="E12")], cale), 2)
            with self.assertRaises(ValueError):
                j.adauga([P()], cale)                      # aceeași zi, titlu, eveniment, regulă, versiune
            with self.assertRaises(ValueError):
                j.adauga([P(simbol="B", p="1.2")], cale)
            with self.assertRaises(ValueError):
                j.adauga([P(simbol="B", ev="E3")], cale)
            self.assertEqual(j.adauga([P(v="2")], cale), 1)    # altă versiune a regulii: alt forecast
            self.assertEqual([x.versiune for x in j.citeste(cale)], ["1", "1", "2"])

    def test_jurnal_numai_creste(self):
        # Rândurile din ultimul commit rămân neschimbate, la început; se poate doar adăuga.
        rad = Path(__file__).resolve().parents[1]
        rel = j.FISIER.relative_to(rad).as_posix()
        r = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=rad, capture_output=True)
        if r.returncode != 0:
            self.skipTest("jurnalul nu e încă în git")
        acum = j.FISIER.read_bytes().replace(b"\r\n", b"\n")
        self.assertTrue(acum.startswith(r.stdout.replace(b"\r\n", b"\n")), "un rând din jurnal a fost schimbat sau șters")


class Rezultat(unittest.TestCase):
    def setUp(self):
        self.prof = costuri.incarca_profiluri()["actiuni_bvb"]
        z0, z1 = date(2024, 1, 1), date(2025, 12, 31)
        self.serii = {"A": serie(z0, z1, lambda d: 10 if d <= date(2024, 7, 1) else 15),   # +50%
                      "B": serie(z0, z1, lambda d: 10),                                     # pe loc
                      j.FOND: serie(z0, z1, lambda d: 10 if d <= date(2024, 7, 1) else 11)}  # +10%
        self.profiluri = {s: self.prof for s in self.serii}

    def test_e6_si_e12(self):
        r = lambda s, ev, azi=date(2025, 12, 31): j.rezultat(self.serii, self.profiluri, s, date(2024, 1, 31), ev,
                                                             D(5), azi)
        self.assertTrue(r("A", "E6"))
        self.assertFalse(r("B", "E6"))
        self.assertTrue(r("A", "E12"))
        self.assertFalse(r("B", "E12"))
        self.assertIsNone(r("A", "E12", date(2025, 1, 30)))     # orizontul nu s-a încheiat

    def test_cumpararea_e_a_doua_zi(self):
        # Z = 1.07.2024, ultima zi la 10: cumpărarea la 15 (2.07), deci câștigul pe 6 luni e numai costurile
        self.assertLess(j.net(self.serii["A"], self.prof, date(2024, 7, 1), 6, D(5), date(2025, 12, 31)), 0)


class Reper(unittest.TestCase):
    def test_frecventa_numai_din_perechile_incheiate(self):
        rez = {("E6", "A", date(2024, 1, 31)): True, ("E6", "B", date(2024, 1, 31)): False,
               ("E6", "A", date(2024, 3, 31)): True}
        self.assertEqual(j.reper(rez, "E6", date(2024, 7, 30)), (None, 0))      # vânzarea la 31.07: încă nu
        self.assertEqual(j.reper(rez, "E6", date(2024, 7, 31)), (0.5, 2))
        self.assertEqual(j.reper(rez, "E6", date(2024, 9, 30)), (2 / 3, 3))
        self.assertIsNone(j.reper_pe_titlu(rez, "E6", "A", date(2024, 9, 30)))  # sub 12 perechi
        self.assertEqual(j.reper_pe_titlu(rez, "E6", "A", date(2024, 9, 30), minim=2), 1.0)

    def test_brier(self):
        # (0,4 − 1)² = 0,36; (0,4 − 0)² = 0,16; media 0,26
        self.assertAlmostEqual(j.brier([(0.4, True), (0.4, False)]), 0.26)
        self.assertAlmostEqual(j.castig_brier(0.13, 0.26), 0.5)
        self.assertIsNone(j.brier([]))

    def test_cumparabile_cer_doi_ani_si_suma_acoperita(self):
        z0 = date(2022, 1, 1)
        brute = {"A": serie(z0, date(2024, 6, 30), lambda d: 10),
                 "B": serie(z0, date(2024, 6, 30), lambda d: 10, valoare=100),        # subțire
                 "C": serie(date(2023, 1, 1), date(2024, 6, 30), lambda d: 10)}       # listat de curând
        piata = sorted({x.data for zz in brute.values() for x in zz})
        com = {s: D("0.0065") for s in brute}
        self.assertEqual(j.cumparabile(brute, com, piata, date(2024, 6, 30)), ["A"])

    def test_sfarsituri_de_luna(self):
        self.assertEqual(j.sfarsituri_de_luna(date(2024, 1, 15), date(2024, 3, 31)),
                         [date(2024, 1, 31), date(2024, 2, 29), date(2024, 3, 31)])


class PonderiEgale(unittest.TestCase):
    """Regula „ponderi egale”, versiunea 1 (planul din `docs/Jurnal-forecast.md`), refăcută de mână."""

    def test_rangul_procentual_cu_egalitati(self):
        self.assertEqual(j.rang_procentual({"a": 1, "b": 1, "c": 3, "d": 0}), {"d": 0.0, "a": 0.5, "b": 0.5, "c": 1.0})
        self.assertEqual(j.rang_procentual({"a": 7}), {"a": 0.5})

    def test_scorul_ponderi_egale(self):
        S = j.Semne
        ss = {"A": S(D("0.10"), D("1.0"), D("0.30")),      # cel mai ieftin pe amândouă, căzut cel mai mult
              "B": S(D("0.05"), D("2.0"), D("0.00")),
              "C": S(D("-0.01"), D("0.5"), D("-0.20")),    # pierdere: E/P negativ, cel mai „scump”
              "D": S(None, D("1.0"), D("0.10"))}           # fără profit: fără scor
        sc = j.scoruri(ss)
        self.assertNotIn("D", sc)
        # rangurile pe 3 titluri: E/P A 1, B 0,5, C 0; B/P B 1, A 0,5, C 0; căderea A 1, B 0,5, C 0
        self.assertEqual(sc["A"], (0.5 * 0.75 + 0.5 * 1.0, 0.75, 1.0))
        self.assertEqual(sc["B"], (0.5 * 0.75 + 0.5 * 0.5, 0.75, 0.5))
        self.assertEqual(sc["C"], (0.0, 0.0, 0.0))

    def test_treimile_restul_la_mijloc(self):
        sc = {s: (i / 10, 0, 0) for i, s in enumerate("ABCDEFG")}    # 7 titluri: 2 jos, 3 la mijloc, 2 sus
        self.assertEqual(j.treimi(sc), {"A": 0, "B": 0, "C": 1, "D": 1, "E": 1, "F": 2, "G": 2})

    def test_frecventa_pe_treime_numai_incheiate_si_peste_prag(self):
        z0, z1 = date(2024, 1, 31), date(2024, 2, 29)
        rez = {("E6", f"S{i}", z0): i < 20 for i in range(40)}
        rez.update({("E6", f"S{i}", z1): True for i in range(40)})
        treimi_z = {z0: {f"S{i}": 2 if i < 30 else 0 for i in range(40)},
                    z1: {f"S{i}": 2 for i in range(40)}}
        self.assertEqual(j.frecventa_treime(rez, treimi_z, "E6", 2, date(2024, 7, 31)), (20 / 30, 30))
        self.assertEqual(j.frecventa_treime(rez, treimi_z, "E6", 0, date(2024, 7, 31)), (None, 10))   # sub 30
        # la 31.08, se încheie și perechile din 29.02: 30 + 40 în treimea de sus
        self.assertEqual(j.frecventa_treime(rez, treimi_z, "E6", 2, date(2024, 8, 31)), (60 / 70, 70))

    def test_semnele_la_data_lor(self):
        from types import SimpleNamespace as NS
        zz = serie(date(2023, 1, 1), date(2024, 6, 30), lambda d: 10 if d < date(2024, 1, 1) else 8)
        numere = {}
        cifre = {("A", 2023): NS(profit=D("100"), capitaluri=D("400"))}
        import mymoneylab.exercitiu_valoare_actiuni as ev, mymoneylab.profit_12_luni as p12, mymoneylab.publicare as pub
        vechi = (ev.capitalizare, pub.ziua)
        try:
            ev.capitalizare = lambda zz_, n, s, me, preturi=None: D("8") * 100     # 100 de acțiuni la 8 lei
            pub.ziua = lambda zp, s, an, f: date(2024, 4, 30)
            x = j.semne(zz, numere, cifre, {}, {}, {}, {}, "A", date(2024, 6, 30))
            self.assertEqual((x.ep, x.bp, x.cadere), (D("0.125"), D("0.5"), D("0.2")))
            y = j.semne(zz, numere, cifre, {}, {}, {}, {}, "A", date(2024, 3, 31))   # raportul nu era publicat
            self.assertEqual((y.ep, y.bp), (None, None))
        finally:
            ev.capitalizare, pub.ziua = vechi


if __name__ == "__main__":
    unittest.main()
