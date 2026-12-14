"""Jurnalul de decizii pe un client fals: un ordin văzut prima dată primește contextul o dată; o schimbare de stare e
un rând nou, fără context; aceeași stare nu se scrie din nou; execuțiile intră o dată pe `TranzNo`; codul de client
nu intră. Nu acoperă: forma reală a `Orders` pe istoricul lung al contului (o arată prima rulare, numai numărători)."""
import json
import tempfile
import unittest
from datetime import date, datetime
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import jurnal, seara


def _rand(simbol, referinta):
    return seara.Rand(simbol, date(2026, 2, 18), 6, date(2032, 2, 18), date(2026, 11, 2), D(referinta), 100, (), "")


class ClientFals:
    def __init__(self):
        self.ord = [{"OrderId": 7, "Symbol": "R3202A", "OpType": "Buy", "Date": "2026-11-03T09:12:00.000Z",
                     "Quantity": 10, "ActiveQty": 10, "Price": 97.85, "NetPrice": 97.85, "Status": "R",
                     "TrdStatus": None, "Account": "CONT-SECRET"}]
        self.act = [{"TranzNo": 501, "Symbol": "R3202A", "OpType": "Buy", "Date": "2026-11-03T10:00:00.000Z",
                     "Quantity": 2, "Price": 103.14, "Comission": -0.21, "Ammount": -206.49, "Account": "CONT-SECRET"},
                    {"TranzNo": 502, "Symbol": "RON", "OpType": "Deposit", "Date": "2026-11-01T10:00:00.000Z"}]

    def orders(self, simbol, dstart):
        return self.ord

    def activity(self, a, b):
        return self.act


class Jurnalul(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(prefix="tmp-jurnal-")
        self.addCleanup(d.cleanup)
        self.fisier = Path(d.name) / "jurnal" / "ordine.jsonl"
        self.zile = []

        def analiza(zi):
            self.zile.append(zi)
            return zi, None, None, [_rand("R3202A", "98.0000")]
        self.context = jurnal.Context(analiza)

    def randuri(self):
        return [json.loads(r) for r in self.fisier.read_text(encoding="utf-8").splitlines()]

    def test_prima_vedere_cu_context(self):
        c = ClientFals()
        rez = jurnal.inregistreaza(c, datetime(2026, 11, 3, 19, 0), self.fisier, self.context)
        self.assertEqual(rez, (1, 0, 1))
        o, e = self.randuri()
        self.assertEqual(o["stare"]["Price"], "97.8500")
        ctx = o["context"]
        self.assertEqual((ctx["referinta"], ctx["zi_referintei"]), ("98.0000", "2026-11-02"))
        # (1 − 97,85 / 98) × 100 = 0,1531%: la 0,05 p.p. de −0,1%? nu (0,053); de −0,25%? nu → „altul”
        self.assertEqual(ctx["reducere_pct"], "0.1531")
        self.assertEqual(ctx["varianta"], "altul")
        self.assertIn("break_even", ctx)
        self.assertIn("y_la_limita_pct", ctx)
        self.assertEqual(self.zile, [date(2026, 11, 2)])          # seara zilei de bursă dinainte
        self.assertEqual(e["executie"]["TranzNo"], 501)
        self.assertNotIn("CONT-SECRET", self.fisier.read_text(encoding="utf-8"))

    def test_a_doua_rulare_scrie_numai_ce_s_a_schimbat(self):
        c = ClientFals()
        jurnal.inregistreaza(c, datetime(2026, 11, 3, 19, 0), self.fisier, self.context)
        self.assertEqual(jurnal.inregistreaza(c, datetime(2026, 11, 3, 22, 0), self.fisier, self.context), (0, 0, 0))
        c.ord[0].update(Status="E", ActiveQty=0)
        self.assertEqual(jurnal.inregistreaza(c, datetime(2026, 11, 4, 19, 0), self.fisier, self.context), (0, 1, 0))
        ultim = self.randuri()[-1]
        self.assertEqual((ultim["stare"]["Status"], ultim["stare"]["ActiveQty"]), ("E", 0))
        self.assertNotIn("context", ultim)
        self.assertEqual(len(self.randuri()), 3)

    def test_varianta_dedusa(self):
        self.assertEqual(jurnal.varianta(D("0.02")), "la ref.")
        self.assertEqual(jurnal.varianta(D("0.13")), "−0,1%")
        self.assertEqual(jurnal.varianta(D("0.27")), "−0,25%")
        self.assertEqual(jurnal.varianta(D("0.7")), "altul")

    def test_fara_rand_in_seara_si_titlu_din_afara_listei(self):
        c = ClientFals()
        c.ord[0].update(Symbol="TVBETETF", Price=58.2)
        jurnal.inregistreaza(c, datetime(2026, 11, 3, 19, 0), self.fisier, self.context)
        ctx = self.randuri()[0]["context"]
        self.assertEqual(ctx["context_eroare"], ["TVBETETF: fără rând în analiza de seară"])
        self.assertNotIn("break_even", ctx)

    def test_eroarea_devine_text(self):
        def parola():
            raise ValueError("parola lipsește din Credential Manager")
        self.assertEqual(jurnal.pentru_jurnal(parola=parola), "; jurnal: eroare: parola lipsește din Credential Manager")


if __name__ == "__main__":
    unittest.main()
