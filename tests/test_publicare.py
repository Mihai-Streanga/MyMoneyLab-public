"""Ziua publicării raportului anual (`publicare.py`), pe tabele sintetice."""
import unittest
from datetime import date

from mymoneylab import publicare as p

HTML = ('<table id="gvRepDoc"><tr><th>Data</th><th>Documente</th><th></th></tr>'
        '<tr><td>27.03.2026</td><td>Raport anual 2025</td><td>x</td></tr>'
        '<tr><td>26.02.2026</td><td>Rezultate financiare preliminare 2025</td><td></td></tr>'
        '<tr><td>30.04.2025</td><td>Raport Anual de Remunerare pentru 2024</td><td></td></tr>'
        '<tr><td>29.04.2025</td><td>Raport anual 2024 - format ESEF</td><td></td></tr>'
        '<tr><td>24.04.2025</td><td>Raport anual 2024</td><td></td></tr>'
        '<tr><td>11.01.2019</td><td>Completare Raport Anual 2017 - Declaratie nefinanciara</td><td></td></tr>'
        '<tr><td>27.04.2018</td><td>Raport anual 2017 si Raport asupra platilor catre guverne</td><td></td></tr>'
        '<tr><td>31.12.2017</td><td>Raport anual 2017</td><td></td></tr></table>')


class Regula(unittest.TestCase):
    def test_cel_mai_vechi_fara_preliminar_si_data_fictiva(self):
        z = p.din_tabel(p.randuri(HTML))
        self.assertEqual({a: v[0] for a, v in z.items()},
                         {2025: date(2026, 3, 27), 2024: date(2025, 4, 24), 2017: date(2018, 4, 27)})

    def test_an_prea_tarziu_opreste(self):
        with self.assertRaisesRegex(ValueError, "peste un an"):
            p.din_tabel([(date(2019, 1, 11), "Completare Raport Anual 2017")])

    def test_an_lipit_de_text(self):
        z = p.din_tabel([(date(2024, 5, 17), "Raport anual 2023_Fisier ESEF - Indreptare eroare")])
        self.assertEqual(z[2023][0], date(2024, 5, 17))

    def test_ziua_1_mai_si_fisierul_citit(self):
        zile = {"DIGI": {2021: date(2022, 11, 28)}}
        self.assertEqual(p.ziua(zile, "DIGI", 2021, {("DIGI", 2021): date(2022, 12, 28)}), date(2022, 12, 28))
        self.assertEqual(p.ziua(zile, "DIGI", 2021), date(2022, 11, 28))
        self.assertEqual(p.ziua(zile, "TLV", 2019), date(2020, 5, 1))

    def test_fara_tabel_opreste(self):
        with self.assertRaisesRegex(ValueError, "gvRepDoc"):
            p.randuri("<html></html>")


if __name__ == "__main__":
    unittest.main()
