"""Lista emisiunilor ținută la zi de pe bvb.ro: cele noi intră, cele scadente ies din descărcare."""
import json
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path

from mymoneylab import descarca_bvb, emisiuni, emisiuni_bvb

ANTET = "".join(f"<th>{c}</th>" for c in emisiuni_bvb.ANTET_LISTA)


def rand(isin, societate="MINISTERUL  FINANTELOR", moneda="RON", tip="Titluri de stat"):
    c = (f'<a href="?s={isin[:6]}">{isin}</a>', societate, "98,0000", "-0,41", "02.11.2026 10:04", "7,1500",
         moneda, "14.10.2030", tip)
    return "<tr>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>"


def lista(*randuri):
    return f"<table><thead><tr>{ANTET}</tr></thead><tbody>{''.join(randuri)}</tbody></table>"


def pagina(cupon="7,1500%", moneda="RON"):
    campuri = (("Cupon curent", cupon), ("Randament (YTM)*", "7,60%"), ("Instrumente emise", "633.180"),
               ("Valoare Nominala", "100,0000"), ("Data start tranzactionare", "15.11.2026"),
               ("Data maturitatii", "14.11.2028"), ("Moneda de emisiune", moneda))
    return ('<input type="hidden" name="__VIEWSTATE" id="__VIEWSTATE" value="v" />'
            '<input type="submit" name="ctl00$body$IFTC$x" value="Detalii instrument" />'
            "<h2>Informatii emisiune</h2><table>"
            + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in campuri) + "</table>")


def cupoane(*randuri, antet=emisiuni_bvb.ANTET_CUPOANE):
    """Tabelul „Informatii cupoane” din tabul „Detalii instrument”, în forma de pe bvb.ro (R2711A, 9.11.2026)."""
    th = "".join(f'<th class="text-right datesp" scope="col">{c}</th>' for c in antet)
    tr = "".join("<tr>" + "".join(f'<td class="text-right">{c}</td>' for c in r) + "</tr>" for r in randuri)
    return (f'<h2 class="styled"><b>Informatii cupoane</b></h2><table class="table" id="gridCoupons"><thead><tr>{th}'
            f"</tr></thead><tbody>{tr}</tbody></table>")


CUPOANE_R2811B = cupoane(("1", "7,1500%", "14.11.2026", "05.11.2027", "14.11.2027"),
                         ("2", "7,1500%", "14.11.2027", "03.11.2028", "14.11.2028"))


class Lista(unittest.TestCase):
    def test_numai_fidelis_in_lei(self):
        p = lista(rand("R2706AROROPQC7AIC0"), rand("R2706AEROGWSAJ4MI93", moneda="EUR"),
                  rand("R2811AEROIBDNOE8N78", moneda="EUR"), rand("RBRO27ROABC", "MUNICIPIUL BUCURESTI",
                                                                   tip="Obligatiuni municipale"))
        self.assertEqual(emisiuni_bvb.din_lista(p), {"R2706A"})
        self.assertEqual(emisiuni_bvb.din_lista(p, "EUR"), {"R2706AE", "R2811AE"})

    def test_pagina_in_euro(self):
        self.assertEqual(emisiuni_bvb.din_pagina(pagina(moneda="EUR"), "R2811BE", "EUR")["moneda"], "EUR")
        with self.assertRaises(ValueError):
            emisiuni_bvb.din_pagina(pagina(), "R2811B", "EUR")

    def test_alt_antet_opreste(self):
        with self.assertRaises(ValueError):
            emisiuni_bvb.din_lista(lista(rand("R2706AROROPQC7AIC0")).replace("Tip", "Fel"))


class Pagina(unittest.TestCase):
    def test_intrarea(self):
        self.assertEqual(emisiuni_bvb.din_pagina(pagina(), "R2811B"),
                         {"simbol": "R2811B", "cupon": "7.1500", "listare": "2026-11-15", "scadenta": "2028-11-14",
                          "emise": 633180, "nominal": "100.0000", "moneda": "RON"})

    def test_forma_noua_sau_euro_opresc(self):
        for p in (pagina(cupon="7,15%"), pagina(moneda="EUR"), pagina().replace("Informatii", "Date")):
            with self.subTest(p[:40]), self.assertRaises(ValueError):
                emisiuni_bvb.din_pagina(p, "X")


class Referintele(unittest.TestCase):
    def citeste(self, tab):
        return emisiuni_bvb.referinte(lambda adresa, date_: tab, "x", pagina(), "R2811B")

    def test_din_tabelul_cupoanelor(self):
        self.assertEqual(self.citeste(CUPOANE_R2811B), ["2027-11-05", "2028-11-03"])

    def test_forma_noua_opreste(self):
        for tab in (cupoane(("1", "7,1500%", "14.11.2026", "05.11.2027", "14.11.2027"), antet=("Nr.", "Rata")),
                    cupoane(),                                                         # fără niciun cupon
                    cupoane(("1", "7,1500%", "14.11.2026", "15.11.2027", "14.11.2027")),   # referința după cupon
                    CUPOANE_R2811B.replace("gridCoupons", "altTabel")):
            with self.subTest(tab[-120:]), self.assertRaises(ValueError):
                self.citeste(tab)
        with self.assertRaisesRegex(ValueError, "Detalii instrument"):
            emisiuni_bvb.referinte(lambda a, d: CUPOANE_R2811B, "x", pagina().replace("Detalii", "Alt"), "R2811B")


class Reimprospatarea(unittest.TestCase):
    def test_adauga_numai_cele_noi_fara_rescriere(self):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "emisiuni.json"
            fara = json.loads(emisiuni.FISIER.read_text(encoding="utf-8"))   # fără R2811B, listată între timp
            fara["emisiuni"] = [e for e in fara["emisiuni"] if e["simbol"] != "R2811B"]
            fara["referinte"]["zile"].pop("R2811B", None)
            cale.write_text(json.dumps(fara, ensure_ascii=False, indent=1), encoding="utf-8")
            vechi = cale.read_text(encoding="utf-8")
            pag = lista(*(rand(s + "RO0000") for s in emisiuni.incarca()), rand("R2811BRO0000"))
            deschide = lambda adresa, date_: (pag if adresa == emisiuni_bvb.LISTA else CUPOANE_R2811B if date_
                                              else pagina())
            noi = emisiuni_bvb.reimprospateaza(deschide, descarca_bvb.ADRESA, cale, date(2026, 11, 16))
            self.assertEqual(noi, ["R2811B"])
            continut = json.loads(cale.read_text(encoding="utf-8"))
            self.assertEqual(continut["emisiuni"][:-1], json.loads(vechi)["emisiuni"])
            self.assertEqual(continut["emisiuni"][-1]["citit"], "2026-11-16")
            self.assertEqual(continut["referinte"]["zile"]["R2811B"], ["2027-11-05", "2028-11-03"])
            self.assertEqual({s: z for s, z in continut["referinte"]["zile"].items() if s != "R2811B"},
                             json.loads(vechi)["referinte"]["zile"])
            l = emisiuni.incarca(cale)
            self.assertIn("R2811B", emisiuni.din_2025(l))
            # a doua rulare nu mai adaugă nimic și nu atinge fișierul
            dupa = cale.read_text(encoding="utf-8")
            self.assertEqual(emisiuni_bvb.reimprospateaza(deschide, descarca_bvb.ADRESA, cale), [])
            self.assertEqual(cale.read_text(encoding="utf-8"), dupa)

    def test_in_euro_fisier_nou_si_referinte_numai_din_2025(self):
        """Datoria 21: fișierul monedei se face la prima citire; emisiunea din 2023 intră ca listă, fără referințe."""
        veche = pagina(moneda="EUR").replace("15.11.2026", "21.12.2023").replace("14.11.2028", "20.12.2026")
        pag = lista(rand("R2811BRO0000"), rand("R2811BEROIBDNOE8N78", moneda="EUR"),
                    rand("R2612AEROUFKA4GGAZ1", moneda="EUR"))
        cerute = []

        def deschide(adresa, date_):
            cerute.append((adresa, bool(date_)))
            if adresa == emisiuni_bvb.LISTA:
                return pag
            return CUPOANE_R2811B if date_ else veche if "R2612AE" in adresa else pagina(moneda="EUR")

        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "emisiuni_eur.json"
            noi = emisiuni_bvb.reimprospateaza(deschide, descarca_bvb.ADRESA, cale, date(2026, 11, 16), "EUR")
            self.assertEqual(noi, ["R2612AE", "R2811BE"])
            continut = json.loads(cale.read_text(encoding="utf-8"))
            self.assertEqual([e["moneda"] for e in continut["emisiuni"]], ["EUR", "EUR"])
            self.assertEqual(list(continut["referinte"]["zile"]), ["R2811BE"])
            self.assertNotIn((descarca_bvb.ADRESA.format(simbol="R2612AE"), True), cerute)
            l = emisiuni.incarca(cale)
            self.assertEqual(list(l), ["R2811BE"])
            self.assertEqual(emisiuni.din_2025(l), {})                  # implicit, numai lei
            self.assertEqual(list(emisiuni.din_2025(l, "EUR")), ["R2811BE"])

    def test_euro_nu_intra_in_lista_in_lei(self):
        self.assertFalse([s for s in emisiuni.incarca() if s.endswith("E")])
        eur = emisiuni.incarca(emisiuni.FISIER_EUR)
        self.assertEqual(len(emisiuni.din_2025(eur, "EUR")), 63)          # 11.11.2026, 75 pe pagină, 12 dinainte
        self.assertTrue(all(l.moneda == "EUR" and l.emisiune.referinte for l in eur.values()))

    def test_descarcarea_lasa_deoparte_cele_nelistate_si_scadente(self):
        lista_ = emisiuni.incarca()
        t = emisiuni_bvb.tranzactionabile(lista_, date(2026, 11, 2))
        self.assertIn("R2706A", t)                                   # scadentă 19.06.2027
        self.assertNotIn("R2706A", emisiuni_bvb.tranzactionabile(lista_, date(2027, 6, 20)))
        self.assertNotIn("R3010A", emisiuni_bvb.tranzactionabile(lista_, date(2026, 10, 14)))  # listată 15.10
        self.assertEqual(len(t), sum(l.listare <= date(2026, 11, 2) for l in lista_.values()))


if __name__ == "__main__":
    unittest.main()
