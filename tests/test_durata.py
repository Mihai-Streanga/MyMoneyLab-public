"""Durata și efectul edițiilor (zona 4): durata pe fluxuri, interpolarea, edițiile reale, R3606A în octombrie."""
import unittest
from datetime import date
from decimal import Decimal as D

from mymoneylab import durata, emisiuni, istoric_lipit, randament, zile_bursa
from mymoneylab.dobanda import Emisiune
from mymoneylab.istoric_bvb import Zi


def zi(z, mediu, volum=10):
    return Zi(z, "REGT", 1, volum, mediu * volum, mediu, mediu, mediu, mediu, mediu, D(0))


class Durata(unittest.TestCase):
    def test_un_singur_flux_are_durata_cat_timpul_pana_la_el(self):
        e = Emisiune("X", D("7"), date(2025, 6, 19), date(2027, 6, 19))
        dec = date(2026, 11, 4)
        brut, mac, dm = durata.durata_modificata(e, D(7), dec)
        t = D((e.scadenta - dec).days) / 365
        self.assertAlmostEqual(mac, t, places=20)
        self.assertAlmostEqual(dm, t / D("1.07"), places=20)
        self.assertAlmostEqual(brut, D(107) / D("1.07") ** t, places=20)

    def test_prima_ordine_prezice_repretuirea(self):
        e = Emisiune("R3606A", D("7.6"), date(2026, 6, 25), date(2036, 6, 25))
        dec, y, dy = date(2026, 9, 24), D("7.6"), D("0.01")
        brut, _, dm = durata.durata_modificata(e, y, dec)
        miscare = randament.pret_net(e, y + dy, dec) - randament.pret_net(e, y, dec)
        # la un punct de bază, convexitatea rămâne sub o miime din mișcare
        self.assertAlmostEqual(miscare / (-dm * dy / 100 * brut), 1, delta=D("0.001"))


class Interpolare(unittest.TestCase):
    def test_liniar_intre_termene_constant_in_afara(self):
        n = {2: D("6.3"), 4: D("6.9"), 10: D("7.5")}
        for t, r in ((1, "6.3"), (2, "6.3"), (3, "6.6"), (7, "7.2"), (12, "7.5")):
            self.assertEqual(durata.interpoleaza(n, D(t)), D(r))


class EditiiReale(unittest.TestCase):
    def setUp(self):
        self.lista = emisiuni.din_2025(emisiuni.incarca())
        self.grupuri = durata.grupuri(self.lista)
        self.editii = {e.inceput: e for e in emisiuni.editii()}

    def test_octombrie_fata_de_septembrie_fara_seriile_plus_1(self):
        i = durata.grupul_editiei(self.editii[date(2026, 10, 2)], self.grupuri)
        g, prec = self.grupuri[i], self.grupuri[i - 1]
        self.assertEqual(g.emisa, date(2026, 10, 14))
        self.assertEqual(g.dobanzi, {2: D("6.6"), 4: D("7.15"), 10: D("7.75")})
        self.assertEqual(prec.dobanzi, {2: D("6.3"), 4: D("6.9"), 10: D("7.5")})

    def test_noiembrie_are_emisiunile_ei(self):
        # până la listarea lor (19.11.2026) grupul lipsea; acum ediția din noiembrie are emisiunile ei
        self.assertIsNotNone(durata.grupul_editiei(self.editii[date(2026, 11, 6)], self.grupuri))

    def test_r3606a_in_octombrie(self):
        # SPEC, zona 4: Dm ≈6,7, scădere estimată ≈1,7%, observat ≈1,8 puncte. Recalculat independent,
        # în float: y 7,6032, D 7,1077, Dm 6,6055, estimat −1,6807 lei (−1,6514%).
        ed = self.editii[date(2026, 10, 2)]
        i = durata.grupul_editiei(ed, self.grupuri)
        ist = {"R3606A": istoric_lipit.incarca("R3606A")}
        (x,), _ = durata.efecte(ed, self.grupuri[i], self.grupuri[i - 1], self.lista, ist, zile_bursa.incarca())
        self.assertEqual((x.zi_ref, x.pret), (date(2026, 9, 22), D("99.8833")))
        self.assertAlmostEqual(x.modificata, D("6.6055"), places=4)
        self.assertAlmostEqual(x.estimat(x.delta_editie), D("-1.6807"), places=4)
        self.assertLess(x.observat[0], D("-1.7"))


class Fereastra(unittest.TestCase):
    def test_pretul_vechi_sau_fara_volum_nu_intra(self):
        zile = [zi(date(2026, 9, 1), D(100)), zi(date(2026, 9, 10), D(99), volum=0)]
        self.assertEqual(durata._pana_la(zile, date(2026, 9, 8)).zi, date(2026, 9, 1))
        self.assertIsNone(durata._pana_la(zile, date(2026, 9, 9)))
        self.assertIsNone(durata._pana_la(zile, date(2026, 9, 12)))


class VolumInEditie(unittest.TestCase):
    # SPEC, ipoteza portantă: dacă volumul din zilele edițiilor acoperea ~48 de titluri
    def test_zi_acoperita_numai_cu_volumul_cat_cantitatea_zilei(self):
        # la 100 de lei pe titlu și comision 0, 5.000 de lei cumpără 50 de titluri
        zile = [zi(date(2026, 10, 1), D(100), volum=50), zi(date(2026, 10, 2), D(100), volum=49)]
        bursa = [date(2026, 10, 1), date(2026, 10, 2), date(2026, 10, 5)]   # 5.10: fără tranzacții
        self.assertEqual(durata._acoperite(zile, bursa, D(5000), D(0)), (1, 3))

    def test_octombrie_pe_istoric(self):
        lista = emisiuni.din_2025(emisiuni.incarca())
        ed, = [e for e in emisiuni.editii() if e.inceput == date(2026, 10, 2)]
        grupuri_ = durata.grupuri(lista)
        i = durata.grupul_editiei(ed, grupuri_)
        istorice = {s: istoric_lipit.incarca(s) for s in istoric_lipit.simboluri() if s in lista}
        calendar = zile_bursa.incarca()
        rez, _ = durata.efecte(ed, grupuri_[i], grupuri_[i - 1], lista, istorice, calendar)
        sfarsit = date(2026, 10, 30)
        ferestre = [durata.fereastra_editiei(e) for e in emisiuni.editii()]
        inceputuri = {s: max(istoric_lipit.inceput(s), lista[s].listare) for s in istorice}
        vol, afara = durata.volum_in_editie(ed, rez, istorice, calendar, ferestre, sfarsit, inceputuri)
        self.assertEqual(set(vol), {x.simbol for x in rez})
        # fereastra: 2.10 … 29.10, 20 de zile de bursă, pe fiecare emisiune
        self.assertEqual({n for _, n in vol.values()}, {20})
        self.assertTrue(all(0 <= k <= n for k, n in vol.values()))
        self.assertGreater(afara[1], 0)


if __name__ == "__main__":
    unittest.main()
