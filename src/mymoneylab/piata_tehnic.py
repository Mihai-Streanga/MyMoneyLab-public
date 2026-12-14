"""Piața întreagă, tehnic, acum (pasul 4 al planului analizei tehnice, ideea 1, aprobată de autor pe 19.11.2026:
„singura cifră tehnică fără firme”, ca bursa întreagă la fundamentală).

**Ce înseamnă.** Încotro merge bursa de la București ca întreg, din prețuri, fiecare cifră cu ziua ei: trendul (regula
din Manual, fără ADX, ca `tehnic.bet_stare` și M1), pe zile și pe săptămâni; impulsul (cât a urcat pe 12 luni fără
ultima, pe 12 și pe 3 luni); căderea de la vârf (cât e sub cel mai sus punct din istoricul avut și din ultimul an);
lățimea (câte titluri sunt peste propria medie pe 200 de ședințe) și câte au urcat / coborât în ultima ședință.

**Două serii, fiecare cu numele ei.** **BET** (indicele, fără dividende: scade mecanic la fiecare ex-dividend al
firmelor mari), din buletinele lunare bvb.ro, deci cu până la o lună și jumătate în urmă (`tehnic.bet_la_zi`); și
**TVBETETF** (ETF-ul pe BET, cu dividendele adunate), zilnic, ca la M1. Lățimea și câte urcă / coboară, din toate
titlurile din `date/piata/bvb/actiuni/` (`tehnic.latimea`, `tehnic.avansuri`), la ultima ședință.

Numai descriere: niciun prag căutat pe istoric. Proba scorului tehnic a găsit trendul BET și lățimea fără putere de a
deosebi zilele bune de cele proaste pe 2017–2026, trendul BET chiar invers (un document de lucru privat).

`py -m mymoneylab.piata_tehnic`: tipărește cifrele de azi.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import date, timedelta

from mymoneylab import istoric_actiuni, tehnic

ETF_BET = "TVBETETF"


@dataclass(frozen=True)
class Seria:
    nume: str
    zi: date
    valoare: float
    trend: str                      # regula din Manual, fără ADX
    ma200: float
    ma200_inainte: float            # acum 20 de ședințe
    saptamani: tuple | None         # `tehnic.trend_saptamanal`
    impuls_12_1: float | None
    r12: float | None
    r3: float | None
    varf: float                     # cel mai sus, în tot istoricul avut
    zi_varf: date
    varf_an: float                  # cel mai sus, în ultimele 52 de săptămâni
    zi_varf_an: date


def seria(nume: str, zile: list, x: list) -> Seria:
    """Cifrele unei serii zilnice (BET sau prețul cu dividende al ETF-ului), la ultima ei zi."""
    m = tehnic.sma(x, 200)
    k = max(range(len(x)), key=lambda i: (x[i], i))
    an = [i for i, d in enumerate(zile) if d > zile[-1] - timedelta(days=365)]
    ka = max(an, key=lambda i: (x[i], i))
    z = zile[-1]
    return Seria(nume, z, x[-1], tehnic.trend(x), m[-1], m[-21], tehnic.trend_saptamanal(zile, x),
                 tehnic.impuls_12_1(zile, x), tehnic.randament(zile, x, tehnic._luni_inapoi(z, 12), z),
                 tehnic.randament(zile, x, tehnic._luni_inapoi(z, 3), z), x[k], zile[k], x[ka], zile[ka])


@dataclass(frozen=True)
class Piata:
    serii: tuple                    # Seria: BET, apoi ETF-ul
    latimea: tuple                  # (peste MA200, câte s-au numărat)
    avansuri: tuple | None          # (ziua, au urcat, au coborât, la fel)


def acum(bet: dict | None = None, etf: tehnic.Serie | None = None, dosar=istoric_actiuni.DOSAR) -> Piata:
    bet = tehnic.bet_la_zi() if bet is None else bet
    etf = tehnic.serie(ETF_BET, dosar) if etf is None else etf
    serii = []
    if bet:
        z = sorted(bet)
        serii.append(seria("BET", z, [bet[d] for d in z]))
    if etf and etf.zile:
        serii.append(seria(f"{ETF_BET}, cu dividende", etf.zile, etf.tr))
    av = tehnic.avansuri(dosar)
    return Piata(tuple(serii), tehnic.latimea(dosar, av[0] if av else None), av)


def linii(p: Piata) -> list[str]:
    """Cifrele, în propoziții, fiecare cu ziua ei."""
    from mymoneylab.analiza_tehnica import de
    _n, _p, _d = tehnic._n, tehnic._p, tehnic._d
    rez = []
    for s in p.serii:
        st = lambda t: t if t == tehnic.FARA else f"în {t}"
        z = 0 if s.ma200 >= 1000 else 2
        rez.append(f"{s.nume}, la {_d(s.zi)} ({_n(s.valoare)}): {st(s.trend)} pe zile, "
                   f"{_p(s.valoare / s.ma200 - 1)} față de media pe 200 de ședințe ({_n(s.ma200, z)}; acum 20 de "
                   f"ședințe, {_n(s.ma200_inainte, z)})"
                   + (f"; pe săptămâni, {st(s.saptamani[0])} ({_p(s.saptamani[2] / s.saptamani[3] - 1)} față de media "
                      f"pe 40 de săptămâni)" if s.saptamani else ""))
        rez.append(f"  impulsul: 12−1 {_p(s.impuls_12_1) if s.impuls_12_1 is not None else '—'}; 12 luni "
                   f"{_p(s.r12) if s.r12 is not None else '—'}; 3 luni {_p(s.r3) if s.r3 is not None else '—'}")
        rez.append(f"  căderea de la vârf: {_p(s.valoare / s.varf - 1)} sub vârful din istoric ({_n(s.varf)}, "
                   f"{_d(s.zi_varf)}); {_p(s.valoare / s.varf_an - 1)} sub vârful ultimului an ({_d(s.zi_varf_an)})")
    peste, tot = p.latimea
    if p.avansuri:
        zi, sus, jos, la_fel = p.avansuri
        rez.append(f"lățimea, la {_d(zi)}: {peste} din {tot} {de(tot)}titluri peste propria medie pe 200 de ședințe "
                   f"({round(peste * 100 / tot) if tot else 0} din 100); în ședința aceea, {sus} au urcat, {jos} au "
                   f"coborât, {la_fel} la fel")
    return rez


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for x in linii(acum()):
        print(x)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
