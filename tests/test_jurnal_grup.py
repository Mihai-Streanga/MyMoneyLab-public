"""Scrierea lunară a locurilor în grup (etapa F, pasul 4, 23.11.2026): cifre făcute de mână, fără date de pe disc."""
import tempfile
import unittest
from datetime import date
from pathlib import Path

from mymoneylab import jurnal_grup as jg


def _c(pe, pbv, scor_f=None, max_f=None, t4=None, med=None):
    return {"pe": pe, "pbv": pbv, "scor_f": scor_f, "max_f": max_f, "t4": t4, "t4_sector": None, "t4_vecini": None,
            "mediana_pbv": med}


class Randuri(unittest.TestCase):
    """A cea mai ieftină (P/E 5, P/BV 0,5), C cea mai scumpă; D ieftină, dar greu de vândut: F1 o pune în rang (tot
    grupul), F5 nu (numai firmele care se pot vinde)."""
    def setUp(self):
        self.cc = {"A": _c(5, 0.5, 10, 40, 0.1, 1.0), "B": _c(10, 1.0, 0, 40, 0.2, 1.0), "C": _c(20, 2.0, -10, 40, 0.3, 1.0),
                   "D": _c(4, 0.4, 5, 40, 0.0, 1.0)}
        self.rr = {r["simbol"]: r for r in jg.randuri("BET-NG", self.cc, {"D"}, date(2026, 11, 30), date(2026, 11, 28))}

    def test_f1_pe_tot_grupul(self):
        self.assertEqual(self.rr["D"]["F1"]["loc"], 1)              # cea mai ieftină dintre 4
        self.assertEqual(self.rr["D"]["F1"]["din"], 4)
        self.assertEqual(self.rr["C"]["F1"]["loc"], 4)

    def test_f5_fara_cele_greu_de_vandut(self):
        self.assertEqual(self.rr["D"]["F5"], {"lipsa": "greu de vândut: fără loc"})
        self.assertTrue(self.rr["D"]["greu_de_vandut"])
        self.assertEqual([self.rr[s]["F5"]["loc"] for s in "ABC"], [1, 2, 3])
        self.assertEqual(self.rr["A"]["F5"]["din"], 3)

    def test_cifrele_si_capul(self):
        r = self.rr["A"]
        self.assertEqual((r["scris"], r["date_pana_la"], r["grup"], r["versiune"]), ("2026-11-30", "2026-11-28", "BET-NG", "1"))
        self.assertEqual(r["cifre"]["pe"], 5.0)
        self.assertEqual(r["F4"]["loc"], 1)                          # 10 / 40, cel mai mare
        # T4, fără vecini: numai câștigul pe 6 luni; C +30% întâi, A +10% a treia, D 0% ultima
        self.assertEqual([self.rr[s]["T4"]["loc"] for s in "CBAD"], [1, 2, 3, 4])

    def test_fara_cifre(self):
        rr = {r["simbol"]: r for r in jg.randuri("BET-XT", {"A": _c(5, 0.5), "B": _c(10, 1.0)}, set(),
                                                  date(2026, 11, 30), date(2026, 11, 28))}
        self.assertIn("lipsa", rr["A"]["F4"])                       # fără scor fundamental: se numără, nu se ghicește


class Fonduri(unittest.TestCase):
    """BET-FI: o singură cheie, „F5-fond” (planul BET-FI, secțiunea 3), cu componentele alături; greu de vândut, fără
    loc; rândul trece prin `adauga` fără F1–F6."""
    def setUp(self):
        cc = {"A": {"pvuan": 0.3, "mediana_pvuan": 0.4}, "B": {"pvuan": 0.6, "mediana_pvuan": 0.5},
              "C": {"pvuan": 0.5, "mediana_pvuan": 0.6}, "D": {"pvuan": 0.2, "mediana_pvuan": 0.5}}
        self.rr = jg.randuri_fond(cc, {"D"}, date(2026, 12, 31), date(2026, 12, 31))
        self.r = {r["simbol"]: r for r in self.rr}

    def test_randul(self):
        a = self.r["A"]
        self.assertEqual((a["grup"], a["versiune"], a["cifre"]), ("BET-FI", "1", {"pvuan": 0.3, "mediana_pvuan": 0.4}))
        self.assertEqual(a["F5-fond"]["loc"], 1)       # cel mai mic P/VUAN; raportul 0,75 (B 1,2, C 0,83), tot cel mai mic
        self.assertEqual(a["F5-fond"]["din"], 3)
        self.assertEqual(a["F5-fond"]["componente"], {"grup": 1.0, "istorie": 1.0})
        self.assertNotIn("F5", a)
        self.assertEqual(self.r["D"]["F5-fond"], {"lipsa": "greu de vândut: fără loc"})

    def test_adauga_cere_f5_fond(self):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "loc-grup.jsonl"
            self.assertEqual(jg.adauga(self.rr, cale), 4)
            fara = {k: v for k, v in self.rr[0].items() if k != "F5-fond"}
            with self.assertRaises(ValueError):
                jg.adauga([{**fara, "scris": "2027-01-29"}], cale)


class Adauga(unittest.TestCase):
    def test_nu_rescrie_trecutul(self):
        rr = jg.randuri("BET-NG", {"A": _c(5, 0.5), "B": _c(10, 1.0)}, set(), date(2026, 11, 30), date(2026, 11, 28))
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "loc-grup.jsonl"
            self.assertEqual(jg.adauga(rr, cale), 2)
            with self.assertRaises(ValueError):
                jg.adauga(rr[:1], cale)
            self.assertEqual(len(jg.citeste(cale)), 2)              # nimic adăugat la refuz
            alt = [{**rr[0], "grup": "BET-BK"}]                     # indice care nu e grup în jurnal
            with self.assertRaises(ValueError):
                jg.adauga(alt, cale)


if __name__ == "__main__":
    unittest.main()


class Grupurile(unittest.TestCase):
    """Planul F pe BET (autorul, 4.12.2026, „da”): BET, grup separat; fondurile ies din BET și BET-XT („le scoatem de
    tot din BET și BET-XT, rămân doar în BET-FI”)."""

    def test_bet_separat_si_fara_fonduri(self):
        from datetime import date
        from unittest import mock
        from mymoneylab import jurnal_forecast, jurnal_grup as jg
        comp = {"BET-XT": ["TLV", "FP", "SNP", "LION"], "BET": ["TLV", "FP", "SNP"], "BET-NG": ["SNP"],
                "BET-FI": ["FP", "LION"]}
        d = {"brute": {}, "comisioane": {}, "azi": date(2026, 12, 31)}
        with mock.patch.object(jurnal_forecast, "cumparabile", return_value=["TLV", "FP", "SNP", "LION"]):
            g = jg.grupurile(d, comp, {"FP", "LION"})
        self.assertEqual(g, {"BET-XT": ["TLV", "SNP"], "BET": ["TLV", "SNP"], "BET-NG": ["SNP"],
                             "BET-FI": ["FP", "LION"]})
        self.assertEqual(jg.GRUPURI, ("BET-XT", "BET", "BET-NG", "BET-FI"))


class Necumparabile(unittest.TestCase):
    """Planul clasamentului pe BET-XT (autorul, 5.12.2026, „da”, varianta a): pe pagina BET-XT, firmele care nu intră în
    grupul BET-XT al jurnalului stau la sfârșit, fără loc, cu motivul; serii făcute de mână."""

    def test_motivele_si_aceeasi_lista_ca_jurnalul(self):
        from datetime import timedelta
        from decimal import Decimal as D
        from mymoneylab import jurnal_forecast
        from mymoneylab.istoric_actiuni import Zi
        azi = date(2026, 12, 4)
        zile = [azi - timedelta(days=i) for i in range(3 * 365, -1, -1)]

        def serie(de_la, valoare):
            return [Zi(z, D(1), D(1), D(1), D(1), 1, valoare(i), 1, D(1)) for i, z in enumerate(zile) if z >= de_la]
        # A: 3 ani, 20.000 de lei pe zi → cumpărabilă; N: la bursă de 1 an → sub 2 ani; L: 3 ani, o zi din 4 numai
        # 1.000 de lei → 75% din zile acoperite, sub pragul de 90%
        brute = {"A": serie(zile[0], lambda i: D(20000)), "N": serie(azi - timedelta(days=365), lambda i: D(20000)),
                 "L": serie(zile[0], lambda i: D(1000) if i % 4 == 0 else D(20000))}
        d = {"brute": brute, "comisioane": {s: D("0.0065") for s in brute}, "azi": azi}
        afara = jg.necumparabile(["A", "N", "L"], d)
        self.assertEqual(set(afara), {"N", "L"})
        self.assertIn(f"la bursă din {azi.day}.12.2025: sub 2 ani", afara["N"])
        self.assertIn("numai în 75% din zilele ultimilor 2 ani (pragul: 90%)", afara["L"])
        # aceeași socoteală ca grupul BET-XT al jurnalului: ce rămâne pe pagină în clasament e grupul din jurnal
        g = jg.grupurile(d, {"BET-XT": ["A", "N", "L"]}, set())
        self.assertEqual(g["BET-XT"], [s for s in ["A", "N", "L"] if s not in afara])
        self.assertEqual(jurnal_forecast.PRAG, 0.9)
