"""Următorul dividend: aprobat, adunarea anunțată, după obicei, ziua ex (`dividend_urmator.py`). Date sintetice."""
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from decimal import Decimal
from pathlib import Path

from mymoneylab import dividend_urmator as u
from mymoneylab.dividende_bvb import Plata
from mymoneylab.istoric_actiuni import Zi

AZI = date(2026, 11, 9)

INFO = """<table id="gv"><tr><th>Simbol / ISIN</th><th>Societate</th><th>Dividend</th><th>DIVY</th>
<th>Data ex dividend</th><th>Data platii</th><th>An</th><th>Data Inregistrare</th><th>Dividende total</th></tr>
<tr><td>SFG ROSFGPACNOR4</td><td>Sphera</td><td>0,932000</td><td>6,13</td><td>12.11.2026</td><td>07.12.2026</td>
<td>2025</td><td>13.11.2026</td><td>36.002.463,00</td></tr>
<tr><td>TLV ROTLVAACNOR1</td><td>BT</td><td>1,284024</td><td>3,07</td><td>15.06.2026</td><td>30.06.2026</td>
<td>2025</td><td>16.06.2026</td><td>1.400.000.000,00</td></tr>
<tr><td>XYZ ROXYZ</td><td>X</td><td>0,100000</td><td></td><td>09.11.2026</td><td></td><td></td><td></td><td></td></tr>
</table>"""

TITLU = """<h2>Calendar Financiar</h2><table class="t" id="gvCF" style="x"><thead><tr><th>&nbsp;</th></tr></thead><tbody>
<tr> <td> <div class="col-lg-4 evDate pRight10"> 04 februarie 2027<br /> </div> <div class="col-lg-8">
<p>Rezultate financiare preliminare 2026</p> </div> </td> </tr><tr> <td>
<div class="col-lg-4 evDate pRight10"> 22 aprilie 2027<br /> </div> <div class="col-lg-8"> <p>AGA Ordinara Anuala 2027</p>
</div> </td> </tr></tbody></table>
<h2>Calendar AGA</h2><table class="t" id="gvAGA" style="x"><thead><tr><th>&nbsp;</th></tr></thead><tbody>
<tr> <td> <div class="col-xs-4 evDate pRight10"> <b>28 aprilie 2026</b> </div> <div class="col-xs-8">
Adunarea Generala Ordinara Anuala </div> </td> </tr><tr> <td> <div class="col-xs-4 evDate pRight10">
<b>10 decembrie 2026</b> </div> <div class="col-xs-8"> Adunarea Generala Extraordinara a Actionarilor </div> </td> </tr>
</tbody></table>"""


def zi(d, inch, aj=None):
    inch = Decimal(inch)
    return Zi(d, inch, inch, inch, inch, 1, inch, 1, Decimal(aj) if aj is not None else inch)


class Calendar:
    """Zile de bursă: luni–vineri, fără sărbători; anii după 2027 lipsesc, ca în calendarul real."""
    def lucratoare(self, z):
        if z.year > 2027:
            raise ValueError("an lipsă")
        return z.weekday() < 5


class Citire(unittest.TestCase):
    def test_aprobate_numai_de_azi_incolo(self):
        a = u.citeste_aprobate(INFO, AZI)
        self.assertEqual(a, [u.Aprobat("SFG", date(2026, 11, 12), date(2026, 12, 7), Decimal("0.932000"), 2025),
                             u.Aprobat("XYZ", date(2026, 11, 9), None, Decimal("0.100000"), None)])

    def test_aprobate_fara_coloana_se_opreste(self):
        with self.assertRaisesRegex(ValueError, "Data platii"):
            u.citeste_aprobate(INFO.replace("Data platii", "Plata"), AZI)

    def test_adunari_viitoare_din_ambele_calendare(self):
        a = u.citeste_adunari(TITLU, AZI)
        self.assertEqual(a, [u.Adunare(date(2026, 12, 10), "Adunarea Generala Extraordinara a Actionarilor", "calendar AGA"),
                             u.Adunare(date(2027, 4, 22), "AGA Ordinara Anuala 2027", "calendar financiar")])

    def test_pagina_fara_calendar_se_opreste(self):
        with self.assertRaisesRegex(ValueError, "gvAGA"):
            u.citeste_adunari(TITLU.replace("gvAGA", "altceva"), AZI)


class Obicei(unittest.TestCase):
    PLATI = [Plata("TLV", date(2023, 10, 20), Decimal("0.2"), 2022), Plata("TLV", date(2024, 6, 11), Decimal("1.25"), 2023),
             Plata("TLV", date(2025, 6, 13), Decimal("1.73"), 2024), Plata("TLV", date(2025, 11, 24), Decimal("0.64"), 2024),
             Plata("TLV", date(2026, 6, 15), Decimal("1.28"), 2025)]

    def test_ultimele_12_luni_mutate_cu_un_an(self):
        e = u.dupa_obicei(self.PLATI, AZI)
        self.assertEqual(e, [u.Estimat(date(2026, 11, 24), Decimal("0.64"), date(2025, 11, 24), 1, 3),
                             u.Estimat(date(2027, 6, 15), Decimal("1.28"), date(2026, 6, 15), 3, 3)])

    def test_ziua_de_azi_de_anul_trecut_intra_ieri_nu(self):
        p = [Plata("A", date(2025, 11, 9), Decimal(1), 2024), Plata("A", date(2025, 11, 8), Decimal(2), 2024)]
        self.assertEqual([x.dividend for x in u.dupa_obicei(p, AZI)], [Decimal(1)])

    def test_aprobatul_inlocuieste_estimarea_apropiata(self):
        ap = [u.Aprobat("TLV", date(2026, 12, 20), None, Decimal("0.7"), 2025)]
        self.assertEqual([x.data for x in u.dupa_obicei(self.PLATI, AZI, ap)], [date(2027, 6, 15)])

    def test_dividendul_deja_dat_mai_devreme_nu_reapare(self):
        # anul trecut pe 24.11, anul acesta pe 12.11: pe 16.11 plata e dată, nu mai urmează una pe 24.11
        p = self.PLATI + [Plata("TLV", date(2026, 11, 12), Decimal("0.7"), 2025)]
        self.assertEqual([x.data for x in u.dupa_obicei(p, date(2026, 11, 16))], [date(2027, 6, 15), date(2027, 11, 12)])

    def test_a_doua_plata_apropiata_ramane_estimata(self):
        # două plăți la 39 de zile: cea de anul acesta o înlocuiește numai pe cea mai apropiată de ea
        p = [Plata("A", date(2025, 11, 1), Decimal(1), 2024), Plata("A", date(2025, 12, 10), Decimal(2), 2024),
             Plata("A", date(2026, 11, 3), Decimal(3), 2025)]
        self.assertEqual([x.data for x in u.dupa_obicei(p, date(2026, 11, 20))], [date(2026, 12, 10), date(2027, 11, 3)])

    def test_anii_dinaintea_istoricului_nu_se_socotesc(self):
        e = u.dupa_obicei(self.PLATI, AZI, de_la=date(2024, 6, 1))
        self.assertEqual([(x.ani_cu_plata, x.ani_posibili) for x in e], [(1, 2), (2, 2)])

    def test_29_februarie(self):
        p = [Plata("A", date(2026, 2, 28), Decimal(1), 2025)]
        self.assertEqual(u._plus_ani(date(2024, 2, 29), 1), date(2025, 2, 28))
        self.assertEqual(u.dupa_obicei(p, date(2026, 11, 9))[0].data, date(2027, 2, 28))


class ZiuaEx(unittest.TestCase):
    def test_miscarea_si_dividendul(self):
        zile = [zi(date(2026, 6, 12), "40", "20"), zi(date(2026, 6, 15), "38", "19")]
        r, lasate = u.ziua_ex(zile, [Plata("T", date(2026, 6, 15), Decimal("1.6"), 2025)])
        self.assertEqual((r, lasate), ([u.ZiEx(date(2026, 6, 15), date(2026, 6, 15), Decimal("0.04"), Decimal("-0.05"))], []))

    def test_data_ex_in_weekend_ia_prima_zi_de_bursa_si_aduna_platile(self):
        zile = [zi(date(2026, 6, 12), "10"), zi(date(2026, 6, 15), "9")]
        pl = [Plata("T", date(2026, 6, 13), Decimal("0.3"), 2025), Plata("T", date(2026, 6, 13), Decimal("0.2"), 2025)]
        r, _ = u.ziua_ex(zile, pl)
        self.assertEqual((r[0].zi, r[0].dividend_pct, r[0].pret_pct), (date(2026, 6, 15), Decimal("0.05"), Decimal("-0.1")))

    def test_lasate_deoparte(self):
        zile = [zi(date(2026, 1, 5), "10"), zi(date(2026, 1, 6), "5", "10"),      # split în ziua ex
                zi(date(2026, 3, 2), "10"), zi(date(2026, 3, 20), "9"),            # 18 zile fără tranzacții
                Zi(date(2026, 4, 1), None, None, None, None, None, None, None, Decimal(9)), zi(date(2026, 4, 2), "9")]
        pl = [Plata("T", date(2026, 1, 6), Decimal("0.1"), 2025), Plata("T", date(2026, 3, 3), Decimal("0.1"), 2025),
              Plata("T", date(2026, 4, 2), Decimal("0.1"), 2025), Plata("T", date(2027, 1, 1), Decimal("0.1"), 2026)]
        r, lasate = u.ziua_ex(zile, pl)
        self.assertEqual(r, [])
        self.assertEqual(len(lasate), 3)
        self.assertIn("ajustare", lasate[0])
        self.assertIn("2026-03-20", lasate[1])
        self.assertIn("închiderea", lasate[2])

    def test_numai_ultimele(self):
        zile, pl = [], []
        for a in range(2018, 2026):
            zile += [zi(date(a, 6, 1), "10"), zi(date(a, 6, 2), "9.5")]
            pl.append(Plata("T", date(a, 6, 2), Decimal("0.5"), a - 1))
        r, _ = u.ziua_ex(zile, pl, ultimele=3)
        self.assertEqual([x.data_ex.year for x in r], [2023, 2024, 2025])


class Bani(unittest.TestCase):
    def test_ultima_zi_de_cumparare(self):
        self.assertEqual(u.ultima_zi_de_cumparare(date(2026, 11, 16), Calendar()), date(2026, 11, 13))   # luni → vineri
        self.assertIsNone(u.ultima_zi_de_cumparare(date(2028, 6, 1), Calendar()))

    def test_in_cont_ca_exemplul_din_document(self):
        # 1.000 TLV × 1,284024 = 1.284,02 brut; − 16% = 1.078,58; comisionul de 1% (10,79) trece de 1 euro → 5,34 lei
        self.assertEqual(u.in_cont(Decimal("1.284024"), 1000, 2026, Decimal("5.34")), Decimal("1073.24"))

    def test_in_cont_comisionul_minim(self):
        # 10 × 0,5 = 5 brut; − 16% = 4,20; 1% = 0,042 < 0,2 euro = 1 leu → 3,20
        self.assertEqual(u.in_cont(Decimal("0.5"), 10, 2026, Decimal("5")), Decimal("3.20"))

    def test_impozitul_unui_an_necunoscut_e_ultimul(self):
        self.assertEqual(u.impozit(2031), Decimal("0.16"))
        self.assertEqual(u.impozit(2024), Decimal("0.08"))


class Text(unittest.TestCase):
    def test_bloc(self):
        r = u.bloc("SFG", "în cont (100 acțiuni)",
                   [u.Aprobat("SFG", date(2026, 11, 12), date(2026, 12, 7), Decimal("0.932"), 2025)],
                   [u.Estimat(date(2027, 5, 18), Decimal("1.06"), date(2026, 5, 18), 3, 3)],
                   [u.Adunare(date(2027, 4, 22), "AGA Ordinara Anuala 2027", "calendar financiar")],
                   [u.ZiEx(date(2026, 5, 18), date(2026, 5, 18), Decimal("0.05"), Decimal("-0.04"))], [],
                   (date(2026, 11, 6), Decimal("15.2")), Calendar(), 100, Decimal("5"))
        self.assertEqual(r[0], "SFG — în cont (100 acțiuni)")
        self.assertIn("data ex 12.11.2026 (cumperi cel târziu pe 11.11.2026), plata 07.12.2026", r[1])
        self.assertIn("0,932 lei brut pe acțiune (6,1% din închiderea de 06.11.2026)", r[1])
        self.assertIn("în cont ~77,29 lei", r[1])                      # 93,2 × 0,84 = 78,29; − 1 leu (0,2 euro)
        self.assertIn("poate aluneca: ~18.05.2027", r[2])
        self.assertIn("plată pe atunci în 3 din 3 ani", r[2])
        self.assertIn("22.04.2027, AGA Ordinara Anuala 2027", r[3])
        self.assertEqual(r[4], "  în ziua ex, o singură dată măsurată, 18.05.2026: prețul −4,0%, dividendul 5,0% din preț")

    def test_fara_nimic(self):
        r = u.bloc("M", "din BET (2.62%)", [], [], [], [], [], None, Calendar())
        self.assertEqual(r[1], "  niciun dividend aprobat și nicio plată în ultimele 12 luni")


class Cont(unittest.TestCase):
    def test_din_cont_fara_fidelis_si_cash(self):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "p.json"
            cale.write_text('{"holdings": [{"symbol": "R2709A", "quantity": 5, "type": "ASSET"},'
                            '{"symbol": "RON", "quantity": 12.5, "type": "CASH"},'
                            '{"symbol": "TVBETETF", "quantity": 30, "type": "ASSET"},'
                            '{"symbol": "SNP", "quantity": 1000, "type": "ASSET"}]}', encoding="utf-8")
            self.assertEqual(u.din_cont(cale), {"TVBETETF": 30, "SNP": 1000})


class Istoric(unittest.TestCase):
    def test_doua_plati_noi_cu_aceeasi_data_ex_intra_amandoua(self):
        veche = Plata("CBC", date(2013, 5, 6), Decimal("0.4"), 2012)
        noi = [Plata("CBC", date(2014, 5, 5), Decimal("0.3"), 2013), Plata("CBC", date(2014, 5, 5), Decimal("0.2"), 2012)]
        istoric = {"CBC": [veche]}
        u.completeaza(istoric, [veche] + noi + [Plata("NOU", date(2014, 6, 2), Decimal(1), 2013)])
        self.assertEqual(istoric["CBC"], [veche] + noi)
        self.assertEqual(len(istoric["NOU"]), 1)


class Rulare(unittest.TestCase):
    def test_main_fara_portofoliu_pe_pagini_sintetice(self):
        cerute = []
        def deschide(adresa):
            cerute.append(adresa)
            return INFO if "InfoDividend" in adresa else TITLU
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as d, redirect_stdout(out):
            self.assertEqual(u.main(["--portofoliu", str(Path(d) / "lipsa.json")], deschide, AZI, pauza=0), 0)
        text = out.getvalue()
        self.assertIn("numai cele 20 din BET", text)
        self.assertEqual(len(cerute), 21)
        self.assertIn("TLV — din BET", text)
        self.assertIn("22.04.2027, AGA Ordinara Anuala 2027", text)


if __name__ == "__main__":
    unittest.main()
