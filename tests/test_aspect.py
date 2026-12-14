"""Aspectul paginii (B28): titlul cu ajutorul înaintea formularului, ziua din bara de sus pe orice pagină, lățimile
fixe ale câmpurilor din bară. Lățimea paginilor o ține `test_latime.py`."""
import re
import unittest
from datetime import date
from unittest import mock

from mymoneylab import pagina, raport


class Aspectul(unittest.TestCase):
    def test_titlul_si_ajutorul_inaintea_formularului(self):
        for cale, functie in (("/calculator", pagina.raspuns_calculator), ("/rapoarte", pagina.raspuns_rapoarte)):
            with self.subTest(cale):
                _, html = functie("")
                main = html[html.index("<main>"):]
                self.assertIn(f'<h1 class="titlu">{pagina._e(pagina.AJUTOR[cale][0])}</h1>', main)
                self.assertLess(main.index('<h1 class="titlu">'), main.index("<form"))
                self.assertEqual(main.count('class="ajutor"'), 1)

    def test_cele_cinci_pagini_au_titlu(self):
        """B52: Raportul pe toate, Pozițiile Fidelis, Istoricul, fiecare cu un titlu („Dimineața”, „Bucla”, „Forecast”
        și „Seara” au ieșit pe 18.11.2026)."""
        for titlu, activ, h1 in (("Toate emisiunile", "", "Raportul pe toate emisiunile"),
                                 ("Pozițiile Fidelis", "", "Pozițiile Fidelis"),
                                 ("Istoricul", "/", "Istoricul contului")):
            with self.subTest(titlu):
                main = pagina.pagina(titlu, "<p>x</p>", activ=activ)
                main = main[main.index("<main>"):]
                self.assertTrue(main.startswith(f'<main><h1 class="titlu">{pagina._e(h1)}</h1><p class="ajutor">'),
                                main[:120])
                self.assertEqual(main.count('class="titlu"'), 1)

    def test_ziua_din_bara_de_sus_fara_zi_ceruta(self):
        with mock.patch.dict(pagina._cache, {(None, raport.INCHIDERE, ("s",)): (date(2026, 11, 10), [])}, clear=True):
            html = pagina.pagina("Calculatorul", "<p>x</p>")
        self.assertRegex(html, r'<input type="text" class="zi" name="zi" value="10\.11\.2026"')

    def test_fara_zi_in_memorie_campul_ramane_gol(self):
        with mock.patch.dict(pagina._cache, {}, clear=True):
            html = pagina.pagina("Calculatorul", "<p>x</p>")
        self.assertRegex(html, r'<input type="text" class="zi" name="zi" value=""')

    def test_toate_emisiunile_pe_tot_ecranul(self):
        """Autorul, 18.11.2026: „fă tabelele să încapă pe tot ecranul, să nu fie înghesuit la toate emisiunile”."""
        self.assertIn("main:has(table.toate) { max-width: none; } table.toate { width: 100%; }", pagina.CSS)
        zi, rez = pagina.rapoarte_zilei()
        self.assertIn('<table class="rupt toate">', pagina.html_toate(zi, rez))

    def test_campurile_barei_au_latime_fixa(self):
        for regula in ("header input[name=simbol] { width:", "header input.zi { width:"):
            self.assertIn(regula, pagina.CSS)
        self.assertNotIn("select[name=moment]", pagina.CSS)        # „după deschidere” a ieșit, 18.11.2026

    def test_descarca_pe_randul_campurilor(self):
        _, html = pagina.raspuns_rapoarte("")
        self.assertIn('<form class="calc linie"', html)
        self.assertRegex(pagina.CSS, re.escape("form.calc.linie { grid-template-columns: repeat(3, 220px) max-content; }"))

    def test_emisiunea_din_bara_e_camp_cu_propuneri(self):
        html = pagina.pagina("Calculatorul", "<p>x</p>", simboluri=["R2706A", "R3202A"], ales="R3202A")
        self.assertNotIn('<select name="simbol"', html)
        self.assertIn('<input type="text" name="simbol" value="R3202A" list="emisiuni-sus"', html)
        self.assertIn('<datalist id="emisiuni-sus"><option value="toate"></option><option value="R2706A">', html)

    def test_exemplul_din_manual_se_deruleaza_la_coloana(self):
        _, html = pagina.raspuns_manual("c=randament&simbol=R3202A")
        self.assertIn('<div class="exemplu">', html)
        self.assertIn("<th class=ales>", html)
        self.assertIn(pagina.LA_COLOANA_JS, html)


if __name__ == "__main__":
    unittest.main()
