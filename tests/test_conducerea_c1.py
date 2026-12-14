"""C1, conducerea cumpără (etapa G, pasul 2): regulile planului, pe date făcute de mână."""
import unittest
from datetime import date, timedelta

from mymoneylab import conducerea as c
from mymoneylab import conducerea_c1 as c1


def zile_bursa(de_la: date, n: int) -> list[date]:
    rez, z = [], de_la
    while len(rez) < n:
        if z.weekday() < 5:
            rez.append(z)
        z += timedelta(days=1)
    return rez


def notificare(zi: str, *tt, **extra) -> dict:
    return dict({"zi": zi, "titlu": "Tranzactii management - art. 19", "pdf": ["https://bvb.ro/x.pdf"],
                 "tranzactii": [{"fel": f, "pret": p, "volum": v, "moneda": "RON", "zi": "2024-01-02"}
                                for f, p, v in tt], "motiv": ""}, **extra)


class Planul(unittest.TestCase):
    def test_pragurile_din_plan(self):
        # docs/Jurnal-forecast.md, „Planul C1” (b257ea6), fixate înaintea codului
        self.assertEqual((c1.ORIZONT, c1.MIN_CAZURI, c1.DIFERENTA, c1.PRAG_NOROC, c1.RULARI, c1.SAMANTA),
                         (60, 30, 0.20, 0.05, 1000, 2026))


class Notificarile(unittest.TestCase):
    def test_folosite_numai_citite_si_neinlocuite(self):
        firme = {"X": {"notificari": [notificare("02.01.2024 18:00:00", (c.CUMPARARE, 2.0, 100)),
                                      notificare("03.01.2024 18:00:00", (c.CUMPARARE, 2.0, 100), inlocuita="x"),
                                      dict(notificare("04.01.2024 18:00:00"), motiv="formular scanat")]}}
        nn, lasate = c1.folosite(firme)
        self.assertEqual(len(nn["X"]), 1)
        self.assertEqual(lasate, {"înlocuită de o erată": 1, "formular scanat": 1})

    def test_netul_pe_luna_publicarii(self):
        # publicată pe 1 februarie: intră în februarie, oricare ar fi ziua tranzacției; „nu intră” nu se numără
        ll = c1.luni([notificare("31.01.2024 18:00:00", (c.CUMPARARE, 2.0, 100), (c.VANZARE, 1.0, 50)),
                      notificare("01.02.2024 09:00:00", (c.VANZARE, 3.0, 10), (c.NU_INTRA, 0.0, 999))])
        self.assertEqual(ll["2024-01"]["net"], 150.0)
        self.assertEqual((ll["2024-02"]["net"], ll["2024-02"]["n_vanzari"], ll["2024-02"]["n_cumparari"]), (-30.0, 1, 0))


class Cazurile(unittest.TestCase):
    def setUp(self):
        self.zile = zile_bursa(date(2024, 1, 1), 400)
        self.tr = [100 * 1.001 ** i for i in range(400)]                 # titlul urcă 0,1% pe ședință
        self.pz = (self.zile, [100.0] * 400)                             # piața stă pe loc

    def test_pornirea_ultima_sedinta_a_lunii(self):
        self.assertEqual(self.zile[c1.pornire(self.zile, "2024-01")], date(2024, 1, 31))
        self.assertIsNone(c1.pornire(self.zile, "2023-12"))

    def test_fara_suprapunere_si_fara_orizont(self):
        net = lambda x: {"net": x}
        ll = {"2024-01": net(5), "2024-02": net(5), "2024-04": net(5), "2024-05": net(-5), "2025-07": net(5)}
        cc, iesite = c1.cazuri(self.zile, self.tr, ll, self.pz)
        # februarie e la ~21 de ședințe de ianuarie; aprilie, la 65; iulie 2025, fără 60 de ședințe după
        self.assertEqual([x["luna"] for x in cc], ["2024-01", "2024-04"])
        self.assertEqual(iesite["la mai puțin de 60 de ședințe de cazul dinainte"], 1)
        self.assertEqual(iesite["fără 60 de ședințe sau fără BET-TR după"], 1)
        self.assertAlmostEqual(cc[0]["fata_de_bet"], 1.001 ** 60 - 1)
        sub, _ = c1.cazuri(self.zile, self.tr, ll, self.pz, -1)
        self.assertEqual([x["luna"] for x in sub], ["2024-05"])


class Masura(unittest.TestCase):
    def test_reperul_media_pe_cazuri(self):
        oarecare = {"A": [True, False], "B": [True, True, True, False]}
        cc = [{"simbol": "A", "fata_de_bet": 0.1}, {"simbol": "B", "fata_de_bet": -0.1},
              {"simbol": "B", "fata_de_bet": 0.3}]
        m = c1.masura(cc, oarecare)
        self.assertAlmostEqual(m["peste_bet"], 2 / 3)
        self.assertAlmostEqual(m["reper"], (0.5 + 0.75 + 0.75) / 3)
        self.assertAlmostEqual(m["mediana_fata_de_bet"], 0.1)

    def test_norocul_aceeasi_samanta_acelasi_rezultat(self):
        oarecare = {"A": [True, False] * 50}
        cc = [{"simbol": "A"}] * 30
        self.assertEqual(c1.noroc(cc, oarecare, 0.5, 200), c1.noroc(cc, oarecare, 0.5, 200))
        self.assertEqual(c1.noroc(cc, oarecare, 0.0, 50), 1.0)
        self.assertEqual(c1.noroc(cc, {"A": [False] * 10}, 0.1, 50), 0.0)

    def test_verdictul(self):
        m = {"n": 30, "diferenta": 0.20}
        self.assertEqual(c1.verdict(m, 0.05), "trece")
        self.assertEqual(c1.verdict(m, 0.06), "nu trece")
        self.assertEqual(c1.verdict(dict(m, diferenta=0.19), 0.0), "nu trece")
        self.assertEqual(c1.verdict(dict(m, n=29), 0.0), "prea puține")


if __name__ == "__main__":
    unittest.main()


class UltimeleDouasprezeceLuni(unittest.TestCase):
    def setUp(self):
        import json, tempfile
        from pathlib import Path
        self.dosar = tempfile.TemporaryDirectory()
        self.cale = Path(self.dosar.name) / "conducerea.json"
        nn = [notificare("25.11.2025 10:00:00", (c.CUMPARARE, 2.0, 1000), (c.NU_INTRA, 0.0, 50)),
              notificare("24.11.2025 10:00:00", (c.CUMPARARE, 9.0, 9000)),          # cu o zi prea veche
              notificare("10.06.2026 10:00:00", (c.VANZARE, 1.0, 500)),
              notificare("11.06.2026 10:00:00", (c.VANZARE, 1.0, 500), inlocuita="12.06.2026 10:00:00"),
              dict(notificare("12.06.2026 10:00:00"), motiv="formular scanat sau fără etichete")]
        self.cale.write_text(json.dumps({"firme": {"X": {"notificari": nn}}}), encoding="utf-8")

    def tearDown(self):
        self.dosar.cleanup()

    def test_fereastra_netul_si_necitite(self):
        d = c1.ultimele_12("x", date(2026, 11, 24), self.cale)
        self.assertEqual((d["cumparari"], d["vanzari"], d["net"]), (1, 1, 1500.0))
        self.assertEqual([n["zi"][:10] for n in d["notificari"]], ["10.06.2026", "25.11.2025"])
        self.assertEqual(d["notificari"][1]["nu_intra"], 1)
        self.assertEqual([n["motiv"] for n in d["necitite"]], ["formular scanat sau fără etichete"])
        self.assertIsNone(c1.ultimele_12("Y", date(2026, 11, 24), self.cale))

    def test_pe_fisa(self):
        from mymoneylab import pagina
        d = c1.ultimele_12("X", date(2026, 11, 24), self.cale)
        h = pagina.html_conducerea("X", d, proba={})
        self.assertIn("Conducerea, în ultimele 12 luni: 1 cumpărare, 1 vânzare, net +1.500 lei", h)
        self.assertIn('href="https://bvb.ro/x.pdf"', h)
        self.assertIn("Necitite în aceeași perioadă: 1", h)
        self.assertIn("nu e printre ele", pagina.html_conducerea("ALR", None))


class Randul32(unittest.TestCase):
    def test_din_date(self):
        import json, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "conducerea.json"
            nn = [notificare("10.06.2026 10:00:00", (c.VANZARE, 2.0, 500)),
                  dict(notificare("12.06.2026 10:00:00"), motiv="formular scanat sau fără etichete")]
            cale.write_text(json.dumps({"firme": {"X": {"notificari": nn}, "Y": {"notificari": []}}}), encoding="utf-8")
            r = c1.rand_32("X", date(2026, 11, 24), cale)
            self.assertEqual(r["net"], -1000.0)
            self.assertEqual(r["cifra"], "0 cumpărări, 1 vânzare, net −1.000 lei, 24.11.2025 – 24.11.2026; 1 necitite (nu intră)")
            self.assertEqual(c1.rand_32("Y", date(2026, 11, 24), cale)["cifra"], "nicio notificare, 24.11.2025 – 24.11.2026")
            self.assertIsNone(c1.rand_32("Z", date(2026, 11, 24), cale))


class ScriereaLunara(unittest.TestCase):
    def setUp(self):
        import json, tempfile
        from pathlib import Path
        self.dosar = tempfile.TemporaryDirectory()
        d = Path(self.dosar.name)
        self.cale, self.jurnal, self.detalii = d / "conducerea.json", d / "forecast.jsonl", d / "detalii.jsonl"
        firme = {"A": {"notificari": [notificare("05.11.2026 18:00:00", (c.CUMPARARE, 2.0, 1000))]},
                 "B": {"notificari": [notificare("06.11.2026 18:00:00", (c.VANZARE, 2.0, 1000))]},
                 "C": {"notificari": [notificare("30.10.2026 18:00:00", (c.CUMPARARE, 2.0, 1000))]}}
        self.cale.write_text(json.dumps({"firme": firme}), encoding="utf-8")

    def tearDown(self):
        self.dosar.cleanup()

    def test_numai_netul_peste_zero_al_lunii_o_singura_data(self):
        from mymoneylab import jurnal_forecast as jf
        n = c1.scrie("2026-11", date(2026, 11, 27), self.cale, self.jurnal, self.detalii)
        self.assertEqual(n, 1)
        f = jf.citeste(self.jurnal)[0]
        self.assertEqual((f.simbol, f.eveniment, f.p, f.date_pana_la, f.scris), ("A", "C1", "1", "2026-11-30", "2026-11-27"))
        d = jf.citeste_detalii(self.detalii)[0]
        self.assertEqual((d["luna"], d["net"], d["afirmatia"]), ("2026-11", 2000.0, "peste BET-TR la 60 de ședințe"))
        with self.assertRaises(ValueError):
            c1.scrie("2026-11", date(2026, 12, 1), self.cale, self.jurnal, self.detalii)

    def test_seara_nu_ia_C1_drept_E6(self):
        # un rând C1 cu „date până la” ziua serii nu trebuie să oprească scrierea E6 / E12
        from mymoneylab import descarca_actiuni as da, jurnal_forecast as jf
        jf.adauga([jf.Forecast("2026-11-30", "2026-11-30", "A", "C1", "1", c1.REGULA, "1")], self.jurnal)
        self.assertFalse(da.jurnal_scris(date(2026, 11, 30), self.jurnal))

    def test_luna_incheiata(self):
        # 30.11.2026 e sărbătoare (Sf. Andrei): ultima ședință a lui noiembrie e 27.11
        self.assertEqual(c1.luna_incheiata(date(2026, 11, 27)), "2026-11")
        self.assertEqual(c1.luna_incheiata(date(2026, 11, 26)), "2026-10")
        self.assertEqual(c1.luna_incheiata(date(2026, 12, 2)), "2026-11")

    def test_judecata_pe_jurnal_gol(self):
        self.assertEqual(c1.judeca(self.jurnal)["verdict"], "nimic scris încă")
