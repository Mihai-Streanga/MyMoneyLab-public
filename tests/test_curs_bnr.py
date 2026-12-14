"""Zona 10: cursurile BNR.

Fișierele sintetice de aici sunt făcute anume: câte unul pe fiecare ramură de eroare a citirii.
Datele reale (`date/piata/bnr/`) se verifică față de bnr.ro: valorile din `DateleReale` sunt citite,
pe 2 noiembrie 2026, din alt fișier BNR decât cel anual, `curs.bnr.ro/nbrfxrates10days.xml`.
Calendarul e cel real: 30.10.2026 e vineri, 2.11.2026 e luni.
"""
import dataclasses
import tempfile
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import costuri, curs_bnr
from mymoneylab.costuri import BAZA_CU_DOBANDA, rotunjeste
from mymoneylab.curs_bnr import DIFERIT, IN_ZIUA, LIPSA, POTRIVIT, ZIUA_PRECEDENTA

NS = "https://www.bnr.ro/xsd"


def xml(publicat, zile, ns=NS):
    """zile: {"2026-10-30": {"EUR": "5.3426", "HUF": ("1.4602", 100)}}"""
    cuburi = []
    for zi, cursuri in zile.items():
        rate = []
        for moneda, v in cursuri.items():
            if isinstance(v, tuple):
                rate.append(f'<Rate currency="{moneda}" multiplier="{v[1]}">{v[0]}</Rate>')
            else:
                rate.append(f'<Rate currency="{moneda}">{v}</Rate>')
        cuburi.append(f'<Cube date="{zi}">{"".join(rate)}</Cube>')
    return (f'<?xml version="1.0" encoding="utf-8"?><DataSet xmlns="{ns}"><Header>'
            f'<PublishingDate>{publicat}</PublishingDate></Header><Body>{"".join(cuburi)}</Body></DataSet>')


AN_2025 = xml("2025-12-31", {"2025-12-30": {"EUR": "5.0970"}, "2025-12-31": {"EUR": "5.0985"}})
AN_2026 = xml("2026-11-02", {"2026-01-05": {"EUR": "5.0905"},
                             "2026-10-29": {"EUR": "5.3449"},
                             "2026-10-30": {"EUR": "5.3426", "HUF": ("1.4602", 100)},
                             "2026-11-02": {"EUR": "5.3403"}})
PANA_VINERI = xml("2026-10-30", {"2026-10-29": {"EUR": "5.3449"}, "2026-10-30": {"EUR": "5.3426"}})


def cursuri(*texte):
    return curs_bnr.Cursuri([curs_bnr.citeste(t, f"proba{i}") for i, t in enumerate(texte)])


class Citirea(unittest.TestCase):

    def test_cursul_la_100_se_imparte(self):
        f = curs_bnr.citeste(AN_2026)
        self.assertEqual(f.zile[date(2026, 10, 30)]["HUF"], D("0.014602"))

    def test_spatiul_de_nume_vechi_se_citeste_la_fel(self):
        vechi = xml("2025-12-31", {"2025-12-31": {"EUR": "5.0985"}}, ns="http://www.bnr.ro/xsd")
        self.assertEqual(curs_bnr.citeste(vechi).zile[date(2025, 12, 31)]["EUR"], D("5.0985"))

    def test_fisierele_stricate_se_opresc_cu_sursa_numita(self):
        stricate = {
            "nu e XML": "<DataSet>",
            "antetul n-are PublishingDate": AN_2026.replace("PublishingDate", "Altceva"),
            "lipsește Cube": xml("2026-11-02", {}),
            "nu e număr": AN_2026.replace("5.3403", "5,3403"),
            "de două ori": AN_2026.replace("2026-10-29", "2026-10-30"),
            "nu e un fișier anual": AN_2026.replace("2026-01-05", "2025-12-31"),
            "nu e o dată": AN_2026.replace("2026-10-29", "29.10.2026"),
        }
        for mesaj, text in stricate.items():
            with self.subTest(mesaj), self.assertRaisesRegex(ValueError, f"stricat.xml: .*{mesaj}"):
                curs_bnr.citeste(text, "stricat.xml")

    def test_fisierul_neschimbat_nu_se_reciteste_cel_schimbat_da(self):
        # cererea autorului (15.11.2026): manualul se deschidea în 6–7 s, cu fișierele BNR recitite la fiecare acțiune
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "nbrfxrates2026.xml"
            cale.write_text(PANA_VINERI, encoding="utf-8")
            intai = curs_bnr.incarca(d)
            citite = []
            original = curs_bnr.citeste
            curs_bnr.citeste = lambda *a: citite.append(a) or original(*a)
            try:
                a_doua = curs_bnr.incarca(d)
                self.assertEqual(citite, [])
                self.assertEqual(a_doua.zile, intai.zile)
                cale.write_text(AN_2026, encoding="utf-8")       # descărcarea nouă: alt conținut, altă mărime
                a_treia = curs_bnr.incarca(d)
            finally:
                curs_bnr.citeste = original
            self.assertEqual(len(citite), 1)
            self.assertIn(date(2026, 11, 2), a_treia.zile)

    def test_acelasi_an_in_doua_fisiere_se_opreste(self):
        with self.assertRaisesRegex(ValueError, "anul 2026 e în două fișiere"):
            cursuri(AN_2026, PANA_VINERI)


class Regulile(unittest.TestCase):
    """Datoria 4 rămâne deschisă: ambele reguli, alese de apelant."""

    def setUp(self):
        self.c = cursuri(AN_2025, AN_2026)

    def curs(self, zi, regula, moneda="EUR"):
        return self.c.curs(moneda, date.fromisoformat(zi), regula)

    def test_in_ziua_o_zi_cu_publicare(self):
        k = self.curs("2026-11-02", IN_ZIUA)
        self.assertEqual((k.valoare, k.publicat), (D("5.3403"), date(2026, 11, 2)))

    def test_in_ziua_sambata_ia_vinerea(self):
        self.assertEqual(self.curs("2026-10-31", IN_ZIUA).publicat, date(2026, 10, 30))

    def test_ziua_precedenta_lunea_ia_vinerea(self):
        k = self.curs("2026-11-02", ZIUA_PRECEDENTA)
        self.assertEqual((k.valoare, k.publicat), (D("5.3426"), date(2026, 10, 30)))

    def test_ziua_precedenta_marti_ia_lunea_deja_publicata(self):
        self.assertEqual(self.curs("2026-11-03", ZIUA_PRECEDENTA).publicat, date(2026, 11, 2))

    def test_ziua_neacoperita_cere_descarcarea(self):
        with self.assertRaisesRegex(ValueError, "se opresc la 2026-11-02.*se descarcă anul 2026"):
            self.curs("2026-11-03", IN_ZIUA)

    def test_weekendul_de_dupa_antet_e_acoperit(self):
        c = cursuri(PANA_VINERI)
        self.assertEqual(c.curs("EUR", date(2026, 11, 1), IN_ZIUA).publicat, date(2026, 10, 30))
        self.assertEqual(c.curs("EUR", date(2026, 11, 2), ZIUA_PRECEDENTA).publicat, date(2026, 10, 30))
        with self.assertRaisesRegex(ValueError, "se opresc la 2026-11-01"):
            c.curs("EUR", date(2026, 11, 2), IN_ZIUA)

    def test_antetul_de_azi_fara_cursul_zilei_nu_acopera_ziua(self):
        # descărcat luni dimineață: antetul e ziua descărcării, ultimul curs e vinerea (16.11.2026, real)
        c = cursuri(xml("2026-11-02", {"2026-10-29": {"EUR": "5.3449"}, "2026-10-30": {"EUR": "5.3426"}}))
        self.assertEqual(c.acoperit[2026], date(2026, 11, 1))
        self.assertEqual(c.curs("EUR", date(2026, 11, 2), ZIUA_PRECEDENTA).publicat, date(2026, 10, 30))
        with self.assertRaisesRegex(ValueError, "se opresc la 2026-11-01"):
            c.curs("EUR", date(2026, 11, 2), IN_ZIUA)

    def test_trecerea_de_an_ia_ultimul_curs_din_anul_complet(self):
        k = self.curs("2026-01-05", ZIUA_PRECEDENTA)
        self.assertEqual((k.valoare, k.publicat), (D("5.0985"), date(2025, 12, 31)))

    def test_trecerea_de_an_fara_anul_precedent_cere_descarcarea(self):
        with self.assertRaisesRegex(ValueError, "se descarcă anul 2025"):
            cursuri(AN_2026).curs("EUR", date(2026, 1, 5), ZIUA_PRECEDENTA)

    def test_un_an_lipsa_nu_ia_tacut_cursul_altui_an(self):
        with self.assertRaisesRegex(ValueError, "cursurile pe 2024 lipsesc"):
            self.curs("2024-06-03", IN_ZIUA)

    def test_moneda_nepublicata_in_ziua_aceea(self):
        with self.assertRaisesRegex(ValueError, "HUF pe 2026-11-02"):
            self.curs("2026-11-02", IN_ZIUA, "HUF")

    def test_regula_necunoscuta(self):
        with self.assertRaisesRegex(ValueError, "regula necunoscută"):
            self.curs("2026-11-02", "ieri")


class Verificarea(unittest.TestCase):
    """Verdictul cu trei stări și descărcarea care nu suprascrie ce nu se regăsește."""

    def test_trei_stari(self):
        vechi = curs_bnr.citeste(PANA_VINERI)
        nou = curs_bnr.citeste(xml("2026-11-02", {"2026-10-30": {"EUR": "5.3427"}}))
        verdict = curs_bnr.verifica(vechi, nou)
        self.assertEqual(verdict, {(date(2026, 10, 29), "EUR"): LIPSA,
                                   (date(2026, 10, 30), "EUR"): DIFERIT})
        self.assertEqual(set(curs_bnr.verifica(vechi, curs_bnr.citeste(AN_2026)).values()), {POTRIVIT})

    def test_descarcarea_scrie_numai_ce_pastreaza_trecutul(self):
        with tempfile.TemporaryDirectory() as d:
            aduce = lambda text: (lambda url: text.encode("utf-8"))
            curs_bnr.descarca(2026, d, aduce(PANA_VINERI))
            _, verdict = curs_bnr.descarca(2026, d, aduce(AN_2026))
            self.assertEqual(set(verdict.values()), {POTRIVIT})
            tinta = Path(d, "nbrfxrates2026.xml")
            self.assertEqual(tinta.read_text(encoding="utf-8"), AN_2026)

            schimbat = AN_2026.replace("5.3426", "5.3427")
            with self.assertRaisesRegex(ValueError, "2026-10-30 EUR: diferit.*neschimbat"):
                curs_bnr.descarca(2026, d, aduce(schimbat))
            self.assertEqual(tinta.read_text(encoding="utf-8"), AN_2026)
            self.assertEqual(Path(d, "tmp-nbrfxrates2026.xml").read_text(encoding="utf-8"), schimbat)


class DateleReale(unittest.TestCase):
    """`date/piata/bnr/`, față de `curs.bnr.ro/nbrfxrates10days.xml`, citit pe 2 noiembrie 2026."""

    @classmethod
    def setUpClass(cls):
        cls.c = curs_bnr.incarca()

    def test_fata_de_bnr(self):
        for zi, regula, valoare, publicat in [
            ("2026-11-02", IN_ZIUA, "5.3403", "2026-11-02"),
            ("2026-11-02", ZIUA_PRECEDENTA, "5.3426", "2026-10-30"),
            ("2026-10-29", IN_ZIUA, "5.3449", "2026-10-29"),
        ]:
            with self.subTest(zi=zi, regula=regula):
                k = self.c.curs("EUR", date.fromisoformat(zi), regula)
                self.assertEqual((k.valoare, k.publicat), (D(valoare), date.fromisoformat(publicat)))
        self.assertEqual(self.c.curs("HUF", date(2026, 11, 2), IN_ZIUA).valoare, D("1.4645") / 100)

    def test_fixul_de_0_3_euro_din_profitul_platformei(self):
        """Profitul din portofoliu, −2,01 lei pe ordinul de probă, se potrivește cu 0,3 euro la
        cursul din 2.11.2026 (ghidul ordinului Fidelis); consistență cu zona 1."""
        k = self.c.curs("EUR", date(2026, 11, 2), IN_ZIUA)
        vechi = dataclasses.replace(costuri.incarca_profiluri()["fidelis_din_2025"], fix_eur=D("0.3"))  # sintetic
        o = costuri.vanzare(vechi, 2, D("98.00"), dobanda=D("5.14452"), baza=BAZA_CU_DOBANDA,
                            curs=k.valoare)
        self.assertEqual(rotunjeste(o.fix, 2), D("1.60"))


if __name__ == "__main__":
    unittest.main()
