"""Tranzacțiile ultimelor ședințe (`tranzactii_zilei.py`), pentru graficul pe 1 zi și 5 zile: barele pe minute,
pe un exemplu socotit de mână; API-ul, cu un client de probă; copia locală, când API-ul cade; și ședința TGN din
13.11.2026, refăcută din tranzacțiile copiei locale ca în istoricul zilnic.

Nu acoperă: API-ul real (proba lui, la mână: pe 17.11.2026, cele 4 ședințe 11–16.11 refăcute la ban, deschiderea,
maximul, minimul, închiderea și valoarea); copia locală lipsește pe alt calculator (`date/cache/` e în afara git),
iar proba TGN se sare atunci."""
import gzip
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from mymoneylab import tehnic, broker, tranzactii_zilei as tz

T = tz.Tranzactie


class Bare(unittest.TestCase):
    def test_din_api(self):
        rr = [{"Date": "2026-11-17T10:05:01.200Z", "Price": 86.6, "Volume": 10},
              {"Date": "2026-11-17T10:00:00.000Z", "Price": 86.8, "Volume": 5},
              {"Date": "2026-11-17T10:06:00.000Z", "Price": 0, "Volume": 5}]
        self.assertEqual(tz.din_api(rr), [T(datetime(2026, 11, 17, 10, 0), 86.8, 5),
                                          T(datetime(2026, 11, 17, 10, 5, 1), 86.6, 10)])

    def test_barele_de_cinci_minute(self):
        tr = [T(datetime(2026, 11, 17, 10, 0, 0), 10, 1), T(datetime(2026, 11, 17, 10, 3, 59), 12, 2),
              T(datetime(2026, 11, 17, 10, 4, 10), 9, 3), T(datetime(2026, 11, 17, 10, 12, 0), 11, 4)]
        # 10:00–10:05: 10, 12, 9 → D 10, M 12, m 9, Î 9, valoarea 10 + 24 + 27 = 61; 10:05–10:10 fără nimic, deci
        # fără bară; 10:10–10:15: 11 → 44
        b = tz.bare(tr, 5)
        self.assertEqual((b.zile, b.o, b.h, b.l, b.c, b.valoare),
                         ([datetime(2026, 11, 17, 10, 0), datetime(2026, 11, 17, 10, 10)], [10, 11], [12, 11], [9, 11],
                          [9, 11], [61, 44]))

    def test_ultimele_sedinte(self):
        tr = [T(datetime(2026, 11, d, 11), 1, 1) for d in (11, 12, 13, 16, 17)]
        self.assertEqual([t.moment.day for t in tz.ultimele(tr, 2)], [16, 17])
        self.assertEqual(tz.ultimele([], 5), [])


class ClientDeProba:
    cereri = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def login(self, *_):
        pass

    def trades(self, simbol, de_la, pana):
        ClientDeProba.cereri.append((simbol, de_la, pana))
        return [{"Date": "2026-11-17T10:00:00Z", "Price": 86.6, "Volume": 3}]


class Aducerea(unittest.TestCase):
    def setUp(self):
        tz._MEMORIE.clear()
        ClientDeProba.cereri = []

    def test_din_api_si_tinut_minte(self):
        ceas = iter([0, 30, 61, 61]).__next__      # memorarea, verificarea la 30 s, la 61 s, memorarea
        a = tz.aduce("TGN", date(2026, 11, 17), ClientDeProba, lambda: ("u", "p"), ceas)
        self.assertEqual(a.lista, [T(datetime(2026, 11, 17, 10), 86.6, 3)])
        self.assertTrue(a.sursa.startswith("API, adus la"))
        self.assertEqual(ClientDeProba.cereri, [("TGN", date(2026, 11, 5), date(2026, 11, 17))])
        tz.aduce("TGN", date(2026, 11, 17), ClientDeProba, lambda: ("u", "p"), ceas)        # la 30 s: din memorie
        self.assertEqual(len(ClientDeProba.cereri), 1)
        tz.aduce("TGN", date(2026, 11, 17), ClientDeProba, lambda: ("u", "p"), ceas)        # la 61 s: din nou
        self.assertEqual(len(ClientDeProba.cereri), 2)

    def test_fara_api_copia_locala(self):
        def fara_parola():
            raise broker.EroareAPI("credențialul lipsește")
        with tempfile.TemporaryDirectory() as d:
            with gzip.open(Path(d) / "TGN-2026.csv.gz", "wt", encoding="utf-8", newline="") as f:
                f.write("data_ora,pret,volum,bid,ask\n2026-11-13T17:35:12.683,87,220,86.6,87\n")
            vechi, tz.CACHE = tz.CACHE, Path(d)
            try:
                a = tz.aduce("TGN", date(2026, 11, 17), ClientDeProba, fara_parola)
            finally:
                tz.CACHE = vechi
        self.assertEqual(a.lista, [T(datetime(2026, 11, 13, 17, 35, 12), 87.0, 220)])
        self.assertIn("copia locală a studiului zilei, până la 13.11.2026", a.sursa)
        self.assertIn("credențialul lipsește", a.sursa)


@unittest.skipUnless((tz.CACHE / "TGN-2026.csv.gz").is_file(), "copia locală a tranzacțiilor lipsește")
class SedintaTGN(unittest.TestCase):
    def test_13_noiembrie_ca_istoricul_zilnic(self):
        zi = date(2026, 11, 13)
        tr = [t for t in tz.din_copie("TGN", zi) if t.moment.date() == zi]
        b = tz.bare(tr, 24 * 60)
        s = tehnic.serie("TGN")
        k = s.zile.index(zi)
        self.assertEqual((b.o[0], b.h[0], b.l[0], b.c[0]), (s.o[k], s.h[k], s.l[k], s.c[k]))
        self.assertAlmostEqual(b.valoare[0], s.valoare[k], places=0)


if __name__ == "__main__":
    unittest.main()
