"""Calculatorul ordinului: exemplele zonei 1 din SPEC, ordinul de probă, formulele la vedere, refuzurile."""
import re
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import calculator, costuri, curs_bnr
from mymoneylab.dobanda import Emisiune
from mymoneylab.emisiuni import Listare

ZI = date(2026, 11, 2)


def _text(c) -> str:
    return "\n".join(calculator.text(c))


class ExempleleDinSpec(unittest.TestCase):
    def test_a_actiuni(self):
        # 100 de acțiuni la 10 lei, curs 5,34 → cumpărare 1.006,00 lei; break-even 10,1145
        c = calculator.calculeaza(100, D(10), profil=calculator.ACTIUNI, curs=D("5.34"))
        v, = c.variante
        self.assertEqual(costuri.rotunjeste(v.cumparare.total, 2), D("1006.00"))
        self.assertEqual(costuri.rotunjeste(v.break_even, 4), D("10.1145"))
        t = _text(c)
        self.assertIn("comisionul = 0,38% × 1.000,0000 = 3,8000", t)
        self.assertIn("fixul = 0,30 × 5,3400 = 1,6020", t)
        self.assertIn("Cursul: 5,3400 lei/euro, dat de autor.", t)

    def test_rotunjirea_comisionului_nu_mai_e_deschisa(self):
        """B48: Helpdesk brokerului, 11.11.2026: comisionul nu se rotunjește; „Nu acoperă” nu-l mai pomenește."""
        t = _text(calculator.calculeaza(48, D("100.50"), profil=calculator.DIN_2025, dobanda_=D(3), dobanda_vanzare=D(4)))
        self.assertIn("Nu acoperă: reducerea de ziua de naștere", t)
        self.assertNotIn("rotunjirea comisionului", t)

    def test_b_fidelis_din_2025(self):
        # 48 de titluri la 100,50, dobânda 3,00 la cumpărare și 4,00 la vânzare → 100,71, pe valoarea cu dobândă
        c = calculator.calculeaza(48, D("100.50"), profil=calculator.DIN_2025, dobanda_=D(3), dobanda_vanzare=D(4))
        self.assertEqual(costuri.rotunjeste(c.variante[0].break_even, 2), D("100.71"))
        self.assertEqual(c.baza, costuri.BAZA_CU_DOBANDA)

    def test_c_fixul_pe_ambele_reguli_bnr(self):
        # exemplul c) din SPEC era Fidelis de dinainte de 2025, scos din aplicație (11.11.2026); fixul de
        # 0,3 euro rămâne la acțiuni, deci și cele două reguli ale cursului BNR (datoria 4)
        c = calculator.calculeaza(100, D(10), profil=calculator.ACTIUNI, zi=ZI)
        self.assertEqual(len(c.variante), 2)   # 2.11 și 30.10 au cursuri diferite: regula zilei e deschisă
        self.assertEqual({v.curs[0].regula for v in c.variante}, set(curs_bnr.REGULI))
        self.assertIn("regula zilei e deschisă, datoria 4", _text(c))

    def test_fidelis_vechi_refuzat(self):
        with self.assertRaisesRegex(ValueError, "înainte de 2025"):
            calculator.calculeaza(1, D(100), simbol="R2612A", zi=ZI)


class OrdinulDeProba(unittest.TestCase):
    def test_r3202a(self):
        # 2 × 98,00, cumpărat 2.11.2026, decontare 4.11; dobânda 7,25 × 259 / 365; comisionul 0,21 pe valoarea cu dobânda
        c = calculator.calculeaza(2, D(98), simbol="R3202A", zi=ZI)
        self.assertEqual((c.decontare, c.profil.cheie), (date(2026, 11, 4), calculator.DIN_2025))
        self.assertEqual(c.dobanda, D("7.25") * 259 / 365)
        v, = c.variante
        self.assertEqual(costuri.rotunjeste(v.cumparare.comision, 2), D("0.21"))
        t = _text(c)
        self.assertIn("5,1445 lei pe titlu = 7,2500 × 259 / 365", t)
        # brutul pe titlu la ban (decizia autorului): 98 + 5,1445 = 103,14; 2 × 103,14 = 206,28, ca notificarea, și
        # totalul 206,4863, la ban 206,49, ca platforma
        self.assertEqual(v.cumparare.dobanda, D("10.28"))
        self.assertEqual(costuri.rotunjeste(v.cumparare.total, 2), D("206.49"))
        self.assertIn("2 × (103,14 − 98,0000) = 10,2800", t)
        self.assertIn("comisionul = 0,10% × (196,0000 + 10,2800) = 0,2063", t)
        self.assertIn("Fără ziua vânzării: dobânda la vânzare = cea la cumpărare", t)
        self.assertIn("3. Profitul: fără prețul de vânzare nu se calculează.", t)

    def test_profitul_si_formula_break_even_ului(self):
        c = calculator.calculeaza(2, D(98), D("98.50"), simbol="R3202A", zi=ZI, zi_vanzare=date(2026, 11, 20))
        v, = c.variante
        r = v.rezultat
        self.assertEqual(r.net, r.vanzare.total - r.cumparare.total)
        self.assertAlmostEqual(r.dobanda, 2 * D("7.25") * 20 / 365, places=20)   # decontările 4.11 și 24.11
        t = _text(c)
        self.assertIn(f"Profitul operațional: {calculator._n(r.din_pret, 4)} ", t)
        self.assertIn(f"Profitul net total: {calculator._n(r.net, 4)} ", t)
        # operațional + cuponul = totalul
        self.assertEqual(r.din_pret + r.dobanda, r.net)
        # K și S, cum le scrie textul, dau break-even-ul din costuri.py
        # K și S, cum le scrie textul, dau punctul de plecare: cu brutul la ban, break-even-ul e pe grila de 4 zecimale,
        # la cel mult un ban pe titlu de el
        k, q, rata = re.search(r"S = K .*? = (\S+) / \((\d+) × \(1 − (\S+)\)\)", t).groups()
        k, rata = (D(x.replace(",", ".")) for x in (k, rata))
        self.assertLess(abs(k / (int(q) * (1 - rata)) - v.break_even), D("0.01"))
        self.assertEqual(v.break_even, v.break_even.quantize(costuri.PAS_PRET))
        d = dict(dobanda_cumparare=c.dobanda, dobanda_vanzare=c.dobanda_vanzare, baza=c.baza, brut_la_ban=True)
        self.assertGreaterEqual(costuri.profit(c.profil, 2, D(98), v.break_even, **d).din_pret, 0)
        self.assertLess(costuri.profit(c.profil, 2, D(98), v.break_even - costuri.PAS_PRET, **d).din_pret, 0)

    def test_profitul_la_tinta(self):
        # R3608A, 49 × 98,00, ținta 0,03% (captura autorului): la prețul țintei în sus la 4 zecimale, din preț
        # e cel puțin 0,03% din cumpărare, iar cu un pas mai jos, sub
        c = calculator.calculeaza(49, D(98), simbol="R3608A", zi=ZI, zi_vanzare=date(2026, 11, 3), tinta=D("0.03"))
        v, = c.variante
        lim, r = v.la_tinta
        self.assertEqual(lim, D("98.2223"))
        prag = D("0.0003") * v.cumparare.total
        self.assertGreaterEqual(r.din_pret, prag)
        sub = costuri.profit(c.profil, 49, D(98), lim - D("0.0001"), dobanda_cumparare=c.dobanda,
                             dobanda_vanzare=c.dobanda_vanzare, baza=c.baza, brut_la_ban=True)
        self.assertLess(sub.din_pret, prag)
        scurt = dict(calculator.pe_scurt(c))
        self.assertIn("Vânzarea la ținta 0,03%, la 98,2223", scurt)
        self.assertEqual(scurt["Profitul operațional"], "+1,47 lei, +0,03%")
        # la țintă, ca la vânzare: valoarea, dobânda, comisionul și cele trei profituri (cererea autorului)
        self.assertIn("Profitul din cupon", scurt)
        self.assertIn("Profitul net total", scurt)

    def test_profitul_in_procente_si_pe_scurt(self):
        # R2710B, 49 × 100,90, vândut la 101,20 pe 13.11 (cererea autorului): procentele, refăcute în float
        c = calculator.calculeaza(49, D("100.9"), D("101.2"), simbol="R2710B", zi=ZI, zi_vanzare=date(2026, 11, 13))
        r = c.variante[0].rezultat
        net, din_pret, total = (float(x) for x in (r.net, r.din_pret, r.cumparare.total))
        t = _text(c)
        self.assertIn(f"{100 * net / total:+.2f}%".replace(".", ",") + " din totalul cumpărării = total", t)
        self.assertIn(f"{100 * din_pret / total:+.2f}%".replace(".", ",") + " din totalul cumpărării = operațional", t)
        scurt = dict(calculator.pe_scurt(c))
        self.assertEqual(scurt["Cumpărarea"], calculator._n(r.cumparare.total, 2) + " lei")
        self.assertEqual(scurt["Profitul net total"],
                         f"{calculator._n(r.net, 2, True)} lei, {100 * net / total:+.2f}%".replace(".", ","))
        # de sus în jos: operațional, cuponul, totalul (cererea autorului)
        etichete = [e for e, _ in calculator.pe_scurt(c)]
        # cumpărarea și vânzarea, cu tot din ce se fac: valoarea, dobânda, comisionul
        self.assertEqual(etichete.count("comisionul"), 2)
        comisioane = [v for e, v in calculator.pe_scurt(c) if e == "comisionul"]
        self.assertEqual(comisioane, [f"+{calculator._n(r.cumparare.comision, 2)} lei",
                                      f"−{calculator._n(r.vanzare.comision, 2)} lei"])
        self.assertEqual(etichete[-3:], ["Profitul operațional", "Profitul din cupon", "Profitul net total"])
        # fără dobândă (acțiunile), nici rândurile ei; două cursuri, două valori
        scurt = dict(calculator.pe_scurt(calculator.calculeaza(100, D(10), D(11), profil="actiuni_bvb", zi=ZI)))
        self.assertNotIn("dobânda acumulată", scurt)
        self.assertNotIn("Profitul din cupon", scurt)
        self.assertIn("Profitul net total", scurt)
        self.assertEqual(scurt["Cursul"].count(" / "), 1)

    def test_tinta_de_profit_din_pret(self):
        # întrebarea autorului, 3.11.2026: cele 2 R3202A, 3% din totalul cumpărării, fără dobândă
        c = calculator.calculeaza(2, D(98), simbol="R3202A", zi=ZI, zi_vanzare=date(2026, 11, 4), tinta=D(3))
        v, = c.variante
        self.assertEqual(v.pret_tinta, D("101.3008"))      # pe grila de 4 zecimale, cu brutul la ban
        k = dict(dobanda_cumparare=c.dobanda, dobanda_vanzare=c.dobanda_vanzare, baza=c.baza, brut_la_ban=True)
        tinta = D("0.03") * v.cumparare.total
        self.assertGreaterEqual(costuri.profit(c.profil, 2, D(98), v.pret_tinta, **k).din_pret, tinta)
        self.assertLess(costuri.profit(c.profil, 2, D(98), v.pret_tinta - costuri.PAS_PRET, **k).din_pret, tinta)
        self.assertIn("3,00% × 206,4863 = 6,1946 lei", _text(c))
        self.assertEqual(costuri.pret_tinta(c.profil, 2, D(98), D(0), **k), v.break_even)
        self.assertIsNone(calculator.calculeaza(2, D(98), simbol="R3202A", zi=ZI).variante[0].pret_tinta)


class LaScadenta(unittest.TestCase):
    # cererea autorului: ținut până la scadență, nominalul și cupoanele, fără vânzare
    def test_ordinul_de_proba_tinut_pana_la_capat(self):
        c = calculator.calculeaza(2, D(98), simbol="R3202A", zi=date(2026, 10, 27), la_scadenta=True)
        r = c.variante[0].la_scadenta
        self.assertEqual(c.scadenta, (date(2032, 2, 18), tuple(date(a, 2, 18) for a in range(2027, 2033))))
        self.assertEqual((r.vanzare.valoare, r.vanzare.dobanda, r.vanzare.comision), (D(200), D(87), D(0)))
        self.assertEqual(r.net, D(287) - r.cumparare.total)
        self.assertEqual(r.dobanda, D(87) - r.cumparare.dobanda)
        self.assertAlmostEqual(r.din_pret, D(200) - D(196) - r.cumparare.comision, places=20)
        t = _text(c)
        self.assertIn("3. La scadență, 18.02.2032: 287,0000 (la ban 287,00) lei = nominalul + cupoanele = "
                      "2 × 100 + 2 × 7,2500 × 6", t)
        self.assertIn("Profitul net total: 80,7339 (la ban 80,73) lei", t)
        self.assertIn(("La scadență, 18.02.2032", "287,00 lei"), calculator.pe_scurt(c))

    def test_pe_an(self):
        # cererea autorului: la scadență, și pe an; reinvestit la y, încasatul e prețul brut × (1 + y)^(zile / 365),
        # deci pe an iese y minus cât apasă comisionul
        c = calculator.calculeaza(2, D(98), simbol="R3202A", zi=date(2026, 10, 27), la_scadenta=True)
        v, = c.variante
        anual, reinvestit, anual_r = v.pe_an
        exp = D(365) / (date(2032, 2, 18) - date(2026, 10, 29)).days
        self.assertAlmostEqual(anual, ((D(287) / v.cumparare.total) ** exp - 1) * 100, places=20)
        brut = v.cumparare.valoare + 2 * c.dobanda          # brutul exact; cel plătit e rotunjit la ban pe titlu
        self.assertAlmostEqual(reinvestit, brut * (1 + c.y / 100) ** (1 / exp), places=8)
        self.assertLess(anual_r, c.y)
        self.assertLess(c.y - anual_r, D("0.05"))
        t = _text(c)
        self.assertIn("Pe an: +6,42% (anual) = (încasat / totalul cumpărării)^(365 / zile) − 1 = "
                      "(287,0000 / 206,2661)^(365 / 1938) − 1", t)
        self.assertIn("+7,68% (anual)", t)
        s = calculator.pe_scurt(c)
        self.assertIn(("Profitul net total", "+80,73 lei, +39,14%; +6,42% (anual)"), s)
        self.assertIn(("cupoanele reinvestite la 7,71%", "+7,68% (anual)"), s)

    def test_cuponul_de_dupa_data_de_referinta_nu_se_incaseaza(self):
        e = Emisiune("X", D(7), date(2025, 11, 20), date(2027, 11, 20), (date(2026, 11, 3),))
        c = calculator.calculeaza(1, D(100), simbol="X", zi=ZI, la_scadenta=True,
                                  lista={"X": Listare(e, date(2025, 11, 25), 1, "RON")})
        self.assertEqual(c.scadenta[1], (date(2027, 11, 20),))
        self.assertIn("(cel din 20.11.2026 nu: decontarea e după data lui de referință)", _text(c))
        self.assertLess(c.variante[0].la_scadenta.cumparare.dobanda, 0)

    def test_nu_e_o_vanzare(self):
        for k in (dict(zi_vanzare=date(2026, 11, 20)), dict(pret_vanzare=D(99)), dict(tinta=D(1))):
            with self.subTest(k), self.assertRaisesRegex(ValueError, "nu e o vânzare"):
                calculator.calculeaza(2, D(98), simbol="R3202A", zi=ZI, la_scadenta=True, **k)
        with self.assertRaisesRegex(ValueError, "cere emisiunea"):
            calculator.calculeaza(2, D(98), profil=calculator.DIN_2025, la_scadenta=True)


class Refuzurile(unittest.TestCase):
    def test_cuponul_intre_cumparare_si_vanzare(self):
        # până la 8.11.2026, refuzat („costuri.profit nu-l numără”); acum se numără (cererea autorului): dobânda la
        # vânzare − la cumpărare + cuponul = cuponul × zilele deținute / 365
        e = Emisiune("X", D(7), date(2025, 11, 20), date(2030, 11, 20), (date(2026, 11, 11),))
        c = calculator.calculeaza(1, D(100), D(101), simbol="X", zi=ZI, zi_vanzare=date(2026, 12, 2),
                                  lista={"X": Listare(e, date(2025, 11, 25), 1, "RON")})
        self.assertEqual(c.cupoane_incasate, (date(2026, 11, 20),))
        r = c.variante[0].rezultat
        self.assertAlmostEqual(r.dobanda, D(7) * (c.decontare_vanzare - c.decontare).days / 365, places=20)
        self.assertEqual(r.cupoane, D(7))
        self.assertIn("+ cupoanele încasate", _text(c))

    def test_intrarile_gresite(self):
        for k, mesaj in ((dict(cantitate=0, pret=D(1), profil=calculator.DIN_2025), "cantitatea"),
                         (dict(cantitate=1, pret=D(-1), profil=calculator.DIN_2025), "prețul"),
                         (dict(cantitate=1, pret=D(1)), "profilul lipsește"),
                         (dict(cantitate=1, pret=D(1), profil=calculator.ACTIUNI, dobanda_=D(1)), "n-au dobândă"),
                         (dict(cantitate=1, pret=D(1), profil=calculator.ACTIUNI), "cere cursul"),
                         (dict(cantitate=1, pret=D(1), simbol="R3202A"), "ziua cumpărării"),
                         (dict(cantitate=1, pret=D(1), simbol="R3202A", zi=ZI, dobanda_=D(1)), "nu se dă de mână"),
                         (dict(cantitate=1, pret=D(1), simbol="R3202A", profil=calculator.ACTIUNI, zi=ZI), "profilul"),
                         (dict(cantitate=1, pret=D(1), simbol="R9999Z", zi=ZI), "R9999Z"),
                         (dict(cantitate=1, pret=D(1), profil=calculator.DIN_2025, zi=ZI,
                               zi_vanzare=date(2026, 10, 1)), "înaintea cumpărării")):
            with self.subTest(mesaj):
                c, p = k.pop("cantitate"), k.pop("pret")
                with self.assertRaisesRegex(ValueError, mesaj):
                    calculator.calculeaza(c, p, **k)

    def test_intra_day_numai_in_aceeasi_zi(self):
        k = dict(profil=calculator.ACTIUNI, curs=D("5.34"), zi=ZI)
        self.assertTrue(calculator.calculeaza(100, D(10), D(11), zi_vanzare=ZI, **k).aceeasi_zi)
        self.assertFalse(calculator.calculeaza(100, D(10), D(11), zi_vanzare=date(2026, 11, 3), **k).aceeasi_zi)
        self.assertIn("comisionul 0,35% din valoare (intra-day",
                      _text(calculator.calculeaza(100, D(10), D(11), zi_vanzare=ZI, **k)))

    def test_fara_recomandari(self):
        t = _text(calculator.calculeaza(2, D(98), D(99), simbol="R3202A", zi=ZI, zi_vanzare=date(2026, 11, 20)))
        self.assertNotIn("recomand", t.lower().replace("fără recomandări", ""))
        self.assertFalse(re.search(r"\d\.\d{4}", re.sub(r"\d\d\.\d\d\.\d{4}", "", t)),
                         "numerele se scriu cu virgulă; zilele, ZZ.LL.AAAA")


class InTranse(unittest.TestCase):
    """O poziție cumpărată în tranșe (R3202A, 2 + 10 titluri; prețurile celei de-a doua, sintetice)."""
    L = ((date(2026, 11, 2), D("98.00"), 2), (date(2026, 11, 5), D("97.50"), 10))
    ZV = date(2026, 11, 9)

    def calc(self, loturi=L, pret=D("98.10"), **k):
        return calculator.calculeaza_loturi(loturi, pret, simbol="R3202A", zi_vanzare=self.ZV, **k)

    def test_totalul_e_suma_transelor(self):
        c = self.calc(tinta=D("0.3"))
        separat = [calculator.calculeaza(q, p, simbol="R3202A", zi=z, zi_vanzare=self.ZV) for z, p, q in self.L]
        self.assertEqual(c.variante[0].cumparare.total, sum(x.variante[0].cumparare.total for x in separat))
        self.assertEqual((c.cantitate, c.pret), (12, D("97.5833")))

    def test_tinta_e_cel_mai_mic_pret_care_o_atinge(self):
        v = self.calc(tinta=D("0.3")).variante[0]
        tinta = D("0.3") / 100 * v.cumparare.total
        self.assertGreaterEqual(v.la_tinta[1].din_pret, tinta)
        jos = self.calc(pret=v.la_tinta[0] - calculator.PAS_PRET).variante[0].rezultat
        self.assertLess(jos.din_pret, tinta)
        self.assertLess(self.calc(pret=v.break_even - calculator.PAS_PRET).variante[0].rezultat.din_pret, 0)

    def test_transe_identice_ca_o_cumparare(self):
        unu = calculator.calculeaza(12, D("98.00"), D("98.10"), simbol="R3202A", zi=date(2026, 11, 2),
                                    zi_vanzare=self.ZV, tinta=D("0.3")).variante[0]
        doua = self.calc(((date(2026, 11, 2), D("98.00"), 2), (date(2026, 11, 2), D("98.00"), 10)),
                         tinta=D("0.3")).variante[0]
        self.assertEqual((unu.la_tinta[0], unu.break_even, unu.cumparare.total, unu.rezultat.net),
                         (doua.la_tinta[0], doua.break_even, doua.cumparare.total, doua.rezultat.net))

    def test_dobanda_ta_pe_toate_transele(self):
        c = self.calc()
        separat = [calculator.calculeaza(q, p, D("98.10"), simbol="R3202A", zi=z, zi_vanzare=self.ZV)
                   for z, p, q in self.L]
        self.assertAlmostEqual(calculator.dobanda_detinere(c), sum(calculator.dobanda_detinere(x) for x in separat),
                               places=20)

    def test_vanzarea_partiala_e_pe_costul_mediu(self):
        tot = self.calc().variante[0].cumparare.total
        self.assertEqual(self.calc(cantitate=5).variante[0].cumparare.total, tot * 5 / 12)
        with self.assertRaises(ValueError):
            self.calc(cantitate=13)

    def test_o_singura_transa_trece_prin_calculeaza(self):
        z, p, q = self.L[0]
        self.assertEqual(self.calc((self.L[0],), tinta=D("0.3")),
                         calculator.calculeaza(q, p, D("98.10"), simbol="R3202A", zi=z, zi_vanzare=self.ZV,
                                               tinta=D("0.3")))


if __name__ == "__main__":
    unittest.main()
