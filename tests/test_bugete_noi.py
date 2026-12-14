"""Bugetele noi din știrile bvb.ro (`bugete_noi.py`): citirea rândurilor paginii (cu ora de dimineață dintr-o cifră),
cele două căi (titlul, textul PDF-ului unei adunări), titlurile din afara universului și știrile deja verificate."""
import csv
import tempfile
import unittest
from pathlib import Path

from mymoneylab import bugete_noi as b


def rand(simbol, titlu, ora, pdf):
    """Forma unui rând din pagina „Rapoarte și informări” (citită pe 15.11.2026), cu ce folosește codul."""
    return (f'<tr><td><a href="/FinancialInstruments/Details/FinancialInstrumentsDetails.aspx?s={simbol}"><b>{simbol}</b>'
            f'</a></td><td>FIRMA</td><td data-search="{titlu}"><input type="submit" value="{titlu}" /></td>'
            f'<td class="text-right">{ora}</td><td align="right">Altele</td><td align="right">'
            f"<a class='aLinks' title='x.pdf' target='_blank' href='{pdf}' >1</a></td></tr>")


PAGINA = "<table>" + "".join([
    rand("SNG", "Bugetul de venituri si cheltuieli rectificat 2026", "13.11.2026 8:30", "/infocont/sng-bvc.pdf"),
    rand("SNP", "Hotarari AGAO 6 noiembrie 2026", "06.11.2026 13:58", "/infocont/snp-aga.pdf"),
    rand("TEL", "Hotarare AGA O din data de 13 noiembrie 2026", "13.11.2026 13:02", "/infocont/tel-aga.pdf"),
    rand("TGN", "Raport trim 3 2026", "13.11.2026 18:00", "/infocont/tgn-t3.pdf"),
    rand("IARV", "Buget 2027", "13.11.2026 18:24", "/infocont/iarv.pdf"),          # nu e în univers
    rand("H2O", "Convocare AGAO &amp; AGAE", "12.11.2026 10:00", "/infocont/h2o-scan.pdf"),
]) + "</table>"

TEXTE = {"https://bvb.ro/infocont/snp-aga.pdf": "Se aprobă Bugetul de Venituri și Cheltuieli pe anul 2027.",
         "https://bvb.ro/infocont/tel-aga.pdf": "Se aprobă situațiile financiare.",
         "https://bvb.ro/infocont/h2o-scan.pdf": "  "}
UNIVERS = {"SNG", "SNP", "TEL", "TGN", "H2O"}


class Stiri(unittest.TestCase):
    def test_randurile_cu_ora_dintr_o_cifra(self):
        ss = b.stiri(PAGINA)
        self.assertEqual(len(ss), 6)
        self.assertEqual((ss[0].simbol, ss[0].data_ora, ss[0].linkuri), ("SNG", "13.11.2026 8:30",
                                                                         ("https://bvb.ro/infocont/sng-bvc.pdf",)))
        self.assertEqual(ss[5].titlu, "Convocare AGAO & AGAE")


class Cauta(unittest.TestCase):
    def setUp(self):
        self.cerute = []

    def descarca(self, url):
        self.cerute.append(url)
        return url.encode()

    def ruleaza(self, cale):
        return b.cauta(PAGINA, UNIVERS, self.descarca, cale, text=lambda c: TEXTE[c.decode()])

    def test_cele_doua_cai(self):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "c.csv"
            semnalate, erori = self.ruleaza(cale)
            with open(cale, encoding="utf-8") as f:
                toate = {r["simbol"]: r["gasit"] for r in csv.DictReader(f)}
        self.assertEqual(erori, [])
        self.assertEqual([(r["simbol"], r["gasit"]) for r in semnalate],
                         [("SNG", "titlu"), ("SNP", "text"), ("H2O", "fara text")])
        self.assertEqual(toate, {"SNG": "titlu", "SNP": "text", "TEL": "nu", "H2O": "fara text"})  # fără TGN, IARV
        self.assertNotIn("https://bvb.ro/infocont/sng-bvc.pdf", self.cerute)      # titlul ajunge, fără PDF

    def test_a_doua_rulare_nu_mai_descarca(self):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "c.csv"
            self.ruleaza(cale)
            self.cerute.clear()
            semnalate, _ = self.ruleaza(cale)
        self.assertEqual((semnalate, self.cerute), ([], []))

    def test_pdf_stricat_se_reia(self):
        def cade(url):
            raise OSError("închis")
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "c.csv"
            _, erori = b.cauta(PAGINA, {"SNP"}, cade, cale, text=lambda c: "")
            self.assertEqual(len(erori), 1)
            self.assertEqual(b.citeste_cautate(cale), {})                      # nescris: data viitoare se reia


class Tipare(unittest.TestCase):
    def test_buget(self):
        for t in ("Buget 2025-2027", "BVC rectificat", "bugetului de venituri şi cheltuieli", "veniturilor si a cheltuielilor"):
            self.assertTrue(b.BUGET.search(t), t)
        self.assertFalse(b.BUGET.search("Raport trim 3 2026"))

    def test_adunare(self):
        for t in ("Hotarari AGOA & AGEA", "Convocare AGAO", "Hotarare AGA O", "Completare ordinea de zi"):
            self.assertTrue(b.AGA.search(t), t)
        self.assertFalse(b.AGA.search("Raport trim 3 2026"))


if __name__ == "__main__":
    unittest.main()
