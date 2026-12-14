"""Universul v2 (`univers.py`): felul titlului, piețele alese, zilele de bursă, construirea pe un client fals și
fișierul, cu stricăciuni făcute anume."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from mymoneylab import univers
from mymoneylab.univers import ACTIUNE, ETF
from mymoneylab.zile_bursa import Calendar


def simbol(s, piata, nume, ccy="RON"):
    return {"Symbol": s, "Market": f"(BVB) {piata}", "Name": nume, "ISIN": f"RO{s}", "Ccy": ccy}


# Cum le-a dat API-ul pe 8.11.2026 (piața și numele), plus Fidelis, un certificat, o acțiune străină și una AeRO.
PIATA = {
    "TLV": simbol("TLV", "REGS", "Banca Transilvania"),
    "FP": simbol("FP", "REGS", "Fondul Proprietatea"),
    "TVBETETF": simbol("TVBETETF", "REGS", "Fdi ETF BET Patria-Tradeville"),
    "ICWIGETF": simbol("ICWIGETF", "REGS", "Intercapital Poland Wig30tr Ucits ETF"),
    "BKAURTL23": simbol("BKAURTL23", "RGSP", "Certificat"),
    "BMW": simbol("BMW", "XRSI", "BMW"),
    "AAB": simbol("AAB", "XRS1", "Aaa"),
    "R3202A": simbol("R3202A", "REGT", "Fidelis"),
}


class Fel(unittest.TestCase):
    def test_etf_dupa_simbol_si_nume(self):
        self.assertEqual(univers.fel("TVBETETF", "Fdi ETF BET Patria-Tradeville"), ETF)
        self.assertEqual(univers.fel("TLV", "Banca Transilvania"), ACTIUNE)

    def test_fondul_proprietatea_e_actiune(self):
        self.assertEqual(univers.fel("FP", "Fondul Proprietatea"), ACTIUNE)

    def test_semnele_care_nu_se_potrivesc_opresc(self):
        with self.assertRaises(ValueError):
            univers.fel("XETF", "Firma oarecare")
        with self.assertRaises(ValueError):
            univers.fel("ABC", "Fond ETF fara sufix")


class Alege(unittest.TestCase):
    def test_numai_regs_fara_certificate_straine_aero_fidelis(self):
        t = univers.alege(PIATA)
        self.assertEqual([x.simbol for x in t], ["FP", "ICWIGETF", "TLV", "TVBETETF"])
        self.assertEqual({x.simbol: x.fel for x in t},
                         {"FP": ACTIUNE, "ICWIGETF": ETF, "TLV": ACTIUNE, "TVBETETF": ETF})

    def test_aero_intra_cand_se_adauga_piata(self):
        t = univers.alege(PIATA, piete=("REGS", "XRS1"))
        self.assertIn("AAB", [x.simbol for x in t])

    def test_simbolul_fara_raspuns_se_sare(self):
        self.assertEqual(univers.alege({"XYZ": {}}), [])


class Profil(unittest.TestCase):
    def test_profilul_dupa_titlu(self):
        from mymoneylab import calculator
        t = {x.simbol: x for x in univers.alege(PIATA)}
        self.assertEqual({s: univers.profil(x) for s, x in t.items()},
                         {"FP": calculator.ACTIUNI, "ICWIGETF": calculator.ETF, "TLV": calculator.ACTIUNI,
                          "TVBETETF": calculator.TVBETETF})

    def test_etf_ul_in_calculator_fara_dobanda(self):
        from decimal import Decimal as D
        from mymoneylab import calculator
        with self.assertRaisesRegex(ValueError, "n-au dobândă"):
            calculator.calculeaza(1, D(50), profil=calculator.ETF, dobanda_=D(1), curs=D("5.34"))


class Zilele(unittest.TestCase):
    def test_sare_weekendul_si_zilele_libere(self):
        cal = Calendar({2026: {date(2026, 11, 30)}}, "test")
        # 1.12.2026 marți (nu e în listă: calendarul de test); 30.11 liberă; 28–29.11 weekend.
        self.assertEqual(univers.zilele(date(2026, 12, 1), 3, cal),
                         [date(2026, 11, 26), date(2026, 11, 27), date(2026, 12, 1)])


class ClientFals:
    """Pe fiecare zi, câte o parte din piață; `Symbol` din `PIATA`. Ține minte cererile."""

    def __init__(self):
        self.cereri = []

    def cere(self, cmd, **prm):
        self.cereri.append((cmd, prm))
        assert cmd == "DailyValues" and prm["symbol"] == "" and prm["dstart"] == prm["dend"]
        pe_zi = {"5nov26": ["TLV", "R3202A", "BMW"], "6nov26": ["TVBETETF", "FP", "AAB", "BKAURTL23", "ICWIGETF"]}
        return {"data": {"Symbol": pe_zi.get(prm["dstart"], [])}}

    def symbol(self, s):
        self.cereri.append(("Symbol", {"symbol": s}))
        return PIATA[s]


class Construieste(unittest.TestCase):
    def test_reuniunea_zilelor_fara_fidelis(self):
        c = ClientFals()
        cal = Calendar({2026: set()}, "test")
        u = univers.construieste(c, date(2026, 11, 6), n=2, calendar=cal)
        self.assertEqual([t["simbol"] for t in u["titluri"]], ["FP", "ICWIGETF", "TLV", "TVBETETF"])
        self.assertEqual(u["zile"], ["2026-11-05", "2026-11-06"])
        self.assertEqual(u["simboluri_vazute"], 8)
        intrebate = [p["symbol"] for cmd, p in c.cereri if cmd == "Symbol"]
        self.assertNotIn("R3202A", intrebate)            # Fidelis are lista lui
        self.assertEqual(len(intrebate), 7)

    def test_scris_si_citit_inapoi(self):
        u = univers.construieste(ClientFals(), date(2026, 11, 6), n=2, calendar=Calendar({2026: set()}, "test"))
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "univers.json"
            univers.scrie(u, cale)
            t = univers.incarca(cale)
        self.assertEqual([(x.simbol, x.fel, x.piata) for x in t],
                         [("FP", ACTIUNE, "REGS"), ("ICWIGETF", ETF, "REGS"), ("TLV", ACTIUNE, "REGS"),
                          ("TVBETETF", ETF, "REGS")])


class Incarca(unittest.TestCase):
    BUN = {"simbol": "TLV", "nume": "Banca Transilvania", "isin": "ROTLV", "piata": "REGS", "fel": ACTIUNE,
           "moneda": "RON"}

    def _incarca(self, titluri):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "u.json"
            cale.write_text(json.dumps({"titluri": titluri}), encoding="utf-8")
            return univers.incarca(cale)

    def test_bun(self):
        self.assertEqual(self._incarca([self.BUN])[0].simbol, "TLV")

    def test_stricaciunile_opresc(self):
        for strica in ({"isin": ""}, {"fel": "certificat"}):
            with self.subTest(strica=strica), self.assertRaises(ValueError):
                self._incarca([self.BUN | strica])
        with self.assertRaises(ValueError):
            self._incarca([self.BUN, self.BUN])
        with self.assertRaises(ValueError):
            self._incarca([])


@unittest.skipUnless(univers.FISIER.exists(), "universul nu e construit încă")
class FisierulReal(unittest.TestCase):
    def test_numai_regs_si_etf_urile_au_ambele_semne(self):
        t = univers.incarca()
        self.assertTrue(all(x.piata in univers.PIETE for x in t))
        self.assertTrue(all((x.fel == ETF) == x.simbol.endswith("ETF") for x in t))
        self.assertTrue(any(x.simbol == "TVBETETF" and x.fel == ETF for x in t))


if __name__ == "__main__":
    unittest.main()
