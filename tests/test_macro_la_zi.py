"""Scorul macro de acum, din seriile citite seara (`macro_la_zi`; planul macro, pasul 2, partea a doua). Ține: coloana
„acum” din serii (inflația HICP, cu reperul în luna sfârșitului de trimestru; S&P 500 minus inflația SUA din BLS),
trimestrele neschimbate, rândurile de mână neschimbate; termenul fiecărei cifre: citirea veche, cifra veche, o ședință
care nu e încă în serie, termenul de mână; o serie lipsă lasă cifra ediției, marcată; actualizarea seară serie cu
serie (`serii_macro.actualizeaza`). Nu acoperă: sursele reale (le probează descărcarea de seară, în jurnal)."""
import json
import tempfile
import unittest
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import mock

from mymoneylab import macro_la_zi as z, macro_scor as m, serii_macro

AZI = date(2026, 11, 19)


@dataclass
class Curs:
    valoare: Decimal
    publicat: date


def curs(zi):
    return Curs(Decimal("5.3459"), date(2026, 11, 18)) if zi >= date(2026, 11, 1) else Curs(Decimal("5.2785"), zi)


def serii():
    return {
        "bnr": {"2024-08-08": 6.5, "2026-11-10": 6.5},
        "fed": {"2026-09-17": 4.0, "2026-11-10": 4.0},
        "bce": {"2026-09-16": 2.5, "2026-11-19": 2.5},
        "inflatie": {"2026-08": 6.3, "2026-09": 6.5, "2026-10": 7.0},
        "pib": {"2026-T2": 0.5, "2026-T3": 0.3},
        "sp500": {"2026-09-30": 7651.54, "2026-11-18": 7323.63},
        "cpi_sua": {"2025-10": 100.0, "2026-10": 103.6},
        "brent": {"2026-09-30": 115.91, "2026-11-17": 92.94},
        "vix": {"2026-09-30": 16.0, "2026-11-18": 24.56},
    }


def citite(zi="2026-11-19"):
    return {k: zi for k in serii()}


def factori(azi=AZI, sm=None, cit=None):
    return z.factori(azi, serii() if sm is None else sm, citite() if cit is None else cit, curs)


class Acum(unittest.TestCase):
    def test_din_serii(self):
        ff, cc = factori()
        d = {f.ce: f for f in ff}
        inf = d["inflația anuală"]
        self.assertEqual((inf.valori[0], inf.reper, inf.zi, inf.reper_zi), (7.0, 6.5, "octombrie 2026", "septembrie 2026"))
        self.assertEqual(m.punct(inf, 0)[0], -1)                  # +0,5 puncte: −1 din 2
        sp = d["S&P 500, câștigul peste inflația americană"]
        self.assertAlmostEqual(sp.minus, 0.9)                     # 3,6% pe an / 4
        self.assertEqual(m.punct(sp, 0)[0], -1)                   # −4,29% − 0,9%: −1
        leu = d["leul față de euro (cursul BNR)"]
        self.assertEqual((leu.valori[0], leu.reper, leu.zi), (5.3459, 5.2785, "18.11.2026"))
        self.assertEqual(d["PIB-ul, creșterea față de același trimestru al anului trecut"].zi, "trimestrul III 2026")
        self.assertIn("neschimbată din 08.08.2024", d["dobânda BNR"].zi)

    def test_trimestrele_si_randurile_de_mana_raman(self):
        ff, _ = factori()
        for f, e in zip(ff, m.FACTORI):
            self.assertEqual(f.valori[1:], e.valori[1:], f.ce)
            if f.ce not in z.TERMEN_MANA:
                continue
            self.assertIs(f, e)
        self.assertEqual(m.scor(), (-1, -2, 2, 3, 6))             # ediția, neatinsă (M2 și M4 o folosesc)
        inf = next(f for f in ff if f.ce == "inflația anuală")
        self.assertIn("trimestrele: BNR, Raportul asupra inflației", inf.sursa)
        self.assertNotIn("Trading Economics, prognoza din", inf.sursa)

    def test_reperul_inflatiei_la_inceput_de_trimestru(self):
        # 10.01.2027: decembrie nu e publicat; ultima lună e noiembrie, reperul rămâne septembrie
        sm = serii()
        sm["inflatie"]["2026-11"] = 7.2
        ff, _ = factori(date(2027, 1, 10), sm)
        inf = next(f for f in ff if f.ce == "inflația anuală")
        self.assertEqual((inf.zi, inf.reper_zi), ("noiembrie 2026", "septembrie 2026"))


class Termenul(unittest.TestCase):
    def test_sedinta_care_nu_e_in_serie(self):
        _, cc = factori()
        c = cc["dobânda BNR"]
        self.assertTrue(c.de_reactualizat(AZI))
        self.assertIn("ședința din 12.11.2026 nu e încă în serie", c.motiv)
        self.assertFalse(cc["dobânda Fed (limita de sus)"].de_reactualizat(AZI))    # ședința Fed e pe 9.12

    def test_citirea_veche(self):
        _, cc = factori(cit=citite("2026-11-10"))
        self.assertTrue(cc["indicele fricii (VIX)"].de_reactualizat(AZI))          # citit acum 9 zile
        _, cc = factori(cit=citite("2026-11-17"))
        self.assertFalse(cc["indicele fricii (VIX)"].de_reactualizat(AZI))

    def test_cifra_veche(self):
        sm = serii()
        sm["vix"] = {"2026-09-30": 16.0, "2026-11-05": 20.0}                        # sursa s-a oprit
        _, cc = factori(sm=sm)
        self.assertTrue(cc["indicele fricii (VIX)"].de_reactualizat(AZI))
        # octombrie: la zi până la 25.12 (noiembrie apare în cel mult ~7 săptămâni), cu citirea de seară la zi
        _, cc = factori(date(2026, 12, 24), cit=citite("2026-12-23"))
        self.assertFalse(cc["inflația anuală"].de_reactualizat(date(2026, 12, 24)))
        self.assertTrue(cc["inflația anuală"].de_reactualizat(date(2026, 12, 26)))

    def test_de_mana(self):
        _, cc = factori()
        self.assertTrue(cc["CDS-ul pe 5 ani (prețul asigurării împotriva neplății)"].de_reactualizat(AZI))  # 15.09 + 30
        ttf = cc["gazele în Europa (TTF)"]
        self.assertFalse(ttf.singura)
        self.assertEqual(ttf.pana_la, date(2026, 11, 26))                           # 19.11 + o săptămână
        self.assertTrue(ttf.de_reactualizat(date(2026, 11, 27)))

    def test_seria_lipsa_lasa_editia(self):
        sm = serii()
        del sm["vix"]
        ff, cc = factori(sm=sm)
        vix = next(f for f in ff if f.ce == "indicele fricii (VIX)")
        self.assertEqual(vix.valori[0], 24.56)               # cifra ediției
        self.assertIn("seria lipsește", cc[vix.ce].motiv)

    def test_pe_scurt(self):
        _, cc = factori()
        t = z.pe_scurt(cc, AZI)
        self.assertTrue(t.startswith("13 din 15 cifre la zi (9 citite singure, seara; 6 de mână)"), t)
        self.assertIn("dobânda BNR", t)


class Actualizarea(unittest.TestCase):
    def test_o_sursa_cazuta_o_lasa_pe_cea_de_pe_disc(self):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "s.json"
            cale.write_text(json.dumps({"citit": "2026-11-17", "serii": {"brent": {"2026-11-11": 92.14},
                                                                        "vix": {"2026-11-16": 22.0}}}), encoding="utf-8")

            def aduce(k, azi, ia=None):
                if k == "brent":
                    raise OSError("eia.gov nu răspunde")
                return {"2026-11-18": 1.0}
            with mock.patch.object(serii_macro, "aduce", side_effect=aduce):
                _, erori = serii_macro.actualizeaza(AZI, cale)
            self.assertEqual(erori, ["brent: OSError: eia.gov nu răspunde"])
            self.assertEqual(serii_macro.incarca(cale)["brent"], {"2026-11-11": 92.14})
            cit = serii_macro.citite(cale)
            self.assertEqual((cit["brent"], cit["vix"]), ("2026-11-17", "2026-11-19"))

    def test_nimic_venit_nu_scrie(self):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "s.json"
            with mock.patch.object(serii_macro, "aduce", side_effect=OSError("fără rețea")):
                _, erori = serii_macro.actualizeaza(AZI, cale)
            self.assertEqual(len(erori), len(serii_macro.SURSE))
            self.assertFalse(cale.exists())

    def test_ultima_zi_a_dobanzii_ramane(self):
        self.assertEqual(serii_macro._schimbari({"2026-01-01": 6.5, "2026-05-01": 6.5, "2026-11-10": 6.5}),
                         {"2026-01-01": 6.5, "2026-11-10": 6.5})


class Pagina(unittest.TestCase):
    def test_acum_are_ziua(self):
        # autorul, 19.11.2026: o cifră luată de pe pagină nu trebuie să pară de azi când e veche
        from mymoneylab import pagina
        self.assertEqual(pagina.coloane_macro(AZI)[0], "acum, la 19.11.2026")
        self.assertEqual(pagina.coloane_macro(AZI)[1:], m.COLOANE[1:])


if __name__ == "__main__":
    unittest.main()
