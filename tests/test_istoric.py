"""Istoricul contului (`istoric.py`, cererea autorului, 9.11.2026) și ordinea pozițiilor pe „Portofoliu”: ETF-urile,
apoi acțiunile, apoi Fidelis. Totul pe operații sintetice; cupoanele, pe calendarul real al emisiunilor."""
import json
import tempfile
import unittest
from datetime import date, datetime
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from mymoneylab import emisiuni, istoric, pagina, portofoliu
from tests import fara_referinte

AZI = date(2026, 11, 9)


def op(n, simbol, sens, ora, q, pret, suma, comision="1.00", net=None):
    return {"numar": str(n), "simbol": simbol, "sens": sens, "ora": ora, "cantitate": q, "pret": pret, "net": net,
            "comision": comision, "suma": suma}


class CostulMediu(unittest.TestCase):
    """Profitul unei vânzări = încasat − titlurile vândute × costul mediu; costul celor rămase nu se schimbă.
    Netul = brutul: dobânda din preț e zero, profitul operațional = profitul vânzării."""

    def setUp(self):
        self.i = istoric.calculeaza([
            op(1, "R3112A", "cumparare", "2026-11-02T10:00:00", 10, "100", "1000.00", net="100"),
            op(2, "R3112A", "cumparare", "2026-11-03T10:00:00", 10, "110", "1100.00", net="110"),
            op(3, "R3112A", "vanzare", "2026-11-05T10:00:00", 5, "112", "560.00", net="112"),
            op(4, "R3112A", "vanzare", "2026-11-06T10:00:00", 15, "100", "1500.00", net="100")], azi=AZI)

    def test_profitul_pe_fiecare_vanzare(self):
        v = {o.numar: o.profit for o in self.i.operatii}
        self.assertEqual(v["3"], D("35.00"))          # 560 − 5 × 2100 / 20 = 560 − 525
        self.assertEqual(v["4"], D("-75.00"))         # 1500 − 15 × 105
        self.assertIsNone(v["1"])

    def test_pe_titlu_si_totalul(self):
        t, = self.i.titluri
        self.assertEqual((t.cumparate, t.platit, t.vandute, t.incasat, t.ramase), (20, D("2100.00"), 20, D("2060.00"), 0))
        self.assertEqual(t.profit, D("-40.00"))
        self.assertEqual(self.i.profit, D("-40.00"))
        self.assertEqual(istoric.celule_titlu(t)[7], "−1,90% (−40,00 lei)")    # 40 / 2100

    def test_cele_mai_noi_intai(self):
        self.assertEqual([o.numar for o in self.i.operatii], ["4", "3", "2", "1"])

    def test_procentul_pe_operatie(self):
        o = next(o for o in self.i.operatii if o.numar == "3")
        self.assertEqual(istoric.celule_operatie(o)[8], "+6,67% (+35,00 lei)")    # 35 / 525


class ProfitulOperational(unittest.TestCase):
    """Cererea autorului (10.11.2026): profitul operațional separat de partea de cupon. Prima vânzare reală, R3003A,
    în forma ei (cifrele publice de pe BVB și din captura „Activitate”): cumpărate 7 la 99,96 net, 104,92 brut,
    735,17 cu comisionul; vândute 7 la 100,4898 net, 105,58 brut, 738,32 după comision; platforma: profit 3,15."""

    def setUp(self):
        self.ops = [op(1, "R3003A", "cumparare", "2026-11-04T15:30:23", 7, "104.92", "735.17", "0.73", net="99.96"),
                    op(2, "R3003A", "vanzare", "2026-11-10T14:29:45", 7, "105.58", "738.32", "0.74", net="100.4898")]
        self.i = istoric.calculeaza(self.ops, azi=date(2026, 11, 10))

    def test_desfacut(self):
        t, = self.i.titluri
        # dobânda: 7 × (5,0902 − 4,96) = 0,9114 → 0,91; operațional: 3,15 − 0,91
        self.assertEqual((t.profit, t.dobanda, t.cupoane, t.total), (D("2.24"), D("0.91"), D("0"), D("3.15")))
        self.assertEqual(t.total, t.incasat - t.platit)

    def test_procentele(self):
        c = istoric.celule_titlu(self.i.titluri[0])
        self.assertEqual(c[7:], ["+0,30% (+2,24 lei)", "0,12% (0,91 lei)", "+0,43% (+3,15 lei)"])    # din 735,17
        self.assertEqual(istoric.celule_total(self.i)[7:], c[7:])

    def test_fara_net_dobanda_din_calendar(self):
        # 7 × (5,0860 − 4,9578) = 0,8974 → 0,90, la decontările 6.11 și 12.11
        fara = [dict(o, net=None) for o in self.ops]
        t, = istoric.calculeaza(fara, azi=date(2026, 11, 10)).titluri
        self.assertEqual((t.profit, t.dobanda, t.total), (D("2.25"), D("0.90"), D("3.15")))

    def test_actiunile_n_au_dobanda(self):
        i = istoric.calculeaza([op(1, "M", "cumparare", "2026-11-04T10:00:00", 10, "10", "100.00"),
                                op(2, "M", "vanzare", "2026-11-05T10:00:00", 10, "11", "109.00")], azi=AZI)
        t, = i.titluri
        self.assertEqual((t.profit, t.dobanda, t.total), (D("9.00"), D("0"), D("9.00")))
        self.assertEqual(istoric.celule_titlu(t)[8], "—")


class FaraCumparareInIstoric(unittest.TestCase):
    def test_vanzarea_fara_cumparare_n_are_profit(self):
        i = istoric.calculeaza([op(1, "M", "vanzare", "2026-11-04T10:00:00", 10, "10", "99.00")], azi=AZI)
        o, = i.operatii
        self.assertIsNone(o.profit)
        self.assertIn("dinaintea ferestrei", o.lipsa)
        self.assertIsNone(i.profit)
        self.assertEqual(istoric.celule_total(i)[7], "—")


class Cupoanele(unittest.TestCase):
    """R2709A: cupon 7,20% pe 100 lei, plătit pe 17.09; cine ține titlul la data de referință îl primește."""

    def test_cuponul_platit_cat_ai_tinut_titlurile(self):
        i = istoric.calculeaza([op(1, "R2709A", "cumparare", "2026-08-03T10:00:00", 10, "101", "1010.00"),
                                op(2, "R2709A", "vanzare", "2026-10-01T10:00:00", 4, "101", "404.00")], azi=AZI)
        c, = i.cupoane
        self.assertEqual((c.simbol, c.zi, c.titluri, c.lei), ("R2709A", date(2026, 9, 17), 10, D("72.00")))
        t, = i.titluri
        self.assertEqual(t.cupoane, D("72.00"))
        self.assertEqual(t.total, t.profit + t.dobanda + D("72.00"))
        self.assertEqual(t.cupoane_si_dobanda, t.dobanda + D("72.00"))

    def test_vandut_inainte_de_cupon(self):
        i = istoric.calculeaza([op(1, "R2709A", "cumparare", "2026-07-01T10:00:00", 10, "101", "1010.00"),
                                op(2, "R2709A", "vanzare", "2026-08-03T10:00:00", 10, "101", "1009.00")], azi=AZI)
        self.assertEqual(i.cupoane, ())
        self.assertEqual(i.titluri[0].cupoane, D("0"))

    def test_cuponul_viitor_nu_e_incasat(self):
        i = istoric.calculeaza([op(1, "R2709A", "cumparare", "2026-08-03T10:00:00", 10, "101", "1010.00")],
                               azi=date(2026, 9, 16))
        self.assertEqual(i.cupoane, ())

    def test_vandut_dupa_referinta_cuponul_e_de_incasat(self):
        """R3112A, 8.12.2026 (autorul: „în istoric a rămas −71”): cumpărat 4.11, vândut 8.12, în ziua de referință,
        decontat 10.12; cuponul de pe 17.12 e al vânzătorului. Cifrele execuțiilor din API."""
        ops = [op(1, "R3112A", "cumparare", "2026-11-04T13:08:50", 10, "106.59", "1066.97", "1.07", net="99.935"),
               op(2, "R3112A", "vanzare", "2026-12-08T15:51:54", 10, "99.66", "995.60", "1.00", net="99.80")]
        i = istoric.calculeaza(ops, azi=date(2026, 12, 8))
        c, = i.cupoane
        self.assertEqual((c.zi, c.titluri, c.lei, c.de_incasat), (date(2026, 12, 17), 10, D("75.00"), True))
        self.assertIn("de încasat", istoric.celule_cupon(c)[0])
        t, = i.titluri
        self.assertEqual((t.profit, t.dobanda, t.total), (D("-3.42"), D("-67.95"), D("3.63")))
        # plătit: nu mai e „de încasat”; încă ținut (fără vânzare): cuponul viitor nu intră aici
        self.assertFalse(istoric.calculeaza(ops, azi=date(2026, 12, 17)).cupoane[0].de_incasat)
        self.assertEqual(istoric.calculeaza(ops[:1], azi=date(2026, 12, 8)).cupoane, ())

    def test_fara_data_de_referinta_se_spune(self):
        # decontarea în ultimele 30 de zile dinaintea cuponului: data de referință nu e cunoscută, nu se ghicește
        # (din 9.11.2026, `emisiuni.json` are toate datele; aici scoasă)
        i = istoric.calculeaza([op(1, "R2709A", "cumparare", "2026-09-01T10:00:00", 10, "101", "1010.00")], azi=AZI,
                               lista=fara_referinte(emisiuni.incarca(), "R2709A"))
        self.assertEqual([s for s, _ in i.refuzate], ["R2709A"])
        self.assertIsNone(i.titluri[0].cupoane)
        self.assertIsNone(i.total_cupoane)
        self.assertIn("cupoanele nesocotite", "\n".join(istoric.text(i)))

    def test_fara_net_si_fara_referinta_vanzarea_n_are_profit(self):
        i = istoric.calculeaza([op(1, "R2709A", "cumparare", "2026-09-01T10:00:00", 10, "101", "1010.00"),
                                op(2, "R2709A", "vanzare", "2026-10-01T10:00:00", 10, "101", "1009.00", net="100")],
                               azi=AZI, lista=fara_referinte(emisiuni.incarca(), "R2709A"))
        o = next(o for o in i.operatii if o.numar == "2")
        self.assertIsNone(o.profit)
        self.assertIn("dobânda din preț nesocotită", o.lipsa)
        self.assertIsNone(i.titluri[0].profit)

    def test_actiunile_n_au_cupoane(self):
        i = istoric.calculeaza([op(1, "SNN", "cumparare", "2026-11-04T10:00:00", 60, "60.39", "3623.47", "15.00")],
                               azi=AZI)
        self.assertIsNone(i.titluri[0].cupoane)
        self.assertEqual(istoric.celule_titlu(i.titluri[0])[8], "—")


class OraDinApi(unittest.TestCase):
    def test_z_ul_nu_muta_ora(self):
        # vânzarea R3003A: „14:29:45.337Z” în `Activity`, 14:29:45 pe BVB; socotită UTC ieșea 16:29
        self.assertEqual(portofoliu._ora_api("2026-11-10T14:29:45.337Z"), datetime(2026, 11, 10, 14, 29, 45))


class DinApi(unittest.TestCase):
    def test_semnul_din_activity_nu_conteaza(self):
        a = {"TranzNo": 501, "Symbol": "R3202A", "OpType": "Buy", "Quantity": 2, "Price": 103.14, "Comission": -0.21,
             "Ammount": -206.49}
        d = istoric.din_activity(a, datetime(2026, 11, 3, 12, 0), D("98.0000"))
        self.assertEqual((d["comision"], d["suma"], d["pret"], d["net"]), ("0.21", "206.49", "103.1400", "98.0000"))
        o = istoric.operatie(d)
        self.assertEqual((o.comision, o.suma, o.sens), (D("0.21"), D("206.49"), istoric.CUMPARARE))

    def test_fara_ammount_totalul_se_reface(self):
        o = istoric.operatie(op(1, "SNN", "vanzare", "2026-11-04T10:00:00", 10, "61", None, "2.50"))
        self.assertEqual(o.suma, D("607.50"))

    def test_instantaneul_are_operatiile(self):
        from tests.test_portofoliu import DinApi as D_
        d = portofoliu.din_api(D_().client(), D_.ACUM)
        o, = d["operatii"]
        self.assertEqual((o["simbol"], o["sens"], o["cantitate"], o["pret"]), ("R3112A", "cumparare", 10, "106.5900"))
        self.assertIsNotNone(o["net"])


class Ordinea(unittest.TestCase):
    def test_etf_actiuni_fidelis(self):
        d = {"holdings": [{"symbol": s, "quantity": 10, "avgPrice": 100, "type": "ASSET", "marketPrice": 100}
                          for s in ("M", "R3112A", "SNN", "TVBETETF", "R2709A")], "cumparari": {}}
        p = portofoliu.calculeaza(d, D("0.3"), datetime(2026, 11, 9, 12))
        self.assertEqual([x.simbol for x in p.pozitii], ["TVBETETF", "M", "SNN", "R2709A", "R3112A"])

    def test_istoricul_in_aceeasi_ordine(self):
        i = istoric.calculeaza([op(n, s, "cumparare", "2026-11-04T10:00:00", 1, "10", "10.00")
                                for n, s in enumerate(("R3112A", "SNN", "TVBETETF", "M"))], azi=AZI)
        self.assertEqual([t.simbol for t in i.titluri], ["TVBETETF", "M", "SNN", "R3112A"])


class Pagina(unittest.TestCase):
    """„/istoric” pe un instantaneu sintetic, într-un dosar temporar, nu pe portofoliul autorului."""

    def setUp(self):
        self.d = tempfile.TemporaryDirectory(prefix="tmp-istoric-")
        self.addCleanup(self.d.cleanup)
        self.fisier = Path(self.d.name) / "portofoliu.json"
        m = mock.patch.object(portofoliu, "FISIER", self.fisier)
        m.start()
        self.addCleanup(m.stop)

    def scrie(self, **extra):
        d = {"holdings": [{"symbol": "R3112A", "quantity": 15, "avgPrice": 105, "type": "ASSET", "marketPrice": 100},
                          {"symbol": "RON", "quantity": 100, "avgPrice": 1, "type": "CASH"}],
             "cumparari": {}, "copiat": "2026-11-09T12:00:00", "sursa": "api", **extra}
        portofoliu.instantaneu(self.fisier).write_text(json.dumps(d), encoding="utf-8")

    def test_pagina_cu_operatii(self):
        self.scrie(operatii=[op(1, "R3112A", "cumparare", "2026-11-02T10:00:00", 20, "105", "2100.00", net="105"),
                             op(2, "R3112A", "vanzare", "2026-11-05T10:00:00", 5, "112", "560.00", net="112")])
        cod, h = pagina.raspuns_istoric("")
        self.assertEqual(cod, 200)
        for x in ("Pe titluri", "Operațiile, cele mai noi întâi", "Cupoanele încasate", "+35,00", "2.100,00",
                  '<a href="/pozitii" class="activ">Portofoliu</a>', "← Portofoliu", "Formulele:"):   # sub „Portofoliu” (24.11.2026)
            self.assertIn(x, h)
        for f in istoric.LEGENDA:
            self.assertIn(pagina._e(f), h)

    def test_stilul_pozitiilor_si_fisierele(self):
        """Autorul, 18.11.2026: tabelul, PDF-ul și Excel-ul „în stilul elegant și curat de la portofoliu”: capul
        grupat, căsuțele (verde la câștig), butoanele Excel și PDF; Excel-ul, cu capul grupat și o cifră pe celulă."""
        self.scrie(operatii=[op(1, "R3112A", "cumparare", "2026-11-02T10:00:00", 20, "105", "2100.00", net="105"),
                             op(2, "R3112A", "vanzare", "2026-11-05T10:00:00", 5, "112", "560.00", net="112")])
        h = pagina.raspuns_istoric("")[1]
        self.assertIn('class="strans macheta rupt istoric"', h)
        self.assertIn('<th colspan="3" class="grup g">Câștigul</th>', h)
        self.assertIn("rgba(46, 160, 67", h)                                   # +6,67%: verde
        for f in ("xlsx", "pdf"):
            self.assertIn(f'href="/rapoarte/fisier?ce=istoric&format={f}"', h)
        cod, b, _, nume = pagina.fisierul("ce=istoric&format=xlsx")
        self.assertEqual(cod, 200)
        self.assertRegex(nume, r"^Istoric-\d\d\.\d\d\.\d{4}_\d\d\.\d\d\.xlsx$")
        from mymoneylab import export
        i, copiat = pagina.istoricul_contului()
        _, rr = pagina.foaie_istoric(i, copiat)
        grup = [r for r in rr if r.fel == "grup"]
        # titlurile și operațiile; al treilea, cupoanele, apare singur după prima dată de cupon a titlului
        self.assertEqual(len(grup), 2 + bool(i.cupoane))
        cap = rr[rr.index(grup[1]) + 1]
        self.assertEqual(cap.celule[-2:], ("profit operațional", "(lei)"))
        self.assertTrue(export.xlsx("istoric", rr).startswith(b"PK"))

    def test_fara_operatii_spune_ce_sa_faci(self):
        self.scrie()
        cod, h = pagina.raspuns_istoric("")
        self.assertEqual(cod, 200)
        self.assertIn("/istoric?api=acum", h)                             # B73: citirea rămâne pe Istoric

    def test_butonul_de_pe_portofoliu(self):
        self.scrie(operatii=[])
        h = pagina.raspuns_portofoliu("")[1]
        self.assertIn('href="/istoric"', h)


if __name__ == "__main__":
    unittest.main()
