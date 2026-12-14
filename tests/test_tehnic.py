"""Indicatorii analizei tehnice (`tehnic.py`): fiecare formulă pe un exemplu mic, socotit de mână în comentariu, și
cifrele TGN pe ședința din 16.11.2026 (ediția de mână și fostele exemple ale capitolului din Manual), refăcute de modul.

Nu acoperă: dacă indicatorii prezic ceva (proba pe trecut, la scorul tehnic); figurile pe prețuri reale, judecate
de ochi (le desenează graficul nou); lățimea pieței dacă intră în univers un titlu nou cu istoric vechi (proba TGN ar
cădea, cu motivul la vedere)."""
import re
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from mymoneylab import istoric_actiuni, tehnic


def linie(ancore: list) -> list:
    """Prețuri unite liniar între (indice, valoare)."""
    rez = []
    for (i0, v0), (i1, v1) in zip(ancore, ancore[1:]):
        rez += [v0 + (v1 - v0) * (i - i0) / (i1 - i0) for i in range(i0, i1)]
    return rez + [ancore[-1][1]]


class Formule(unittest.TestCase):
    def test_medii(self):
        self.assertEqual(tehnic.sma([1, 2, 3, 4], 2), [None, 1.5, 2.5, 3.5])
        self.assertEqual(tehnic.ema([1, 2, 3], 3), [1, 1.5, 2.25])           # α = 0,5

    def test_rsi_wilder(self):
        # schimbările +1, −1, +1, +1; n = 2: primele medii 0,5 / 0,5 → 50; apoi (0,5 + 1) / 2 = 0,75 și 0,25 → 75;
        # apoi 0,875 și 0,125 → RS 7 → 87,5
        self.assertEqual(tehnic.rsi([1, 2, 1, 2, 3], 2), [None, None, 50, 75, 87.5])

    def test_intervalul_real_si_atr(self):
        h, l, c = [10, 12, 11], [9, 10, 8], [9.5, 11, 9]
        # ziua 2: max(2; |12 − 9,5|; |10 − 9,5|) = 2,5; ziua 3: max(3; 0; |8 − 11|) = 3
        self.assertEqual(tehnic.interval_real(h, l, c), [None, 2.5, 3])
        self.assertEqual(tehnic.atr(h, l, c, 2), [None, None, 2.75])

    def test_dmi_pe_urcare_curata(self):
        # maximul urcă 1 pe zi, minimul la fel: +DM = 1, −DM = 0; TR = |maxim − închiderea de ieri| = 1,5
        h = [10 + i for i in range(40)]
        l, c = [x - 1 for x in h], [x - 0.5 for x in h]
        p, n, adx = tehnic.dmi(h, l, c)
        self.assertAlmostEqual(p[-1], 100 / 1.5)
        self.assertEqual(n[-1], 0)
        self.assertAlmostEqual(adx[-1], 100)

    def test_parabolic_sar_se_intoarce(self):
        sar, sus = tehnic.parabolic_sar([10, 11, 12, 13, 14, 9], [9, 10, 11, 12, 13, 8])
        self.assertEqual(sus, [True] * 5 + [False])
        self.assertEqual(sar[-1], 14)              # la întoarcere, SAR = extremul vechi (maximul 14)
        self.assertTrue(all(s <= lo for s, lo in zip(sar[:5], [9, 10, 11, 12, 13])))

    def test_regula_trendului(self):
        self.assertEqual(tehnic.trend([float(i) for i in range(1, 301)]), tehnic.SUS)
        self.assertEqual(tehnic.trend([float(i) for i in range(300, 0, -1)]), tehnic.JOS)
        self.assertEqual(tehnic.trend([float(i) for i in range(1, 301)], adx_=15), tehnic.FARA)
        self.assertEqual(tehnic.trend([1.0] * 100), tehnic.FARA)          # istoric prea scurt

    def test_impuls_si_randament(self):
        zile = [date(2025, 1, 1) + timedelta(days=i) for i in range(400)]
        x = [100.0 + i for i in range(400)]
        azi = zile[-1]                                       # 4.02.2026
        # acum o lună: 4.01.2026 (indicele 368, 468); acum 12 luni: 4.02.2025 (indicele 34, 134)
        self.assertAlmostEqual(tehnic.impuls_12_1(zile, x), 468 / 134 - 1)
        self.assertAlmostEqual(tehnic.randament(zile, x, date(2025, 1, 1), azi), 499 / 100 - 1)

    def test_risc(self):
        z = [date(2026, 1, i) for i in range(1, 6)]
        self.assertEqual(tehnic.cadere_maxima(z, [1, 2, 1, 3, 1.5]), (-0.5, z[1], z[2]))   # prima la egalitate
        jos, m, sus = tehnic.bollinger([1, 3], 2)            # media 2, abaterea 1
        self.assertEqual((jos, m, sus), (0, 2, 4))
        zile = [date(2026, 1, 1) + timedelta(days=i) for i in range(30)]
        indice = {d: 100 * 1.01 ** (i % 7) for i, d in enumerate(zile)}
        titlu = [indice[d] ** 2 / 100 for d in zile]         # randamentele logaritmice, de două ori ale indicelui
        b, r, k = tehnic.beta(zile, titlu, indice, zile[0] - timedelta(days=1), zile[-1])
        self.assertAlmostEqual(b, 2)
        self.assertAlmostEqual(r, 1)
        self.assertEqual(k, 29)
        self.assertAlmostEqual(tehnic.volatilitate([1, 2, 4, 8]), 0)   # randamente egale, abaterea 0

    def test_latimea(self):
        cap = ",".join(istoric_actiuni.COLOANE)
        with tempfile.TemporaryDirectory() as d:
            def scrie(nume, preturi, ultima):
                zile = [ultima - timedelta(days=len(preturi) - 1 - i) for i in range(len(preturi))]
                Path(d, nume).write_text(cap + "\n" + "".join(f"{z},1,1,1,1,1,1,1,{p}\n" for z, p in zip(zile, preturi)),
                                         encoding="utf-8")
            scrie("A.csv", [1, 2, 3], date(2026, 11, 16))      # peste media (2)
            scrie("B.csv", [3, 2, 1], date(2026, 11, 13))      # sub medie
            scrie("C.csv", [1, 2, 9], date(2026, 11, 1))       # ultima ședință prea veche
            scrie("D.csv", [1, 2], date(2026, 11, 16))         # prea scurt
            self.assertEqual(tehnic.latimea(d, date(2026, 11, 16), n=3), (1, 2))
            # ținută minte cât dosarul nu se schimbă; un fișier rescris sau unul nou se numără din nou
            scrie("B.csv", [3, 2, 10], date(2026, 11, 13))     # acum peste medie
            self.assertEqual(tehnic.latimea(d, date(2026, 11, 16), n=3), (2, 2))
            scrie("E.csv", [5, 4, 3], date(2026, 11, 16))      # nou, sub medie
            self.assertEqual(tehnic.latimea(d, date(2026, 11, 16), n=3), (2, 3))

    def test_goluri(self):
        z = [date(2026, 1, i) for i in (1, 2, 3)]
        g = tehnic.goluri(z, [10, 10.4, 10.5], [10, 10.4, 10.5])
        self.assertEqual([d for d, _ in g], [z[1]])          # +4%; a doua zi, +0,96%
        self.assertAlmostEqual(g[0][1], 0.04)

    def test_niveluri(self):
        self.assertEqual([round(v, 4) for v in tehnic.fibonacci(99.8, 70.6)],
                         [77.4912, 81.7544, 85.2, 88.6456, 93.5512])     # 70,6 + 29,2 × p
        self.assertAlmostEqual(tehnic.pivot(87, 86.3, 86.6), 86.6333, places=4)
        self.assertEqual(tehnic.profil_volum([1.2, 1.7, 2.1], [10, 20, 5]), [(1, 30), (2, 5)])
        self.assertEqual(tehnic.ultima_miscare(None, [1, 5, 3, 2, 4], 5), (1, 3))   # vârful 5, apoi fundul 2
        self.assertEqual(tehnic.ultima_miscare(None, [3, 1, 2, 4, 5], 5), (1, 4))   # vârful e azi: de la fundul 1

    def test_extreme_si_suport(self):
        x = [10, 11, 12, 13, 14, 15, 14, 13, 12, 11] * 4 + [10]
        self.assertEqual(tehnic.extreme_locale(x), [(5, "vârf"), (10, "fund"), (15, "vârf"), (20, "fund"),
                                                    (25, "vârf"), (30, "fund"), (35, "vârf")])
        self.assertEqual(tehnic.suport_rezistenta(x), [(15, 4, 35), (10, 3, 30)])

    def test_volum(self):
        self.assertEqual(tehnic.obv([1, 2, 2, 1], [5, 6, 7, 8]), [0, 6, 6, -2])
        # prețul tipic 1, 2, 1, 2 (maxim = minim = închidere): pe ultimele 3, urcări 2 + 2, coborâri 1 → 100 − 100 / 5
        self.assertEqual(tehnic.mfi([1, 2, 1, 2], [1, 2, 1, 2], [1, 2, 1, 2], [1, 1, 1, 1], 3), 80)

    def test_capitularea(self):
        c = [100.0] * 270 + [79.0] * 11                      # −21% într-o zi, cu valoarea de 5 ori mediana
        v = [1.0] * 270 + [5.0] + [1.0] * 10
        self.assertEqual(tehnic.capitulari(c, c, v), [270])
        self.assertEqual(tehnic.capitulari(c, c, [1.0] * 281), [])   # fără volum, nu

    def test_cap_umeri(self):
        c = linie([(0, 90), (10, 100), (20, 95), (30, 110), (40, 95.5), (50, 100.5), (60, 90), (70, 90)])
        # linia gâtului = (95 + 95,5) / 2 = 95,25; după E5 prețul scade cu 1,05 pe zi: sub ea în ziua 56
        self.assertEqual(tehnic.figuri(c), [tehnic.Figura("CU", (10, 20, 30, 40, 50), 56)])

    def test_dublu_varf(self):
        c = linie([(0, 90), (10, 100), (35, 92), (60, 100.5), (75, 88), (85, 88)])
        # vârfurile 100 și 100,5, la 50 de ședințe; fundul dintre ele 92; după al doilea, −0,833 pe zi: sub 92 în ziua 71
        self.assertEqual(tehnic.figuri(c), [tehnic.Figura("DV", (10, 60), 71)])

    @staticmethod
    def _coborare(n: int, sus: float = 50):
        """n zile roșii care coboară câte 1 leu: deschiderea = închiderea + 0,5, umbrele de câte 0,1."""
        c = [sus - i for i in range(n)]
        o = [x + 0.5 for x in c]
        return o, [x + 0.1 for x in o], [x - 0.1 for x in c], c

    @staticmethod
    def _oglinda(o, h, l, c, k=100):
        """Prețurile întoarse (k − p): coborârea devine urcare, roșul devine verde, maximul devine minim."""
        return [k - x for x in o], [k - x for x in l], [k - x for x in h], [k - x for x in c]

    def test_lumanari_ciocanul_si_omul_spanzurat(self):
        o, h, l, c = self._coborare(11)                 # ultima închidere 40, media pe 10 = 44,5: coborâre
        # corpul 0,2 (40 → 40,2), umbra de jos 0,5 ≥ 0,4, umbra de sus 0,01 ≤ 10% din 0,71
        o, h, l, c = o + [40.0], h + [40.21], l + [39.5], c + [40.2]
        self.assertEqual(tehnic.lumanari(o, h, l, c), [tehnic.Lumanare("CI", 11, 1)])
        # aceeași formă după urcare (zile verzi): omul spânzurat; închiderile 41 … 51, media 46,5
        cu = [41 + i for i in range(11)]
        ou = [x - 0.5 for x in cu]
        o2, h2, l2, c2 = ou + [52.0], [x + 0.1 for x in cu] + [52.21], [x - 0.1 for x in ou] + [51.5], cu + [52.2]
        self.assertEqual(tehnic.lumanari(o2, h2, l2, c2), [tehnic.Lumanare("OS", 11, -1)])
        # întors, ciocanul are umbra lungă sus: nu mai e nici ciocan, nici om spânzurat
        self.assertEqual(tehnic.lumanari(*self._oglinda(o, h, l, c)), [])
        # umbra de jos la egalitate cu 2 × corpul intră; cu un ban mai puțin, nu
        self.assertEqual(len(tehnic.lumanari(o, h, l[:-1] + [39.6], c)), 1)
        self.assertEqual(tehnic.lumanari(o, h, l[:-1] + [39.61], c), [])

    def test_lumanari_invaluirea(self):
        o, h, l, c = self._coborare(11)                 # ieri: 40,5 → 40, roșie, corpul 0,5
        # azi verde, 39,8 → 40,6: deschide sub 40, închide peste 40,5, corpul 0,8 > 0,5
        o, h, l, c = o + [39.8], h + [40.7], l + [39.7], c + [40.6]
        self.assertEqual(tehnic.lumanari(o, h, l, c), [tehnic.Lumanare("IC", 11, 1)])
        self.assertEqual(tehnic.lumanari(*self._oglinda(o, h, l, c)), [tehnic.Lumanare("IV", 11, -1)])
        # închiderea sub deschiderea de ieri (40,4 < 40,5): corpul nu-l cuprinde pe al lui ieri
        self.assertEqual(tehnic.lumanari(o, h, l, c[:-1] + [40.4]), [])

    def test_lumanari_steaua(self):
        o, h, l, c = self._coborare(23)                 # mediana corpurilor: 0,5; ultima închidere 28
        # a: 28 → 27, roșie, corpul 1 ≥ 0,5; m: 26,9 → 26,95, corpul 0,05 ≤ 0,3, sub 27; i: 27 → 27,8 ≥ mijlocul 27,5
        o += [28.0, 26.9, 27.0]
        h += [28.1, 27.0, 27.9]
        l += [26.9, 26.8, 26.9]
        c += [27.0, 26.95, 27.8]
        self.assertEqual(tehnic.lumanari(o, h, l, c), [tehnic.Lumanare("SD", 25, 1)])
        self.assertEqual(tehnic.lumanari(*self._oglinda(o, h, l, c)), [tehnic.Lumanare("SS", 25, -1)])
        # a treia zi sub mijlocul corpului lui a (27,4 < 27,5): nu e stea
        self.assertEqual(tehnic.lumanari(o, h, l, c[:-1] + [27.4]), [])

    def test_oscilatori(self):
        k, d = tehnic.stocastic([2, 3, 4], [0, 1, 2], [1, 2, 4], 2, 2)   # ziua 2: 2/3; ziua 3: (4 − 1) / 3
        self.assertAlmostEqual(k, 100)
        self.assertAlmostEqual(d, (200 / 3 + 100) / 2)
        self.assertAlmostEqual(tehnic.cci([1, 2, 3], [1, 2, 3], [1, 2, 3], 3), 100)   # (3 − 2) / (0,015 × 2/3)


class CifreleCapitolului(unittest.TestCase):
    """Cifrele TGN pe ședința din 16.11.2026 (ediția de mână, `docs/TGN-analiza-tehnica-editia-16.11.2026.md`, și fostele
    exemple ale capitolului, scoase la pasul 5 al planului tehnic, după datoria 31) ies la fel din modul: o plasă pe
    calcule, fără legătură cu textul Manualului."""

    @classmethod
    def setUpClass(cls):
        cls.raport = "\n".join(tehnic.raport(tehnic.serie("TGN").pana(date(2026, 11, 16)), tehnic.bet_zilnic()))

    def test_aceleasi_cifre(self):
        for din_raport, _ in (
                ("închiderea 86,60", "86,60"),
                ("față de MA200 −1,2%, MA200 față de acum 20 de ședințe +1,4%", "prețul e cu 1,2% sub MA200, iar MA200 urcă (+1,4%"),
                ("MA50 84,33, MA200 88,66 (−2,3%)", "MA200 = 88,66 (−2,3%) și MA50 = 84,33"),
                ("MACD 0,29, semnal 0,61", "MACD 0,29 sub linia de semnal 0,61"),
                ("ADX 20,4, +DI 18,2, −DI 13,7", "ADX 20,4"),
                ("Parabolic SAR 90,96, peste preț (coborâre), din 27.10.2026; întoarceri în ultimul an: 17",
                 "Parabolic SAR la 90,96, peste preț (coborâre), din 27.10.2026; s-a întors de 17 ori"),
                ("12−1 +40,6%; 12 luni +35,2%; 6 luni +0,3%; 3 luni −7,7%", "+40,6%"),
                ("TGN +28,4%, BET +45,7%", "TGN +28,4%, BET +45,7%"),
                ("volatilitatea 30,3% pe un an, 25,3%", "30,3% pe ultimul an, 25,3% pe zece"),
                ("ATR 1,96 (2,3%); Bollinger 84,91 – 90,86 (lățime 6,8%)", "84,91 – 90,86 (lățime 6,8%)"),
                ("căderea maximă cu dividende −44,9% (9.12.2019 → 7.03.2022); fără −59,6% (7.06.2017 → 7.03.2022)",
                 "−44,9% (9.12.2019 → 7.03.2022)"),
                ("acum −13,2% sub vârful din 3.07.2026", "−13,2% sub vârful din 3.07.2026"),
                ("beta 1,19, corelația 0,64 (494 de zile", "beta 1,19 și corelația 0,64"),
                ("BET 31.093,91 la 30.09.2026, față de MA200 +2,6%, MA200 30.312 (acum 20 de ședințe 29.368)",
                 "31.093,91, cu 2,6% peste MA200 (30.312), care urcă (29.368"),
                ("58 din 89 titluri", "58 din 89 de titluri"),
                ("3 (22.01.2026, 2.03.2026, 5.10.2026)", "3 (22.01.2026, 2.03.2026, 5.10.2026)"),
                ("52S pe ședințe 60,90 – 102,00, pe închideri 61,40 – 99,80; pivot 86,63", "minimul ședințelor 60,90"),
                ("99,80 (3.07.2026) → 70,60 (29.09.2026): 77,49 / 81,75 / 85,20 / 88,65 / 93,55",
                 "99,80 (3.07.2026) → 70,60 (29.09.2026): 77,49 / 81,75 / 85,20 / 88,65 / 93,55"),
                ("88–89 lei 87,2 mil., 87–88 lei 62,9 mil.", "(87,2 mil. lei)"),
                ("din 793,1 mil.", "din 793,1 mil."),
                ("ultimul an 2,46 mil. lei; OBV pe 50 de ședințe −11,1 mil. lei, prețul −2,3%; MFI 27",
                 "OBV −11,1 mil. lei și prețul −2,3%"),
                ("capitulări: 9", "9 zile, în 6 episoade"),
                ("RSI 49,1; stocasticul %K 13,3, %D 18,5; Williams %R −86,7; CCI −93",
                 "%K 13,3, %D 18,5, supravândut; Williams %R −86,7; CCI −93")):
            self.assertIn(din_raport, self.raport)

    def test_capitularile(self):
        # „după 120 de ședințe, mai sus în toate 9 (+6,9% … +34,6%); după 20, în 7 din 9”
        linie_ = next(x for x in self.raport.splitlines() if "capitulări:" in x)
        dupa = [[float(v.strip().rstrip("%").replace(",", ".").replace("−", "-")) for v in p.split(" ", 1)[1].split("/")]
                for p in linie_.split("cu dividende: ", 1)[1].split("; ")]
        self.assertEqual(len(dupa), 9)
        self.assertTrue(all(x[2] > 0 for x in dupa))
        self.assertEqual((min(x[2] for x in dupa), max(x[2] for x in dupa)), (6.9, 34.6))
        self.assertEqual(sum(x[0] > 0 for x in dupa), 7)

    def test_lumanarile(self):
        s = tehnic.serie("TGN").pana(date(2026, 11, 16))
        L = tehnic.lumanari(s.o, s.h, s.l, s.c)
        n = {k: sum(m.nume == k for m in L) for k in tehnic.NUME_LUMANARI}
        self.assertEqual(n, {"CI": 78, "OS": 115, "IC": 46, "IV": 76, "SD": 7, "SS": 10})
        ci = [m.i for m in L if m.nume == "CI" and m.i + 20 < len(s.c)]
        self.assertEqual((sum(s.tr[i + 20] > s.tr[i] for i in ci), len(ci), len(s.c)), (32, 76, 2491))


class PentruGrafic(unittest.TestCase):
    """Calculele graficului paginii companiei, pe exemple socotite de mână."""

    def test_barele_saptamanii_si_ale_lunii(self):
        zile = [date(2026, 11, 2) + timedelta(days=i) for i in range(5)] + [date(2026, 11, 9)]
        s = tehnic.Serie("X", zile, [1, 2, 3, 4, 5, 6], [2, 3, 9, 5, 6, 7], [0.5, 1, 2, 3, 4, 5],
                         [1.5, 2.5, 3.5, 4.5, 5.5, 6.5], [1.5, 2.5, 3.5, 4.5, 5.5, 6.5], [10, 20, 30, 40, 50, 60])
        # săptămâna 2–6.11: deschiderea de luni 1, maximul 9, minimul 0,5, închiderea de vineri 5,5, 150 lei
        sp = tehnic.agrega(s, tehnic.SAPTAMANA)
        self.assertEqual((sp.zile, sp.o, sp.h, sp.l, sp.c, sp.valoare),
                         ([date(2026, 11, 6), date(2026, 11, 9)], [1, 6], [9, 7], [0.5, 5], [5.5, 6.5], [150, 60]))
        lu = tehnic.agrega(s, tehnic.LUNA)
        self.assertEqual((lu.zile, lu.o, lu.h, lu.l, lu.c, lu.valoare), ([date(2026, 11, 9)], [1], [9], [0.5], [6.5], [210]))
        self.assertIs(tehnic.agrega(s, tehnic.ZI), s)

    def test_bollinger_pe_fiecare_zi(self):
        # n = 2, k = 1: (1, 2) → media 1,5, abaterea 0,5; (2, 3) → 2,5 și 0,5
        self.assertEqual(tehnic.bollinger_serie([1, 2, 3], 2, 1), ([None, 1, 2], [None, 1.5, 2.5], [None, 2, 3]))

    def test_stocasticul_pe_fiecare_zi(self):
        # n = 2: ziua 2, (3 − 1) / (4 − 1) = 66,67; ziua 3, (4 − 1) / (5 − 1) = 75; %D pe 2: 70,83
        k, d = tehnic.stocastic_serie([3, 4, 5], [1, 2, 1], [2, 3, 4], 2, 2)
        self.assertEqual(k[0], None)
        self.assertAlmostEqual(k[1], 200 / 3)
        self.assertEqual(k[2], 75)
        self.assertEqual(d[:2], [None, None])
        self.assertAlmostEqual(d[2], (200 / 3 + 75) / 2)
        self.assertEqual(tehnic.stocastic([3, 4, 5], [1, 2, 1], [2, 3, 4], 2, 2), (k[2], d[2]))

    def test_ichimoku(self):
        # 1 / 2 / 2 ședințe: conversia = mijlocul zilei (1, 3, 5, 7); baza, pe 2 zile: —, 2, 4, 6; A în ziua 4 vine
        # din ziua 2: (3 + 2) / 2 = 2,5; B în ziua 4, mijlocul zilelor 1–2: (4 + 0) / 2 = 2
        conv, baza, a, b = tehnic.ichimoku([2, 4, 6, 8], [0, 2, 4, 6], 1, 2, 2)
        self.assertEqual((conv, baza, a, b), ([1, 3, 5, 7], [None, 2, 4, 6], [None, None, None, 2.5],
                                              [None, None, None, 2]))

    def test_linia_de_trend_si_ruperea(self):
        # k = 1: funduri în 1 (2) și 3 (3), vârfuri în 2 (4) și 4 (5); linia prin funduri urcă 0,5 pe ședință; în
        # ziua 5 trece pe la 2 + 0,5 × 4 = 4, iar închiderea 1 e sub ea: ruptă; vârfurile urcă, deci fără linie în jos
        c = [5, 2, 4, 3, 5, 1]
        self.assertEqual(tehnic.linii_trend(c, k=1), [tehnic.LinieTrend(tehnic.SUS, 1, 3, 0.5, 5)])
        self.assertEqual(tehnic.linii_trend(c, k=1)[0].la(c, 5), 4)
        self.assertEqual(tehnic.linii_trend(c, de_la=2, k=1), [])

    def test_pragul_de_iesire(self):
        # coboară de la 20 la 10, urcă înapoi; maximul și minimul la ±1: intervalul real 2 în fiecare zi, ATR 2;
        # pragul = fundul 10 − 2 × 2 = 6
        c = [20 - i for i in range(11)] + [11 + i for i in range(10)]
        self.assertEqual(tehnic.prag_iesire([x + 1 for x in c], [x - 1 for x in c], c), (6, 10, 2))
        self.assertIsNone(tehnic.prag_iesire([2, 3], [1, 2], [1.5, 2.5]))

    def test_tgn_pe_16_noiembrie(self):
        # cifrele din macheta graficului (un document de lucru privat)
        s = tehnic.serie("TGN").pana(date(2026, 11, 16))
        prag, fund, atr = tehnic.prag_iesire(s.h, s.l, s.c)
        self.assertEqual((round(prag, 2), round(s.c[fund], 2), round(atr, 2)), (82.57, 86.5, 1.96))
        an = tehnic.la_sau_inainte(s.zile, date(2025, 11, 16)) + 1
        lt = tehnic.linii_trend(s.c, an)
        sus = next(x for x in lt if x.fel == tehnic.SUS)
        self.assertEqual((s.zile[sus.a], s.zile[sus.b]), (date(2026, 9, 29), date(2026, 10, 28)))
        self.assertIsNotNone(sus.rupta)


if __name__ == "__main__":
    unittest.main()


class CeAUrmat(unittest.TestCase):
    """Partea nouă a analizei pe un titlu (propunerea validată de autor, 17.11.2026): ce a urmat după fiecare semn."""

    def test_ce_a_urmat_de_mana(self):
        tr = [100, 110, 90, 99, 120]
        # zilele 0 și 2, orizontul 2: 90/100 − 1 = −10%, 120/90 − 1 = +33,3%; ziua 3 n-are orizont întreg
        u = tehnic.ce_a_urmat(tr, [0, 2, 3], 2)
        self.assertEqual((u.n, u.urcate), (2, 1))
        self.assertAlmostEqual(u.mediana, (-0.1 + 120 / 90 - 1) / 2)
        self.assertEqual(u.procent, 0.5)
        self.assertEqual(tehnic.ce_a_urmat(tr, [4], 2), tehnic.Urmare(0, 0, None))

    def test_seriile_dau_cat_functia_pe_o_zi(self):
        s = tehnic.serie("TGN").pana(date(2026, 11, 16))
        _, _, adx_ = tehnic.dmi(s.h, s.l, s.c)
        ts, im = tehnic.trend_serie(s.tr, adx_), tehnic.impuls_serie(s.zile, s.tr)
        mf, sv = tehnic.mfi_serie(s.h, s.l, s.c, s.valoare), tehnic.sub_varf_serie(s.tr)
        for i in (400, 1500, len(s.c) - 1):
            self.assertEqual(ts[i], tehnic.trend(s.tr[:i + 1], adx_[i]))
            self.assertAlmostEqual(im[i], tehnic.impuls_12_1(s.zile[:i + 1], s.tr[:i + 1]))
            self.assertAlmostEqual(mf[i], tehnic.mfi(s.h[:i + 1], s.l[:i + 1], s.c[:i + 1], s.valoare[:i + 1]))
            self.assertAlmostEqual(sv[i], s.tr[i] / max(s.tr[i - tehnic.SEDINTE_AN:i + 1]) - 1)
        self.assertIsNone(im[10])

    def test_cincimea(self):
        x = [None] + list(range(10))          # cincimile: [0, 2), [2, 4), [4, 6), [6, 8), [8, ∞)
        self.assertEqual(tehnic.cincimea(x, 5), (4, 6))
        self.assertEqual(tehnic.cincimea(x, 1)[1], 2)
        self.assertEqual(tehnic.cincimea(x, 10)[0], 8)

    def test_tgn_ca_in_editia_din_16_11(self):
        # ciocanul: 32 din 76 urmate de urcare în 20 de ședințe (fostul exemplu al capitolului); capitulările: 9, cele din raport
        s = tehnic.serie("TGN").pana(date(2026, 11, 16))
        fg = {x.ce: x for x in tehnic.semne_figuri(s)}
        self.assertEqual((fg["ciocanul"].urmari[20].urcate, fg["ciocanul"].urmari[20].n), (32, 76))
        sa = tehnic.semne_azi(s, tehnic.bet_zilnic())
        cap = next(x for x in sa if x.ce.startswith("o capitulare"))
        self.assertEqual((len(cap.indici), cap.urmari[20].urcate), (9, 7))
        self.assertAlmostEqual(cap.urmari[20].mediana, 0.071, 3)
        rp = tehnic.reper(s.tr, 20)
        self.assertEqual(rp.n, len(s.tr) - tehnic.DE_LA - 20)

    def test_tabelul_de_azi(self):
        s = tehnic.serie("TGN").pana(date(2026, 11, 16))
        r = {x.familie: x for x in tehnic.azi(s, tehnic.bet_la_zi())}
        self.assertIn("30.10.2026", r[4].cifre)                       # BET completat din seria zilnică a indicilor
        self.assertEqual([r[k].semn for k in sorted(r)], ["0", "+", "—", "+", "—", "—", "−", "—", "0"])
        self.assertIn("pragul de ieșire (fundul recent − 2 × ATR) 82,57", r[3].cifre)
        self.assertIn("ciocanul 12.11.2026", r[8].cifre)
        # observația 3 a autorului, 17.11.2026: fiecare prescurtare, cu explicația în paranteză
        for k, prescurtari in {1: ("MA200", "ADX"), 2: ("12−1",), 3: ("ATR",), 4: ("BET",), 6: ("52S",),
                               7: ("OBV", "MFI"), 9: ("RSI", "%K")}.items():
            for x in prescurtari:
                self.assertRegex(r[k].cifre, re.escape(x) + r" \(", (k, x))

    def test_frecventa_spusa_ca_numar_de_cazuri(self):
        # observația 2 a autorului, 17.11.2026: „62% mai sus” se citește creștere de 62%; se spune „în 62 din 100 de
        # cazuri”, iar randamentul, cu „creștere” sau „scădere”
        s = tehnic.serie("TGN").pana(date(2026, 11, 16))
        txt = "\n".join(tehnic.text_urmari(tehnic.semne_azi(s, tehnic.bet_la_zi()) + tehnic.semne_figuri(s), s.tr))
        self.assertIsNone(re.search(r"\d+% mai sus|mediana [+−]", txt))
        self.assertIn("prețul era mai sus în 57 din 100 de cazuri (1256 din 2221), mediana: creștere de 0,9%", txt)
        self.assertIn("mai sus în 271 din 435 cazuri (62 din 100 de cazuri), mediana: creștere de 1,6%", txt)
        self.assertEqual((tehnic.schimbare(-0.003), tehnic.schimbare(0.0004), tehnic.schimbare(None)),
                         ("scădere de 0,3%", "nicio schimbare", "—"))


class Lipsurile(unittest.TestCase):
    """Ce lipsea la pasul 1 al planului tehnic (19.11.2026): Keltner, câte urcă / câte coboară, crucea mediilor,
    reacția la rezultate, divergența RSI; fiecare pe un exemplu socotit de mână."""

    def test_keltner(self):
        # închiderea 10 mereu, maximul 11, minimul 9: intervalul real 2 în fiecare zi, ATR 2, EMA 10 → 10 ± 2 × 2
        n = 40
        self.assertEqual(tuple(round(v, 9) for v in tehnic.keltner([11] * n, [9] * n, [10] * n)), (6, 10, 14))

    def test_seria_tinuta_minte_se_reciteste_dupa_scriere(self):
        cap = ",".join(istoric_actiuni.COLOANE)
        with tempfile.TemporaryDirectory() as d:
            def scrie(preturi):
                Path(d, "ZZZ.csv").write_text(cap + "\n" + "".join(
                    f"2026-11-{10 + i},{p},{p},{p},{p},1,1,1,{p}\n" for i, p in enumerate(preturi)), encoding="utf-8")
            scrie([1, 2])
            s = tehnic.serie("ZZZ", d)
            self.assertEqual(s.c, [1.0, 2.0])
            s.c.append(99.0)                                   # copia dată nu strică ce se ține minte
            self.assertEqual(tehnic.serie("ZZZ", d).c, [1.0, 2.0])
            scrie([1, 2, 30])
            self.assertEqual(tehnic.serie("ZZZ", d).c, [1.0, 2.0, 30.0])

    def test_avansuri(self):
        cap = ",".join(istoric_actiuni.COLOANE)
        with tempfile.TemporaryDirectory() as d:
            def scrie(nume, preturi, ultima):
                zile = [ultima - timedelta(days=len(preturi) - 1 - i) for i in range(len(preturi))]
                Path(d, nume).write_text(cap + "\n" + "".join(f"{z},1,1,1,1,1,1,1,{p}\n" for z, p in zip(zile, preturi)),
                                         encoding="utf-8")
            zi = date(2026, 11, 19)
            scrie("A.csv", [1, 2], zi)                       # a urcat
            scrie("B.csv", [2, 1], zi)                       # a coborât
            scrie("C.csv", [2, 2], zi)                       # la fel
            scrie("D.csv", [1, 5], zi - timedelta(days=1))   # netranzacționat azi
            scrie("E.csv", [3], zi)                          # o singură ședință
            self.assertEqual(tehnic.avansuri(d), (zi, 1, 1, 1))
            self.assertEqual(tehnic.avansuri(d, zi - timedelta(days=1)), (zi - timedelta(days=1), 1, 0, 0))
            scrie("C.csv", [2, 30], zi)                      # rescris: a urcat
            self.assertEqual(tehnic.avansuri(d), (zi, 2, 1, 0))

    def test_ultima_cruce(self):
        # media pe 2 și pe 3: sub până la indicele 5 (1,5 față de 1,67), peste de la 6 (2,5 față de 2)
        self.assertEqual(tehnic.ultima_cruce([5, 4, 3, 2, 1, 2, 3, 4, 5], 2, 3), (6, "aur"))
        self.assertIsNone(tehnic.ultima_cruce([1, 2, 3, 4, 5], 2, 3))

    def test_reactia_la_rezultate(self):
        zile = [date(2026, 11, 2) + timedelta(days=i) for i in range(10)]
        tr = [100, 100, 100, 110, 121, 121, 121, 121, 121, 121]
        bet = {d: 1000 + 10 * i for i, d in enumerate(zile)}
        # raportul în ziua 2: ședința de după (3) +10%; pe 2 ședințe (3, 4) +21%; BET 1040 / 1020 − 1
        r = tehnic.reactie_rezultate(zile, tr, [zile[2], zile[-1]], bet, n=2)
        self.assertEqual((r.raport, round(r.zi, 9), r.sedinte, round(r.dupa, 9)), (zile[2], 0.1, 2, 0.21))
        self.assertAlmostEqual(r.bet_dupa, 1040 / 1020 - 1)
        self.assertIsNone(tehnic.reactie_rezultate(zile, tr, [], bet))

    def test_divergenta_rsi(self):
        # vârfurile 1 (preț 3, RSI 80) și 3 (preț 4, RSI 70): prețul mai sus, RSI mai jos
        self.assertEqual(tehnic.divergenta_rsi([1, 3, 1, 4, 1], [None, 80, 50, 70, 50], k=1), ("de coborâre", 1, 3))
        self.assertIsNone(tehnic.divergenta_rsi([1, 3, 1, 4, 1], [None, 70, 50, 80, 50], k=1))

    def test_ziua_raportului_tgn(self):
        # semestrul I 2026: PDF-ul bvb.ro e din 13.08, seara; lista „Documente” zice 14.08. Analiza de azi ia 13.08;
        # probele închise își păstrează lista (intrare_iesire.rezultate_lui), cu 14.08.
        from mymoneylab import intrare_iesire
        azi_, proba = tehnic.rapoarte_publicate("TGN"), intrare_iesire.rezultate_lui("TGN")
        self.assertIn(date(2026, 8, 13), azi_)
        self.assertNotIn(date(2026, 8, 14), azi_)
        self.assertIn(date(2026, 8, 14), proba)


class Saptamanal(unittest.TestCase):
    """Trendul pe săptămâni (planul tehnic, pasul 4, ideea 4), ca informație: ultima ședință a fiecărei săptămâni,
    media pe 40 de săptămâni, panta față de acum 4."""

    def test_ultima_sedinta_din_saptamana(self):
        # luni–vineri, 50 de săptămâni: prețul = numărul săptămânii (1..50), vinerea cu +0,5
        luni = date(2024, 1, 1)
        zile, x = [], []
        for k in range(50):
            for j in range(5):
                zile.append(luni + timedelta(weeks=k, days=j))
                x.append(k + 1 + (0.5 if j == 4 else 0))
        st, zi, v, m = tehnic.trend_saptamanal(zile, x)
        self.assertEqual((st, zi, v), (tehnic.SUS, luni + timedelta(weeks=49, days=4), 50.5))
        self.assertAlmostEqual(m, sum(k + 1.5 for k in range(10, 50)) / 40)      # vinerile săptămânilor 11..50
        self.assertEqual(tehnic.trend_saptamanal(zile, [-v for v in x])[0], tehnic.JOS)

    def test_prea_scurt(self):
        zile = [date(2024, 1, 1) + timedelta(weeks=k) for k in range(43)]
        self.assertIsNone(tehnic.trend_saptamanal(zile, [1.0] * 43))

    def test_in_tabelul_de_azi_fara_sa_schimbe_semnul(self):
        s = tehnic.serie("TGN").pana(date(2026, 11, 19))
        r = tehnic.azi(s)[0]
        self.assertIn("pe săptămâni (informație, nu semn", r.cifre)
        self.assertEqual(r.semn, "0")                                             # fără direcție pe zile, ca înainte
