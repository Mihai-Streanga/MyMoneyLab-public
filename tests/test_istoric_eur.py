"""Datoria 21: istoricul emisiunilor Fidelis în euro, de la listare, din API (`descarca_api.istoric_de_la_listare`,
`descarca_eur`), pe un client fals, și fișierele descărcate pe 11.11.2026. Nu acoperă: API-ul real (proba, în
`date/piata/bvb/istoric_eur/descarcari/2026-11-10/sursa.json`)."""
import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import costuri, descarca_api, dobanda, emisiuni, istoric_bvb, istoric_lipit, zile_bursa

LISTA = emisiuni.din_2025(emisiuni.incarca(emisiuni.FISIER_EUR), "EUR")
EUR = zile_bursa.incarca(moneda="EUR")


class ClientFals:
    """Trei zile pe R2706AE; „Value” refăcut cu dobânda la decontarea `calendar`; ultima zi fără `Trades`."""

    def __init__(self, calendar=EUR, zile=(date(2026, 11, 4), date(2026, 11, 5), date(2026, 11, 6))):
        e = LISTA["R2706AE"].emisiune
        self.dv, self.tr = [], []
        for i, zi in enumerate(zile):
            pret, vol = D("100.25") + i, 10 + i
            dob = dobanda.dobanda_acumulata(e, calendar.decontare(zi))
            self.dv.append({"Symbol": "R2706AE", "Date": zi.isoformat(), "Open": float(pret), "Low": float(pret),
                            "High": float(pret), "Close": float(pret), "Volume": vol, "Trades": 1,
                            "Value": float(vol * costuri.brut_pe_titlu(pret, dob))})
            if i < len(zile) - 1:
                self.tr.append({"Symbol": "R2706AE", "Date": f"{zi}T11:00:00.000Z", "Price": float(pret),
                                "Volume": vol, "Trades": 1})

    def daily_values(self, s, a, b):
        return [r for r in self.dv if a.isoformat() <= r["Date"] <= b.isoformat()]

    def trades(self, s, a, b):
        return [r for r in self.tr if a.isoformat() <= r["Date"][:10] <= b.isoformat()]


class DeLaListare(unittest.TestCase):
    def test_zilele_valoarea_si_ultima_nepotrivita_sarita(self):
        fragment, sarite, valoarea = descarca_api.istoric_de_la_listare(
            ClientFals(), LISTA["R2706AE"], date(2026, 11, 10), EUR)
        self.assertEqual(fragment.count("<tr>") - 1, 2)
        self.assertEqual([z for z, _ in sarite], ["2026-11-06"])
        self.assertEqual((valoarea["la_fel"], valoarea["diferite"], valoarea["refuzate"]), (2, [], []))

    def test_decontarea_in_lei_ar_da_valoarea_diferita(self):
        """Înaintea Rusaliilor (1.06.2026): valoarea făcută cu decontarea în lei nu iese pe calendarul euro."""
        zile = (date(2026, 5, 27), date(2026, 5, 28), date(2026, 5, 29), date(2026, 6, 2))
        c = ClientFals(zile_bursa.incarca(), zile)
        _, _, valoarea = descarca_api.istoric_de_la_listare(c, LISTA["R2706AE"], date(2026, 6, 5), EUR)
        self.assertEqual(valoarea["la_fel"], 1)                                   # 27.05: aceeași decontare
        self.assertEqual([z for z, _ in valoarea["diferite"]], ["2026-05-28", "2026-05-29"])

    def test_descarca_eur_scrie_si_numara(self):
        with tempfile.TemporaryDirectory(prefix="tmp-eur-") as d:
            r = descarca_api.descarca_eur(date(2026, 11, 10), Path(d), client=lambda: _Cu(ClientFals()),
                                          parola=lambda: ("u", "p"), lista={"R2706AE": LISTA["R2706AE"]})
            tinta = Path(d) / "descarcari" / "2026-11-10"
            self.assertEqual(r["emisiuni"]["R2706AE"]["zile"], 2)
            self.assertEqual(json.loads((tinta / "sursa.json").read_text(encoding="utf-8"))["pana_la"], "2026-11-10")
            self.assertEqual(len(istoric_lipit.incarca("R2706AE", Path(d)).zile), 2)


class _Cu:
    """Contextul și login-ul lui `broker.Client`, peste clientul fals."""

    def __init__(self, c):
        self.c = c

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def login(self, *_):
        pass

    def __getattr__(self, nume):
        return getattr(self.c, nume)


class FisiereleDin11Noiembrie(unittest.TestCase):
    def test_toate_63_se_citesc_si_valoarea_iese(self):
        self.assertEqual(sorted(istoric_lipit.simboluri(istoric_bvb.DOSAR_EUR)), sorted(LISTA))
        sursa = json.loads((istoric_bvb.DOSAR_EUR / "descarcari" / "2026-11-10" / "sursa.json")
                           .read_text(encoding="utf-8"))["emisiuni"]
        v = [e["valoarea"] for e in sursa.values()]
        self.assertEqual((sum(x["la_fel"] for x in v), sum(len(x["diferite"]) for x in v),
                          sum(len(x["refuzate"]) for x in v)), (8912, 6, 0))
        self.assertEqual(sum(e["zile"] for e in sursa.values()), 8918)
        self.assertEqual(sum(len(e["sarite"]) for e in sursa.values()), 18)


if __name__ == "__main__":
    unittest.main()
