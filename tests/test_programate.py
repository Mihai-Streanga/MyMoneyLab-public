"""Descărcările programate la oră (B35): orele din Task Scheduler față de liniile jurnalului, pe date sintetice."""
import json
import subprocess
import tempfile
import unittest
from datetime import date, datetime, time
from pathlib import Path

from mymoneylab import programate as p

SARCINI = json.dumps([
    {"Nume": "MyMoneyLab seara", "Ultima": "2026-11-10T22:00:01", "Cod": 1,
     "Ore": [{"Start": "2026-11-02T18:15:00+02:00", "Zile": 62}, {"Start": "2026-11-02T22:00:00+02:00", "Zile": 62}]},
    {"Nume": "MyMoneyLab dimineata", "Ultima": "2026-11-11T10:15:01", "Cod": 0,
     "Ore": [{"Start": "2026-11-10T10:15:00+02:00", "Zile": 62}]},
])
JURNAL = """2026-11-09T18:19:42  21 descărcate din API, 55 erori; R2706A: eroare: rândul zilei lipsește
2026-11-09T22:00:04  1 descărcate din API, 0 erori; bucla: scrisă; confirmări: 12, cu net: 12, erori: 2
2026-11-10T07:33:39  nu e zi de bursă
2026-11-10T10:19:27  dimineața: 76 descărcate din API, 0 erori; bucla: scrisă
2026-11-10T18:19:36  22 descărcate din API, 0 erori; bucla: scrisă
2026-11-11T10:19:35  dimineața: 76 descărcate din API, 0 erori; bucla: scrisă
"""
ACUM = datetime(2026, 11, 11, 12, 0)


class Judecata(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ore, cls.sarcini = p.citeste_sarcini(SARCINI)
        with tempfile.TemporaryDirectory(prefix="tmp-programate-") as d:
            (Path(d) / "jurnal.txt").write_text(JURNAL, encoding="utf-8")
            cls.linii = p.citeste_jurnal(Path(d) / "jurnal.txt")
        cls.zile = p.judeca(cls.ore, cls.linii, [date(2026, 11, 9), date(2026, 11, 10), date(2026, 11, 11)], ACUM)

    def stari(self, i):
        return [(o.ora.strftime("%H:%M"), l[0].strftime("%H:%M") if l else None, s) for o, l, s in self.zile[i].rulari]

    def test_orele_din_task_scheduler(self):
        self.assertEqual([o.ora for o in self.ore], [time(10, 15), time(18, 15), time(22, 0)])
        self.assertEqual(self.ore[0].zile, frozenset(range(5)))           # 62: luni–vineri
        self.assertEqual(self.ore[0].de_la, date(2026, 11, 10))

    def test_inainte_de_inceputul_sarcinii_nu_se_judeca(self):
        self.assertEqual(self.stari(0), [("18:15", "18:19", ""), ("22:00", "22:00", "")])   # fără 10:15 pe 9.11

    def test_lipsa_si_in_afara_orelor(self):
        self.assertEqual(self.stari(1), [("10:15", "10:19", ""), ("18:15", "18:19", ""), ("22:00", None, "")])
        self.assertEqual([l[0].strftime("%H:%M") for l in self.zile[1].in_afara], ["07:33"])

    def test_orele_neajunse_azi(self):
        self.assertEqual(self.stari(2), [("10:15", "10:19", ""), ("18:15", None, "încă nu"), ("22:00", None, "încă nu")])

    def test_rularea_scrisa_in_primele_30_de_minute(self):
        """B39: la 19:20, linia de la 19:03 e rularea de la 19:00, nu „încă nu” și nici „în afara orelor”."""
        ora = p.Ora("seara", time(19, 0), frozenset(range(5)), date(2026, 11, 2))
        linie = (datetime(2026, 11, 11, 19, 3, 20), "53 descărcate din API, 0 erori")
        z = p.judeca([ora], [linie], [date(2026, 11, 11)], datetime(2026, 11, 11, 19, 20))[0]
        self.assertEqual(z.rulari, [(ora, linie, "")])
        self.assertEqual(z.in_afara, [])
        z = p.judeca([ora], [], [date(2026, 11, 11)], datetime(2026, 11, 11, 19, 20))[0]
        self.assertEqual(z.rulari, [(ora, None, "încă nu")])

    def test_erorile(self):
        self.assertTrue(p.cu_erori("21 descărcate din API, 55 erori"))
        self.assertTrue(p.cu_erori("confirmări: 12, cu net: 12, erori: 2"))
        self.assertTrue(p.cu_erori("dimineața: legătura din API: [Errno 11001]; nedescărcat"))
        self.assertFalse(p.cu_erori("76 descărcate din API, 0 erori; bucla: scrisă"))
        self.assertFalse(p.cu_erori("confirmări: 12, cu net: 12, erori: 0"))
        self.assertEqual(p.bucatile_cu_erori(self.linii[1][1]), "confirmări: 12, cu net: 12, erori: 2")

    def test_textul(self):
        rez = p.text(self.zile, self.sarcini)
        self.assertIn("1 lipsă, 2 cu erori (reluate cu bine în aceeași zi: 1; rămase: 1).", rez[0])
        self.assertEqual(rez[1], "09.11.2026: 18:15 la 18:19 (cu erori, reluate cu bine la 22:00); "
                                 "22:00 la 22:00 (cu erori, rămase)")
        self.assertEqual(rez[2], "10.11.2026: 10:15 la 10:19; 18:15 la 18:19; 22:00 LIPSEȘTE; în afara orelor: 07:33")
        self.assertIn("  09.11.2026 22:00: confirmări: 12, cu net: 12, erori: 2", rez)
        self.assertIn("  MyMoneyLab seara: 10.11.2026 22:00, codul 1 — NU s-a încheiat bine", rez)

    def test_reluate_si_ramase(self):
        """B54: „rândul zilei lipsește” la 18:15, reparat la 19:03, nu e o problemă rămasă; R3610A și confirmările, da."""
        l = lambda h, m, t: (datetime(2026, 11, 11, h, m), t)
        seara = l(18, 19, "23 descărcate din API, 2 erori; R2706A: eroare: rândul zilei lipsește; R3610A: eroare: "
                          "rândul zilei lipsește; confirmări: 12, cu net: 12, erori: 2")
        la_19 = l(19, 3, "53 descărcate din API, 1 erori; R3610A: eroare: Trades dă 14 execuții; bucla: scrisă; "
                         "confirmări: 12, cu net: 12, erori: 2")
        la_22 = l(22, 0, "1 descărcate din API, 0 erori; confirmări: 12, cu net: 12, erori: 0")
        self.assertEqual(p.unitati(seara[1]), {("descărcarea", "R2706A"), ("descărcarea", "R3610A"), ("confirmări", None)})
        self.assertEqual(p.reluari(seara, (seara, la_19)), (datetime(2026, 11, 11, 19, 3), 1, 2))
        self.assertEqual(p.reluari(seara, (seara, la_19, la_22)), (datetime(2026, 11, 11, 22, 0), 3, 0))
        # numărătoarea fără nume nu repară nimic din felul ei
        self.assertEqual(p.reluari(seara, (seara, l(19, 3, "2 descărcate din API, 1 erori")))[1:], (0, 3))
        nedesc = l(10, 19, "dimineața: legătura din API: [Errno 11001]; nedescărcat")
        self.assertEqual(p.reluari(nedesc, (nedesc, l(10, 40, "dimineața: 76 descărcate din API, 0 erori"))),
                         (datetime(2026, 11, 11, 10, 40), 1, 0))
        z = p.judeca([p.Ora("s", time(18, 15), frozenset(range(5))), p.Ora("s", time(19, 0), frozenset(range(5)))],
                     [seara, la_19], [date(2026, 11, 11)], datetime(2026, 11, 11, 23, 0))
        rez = p.text(z, [])
        self.assertIn("2 cu erori (reluate cu bine în aceeași zi: 0; rămase: 2)", rez[0])
        self.assertEqual(rez[1], "11.11.2026: 18:15 la 18:19 (cu erori: reluate cu bine până la 19:03: 1; rămase: 2); "
                                 "19:00 la 19:03 (cu erori, rămase)")

    def test_standby_la_ora_lipsa(self):
        """B55: jurnalul Windows (Kernel-Power 506/507) spune dacă mașina dormea la ora ratată (6.11.2026, 10:15)."""
        ev = p.citeste_standby("2026-11-06T10:53:08 506 12\n2026-11-06T10:53:08 507 11\n2026-11-06T08:54:02 506 10\n"
                               "2026-11-06T13:20:24 506 14\n2026-11-06T11:00:44 507 13\n")
        self.assertEqual(ev[1:3], [(datetime(2026, 11, 6, 10, 53, 8), False), (datetime(2026, 11, 6, 10, 53, 8), True)])
        self.assertEqual(p.standby(ev, datetime(2026, 11, 6, 10, 15)), "în standby de la 08:54 până la 10:53")
        self.assertEqual(p.standby(ev, datetime(2026, 11, 6, 12, 0)), "fără standby în jurnalul Windows")
        self.assertEqual(p.standby(ev, datetime(2026, 11, 6, 22, 0)), "în standby de la 13:20, fără ieșire în jurnal")
        self.assertEqual(p.standby(ev, datetime(2026, 11, 7, 10, 15)),
                         "în standby de la 06.11.2026 13:20, fără ieșire în jurnal")
        self.assertEqual(p.standby([], datetime(2026, 11, 6, 10, 15)), "")
        # 13:20, apoi altă intrare a doua zi: ieșirea de la 15:44 nu e a ei
        ev2 = ev + [(datetime(2026, 11, 7, 14, 26), True), (datetime(2026, 11, 7, 15, 44), False)]
        self.assertEqual(p.standby(ev2, datetime(2026, 11, 6, 22, 0)), "în standby de la 13:20, fără ieșire în jurnal")
        self.assertEqual(p.standby(ev2, datetime(2026, 11, 7, 15, 0)),
                         "în standby de la 14:26 până la 15:44")
        rez = p.text(p.judeca(self.ore, self.linii, [date(2026, 11, 10)], ACUM), self.sarcini,
                     [(datetime(2026, 11, 10, 21, 0), True)])
        self.assertIn("22:00 LIPSEȘTE (în standby de la 21:00, fără ieșire în jurnal)", rez[1])
        fals = lambda *a, **k: subprocess.CompletedProcess(a, 0, "2026-11-06T08:54:02 506 7\n", "")
        self.assertEqual(p.din_jurnal_windows(3, fals), [(datetime(2026, 11, 6, 8, 54, 2), True)])

    def test_fiecare_sarcina_pe_jurnalul_ei(self):
        """B59 (auditul v2): „actiuni seara” se judeca pe jurnalul Fidelis, deci 19:15, 20:00, 22:15 ieșeau „LIPSEȘTE”
        mereu. Acum fiecare oră se caută în jurnalul sarcinii ei; pașii unei rulări de acțiuni (aceeași oră) sunt o
        singură linie."""
        fidelis = "2026-12-11T19:04:50  80 descărcate din API, 0 erori\n"
        actiuni = ("2026-12-11T19:15:01  bugete: 323 știri citite\n2026-12-11T19:15:01  prețuri: cod 0\n"
                   "2026-12-11T20:00:01  prețuri: eroare: bvb.ro nu răspunde\n")
        with tempfile.TemporaryDirectory(prefix="tmp-programate-") as d:
            (Path(d) / "f.txt").write_text(fidelis, encoding="utf-8")
            (Path(d) / "a.txt").write_text(actiuni, encoding="utf-8")
            jf, ja = p.citeste_jurnal(Path(d) / "f.txt"), p.citeste_jurnal(Path(d) / "a.txt")
        self.assertEqual(ja[0][1], "bugete: 323 știri citite; prețuri: cod 0")
        luni_vineri = frozenset(range(5))
        ore = [p.Ora("MyMoneyLab descarcare BVB", time(19, 0), luni_vineri),
               p.Ora("MyMoneyLab actiuni seara", time(19, 15), luni_vineri),
               p.Ora("MyMoneyLab actiuni seara", time(20, 0), luni_vineri),
               p.Ora("MyMoneyLab actiuni seara", time(22, 15), luni_vineri)]
        z = p.judeca(ore, {"MyMoneyLab descarcare BVB": jf, "MyMoneyLab actiuni seara": ja}, [date(2026, 12, 11)],
                     datetime(2026, 12, 12, 9, 0))[0]
        self.assertEqual([(o.ora.strftime("%H:%M"), l[0].strftime("%H:%M") if l else None) for o, l, _ in z.rulari],
                         [("19:00", "19:04"), ("19:15", "19:15"), ("20:00", "20:00"), ("22:15", None)])
        self.assertEqual(z.in_afara, [])
        rez = p.text([z], [])
        self.assertIn("1 lipsă", rez[0])
        self.assertIn("11.12.2026 20:00: prețuri: eroare: bvb.ro nu răspunde", "\n".join(rez))
        # linia Fidelis de la 19:04 nu acoperă ora acțiunilor de la 19:15, nici invers
        z = p.judeca(ore[1:2], {"MyMoneyLab descarcare BVB": jf, "MyMoneyLab actiuni seara": []},
                     [date(2026, 12, 11)], datetime(2026, 12, 12, 9, 0))[0]
        self.assertIsNone(z.rulari[0][1])

    def test_task_scheduler_fara_raspuns(self):
        rulare = lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "acces refuzat")
        with self.assertRaises(RuntimeError):
            p.din_task_scheduler(rulare)


if __name__ == "__main__":
    unittest.main()
