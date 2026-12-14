"""M1, regimul pieței (pagina „Analize”, propunerea validată de autor, 18.11.2026; planul comis înaintea primei
scrieri: `docs/Jurnal-forecast.md`, „Planul M1”).

**Ce înseamnă.** O etichetă pe lună, în trei cuvinte: lumea caută risc sau fuge de el; bursa de la București urcă
hotărât, coboară hotărât sau se plimbă; e agitată sau liniștită. Nu e forecast singur: e starea în care se scriu
celelalte forecasturi, ca să le putem număra și pe regimuri.

**Regulile** (alese, nu căutate pe trecut; exercițiu, netestat):
  - **riscul**: VIX (indicele fricii pe bursa americană, Cboe) la ultima închidere de la sau dinainte de zi: sub
    `PRAG_VIX` (20) → „caută risc”; altfel „fuge de risc”;
  - **direcția**: regula de trend a capitolului tehnic (`tehnic.trend`, fără ADX), pe TVBETETF cu dividendele: peste
    media pe 200 de ședințe care urcă față de acum 20 → „urcă hotărât”; sub ea, care coboară → „coboară hotărât”;
    altfel „se plimbă”;
  - **agitația**: volatilitatea TVBETETF pe ultimele 20 de ședințe (anualizată) față de mediana aceleiași cifre la
    sfârșiturile de lună din cei 5 ani dinainte (cel puțin 24 de luni): peste → „agitată”; altfel „liniștită”.

**Pe pagină** („Analize” → Macro, `pagina.html_regim`): cele trei întrebări, fiecare cu regula și cifrele ei (VIX și pragul; prețul, media pe 200 de ședințe și media de acum 20, câmpurile `pret`, `media`, `media_inainte`, din 19.11.2026; volatilitatea și mediana).
**Scrierea**: la sfârșitul fiecărei luni, odată cu jurnalul forecasturilor, eticheta lunii încheiate, în
`date/jurnal/regim.jsonl` (o lună, o dată). Eticheta pe lunile trecute (`istoric`) e descriere, pentru numărat.

**Ce nu acoperă:** VIX e al bursei americane (frica globală), nu al BVB; TVBETETF urmărește BET, cu abaterea lui de
fond; la începutul istoricului (TVBETETF din noiembrie 2016) direcția cere 220 de ședințe și agitația 24 de luni, deci
eticheta întreagă începe abia din 2018–2019.

`py -m mymoneylab.regim`: eticheta de azi și ultimele 12 luni; `--scrie`: eticheta ultimei luni încheiate.
"""
from __future__ import annotations

import bisect
import json
import statistics
import sys
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path

from mymoneylab import serii_macro, tehnic

RADACINA = Path(__file__).resolve().parents[2]
JURNAL = RADACINA / "date" / "jurnal" / "regim.jsonl"
PIATA = "TVBETETF"
PRAG_VIX = 20.0
SEDINTE = 20
LUNI_MEDIANA, LUNI_MINIM = 60, 24
DIRECTIE = {tehnic.SUS: "urcă hotărât", tehnic.JOS: "coboară hotărât", tehnic.FARA: "se plimbă"}


@dataclass(frozen=True)
class Regim:
    zi: str
    risc: str | None
    directie: str | None
    agitatie: str | None
    vix: float | None
    vix_zi: str | None
    volatilitate: float | None
    mediana_volatilitatii: float | None
    pret: float | None = None               # direcția: prețul TVBETETF (cu dividendele) la zi,
    media: float | None = None              # media lui pe 200 de ședințe
    media_inainte: float | None = None      # și media de acum 20 de ședințe, ca să se vadă cifrele regulii pe pagină

    def eticheta(self) -> str:
        return " · ".join(x or "lipsește" for x in (self.risc, self.directie, self.agitatie))


def sfarsituri_de_luna(zile: list, cal=None) -> list[int]:
    """Indicii ultimei ședințe din fiecare lună. Luna ultimei ședințe intră numai dacă s-a încheiat: fără calendar, nu se
    știe; cu calendarul bursei (`cal`), da, dacă după ultima ședință luna nu mai are nicio zi de bursă (scrierea din
    ultima ședință a lunii, odată cu F1, F4, T4, F5, ca `conducerea_c1.luna_incheiata`)."""
    rez = [i for i in range(len(zile) - 1) if (zile[i].year, zile[i].month) != (zile[i + 1].year, zile[i + 1].month)]
    if cal is not None and zile and _ultima_a_lunii(zile[-1], cal):
        rez.append(len(zile) - 1)
    return rez


def _ultima_a_lunii(zi: date, cal) -> bool:
    d = zi + timedelta(days=1)
    while d.month == zi.month:
        if cal.lucratoare(d):
            return False
        d += timedelta(days=1)
    return True


def _vix(vix: dict, zi: date) -> tuple[float | None, str | None]:
    """(VIX, ziua lui): ultima închidere de la sau dinainte de zi, cel mult cu 7 zile înainte."""
    chei = list(vix)
    k = bisect.bisect_right(chei, zi.isoformat()) - 1
    if k < 0 or (zi - date.fromisoformat(chei[k])).days > 7:
        return None, None
    return float(vix[chei[k]]), chei[k]


def regim(i: int, zile: list, tr: list, vix: dict, luni: list[int]) -> Regim:
    """Eticheta la ședința i; `luni` = indicii sfârșiturilor de lună, pentru mediana volatilității."""
    v, vz = _vix(vix, zile[i])
    risc = None if v is None else "caută risc" if v < PRAG_VIX else "fuge de risc"
    directie = None if i + 1 < 200 + SEDINTE else DIRECTIE[tehnic.trend(tr[:i + 1])]
    m = tehnic.sma(tr[:i + 1], 200) if directie else None
    vol = tehnic.volatilitate(tr[:i + 1], SEDINTE) if i >= SEDINTE else None
    trecute = [j for j in luni if j < i and j >= SEDINTE][-LUNI_MEDIANA:]
    med = statistics.median(tehnic.volatilitate(tr[:j + 1], SEDINTE) for j in trecute) if len(trecute) >= LUNI_MINIM else None
    agitatie = None if vol is None or med is None else "agitată" if vol > med else "liniștită"
    return Regim(zile[i].isoformat(), risc, directie, agitatie, v, vz, vol, med,
                 tr[i] if directie else None, m[-1] if m else None, m[-1 - SEDINTE] if m else None)


def _date(dosar=None):
    s = tehnic.serie(PIATA) if dosar is None else tehnic.serie(PIATA, dosar)
    return s.zile, s.tr, serii_macro.incarca()["vix"]


def istoric(date_=None, cal=None) -> list[Regim]:
    """Eticheta la fiecare sfârșit de lună încheiată (`cal`: calendarul bursei, vezi `sfarsituri_de_luna`)."""
    zile, tr, vix = date_ or _date()
    luni = sfarsituri_de_luna(zile, cal)
    return [regim(i, zile, tr, vix, luni) for i in luni]


def azi(date_=None) -> Regim:
    zile, tr, vix = date_ or _date()
    return regim(len(zile) - 1, zile, tr, vix, sfarsituri_de_luna(zile))


def scrie(cale=JURNAL, date_=None, scris: str = "", cal=None) -> Regim | None:
    """Eticheta ultimei luni încheiate, dacă nu e scrisă deja; None altfel."""
    ultima = istoric(date_, cal)[-1]
    cale = Path(cale)
    vechi = {json.loads(x)["zi"] for x in cale.read_text(encoding="utf-8").splitlines() if x.strip()} \
        if cale.exists() else set()
    if ultima.zi in vechi:
        return None
    with open(cale, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"scris": scris or date.today().isoformat(), "eveniment": "M1", **asdict(ultima)},
                           ensure_ascii=False) + "\n")
    return ultima


def stare(cale=JURNAL) -> str:
    cale = Path(cale)
    n = sum(1 for x in cale.read_text(encoding="utf-8").splitlines() if x.strip()) if cale.exists() else 0
    return (f"{n} luni scrise" if n else "nicio lună scrisă încă (prima: la sfârșitul lunii)") + \
        "; condiție, nu se judecă singur"


def main(argv) -> int:
    d = _date()
    print(f"azi ({d[0][-1]:%d.%m.%Y}): {azi(d).eticheta()}")
    from mymoneylab import zile_bursa
    cal = zile_bursa.incarca()
    for r in istoric(d, cal)[-12:]:
        print(f"{r.zi}  {r.eticheta()}")
    if "--scrie" in argv:
        r = scrie(date_=d, cal=cal)
        print("scris: " + (f"{r.zi} {r.eticheta()}" if r else "nimic, luna e scrisă deja"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
