"""Regula autorului (8.12.2026): ce se descarcă și nu mai e folosit se șterge singur (`curata_cache`)."""
import os
import re
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from mymoneylab import curata_cache as cc

SRC = Path(__file__).resolve().parents[1] / "src" / "mymoneylab"


class Curatenia(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.cache = Path(self.d.name)
        self.acum = time.time()

    def tearDown(self):
        self.d.cleanup()

    def _fa(self, nume: str, zile: float, dosar: bool = True) -> Path:
        p = self.cache / nume
        f = p / "a.pdf" if dosar else p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"x" * 10)
        t = self.acum - zile * 86400
        os.utime(f, (t, t))
        return p

    def test_vechi_nelistat_se_sterge_nou_si_pastrat_raman(self):
        self._fa("documente-abc", 30)
        self._fa("tmp-x.pdf", 30, dosar=False)
        self._fa("documente-in-lucru", 3)
        self._fa("tranzactii", 400)
        sterse = cc.de_sters(self.cache, date(2026, 12, 8), acum=self.acum, radacina=None)
        self.assertEqual(sorted(p.name for p, _ in sterse), ["documente-abc", "tmp-x.pdf"])
        self.assertEqual(cc.sterge(sterse), 20)
        self.assertEqual(sorted(p.name for p in self.cache.iterdir()), ["documente-in-lucru", "tranzactii"])

    def test_pastrat_expirat_se_sterge(self):
        self._fa("surse-cu-termen", 30)
        with mock.patch.dict(cc.PASTRATE, {"surse-cu-termen": ("probă", date(2027, 3, 31))}):
            self.assertEqual(cc.de_sters(self.cache, date(2027, 3, 31), acum=self.acum, radacina=None), [])
            self.assertEqual([p.name for p, _ in cc.de_sters(self.cache, date(2027, 4, 1), acum=self.acum, radacina=None)],
                             ["surse-cu-termen"])

    def test_fara_gratie_sterge_si_ce_e_nou(self):
        self._fa("documente-in-lucru", 1)
        self.assertEqual(len(cc.de_sters(self.cache, gratie=0, acum=self.acum, radacina=None)), 1)

    def test_in_radacina_numai_tmp_si_fara_cele_folosite(self):
        rad = self.cache / "radacina"
        for nume in ("tmp-fisa-veche", "tmp-conducerea-pdf", "src", "date"):
            self._fa(f"radacina/{nume}", 30)
        sterse = cc.de_sters(self.cache / "gol", acum=self.acum, radacina=rad)
        self.assertEqual([p.name for p, _ in sterse], ["tmp-fisa-veche"])

    def test_ce_se_pastreaza_fara_data_e_citit_de_cod(self):
        """O intrare păstrată „cât o citește codul” trebuie să apară în `src/`, în afara modulului acesta."""
        cod = "\n".join(p.read_text(encoding="utf-8") for p in SRC.glob("*.py") if p.name != "curata_cache.py")
        cod += "\n".join(p.read_text(encoding="utf-8") for p in (SRC.parents[1] / ".claude").glob("*.py"))
        for nume, (motiv, pana_la) in {**cc.PASTRATE, **cc.PASTRATE_RADACINA}.items():
            self.assertTrue(motiv)
            if pana_la is None:
                self.assertRegex(cod, re.escape(nume.split(".")[0]), nume)

    def test_descarcarea_de_seara_cheama_curatenia(self):
        self.assertIn("curata_cache.seara()", (SRC / "descarca_bvb.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
