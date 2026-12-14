import json
import math
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from mymoneylab import regim


def _zile(n, start=date(2020, 1, 1)):
    z, d = [], start
    while len(z) < n:
        if d.weekday() < 5:
            z.append(d)
        d += timedelta(days=1)
    return z


class Etichete(unittest.TestCase):
    def setUp(self):
        self.zile = _zile(1000)
        # urcă constant, cu o oscilație mică: trend în sus; volatilitatea, mai mare în ultimele 20 de ședințe
        self.tr = [100 * math.exp(0.001 * i) * (1 + (0.002 if i % 2 else -0.002) * (5 if i > 979 else 1))
                   for i in range(1000)]
        self.vix = {d.isoformat(): 15.0 for d in self.zile}

    def test_sfarsiturile_de_luna_fara_luna_neincheiata(self):
        luni = regim.sfarsituri_de_luna(self.zile)
        self.assertTrue(all(self.zile[i].month != self.zile[i + 1].month for i in luni))
        self.assertLess(luni[-1], len(self.zile) - 1)

    def test_ultima_sedinta_a_lunii_intra_cu_calendarul(self):
        """27.11.2026, vineri: 30.11 și 1.12 sunt libere, deci luna s-a încheiat; 26.11 nu încheie luna."""
        from mymoneylab import zile_bursa
        cal = zile_bursa.incarca()
        zile = [date(2026, 10, 30), date(2026, 11, 2), date(2026, 11, 26), date(2026, 11, 27)]
        self.assertEqual(regim.sfarsituri_de_luna(zile, cal), [0, 3])
        self.assertEqual(regim.sfarsituri_de_luna(zile[:3], cal), [0])
        self.assertEqual(regim.sfarsituri_de_luna(zile), [0])

    def test_regulile(self):
        r = regim.azi((self.zile, self.tr, self.vix))
        self.assertEqual((r.risc, r.directie, r.agitatie), ("caută risc", "urcă hotărât", "agitată"))
        self.vix[self.zile[-1].isoformat()] = 20.0       # pragul intră în „fuge”
        self.assertEqual(regim.azi((self.zile, self.tr, self.vix)).risc, "fuge de risc")

    def test_lipsa_se_spune(self):
        r = regim.azi((self.zile[:100], self.tr[:100], {}))
        self.assertEqual((r.risc, r.directie, r.agitatie), (None, None, None))
        self.assertEqual(r.eticheta(), "lipsește · lipsește · lipsește")

    def test_o_luna_o_data(self):
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            cale = Path(d) / "r.jsonl"
            r = regim.scrie(cale, (self.zile, self.tr, self.vix), "2026-11-30")
            self.assertIsNotNone(r)
            self.assertIsNone(regim.scrie(cale, (self.zile, self.tr, self.vix), "2026-11-30"))
            x = json.loads(cale.read_text(encoding="utf-8"))
            self.assertEqual((x["eveniment"], x["zi"]), ("M1", r.zi))
            self.assertTrue(regim.stare(cale).startswith("1 luni scrise"))


if __name__ == "__main__":
    unittest.main()
