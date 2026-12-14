"""Instanța de probă pe date sintetice (B33): după mutare, nicio cale a modulelor nu mai arată spre `date/personal/`,
contul e închis, iar pagina se servește din portofoliul sintetic.

Mutarea schimbă modulele pentru tot procesul, deci proba rulează într-un proces separat, pe un dosar `tmp-*`."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RADACINA = Path(__file__).resolve().parents[1]

PROBA = r"""
import json, sys, threading, urllib.request
from pathlib import Path
from mymoneylab import sintetic, pagina, portofoliu, broker, confirmari, jurnal, artefacte
inainte = sintetic.ramase()
mutate = sintetic.muta(Path(sys.argv[1]))
try:
    broker.citeste_parola()
    cont = "deschis"
except broker.EroareAPI:
    cont = "inchis"
s = pagina.server(0)
threading.Thread(target=s.serve_forever, daemon=True).start()
adresa = f"http://127.0.0.1:{s.server_address[1]}"
pagini = {}
for cale in ("/", "/portofoliu"):
    with urllib.request.urlopen(adresa + cale, timeout=120) as r:
        pagini[cale] = (r.status, "R3201A" in r.read().decode("utf-8"))
s.shutdown()
print(json.dumps({"inainte": inainte, "mutate": mutate, "ramase": sintetic.ramase(), "cont": cont,
                  "autor": portofoliu.FISIER_AUTOR, "fisiere": [str(p) for p in (portofoliu.FISIER, confirmari.FISIER,
                  jurnal.FISIER, artefacte.FISIER, portofoliu.DESCARCARI)], "pagini": pagini}))
"""


class InstantaDeProba(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = tempfile.TemporaryDirectory(prefix="tmp-sintetic-test-", dir=RADACINA)
        cls.addClassCleanup(d.cleanup)
        cls.dosar = Path(d.name).resolve()
        r = subprocess.run([sys.executable, "-c", PROBA, str(cls.dosar / "s")], cwd=RADACINA, capture_output=True,
                           text=True, encoding="utf-8", timeout=600,
                           env={**__import__("os").environ, "PYTHONPATH": str(RADACINA / "src")})
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.rez = json.loads(r.stdout.strip().splitlines()[-1])

    def test_nimic_nu_mai_arata_spre_date_personal(self):
        self.assertGreater(len(self.rez["inainte"]), 0)       # proba vede căile, înainte
        self.assertEqual(self.rez["ramase"], [])
        for f in self.rez["fisiere"]:
            with self.subTest(f):
                self.assertTrue(Path(f).resolve().is_relative_to(self.dosar), f)

    def test_constantele_si_valorile_implicite_mutate(self):
        for nume in ("portofoliu.FISIER", "confirmari.FISIER", "jurnal.FISIER", "artefacte.DOSAR",
                     "confirmari.incarca()", "jurnal.citeste()"):
            with self.subTest(nume):
                self.assertIn(nume, self.rez["mutate"])

    def test_contul_inchis(self):
        self.assertEqual(self.rez["cont"], "inchis")
        self.assertIsNone(self.rez["autor"])                  # `la_zi` nu reîmprospătează portofoliul de probă

    def test_pagina_pe_portofoliul_sintetic(self):
        self.assertEqual(self.rez["pagini"]["/"][0], 200)
        self.assertEqual(self.rez["pagini"]["/portofoliu"], [200, True])   # ordinul sintetic la R3201A



class PortulSiAspectul(unittest.TestCase):
    def test_portul_probei_nu_e_al_aplicatiei_nici_al_vecinului(self):
        """B77 (auditul v2): pe 8791 stă permanent myXTBmoney, deci proba nu mai pornea fără `--port`."""
        import importlib
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
        sintetic, pagina = importlib.import_module("mymoneylab.sintetic"), importlib.import_module("mymoneylab.pagina")
        self.assertNotIn(sintetic.PORT, (pagina.PORT, 8791))
        # B75: pe un ecran îngust, tabelul firmelor derulează în chenar, nu-și strânge coloanele peste cifre
        self.assertIn(".linia-standard table.indici { min-width: 1240px; }", pagina.CSS)

if __name__ == "__main__":
    unittest.main()
