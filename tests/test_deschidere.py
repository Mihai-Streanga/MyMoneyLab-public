"""Licitația de deschidere și ordinele de cumpărare pe tranzacțiile zilei: regula pe rânduri sintetice,
cifrele pe descărcările reale, verificate față de istoricul aceleiași zile."""
import json
import unittest
from datetime import date, time
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import deschidere, istoric_lipit
from mymoneylab.descarca_bvb import ANTET_TRANZACTII
from mymoneylab.istoric_bvb import DOSAR

ZI = date(2026, 11, 2)


def csv(*randuri, simbol="X") -> bytes:
    return b"\r\n".join([ANTET_TRANZACTII] + [f"{simbol};{r}".encode() for r in randuri]) + b"\r\n"


class Citire(unittest.TestCase):
    def test_randurile(self):
        t = deschidere.citeste_csv(csv("REGT;100,9498;9;912,6000;02.11.2026 10:00:00"), "X", ZI)
        self.assertEqual(t, (deschidere.Tranzactie("REGT", D("100.9498"), 9, D("912.6000"), time(10)),))

    def test_fara_tranzactii(self):
        self.assertEqual(deschidere.citeste_csv(ANTET_TRANZACTII + b"\r\n", "X", ZI), ())

    def test_forma_noua_opreste(self):
        for rand in ("REGT;100,95;9;912,6000;02.11.2026 10:00:00",          # preț cu 2 zecimale
                     "REGT;100,9498;9;912,6000;03.11.2026 10:00:00",        # altă zi
                     "REGT;100,9498;1.009;912,6000;02.11.2026 10:00:00",    # volum cu separator
                     "REGT;100,9498;9;02.11.2026 10:00:00"):                # câmp lipsă
            with self.subTest(rand), self.assertRaises(ValueError):
                deschidere.citeste_csv(csv(rand), "X", ZI)
        with self.assertRaises(ValueError):
            deschidere.citeste_csv(csv("REGT;100,9498;9;912,6000;02.11.2026 10:00:00", simbol="Y"), "X", ZI)
        with self.assertRaises(ValueError):
            deschidere.citeste_csv(b"Simbol;Pret\r\n", "X", ZI)


def tr(pret: str, volum: int, ora: time) -> deschidere.Tranzactie:
    return deschidere.Tranzactie("REGT", D(pret), volum, D(0), ora)


class Regula(unittest.TestCase):
    def test_licitatia_aduna_executiile_de_la_10(self):
        l = deschidere.licitatia("X", ZI, [tr("99.55", 100, time(10)), tr("99.55", 20, time(10)),
                                           tr("99.00", 5, time(10, 0, 1))], (date(2026, 11, 2), D("99.43")))
        self.assertEqual((l.pret, l.volum, l.executii), (D("99.55"), 120, 2))
        self.assertEqual(round(l.variatie, 3), D("0.121"))      # 99,55 / 99,43 − 1, R3201A pe 3.11

    def test_fara_licitatie(self):
        self.assertIsNone(deschidere.licitatia("X", ZI, [tr("99.00", 5, time(10, 12))]))

    def test_doua_preturi_la_10_opresc(self):
        with self.assertRaises(ValueError):
            deschidere.licitatia("X", ZI, [tr("99.55", 1, time(10)), tr("99.56", 1, time(10))])

    def test_ordinul_atins_si_neatins(self):
        executii = [tr("98.80", 10, time(10, 5)), tr("98.70", 127, time(10, 45)), tr("98.70", 3, time(11))]
        o = deschidere.ordin("X", ZI, D("98.70"), executii)
        self.assertEqual((o.minim, o.ora_minimului, o.volum_la_limita, o.neexecutat),
                         (D("98.70"), time(10, 45), 130, False))
        o = deschidere.ordin("X", ZI, D("98.5995"), executii)
        self.assertEqual((o.distanta, o.volum_la_limita, o.neexecutat), (D("0.1005"), 0, True))

    def test_ordinul_fara_tranzactii(self):
        o = deschidere.ordin("X", ZI, D(98), [])
        self.assertEqual((o.minim, o.distanta, o.neexecutat), (None, None, True))


class Descarcarile(unittest.TestCase):
    def test_csv_ul_reface_randul_zilei_din_istoric(self):
        # aceeași zi, două fișiere: tranzacțiile și rândul din „Istoric tranzactionare”. De pe bvb.ro, o execuție pe
        # rând; din API (`descarca_api`, din 5.11.2026), execuțiile de la aceeași oră și același preț comasate într-un
        # rând, deci cel mult atâtea rânduri câte tranzacții (numărul exact îl ține gardianul descărcării, cu `Trades`)
        for zi_ in sorted(p.parent.name for p in (DOSAR / "descarcari").glob("*/tranzactii")):
            zi = date.fromisoformat(zi_)
            sursa = json.loads((DOSAR / "descarcari" / zi_ / "sursa.json").read_text(encoding="utf-8"))
            din_api = sursa.get("modul") == "descarca_api.py"
            for simbol in deschidere.simboluri(zi):
                t = deschidere.tranzactii(simbol, zi)
                zile = [z for z in istoric_lipit.incarca(simbol).zile if z.zi == zi and z.piata == "REGT"]
                with self.subTest(zi=zi, simbol=simbol):
                    if not t:
                        self.assertEqual(zile, [])
                        continue
                    (z,) = zile
                    self.assertEqual((z.volum, z.minim, z.maxim, z.deschidere, z.inchidere),
                                     (sum(x.volum for x in t), min(x.pret for x in t),
                                      max(x.pret for x in t), t[0].pret, t[-1].pret))
                    if din_api:
                        self.assertLessEqual(len(t), z.tranzactii)
                    else:
                        self.assertEqual(z.tranzactii, len(t))

    def test_licitatiile_din_2_noiembrie(self):
        rezultat, cu_tranzactii, descarcate = deschidere.licitatii(ZI)
        self.assertEqual((len(rezultat), cu_tranzactii, descarcate), (20, 50, 76))
        l = {l.simbol: l for l in rezultat}
        # tranzactii/R3610A.csv: 9 + 37 la 100,9498, 10:00:00 (și captura autorului: „46, 100.9498, FIX”)
        self.assertEqual((l["R3610A"].volum, l["R3610A"].pret, l["R3610A"].executii), (46, D("100.9498"), 2))
        self.assertEqual((l["R3610A"].zi_precedenta, l["R3610A"].inchidere_precedenta),
                         (date(2026, 10, 30), D("100.1001")))
        self.assertNotIn("R3201A", l)                            # prima execuție, 10:12:02

    def test_ordinele_de_proba_pe_2_noiembrie(self):
        # limitele ordinelor puse de autor pe 2.11 seara; pe 2.11 ar fi fost toate neatinse
        asteptat = {"R3010A": ("98.0001", "98.1001", time(14, 58, 45)),
                    "R3201A": ("98.5995", "98.7000", time(10, 45, 23)),
                    "R3610A": ("100.1003", "100.1500", time(10, 20, 6))}
        for simbol, (limita, minim, ora) in asteptat.items():
            with self.subTest(simbol):
                o = deschidere.ordin(simbol, ZI, D(limita), deschidere.tranzactii(simbol, ZI))
                self.assertEqual((o.minim, o.ora_minimului, o.neexecutat), (D(minim), ora, True))

    @unittest.skipUnless((DOSAR / "descarcari" / "2026-11-03" / "tranzactii").is_dir(),
                         "descărcarea din 3.11.2026 nu e încă pe disc")
    def test_licitatia_r3201a_pe_3_noiembrie(self):
        # captura autorului: „10:00:00, 120, 99.5500, FIX”, referința 99,43
        zi = date(2026, 11, 3)
        l = deschidere.licitatia("R3201A", zi, deschidere.tranzactii("R3201A", zi),
                                 deschidere.inchiderea_precedenta("R3201A", zi))
        self.assertEqual((l.volum, l.pret, l.inchidere_precedenta), (120, D("99.55"), D("99.43")))


if __name__ == "__main__":
    unittest.main()


class SedintaFataDeSeara(unittest.TestCase):
    """`intrazi_fata_de_seara`: descărcările din ședință față de tranzacțiile zilei întregi, pe date sintetice."""
    ZI = date(2026, 11, 5)

    def setUp(self):
        import tempfile
        d = tempfile.TemporaryDirectory(prefix="tmp-sedinta-")
        self.addCleanup(d.cleanup)
        self.dosar = Path(d.name)
        self.baza = self.dosar / "descarcari" / self.ZI.isoformat()

    def csv(self, cale, *randuri):
        cale.parent.mkdir(parents=True, exist_ok=True)
        cale.write_bytes(ANTET_TRANZACTII + b"\n" + "".join(
            f"R3202A;REGT;{p};{v};{v * 100},0000;05.11.2026 {o}\n" for o, p, v in randuri).encode())

    def dimineata(self, *randuri, ore="2026-11-05T10:15:00", sursa=None):
        self.csv(self.baza / "dimineata" / "tranzactii" / "R3202A.csv", *randuri)
        (self.baza / "dimineata" / "sursa.json").write_text(json.dumps(
            {**(sursa or {"sursa": "API"}), "descarcat": "2026-11-05T10:19:00", "ore": {"R3202A": ore}}))

    def test_aceleasi_tranzactii_pana_la_cerere(self):
        self.csv(self.baza / "tranzactii" / "R3202A.csv", ("10:00:00", "98,0000", 5), ("10:20:00", "98,1000", 3))
        self.dimineata(("10:00:00", "98,0000", 5))
        self.assertEqual(deschidere.intrazi_fata_de_seara(self.ZI, self.dosar), "; ședința față de seară: 1 identice")

    def test_tranzactiile_altei_emisiuni_ies_diferite(self):
        """5.11.2026: la R3005C, execuția R3004A de la 10:09:57, 400 × 99,80."""
        self.csv(self.baza / "tranzactii" / "R3202A.csv", ("10:00:00", "98,0000", 5))
        self.dimineata(("10:09:57", "99,8000", 400))
        self.assertIn("1 DIFERITE: dimineata/R3202A", deschidere.intrazi_fata_de_seara(self.ZI, self.dosar))

    def test_bvb_cu_intarziere(self):
        """De pe bvb.ro, tranzacțiile din ultimele minute dinaintea cererii lipsesc încă (4.11.2026: până la 9 min)."""
        self.csv(self.baza / "tranzactii" / "R3202A.csv", ("10:00:00", "98,0000", 5), ("10:08:00", "98,1000", 3))
        self.dimineata(("10:00:00", "98,0000", 5), sursa={"adresa": "https://bvb.ro"})
        self.assertEqual(deschidere.intrazi_fata_de_seara(self.ZI, self.dosar), "; ședința față de seară: 1 identice")

    def test_fara_seara_si_fara_sedinta(self):
        self.assertEqual(deschidere.intrazi_fata_de_seara(self.ZI, self.dosar), "")
        self.dimineata(("10:00:00", "98,0000", 5))
        self.assertEqual(deschidere.intrazi_fata_de_seara(self.ZI, self.dosar),
                         "; ședința față de seară: 0 identice, 1 fără seară")
