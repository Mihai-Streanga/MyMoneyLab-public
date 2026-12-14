"""Jurnalul artefactelor (`artefacte.py`; SPEC, „Artefactele finale”), pe dosare temporare și date sintetice."""
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from mymoneylab import artefacte, pagina


def asteapta_jurnal(secunde: float = 30) -> bool:
    """Până se scriu rândurile din coada jurnalului paginii; întoarce dacă s-au scris (mutată din `pagina`, B68)."""
    with pagina._lacat_jurnal:
        return pagina._lacat_jurnal.wait_for(lambda: not pagina._coada_jurnal, secunde)

ACUM = datetime(2026, 11, 8, 10, 0)


class Amprenta(unittest.TestCase):
    def test_se_schimba_cu_un_fisier_si_tine_lista(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "a.csv").write_text("1", encoding="utf-8")
            (d / "sub").mkdir()
            (d / "sub" / "b.json").write_text("{}", encoding="utf-8")
            n, h1, pe = artefacte.amprenta(d)
            self.assertEqual(n, 2)
            self.assertEqual(sorted(pe), ["a.csv", "sub/b.json"])
            (d / "a.csv").write_text("2", encoding="utf-8")
            _, h2, _ = artefacte.amprenta(d)
            self.assertNotEqual(h1, h2)

    def test_aceleasi_date_aceeasi_amprenta(self):
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            for d in (d1, d2):
                (Path(d) / "x.txt").write_text("acelasi", encoding="utf-8")
            self.assertEqual(artefacte.amprenta(Path(d1))[1], artefacte.amprenta(Path(d2))[1])


class Scrie(unittest.TestCase):
    def test_un_rand_pe_artefact_iesirea_si_amprentele_o_data(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as date_:
            (Path(date_) / "istoric.csv").write_text("zi;pret", encoding="utf-8")
            f = Path(d) / "artefacte.jsonl"
            for _ in range(2):
                self.assertEqual(artefacte.scrie(artefacte.CALCUL, {"cantitate": "2"}, {"pret": "98"}, "textul",
                                                 {"profit": "calculat"}, fisier=f, date_piata=Path(date_), acum=ACUM), "")
            randuri = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(randuri), 2)
            r = randuri[0]
            self.assertEqual((r["fel"], r["cine"], r["ora"]), ("calcul", "pagina", "2026-11-08T10:00:00"))
            self.assertEqual(r["date_piata"]["fisiere"], 1)
            self.assertEqual(r["commit"], artefacte.COMMIT)
            self.assertEqual(len(list((Path(d) / "iesiri").iterdir())), 1)
            self.assertEqual((Path(d) / "iesiri" / f"{r['iesire_sha256']}.txt").read_text(encoding="utf-8"), "textul")
            amp = json.loads((Path(d) / "amprente" / f"{r['date_piata']['sha256']}.json").read_text(encoding="utf-8"))
            self.assertEqual(list(amp), ["istoric.csv"])

    def test_eroarea_de_scriere_se_intoarce_nu_opreste(self):
        with tempfile.TemporaryDirectory() as d:
            blocat = Path(d) / "fisier"
            blocat.write_text("", encoding="utf-8")   # un fișier unde ar trebui un dosar
            motiv = artefacte.scrie(artefacte.RAPORT, {}, {}, "t", {}, fisier=blocat / "artefacte.jsonl",
                                    date_piata=Path(d))
            self.assertIn("n-a scris rândul", motiv)

    def test_oprit_in_teste_fara_fisier_dat(self):
        self.assertFalse(artefacte.SCRIE)
        self.assertEqual(artefacte.scrie(artefacte.RAPORT, {}, {}, "t", {}), "")


class PePagina(unittest.TestCase):
    """Calculatorul pe pagină scrie rândul, cu intrările ordinului; pe profilul dat, fără emisiune."""

    def test_calculatorul_scrie_randul(self):
        with tempfile.TemporaryDirectory() as d:
            vechi = artefacte.SCRIE, artefacte.FISIER
            artefacte.SCRIE, artefacte.FISIER = True, Path(d) / "artefacte.jsonl"
            try:
                cod, _ = pagina.raspuns_calculator("cantitate=2&pret=98&vanzare=99&profil=fidelis_din_2025")
                self.assertTrue(asteapta_jurnal())     # rândul se scrie în fundal, după pagină
            finally:
                artefacte.SCRIE, artefacte.FISIER = vechi
            self.assertEqual(cod, 200)
            r = json.loads((Path(d) / "artefacte.jsonl").read_text(encoding="utf-8").splitlines()[-1])
            self.assertEqual(r["fel"], "calcul")
            self.assertEqual((r["intrari"]["cantitate"], r["intrari"]["pret"], r["intrari"]["profil"]),
                             (2, "98", "fidelis_din_2025"))
            self.assertEqual(r["acoperire"]["profit"], "calculat")

    def test_fara_calcul_niciun_rand(self):
        with tempfile.TemporaryDirectory() as d:
            vechi = artefacte.SCRIE, artefacte.FISIER
            artefacte.SCRIE, artefacte.FISIER = True, Path(d) / "artefacte.jsonl"
            try:
                pagina.raspuns_calculator("cantitate=x&pret=98")
            finally:
                artefacte.SCRIE, artefacte.FISIER = vechi
            self.assertFalse((Path(d) / "artefacte.jsonl").exists())




if __name__ == "__main__":
    unittest.main()
