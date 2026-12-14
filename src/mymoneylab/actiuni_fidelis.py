"""M2, „acțiuni sau Fidelis” (pagina „Analize”, propunerea validată de autor, 18.11.2026; planul comis înaintea primei
scrieri: `docs/Jurnal-forecast.md`, „Planul M2”).

**Ce înseamnă.** Șansa ca bursa (BET cu dividendele, prin TVBETETF) să aducă în 3 și în 12 luni mai mult decât
Fidelis-ul de referință, scrisă înainte și judecată după. Răspunde la „pun banii noi în acțiuni sau în Fidelis?”.

**Evenimentul** (pe orizontul h, de la ziua scrierii): TVBETETF cu dividendele brute reinvestite a urcat cu mai mult
decât cuponul Fidelis-ului de referință × h / 12. **Fidelis-ul de referință** la o zi: emisiunea în lei cu durata cea
mai scurtă din ultima ediție listată până atunci, fără seriile „+1 p.” pentru donatori (regula din
`curba.cupon_majorat`: cuponul exact cu 1 punct peste o altă emisiune cu aceeași scadență).

**Reperul** (`reper`): de câte ori s-a întâmplat evenimentul, la fiecare sfârșit de lună din august 2020 (primul
Fidelis) până la ultimul care are deja h luni după el. **Regula `macro_plus_minus` v1** (exercițiu, netestat; treptele
alese, nu căutate): reperul + 0,10 când scorul macro citește „vânt din spate”, − 0,10 la „vânt din față”, neschimbat la
„echilibru”; la 3 luni, citirea coloanei trimestrului următor; la 12 luni, citirea sumei celor patru trimestre față de
de patru ori pragul (`macro_scor.prag`).

**Ce nu acoperă:** dividendele intră brute, cuponul Fidelis e fără impozit: la egalitate, Fidelis e puțin mai bun;
cuponul se ia simplu, fără reinvestire; TVBETETF are costurile fondului.

`py -m mymoneylab.actiuni_fidelis`: reperul, regula și forecastul de azi; `--scrie`: îl adaugă în
`date/jurnal/actiuni-fidelis.jsonl` (o zi, o dată).
"""
from __future__ import annotations

import bisect
import calendar
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from mymoneylab import macro_scor as m
from mymoneylab import tehnic

RADACINA = Path(__file__).resolve().parents[2]
BVB = RADACINA / "date" / "piata" / "bvb"
JURNAL = RADACINA / "date" / "jurnal" / "actiuni-fidelis.jsonl"
PIATA = "TVBETETF"
ORIZONTURI = (3, 12)
REGULA, VERSIUNE = "macro_plus_minus", "1"
PAS = 0.10
INCEPUT = date(2020, 8, 1)


@dataclass(frozen=True)
class Fidelis:
    simbol: str
    cupon: float
    listare: date
    scadenta: date


def emisiuni(bvb=BVB) -> list[Fidelis]:
    """Fidelis în lei, fără donatori: istoricul (`fidelis-cupoane.json`, cu cele scadente) și lista de azi
    (`emisiuni.json`), unite pe simbol."""
    ist = json.loads((Path(bvb) / "fidelis-cupoane.json").read_text(encoding="utf-8"))["emisiuni"]
    azi = [e for e in json.loads((Path(bvb) / "emisiuni.json").read_text(encoding="utf-8"))["emisiuni"]
           if e.get("moneda") == "RON"]
    toate = {e["simbol"]: e for e in azi} | {e["simbol"]: e for e in ist}
    pe_scadenta = defaultdict(set)
    for e in toate.values():
        pe_scadenta[e["scadenta"]].add(float(e["cupon"]))
    return sorted((Fidelis(s, float(e["cupon"]), date.fromisoformat(e["listare"]), date.fromisoformat(e["scadenta"]))
                   for s, e in toate.items()
                   if not e.get("donatori") and float(e["cupon"]) - 1 not in pe_scadenta[e["scadenta"]]),
                  key=lambda f: (f.listare, f.scadenta))


def referinta(zi: date, ff: list[Fidelis]) -> Fidelis | None:
    """Emisiunea cu durata cea mai scurtă din ultima ediție listată până la zi (inclusiv)."""
    listate = [f for f in ff if f.listare <= zi]
    if not listate:
        return None
    # o ediție = listările dintr-o fereastră de 10 zile (emisiunile unei ediții se listează în zile apropiate)
    ultima = max(f.listare for f in listate)
    editia = [f for f in listate if (ultima - f.listare).days <= 10]
    return min(editia, key=lambda f: (f.scadenta - f.listare, f.simbol))


def _plus_luni(d: date, luni: int) -> date:
    a, l = divmod(d.month - 1 + luni, 12)
    an, luna = d.year + a, l + 1
    return date(an, luna, min(d.day, calendar.monthrange(an, luna)[1]))


def _la(zile: list, x: list, zi: date) -> float | None:
    k = bisect.bisect_right(zile, zi) - 1
    return x[k] if k >= 0 and (zi - zile[k]).days <= 7 else None


def s_a_intamplat(zi: date, luni: int, zile: list, tr: list, ff: list[Fidelis]) -> bool | None:
    """Evenimentul de la zi, pe `luni`; None dacă nu e încă știut sau lipsește referința."""
    sf, ref = _plus_luni(zi, luni), referinta(zi, ff)
    if ref is None or sf > zile[-1]:
        return None
    a, b = _la(zile, tr, zi), _la(zile, tr, sf)
    if a is None or b is None:
        return None
    return b / a - 1 > ref.cupon / 100 * luni / 12


def sfarsituri_de_luna(zile: list, de_la: date = INCEPUT) -> list[date]:
    return [zile[i] for i in range(len(zile) - 1) if zile[i] >= de_la and zile[i].month != zile[i + 1].month]


def reper(luni: int, zile: list, tr: list, ff: list[Fidelis]) -> tuple[float, int, int]:
    """(frecvența, de câte ori, din câte) la sfârșiturile de lună cu h luni știute după ele."""
    rr = [s_a_intamplat(z, luni, zile, tr, ff) for z in sfarsituri_de_luna(zile)]
    rr = [r for r in rr if r is not None]
    return sum(rr) / len(rr), sum(rr), len(rr)


def citirea(luni: int, scoruri=None, maxim_: int | None = None) -> tuple[int, str]:
    """(scorul folosit, citirea lui): la 3 luni, trimestrul următor; la 12, suma celor patru față de 4 × prag."""
    s = m.scor() if scoruri is None else scoruri
    mx = m.maxim() if maxim_ is None else maxim_
    if luni == 3:
        return s[1], m.citire(s[1], mx)
    suma, p = sum(s[1:5]), 4 * m.prag(mx)
    return suma, "vânt din spate" if suma >= p else "vânt din față" if suma <= -p else "echilibru"


def p(reper_: float, citire: str) -> float:
    return round(reper_ + {"vânt din spate": PAS, "vânt din față": -PAS}.get(citire, 0.0), 4)


def forecasturi(zi: date | None = None, date_=None) -> list[dict]:
    zile, tr, ff = date_ or _date()
    zi = zi or zile[-1]
    ref = referinta(zi, ff)
    rez = []
    for h in ORIZONTURI:
        fr, da, din = reper(h, zile, tr, ff)
        scor, cit = citirea(h)
        rez.append({"zi": zi.isoformat(), "eveniment": "M2", "luni": h, "pana": _plus_luni(zi, h).isoformat(),
                    "p": p(fr, cit), "reper": round(fr, 4), "reper_cazuri": f"{da} din {din}", "regula": REGULA,
                    "versiune": VERSIUNE, "scor_macro": scor, "citire": cit, "editia_scorului": m.EDITIA,
                    "referinta": ref.simbol if ref else None, "cupon": ref.cupon if ref else None})
    return rez


def _date():
    s = tehnic.serie(PIATA)
    return s.zile, s.tr, emisiuni()


def scrie(cale=JURNAL, date_=None, scris: str = "") -> int:
    """Forecasturile zilei (ultima ședință); o zi scrisă deja oprește."""
    ff = forecasturi(date_=date_)
    cale = Path(cale)
    vechi = {json.loads(x)["zi"] for x in cale.read_text(encoding="utf-8").splitlines() if x.strip()} \
        if cale.exists() else set()
    if ff[0]["zi"] in vechi:
        raise ValueError(f"ziua {ff[0]['zi']} e scrisă deja")
    with open(cale, "a", encoding="utf-8", newline="\n") as f:
        for x in ff:
            f.write(json.dumps({"scris": scris or date.today().isoformat(), **x}, ensure_ascii=False) + "\n")
    return len(ff)


def stare(cale=JURNAL) -> str:
    cale = Path(cale)
    rr = [json.loads(x) for x in cale.read_text(encoding="utf-8").splitlines() if x.strip()] if cale.exists() else []
    if not rr:
        return "neînceput: planul se scrie înaintea primei scrieri"
    azi = date.today().isoformat()
    judecabile = [r for r in rr if r["pana"] <= azi]
    return f"{len(rr)} scrise înainte; " + (f"{len(judecabile)} cu orizontul trecut" if judecabile else
                                             "nejudecat încă (primul orizont: " + f'{date.fromisoformat(min(r["pana"] for r in rr)):%d.%m.%Y}' + ")")


def main(argv) -> int:
    for x in forecasturi():
        print(f"{x['luni']:>2} luni (până la {x['pana']}): reper {x['reper']} ({x['reper_cazuri']}); scorul macro "
              f"{x['scor_macro']} → {x['citire']}; p = {x['p']}; referința {x['referinta']} ({x['cupon']}%)")
    if "--scrie" in argv:
        print(f"scrise: {scrie()}")
    print(stare())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
