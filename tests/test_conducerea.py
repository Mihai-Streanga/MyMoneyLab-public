"""Citirea notificărilor „art. 19” (etapa G, pasul 2; `conducerea.py`): formele întâlnite pe bvb.ro, din text."""
import unittest
from datetime import date

from mymoneylab import conducerea as c

# eticheta și valoarea pe același rând (AQ, IMP)
ETICHETA_VALOARE = """5. Detalii privind tranzactia (tranzactiile):
Natura tranzactiei (cumparare/vanzare): vanzare
Pretul tranzactiei: 1.3060 ron/actiune
Volumul total al tranzactiei: 127.000.000
Data efectuarii tranzactiei: 18.11.2025
Locul executarii tranzactiei: Bursa de Valori Bucuresti"""

# formularul european, vertical (M), cu informațiile agregate după perechi
VERTICAL = """(b)
Natura tranzacției
VANZARE
(c)
Prețul (prețurile) și volumul (volumele)
Prețul (prețurile)
Volumul (volumele)
19,3000
280.000
(d)
Informații agregate
- Volumul agregat
Preț: 19,3000
Volumul agregat: 280.000
(e)
Data tranzactiei
30 septembrie 2021"""

# tabelul cu un rând pe tranzacție, totalul pe primul rând al fiecărei zile (TLV)
RANDURI = """Natura tranzacției
Prețul
(prețurile)
Volumul
(volumele)
Preț
Volumul
agregat
Data tranzacției
MOISA TIBERIU
ACTIUNI/ROTLVAACNOR1
VANZARE
30.2000
1,500
30.1495
100,000
17.12.2025
Bursa de Valori
30.1800
98,500
17.12.2025
Bursa de Valori
30.0800
44,000
30.0776
50,000
18.12.2025
Bursa de Valori
30.0600
6,000
18.12.2025
Bursa de Valori
Locul tranzacției"""

# toate prețurile, apoi toate volumele (SFG)
COLOANE = """Natura tranzactiei
cumparare
(c)
Pretul (preturile) si volumul (volumele)
15.30
15.30
118
5,000
(d)
Informatii agregate
11,000 actiuni / RON 15.3000"""

# un preț, volumele cu unitate (EVER)
CU_UNITATE = """Natura tranzactiei
vanzare in piata
(c)
Pretul (preturile) si volumul (volumele)*
Pretul (preturile): 1,51 lei/actiune
Volumul (volumele):
263 actiuni
80 actiuni
(d)
Informatii agregate
volumul agregat: 343 actiuni
valoarea agregata: 517,93 lei"""

# acțiuni primite în planul de remunerare: nu intră, fără preț (SFG)
STOCK_OPTION = """Natura tranzactiei
alocare actiuni stock option plan aprobat prin AGOA nr. 3/26.04.2024
(c)
Pretul (preturile) si volumul (volumele)
n/a
14.956
(d)
Informatii agregate"""


class Numere(unittest.TestCase):
    def test_pret_si_volum(self):
        self.assertEqual(c.numar("1.3060", False), 1.306)
        self.assertEqual(c.numar("127.000.000", True), 127_000_000)
        self.assertEqual(c.numar("4,805,000", True), 4_805_000)
        self.assertEqual(c.numar("0,1889", False), 0.1889)
        self.assertEqual(c.numar("5.000", True), 5000)          # la volum, trei cifre după punct: mii
        self.assertEqual(c.numar("1.306", False), 1.306)        # la preț, zecimale
        self.assertEqual(c.numar("1.234,56", False), 1234.56)

    def test_zile(self):
        self.assertEqual(c._zi("30 septembrie 2021"), date(2021, 9, 30))
        self.assertEqual(c._zi("30 september, 2021"), date(2021, 9, 30))
        self.assertEqual(c._zi("2023-16-11"), date(2023, 11, 16))   # LION: ziua și luna inversate
        self.assertEqual(c._zi("15/11/2019 bursa"), date(2019, 11, 15))


class Formele(unittest.TestCase):
    def citeste(self, text, **k):
        tt, m = c.tranzactii(text, **k)
        return [(t["fel"], t["pret"], t["volum"]) for t in tt], m

    def test_eticheta_si_valoarea(self):
        self.assertEqual(self.citeste(ETICHETA_VALOARE)[0], [(c.VANZARE, 1.306, 127_000_000)])

    def test_formularul_vertical(self):
        tt, m = c.tranzactii(VERTICAL)
        self.assertEqual([(t["fel"], t["pret"], t["volum"], t["zi"]) for t in tt],
                         [(c.VANZARE, 19.3, 280_000, "2021-09-30")])

    def test_totalul_fiecarei_zile_iese(self):
        tt, _ = self.citeste(RANDURI)
        self.assertEqual(sum(v for _, _, v in tt), 150_000)
        self.assertNotIn((c.VANZARE, 30.1495, 100_000), tt)

    def test_preturile_apoi_volumele(self):
        # așezarea o alege prețul pieței (15,30): fără el, prima așezare, preț-volum, ar împerechea greșit
        aproape = lambda p, z: abs(p / 15.3 - 1) <= c.PRAG_PIATA
        self.assertEqual(self.citeste(COLOANE, aproape=aproape)[0], [(c.CUMPARARE, 15.3, 118), (c.CUMPARARE, 15.3, 5000)])

    def test_dupa_unitate(self):
        self.assertEqual(self.citeste(CU_UNITATE)[0], [(c.VANZARE, 1.51, 263), (c.VANZARE, 1.51, 80)])

    def test_stock_option_nu_intra(self):
        self.assertEqual(self.citeste(STOCK_OPTION)[0][0][0], c.NU_INTRA)

    def test_scanat_si_fara_eticheta(self):
        self.assertIn("scanat", c.tranzactii("")[1])
        self.assertIn("eticheta", c.tranzactii("Raport curent: tranzactiile sunt anexate." * 3)[1])

    def test_departe_de_piata(self):
        # prețul citit la peste 30% de închidere: nicio așezare nu se potrivește, bucata rămâne necitită
        tt, m = c.tranzactii(ETICHETA_VALOARE, aproape=lambda p, z: abs(p / 4.17 - 1) <= c.PRAG_PIATA)
        self.assertEqual(tt, [])
        self.assertIn("departe de piață", m)


class Notificarea(unittest.TestCase):
    T = lambda self, fel, p, v: {"fel": fel, "pret": p, "volum": v, "moneda": "RON", "zi": None}

    def test_traducerea_nu_se_numara_de_doua_ori(self):
        ro = [self.T(c.VANZARE, 77.0, 39), self.T(c.VANZARE, 77.2, 2773)]
        en = [self.T(c.VANZARE, 77.175, 2812)]              # aceeași notificare, citită numai cu totalul
        self.assertTrue(c._aceeasi(ro, en))
        self.assertEqual(c._alege(ro, en), ro)
        cu_total = ro + [self.T(c.VANZARE, 77.19, 2812)]
        self.assertEqual(c._alege(cu_total, ro), ro)

    def test_doua_persoane_raman(self):
        a = [self.T(c.CUMPARARE, 1.048, 17_944_847)]
        b = [self.T(c.CUMPARARE, 1.048, 4_722_328)]
        self.assertFalse(c._aceeasi(a, b))

    def test_totalul_altei_bucati(self):
        tt = [self.T(c.VANZARE, 33.0, 10), self.T(c.VANZARE, 32.5, 19090), self.T(c.VANZARE, 32.5, 202300),
              self.T(c.VANZARE, 32.5, 221400)]
        self.assertEqual(len(c.fara_total_notificare(tt)), 3)
        coincidenta = [self.T(c.VANZARE, 35.5, 64), self.T(c.VANZARE, 35.5, 436), self.T(c.VANZARE, 35.5, 500),
                       self.T(c.VANZARE, 35.46, 74)]
        self.assertEqual(len(c.fara_total_notificare(coincidenta)), 4)   # prețul nu e media: rămâne


if __name__ == "__main__":
    unittest.main()
