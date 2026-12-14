"""Istoricul descărcat de pe bvb.ro (tabelul gvSummar): același conținut ca fișierele xlsx, pe zilele comune."""
import socket
import tempfile
import unittest
from datetime import date, datetime, time
from pathlib import Path

from mymoneylab import descarca_bvb, emisiuni, istoric_bvb


def incarca_html(simbol: str, zi, dosar=None):
    """Istoricul din fișierul HTML descărcat în ziua `zi` (mutată din `descarca_bvb`, B68: o cheamă numai testele)."""
    from pathlib import Path as _P
    cale = _P(dosar or descarca_bvb.DESCARCARI) / zi.isoformat() / f"{simbol}.html"
    return descarca_bvb.citeste_html(cale.read_text(encoding="utf-8"), simbol, f"{zi}/{cale.name}")

ZI = date(2026, 11, 2)
ANTET = "".join(f"<th>{c}</th>" for c in istoric_bvb.ANTET)
RAND = ("<tr><td>02.11.2026</td><td>REGT</td><td>3</td><td>151</td><td>15.577,66</td><td>100,6511</td>"
        "<td>100,6505</td><td>100,6607</td><td>100,6543</td><td>100,6607</td><td>-0,43</td></tr>")


RAND_VECHI = RAND.replace("02.11.2026", "30.10.2026")


def tabel(*randuri):
    return f'<table id="gvSummar"><thead><tr>{ANTET}</tr></thead><tbody>{"".join(randuri)}</tbody></table>'


def deschizator(istoric, csv=descarca_bvb.ANTET_TRANZACTII):
    """BVB fals: pagina cu formularul, tabul cu istoricul și registrul, tranzacțiile zilei."""
    pagina = ('<input type="hidden" name="__VIEWSTATE" id="__VIEWSTATE" value="v" />'
              '<input type="submit" name="ctl00$tab" value="Tranzactionare" />')
    tab = istoric + '<table id="gvMMOrderBook"><tr><td>1</td></tr></table>'
    deschide = lambda adresa, date_: pagina if date_ is None else tab
    brut = lambda adresa, referer: csv
    return lambda: (deschide, brut)


class Citire(unittest.TestCase):
    def test_randul_sintetic(self):
        z = descarca_bvb.citeste_html(tabel(RAND), "R2707B").zile[0]
        self.assertEqual((z.zi, z.piata, z.tranzactii, z.volum), (ZI, "REGT", 3, 151))
        self.assertEqual((str(z.valoare), str(z.mediu), str(z.variatie)), ("15577.66", "100.6543", "-0.43"))

    def test_forma_noua_opreste(self):
        for vechi, nou in (("15.577,66", "15577.66"), ("100,6511", "100,65"), ("151", "1,51")):
            with self.subTest(nou), self.assertRaises(ValueError):
                descarca_bvb.citeste_html(tabel(RAND.replace(vechi, nou, 1)), "X")

    def test_gardianul_numara_randurile_brute(self):
        with self.assertRaises(ValueError):     # un <tr> fără celule nu e citit, dar e numărat
            descarca_bvb.citeste_html(tabel(RAND, "<tr></tr>"), "X")


class SearaNumaiZiua(unittest.TestCase):
    def test_taie_randurile_altor_zile(self):
        taiat = descarca_bvb.randurile_zilei(tabel(RAND, RAND_VECHI), "X", ZI)
        self.assertEqual(taiat, tabel(RAND))
        self.assertEqual(descarca_bvb.randurile_zilei(tabel(RAND_VECHI), "X", ZI), tabel())
        self.assertEqual(descarca_bvb.citeste_html(tabel(), "X").zile, ())

    def test_pe_fisierele_reale(self):
        # din fiecare tabel de 6 luni descărcat, rândurile zilei: aceleași cifre, același cititor
        cu_rand = 0
        for cale in sorted((descarca_bvb.DESCARCARI / ZI.isoformat()).glob("*.html")):
            with self.subTest(cale.stem):
                taiat = descarca_bvb.randurile_zilei(cale.read_text(encoding="utf-8"), cale.stem, ZI)
                zile = descarca_bvb.citeste_html(taiat, cale.stem).zile
                self.assertTrue(all(z.zi == ZI for z in zile))
                cu_rand += bool(zile)
        self.assertEqual(cu_rand, 50)

    def test_intreg_la_prima_descarcare_din_luna(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(descarca_bvb.intreg_luna("X", ZI, d))
            (Path(d) / "2026-10-30").mkdir()
            (Path(d) / "2026-10-30" / "X.html").write_text("")
            self.assertTrue(descarca_bvb.intreg_luna("X", ZI, d))       # altă lună
            (Path(d) / ZI.isoformat()).mkdir()
            (Path(d) / ZI.isoformat() / "X.html").write_text("")
            self.assertTrue(descarca_bvb.intreg_luna("X", ZI, d))       # aceeași zi, reluată
            self.assertFalse(descarca_bvb.intreg_luna("X", date(2026, 11, 3), d))
            self.assertTrue(descarca_bvb.intreg_luna("Y", date(2026, 11, 3), d))

    def test_descarcarea_de_seara(self):
        with tempfile.TemporaryDirectory() as d:
            zi2 = date(2026, 11, 3)
            ist = tabel(RAND.replace("02.11.2026", "03.11.2026"), RAND, RAND_VECHI)
            for zi, asteptat in ((ZI, 3), (zi2, 1)):
                r = descarca_bvb.descarca_toate(["X"], zi, d, numai_ziua=True, deschizator=deschizator(ist))
                self.assertEqual(r, [("X", asteptat)])
            self.assertEqual(len(incarca_html("X", ZI, d).zile), 3)  # întreg: prima din lună
            self.assertEqual([z.zi for z in incarca_html("X", zi2, d).zile], [zi2])
            self.assertTrue(descarca_bvb.complet(Path(d) / zi2.isoformat(), "X"))

    def test_randul_zilei_lipsa_cu_tranzactii_e_eroare(self):
        # 3.11.2026, 18:15: tranzacțiile R2706A erau pe bvb.ro, rândul zilei din istoric încă nu
        zi = date(2026, 11, 3)
        csv = descarca_bvb.ANTET_TRANZACTII + b"\r\nX;REGT;100,4500;6;619,5000;03.11.2026 17:53:39"
        with tempfile.TemporaryDirectory() as d:
            (r,) = descarca_bvb.descarca_toate(["X"], zi, d, numai_ziua=True, deschizator=deschizator(tabel(RAND), csv))
            self.assertRegex(r[1], "rândul zilei lipsește")
            self.assertFalse(descarca_bvb.complet(Path(d) / zi.isoformat(), "X"))     # reluarea de la 22:00 îl ia
            ist = tabel(RAND.replace("02.11.2026", "03.11.2026"), RAND)
            r = descarca_bvb.descarca_toate(["X"], zi, d, numai_ziua=True, deschizator=deschizator(ist, csv))
            self.assertEqual(r, [("X", 2)])                          # întreg: prima din lună

    def test_descarcarea_la_cerere_nu_completeaza_ziua(self):
        with tempfile.TemporaryDirectory() as d:
            acum = datetime.combine(ZI, time(11, 30))
            r = descarca_bvb.descarca_la_cerere(["X"], acum, d, deschizator=deschizator(tabel(RAND)))
            self.assertEqual(r, [("X", 0)])
            tinta = Path(d) / ZI.isoformat()
            self.assertTrue((tinta / descarca_bvb.LA_CERERE / "113000" / "registru" / "X.html").exists())
            self.assertEqual((tinta / descarca_bvb.LA_CERERE / "113000" / "tranzactii" / "X.csv").read_bytes(),
                             descarca_bvb.ANTET_TRANZACTII)
            self.assertFalse(descarca_bvb.complet(tinta, "X"))     # seara descarcă ziua întreagă


class OraPornirii(unittest.TestCase):
    """Sarcinile pornesc și la prima pornire a calculatorului: în afara orelor lor, nimic descărcat, o linie în jurnal."""
    def _main(self, argv, ora):
        class Ceas(descarca_bvb.datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2026, 11, 3, *ora)
        vechi = descarca_bvb.datetime, descarca_bvb.DESCARCARI, descarca_bvb.zi_de_bursa
        with tempfile.TemporaryDirectory() as d:
            descarca_bvb.datetime, descarca_bvb.DESCARCARI = Ceas, Path(d)
            descarca_bvb.zi_de_bursa = lambda zi: True
            try:
                cod = descarca_bvb.main(argv)
            finally:
                descarca_bvb.datetime, descarca_bvb.DESCARCARI, descarca_bvb.zi_de_bursa = vechi
            return cod, (Path(d) / "jurnal.txt").read_text(encoding="utf-8"), [p.name for p in Path(d).iterdir()]

    def test_seara_inainte_de_inchidere(self):
        cod, jurnal, fisiere = self._main(["--seara", "X"], (9, 30))
        self.assertEqual((cod, fisiere), (0, ["jurnal.txt"]))
        self.assertIn("seara: înainte de închidere, nedescărcat", jurnal)

    def test_curatenia_numai_la_sarcina_programata(self):
        """8.12.2026: legată fără pază, curățenia a rulat din teste pe `tmp-*` adevărate. Cu simboluri, nu pornește."""
        from mymoneylab import curata_cache
        apeluri, vechi = [], curata_cache.seara
        curata_cache.seara = lambda: apeluri.append(1) or "date/cache: probă"
        try:
            self._main(["--seara", "X"], (9, 30))
            self.assertEqual(apeluri, [])
            _, jurnal, _ = self._main(["--seara"], (9, 30))
            self.assertEqual(apeluri, [1])
            self.assertIn("date/cache: probă", jurnal)
        finally:
            curata_cache.seara = vechi


class Reteaua(unittest.TestCase):
    """6.11.2026: sarcina de dimineață a pornit la o secundă după trezirea din standby, înainte de rețea."""
    def _ruleaza(self, esecuri, limita=600, salt=0):
        ceas, cereri = [1000.0], []

        def rezolva(gazda, port):
            cereri.append((gazda, port))
            if len(cereri) <= esecuri:
                raise socket.gaierror(11001, "getaddrinfo failed")

        def dormi(s):
            ceas[0] += s + salt
        return descarca_bvb.asteapta_reteaua("api.example.com", limita, 15, rezolva, lambda: ceas[0], dormi), cereri

    def test_retea_gata_fara_asteptare(self):
        self.assertEqual(self._ruleaza(0), (0, [("api.example.com", 443)]))

    def test_asteapta_pana_vine_reteaua(self):
        asteptat, cereri = self._ruleaza(3)
        self.assertEqual((asteptat, len(cereri)), (45, 4))

    def test_dupa_limita_eroarea(self):
        with self.assertRaises(socket.gaierror):
            self._ruleaza(100, limita=60)

    def test_standby_in_asteptare_lasa_o_incercare_dupa_trezire(self):
        # un standby de 7 minute în prima pauză trece de limita de 5; după trezire, încă o încercare, care reușește
        asteptat, cereri = self._ruleaza(1, limita=300, salt=420)
        self.assertEqual((asteptat, len(cereri)), (435, 2))

    def test_testele_nu_cer_dns(self):
        self.assertEqual(descarca_bvb.rezolva_numele("api.example.com", 443), [])


class Descarcarea(unittest.TestCase):
    def test_toate_emisiunile_din_2025(self):
        lista = sorted(s for s, l in emisiuni.din_2025(emisiuni.incarca()).items() if l.listare <= ZI)   # listate până atunci
        fisiere = sorted(p.stem for p in (descarca_bvb.DESCARCARI / ZI.isoformat()).glob("*.html"))
        self.assertEqual((len(lista), fisiere), (76, lista))
        for s in fisiere:
            with self.subTest(s):
                self.assertTrue(incarca_html(s, ZI).zile)

    def test_tranzactiile_zilei_cat_istoricul_zilei(self):
        # tranzacțiile din CSV, pe fiecare piață, = „Tranzactii” și „Volum” din rândul zilei în istoric
        dosar = descarca_bvb.DESCARCARI / ZI.isoformat()
        for cale in sorted((dosar / "tranzactii").glob("*.csv")):
            with self.subTest(cale.stem):
                randuri = [r.split(";") for r in cale.read_text(encoding="utf-8").splitlines()[1:] if r]
                pe_piata = {}
                for r in randuri:
                    self.assertTrue(r[5].startswith("02.11.2026 "), r)
                    n, v = pe_piata.get(r[1], (0, 0))
                    pe_piata[r[1]] = (n + 1, v + int(r[3]))
                azi = {z.piata: (z.tranzactii, z.volum)
                       for z in incarca_html(cale.stem, ZI).zile if z.zi == ZI}
                self.assertEqual(pe_piata, azi)
                self.assertTrue((dosar / "registru" / f"{cale.stem}.html").exists())

    def test_aceleasi_cifre_ca_xlsx(self):
        comune = 0
        for p in sorted(istoric_bvb.DOSAR.glob("*.xlsx")):
            a = {(z.zi, z.piata): z for z in istoric_bvb.incarca(p.stem).zile}
            b = {(z.zi, z.piata): z for z in incarca_html(p.stem, ZI).zile}
            for k in a.keys() & b.keys():
                comune += 1
                self.assertEqual(a[k], b[k], (p.stem, k))
        self.assertEqual(comune, 1558)


if __name__ == "__main__":
    unittest.main()
