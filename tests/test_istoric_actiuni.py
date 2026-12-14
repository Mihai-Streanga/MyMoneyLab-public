"""Istoricul acțiunilor și ETF-urilor (`istoric_actiuni.py`): tranșele de 5 ani, unirea celor două serii, cu
stricăciunile care trebuie să oprească, fișierul și, pe fișierele reale, prețul mediu al zilei între minim și maxim."""
import tempfile
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import istoric_actiuni as ia


def rand(zi, close, vol, val, trades=3, op=None, lo=None, hi=None):
    return {"Date": zi, "Open": op if op is not None else close, "Low": lo if lo is not None else close,
            "High": hi if hi is not None else close, "Close": close, "Volume": vol, "Value": val, "Trades": trades}


# Ca TLV pe 7–8.11.2016 (probat 8.11.2026): seria ajustată are prețul × 2,8765 și volumul ÷ 2,8765, aceeași valoare
# și aceleași tranzacții, și vine în ordinea opusă.
NEAJ = [rand("2016-11-08", 2.325, 1583912, 3687781.6, 157), rand("2016-11-07", 2.315, 481197, 1109750.5, 131)]
AJ = [rand("2016-11-07", 6.6591, 167287, 1109750.5, 131), rand("2016-11-08", 6.6878, 550642, 3687781.6, 157)]


class Transe(unittest.TestCase):
    def test_zece_ani_in_doua_transe_fara_zile_comune(self):
        t = ia.transe(date(2016, 11, 7), date(2026, 11, 6))
        self.assertEqual(t, [(date(2016, 11, 7), date(2021, 11, 6)), (date(2021, 11, 7), date(2026, 11, 6))])

    def test_ultima_transa_scurta_si_29_februarie(self):
        t = ia.transe(date(2020, 2, 29), date(2026, 1, 10))
        self.assertEqual(t[0], (date(2020, 2, 29), date(2025, 2, 27)))
        self.assertEqual(t[-1][1], date(2026, 1, 10))
        for (a, b), (c, _) in zip(t, t[1:]):
            self.assertEqual((c - b).days, 1)


class Uneste(unittest.TestCase):
    def test_dupa_zi_nu_dupa_ordine(self):
        z = ia.uneste("TLV", NEAJ, AJ)
        self.assertEqual([(x.data, x.inchidere, x.volum, x.inchidere_ajustata) for x in z],
                         [(date(2016, 11, 7), D("2.3150"), 481197, D("6.6591")),
                          (date(2016, 11, 8), D("2.3250"), 1583912, D("6.6878"))])

    def test_floatul_rotunjit(self):
        z = ia.uneste("X", [rand("2026-11-06", 36.459999084472656, 1, 3724409.045)],
                      [rand("2026-11-06", 36.459999084472656, 1, 3724409.045)])
        self.assertEqual((z[0].inchidere, z[0].valoare), (D("36.4600"), D("3724409.05")))

    def test_deschiderea_lipsa(self):
        z = ia.uneste("X", [rand("2001-12-18", 3100, 1, 3100) | {"Open": None}], [rand("2001-12-18", 2.1, 1, 3100)])
        self.assertIsNone(z[0].deschidere)

    def test_randurile_fara_tranzactii_nu_intra(self):
        z = ia.uneste("X", [rand("2021-11-30", 0, 0, 0, trades=0), rand("2021-12-01", 17, 1, 17)],
                      [rand("2021-11-30", 16.938, 0, 0, trades=0), rand("2021-12-01", 17, 1, 17)])
        self.assertEqual([x.data for x in z], [date(2021, 12, 1)])

    def test_istoricul_dinainte_de_redenumire(self):
        """Ca LION: seria ajustată are zile înainte de prima zi neajustată; intră cu prețurile neajustate goale."""
        z = ia.uneste("LION", [rand("2023-05-15", 2.5, 10, 25)],
                      [rand("2023-05-10", 2.4, 10, 24, trades=2), rand("2023-05-15", 2.5, 10, 25)])
        self.assertEqual([(x.data, x.inchidere, x.volum, x.valoare, x.inchidere_ajustata) for x in z],
                         [(date(2023, 5, 10), None, None, D("24.00"), D("2.4000")),
                          (date(2023, 5, 15), D("2.5000"), 10, D("25.00"), D("2.5000"))])

    def test_o_zi_lipsa_la_mijloc_opreste(self):
        with self.assertRaisesRegex(ValueError, "zile diferite"):
            ia.uneste("X", [rand("2023-05-10", 1, 1, 1), rand("2023-05-15", 1, 1, 1)],
                      [rand("2023-05-10", 1, 1, 1), rand("2023-05-12", 1, 1, 1), rand("2023-05-15", 1, 1, 1)])

    def test_stricaciunile_opresc(self):
        cazuri = {
            "zile diferite": (NEAJ, AJ[:1]),                    # o zi numai în seria neajustată
            "valoare": (NEAJ, [AJ[0] | {"Value": 1}, AJ[1]]),
            "tranzacții": (NEAJ, [AJ[0], AJ[1] | {"Trades": 1}]),
            "de două ori": (NEAJ + NEAJ[:1], AJ),
        }
        for ce, (n, a) in cazuri.items():
            with self.subTest(ce), self.assertRaisesRegex(ValueError, ce.split()[0]):
                ia.uneste("TLV", n, a)


class ClientFals:
    def __init__(self):
        self.cereri = []

    def cere(self, cmd, **prm):
        self.cereri.append(prm)
        rr = AJ if prm.get("adj") else NEAJ
        rr = [r for r in rr if prm["dstart"] == "7nov16"]          # numai prima tranșă are zile
        return {"data": {k: [r[k] for r in rr] for k in NEAJ[0]}} if rr else {"data": None}


class Descarca(unittest.TestCase):
    def test_doua_serii_pe_fiecare_transa(self):
        c = ClientFals()
        z = ia.descarca(c, "TLV", date(2016, 11, 7), date(2026, 11, 6))
        self.assertEqual(len(z), 2)
        self.assertEqual([(p["dstart"], bool(p.get("adj"))) for p in c.cereri],
                         [("7nov16", False), ("7nov16", True), ("7nov21", False), ("7nov21", True)])

    def test_scris_si_citit_inapoi(self):
        z = ia.uneste("TLV", NEAJ, AJ) + ia.uneste("X", [rand("2016-11-09", 1, 1, 1) | {"Open": None}],
                                                   [rand("2016-11-08", 1, 1, 1), rand("2016-11-09", 1, 1, 1)])
        with tempfile.TemporaryDirectory() as d:
            ia.scrie("TLV", z, d)
            self.assertEqual(ia.citeste("TLV", d), z)
            ia.citeste("TLV", d).clear()                       # lista dată e o copie: ce ține minte nu se strică
            self.assertEqual(ia.citeste("TLV", d), z)
            ia.scrie("TLV", z[:-1], d)                         # fișierul rescris se citește din nou
            self.assertEqual(ia.citeste("TLV", d), z[:-1])


def _zi(z, inch, aj):
    return ia.Zi(data=date.fromisoformat(z), deschidere=D(inch), minim=D(inch), maxim=D(inch), inchidere=D(inch),
                 volum=1, valoare=D(inch), tranzactii=1, inchidere_ajustata=D(aj))


class Corecteaza(unittest.TestCase):
    """Saltul greșit al ajustării, înlocuit cu cel din documentul emitentului (datoria 28; TLV, 20.07.2023)."""
    C = {("TLV", date(2023, 7, 20)): (D("1.2"), D("1.1"))}

    def serie(self, salt):
        # ziua ex: factorul 1; înainte, 1 / salt
        return [_zi("2023-07-18", "12", str(D(12) / salt)), _zi("2023-07-19", "12", str(D(12) / salt)),
                _zi("2023-07-20", "11", "11")]

    def test_saltul_api_se_corecteaza_numai_inainte_de_ziua_ex(self):
        z = ia.corecteaza("TLV", self.serie(D("1.2")), self.C)
        self.assertAlmostEqual(z[0].inchidere_ajustata, D(12) / D("1.1"), places=20)
        self.assertEqual(z[2].inchidere_ajustata, D(11))
        salt = (z[2].inchidere_ajustata / z[2].inchidere) / (z[1].inchidere_ajustata / z[1].inchidere)
        self.assertAlmostEqual(salt, D("1.1"), places=20)

    def test_api_reparat_nu_se_corecteaza_de_doua_ori(self):
        s = self.serie(D("1.1"))
        self.assertEqual(ia.corecteaza("TLV", s, self.C), s)

    def test_alt_salt_opreste(self):
        with self.assertRaisesRegex(ValueError, "saltul ajustării"):
            ia.corecteaza("TLV", self.serie(D("1.3")), self.C)

    def test_alt_simbol_si_serie_fara_ziua_ex_neschimbate(self):
        s = self.serie(D("1.2"))
        self.assertEqual(ia.corecteaza("M", s, self.C), s)
        self.assertEqual(ia.corecteaza("TLV", s[:2], self.C), s[:2])
        self.assertEqual(ia.corecteaza("TLV", s[2:], self.C), s[2:])

    @unittest.skipUnless((ia.DOSAR / "TLV.csv").exists(), "istoricul TLV nu e descărcat")
    def test_tlv_real_are_factorul_raportului_curent(self):
        z = ia.citeste("TLV")
        k = next(i for i, x in enumerate(z) if x.data == date(2023, 7, 20))
        salt = (z[k].inchidere_ajustata / z[k].inchidere) / (z[k - 1].inchidere_ajustata / z[k - 1].inchidere)
        self.assertLess(abs(salt / (D(798658233) / D(707658233)) - 1), D("0.0001"))


class Pastreaza(unittest.TestCase):
    """Zilele vechi rămân când fereastra de 10 ani se mută (datoria 30)."""
    VECHI = [_zi("2016-11-17", "300", "18.75"), _zi("2016-11-18", "301", "18.8125"), _zi("2016-11-21", "302", "18.875")]

    def test_ziua_iesita_din_fereastra_ramane(self):
        noi = self.VECHI[1:] + [_zi("2016-11-22", "303", "18.9375")]
        self.assertEqual(ia.pastreaza(self.VECHI, noi), self.VECHI[:1] + noi)

    def test_un_eveniment_nou_muta_coada_cu_acelasi_factor(self):
        noi = [_zi("2016-11-18", "301", "9.4063"), _zi("2016-11-21", "302", "9.4375")]   # un split 2:1 de atunci
        z = ia.pastreaza(self.VECHI, noi)
        self.assertEqual(z[0].inchidere_ajustata, (D("18.75") * D("9.4063") / D("18.8125")).quantize(D("0.0001")))
        self.assertEqual((z[0].data, z[0].inchidere, z[1:]), (date(2016, 11, 17), D("300"), noi))

    def test_prima_zi_nepotrivita_opreste(self):
        for noi in ([_zi("2016-11-18", "299", "18.8125")], [_zi("2016-11-19", "301", "18.8125")]):
            with self.assertRaises(ValueError):
                ia.pastreaza(self.VECHI, noi)

    def test_fara_fisier_vechi_sau_cu_fereastra_mai_lunga_neschimbat(self):
        self.assertEqual(ia.pastreaza([], self.VECHI), self.VECHI)
        self.assertEqual(ia.pastreaza(self.VECHI[1:], self.VECHI), self.VECHI)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(ia.citeste_brut("TGN", d), [])


FISIERE = sorted(ia.DOSAR.glob("*.csv")) if ia.DOSAR.exists() else []


@unittest.skipUnless(FISIERE, "istoricul acțiunilor nu e descărcat")
class FisiereleReale(unittest.TestCase):
    def test_pretul_mediu_al_zilei_intre_minim_si_maxim(self):
        """Valoare / volum (prețul mediu al zilei, neajustat) cade între minim și maxim, cu o toleranță de o
        unitate pe ultima zecimală a prețului și a banului: o verificare a coloanelor, independentă de cod."""
        rele = []
        for f in FISIERE:
            for z in ia.citeste(f.stem):
                if not z.volum:                    # ziua numai în seria ajustată
                    continue
                medie = z.valoare / z.volum
                tol = D("0.0001") + D("0.01") / z.volum
                if not (z.minim - tol <= medie <= z.maxim + tol):
                    rele.append((f.stem, z.data))
        self.assertEqual(rele, [])

    def test_zilele_crescatoare_si_ajustarea_1_in_ultima_zi(self):
        for f in FISIERE:
            z = ia.citeste(f.stem)
            with self.subTest(f.stem):
                self.assertEqual([x.data for x in z], sorted({x.data for x in z}))
                self.assertEqual(z[-1].inchidere_ajustata, z[-1].inchidere)


if __name__ == "__main__":
    unittest.main()
