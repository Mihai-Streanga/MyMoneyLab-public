"""Descărcarea prin API (`descarca_api.py`) pe un client fals: răspunsurile `DailyValues` și `Trades` refăcute din
corpusul bvb.ro (4.11.2026, R3202A cu dobânda din calcul, R2711A cu dobânda dedusă), în forma reală a API-ului
(execuțiile de la aceeași oră și preț comasate, ora cu milisecunde și „Z”). Fișierele scrise trebuie să fie cele de
pe bvb.ro: rândul istoricului identic, tranzacțiile identice pe (oră, preț). Nu acoperă: API-ul real (proba din
4.11.2026, în docstring-ul modulului) și registrul din `Level2` față de bvb.ro (omite niveluri bid)."""
import dataclasses
import json
import tempfile
import unittest
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from mymoneylab import deschidere, descarca_api, descarca_bvb, emisiuni, istoric_lipit, registru, broker
from tests import fara_referinte, test_descarca_bvb


def incarca_html(simbol: str, zi, dosar=None):
    """Istoricul din fișierul HTML descărcat în ziua `zi` (mutată din `descarca_bvb`, B68: o cheamă numai testele)."""
    from pathlib import Path as _P
    cale = _P(dosar or descarca_bvb.DESCARCARI) / zi.isoformat() / f"{simbol}.html"
    return descarca_bvb.citeste_html(cale.read_text(encoding="utf-8"), simbol, f"{zi}/{cale.name}")

ZI = date(2026, 11, 4)


def _f(x: D) -> float:
    return float(x)


class ClientFals:
    """`DailyValues` din istoricul lipit (REGT), `Trades` din CSV-ul bvb.ro al zilei, comasat pe (oră, preț)."""

    def __init__(self, simboluri, niveluri=()):
        self.dv, self.tr, self.niveluri, self.cerute = {}, {}, list(niveluri), []
        for s in simboluri:
            self.dv[s] = [{"Symbol": s, "Date": z.zi.isoformat(), "Open": _f(z.deschidere), "Low": _f(z.minim),
                           "High": _f(z.maxim), "Close": _f(z.inchidere), "Volume": z.volum, "Value": _f(z.valoare),
                           "Trades": z.tranzactii}
                          for z in istoric_lipit.incarca(s).zile if z.piata == "REGT" and z.zi <= ZI]
            grup = defaultdict(lambda: [0, 0])
            for t in deschidere.tranzactii(s, ZI):
                grup[(t.ora, t.pret)][0] += t.volum
                grup[(t.ora, t.pret)][1] += 1
            self.tr[s] = [{"Symbol": s, "Date": f"{ZI}T{o:%H:%M:%S}.{i:03d}Z", "Price": _f(p), "Volume": v,
                           "Trades": n, "Agres": 1, "BidQ": 1, "Bid": 1.0, "Ask": 1.0, "AskQ": 1}
                          for i, ((o, p), (v, n)) in enumerate(sorted(grup.items()))]

    def daily_values(self, s, a, b):
        self.cerute.append(("DailyValues", s))
        return [r for r in self.dv[s] if a.isoformat() <= r["Date"] <= b.isoformat()]

    def trades(self, s, a, b):
        self.cerute.append(("Trades", s))
        return [r for r in self.tr[s] if a.isoformat() <= r["Date"][:10] <= b.isoformat()]

    def level2(self, s, n):
        self.cerute.append(("Level2", s))
        return self.niveluri[:n]


def grupat(tt) -> dict:
    g = defaultdict(lambda: [0, D(0)])
    for t in tt:
        g[(t.ora, t.pret)][0] += t.volum
        g[(t.ora, t.pret)][1] += t.valoare
    return {k: tuple(v) for k, v in g.items()}


class CaPeBvb(unittest.TestCase):
    SIMBOLURI = ("R3202A", "R2711A")

    def scrie(self, sursa_registru="api", niveluri=({"BidQ": 10, "Bid": 97.85, "Ask": 98.3998, "AskQ": 10},),
              lista=None):
        d = tempfile.TemporaryDirectory(prefix="tmp-api-")
        self.addCleanup(d.cleanup)
        c = ClientFals(self.SIMBOLURI, niveluri)
        s = descarca_api.Sursa(c, ZI, lista=lista, registru=sursa_registru)
        rez = descarca_bvb.descarca_toate(list(self.SIMBOLURI), ZI, Path(d.name), numai_ziua=True, sursa=s)
        return Path(d.name) / ZI.isoformat(), rez, c, s

    def test_randul_zilei_identic_cu_bvb(self):
        tinta, rez, _, _ = self.scrie()
        self.assertEqual(rez, [("R3202A", 1), ("R2711A", 1)])
        for s in self.SIMBOLURI:
            with self.subTest(s):
                api = descarca_bvb.citeste_html((tinta / f"{s}.html").read_text(encoding="utf-8"), s, s).zile
                bvb = tuple(z for z in incarca_html(s, ZI).zile if z.zi == ZI and z.piata == "REGT")
                self.assertEqual(api, bvb)        # cu „Pret mediu” refăcut și variația față de ziua precedentă

    def test_tranzactiile_identice_pe_ora_si_pret(self):
        # R2711A fără data de referință (bvb.ro o dă din 9.11.2026): dobânda dedusă din valoarea tranzacției
        tinta, _, c, s = self.scrie(lista=fara_referinte(emisiuni.incarca(), "R2711A"))
        self.assertEqual(self.scrie()[3].deduse, [])                 # cu ea, calculată
        for x in self.SIMBOLURI:
            with self.subTest(x):
                api = deschidere.citeste_csv((tinta / "tranzactii" / f"{x}.csv").read_bytes(), x, ZI, x)
                self.assertEqual(grupat(api), grupat(deschidere.tranzactii(x, ZI)))
                self.assertEqual(len(api), len(c.tr[x]))          # un rând pe rândul API, comasat
        self.assertEqual(s.deduse, ["R2711A"])                    # ultimele 30 de zile dinaintea cuponului
        j = json.loads((tinta / "sursa.json").read_text(encoding="utf-8"))
        self.assertEqual((j["sursa"], j["dobanda_dedusa"]), (descarca_api.SURSA["sursa"], ["R2711A"]))

    def test_randurile_altei_emisiuni_opresc(self):
        """5.11.2026: răspunsul decalat aducea tranzacțiile altei emisiuni; rândurile cu alt `Symbol` sau altă zi
        opresc emisiunea, nimic scris."""
        c = ClientFals(self.SIMBOLURI)
        c.tr["R2711A"] = c.tr["R3202A"]
        s = descarca_api.Sursa(c, ZI, registru="api")
        with self.assertRaisesRegex(ValueError, "am cerut R2711A și a venit un rând cu Symbol=R3202A"):
            s("R2711A", None)
        c.tr["R2711A"] = [{**t, "Symbol": "R2711A", "Date": "2026-11-03T10:00:00.000Z"} for t in c.tr["R3202A"]]
        c.trades = lambda simbol, a, b: c.tr[simbol]          # ca un server care n-ar respecta intervalul
        with self.assertRaisesRegex(ValueError, "în afara intervalului"):
            s("R2711A", None)
        c.dv["R3202A"] = [{**z, "Symbol": "R2711A"} for z in c.dv["R3202A"]]
        with self.assertRaisesRegex(ValueError, "DailyValues: am cerut R3202A"):
            s("R3202A", "zi")

    def test_legatura_in_sursa_json(self):
        """Mesajele fără `cmd` și redeschiderile clientului (5.11.2026) ajung în `sursa.json`, de seară și intrazi;
        fără ele, cheia lipsește."""
        tinta, _, c, s = self.scrie()
        self.assertNotIn("legatura", json.loads((tinta / "sursa.json").read_text(encoding="utf-8")))
        c.nesolicitate, c.redeschideri = ["la Trades: câmpurile ['Tip']"], ["Trades: serverul a închis legătura"]
        self.assertEqual(s.descriere_seara["legatura"], {"nesolicitate": c.nesolicitate,
                                                         "redeschideri": c.redeschideri})
        d = Path(tinta.parent / "intrazi")
        descarca_bvb.descarca_intrazi(["R3202A"], d, "proba", sursa=s)
        j = json.loads((d / "sursa.json").read_text(encoding="utf-8"))
        self.assertEqual(j["legatura"]["redeschideri"], c.redeschideri)
        self.assertEqual(list(j["ore"]), ["R3202A"])          # clipa dinaintea cererii, tăietura de seară

    def test_valoarea_la_ban_pe_brutul_rotunjit(self):
        # R3202A, 4.11.2026: dobânda la decontare 5,184247; 66 × (98,3999 + 5,184247 → 103,58) = 6.836,28 (bvb.ro)
        csv = descarca_api.tranzactii_csv("R3202A", [{"Date": "2026-11-04T11:50:37.097Z", "Price": 98.3999,
                                                      "Volume": 66}], D("5.184247"))
        self.assertEqual(csv.decode().splitlines()[1], "R3202A;REGT;98,3999;66;6836,2800;04.11.2026 11:50:37")

    def test_dobanda_la_4_zecimale_inainte_de_ban(self):
        # R2710A, 5.11.2026, 12:04:12: dobânda 0,355068 → 0,3551; 56 × (100,2499 + 0,3551 = 100,6050 → 100,61)
        # = 5.634,16 (bvb.ro); fără rotunjirea dobânzii, 100,604968 → 100,60, 5.633,60
        csv = descarca_api.tranzactii_csv("R2710A", [{"Date": "2026-11-05T12:04:12.773Z", "Price": 100.2499,
                                                      "Volume": 56}], D("0.3550684931506849315068493151"))
        self.assertEqual(csv.decode().splitlines()[1], "R2710A;REGT;100,2499;56;5634,1600;05.11.2026 12:04:12")

    def test_registrul_din_level2(self):
        tinta, _, _, _ = self.scrie(niveluri=({"BidQ": 1500, "Bid": 97.85, "Ask": 98.3998, "AskQ": 10},
                                              {"BidQ": 16, "Bid": 97.8001, "Ask": None, "AskQ": 0}))
        n = registru.citeste((tinta / "registru" / "R3202A.html").read_text(encoding="utf-8"))
        self.assertEqual(n, (registru.Nivel(1500, D("97.8500"), D("98.3998"), 10),
                             registru.Nivel(16, D("97.8001"), None, None)))

    def test_registrul_de_pe_bvb_implicit(self):
        with mock.patch.object(descarca_bvb, "registru_bvb", lambda s, _: f"<table id=gvMMOrderBook>{s}</table>"):
            tinta, rez, c, s = self.scrie(sursa_registru="bvb")
        self.assertEqual(descarca_api.REGISTRU, "bvb")
        self.assertEqual((tinta / "registru" / "R3202A.html").read_text(encoding="utf-8"),
                         "<table id=gvMMOrderBook>R3202A</table>")
        self.assertNotIn("Level2", [x[0] for x in c.cerute])
        self.assertEqual(s.pauza, descarca_bvb.PAUZA)

    def test_valoarea_nepotrivita_opreste(self):
        c = ClientFals(["R3202A"])
        (azi,) = [r for r in c.dv["R3202A"] if r["Date"] == ZI.isoformat()]
        azi["Value"] = round(azi["Value"] + 0.01, 2)
        with self.assertRaisesRegex(ValueError, "valoarea tranzacțiilor refăcută"):
            descarca_api.Sursa(c, ZI, registru="api")("R3202A", "zi")


class Istoricul(unittest.TestCase):
    def dv(self, zi, close, volum=10, tranz=1):
        return {"Date": zi.isoformat(), "Open": close, "Low": close, "High": close, "Close": close,
                "Volume": volum, "Value": round(volum * close, 2), "Trades": tranz}

    def tr(self, zi, pret, volum, n=1):
        return {"Date": f"{zi}T10:00:00.000Z", "Price": pret, "Volume": volum, "Trades": n}

    def test_prima_zi_fata_de_oferta(self):
        z = date(2026, 5, 21)
        f = descarca_api.istoric_html("X", [self.dv(z, 100.7997)], [self.tr(z, 100.7997, 10)], z, [], oferta=True)
        (r,) = descarca_bvb.citeste_html(f, "X").zile
        self.assertEqual(r.variatie, D("0.80"))
        with self.assertRaisesRegex(ValueError, "închiderea precedentă"):
            descarca_api.istoric_html("X", [self.dv(z, 100.7997)], [self.tr(z, 100.7997, 10)], z, [])

    def test_media_si_variatia(self):
        a, b = date(2026, 11, 3), date(2026, 11, 4)
        zile = [self.dv(a, 97.8002), {**self.dv(b, 98.4, 359, 5), "Value": 37029.82}]
        tt = [self.tr(b, 97.8002, 259, 3), self.tr(b, 98.3999, 66), self.tr(b, 98.4, 34)]
        (r,) = descarca_bvb.citeste_html(descarca_api.istoric_html("X", zile, tt, b), "X").zile
        self.assertEqual((r.mediu, r.variatie), (D("97.9673"), D("0.61")))

    def test_ziua_nepotrivita(self):
        a, b = date(2026, 10, 5), date(2026, 10, 6)
        zile = [self.dv(a - timedelta(days=1), 100), self.dv(a, 100, 530, 2), self.dv(b, 100)]
        tt = [self.tr(a, 100, 1055, 3), self.tr(b, 100, 10)]
        sarite = []
        f = descarca_api.istoric_html("X", zile, tt, a, sarite)
        self.assertEqual([z.zi for z in descarca_bvb.citeste_html(f, "X").zile], [b])
        self.assertEqual(sarite, [("2026-10-05", "Trades dă 3 execuții și 1055 titluri, DailyValues 2 și 530")])
        with self.assertRaisesRegex(ValueError, "2026-10-05: Trades dă"):     # ultima zi nepotrivită oprește
            descarca_api.istoric_html("X", zile[:2], tt, a, [])

    def test_randul_diferit_de_istoricul_lipit_se_sare(self):
        a, b = date(2026, 10, 5), date(2026, 10, 6)
        zile = [self.dv(a - timedelta(days=1), 100), self.dv(a, 100), self.dv(b, 101)]
        f = descarca_api.istoric_html("X", zile, [self.tr(a, 100, 10), self.tr(b, 101, 10)], a)
        rr = descarca_bvb.citeste_html(f, "X").zile
        vechi = {(z.zi, z.piata): z for z in rr}
        vechi[(b, "REGT")] = rr[0].__class__(**{**rr[0].__dict__, "mediu": D("100.9000")})
        sarite = []
        taiat = descarca_api.fara_diferite(f, "X", vechi, sarite)
        self.assertEqual([z.zi for z in descarca_bvb.citeste_html(taiat, "X").zile], [a])
        self.assertEqual(sarite, [("2026-10-06", "diferă de istoricul lipit: mediu 100.9000 → 101.0000")])

    def test_zecimalele_in_plus_opresc(self):
        with self.assertRaisesRegex(ValueError, "mai mult de 4 zecimale"):
            descarca_api._zec(98.40001, 4, "Close")


class IstoriculExistent(unittest.TestCase):
    """B19: numai „nicio sursă” e istoric gol; un istoric care nu se citește oprește tabelul întreg, cu motivul."""

    def setUp(self):
        self.s = descarca_api.Sursa(ClientFals([]), ZI, lista={}, calendar=object(), registru="api")

    def test_fara_sursa_e_gol(self):
        with mock.patch.object(istoric_lipit, "surse", lambda s: []):
            self.assertEqual(self.s.existent("R9999Z"), {})

    def test_istoricul_care_nu_se_citeste_opreste(self):
        def stricat(s):
            raise ValueError(f"{s}: fișierul stricat")
        a = istoric_lipit.incarca("R3202A")
        z = a.zile[0]
        alt = istoric_lipit.Istoric("R3202A", (dataclasses.replace(z, volum=z.volum + 1),), "alta")
        for cum, surse in (("stricat", stricat), ("diferite", lambda s: [a, alt])):
            with self.subTest(cum), mock.patch.object(istoric_lipit, "surse", surse):
                with self.assertRaisesRegex(ValueError, "istoricul lipit nu se citește .*tabelul întreg, nescris"):
                    self.s.existent("R3202A")


class Pornirea(unittest.TestCase):
    """`main --seara`, fără legătura cu API-ul: o linie în jurnal, nimic descărcat, iar rezerva nu pornește singură."""

    def test_fara_legatura(self):
        class Ceas(descarca_bvb.datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2026, 11, 3, 19, 5)

        def refuza(zi):
            raise broker.EroareAPI("login refuzat")

        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(descarca_bvb, "datetime", Ceas), mock.patch.object(descarca_bvb, "DESCARCARI", Path(d)), \
                mock.patch.object(descarca_bvb, "zi_de_bursa", lambda zi: True), \
                mock.patch.object(descarca_bvb.emisiuni_bvb, "reimprospateaza", lambda *a: []), \
                mock.patch.object(descarca_api, "deschide", refuza), \
                mock.patch.object(descarca_bvb, "descarca", side_effect=AssertionError("bvb.ro nu pornește singur")):
            cod = descarca_bvb.main(["--seara", "R3202A"])
            jurnal = (Path(d) / "jurnal.txt").read_text(encoding="utf-8")
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()), ["jurnal.txt"])
        self.assertEqual(cod, 1)
        self.assertIn("legătura din API: login refuzat; nedescărcat", jurnal)


if __name__ == "__main__":
    unittest.main()


class ClientEtf:
    """Un ETF sintetic, în forma reală a API-ului (TVBETETF, 5.11.2026): `Symbol` pe REGS, fără scadență și cupon;
    `Value` cu 3 zecimale pe o zi veche; o poziție în portofoliu, alături de o emisiune Fidelis și de cash."""
    ZI = date(2026, 11, 5)

    def __init__(self):
        self.cerute = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def login(self, *_):
        pass

    def symbol(self, s):
        self.cerute.append(("Symbol", s))
        return {"Symbol": s, "Market": "(BVB) REGS", "FinalDate": None, "CouponY": None}

    def portfolio(self):
        return [{"Symbol": "ETFX", "Quantity": 30, "PType": "A"}, {"Symbol": "R3202A", "Quantity": 2, "PType": "A"},
                {"Symbol": "RON", "Quantity": 100.5, "PType": "B"}]

    def daily_values(self, s, a, b):
        rr = [{"Symbol": s, "Date": "2026-04-01", "Open": 47.0, "Low": 47.0, "High": 47.0, "Close": 47.0,
               "Volume": 1, "Value": 47.0, "Trades": 1},           # înaintea ferestrei: închiderea precedentă
              {"Symbol": s, "Date": "2026-11-04", "Open": 59.03, "Low": 58.8, "High": 59.89, "Close": 59.7,
               "Volume": 3, "Value": 178.505, "Trades": 2},
              {"Symbol": s, "Date": "2026-11-05", "Open": 59.7, "Low": 58.85, "High": 59.7, "Close": 58.85,
               "Volume": 5, "Value": 295.95, "Trades": 3}]
        return [r for r in rr if a.isoformat() <= r["Date"] <= b.isoformat()]

    def trades(self, s, a, b):
        rr = [{"Symbol": s, "Date": "2026-11-04T10:00:01.100Z", "Price": 59.505, "Volume": 1, "Trades": 1},
              {"Symbol": s, "Date": "2026-11-04T17:00:00.000Z", "Price": 59.5, "Volume": 2, "Trades": 1},
              {"Symbol": s, "Date": "2026-11-05T10:00:06.310Z", "Price": 59.7, "Volume": 2, "Trades": 2},
              {"Symbol": s, "Date": "2026-11-05T17:44:59.000Z", "Price": 58.85, "Volume": 3, "Trades": 1}]
        return [r for r in rr if a.isoformat() <= r["Date"][:10] <= b.isoformat()]


TABEL_ETF = test_descarca_bvb.tabel(
    "<tr><td>05.11.2026</td><td>REGS</td><td>3</td><td>5</td><td>295,95</td><td>59,7000</td><td>58,8500</td>"
    "<td>59,7000</td><td>59,1900</td><td>58,8500</td><td>-1,42</td></tr>",
    "<tr><td>04.11.2026</td><td>REGS</td><td>2</td><td>3</td><td>178,51</td><td>59,0300</td><td>58,8000</td>"
    "<td>59,8900</td><td>59,5000</td><td>59,7000</td><td>0,10</td></tr>")
CSV_ETF = (descarca_bvb.ANTET_TRANZACTII + b"\n"
           b"ETFX;REGS;59,7000;1;59,7000;05.11.2026 10:00:06\n"
           b"ETFX;REGS;59,7000;1;59,7000;05.11.2026 10:00:07\n"
           b"ETFX;REGS;58,8500;3;176,5500;05.11.2026 17:44:59\n")


class TitlurileDinPortofoliu(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(prefix="tmp-titluri-")
        self.addCleanup(d.cleanup)
        self.dosar = Path(d.name)

    def sursa(self, c=None, csv=CSV_ETF, tabel=TABEL_ETF):
        return descarca_api.Sursa(c or ClientEtf(), ClientEtf.ZI, registru="api",
                                  deschizator=test_descarca_bvb.deschizator(tabel, csv))

    def test_etf_de_pe_pagina_bvb_verificat_pe_dailyvalues(self):
        c = ClientEtf()
        rez = descarca_bvb.descarca_toate(["ETFX"], ClientEtf.ZI, self.dosar, sursa=self.sursa(c))
        self.assertEqual(rez, [("ETFX", 2)])
        tinta = self.dosar / ClientEtf.ZI.isoformat()
        # fișierele sunt cele de pe pagină, octet cu octet: câte un rând pe execuție, nu rândurile comasate din Trades
        self.assertEqual((tinta / "tranzactii" / "ETFX.csv").read_bytes(), CSV_ETF)
        self.assertEqual((tinta / "ETFX.html").read_text(encoding="utf-8"), TABEL_ETF)
        self.assertNotIn(("Trades", "ETFX"), c.cerute)
        self.assertEqual(c.cerute.count(("Symbol", "ETFX")), 1)
        sursa = json.loads((tinta / "sursa.json").read_text(encoding="utf-8"))
        self.assertEqual(sursa["fara_dobanda"], ["ETFX"])
        self.assertIn("bvb.ro", sursa["fara_dobanda_sursa"])

    def test_valoarea_diferita_de_dailyvalues_opreste(self):
        # ca TVBETETF, 6.11.2026: aceleași execuții și titluri, alt preț pe un nivel
        csv = CSV_ETF.replace(b"59,7000;1;59,7000;05.11.2026 10:00:07", b"59,6500;1;59,6500;05.11.2026 10:00:07")
        (rez,) = descarca_bvb.descarca_toate(["ETFX"], ClientEtf.ZI, self.dosar, sursa=self.sursa(csv=csv))
        self.assertEqual(rez[1], "eroare: ETFX: tranzacțiile de pe bvb.ro dau 3 execuții, 5 titluri și 295.9000 lei, "
                                 "DailyValues 3, 5 și 295.95")
        self.assertFalse((self.dosar / ClientEtf.ZI.isoformat() / "tranzactii" / "ETFX.csv").exists())

    def test_tranzactiile_altei_zile_opresc(self):
        # „Descarcare rapida” dă ultima ședință: rulată după ședința următoare, ar fi alta
        csv = CSV_ETF.replace(b"05.11.2026", b"06.11.2026")
        (rez,) = descarca_bvb.descarca_toate(["ETFX"], ClientEtf.ZI, self.dosar, sursa=self.sursa(csv=csv))
        self.assertEqual(rez[1], "eroare: ETFX: tranzacțiile de pe bvb.ro sunt din 06.11.2026, nu din 05.11.2026")

    def test_fara_randul_api_verifica_pe_tabelul_paginii(self):
        class FaraRand(ClientEtf):
            def daily_values(self, s, a, b):
                return [r for r in super().daily_values(s, a, b) if r["Date"] != "2026-11-05"]
        (rez,) = descarca_bvb.descarca_toate(["ETFX"], ClientEtf.ZI, self.dosar, sursa=self.sursa(FaraRand()))
        self.assertEqual(rez, ("ETFX", 2))
        tabel = TABEL_ETF.replace("<td>295,95</td>", "<td>295,96</td>")
        (rez,) = descarca_bvb.descarca_toate(["ETFX"], ClientEtf.ZI, self.dosar,
                                             sursa=self.sursa(FaraRand(), tabel=tabel))
        self.assertIn("tabelul bvb.ro 3, 5 și 295.96", rez[1])

    def test_seara_ia_numai_titlurile_din_afara_listei(self):
        c = ClientEtf()

        @descarca_api.contextmanager
        def deschide(zi):
            yield descarca_api.Sursa(c, zi, registru="api", deschizator=test_descarca_bvb.deschizator(TABEL_ETF, CSV_ETF))
        with mock.patch.object(descarca_api, "deschide", deschide):
            linie = descarca_bvb.titlurile_serii(ClientEtf.ZI, ["R3202A"], self.dosar)
            self.assertEqual(linie, "; titlurile din portofoliu: 1 descărcate, 0 erori")
            self.assertTrue(descarca_bvb.complet(self.dosar / ClientEtf.ZI.isoformat(), "ETFX"))
            self.assertFalse((self.dosar / ClientEtf.ZI.isoformat() / "R3202A.html").exists())
            # a doua rulare (reluarea de la 19:00 sau 22:00) nu descarcă din nou
            self.assertEqual(descarca_bvb.titlurile_serii(ClientEtf.ZI, ["R3202A"], self.dosar),
                             "; titlurile din portofoliu: 0 descărcate, 0 erori, 1 complete deja")

    def test_seara_nu_se_opreste_la_eroarea_titlurilor(self):
        def deschide(zi):
            raise broker.EroareAPI("login refuzat")
        with mock.patch.object(descarca_api, "deschide", deschide):
            self.assertEqual(descarca_bvb.titlurile_serii(ClientEtf.ZI, [], self.dosar),
                             "; titlurile din portofoliu: eroare: login refuzat")
