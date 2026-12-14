"""Desenele de mână și șabloanele graficului (`desene.py`): verificarea, păstrarea pe disc cu prețul neajustat, copia
înainte de „Șterge toate”, șabloanele.

Nu acoperă: trasul cu mouse-ul (JavaScript-ul, probat pe serverul autorului); fișierele reale din `date/desene/`."""
import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from mymoneylab import desene


def linie(id_="d1", p1=("2026-07-06", 102.0), p2=("2026-08-31", 91.0), **alt):
    return {"id": id_, "fel": "linie", "puncte": [list(p1), list(p2)], **alt}


class Verificarea(unittest.TestCase):
    def test_desenul_bun_curatat(self):
        d = desene.verifica({**linie(prelungita=1), "facut": "2026-11-17", "strain": "x"})
        self.assertEqual(d, {"id": "d1", "fel": "linie", "puncte": [["2026-07-06", 102.0], ["2026-08-31", 91.0]],
                             "culoare": "#1f5fbf", "facut": "2026-11-17", "prelungita": True})
        t = desene.verifica({"id": "t", "fel": "text", "puncte": [["2026-11-16T10:35", 86.5]], "text": "  ține 86? "})
        self.assertEqual((t["text"], t["puncte"][0][0], t["culoare"]), ("ține 86?", "2026-11-16T10:35", "#1f5fbf"))

    def test_refuzate(self):
        for d in ({**linie(), "fel": "elliott"}, linie(p2=("2026-08-31", -1)), linie(p2=("31.08.2026", 91)),
                  {**linie(), "puncte": [["2026-07-06", 102.0]]}, linie(culoare="red"), linie(id_="../x"),
                  linie(p1=("2026-07-06", True)), linie(p1=("2026-07-06", float("nan"))),
                  {"id": "t", "fel": "text", "puncte": [["2026-11-16", 86.5]], "text": "  "}, "nu e obiect"):
            with self.assertRaises(ValueError, msg=str(d)):
                desene.verifica(d)

    def test_factorul_zilei(self):
        f = {date(2026, 7, 6): 0.5, date(2026, 8, 31): 1.0}
        self.assertEqual(desene.factor(f, date(2026, 7, 6)), 0.5)
        self.assertEqual(desene.factor(f, date(2026, 7, 7)), 0.5)       # zi fără ședință: ultima de dinainte
        self.assertEqual(desene.factor(f, date(2026, 1, 1)), 1.0)       # înaintea istoricului
        self.assertEqual(desene.factor({}, date(2026, 1, 1)), 1.0)


class Pastrarea(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        # o împărțire 1:2 după 1.08.2026: prețurile de dinainte, pe ecran, sunt la jumătate (factorul 0,5)
        self.f = {date(2026, 7, 6): 0.5, date(2026, 8, 31): 1.0}

    def tearDown(self):
        self.tmp.cleanup()

    def test_pune_tine_pretul_neajustat_si_il_da_ajustat(self):
        n = desene.schimba("tgn", "pune", json.dumps(linie(p1=("2026-07-06", 51.0))), dosar=self.d, f=self.f)
        self.assertEqual(n, 1)
        pe_disc = json.loads((self.d / "TGN.json").read_text(encoding="utf-8"))["desene"][0]
        self.assertEqual(pe_disc["puncte"], [["2026-07-06", 102.0], ["2026-08-31", 91.0]])   # 51 / 0,5 = 102
        self.assertEqual(desene.pentru_grafic("TGN", self.d, self.f)[0]["puncte"], [["2026-07-06", 51.0], ["2026-08-31", 91.0]])
        # fără împărțire (factorul 1), aceeași linie apare la prețul din ziua ei
        self.assertEqual(desene.pentru_grafic("TGN", self.d, {})[0]["puncte"][0], ["2026-07-06", 102.0])

    def test_acelasi_id_inlocuieste_sterge_un_desen(self):
        desene.schimba("TGN", "pune", json.dumps(linie()), dosar=self.d, f={})
        desene.schimba("TGN", "pune", json.dumps(linie("d2")), dosar=self.d, f={})
        self.assertEqual(desene.schimba("TGN", "pune", json.dumps(linie(p2=("2026-09-01", 90))), dosar=self.d, f={}), 2)
        self.assertEqual(desene.citeste("TGN", self.d)[0]["puncte"][1], ["2026-09-01", 90.0])
        self.assertEqual(desene.schimba("TGN", "sterge", id_="d1", dosar=self.d), 1)
        self.assertEqual([x["id"] for x in desene.citeste("TGN", self.d)], ["d2"])
        self.assertEqual([p.name for p in self.d.iterdir()], ["TGN.json"])          # fără temporare rămase

    def test_sterge_tot_face_intai_copia(self):
        desene.schimba("TGN", "pune", json.dumps(linie()), dosar=self.d, f={})
        inainte = (self.d / "TGN.json").read_text(encoding="utf-8")
        self.assertEqual(desene.schimba("TGN", "sterge_tot", dosar=self.d, acum=datetime(2026, 11, 17, 14, 5, 9)), 0)
        copie = self.d / "copii" / "TGN-inainte-de-stergere-2026-11-17_14.05.09.json"
        self.assertEqual(copie.read_text(encoding="utf-8"), inainte)
        self.assertEqual(desene.citeste("TGN", self.d), [])

    def test_refuzurile_nu_scriu_nimic(self):
        for actiune, desen in (("pune", "{nu json"), ("pune", json.dumps(linie(culoare="red"))), ("muta", "")):
            with self.assertRaises(ValueError):
                desene.schimba("TGN", actiune, desen, dosar=self.d, f={})
        with self.assertRaises(ValueError):
            desene.schimba("../TGN", "pune", json.dumps(linie()), dosar=self.d, f={})
        self.assertEqual(list(self.d.iterdir()), [])

    def test_desenul_stricat_in_fisier_se_lasa_deoparte(self):
        (self.d / "TGN.json").write_text(json.dumps({"desene": [linie(), {"fel": "linie"}]}), encoding="utf-8")
        self.assertEqual([x["id"] for x in desene.pentru_grafic("TGN", self.d, {})], ["d1"])


class Sabloanele(unittest.TestCase):
    def test_salveaza_implicit_sterge(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            self.assertEqual(desene.sablon_implicit(d), {})
            desene.schimba_sablon("salveaza", " Zilnic ", "simbol=TGN&perioada=1A&s=ev,ma&p=rsi,vol&g=trend&bare=50",
                                  dosar=d)
            self.assertEqual(desene.sabloane(d)["sabloane"], {"Zilnic": {"s": "ev,ma", "p": "rsi,vol", "g": "trend"}})
            desene.schimba_sablon("implicit", "Zilnic", dosar=d)
            self.assertEqual(desene.sablon_implicit(d), {"s": "ev,ma", "p": "rsi,vol", "g": "trend"})
            with self.assertRaises(ValueError):
                desene.schimba_sablon("implicit", "Altul", dosar=d)
            desene.schimba_sablon("sterge", "Zilnic", dosar=d)
            self.assertEqual(desene.sabloane(d), {"implicit": None, "sabloane": {}})
            desene.schimba_sablon("salveaza", "Gol", "simbol=TGN&p=", dosar=d)              # niciun panou: se ține
            self.assertEqual(desene.sabloane(d)["sabloane"]["Gol"], {"p": ""})


if __name__ == "__main__":
    unittest.main()
