"""Emisiunile Fidelis listate la BVB, din paginile BVB (`date/piata/bvb/emisiuni.json`), și edițiile.

Pagina unei emisiuni dă cuponul, ziua scadenței și ziua listării („Data start tranzactionare”), nu și
ziua emisiunii. Cupoanele cad la aniversarea emisiunii, iar scadența e și ea o aniversare, deci ziua
emisiunii e aniversarea scadenței din anul listării, dacă nu e după listare (altfel, din anul dinainte).
Verificat pe R2706A (emisă 19.06.2025, listată 20.06.2025) și pe dobânda din cele patru fișiere BVB.

Emisiunile de dinainte de 2025 (cu comisionul fix de 0,3 euro) sunt scoase de tot: `incarca` nu le dă
(decizia autorului, 11.11.2026, deciziile închise (private)); rămân în `emisiuni.json`, ca listă a paginii BVB.
`din_2025` alege, implicit, numai emisiunile în lei.

Emisiunile în euro (datoria 21) stau în alt fișier, `FISIER_EUR`, și le încarcă numai codul care le cere:
`incarca(FISIER_EUR)`, apoi `din_2025(…, "EUR")`. Altfel, ar intra în tot ce cheamă `incarca()` fără filtru
(portofoliul, descărcarea de seară, pagina). Simbolul lor e cel al perechii în lei cu „E” la capăt (R2706AE).
"""
import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from mymoneylab.dobanda import Emisiune

RADACINA = Path(__file__).resolve().parents[2] / "date" / "piata"
FISIER = RADACINA / "bvb" / "emisiuni.json"
FISIER_EUR = RADACINA / "bvb" / "emisiuni_eur.json"
FISIER_EDITII = RADACINA / "editii_fidelis.json"
PRAG_FARA_FIX = date(2025, 1, 1)


@dataclass(frozen=True)
class Listare:
    emisiune: Emisiune
    listare: date
    emise: int
    moneda: str


@dataclass(frozen=True)
class Editie:
    inceput: date          # prima zi de subscriere
    sfarsit: date
    sursa: str


def ziua_emisiunii(scadenta: date, listare: date) -> date:
    zi = scadenta.replace(year=listare.year)
    return zi if zi <= listare else scadenta.replace(year=listare.year - 1)


def ani(e: Emisiune) -> int:
    """Anii emisiunii = anul scadenței − anul emiterii: emiterea e aniversarea scadenței (`ziua_emisiunii`)."""
    return e.scadenta.year - e.emisa.year


def incarca(cale=FISIER) -> dict[str, Listare]:
    continut = json.loads(Path(cale).read_text(encoding="utf-8"))
    referinte = {s: tuple(date.fromisoformat(z) for z in zile)
                 for s, zile in continut["referinte"]["zile"].items()}
    rezultat = {}
    for e in continut["emisiuni"]:
        listare, scadenta = date.fromisoformat(e["listare"]), date.fromisoformat(e["scadenta"])
        if ziua_emisiunii(scadenta, listare) < PRAG_FARA_FIX:
            continue
        emisiune = Emisiune(e["simbol"], Decimal(e["cupon"]), ziua_emisiunii(scadenta, listare), scadenta,
                            referinte.get(e["simbol"], ()), Decimal(e["nominal"]))
        rezultat[e["simbol"]] = Listare(emisiune, listare, e["emise"], e["moneda"])
    return rezultat


def din_2025(emisiuni: dict[str, Listare], moneda: str = "RON") -> dict[str, Listare]:
    return {s: l for s, l in emisiuni.items() if l.emisiune.emisa >= PRAG_FARA_FIX and l.moneda == moneda}


def editii(cale=FISIER_EDITII) -> list[Editie]:
    continut = json.loads(Path(cale).read_text(encoding="utf-8"))
    return [Editie(date.fromisoformat(e["subscriere"][0]), date.fromisoformat(e["subscriere"][1]), e["sursa"])
            for e in continut["editii"]]
