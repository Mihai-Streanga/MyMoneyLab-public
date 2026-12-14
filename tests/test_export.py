"""Exportul ca fișier: fiecare celulă din .xlsx, refăcută ca text după formatul ei, e textul din raport; PDF-ul,
tipărit de browser, fără fișiere rămase; descărcarea prin server, cu numele fișierului. Nu acoperă: cum arată
fișierul în Excel (probat de mână prin COM, 3 nov. 2026: numerele cu zecimalele lor, zilele text) și în PDF (văzut
pe imaginea paginii)."""
import os
import re
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import date
from decimal import Decimal as D
from io import BytesIO
from xml.etree import ElementTree as ET

from mymoneylab import export, pagina, raport

ZI = date(2026, 11, 2)
_S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def foaia(b: bytes) -> dict:
    """{(rând, coloană): textul pe care îl arată celula}, refăcut din valoare și format, independent de `export`."""
    with zipfile.ZipFile(BytesIO(b)) as z:
        stricat = z.testzip()
        assert stricat is None, stricat
        stil = ET.fromstring(z.read("xl/styles.xml"))
        formate = {int(f.get("numFmtId")): f.get("formatCode") for f in stil.iter(_S + "numFmt")}
        xf = [int(x.get("numFmtId")) for x in stil.find(_S + "cellXfs")]
        rez = {}
        for c in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(_S + "c"):
            m = re.fullmatch(r"([A-Z]+)(\d+)", c.get("r"))
            col = sum((ord(ch) - 64) * 26 ** i for i, ch in enumerate(reversed(m.group(1)))) - 1
            if c.get("t") == "inlineStr":
                rez[(int(m.group(2)), col)] = "".join(t.text or "" for t in c.iter(_S + "t"))
                continue
            if c.find(_S + "v") is None:      # celulă goală, numai cu margine (tabelele, 18.11.2026)
                continue
            f = formate.get(xf[int(c.get("s", 0))], "0")
            v = D(c.find(_S + "v").text)
            sectiuni = f.split(";")       # Excel: pozitiv; negativ; zero; fiecare cu textul lui între ghilimele
            litere = [re.fullmatch(r'(?:"([^"]*)")?([^"]*?)(?:"([^"]*)")?', s).groups() for s in sectiuni]
            baza = litere[0][1].lstrip("+")
            procent = baza.endswith("%")
            zec = len(baza.split(".")[1].rstrip("%")) if "." in baza else 0
            x = v * 100 if procent else v
            mii = "," if baza.startswith("#,##") else ""
            t = (f"{abs(x):{mii}.{zec}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
                 + ("%" if procent else ""))
            k = 0 if x > 0 or len(sectiuni) == 1 else 1 if x < 0 else 2
            inainte, sectiune, dupa = litere[k]
            semn = "−" if sectiune.startswith("-") or x < 0 else "+" if sectiune.startswith("+") else ""
            rez[(int(m.group(2)), col)] = (inainte or "") + semn + t + (dupa or "")
        return rez


def asteptat(randuri) -> dict:
    return {(i, j): t for i, r in enumerate(randuri, 1) for j, t in enumerate(r.celule) if t != ""}


class Numerele(unittest.TestCase):
    def test_formele(self):
        self.assertEqual(export.numar("98,2050"), (D("98.2050"), "0.0000"))
        self.assertEqual(export.numar("+0,780"), (D("0.780"), "+0.000;-0.000;+0.000"))
        self.assertEqual(export.numar("−0,00"), (D("0.00"), "0.00;-0.00;-0.00"))
        self.assertEqual(export.numar("−0,27"), (D("-0.27"), "0.00"))
        self.assertEqual(export.numar("82%"), (D("0.82"), "0%"))
        self.assertEqual(export.numar("11.984,34"), (D("11984.34"), "#,##0.00"))
        self.assertEqual(export.numar("130"), (D("130"), "0"))
        for text in ("29.10", "10.26", "17.09.2027", "2027-09-17", "R3202A", "+1 p.", "Σ", ""):
            self.assertIsNone(export.numar(text), text)

    def test_numerele_incadrate(self):
        """Macheta 4 în Excel: completarea e tot număr, cu paranteza și unitatea în format."""
        self.assertEqual(export.numar("(206,48 lei)"), (D("206.48"), '"("0.00" lei)"'))
        self.assertEqual(export.numar("(+12,34 lei)"),
                         (D("12.34"), '"("+0.00" lei)";"("-0.00" lei)";"("+0.00" lei)"'))
        self.assertEqual(export.numar("(−9,99 lei)"), (D("-9.99"), '"("0.00" lei)";"("-0.00" lei)"'))
        self.assertEqual(export.numar("2 titluri"), (D("2"), '0" titluri"'))
        self.assertEqual(export.numar("× 100,1003"), (D("100.1003"), '"× "0.0000'))
        self.assertEqual(export.numar("· 45%"), (D("0.45"), '"· "0%'))
        self.assertEqual(export.numar("(6,80%)"), (D("0.0680"), '"("0.00%")"'))
        for text in ("(206,48", "206,48)", "(azi, 14:32)", "· atins 10:32", "(29.10)", "lei"):
            self.assertIsNone(export.numar(text), text)

    def test_semnele_bidului_raman_numar(self):
        """„‹” și „*” lângă bid intră în format: celula rămâne număr, aliniată la dreapta (autorul, 18.11.2026)."""
        self.assertEqual(export.numar("9,7700‹"), (D("9.7700"), '0.0000"‹"'))
        self.assertEqual(export.numar("0,5730*"), (D("0.5730"), '0.0000"*"'))

    def test_fisa_nu_lateste_coloanele_tabelului(self):
        """Fișa de deasupra: eticheta aldin, cifra număr, explicația text; numai cifra intră în lățimi."""
        explicatie = "deschise −326,03 · încheiate +19,56, o explicație lungă"
        _, rr = export.tabele("x", "Titlu", [("", ["SIMBOL", "CANT.", "PREȚ"], [["BRD", "100", "32,1568"]])], ["f"],
                              [["P/L CONT", "−306,47 lei", explicatie]])
        self.assertEqual([r.fel for r in rr[:2]], ["titlu", "fisa"])
        b = export.xlsx("x", rr)
        self.assertEqual(foaia(b), asteptat(rr))
        with zipfile.ZipFile(BytesIO(b)) as z:
            foaie = z.read("xl/worksheets/sheet1.xml").decode()
        latimi = [float(w) for w in re.findall(r'width="([^"]+)"', foaie)]
        self.assertLess(max(latimi), len(explicatie))

    def test_tabelele_au_margini(self):
        """Autorul, 18.11.2026: „unde e tabel pune margini”: capul, rândurile și celulele goale din tabel au margine;
        titlul, fișa și formulele, nu."""
        _, rr = export.tabele("x", "Titlu", [("", ["SIMBOL", "CANT.", "PREȚ"], [["BRD", "", "32,1568"]])], ["f"],
                              [["CASH", "10,00 lei", "liber"]])
        with zipfile.ZipFile(BytesIO(export.xlsx("x", rr))) as z:
            foaie = z.read("xl/worksheets/sheet1.xml").decode()
            stil = ET.fromstring(z.read("xl/styles.xml"))
        cu_margini = {i for i, x in enumerate(stil.find(_S + "cellXfs")) if x.get("borderId") == "1"}
        celule = {c: int(s) for c, s in re.findall(r'<c r="([A-Z]+\d+)"[^>]*? s="(\d+)"', foaie)}
        n = [r.fel for r in rr].index("cap") + 1
        for c in ("A", "B", "C"):
            self.assertIn(celule[f"{c}{n}"], cu_margini, f"{c}{n}")             # capul
            self.assertIn(celule[f"{c}{n + 1}"], cu_margini, f"{c}{n + 1}")     # rândul, și B goală
        for c in ("A1", "A2", "B2", f"A{len(rr)}"):                              # titlul, fișa, formula
            self.assertNotIn(celule[c], cu_margini, c)

    def test_capul_grupat_si_o_cifra_pe_celula(self):
        grupuri = (("Emisiunea", ("simbol", "titluri")), ("Cumpărarea", ("net (brut)", "profit net")),
                   ("", ("locul",)))
        randuri = [["R1", "2", "98,20 (100,10)", "+0,50% (+1,00 lei)", "3"], ["R2", "1", "97,00", "—", "—"]]
        _, rr = export.tabele_grupate("x", "Titlu", [("cash", "10,00 lei", "")], [("Sec", grupuri, randuri)], ["f"],
                                      {"profit net": "(lei)"})
        grup, = [r for r in rr if r.fel == "grup"]
        cap = rr[rr.index(grup) + 1]
        self.assertEqual(cap.celule, ("simbol", "titluri", "net", "(brut)", "profit net", "(lei)", "locul"))
        self.assertEqual(grup.celule, ("Emisiunea", "", "Cumpărarea", "", "", "", ""))
        self.assertEqual(grup.uneste, ((0, 1), (2, 5)))
        date_ = rr[rr.index(cap) + 1:rr.index(cap) + 3]
        self.assertEqual([r.celule for r in date_], [("R1", "2", "98,20", "(100,10)", "+0,50%", "(+1,00 lei)", "3"),
                                                     ("R2", "1", "97,00", "", "—", "", "—")])
        b = export.xlsx("x", rr)
        self.assertEqual(foaia(b), asteptat(rr))
        with zipfile.ZipFile(BytesIO(b)) as z:
            foaie = z.read("xl/worksheets/sheet1.xml").decode()
        n = rr.index(grup) + 1
        self.assertIn(f'<mergeCells count="2"><mergeCell ref="A{n}:B{n}"/><mergeCell ref="C{n}:F{n}"/></mergeCells>',
                      foaie)

    def test_liniile_textului(self):
        rr = export.randuri_text(["Titlu.", "", "1. Prețul: 98,2050 lei.", "   Prețul brut: 103,3495.",
                                  "     18.02.2027  0,2904      7,25", "       mai adânc"])
        self.assertEqual([(r.celule, r.fel, r.indent) for r in rr],
                         [(("Titlu.",), "", 0), (("",), "", 0), (("1. Prețul: 98,2050 lei.",), "sec", 0),
                          (("Prețul brut: 103,3495.",), "", 1), (("", "18.02.2027", "0,2904", "7,25"), "", 0),
                          (("mai adânc",), "", 2)])

    def test_inapoi_din_fisier_pe_sintetice(self):
        rr = [export.Rand(("Titlu",), "titlu"), export.Rand(("a", "b"), "cap"),
              export.Rand(("1", "98,2050", "+0,780", "−0,27", "+0,00", "−0,00", "82%", "29.10", "x & <y>"))]
        self.assertEqual(foaia(export.xlsx("probă", rr)), asteptat(rr))


class PeDateleReale(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zi, cls.rez = raport.rapoarte(ZI)

    def test_emisiunea(self):
        r = next(r for r in self.rez if r.simbol == "R3202A")
        nume, rr = export.emisiune(r)
        self.assertEqual(nume, "R3202A")
        self.assertEqual(foaia(export.xlsx(nume, rr)), asteptat(rr))
        linii = [x for x in raport.text(r) if x]
        refacute = ["  ".join(c for c in rd.celule if c) for rd in rr if any(rd.celule)]
        self.assertEqual([re.sub(r"\s{2,}", "  ", x.strip()) for x in linii], refacute)

    def test_toate(self):
        nume, rr = export.toate(self.zi, self.rez)
        self.assertEqual(foaia(export.xlsx(nume, rr)), asteptat(rr))
        randuri, _ = raport.randuri_tabel(self.rez)
        self.assertEqual([r.celule[1:] for r in rr[2:2 + len(randuri)]], [tuple(c) for _, c in randuri])


@unittest.skipUnless(os.name == "nt" and pagina.browserul(), "Chrome sau Edge")
class Pdf(unittest.TestCase):
    def test_tipareste_si_sterge(self):
        inainte = {p.name for p in os.scandir(tempfile.gettempdir()) if p.name.startswith("tmp-mymoneylab-pdf-")}
        b = export.pdf("<!doctype html><meta charset=utf-8><p>Prețul: 98,2050 lei</p>", pagina.browserul())
        self.assertTrue(b.startswith(b"%PDF"))
        dupa = {p.name for p in os.scandir(tempfile.gettempdir()) if p.name.startswith("tmp-mymoneylab-pdf-")}
        self.assertEqual(dupa, inainte)


class Descarcarea(unittest.TestCase):
    def test_fisierul_si_erorile(self):
        cod, b, tip, nume = pagina.fisierul(f"ce=r3202a&zi={ZI}&format=xlsx")
        self.assertEqual((cod, nume), (200, f"MyMoneyLab-R3202A-{ZI}.xlsx"))
        self.assertIn("spreadsheetml", tip)
        self.assertTrue(b.startswith(b"PK"))
        cod, b, _, nume = pagina.fisierul("ce=toate&zi=2026-11-03&moment=deschidere&format=xlsx")   # legătură veche
        self.assertEqual((cod, nume), (200, "MyMoneyLab-toate-2026-11-03.xlsx"))
        self.assertEqual(pagina.fisierul("ce=toate&format=doc")[0], 400)
        self.assertEqual(pagina.fisierul("ce=R9999A&format=xlsx")[0], 404)
        self.assertEqual(pagina.fisierul("ce=toate&zi=ieri")[0], 400)

    def test_prin_server(self):
        s = pagina.server(0)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        try:
            adresa = f"http://127.0.0.1:{s.server_address[1]}"
            with urllib.request.urlopen(f"{adresa}/rapoarte/fisier?ce=toate&zi={ZI}&format=xlsx", timeout=30) as r:
                self.assertEqual(r.headers["Content-Disposition"], f'attachment; filename="MyMoneyLab-toate-{ZI}.xlsx"')
                self.assertTrue(r.read().startswith(b"PK"))
            with urllib.request.urlopen(f"{adresa}/rapoarte", timeout=30) as r:
                h = r.read().decode("utf-8")
            self.assertIn('action="/rapoarte/fisier"', h)
            self.assertIn('<option value="R3202A">', h)
        finally:
            s.shutdown()
            s.server_close()

    def test_legaturile_din_rapoarte(self):
        self.assertIn(f"/rapoarte/fisier?ce=R3202A&zi={ZI}&format=pdf", pagina.raspuns(f"simbol=R3202A&zi={ZI}")[1])


class Portofoliul(unittest.TestCase):
    """Cererea autorului (4.11.2026): „Portofoliu” ca fișier, ca celelalte rapoarte; „Citește lista”
    sus, unde se vede. Pe un portofoliu sintetic, într-un dosar temporar, nu pe cel al autorului."""

    def setUp(self):
        import json
        from pathlib import Path
        from unittest import mock
        from mymoneylab import portofoliu
        from mymoneylab.sintetic import PORTOFOLIU
        self.d = tempfile.TemporaryDirectory(prefix="tmp-portofoliu-")
        self.addCleanup(self.d.cleanup)
        fisier = Path(self.d.name) / "portofoliu.json"
        fisier.write_text(json.dumps(PORTOFOLIU), encoding="utf-8")
        for nume, val in (("FISIER", fisier), ("DESCARCARI", Path(self.d.name))):
            m = mock.patch.object(portofoliu, nume, val)
            m.start()
            self.addCleanup(m.stop)
        self.portofoliu, self.fisier = portofoliu, fisier

    def test_portofoliul_in_excel(self):
        cod, b, _, nume = pagina.fisierul("ce=portofoliu&tinta=0,3&format=xlsx")
        self.assertEqual(cod, 200)
        self.assertTrue(nume.startswith("MyMoneyLab-portofoliu-") and nume.endswith(".xlsx"))
        f = foaia(b)
        texte = set(f.values())
        self.assertNotIn("disponibil", texte)            # casetele contului au ieșit, ca de pe pagină
        for x in ("Pozițiile", "Ordinele de cumpărare deschise", "R3202A",
                  "R3201A", "Formulele:", "Emisiunea", "Cumpărarea", "Ordinul tău de vânzare", "preț net", "(brut)", "profit net", "(lei)"):
            self.assertIn(x, texte)
        p = self.portofoliu.calculeaza(self.portofoliu.incarca_complet(), D("0.3"))
        _, randuri = pagina.foaie_portofoliu(p, D("0.3"))
        self.assertEqual(f, asteptat(randuri))           # fiecare celulă arată textul din pagină, despărțit
        for r in randuri:
            if r.fel == "" and len(r.celule) > 1:
                for x in r.celule:
                    self.assertNotRegex(x, r"\d \(|\) \d", f"două cifre într-o celulă: {x}")

    def test_legaturile_sus_fara_casete_si_fara_formulare(self):
        # autorul, 18.11.2026: casetele contului ies (rămân pe prima pagină), iar „Fără API” (lipitura, lista, ordinele
        # de mână) iese cu totul; sus, lângă fișiere, „Actualizează API” și „Istoricul meu”
        h = pagina.raspuns_portofoliu("")[1]
        self.assertIn("/rapoarte/fisier?ce=portofoliu&tinta=0.3&format=xlsx", h)
        self.assertIn("/rapoarte/fisier?ce=portofoliu&tinta=0.3&format=pdf", h)
        sus = h[:h.index("<table")]
        self.assertIn("/portofoliu?api=acum", sus)
        self.assertIn('href="/istoric"', sus)
        for x in ('class="card banda sus"', "Fără API", 'method="post"', "DISPONIBIL", "disponibil"):
            self.assertNotIn(x, h)

    def test_nicio_salvare_prin_pagina(self):
        s = pagina.server(0)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        cerere = urllib.request.Request(f"http://127.0.0.1:{s.server_address[1]}/portofoliu",
                                        data=urllib.parse.urlencode({"ce": "lipeste", "lipit": "{}"}).encode())
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(cerere, timeout=30)
        with e.exception:
            self.assertEqual(e.exception.code, 404)
        self.assertNotIn("lipit", self.fisier.read_text(encoding="utf-8"))


def html_text(h: str) -> str:
    import html
    return html.unescape(re.sub(r"<[^>]+>", "", h))



class Tiparul(unittest.TestCase):
    """Regulile PDF-ului paginii companiei (autorul, 17.11.2026: graficul rupt, titluri singure la capăt de pagină)."""

    def test_titlurile_si_graficul_nu_se_rup_iar_butoanele_lipsesc(self):
        h = pagina.de_tiparit("TGN", "<h2>x</h2>")
        for regula in ("h1, h2, h3, h4, summary { break-after: avoid;", ".gt { break-inside: avoid; }",
                       ".gt-unelte", ".gt-jos", "button, select, form.fisier"):
            self.assertIn(regula, h)
        self.assertNotIn("form.tinta-companie", export.TIPAR)    # ținta arată prețul de vânzare: rămâne în PDF


if __name__ == "__main__":
    unittest.main()
