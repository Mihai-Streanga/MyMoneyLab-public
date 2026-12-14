"""Inventarul fișelor pe firme (pasul 1 al planului aprobat de autor pe 20.11.2026:
un document de lucru privat).

**Ce înseamnă.** Pe fiecare simbol din univers, ce date are fișa lui azi și ce îi lipsește: prețurile, cifrele bvb.ro,
formularele anuale, ultimul raport transcris, bugetul, dividendele, calendarul, fișierul de cifre al analizei
fundamentale și scorul macro pe firmă. „Rapid” se măsoară înainte de lucru, nu se ghicește; tabelul rămâne lista de
lucru și scade pe măsură ce firmele se completează. Coloanele goale ale liniei de pe fișă le adaugă pagina
(`pagina.html_inventar_firme`), fiindcă linia e a ei.

**Universul:** BET-XT, 29 de simboluri (`date/piata/bvb/indici-componenta.json`; decizia autorului, 18.11.2026), plus
`IN_AFARA`, firmele cerute de autor din afara lui.

**Familiile** (pasul 3 al planului): băncile și fondurile de investiții nu se judecă bine pe rândurile unei firme
obișnuite (la bănci cifra principală e P/BV; la fonduri, discountul față de activul net). Băncile sunt cele cu
formularul de bancă al MF (`fundamentale-banci.json`); fondurile, componența BET-FI.

`py -m mymoneylab.inventar_firme`: tabelul în text.

Ce nu acoperă: nu spune dacă cifrele sunt la zi față de ultimul raport publicat (asta, „de reactualizat” pe fișă), ci
numai dacă există și din ce zi sunt.
"""
from __future__ import annotations

import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from mymoneylab import bugete

RADACINA = Path(__file__).resolve().parents[2]
BVB = RADACINA / "date" / "piata" / "bvb"
COMPONENTA = BVB / "indici-componenta.json"
INDICE = "BET-XT"
IN_AFARA: tuple = ("RRC",)     # firmele cerute de autor în afara BET-XT, cu motivul în un document de lucru privat;
                               # RRC (Rompetrol Rafinare), grupul energiei: simbolul, de la autor (20.11.2026)
REZULTATE = RADACINA / "date" / "piata" / "rezultate" / "rezultate-la-zi.csv"
FUNDAMENTALE = RADACINA / "date" / "piata" / "fundamentale"
CALENDAR = RADACINA / "date" / "piata" / "bvb" / "calendar_bvb.json"

OBISNUITA, BANCA, FOND = "firmă", "bancă", "fond de investiții"
SURSE = ("prețuri", "formular anual", "raport la zi", "buget", "dividende", "calendar", "fișier de cifre",
         "macro pe firmă")
LIPSA = ""


@dataclass(frozen=True)
class Rand:
    simbol: str
    familia: str
    surse: dict             # {sursa: ce are („2025”, „30.06.2026”) sau LIPSA}

    @property
    def lipsesc(self) -> tuple:
        return tuple(k for k in SURSE if self.surse.get(k, LIPSA) == LIPSA)


def _json(cale: Path):
    try:
        return json.loads(cale.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def universul(componenta: Path = COMPONENTA) -> tuple:
    """Simbolurile BET-XT, în ordinea din fișier, plus `IN_AFARA`."""
    d = _json(componenta) or {}
    return tuple(dict.fromkeys(tuple(d.get("indici", {}).get(INDICE, ())) + IN_AFARA))


def _zi(iso: str) -> str:
    return f"{iso[8:10]}.{iso[5:7]}.{iso[:4]}" if len(iso) >= 10 else iso


def _ultimul_an(fisiere: tuple, simbol: str) -> str:
    ani = [int(x["an"]) for f in fisiere for x in ((_json(BVB / f) or {}).get("cifre", ())) if x.get("simbol") == simbol]
    return str(max(ani)) if ani else LIPSA


def _ultima_zi_pret(simbol: str) -> str:
    try:
        with open(BVB / "actiuni" / f"{simbol}.csv", encoding="utf-8") as f:
            zile = [r["data"] for r in csv.DictReader(f)]
    except (OSError, KeyError):
        return LIPSA
    return _zi(max(zile)) if zile else LIPSA


def inventar(simboluri: tuple | None = None) -> list:
    """[Rand] pe fiecare simbol: familia și, pe fiecare sursă din `SURSE`, ce are (ziua sau anul) sau LIPSA."""
    from mymoneylab import fundamental_scor as fs, macro_titlu as mt
    simboluri = universul() if simboluri is None else simboluri
    comp = (_json(COMPONENTA) or {}).get("indici", {})
    fonduri = set(comp.get("BET-FI", ()))
    banci = {x.get("simbol") for x in ((_json(BVB / "fundamentale-banci.json") or {}).get("cifre", ()))}
    rezultate = {}
    try:
        with open(REZULTATE, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rezultate[r["simbol"]] = max(rezultate.get(r["simbol"], ""), r["sfarsit"])
    except OSError:
        pass
    try:
        bg = bugete.incarca()
    except (OSError, ValueError):
        bg = {}
    divid = {}
    for p in (_json(BVB / "dividende.json") or {}).get("plati", ()):
        divid[p["simbol"]] = max(divid.get(p["simbol"], ""), p["data_ex"])
    calendar = set((_json(CALENDAR) or {}).get("calendare", {}))
    rez = []
    for s in simboluri:
        ani_buget = sorted(a for (x, a) in bg if x == s)
        rez.append(Rand(s, BANCA if s in banci else FOND if s in fonduri else OBISNUITA, {
            "prețuri": _ultima_zi_pret(s),
            "formular anual": _ultimul_an(("fundamentale.json", "fundamentale-grupuri.json", "fundamentale-banci.json"), s),
            "raport la zi": _zi(rezultate[s]) if s in rezultate else LIPSA,
            "buget": str(ani_buget[-1]) if ani_buget else LIPSA,
            "dividende": _zi(divid[s]) if s in divid else LIPSA,
            "calendar": "da" if s in calendar else LIPSA,
            "fișier de cifre": "da" if s in fs.CIFRE else LIPSA,
            "macro pe firmă": "da" if s in mt.TITLURI else LIPSA,
        }))
    return rez


def text(rr: list) -> str:
    cap = ("simbol", "familia") + SURSE
    rows = [cap] + [(r.simbol, r.familia) + tuple(r.surse[k] or "—" for k in SURSE) for r in rr]
    lat = [max(len(x[i]) for x in rows) for i in range(len(cap))]
    linii = ["  ".join(c.ljust(lat[i]) for i, c in enumerate(x)) for x in rows]
    lipsa = {k: sum(1 for r in rr if k in r.lipsesc) for k in SURSE}
    return "\n".join(linii + ["", f"{len(rr)} simboluri; lipsesc: " + ", ".join(f"{k} {n}" for k, n in lipsa.items())])


def main(argv=None) -> int:
    print(text(inventar()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
