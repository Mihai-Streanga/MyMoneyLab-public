"""Portofoliul din lipitura brokerului: forma lipiturii, ziua vânzării și costul, refăcut din calculator, față de
costul mediu din platformă. Pe ordinul de probă din ghid (R3202A, 2 × 98,00, 2.11.2026: 206,49 lei)."""
import json
import tempfile
import unittest
from datetime import date, datetime, time, timedelta
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import dobanda, emisiuni, portofoliu, zile_bursa

LIPIT = json.dumps({"holdings": [
    {"symbol": "R3202A", "quantity": 2, "avgPrice": 103.2431, "marketPrice": 102.9646, "ccy": "RON", "type": "ASSET"},
    {"symbol": "RON", "quantity": 2776.59882, "avgPrice": 0, "marketPrice": 1, "ccy": "RON", "type": "CASH"}]})
ACUM = datetime(2026, 11, 3, 19, 30)


class Lipitura(unittest.TestCase):
    def test_pozitiile_se_inlocuiesc_cumpararile_raman(self):
        d = portofoliu.cumparare({"cumparari": {}}, "R3202A", "2026-11-02", "98.00")
        d = portofoliu.lipeste(LIPIT, d, ACUM)
        self.assertEqual((d["copiat"], len(d["holdings"])), ("2026-11-03T19:30:00", 2))
        self.assertEqual(d["cumparari"]["R3202A"], {"zi": "2026-11-02", "pret": "98.00"})

    def test_listele_urmarite_nu_sunt_portofoliul(self):
        with self.assertRaisesRegex(ValueError, "holdings"):
            portofoliu.lipeste('{"lists": [{"name": "Fidelis", "symbols": ["R3112A"]}]}', {})
        with self.assertRaisesRegex(ValueError, "JSON"):
            portofoliu.lipeste("nu e json", {})

    def test_salvat_si_citit(self):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "personal" / "portofoliu.json"
            self.assertEqual(portofoliu.incarca(cale), {"cumparari": {}})
            portofoliu.salveaza(portofoliu.lipeste(LIPIT, {}, ACUM), cale)
            self.assertEqual(len(portofoliu.incarca(cale)["holdings"]), 2)
            self.assertFalse(portofoliu.inainte(cale).exists())
            portofoliu.salveaza({"cumparari": {}}, cale)
            self.assertEqual(len(portofoliu.incarca(portofoliu.inainte(cale))["holdings"]), 2, "copia de dinainte")

    def test_implicitul_e_fisierul_de_acum(self):
        """Un test care schimbă `FISIER` nu atinge portofoliul autorului (4.11.2026)."""
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "portofoliu.json"
            with mock.patch.object(portofoliu, "FISIER", cale):
                portofoliu.salveaza({"cumparari": {}, "x": 1})
                self.assertEqual(portofoliu.incarca()["x"], 1)
            self.assertTrue(cale.is_file())


class ZiuaVanzarii(unittest.TestCase):
    def test_in_sedinta_azi_dupa_ea_urmatoarea(self):
        c = zile_bursa.incarca()
        self.assertEqual(portofoliu.ziua_vanzarii(datetime(2026, 11, 3, 12, 0), c), date(2026, 11, 3))
        self.assertEqual(portofoliu.ziua_vanzarii(datetime(2026, 11, 3, 19, 30), c), date(2026, 11, 4))
        self.assertEqual(portofoliu.ziua_vanzarii(datetime(2026, 11, 6, 18, 0), c), date(2026, 11, 9))


class Calculul(unittest.TestCase):
    def test_costul_ca_in_platforma(self):
        d = portofoliu.cumparare(portofoliu.lipeste(LIPIT, {}, ACUM), "R3202A", "2026-11-02", "98.00")
        p = portofoliu.calculeaza(d, D(3), ACUM)
        self.assertEqual((p.cash, p.zi_vanzare), (D("2776.59882"), date(2026, 11, 4)))
        x, = p.pozitii
        self.assertTrue(x.potrivit)                     # 2 × 103,14 + 0,21 = 206,49 = 2 × 103,2431, la ban
        self.assertEqual(round(x.calcul.variante[0].cumparare.total, 2), D("206.49"))
        self.assertIsNotNone(x.calcul.variante[0].la_tinta)
        self.assertIn("ca în platformă", "\n".join(portofoliu.text(p)))

    def test_fara_calcul_pe_motive(self):
        """B42: rezumatul probei din API numără pozițiile fără calcul pe motive, fără cifrele contului."""
        d = {"holdings": [{"symbol": "R3202A", "quantity": 2, "avgPrice": 103.2431, "type": "BOND"},
                          {"symbol": "TVBETETF", "quantity": 3, "avgPrice": 30, "type": "ASSET"},
                          {"symbol": "M", "quantity": 4, "avgPrice": 1.5, "type": "ASSET"},
                          {"symbol": "R2706A", "quantity": 1, "avgPrice": 100, "type": "BOND"},
                          {"symbol": "XYZ29", "quantity": 1, "avgPrice": 100, "type": "BOND"},
                          {"symbol": "R2709A", "quantity": 5, "avgPrice": 100, "type": "BOND"}],
             "cumparari": {"R3202A": {"zi": "2026-11-02", "pret": "98.00"},
                           "TVBETETF": {"zi": "2026-10-01", "pret": "29.5"}, "M": {"zi": "2026-10-02", "pret": "1.4"},
                           "XYZ29": {"zi": "2026-10-03", "pret": "99"},
                           "R2709A": {"zi": "2026-11-03", "pret": "99.955",
                                      "loturi": [{"zi": "2026-11-03", "pret": "99.955", "cantitate": 4}]}},
             "fara_dobanda": ["TVBETETF", "M"]}
        p = portofoliu.calculeaza(d, D(3), ACUM)
        t = portofoliu.fara_calcul_pe_motive(p.pozitii, emisiuni.incarca())
        self.assertEqual(t, "5 (acțiune sau ETF 2, fără ziua și prețul cumpărării 1, în afara listei Fidelis 1, "
                            "calculul refuzat 1)")
        self.assertNotRegex(t, r"\d+[.,]\d")              # nicio sumă și niciun preț, numai numărători
        self.assertEqual(portofoliu.fara_calcul_pe_motive([x for x in p.pozitii if x.calcul], emisiuni.incarca()), "0")

    def test_ordinele_deschise_blocheaza_cash(self):
        d = portofoliu.lipeste(LIPIT, {}, ACUM)
        d = portofoliu.ordin(d, "R3202A", 2, "98.00", "2026-11-04")      # valabil: blochează
        d = portofoliu.ordin(d, "R3202A", 5, "97.00", "2026-11-02")      # expirat: nu
        p = portofoliu.calculeaza(d, D("0.3"), ACUM)
        activ, expirat = p.ordine
        self.assertTrue(activ.activ and not expirat.activ)
        # pe ședința din 4.11, decontare 6.11: 2 × brutul la ban + comisionul pe valoarea cu dobânda
        self.assertEqual(p.blocat, activ.total)
        self.assertEqual(p.disponibil, D("2776.59882") - activ.total)
        self.assertGreater(activ.total, D("206"))
        self.assertIn("expirat, nu mai blochează", "\n".join(portofoliu.text(p)))

    def test_vanzarea_nu_blocheaza_si_brutul_ca_platforma(self):
        """Vânzările din lista „Ordine” a autorului, 4.11.2026: R2709A 10 la 100,46 net, platforma arată 101,4463;
        R3610A 10 la 100,61, platforma 101,0984 (brutul cu dobânda la decontarea ședinței de azi, 6.11)."""
        d = portofoliu.lipeste(LIPIT, {}, ACUM)
        d = portofoliu.ordin(d, "R2709A", 10, "100.46", "2026-11-04", portofoliu.VANZARE)
        d = portofoliu.ordin(d, "R3610A", 10, "100.61", "2026-11-04", portofoliu.VANZARE)
        p = portofoliu.calculeaza(d, D("0.3"), ACUM)
        self.assertEqual([round(o.brut, 4) for o in p.ordine], [D("101.4463"), D("101.0984")])
        self.assertEqual(p.blocat, 0)
        self.assertEqual(p.ordine[0].stare, "vânzare, nu blochează bani")
        with self.assertRaises(ValueError):
            portofoliu.ordin(d, "R2709A", 1, "100", "2026-11-04", "altceva")

    def test_nedecontatele_blocheaza_ca_platforma(self):
        """„Sume blocate” din platformă, 4.11.2026: 4.702,18 = ordinele de cumpărare (2.685,26) + cumpărările din 3.11,
        decontate pe 5.11: R2709A 1.010,21 + R3610A 1.006,71 = 2.016,92. Ordinele deschise nu expiră."""
        d = {"holdings": [{"symbol": "R2709A", "quantity": 10, "avgPrice": 101.0209, "type": "BOND"},
                          {"symbol": "R3610A", "quantity": 10, "avgPrice": 100.6706, "type": "BOND"},
                          {"symbol": "CASH", "quantity": 22776.599, "avgPrice": 1, "type": "CASH"}],
             "cumparari": {"R2709A": {"zi": "2026-11-03", "pret": "99.955"},
                           "R3610A": {"zi": "2026-11-03", "pret": "100.1003"}}}
        d = portofoliu.ordin(d, "R2709A", 10, "100.46", None, portofoliu.VANZARE)
        p = portofoliu.calculeaza(d, D("0.3"), datetime(2026, 11, 4, 11, 0))
        # comisionul nerotunjit în calculator (datoria 15): toleranța față de platformă, 0,01 lei pe ordin
        self.assertLessEqual(abs(p.nedecontat - D("2016.92")), D("0.02"))
        self.assertEqual(p.blocat, p.nedecontat)
        self.assertTrue(p.ordine[0].activ)
        self.assertIn("deschis, până la anulare", "\n".join(portofoliu.text(p)))
        dupa = portofoliu.calculeaza(d, D("0.3"), datetime(2026, 11, 5, 11, 0))
        self.assertEqual(dupa.nedecontat, 0)

    def test_lista_ordine_din_platforma(self):
        """„Export” din „Ordine”, 4.11.2026, 13:02: prețul din listă e net + cuponul × 356/365 la cumpărare (netul din API,
        `Orders.Price`), net + dobânda la vânzare; „Sume blocate” 4.702,18 la primele trei cumpărări = 2.685,26 +
        nedecontatele 2.016,92."""
        randuri = [("R3112A", "Cumparare", "10", "107.2501"), ("R3203A", "Cumparare", "10", "103.9749"),
                   ("R3202A", "Cumparare", "10", "104.9212"), ("R3005A", "Cumparare", "10", "107.5677"),
                   ("R3003A", "Cumparare", "7", "107.5677"), ("R3202A", "Vanzare", "2", "103.7044"),
                   ("R3107A", "Cumparare", "8", "108.5740"), ("R3610A", "Vanzare", "10", "101.0984"),
                   ("R2709A", "Vanzare", "10", "101.4463"), ("R3606A", "Cumparare", "10", "106.1018")]
        text = "SEP=\t\nSimbol\tTip\tCantitate\tCant. executata\tPret\tStatus\tOra\n" + "".join(
            f"{s}\t{t}\t{q}\t0\t{p} RON\tIn piata\t04.11.2026 13:00\n" for s, t, q, p in randuri)
        acum = datetime(2026, 11, 4, 13, 30)
        d = {"holdings": [{"symbol": "R2709A", "quantity": 10, "avgPrice": 101.0209, "type": "BOND"},
                          {"symbol": "R3610A", "quantity": 10, "avgPrice": 100.6706, "type": "BOND"}],
             "cumparari": {"R2709A": {"zi": "2026-11-03", "pret": "99.955"},
                           "R3610A": {"zi": "2026-11-03", "pret": "100.1003"}}}
        d = portofoliu.din_lista(text, d, acum)
        nete = [(o["simbol"], o["tip"], o["pret"]) for o in d["ordine"]]
        self.assertEqual(nete[2:6], [("R3202A", "cumparare", "97.8500"), ("R3005A", "cumparare", "99.9600"),
                                     ("R3003A", "cumparare", "99.9600"),
                                     ("R3202A", "vanzare", "98.5202")])
        self.assertEqual(nete[8], ("R2709A", "vanzare", "100.4600"))
        self.assertTrue(all(o["pana_la"] is None for o in d["ordine"]))
        p = portofoliu.calculeaza(d, D("0.3"), acum)
        self.assertEqual([round(o.brut, 4) for o in p.ordine], [D(x) for _, _, _, x in randuri])
        trei = {**d, "ordine": [o for o in d["ordine"] if o["simbol"] in ("R3003A", "R3107A", "R3606A")]}
        p3 = portofoliu.calculeaza(trei, D("0.3"), acum)
        self.assertEqual(p3.blocat - p3.nedecontat, D("2685.26"))
        self.assertLessEqual(abs(p3.blocat - D("4702.18")), D("0.02"))   # nedecontatele cu comisionul nerotunjit
        with self.assertRaises(ValueError):
            portofoliu.din_lista("nimic de citit", d, acum)

    def test_fara_ziua_cumpararii(self):
        p = portofoliu.calculeaza(portofoliu.lipeste(LIPIT, {}, ACUM), D(3), ACUM)
        self.assertIn("lipsesc ziua cumpărării", p.pozitii[0].lipsa)
        self.assertIsNone(p.pozitii[0].potrivit)


if __name__ == "__main__":
    unittest.main()


class DinConfirmari(unittest.TestCase):
    """Ziua și prețul net din confirmările din e-mail (cererea autorului, 4.11.2026), pe confirmări sintetice."""

    @staticmethod
    def conf(numar, simbol, q, net, zi=date(2026, 11, 4), sens="cumparare", ora=(13, 8, 50)):
        from datetime import time
        from mymoneylab.confirmari import Confirmare
        return numar, Confirmare(numar, zi, time(*ora), sens, simbol, q, D("106.59"), None,
                                 None if net is None else D(net), "seara")

    def poz(self, q=10, simbol="R3112A", cumparari=None):
        return {"holdings": [{"symbol": simbol, "quantity": q, "avgPrice": 106.6966, "type": "ASSET"},
                             {"symbol": "RON", "quantity": 100, "avgPrice": 0, "type": "CASH"}],
                "cumparari": cumparari or {}}

    def test_o_cumparare_cat_pozitia(self):
        d = portofoliu.din_confirmari(self.poz(), dict([self.conf("1", "R3112A", 10, "99.9350")]))
        self.assertEqual(d["cumparari"]["R3112A"], {"zi": "2026-11-04", "pret": "99.9350", "sursa": "e-mail: #1"})
        self.assertNotIn("nefolosite", d)

    def test_doua_in_aceeasi_zi_dau_media_ponderata(self):
        d = portofoliu.din_confirmari(self.poz(), dict([self.conf("1", "R3112A", 4, "99.90", ora=(11, 0, 0)),
                                                        self.conf("2", "R3112A", 6, "100.00")]))
        # (4 × 99,90 + 6 × 100,00) / 10 = 99,96
        self.assertEqual(d["cumparari"]["R3112A"]["pret"], "99.9600")
        self.assertEqual(d["cumparari"]["R3112A"]["sursa"], "e-mail: #1, #2")

    def test_ce_a_dat_autorul_ramane(self):
        dat = {"R3112A": {"zi": "2026-11-03", "pret": "99.50"}}
        d = portofoliu.din_confirmari(self.poz(cumparari=dat), dict([self.conf("1", "R3112A", 10, "99.9350")]))
        self.assertEqual(d["cumparari"], dat)

    def test_nu_se_ghiceste(self):
        cazuri = {
            "cantitate": (dict([self.conf("1", "R3112A", 7, "99.9350")]), "dau 7 titluri, nu 10"),
            "fara net": (dict([self.conf("1", "R3112A", 10, None)]), "n-are încă netul"),
            "vanzare": (dict([self.conf("1", "R3112A", 10, "99.9"), self.conf("2", "R3112A", 2, "100.1", sens="vanzare")]),
                        "și vânzări"),
        }
        for nume, (cc, motiv) in cazuri.items():
            with self.subTest(nume):
                d = portofoliu.din_confirmari(self.poz(), cc)
                self.assertNotIn("R3112A", d["cumparari"])
                self.assertIn(motiv, d["nefolosite"]["R3112A"])

    def test_zile_diferite_dau_transe(self):
        d = portofoliu.din_confirmari(self.poz(), dict([self.conf("1", "R3112A", 4, "99.9", zi=date(2026, 11, 3)),
                                                        self.conf("2", "R3112A", 6, "99.8")]))
        c = d["cumparari"]["R3112A"]
        self.assertEqual((c["zi"], c["pret"]), ("2026-11-03", "99.8400"))        # media: (4 × 99,9 + 6 × 99,8) / 10
        self.assertEqual([(l["zi"], l["pret"], l["cantitate"]) for l in c["loturi"]],
                         [("2026-11-03", "99.9", 4), ("2026-11-04", "99.8", 6)])
        self.assertNotIn("nefolosite", d)
        d = portofoliu.din_confirmari(self.poz(), dict([self.conf("1", "R3112A", 4, "99.9", zi=date(2026, 11, 3)),
                                                        self.conf("2", "R3112A", 6, "99.8", ora=(10, 0, 0))]))
        self.assertEqual(d["cumparari"]["R3112A"]["zi"], "2026-11-03")       # după zi, apoi după oră

    def test_motivul_ajunge_in_pozitie(self):
        d = portofoliu.din_confirmari(self.poz(), dict([self.conf("1", "R3112A", 7, "99.9350")]))
        p = portofoliu.calculeaza(d, D("0.3"), ACUM)
        self.assertIsNone(p.pozitii[0].calcul)
        self.assertIn("dau 7 titluri", p.pozitii[0].lipsa)

    def test_completata_se_calculeaza(self):
        d = portofoliu.din_confirmari(self.poz(), dict([self.conf("1", "R3112A", 10, "99.9350")]))
        p = portofoliu.calculeaza(d, D("0.3"), datetime(2026, 11, 4, 19, 0))
        x = p.pozitii[0]
        self.assertEqual((x.zi, x.pret, x.lipsa), (date(2026, 11, 4), D("99.9350"), ""))
        self.assertIsNotNone(x.calcul)


class ClientFals:
    """Răspunsurile API-ului pe rânduri, ca după `broker.randuri`; date sintetice, în forma reală (4.11.2026)."""

    def __init__(self, portofoliu_, ordine, activitate):
        self.p, self.o, self.a, self.cerute = portofoliu_, ordine, activitate, []

    def login(self, *_):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def portfolio(self):
        self.cerute.append("Portfolio")
        return self.p

    def orders(self, simbol, dstart=None):
        self.cerute.append(("Orders", simbol, dstart))
        return self.o

    def activity(self, dstart, dend, simbol=None):
        self.cerute.append(("Activity", dstart, dend))
        return self.a

    tranzactii = ()
    simboluri = {}

    def symbol(self, simbol):
        self.cerute.append(("Symbol", simbol))
        return self.simboluri.get(simbol, {})

    def trades(self, simbol, dstart, dend):
        self.cerute.append(("Trades", simbol, dstart, dend))
        return [t for t in self.tranzactii if t["Symbol"] == simbol]


class DinApi(unittest.TestCase):
    """`din_api` și instantaneul: pozițiile, cash-ul, ordinele deschise și ziua cu netul din execuții."""
    ACUM = datetime(2026, 11, 4, 18, 0)

    def client(self, cumparari=((10, "2026-11-04T11:00:00.000Z"),)):
        p = [{"Account": "X", "Symbol": "R3112A", "Quantity": 10, "AvgPrice": 106.69660186767578, "MarketPrice": 106.59,
              "PType": "A", "Ccy": "RON"},
             {"Account": "X", "Symbol": "RON", "Quantity": 100.5, "AvgPrice": 0, "MarketPrice": 1, "PType": "B",
              "Ccy": "RON"}]
        o = [{"OrderId": 1, "Symbol": "R3202A", "Status": "R", "OpType": "Buy", "ActiveQty": 10, "Quantity": 10,
              "Price": 97.8499984741211, "NetPrice": 97.8500061035156, "Date": "2026-11-04T10:54:00Z"},
             {"OrderId": 2, "Symbol": "R3112A", "Status": "E", "OpType": "Buy", "ActiveQty": 0, "Quantity": 10,
              "Price": 99.935, "NetPrice": 99.935, "Date": "2026-11-04T11:00:00Z"},
             {"OrderId": 3, "Symbol": "R3010A", "Status": "T", "OpType": "Buy", "ActiveQty": 0, "Quantity": 10,
              "Price": 98.0, "NetPrice": 98.0, "Date": "2026-11-02T17:12:00Z"}]
        a = [{"Date": "2026-11-02T09:00:00Z", "OpType": "In", "Symbol": "RON", "Quantity": 1, "Price": 1, "TranzNo": 1,
              "Ammount": 1200.0, "Ccy": "RON"}]
        a += [{"Date": z, "OpType": "Buy", "Symbol": "R3112A", "Quantity": q, "Price": 106.59, "TranzNo": 10 + i}
              for i, (q, z) in enumerate(cumparari)]
        return ClientFals(p, o, a)

    def test_pozitii_cash_ordine_si_netul(self):
        c = self.client()
        d = portofoliu.din_api(c, self.ACUM)
        self.assertEqual(d["holdings"][0], {"symbol": "R3112A", "quantity": 10, "avgPrice": 106.6966,
                                            "marketPrice": 106.59, "type": "ASSET"})
        self.assertEqual(d["holdings"][1]["type"], "CASH")
        self.assertEqual(d["ordine"], [{"simbol": "R3202A", "cantitate": 10, "pret": "97.8500", "pana_la": None,
                                        "tip": "cumparare"}])
        # netul = brutul execuției − dobânda la decontarea ei (T+2: 6.11.2026)
        e = emisiuni.incarca()["R3112A"].emisiune
        net = (D("106.59") - dobanda.dobanda_acumulata(e, date(2026, 11, 6))).quantize(D("0.0001"))
        self.assertEqual(d["cumparari"]["R3112A"]["zi"], "2026-11-04")
        self.assertEqual(D(d["cumparari"]["R3112A"]["pret"]), net)
        self.assertTrue(d["cumparari"]["R3112A"]["sursa"].startswith("API, tranzacția"))
        self.assertEqual(c.cerute[1], ("Orders", None, None))
        p = portofoliu.calculeaza(d, D("0.3"), self.ACUM)
        self.assertEqual(p.cash, D("100.5"))
        self.assertTrue(p.pozitii[0].potrivit)       # costul din calculator = cantitatea × AvgPrice, la ban

    def test_netul_exact_din_tranzactia_bvb(self):
        """Brutul din `Activity` e rotunjit la ban: netul exact e prețul tranzacției din `Trades` care dă brutul,
        cea mai apropiată de ora execuției; o tranzacție la alt preț sau la altă oră nu se ia."""
        e = emisiuni.incarca()["R3112A"].emisiune
        dob = dobanda.dobanda_acumulata(e, date(2026, 11, 6))
        net = (D("106.59") - dob).quantize(D("0.0001"))
        exact = net + D("0.0021")                          # brutul lui tot 106,59, la ban
        c = self.client()
        c.tranzactii = [{"Symbol": "R3112A", "Date": "2026-11-04T08:00:00Z", "Price": float(exact)},
                        {"Symbol": "R3112A", "Date": "2026-11-04T11:00:01Z", "Price": float(exact - D("0.0001"))},
                        {"Symbol": "R3112A", "Date": "2026-11-04T11:00:00Z", "Price": float(net + D("0.5"))}]
        d = portofoliu.din_api(c, self.ACUM)
        self.assertEqual(D(d["cumparari"]["R3112A"]["pret"]), exact - D("0.0001"))
        self.assertIn(("Trades", "R3112A", date(2026, 11, 4), date(2026, 11, 4)), c.cerute)
        self.assertEqual(d["operatii"][0]["net_din"], portofoliu.NET_EXACT)
        # la citirea următoare, netul exact al aceleiași execuții vine din citirea de dinainte, fără `Trades`
        # (autorul, 18.11.2026: „Actualizează API” aștepta 19 s limita de cereri)
        maine, executia = datetime(2026, 11, 5, 18, 0), ("Trades", "R3112A", date(2026, 11, 4), date(2026, 11, 4))
        c2 = self.client()
        c2.tranzactii = c.tranzactii
        d2 = portofoliu.din_api(c2, maine, cunoscute={o["numar"]: o for o in d["operatii"]})
        self.assertEqual(d2["cumparari"]["R3112A"]["pret"], d["cumparari"]["R3112A"]["pret"])
        self.assertNotIn(executia, c2.cerute)
        self.assertEqual(d2["operatii"][0]["net_din"], portofoliu.NET_EXACT)
        # un net aproximat (fără tranzacția potrivită), sau alt preț, se cere din nou
        for schimbat in ({"net_din": "aproximat"}, {"pret": "106.6"}):
            c3 = self.client()
            portofoliu.din_api(c3, maine, cunoscute={o["numar"]: {**o, **schimbat} for o in d["operatii"]})
            self.assertIn(executia, c3.cerute)

    def cu_titlu(self, simbol, info):
        c = self.client()
        c.p.insert(1, {"Account": "X", "Symbol": simbol, "Quantity": 30, "AvgPrice": 58.9000015258789,
                       "MarketPrice": 58.85, "PType": "A", "Ccy": "RON"})
        c.a.append({"Date": "2026-11-05T12:00:00Z", "OpType": "Buy", "Symbol": simbol, "Quantity": 30,
                    "Price": 58.9, "TranzNo": 99})
        c.simboluri = {simbol: info}
        return c

    def test_etf_netul_e_pretul_executiei(self):
        # `Symbol` fără scadență și fără cupon (TVBETETF, 5.11.2026): fără dobândă, netul = `Activity.Price`
        c = self.cu_titlu("ETFX", {"Symbol": "ETFX", "Market": "(BVB) REGS", "FinalDate": None, "CouponY": None})
        d = portofoliu.din_api(c, datetime(2026, 11, 5, 19, 0))
        self.assertEqual(d["cumparari"]["ETFX"], {"zi": "2026-11-05", "pret": "58.9000", "sursa": "API, tranzacția: #99"})
        self.assertEqual(d["fara_dobanda"], ["ETFX"])
        self.assertEqual(c.cerute.count(("Symbol", "ETFX")), 1)
        x = [p for p in portofoliu.calculeaza(d, D("0.3"), datetime(2026, 11, 5, 19, 0)).pozitii if p.simbol == "ETFX"][0]
        self.assertIn("acțiune sau ETF, cumpărat pe 05.11.2026 la 58,9000", x.lipsa)
        self.assertNotIn("descărcarea de seară", x.lipsa)

    def test_numele_firmei_la_actiuni_si_etf(self):
        # cererea autorului (9.11.2026): lângă simbol, numele firmei (M → Medlife), din `Symbol.Name`; o singură
        # cerere `Symbol` pe titlu; la Fidelis, numele nu se ia (e al emitentului), dar `Symbol` se cere o dată,
        # pentru bid (cererea din 15.11.2026)
        c = self.cu_titlu("ETFX", {"Symbol": "ETFX", "Market": "(BVB) REGS", "FinalDate": None, "CouponY": None,
                                   "Name": "Fond <ETF> X"})
        d = portofoliu.din_api(c, datetime(2026, 11, 5, 19, 0))
        self.assertEqual(d["nume"], {"ETFX": "Fond <ETF> X"})
        self.assertEqual(c.cerute.count(("Symbol", "ETFX")), 1)
        self.assertEqual(c.cerute.count(("Symbol", "R3112A")), 1)
        p = portofoliu.calculeaza(d, D("0.3"), datetime(2026, 11, 5, 19, 0))
        self.assertEqual({x.simbol: x.nume for x in p.pozitii}, {"R3112A": "", "ETFX": "Fond <ETF> X"})
        from mymoneylab import pagina
        h = pagina.html_portofoliu(p, D("0.3"))
        self.assertNotIn(">ETFX<", h)             # „Pozițiile Fidelis”: numai titlurile de stat (15.11.2026)
        from mymoneylab import prima_pagina
        r = prima_pagina.Rand("ETFX", "Fond <ETF> X", prima_pagina.ETF, 30, D("1767"), None, None, "", None, None,
                              D(5), None)
        h = pagina.tabel_pp([r])
        self.assertIn('title="Fond &lt;ETF&gt; X">ETFX</a>', h)            # pe prima pagină, numele la mouse
        self.assertNotIn("Fond &lt;ETF&gt; X</", h)

    def test_fara_nume_din_api_fara_camp(self):
        c = self.cu_titlu("ETFX", {"Symbol": "ETFX", "Market": "(BVB) REGS", "FinalDate": None, "CouponY": None})
        self.assertNotIn("nume", portofoliu.din_api(c, datetime(2026, 11, 5, 19, 0)))

    def test_obligatiune_din_afara_listei_nu_se_ghiceste(self):
        c = self.cu_titlu("OBLX", {"Symbol": "OBLX", "Market": "(BVB) REGT", "FinalDate": "2030-01-01",
                                   "CouponY": 6.5})
        d = portofoliu.din_api(c, datetime(2026, 11, 5, 19, 0))
        self.assertNotIn("OBLX", d["cumparari"])
        self.assertIn("obligațiune din afara listei Fidelis", d["nefolosite"]["OBLX"])
        self.assertNotIn("fara_dobanda", d)

    def test_zile_diferite_dau_transe(self):
        d = portofoliu.din_api(self.client(((4, "2026-11-03T11:00:00Z"), (6, "2026-11-04T11:00:00Z"))), self.ACUM)
        c = d["cumparari"]["R3112A"]
        self.assertEqual([(l["zi"], l["cantitate"]) for l in c["loturi"]], [("2026-11-03", 4), ("2026-11-04", 6)])
        self.assertNotIn("R3112A", d.get("nefolosite", {}))
        x = portofoliu.calculeaza(d, D("0.3"), self.ACUM).pozitii[0]
        self.assertEqual(x.loturi, tuple((date.fromisoformat(l["zi"]), D(l["pret"]), l["cantitate"]) for l in c["loturi"]))
        self.assertEqual(x.calcul.variante[0].cumparare.total,
                         sum(t.variante[0].cumparare.total for t in x.calcul.loturi))

    def test_pretul_de_azi_din_symbol_fara_trades(self):
        """Ultimul preț de azi vine din `Symbol` (`Price`, cu `DayVolume` > 0), cerut o dată pe simbol, împreună cu
        bid-ul, fără `Trades` (autorul, 18.11.2026: „Actualizează API” în ~1–2 s, fără ora tranzacției). `Symbol`
        n-are dată: înainte de deschidere sau într-o zi fără bursă nu se ia (volumul poate fi al zilei trecute)."""
        def client():
            c = self.client()
            c.simboluri = {"R3112A": {"Price": 99.5, "DayVolume": 0, "Bid": 99.4, "BidQ": 5},
                           "R3202A": {"Price": 98.38990020751953, "DayVolume": 165}}
            return c
        miercuri = datetime(2026, 11, 4, 13, 10)
        c = client()
        d = portofoliu.din_api(c, miercuri)
        self.assertEqual(d["preturi"], {"R3202A": {"pret": "98.3899", "zi": "2026-11-04"}})     # R3112A: volum 0
        self.assertEqual([x for x in c.cerute if x[0] == "Trades" and x[1] == "R3202A"], [])
        self.assertEqual(c.cerute.count(("Symbol", "R3112A")), 1)                                # o dată, cu bid-ul
        self.assertEqual(c.cerute.count(("Symbol", "R3202A")), 1)
        for acum in (datetime(2026, 11, 4, 9, 59), datetime(2026, 11, 7, 13, 10)):              # 9:59; sâmbătă
            self.assertEqual(portofoliu.din_api(client(), acum)["preturi"], {})
        # în portofoliu: (ziua, prețul, None); o citire de dinainte, cu ora tranzacției, se citește mai departe
        for azi_, ora in (({"pret": "99.6", "zi": "2026-11-04"}, None),
                          ({"pret": "99.6", "ora": "2026-11-04T12:31:42"}, time(12, 31, 42))):
            x = portofoliu.calculeaza({**d, "preturi": {"R3112A": azi_}}, D("0.3"), miercuri).pozitii[0]
            self.assertEqual(x.ultimul, (date(2026, 11, 4), D("99.6"), ora))
        from mymoneylab import pagina                     # pe pagină: „azi”, cu ora numai unde o avem
        self.assertEqual(pagina._cand((date.today(), D("1"), None)), "azi")
        self.assertEqual(pagina._cand((date.today(), D("1"), time(12, 31))), "azi, 12:31")
        rap = "\n".join(portofoliu.text(portofoliu.calculeaza({**d, "preturi": {"R3112A": azi_}}, D("0.3"), miercuri)))
        self.assertIn("Ultimul preț: 99,6000", rap)       # `text` desfăcea două valori: cu ora, se oprea

    def test_instantaneul_si_ce_a_dat_autorul(self):
        dosar = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(dosar))
        cale = dosar / "portofoliu.json"
        portofoliu.salveaza({"cumparari": {"R3112A": {"zi": "2026-11-03", "pret": "99"},
                                           "R2709A": {"zi": "2026-11-03", "pret": "99.955"}}}, cale)
        self.assertTrue(portofoliu.de_reimprospatat(cale, self.ACUM))
        portofoliu.reimprospateaza(cale, self.ACUM, client=self.client, parola=lambda: ("u", "p"))
        self.assertFalse(portofoliu.de_reimprospatat(cale, self.ACUM + timedelta(minutes=14)))
        self.assertTrue(portofoliu.de_reimprospatat(cale, self.ACUM + timedelta(minutes=15)))
        f = portofoliu.instantaneu(cale)                  # unul de dinaintea depunerilor (7.11.2026): citit din nou
        vechi = {k: v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if k != "depuneri"}
        f.write_text(json.dumps(vechi), encoding="utf-8")
        self.assertTrue(portofoliu.de_reimprospatat(cale, self.ACUM + timedelta(minutes=1)))
        fara_lista = {k: v for k, v in vechi.items() if k != "lista_depuneri"}        # de dinainte de 9.11.2026
        f.write_text(json.dumps({**fara_lista, "depuneri": "1200"}), encoding="utf-8")
        self.assertTrue(portofoliu.de_reimprospatat(cale, self.ACUM + timedelta(minutes=1)))
        f.write_text(json.dumps({**vechi, "depuneri": "1200"}), encoding="utf-8")
        self.assertFalse(portofoliu.de_reimprospatat(cale, self.ACUM + timedelta(minutes=1)))
        d = portofoliu.incarca_complet(cale)
        self.assertEqual(d["cumparari"]["R3112A"]["zi"], "2026-11-04")       # API-ul are întâietate
        self.assertEqual(d["cumparari"]["R2709A"]["pret"], "99.955")         # ce nu lămurește API-ul, de la autor
        self.assertEqual([x.name for x in dosar.iterdir() if x.suffix == ".tmp"], [])   # B67: temporarul, înlocuit

    def test_o_singura_citire_odata(self):
        """B67: firul paginii, „/istoric” și „Actualizează API” cheamă `la_zi` deodată; conectările merg pe rând,
        iar a doua, nefortată, vede instantaneul proaspăt și nu se mai conectează."""
        import threading
        from unittest import mock
        stare = {"acum": 0, "maxim": 0, "citiri": 0, "proaspat": False}

        def citeste(acum=None):
            stare["acum"] += 1
            stare["maxim"] = max(stare["maxim"], stare["acum"])
            __import__("time").sleep(0.2)
            stare["citiri"] += 1
            stare["proaspat"] = True
            stare["acum"] -= 1

        with mock.patch.object(portofoliu, "FISIER_AUTOR", portofoliu.FISIER), \
                mock.patch.object(portofoliu, "reimprospateaza", citeste), \
                mock.patch.object(portofoliu, "de_reimprospatat", lambda acum=None: not stare["proaspat"]):
            fire = [threading.Thread(target=portofoliu.la_zi) for _ in range(3)]
            for f in fire:
                f.start()
            for f in fire:
                f.join()
            self.assertEqual((stare["maxim"], stare["citiri"]), (1, 1))
            portofoliu.la_zi(fortat=True)                    # „Actualizează API” citește oricum
            self.assertEqual(stare["citiri"], 2)


class ValoareaTotala(unittest.TestCase):
    """5.11.2026: pagina dădea 20.391,03, platforma „Evaluare totala” 24.974,99 — nedecontatele scăzute a doua oară
    din cash (care le are deja scăzute) și o cumpărare de azi, fără net, lăsată afară."""

    def test_cash_plus_pozitiile_fara_nedecontate_scazute_a_doua_oara(self):
        from mymoneylab import pagina
        d = portofoliu.cumparare({"cumparari": {}}, "R3202A", "2026-11-02", "98.00")
        d = portofoliu.lipeste(LIPIT, d, ACUM)
        p = portofoliu.calculeaza(d, D("0.3"), datetime(2026, 11, 3, 12, 0))      # cumpărarea, nedecontată încă
        self.assertGreater(p.nedecontat, 0)
        x = p.pozitii[0]
        valoare, lipsa, la_platforma = pagina.valoare_totala(p)
        self.assertEqual((lipsa, la_platforma), (0, 0))
        self.assertEqual(valoare, p.cash + 2 * (x.ultimul[1] + x.calcul.dobanda_vanzare))

    def test_pozitia_fara_calcul_la_pretul_platformei(self):
        from mymoneylab import pagina
        p = portofoliu.calculeaza(portofoliu.lipeste(LIPIT, {"cumparari": {}}, ACUM), D("0.3"), ACUM)
        self.assertIsNone(p.pozitii[0].calcul)                                   # fără ziua și netul cumpărării
        self.assertEqual(pagina.valoare_totala(p), (p.cash + 2 * D("102.9646"), 0, 1))
        self.assertIn("1 la prețul brokerului", dict((e, c) for e, _, _, c in pagina.pe_scurt(p))["valoare totală"])

    def test_disponibilul_fara_nedecontate_scazute_a_doua_oara(self):
        """5.11.2026: „Disponibil” din fereastra ordinului = cash − ordinele active, la 2 bani; nedecontatele sunt
        deja scăzute din cash, deși intră în „Sume blocate”."""
        d = portofoliu.cumparare({"cumparari": {}}, "R3202A", "2026-11-02", "98.00")
        d = portofoliu.ordin(portofoliu.lipeste(LIPIT, d, ACUM), "R3202A", 2, "98.00", "2026-11-04")
        p = portofoliu.calculeaza(d, D("0.3"), datetime(2026, 11, 3, 12, 0))
        self.assertGreater(p.nedecontat, 0)
        self.assertEqual(p.blocat, p.ordine[0].total + p.nedecontat)
        self.assertEqual(p.disponibil, p.cash - p.ordine[0].total)


class CastigTotal(unittest.TestCase):
    """Câștigul pe tot portofoliul (cererea autorului, 7.11.2026): cash + încasarea netă a vânzării la ultimul preț −
    depunerile din API; pe date sintetice."""

    def portofoliu_(self, depuneri="1000", necunoscute=(), cu_cumparare=True):
        d = portofoliu.cumparare({"cumparari": {}}, "R3202A", "2026-11-02", "98.00") if cu_cumparare else {"cumparari": {}}
        d = portofoliu.lipeste(LIPIT, d, ACUM)
        if depuneri is not None:
            d = {**d, "depuneri": depuneri, "operatii_necunoscute": list(necunoscute)}
        return portofoliu.calculeaza(d, D("0.3"), ACUM)

    def test_cash_plus_incasarea_neta_minus_depunerile(self):
        p = self.portofoliu_()
        c = portofoliu.castig_total(p)
        v = p.pozitii[0].calcul.variante[0].rezultat.vanzare
        self.assertEqual(c.motiv, "")
        self.assertEqual(c.suma, p.cash + v.total - D("1000"))
        self.assertEqual(c.procent, c.suma / D("1000") * 100)
        self.assertLess(v.total, 2 * (p.pozitii[0].ultimul[1] + p.pozitii[0].calcul.dobanda_vanzare), "cu comisionul")
        self.assertEqual(c.la_platforma, 0)

    def test_fara_calcul_la_pretul_platformei(self):
        c = portofoliu.castig_total(self.portofoliu_(cu_cumparare=False))
        self.assertEqual((c.la_platforma, c.valoare), (1, D("2776.59882") + 2 * D("102.9646")))

    def test_fara_depuneri_sau_cu_operatii_necunoscute_nu_se_ghiceste(self):
        self.assertIn("lipsesc depunerile", portofoliu.castig_total(self.portofoliu_(None)).motiv)
        c = portofoliu.castig_total(self.portofoliu_(necunoscute=("Dividend",)))
        self.assertIsNone(c.suma)
        self.assertIn("Dividend", c.motiv)

    def test_depunerile_si_operatiile_din_api(self):
        c = DinApi().client()
        c.a.append({"Date": "2026-11-03T09:00:00Z", "OpType": "In", "Symbol": "RON", "Ammount": 300.25, "Ccy": "RON",
                    "TranzNo": 2})
        d = portofoliu.din_api(c, DinApi.ACUM)
        self.assertEqual((D(d["depuneri"]), d["operatii_necunoscute"]), (D("1500.25"), []))
        c.a.append({"Date": "2026-11-04T09:00:00Z", "OpType": "Out", "Symbol": "RON", "Ammount": 100, "TranzNo": 3})
        c.a.append({"Date": "2026-11-04T09:00:00Z", "OpType": "In", "Symbol": "EUR", "Ammount": 5, "Ccy": "EUR",
                    "TranzNo": 4})
        d = portofoliu.din_api(c, DinApi.ACUM)
        # „Out” cu suma pozitivă nu e forma văzută pe cont (negativă, 10.12.2026): rămâne necunoscută
        self.assertEqual((D(d["depuneri"]), d["operatii_necunoscute"]), (D("1500.25"), ["In (EUR)", "Out"]))
        self.assertIn("Out", portofoliu.castig_total(portofoliu.calculeaza(d, D("0.3"), DinApi.ACUM)).motiv)
        # listele din spatele casetelor (cererea autorului, 9.11.2026): fiecare depunere în lei, cu data; restul, cu
        # tipul lui, fără să se ghicească o retragere
        self.assertEqual(d["lista_depuneri"], [{"zi": "2026-11-02", "suma": "1200.0000"},
                                               {"zi": "2026-11-03", "suma": "300.2500"}])
        self.assertEqual(d["alte_operatii"], [{"zi": "2026-11-04", "tip": "Out", "moneda": "", "suma": "100.0000"},
                                              {"zi": "2026-11-04", "tip": "In", "moneda": "EUR", "suma": "5.0000"}])
        p = portofoliu.calculeaza(d, D("0.3"), DinApi.ACUM)
        self.assertEqual(p.lista_depuneri, ((date(2026, 11, 2), D("1200")), (date(2026, 11, 3), D("300.25"))))
        self.assertEqual(p.alte_operatii[1], (date(2026, 11, 4), "In", D("5"), "EUR"))

    def test_retragerea_din_api_scade_din_depuneri(self):
        """Contul real, 10.12.2026: două „Out” în lei, −1.100 și −1.050, în ziua decontării, cu cash-ul scăzut cu ele."""
        c = DinApi().client()
        c.a += [{"Date": "2026-11-04T09:00:00Z", "OpType": "Out", "Symbol": "RON", "Ammount": -100, "Ccy": "RON",
                 "TranzNo": 3},
                {"Date": "2026-11-05T09:00:00Z", "OpType": "Out", "Symbol": "EUR", "Ammount": -5, "Ccy": "EUR",
                 "TranzNo": 4}]
        d = portofoliu.din_api(c, DinApi.ACUM)
        self.assertEqual(d["operatii_necunoscute"], ["Out (EUR)"])
        d["alte_operatii"] = d["alte_operatii"][:1]       # fără retragerea în euro
        p = portofoliu.calculeaza(d, D("0.3"), DinApi.ACUM)
        self.assertEqual((p.necunoscute, p.lista_retrageri), ((), ((date(2026, 11, 4), D("100")),)))
        self.assertEqual((p.retrageri, p.depus_net), (D("100"), D("1100")))
        c = portofoliu.castig_total(p)
        self.assertEqual((c.motiv, c.depus, c.retras), ("", D("1100"), D("100")))
        self.assertEqual(c.suma, c.valoare - D("1100"))

    def test_instantaneul_vechi_cu_out_printre_necunoscute(self):
        """Instantaneul citit pe 10.12.2026, înainte de schimbare: „Out” printre necunoscute; se recitește ca retragere."""
        d = {**portofoliu.lipeste(LIPIT, {"cumparari": {}}, ACUM), "depuneri": "1000", "operatii_necunoscute": ["Out"],
             "lista_depuneri": [{"zi": "2026-11-02", "suma": "1000"}],
             "alte_operatii": [{"zi": "2026-12-10", "tip": "Out", "moneda": "RON", "suma": "-1050.0000"},
                               {"zi": "2026-12-10", "tip": "Out", "moneda": "RON", "suma": "-1100.0000"}]}
        p = portofoliu.calculeaza(d, D("0.3"), ACUM)
        self.assertEqual((p.necunoscute, p.retrageri, p.depus_net), ((), D("2150"), D("-1150")))
        self.assertEqual(portofoliu.castig_total(p).motiv, "")
        from mymoneylab import prima_pagina as pp
        z = pp.Rezumat(p.cash, D(0), D(0), D("5000"), p.depuneri, "", p.cash, D(0), p.retrageri)
        self.assertEqual((z.depus_net, z.pl), (D("-1150"), D("6150")))
        sus = pp.pas_cu_pas_sus("pp_pl_total", p, [], z)
        for x in ("10.12.2026: 1.100,00 lei", "RETRAGERI = 2.150,00 lei",
                  "BANII PUȘI = 1.000,00 (depunerile) − 2.150,00 (retragerile) = −1.150,00 lei",
                  "P/L CONT = 5.000,00 (valoarea netă) − −1.150,00 (banii puși) = +6.150,00 lei"):
            self.assertIn(x, sus)

    def test_rezultatul_net_pe_scurt(self):
        # banda de pornire (`html_castig`) a ieșit cu `banda_castig` (B68, auditul v2); rămâne rândul „pe scurt”
        from mymoneylab import pagina
        p = self.portofoliu_()
        c = portofoliu.castig_total(p)
        self.assertEqual(dict((e, v) for e, v, _, _ in pagina.pe_scurt(p))["rezultat net"],
                         pagina.raport._n(c.suma, 2, True))

    def test_listele_depunerilor_si_retragerilor(self):
        from mymoneylab import pagina
        p = self.portofoliu_()      # instantaneu vechi: totalul fără listă
        self.assertEqual(pagina.depuneri_pe_scurt(p), ("1.000,00", "lei", "lista, la următoarea citire din API"))
        self.assertEqual(pagina.retrageri_pe_scurt(p)[0], "—")
        d = {**portofoliu.lipeste(LIPIT, {"cumparari": {}}, ACUM), "depuneri": "1000", "operatii_necunoscute": [],
             "lista_depuneri": [{"zi": "2026-10-20", "suma": "400"}, {"zi": "2026-11-02", "suma": "600"}],
             "alte_operatii": []}
        p = portofoliu.calculeaza(d, D("0.3"), ACUM)
        self.assertEqual(pagina.depuneri_pe_scurt(p), ("1.000,00", "lei", "2 depuneri, din 20.10.2026"))
        self.assertEqual(pagina.retrageri_pe_scurt(p), ("0,00", "lei", "nicio retragere în API"))
        h = pagina.liste_portofoliu(p)
        for x in ("20.10.2026</td><td>400,00 lei", "02.11.2026</td><td>600,00 lei", "total</td><td>1.000,00 lei",
                  "nicio retragere în API"):
            self.assertIn(x, h)
        p = portofoliu.calculeaza({**d, "alte_operatii": [{"zi": "2026-11-04", "tip": "Dividend", "moneda": "RON",
                                                           "suma": "100"}]}, D("0.3"), ACUM)
        self.assertEqual(pagina.retrageri_pe_scurt(p), ("0,00", "lei", "1 operație necunoscută în API: vezi lista"))
        self.assertIn("04.11.2026</td><td>Dividend</td><td>100,00 RON", pagina.liste_portofoliu(p))
        p = portofoliu.calculeaza({**d, "alte_operatii": [
            {"zi": "2026-12-10", "tip": "Out", "moneda": "RON", "suma": "-1050"},
            {"zi": "2026-12-10", "tip": "Out", "moneda": "RON", "suma": "-1100"}]}, D("0.3"), ACUM)
        self.assertEqual(pagina.retrageri_pe_scurt(p), ("2.150,00", "lei", "2 retrageri, din 10.12.2026"))
        h = pagina.liste_portofoliu(p)
        for x in ("10.12.2026</td><td>retragere</td><td>1.100,00 lei", "total retrageri</td><td></td><td>2.150,00 lei"):
            self.assertIn(x, h)
        self.assertIn("din banii puși de −1.150,00 lei", pagina.castig_pe_scurt(portofoliu.castig_total(p))[2])

    def test_eticheta_paranteza_cu_litere_mici(self):
        from mymoneylab import pagina
        self.assertEqual(pagina.eticheta("blocat (ordine & T+2)"),
                         'blocat <span class="mic">(ordine &amp; T+2)</span>')
        self.assertEqual(pagina.eticheta("investit"), "investit")


class CupoaneDeIncasat(unittest.TestCase):
    """R3112A, 8.12.2026 (autorul: „am pierdut 71 de lei acolo, trebuia să am și ceva cupon”): cumpărat 4.11, vândut
    8.12, în ziua de referință, cu decontarea 10.12; cuponul de 7,50 lei pe titlu, plătit pe 17.12, e al vânzătorului."""
    LISTA, CAL = emisiuni.incarca(), zile_bursa.incarca()

    def op(self, sens, ora, q=10):
        return {"simbol": "R3112A", "sens": sens, "ora": ora, "cantitate": q}

    def de_incasat(self, ops, azi=date(2026, 12, 8)):
        return portofoliu.cupoane_de_incasat(ops, self.LISTA, self.CAL, azi)

    def test_vandut_dupa_referinta_cuponul_ramane_al_tau(self):
        (c,) = self.de_incasat([self.op(portofoliu.CUMPARARE, "2026-11-04T13:08:50"),
                                self.op(portofoliu.VANZARE, "2026-12-08T15:51:54")])
        self.assertEqual((c.simbol, c.cantitate, c.referinta, c.plata, c.suma),
                         ("R3112A", 10, date(2026, 12, 8), date(2026, 12, 17), D("75")))
        # cifrele brokerului: −71,36 lei pe tranzacție, +3,64 cu cuponul (calculatorul aplicației, la ban)
        self.assertEqual(D("995.6034") - D("1066.9659") + c.suma, D("3.6375"))

    def test_platit_vandut_inainte_sau_cumparat_dupa_referinta_nu_intra(self):
        ops = [self.op(portofoliu.CUMPARARE, "2026-11-04T13:08:50"), self.op(portofoliu.VANZARE, "2026-12-08T15:51:54")]
        self.assertEqual(self.de_incasat(ops, azi=date(2026, 12, 17)), ())                    # plătit: e în cash
        self.assertEqual(self.de_incasat([ops[0], self.op(portofoliu.VANZARE, "2026-12-04T10:00:00")]), ())
        self.assertEqual(self.de_incasat([self.op(portofoliu.CUMPARARE, "2026-12-08T10:00:00"),   # decontat 10.12
                                          self.op(portofoliu.VANZARE, "2026-12-09T10:00:00")]), ())
        (c,) = self.de_incasat([self.op(portofoliu.CUMPARARE, "2026-11-04T13:08:50", 10),
                                self.op(portofoliu.VANZARE, "2026-12-08T15:51:54", 4)])        # 6 rămase: în poziție
        self.assertEqual((c.cantitate, c.suma), (4, D("30")))

    def test_intra_in_castigul_total(self):
        p = CastigTotal().portofoliu_()
        cup = portofoliu.CuponDeIncasat("R3112A", 10, date(2026, 12, 8), date(2026, 12, 17), D("75"))
        import dataclasses
        q = dataclasses.replace(p, cupoane_de_incasat=(cup,))
        self.assertEqual(q.de_incasat, D("75"))
        self.assertEqual(portofoliu.castig_total(q).suma - portofoliu.castig_total(p).suma, D("75"))


class OrdinulDeVanzare(unittest.TestCase):
    """Cererea autorului (8.11.2026): „Ordinul tău de vânzare” arăta „—” pe toate pozițiile; din API veneau 0 ordine de
    vânzare deschise (3 anulate). „—” e corect, iar pagina spune de ce."""

    def test_nota_numai_fara_ordin_de_vanzare_deschis(self):
        from mymoneylab import pagina
        from mymoneylab.sintetic import PORTOFOLIU
        acum = datetime(2026, 11, 4, 12, 0)
        cu = portofoliu.calculeaza(PORTOFOLIU, D("0.3"), acum)
        self.assertEqual(pagina.nota_vanzari(cu), "")
        fara = dict(PORTOFOLIU, ordine=[o for o in PORTOFOLIU["ordine"] if o.get("tip") != portofoliu.VANZARE])
        nota = pagina.nota_vanzari(portofoliu.calculeaza(fara, D("0.3"), acum))
        self.assertIn("Niciun ordin de vânzare deschis", nota)
        self.assertIn("„—”", nota)
        expirat = dict(PORTOFOLIU, ordine=[dict(o, pana_la="2026-11-03") for o in PORTOFOLIU["ordine"]])
        self.assertIn("Niciun ordin de vânzare deschis", pagina.nota_vanzari(portofoliu.calculeaza(expirat, D("0.3"), acum)))
        self.assertIn(pagina._e(nota), pagina.html_portofoliu(portofoliu.calculeaza(fara, D("0.3"), acum), D("0.3")))


class ProbaPeInstantaneu(unittest.TestCase):
    def test_fara_conectare(self):
        """B78 (auditul v2): `--api --instantaneu` face proba pe ultima citire salvată; nu cheamă API-ul."""
        from unittest import mock
        dosar = Path(tempfile.mkdtemp(prefix="tmp-"))
        self.addCleanup(lambda: __import__("shutil").rmtree(dosar))
        f = dosar / "portofoliu-api.json"
        f.write_text(json.dumps({"copiat": "2026-12-12T19:05:00", "holdings": []}), encoding="utf-8")
        primit = []
        with mock.patch.object(portofoliu, "instantaneu", lambda cale=None: f), \
                mock.patch.object(portofoliu, "reimprospateaza", side_effect=AssertionError("s-a conectat")), \
                mock.patch.object(portofoliu, "rezumat_api", lambda d, t: primit.append(d) or ["API citit la x"]), \
                mock.patch("sys.stdout", new=__import__("io").TextIOWrapper(__import__("io").BytesIO())):
            self.assertEqual(portofoliu.main(["--api", "--instantaneu"]), 0)
        self.assertEqual(primit[0]["copiat"], "2026-12-12T19:05:00")
