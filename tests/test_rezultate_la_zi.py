"""Rezultatele la zi (cererea autorului, 15.11.2026: „e păcat să nu actualizăm cu datele cele mai noi”)."""
import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import indicatori_bvb, prima_pagina, rezultate_la_zi as r

CAP = "simbol,sfarsit,luni,profit_perioada,profit_perioada_an_trecut,profit_an_trecut,capitaluri,tip,sursa,publicat\n"
TGN_S1 = "TGN,2026-06-30,6,285001580,503574330,857790536,4818291465,C,raport.pdf,2026-08-13\n"
TGN_T3 = "TGN,2026-09-30,9,500000000,681900000,857790536,5000000000,C,t3.pdf,2026-11-23\n"


def bvb(data=date(2026, 6, 30)):
    return indicatori_bvb.Indicatori("TGN", D(16389190848), D(4980786595), data, D("3.29"), D("22.62"), data,
                                     D("2.45"), 2025, "C")


def fisier(d, text):
    cale = Path(d) / "r.csv"
    cale.write_text(CAP + text, encoding="utf-8")
    return cale


class Cifrele(unittest.TestCase):

    def test_tgn_la_30_iunie_pe_partea_companiei_mame(self):
        with tempfile.TemporaryDirectory() as d:
            x = r.incarca(fisier(d, TGN_S1))["TGN"]
        self.assertEqual(x.profit_12_luni, D(639217786))           # 857.790.536 + 285.001.580 − 503.574.330
        self.assertEqual(round(bvb().capitalizare / x.profit_12_luni, 2), D("25.64"))
        self.assertEqual(round(bvb().capitalizare / x.capitaluri, 2), D("3.40"))

    def test_fisierul_real_tgn(self):
        x = r.incarca()["TGN"]
        self.assertEqual(x.profit_12_luni, D(431489935))               # 857.790.536 + 240.388.641 − 666.689.242, T3 2026
        self.assertTrue(x.sursa.startswith("https://"))

    def test_zilele_publicarii_din_toate_randurile(self):
        # `incarca` ține numai raportul cel mai nou; ziua semestrului I (13.08, din numele PDF-ului) rămâne la analiza tehnică
        with tempfile.TemporaryDirectory() as d:
            cale = fisier(d, TGN_T3 + TGN_S1)
            self.assertEqual(r.incarca(cale)["TGN"].publicat, date(2026, 11, 23))
            self.assertEqual(r.zile_publicarii(cale), {"TGN": {date(2026, 8, 13), date(2026, 11, 23)}})
        self.assertEqual(r.zile_publicarii(Path("nu-exista.csv")), {})

    def test_o_singura_cifra_din_raport_cand_e_la_zi(self):
        """Decizia autorului, 16.11.2026: o singură cifră, cea corectă și la zi."""
        with tempfile.TemporaryDirectory() as d:
            s1 = r.incarca(fisier(d, TGN_S1))["TGN"]
            nou = r.incarca(fisier(d, TGN_T3 + TGN_S1))["TGN"]
        self.assertEqual(nou.sfarsit, date(2026, 9, 30))
        z = prima_pagina.alege(bvb(), s1)                              # aceeași dată ca bvb.ro: tot raportul
        self.assertEqual((z["pe_din"], z["pbv_din"], z["zi_raport"]),
                         (prima_pagina.DIN_RAPORT, prima_pagina.DIN_RAPORT, date(2026, 6, 30)))
        self.assertEqual(z["pe"], D(16389190848) / D(639217786))
        self.assertEqual(z["pbv"], D(16389190848) / D(4818291465))
        z = prima_pagina.alege(bvb(), nou)
        self.assertEqual(z["pe"], D(16389190848) / (D(857790536) + D(500000000) - D(681900000)))

    def test_bvb_numai_cand_e_mai_nou_sau_fara_raport(self):
        with tempfile.TemporaryDirectory() as d:
            s1 = r.incarca(fisier(d, TGN_S1))["TGN"]
        z = prima_pagina.alege(bvb(date(2026, 9, 30)), s1)            # bvb.ro are un raport mai nou
        self.assertEqual((z["pe"], z["pe_din"], z["zi_raport"]), (D("22.62"), prima_pagina.DIN_BVB, None))
        self.assertEqual(prima_pagina.alege(bvb(), None)["pbv"], D("3.29"))
        self.assertEqual(prima_pagina.alege(None, s1), {})

    def test_pierderea_da_fara_cifra(self):
        with tempfile.TemporaryDirectory() as d:
            x = r.incarca(fisier(d, "TGN,2026-06-30,6,-900000000,0,0,4818291465,C,raport.pdf,2026-08-13\n"))["TGN"]
        z = prima_pagina.alege(bvb(), x)
        self.assertEqual((z["pe"], z["pe_din"]), (None, prima_pagina.DIN_RAPORT))
        self.assertIsNotNone(z["pbv"])

    def test_randul_stricat_se_opreste_cu_randul_numit(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "rândul 2"):
                r.incarca(fisier(d, TGN_S1.replace(",6,", ",5,")))
            with self.assertRaisesRegex(ValueError, "rândul 2"):
                r.incarca(fisier(d, TGN_S1.replace("raport.pdf", "")))


class Calendarul(unittest.TestCase):
    PAGINA = ('<h3>Calendar Financiar</h3><table><tr><td>23 noiembrie 2026</td><td>Rezultate financiare trimestrul '
              'III 2026</td></tr><tr><td>26 noiembrie 2026</td><td>Teleconferinta – prezentare rezultate</td></tr>'
              '</table><h3>Calendar AGA</h3><td>28 ianuarie 2026</td><td>Adunarea Generala</td>')

    def test_scrie_si_cand_dosarul_lipseste(self):
        # instalarea v2, 13.12.2026: `date/cache/` nu vine cu clona; pasul 7 de seară cădea cu FileNotFoundError
        with tempfile.TemporaryDirectory() as d:
            cal = Path(d) / "cache" / "c.json"
            self.assertEqual(r.citeste_calendare({"TGN"}, cal, aduce=lambda s: self.PAGINA), 1)
            self.assertTrue(cal.exists())

    def test_calendarul_si_semnalul(self):
        self.assertEqual(r.calendar(self.PAGINA)[0], (date(2026, 11, 23), "Rezultate financiare trimestrul III 2026"))
        self.assertEqual(len(r.calendar(self.PAGINA)), 2)            # „Calendar AGA” nu intră
        with tempfile.TemporaryDirectory() as d:
            cal = Path(d) / "c.json"
            r.citeste_calendare({"TGN"}, cal, aduce=lambda s: self.PAGINA)
            vechi = r.incarca(fisier(d, TGN_S1))
            self.assertEqual(r.necitite(date(2026, 11, 22), vechi, cal), [])
            self.assertEqual([x[0] for x in r.necitite(date(2026, 11, 26), vechi, cal)], ["TGN"])  # fără teleconferință
            self.assertEqual(r.necitite(date(2026, 11, 26), r.incarca(fisier(d, TGN_T3)), cal), [])
            # o firmă care la trimestre ar publica numai compania: trimestrul nu cere actualizare
            self.assertEqual(r.necitite(date(2026, 11, 26), vechi, cal, fara_trimestre={"TGN"}), [])

    def test_rrc_la_trimestre_ca_celelalte(self):
        # hotărârea autorului, 23.11.2026 („da”): RRC publică și grupul la trimestre, deci P/E se actualizează la fiecare
        # raport pe trimestru, ca la celelalte; varianta A (21.11.2026) se luase pe premisa contrară
        self.assertNotIn("RRC", r.numai_compania_la_trimestre())
        self.assertNotIn("SNN", r.numai_compania_la_trimestre())

    def test_adunarile_din_calendarul_aga(self):
        # tabelul `gvAGA` ca pe bvb.ro (SNN, 21.11.2026); o adunare și în calendarul financiar, în aceeași zi, o dată
        aga = ('<table id="gvAGA"><tr><td><div class="evDate">23 decembrie 2026</div><div>Adunarea Generala '
               'Ordinara si Extraordinara a Actionarilor</div></td></tr><tr><td><div class="evDate">28 aprilie 2027'
               '</div><div>Adunarea Generala Ordinara Anuala</div></td></tr></table>')
        cf = ('<h3>Calendar Financiar</h3><table><tr><td>23 noiembrie 2026</td><td>Rezultate financiare trimestrul '
              'III 2026</td></tr><tr><td>28 aprilie 2027</td><td>AGA anuala</td></tr></table><h3>Calendar AGA</h3>')
        self.assertEqual(r.adunari(aga)[0], (date(2026, 12, 23),
                                             "AGA: Adunarea Generala Ordinara si Extraordinara a Actionarilor"))
        self.assertEqual(r.adunari(self.PAGINA), [])                 # fără tabelul `gvAGA`
        self.assertEqual(r.calendar_si_adunari(cf + aga),
                         [(date(2026, 11, 23), "Rezultate financiare trimestrul III 2026"),
                          (date(2026, 12, 23), "AGA: Adunarea Generală Ordinară și Extraordinară a Acționarilor"),
                          (date(2027, 4, 28), "AGA anuală")])   # B73: cu diacritice pe ecran
        self.assertTrue(r.AGA.search("Adunarea Generală Ordinară"))
        with tempfile.TemporaryDirectory() as d:
            cal = Path(d) / "c.json"
            r.citeste_calendare({"SNN"}, cal, aduce=lambda s: cf + aga)
            self.assertEqual(len(json.loads(cal.read_text(encoding="utf-8"))["calendare"]["SNN"]), 3)

    def test_raportul_publicat_inainte_de_data_anuntata_e_acoperit(self):
        x = lambda zi: r.Rezultat("SNN", date(2026, 9, 30), 9, D(1), D(1), D(1), D(1), "C", "s", zi)
        self.assertTrue(r.acoperit(x(date(2026, 11, 19)), date(2026, 11, 20)))      # SNN, T3 2026: o zi înainte
        self.assertTrue(r.acoperit(x(date(2026, 11, 13)), date(2026, 11, 20)))      # 7 zile: același raport
        self.assertFalse(r.acoperit(x(date(2026, 11, 12)), date(2026, 11, 20)))     # 8 zile: altul
        self.assertFalse(r.acoperit(x(date(2026, 8, 14)), date(2026, 11, 20)))      # semestrul, nu trimestrul
        self.assertFalse(r.acoperit(None, date(2026, 11, 20)))

    def test_calendarele_se_adauga_la_cele_vechi(self):
        with tempfile.TemporaryDirectory() as d:
            cal = Path(d) / "c.json"
            r.citeste_calendare({"TGN", "SNG"}, cal, aduce=lambda s: self.PAGINA)
            def aduce(s):
                if s == "SNG":
                    raise OSError("bvb.ro nu răspunde")
                return ""
            self.assertEqual(r.citeste_calendare({"SNN", "SNG"}, cal, aduce=aduce), 1)
            c = json.loads(cal.read_text(encoding="utf-8"))["calendare"]
            self.assertEqual(sorted(c), ["SNG", "SNN", "TGN"])      # TGN rămâne; SNG, căzut, își păstrează calendarul
            self.assertEqual(len(c["SNG"]), 2)
            self.assertEqual(c["SNN"], [])
            with self.assertRaises(OSError):                        # nicio pagină venită: eroarea, nu fișier rescris
                r.citeste_calendare({"SNG"}, cal, aduce=aduce)


if __name__ == "__main__":
    unittest.main()
