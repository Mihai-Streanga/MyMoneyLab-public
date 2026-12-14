"""Datoria 17: execuția unui ordin cu limită pe execuțiile reale, pe date sintetice."""
import gzip
import json
import tempfile
import unittest
from datetime import date, datetime
from decimal import Decimal as D
from pathlib import Path

from mymoneylab import executie as x
from mymoneylab.dobanda import Emisiune
from mymoneylab.emisiuni import Listare


def t(zi, ora, pret, volum, agres, bid=None, ask=None):
    h, m, s = ora
    return x.Tranz(datetime(2026, 3, zi, h, m, s), D(pret), volum, agres, None if bid is None else D(bid),
                   None if ask is None else D(ask))


class Executa(unittest.TestCase):
    def test_sub_limita_e_sigur_oricare_ar_fi_cantitatea(self):
        e = x.executa(x.CUMPARARE, D("99.50"), [[t(3, (11, 0, 0), "99.49", 1, 2)]], 96)
        self.assertEqual((e.sigur[0], e.posibil[0], e.atins[0]), (0, 0, 0))

    def test_la_limita_e_posibil_numai_cu_volumul_vandut(self):
        sed = [[t(3, (11, 0, 0), "99.50", 30, 2), t(3, (12, 0, 0), "99.50", 30, 1)],   # a doua: a cumpărat cineva
               [t(4, (11, 0, 0), "99.50", 20, 2)]]
        e = x.executa(x.CUMPARARE, D("99.50"), sed, 48)
        self.assertIsNone(e.sigur)
        self.assertEqual(e.posibil[0], 1)       # 30 + 20 ≥ 48, în a doua ședință
        self.assertEqual(e.atins[0], 0)
        self.assertIsNone(x.executa(x.CUMPARARE, D("99.50"), sed, 96).posibil)

    def test_licitatia_la_limita_conteaza_ca_vanzare(self):
        e = x.executa(x.CUMPARARE, D("99.50"), [[t(3, (10, 0, 0), "99.50", 50, 4)]], 48)
        self.assertEqual(e.posibil, (0, datetime(2026, 3, 3, 10, 0, 0), True))

    def test_vanzarea_in_oglinda(self):
        sed = [[t(3, (11, 0, 0), "100.10", 5, 1)], [t(4, (11, 0, 0), "100.11", 1, 1)]]
        e = x.executa(x.VANZARE, D("100.10"), sed, 48)
        self.assertEqual((e.atins[0], e.sigur[0], e.posibil[0]), (0, 1, 1))

    def test_agres_necunoscut_nu_se_socoteste(self):
        e = x.executa(x.CUMPARARE, D("99.50"), [[t(3, (11, 0, 0), "99.00", 100, 9)]], 1)
        self.assertEqual((e.sigur, e.posibil, e.atins), (None, None, None))

    def test_limita_taiata_la_4_zecimale_spre_ordin(self):
        self.assertEqual(x.limita(x.CUMPARARE, D("100.1234"), D("0.001")), D("100.0232"))   # 100,02328…
        self.assertEqual(x.limita(x.VANZARE, D("100.1234"), D("0.001")), D("100.2236"))     # 100,22352…


class Ordine(unittest.TestCase):
    ZILE = {date(2026, 3, 2): [t(2, (11, 0, 0), "100.00", 10, 1, bid="99.90", ask="100.00")],
            date(2026, 3, 4): [t(4, (10, 0, 0), "99.80", 60, 4)]}
    SEDINTE = [date(2026, 3, 2), date(2026, 3, 3), date(2026, 3, 4)]

    def test_referinta_e_inchiderea_iar_registrul_e_dupa_ultima_executie(self):
        oo = x.ordine("R2803A", date(2028, 3, 2), self.ZILE, self.SEDINTE)
        # numai 2.03 are ședințe după; 3.03 fără execuții e o ședință pierdută
        self.assertEqual({o.zi for o in oo}, {date(2026, 3, 2)})
        cump = {o.varianta: o for o in oo if o.sens == x.CUMPARARE and o.cantitate == 48}
        self.assertEqual(cump[D(0)].limita, D("100.00"))
        self.assertEqual(cump[x.LA_REGISTRU].limita, D("99.90"))
        self.assertEqual(cump[D(0)].executie.sigur[0], 1)          # licitația din 4.03, a doua ședință
        self.assertIsNone(cump[D("0.0025")].executie.atins)        # limita 99,75; licitația, la 99,80
        self.assertEqual(x.grupa(cump[D(0)].ani), "sub 2,5 ani")

    def test_randul_pe_orizonturi(self):
        oo = [o for o in x.ordine("R2803A", date(2028, 3, 2), self.ZILE, self.SEDINTE)
              if o.sens == x.CUMPARARE and o.varianta == D(0) and o.cantitate == 48]
        r = x.rand(oo)
        self.assertEqual((r.n, r.sigur[1], r.sigur[5], r.sedinte_mediana), (1, 0.0, 100.0, 2))


class Instantaneul(unittest.TestCase):
    def test_scris_si_citit(self):
        class Client:
            def trades(self, s, a, b):
                return [{"Date": "2026-03-02T11:00:00.100Z", "Price": 100.0, "Volume": 10, "Agres": 1,
                         "Bid": 99.9, "Ask": 100.0}]
        lista = {"R2803A": Listare(Emisiune("R2803A", D("6.5"), date(2025, 3, 19), date(2028, 3, 19)),
                                   date(2025, 3, 20), 1, "RON")}
        with tempfile.TemporaryDirectory() as d:
            cale = x.descarca(Client(), lista, date(2026, 3, 2), Path(d))
            self.assertEqual(json.loads(gzip.decompress(cale.read_bytes()))["zi"], "2026-03-02")
            zi, zile = x.incarca(cale)
            self.assertEqual(zile["R2803A"][date(2026, 3, 2)][0].bid, D("99.9"))


if __name__ == "__main__":
    unittest.main()
