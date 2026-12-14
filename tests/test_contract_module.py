"""Contractul de module (B9; `docs/ARHITECTURA.md`, „Contractul de module”): cine are voie să importe pe cine.

Graful se citește din arborele de sintaxă al fiecărui modul din `src/mymoneylab/`, cu importurile din interiorul
funcțiilor. O regulă se schimbă aici și în ARHITECTURA, în același commit, cu motivul."""
import ast
import unittest
from pathlib import Path

DOSAR = Path(__file__).resolve().parents[1] / "src" / "mymoneylab"

NUCLEU = {"forma", "zile_bursa", "costuri", "curs_bnr", "dobanda", "randament", "emisiuni", "istoric_bvb",
          "broker", "artefacte"}
VARF = "pagina"
NUMAI_DIN_PAGINA = {"export", "manual"}
USILE_API = {"confirmari", "descarca_api", "descarca_bvb", "executie", "jurnal", "portofoliu",
             "verifica_randament", "sintetic",     # `sintetic`, ca să închidă contul în instanța de probă
             "univers", "istoric_actiuni",   # v2: lista titlurilor, istoricul pe 10 ani, cupoanele
             "studiul_zilei",   # tranzacțiile din API, copia locală a studiului zilei
             "tranzactii_zilei"}   # tranzacțiile ultimelor ședințe, pentru graficul pe 1 zi și 5 zile
CERCURI_V1 = [
    {"istoric", "portofoliu"},
    {"calculator", "calendar_studiu", "confirmari", "curba", "descarca_api",
     "descarca_bvb", "deschidere", "durata", "exercitiu_sub_piata", "istoric_lipit", "jurnal", "lichiditate",
     "raport", "registru", "seara"},
]


def graful(dosar: Path = DOSAR) -> dict[str, set[str]]:
    module = {p.stem for p in dosar.glob("*.py") if p.stem != "__init__"}
    g = {}
    for m in module:
        importate = set()
        for n in ast.walk(ast.parse((dosar / f"{m}.py").read_text(encoding="utf-8"))):
            if isinstance(n, ast.ImportFrom) and n.module == "mymoneylab":
                importate |= {a.name for a in n.names if a.name in module}
            elif isinstance(n, ast.ImportFrom) and (n.module or "").startswith("mymoneylab."):
                importate.add(n.module.split(".")[1])
            elif isinstance(n, ast.Import):
                importate |= {a.name.split(".")[1] for a in n.names if a.name.startswith("mymoneylab.")}
        g[m] = importate - {m}
    return g


def cercuri(g: dict[str, set[str]]) -> list[set[str]]:
    """Componentele tare conexe cu mai mult de un modul (Tarjan, iterativ)."""
    index, jos, stiva, pe_stiva, rez, n = {}, {}, [], set(), [], 0
    for start in sorted(g):
        if start in index:
            continue
        drum = [(start, iter(sorted(g[start])))]
        index[start] = jos[start] = n; n += 1; stiva.append(start); pe_stiva.add(start)
        while drum:
            v, urmasi = drum[-1]
            w = next(urmasi, None)
            if w is not None:
                if w not in index:
                    index[w] = jos[w] = n; n += 1; stiva.append(w); pe_stiva.add(w)
                    drum.append((w, iter(sorted(g[w]))))
                elif w in pe_stiva:
                    jos[v] = min(jos[v], index[w])
                continue
            drum.pop()
            if drum:
                jos[drum[-1][0]] = min(jos[drum[-1][0]], jos[v])
            if jos[v] == index[v]:
                c = set()
                while True:
                    w = stiva.pop(); pe_stiva.discard(w); c.add(w)
                    if w == v:
                        break
                if len(c) > 1:
                    rez.append(c)
    return rez


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = graful()

    def importatori(self, m: str) -> set[str]:
        return {k for k, v in self.g.items() if m in v}

    def test_nucleul_importa_numai_din_nucleu(self):
        self.assertTrue(NUCLEU <= set(self.g), NUCLEU - set(self.g))
        rele = {m: sorted(self.g[m] - NUCLEU) for m in NUCLEU if self.g[m] - NUCLEU}
        self.assertEqual(rele, {})

    def test_pagina_e_varful(self):
        self.assertEqual(self.importatori(VARF), set())
        for m in NUMAI_DIN_PAGINA:
            with self.subTest(m):
                self.assertEqual(self.importatori(m), {VARF})

    def test_api_prin_usile_lui(self):
        self.assertEqual(self.importatori("broker"), USILE_API)

    def test_cercurile_numai_cele_de_la_v1(self):
        self.assertCountEqual(cercuri(self.g), CERCURI_V1)

    def test_harta_are_un_rand_pe_fiecare_modul(self):
        """B62 (auditul v2; un document de lucru privat, 3): `ARHITECTURA.md` promite harta întreagă. Tabelul din „Modulele”
        față de `src/mymoneylab/*.py`, în ambele sensuri: un modul nou fără rând oprește commit-ul care îl aduce."""
        import re
        text = (DOSAR.parents[1] / "docs" / "ARHITECTURA.md").read_text(encoding="utf-8")
        modulele = text.split("\n## Modulele", 1)[1].split("\n## ", 1)[0]
        in_harta = set(re.findall(r"^\| `([a-z_0-9]+)\.py` \|", modulele, re.M))
        pe_disc = {p.stem for p in DOSAR.glob("*.py") if p.stem != "__init__"}
        self.assertEqual(sorted(pe_disc - in_harta), [], "module fără rând în ARHITECTURA.md")
        self.assertEqual(sorted(in_harta - pe_disc), [], "rânduri fără modul pe disc")


class Unealta(unittest.TestCase):
    def test_cercurile_pe_un_graf_mic(self):
        g = {"a": {"b"}, "b": {"a", "c"}, "c": set(), "d": {"e"}, "e": {"d"}, "f": {"f"} - {"f"}}
        self.assertCountEqual(cercuri(g), [{"a", "b"}, {"d", "e"}])

    def test_graful_vede_importul_din_functie(self):
        self.assertIn("raport", graful()["calculator"])


if __name__ == "__main__":
    unittest.main()
