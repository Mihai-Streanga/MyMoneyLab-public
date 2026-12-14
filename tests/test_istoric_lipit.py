"""Istoricul lipit: xlsx-urile autorului și descărcările din cod, zi cu zi, fără suprascriere."""
import tempfile
import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import emisiuni, istoric_lipit
from mymoneylab.istoric_bvb import Istoric, Zi
from tests.test_descarca_bvb import RAND, RAND_VECHI, tabel

Z1 = Zi(date(2026, 10, 30), "REGT", 3, 151, D("15577.66"), *(D("100.65"),) * 5, D("-0.43"))
Z2 = replace(Z1, zi=date(2026, 11, 2))
Z0 = replace(Z1, zi=date(2026, 10, 29))


class Lipire(unittest.TestCase):
    def test_zi_cu_zi_cea_mai_noua_intai(self):
        ist, comune = istoric_lipit.lipeste([Istoric("X", (Z1, Z0), "a"), Istoric("X", (Z2, Z1), "b")], "X")
        self.assertEqual((ist.zile, comune, ist.sursa), ((Z2, Z1, Z0), 1, "a + b"))

    def test_cifre_diferite_pe_aceeasi_zi_opresc(self):
        alta = replace(Z1, volum=152)
        with self.assertRaisesRegex(ValueError, "2026-10-30 REGT: a și b diferă"):
            istoric_lipit.lipeste([Istoric("X", (Z1,), "a"), Istoric("X", (alta,), "b")], "X")

    def test_alta_piata_aceeasi_zi_nu_e_conflict(self):
        ist, comune = istoric_lipit.lipeste([Istoric("X", (Z1,), "a"),
                                             Istoric("X", (replace(Z1, piata="POFB"),), "b")], "X")
        self.assertEqual((len(ist.zile), comune), (2, 0))

    def test_fara_surse(self):
        with self.assertRaises(ValueError):
            istoric_lipit.lipeste([], "X")

    def test_descarcarile_din_dosar(self):
        with tempfile.TemporaryDirectory() as d:
            for zi, t in (("2026-11-02", tabel(RAND, RAND_VECHI)), ("2026-11-03", tabel())):
                (Path(d) / "descarcari" / zi).mkdir(parents=True)
                (Path(d) / "descarcari" / zi / "X.html").write_text(t, encoding="utf-8")
            self.assertEqual(istoric_lipit.simboluri(d), ["X"])
            ist = istoric_lipit.incarca("X", d)
            self.assertEqual([z.zi for z in ist.zile], [date(2026, 11, 2), date(2026, 10, 30)])
            self.assertEqual(ist.sursa, "2026-11-02/X.html + 2026-11-03/X.html")


class PeDateleReale(unittest.TestCase):
    def test_toate_cele_76_si_zilele_comune_identice(self):
        self.assertEqual(istoric_lipit.simboluri(), sorted(emisiuni.din_2025(emisiuni.incarca())))
        comune = sum(istoric_lipit.lipeste(istoric_lipit.surse(s), s)[1] for s in istoric_lipit.simboluri())
        # cel puțin cât la fixare (1558); crește cu fiecare descărcare care repetă zile (cea de 6 luni, 125 de zile pe
        # titlu, a dus-o la 7798). Gardianul propriu-zis e în `lipeste`: o zi comună care diferă oprește tot.
        self.assertGreaterEqual(comune, 1558)

    def test_xlsx_aduce_zilele_dinaintea_descarcarii(self):
        z = [x.zi for x in istoric_lipit.incarca("R2706A").zile if x.zi <= date(2026, 11, 2)]   # zilele noi, după
        self.assertEqual((len(z), min(z), max(z)), (126, date(2026, 4, 29), date(2026, 11, 2)))


if __name__ == "__main__":
    unittest.main()
