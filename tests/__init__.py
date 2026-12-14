"""Testele MyMoneyLab. Rulare, din rădăcina proiectului:

    py -m unittest discover -s tests -t .

Pachetul stă în `src/`; calea se adaugă aici, fără instalare.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

# În ședință, „Forecast” descarcă singur de pe bvb.ro la intrare; în teste, nu (4.11.2026: o rulare a
# testelor a pornit o descărcare reală).
from mymoneylab import pagina  # noqa: E402

pagina.SINGUR = False

# Înaintea descărcării, `descarca_bvb` așteaptă rețeaua (DNS); în teste, numele se „rezolvă” fără rețea.
from mymoneylab import descarca_bvb  # noqa: E402

descarca_bvb.rezolva_numele = lambda gazda, port: []

# Pe pagina de pornire, câștigul pe tot portofoliul citește portofoliul autorului și, când e vechi, API-ul; în teste,
# nu (7.11.2026). Banda se probează pe portofoliul sintetic, în `test_portofoliu.CastigTotal`.
pagina.CASTIG_LA_PORNIRE = False

# Raportul, calculul și exercițiul arătate de pagină scriu un rând în jurnalul artefactelor al autorului
# (`date/personal/jurnal/`); în teste, nu (8.11.2026). Jurnalul se probează pe dosare temporare, în `test_artefacte`.
from mymoneylab import artefacte  # noqa: E402

artefacte.SCRIE = False


def fara_referinte(lista: dict, *simboluri) -> dict:
    """Lista emisiunilor, cu datele de referință scoase pe simbolurile date: refuzul „trebuie data de referință” se
    probează așa, de când `emisiuni.json` le are pe toate (9.11.2026, de pe bvb.ro, „Detalii instrument”)."""
    import dataclasses
    return {**lista, **{s: dataclasses.replace(lista[s], emisiune=dataclasses.replace(lista[s].emisiune, referinte=()))
                        for s in simboluri}}

# Calculatorul completează câmpurile din portofoliul deținut (`pagina.detinute`); fără mutare, testele citeau
# portofoliul autorului din `date/personal/` (găsit la B23, 11.11.2026). În teste, portofoliul implicit e o cale goală,
# în afara depozitului; cine are nevoie de unul își pune portofoliul sintetic (`mock.patch.object`).
import tempfile  # noqa: E402

from mymoneylab import portofoliu  # noqa: E402

portofoliu.FISIER = Path(tempfile.gettempdir()) / "tmp-mymoneylab-teste" / "portofoliu.json"

# Copia publică: testele din `tests/privat.toml` cer fișiere păstrate în depozitul privat și se sar, cu motivul lor.
def load_tests(loader, standard_tests, pattern):
    import tomllib
    import unittest
    aici = Path(__file__).resolve().parent
    privat = {t["id"]: t["motiv"] for t in tomllib.loads((aici / "privat.toml").read_text(encoding="utf-8"))["teste"]}
    suita = loader.discover(start_dir=str(aici), pattern=pattern or "test*.py", top_level_dir=str(aici.parent))

    def toate(s):
        for t in s:
            yield from (toate(t) if isinstance(t, unittest.TestSuite) else (t,))

    gasite = set()
    for t in toate(suita):
        if t.id() in privat:
            gasite.add(t.id())
            setattr(type(t), t._testMethodName, unittest.skip(privat[t.id()])(getattr(type(t), t._testMethodName)))
    if lipsa := sorted(set(privat) - gasite):
        raise RuntimeError(f"tests/privat.toml: nu mai sunt în suită: {lipsa}")
    standard_tests.addTests(suita)
    return standard_tests
