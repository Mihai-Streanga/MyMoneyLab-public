"""Cât contează fiecare rând al scorului fundamental care se poate reface pe trecut (pasul 4 al planului analizei
fundamentale, ideea 2, aprobată de autor pe 19.11.2026: „numai descriere”; precizările, scrise înaintea rulării, în
un document de lucru privat, „Pasul 4, ideea 2”).

**Ce măsoară.** Pe cazurile probei scorului final (`scor_final.cazuri_toate`: titlu, sfârșit de lună, cu cifrele
știute atunci), pe fiecare din cele 8 rânduri (`scor_final.RANDURI`), cât s-a potrivit cifra rândului cu câștigul net
de după, în 6 și în 12 luni (`jurnal_forecast.net`):
1. **corelația de rang** (Spearman) în fiecare lună, între cifra rândului, întoarsă așa încât „mai mare” = „mai bine
   după regulă”, și câștigul de după; media pe luni, câte luni pe plus; numai lunile cu cel puțin `MIN_TITLURI`
   titluri. Lângă ea, câștigul mediu al treimii de sus minus al celei de jos, în medie pe luni;
2. **câștigul mediu după punct pozitiv și după punct negativ**: rândul cum îl punctează scorul.

**Gardianul**: punctele refăcute din cifre (`puncte`) = punctele probei scorului final, pe toate cazurile; o diferență
oprește rularea.

Numai descriere: nu schimbă ponderi, praguri sau rânduri (probele închise). Aceeași istorie pe care s-a judecat scorul;
lunile se suprapun, deci nu sunt cazuri independente.

`py -m mymoneylab.fundamental_factori`: rularea, o singură dată, după commitul codului.
"""
from __future__ import annotations

import statistics
import sys
from dataclasses import dataclass

from mymoneylab import fundamental_scor as fs, jurnal_forecast as jp, scor_final as sf
from mymoneylab.trend_actiuni import _luni_inapoi

MIN_TITLURI = 10
SENS = {1: 1, 13: 1, 14: -1, 15: -1, 20: -1, 25: 1, 27: 1, 28: 1}   # „mai mare” = „mai bine după regulă”


def cifre_la(ctx: sf.Context, s: str, z) -> dict:
    """Nr. rândului → cifra rândului la Z, ca în `scor_final.fundamental_la`, înainte de regulă (None: lipsește; la
    20, averea netă negativă dă None aici, −1 la punct). Fără titlurile de stat: nu schimbă ordinea într-o lună."""
    from mymoneylab import fundamentale_mf
    cap, pr, c = sf._cap(ctx, s, z), sf._profit(ctx, s, z), sf._avere(ctx, s, z)
    if cap is None or pr is None or c is None:
        return {}
    profit, avere = float(pr[1]), float(c.capitaluri)
    x = {}
    pr0 = sf._profit(ctx, s, _luni_inapoi(z, 12))
    x[1] = (profit / float(pr0[1]) - 1) * 100 if pr0 is not None and pr0[1] > 0 else None
    x[13] = profit / float(cap) * 100
    pe, pb = sf.multipli(ctx, s, z)
    med = sf.mediana_proprie(ctx, s, z, 0)
    x[14] = float(pe) / med if pe is not None and med else None
    med = sf.mediana_proprie(ctx, s, z, 1)
    x[15] = float(pb) / med if pb is not None and med else None
    g = (fundamentale_mf.grad_indatorare(c) if avere > 0 and getattr(c, "datorii_scurt", None) is not None
         and getattr(c, "datorii_lung", None) is not None else None)
    x[20] = None if g is None else float(g)
    pret = sf._pret(ctx, s, z)
    an = _luni_inapoi(z, 12)
    d0 = sf._dividende(ctx, s, an, z)
    x[25] = float(d0 / pret) * 100 if pret else None
    m = sum(sf._dividende(ctx, s, _luni_inapoi(z, 12 * (k + 1)), _luni_inapoi(z, 12 * k)) for k in (1, 2, 3)) / 3
    x[27] = float(d0 / m - 1) * 100 if m > 0 else None
    x[28] = profit / avere * 100 if avere > 0 else None
    return x


def puncte(x: dict, y10: float | None, avere_negativa: bool, are_div: bool) -> dict:
    """Punctele din cifre, cu regulile `fundamental_scor` (pentru gardian)."""
    p = {1: None if x[1] is None else fs.crestere(x[1], 3),
         13: fs.mare_e_bine(x[13] / y10, plus=(0.85, 1, 1.25), minus=(0.65, 0.5, 0.35)) if y10 else None,
         14: None if x[14] is None else fs.mic_e_bine(x[14], plus=(0.6, 0.8), minus=(1.5 - 1e-9, 2 - 1e-9)),
         15: None if x[15] is None else fs.mic_e_bine(x[15], plus=(0.8,), minus=(1.5,)),
         20: -1 if avere_negativa else None if x[20] is None else fs.mic_e_bine(x[20], plus=(0.5 - 1e-9,), minus=(1.5,)),
         25: fs.mare_e_bine(x[25] / y10, plus=(1, 1.25), minus=(0.5, 0.25)) if x[25] is not None and y10 else None,
         27: fs.crestere(x[27], 1) if x[27] is not None else 1 if are_div else 0,
         28: fs.mare_e_bine(x[28] - y10, plus=(2, 5), minus=(0, -3 + 1e-9)) if x[28] is not None and y10 else None}
    return p


def _rang(v: list) -> list:
    ordine = sorted(range(len(v)), key=lambda i: v[i])
    r, i = [0.0] * len(v), 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[ordine[j + 1]] == v[ordine[i]]:
            j += 1
        for k in range(i, j + 1):
            r[ordine[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(x: list, y: list) -> float | None:
    """Corelația de rang; la egalitate, media locurilor. None sub 3 perechi sau fără variație."""
    if len(x) < 3:
        return None
    a, b = _rang(x), _rang(y)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    sab = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    saa, sbb = sum((p - ma) ** 2 for p in a), sum((q - mb) ** 2 for q in b)
    return None if saa == 0 or sbb == 0 else sab / (saa * sbb) ** 0.5


def treimi_dif(x: list, y: list) -> float:
    """Câștigul mediu al treimii cu cifra cea mai mare minus al celei cu cifra cea mai mică."""
    ordine = sorted(range(len(x)), key=lambda i: x[i])
    k = len(x) // 3
    return statistics.mean(y[i] for i in ordine[-k:]) - statistics.mean(y[i] for i in ordine[:k])


@dataclass(frozen=True)
class Masura:
    nr: int
    luni_ev: str            # "E6" sau "E12"
    luni: int               # lunile cu cel puțin MIN_TITLURI titluri
    ic: float | None        # media corelației de rang pe luni
    pe_plus: int            # lunile cu corelația pe plus
    treimi: float | None    # media (treimea de sus − cea de jos), în puncte procentuale
    dupa_plus: tuple        # (câștigul mediu, câte cazuri) după punct pozitiv
    dupa_minus: tuple


def masoara(randuri: dict, castig: dict, nr: int, ev: str) -> Masura:
    """`randuri`: (simbol, Z) → (cifre, puncte); `castig`: (ev, simbol, Z) → câștigul net."""
    pe_luna = {}
    plus, minus = [], []
    for (s, z), (x, p) in randuri.items():
        c = castig.get((ev, s, z))
        if c is None:
            continue
        if x.get(nr) is not None:
            pe_luna.setdefault(z, []).append((SENS[nr] * x[nr], c))
        if p.get(nr):
            (plus if p[nr] > 0 else minus).append(c)
    ics, tt = [], []
    for z, xy in sorted(pe_luna.items()):
        if len(xy) < MIN_TITLURI:
            continue
        a, b = [u for u, _ in xy], [v for _, v in xy]
        r = spearman(a, b)
        if r is not None:
            ics.append(r)
            tt.append(treimi_dif(a, b))
    medie = lambda v: (statistics.mean(v), len(v)) if v else (None, 0)
    return Masura(nr, ev, len(ics), statistics.mean(ics) if ics else None, sum(r > 0 for r in ics),
                  statistics.mean(tt) if tt else None, medie(plus), medie(minus))


def date_masurare() -> tuple[dict, dict, list]:
    """(randuri, castig, abaterile gardianului)."""
    d, sm, ctx, curs = sf.incarca()
    cazuri, _, _, _ = sf.cazuri_toate(d, sm, ctx, curs)
    randuri, castig, abateri = {}, {}, []
    for (s, z), caz in cazuri.items():
        x = cifre_la(ctx, s, z)
        c = sf._avere(ctx, s, z)
        are_div = sf._dividende(ctx, s, _luni_inapoi(z, 12), z) > 0
        p = puncte(x, sf.lunar_stiut(ctx.titluri_10, z), float(c.capitaluri) <= 0, are_div)
        if p != caz.fund:
            abateri.append((s, z, {n: (p[n], caz.fund[n]) for n in p if p[n] != caz.fund[n]}))
        randuri[(s, z)] = (x, p)
        for ev, luni in jp.EVENIMENTE.items():
            v = jp.net(d["serii"][s], d["profiluri"][s], z, luni, d["curs"](z), d["azi"])   # Decimal, ca la jurnal
            if v is not None:
                castig[(ev, s, z)] = v
    return randuri, castig, abateri


def _f(x, z=2, pct=False) -> str:
    if x is None:
        return "—"
    return fs._n(x * 100 if pct else x, z)


def tabel(mm: list) -> list[str]:
    nume = {nr: ce for nr, _, _, ce in sf.RANDURI}
    rez = ["| # | rândul | orizontul | luni | corelația de rang, media | luni pe plus | treimea de sus − cea de jos, "
           "puncte | după punct +: câștigul, cazuri | după punct −: câștigul, cazuri |", "|---|---|---|---|---|---|---|---|---|"]
    for m in mm:
        rez.append(f"| {m.nr} | {nume[m.nr]} | {m.luni_ev} | {m.luni} | {_f(m.ic)} | {m.pe_plus} | "
                   f"{_f(m.treimi, 1, True)} | {_f(m.dupa_plus[0], 1, True)}%, {m.dupa_plus[1]} | "
                   f"{_f(m.dupa_minus[0], 1, True)}%, {m.dupa_minus[1]} |")
    return rez


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    randuri, castig, abateri = date_masurare()
    if abateri:
        print(f"gardianul: {len(abateri)} cazuri cu alte puncte decât proba scorului final; primele:")
        for a in abateri[:10]:
            print(" ", a)
        return 1
    print(f"cazuri: {len(randuri)}; cu câștigul în 6 luni: {sum(e == 'E6' for e, _, _ in castig)}; "
          f"în 12 luni: {sum(e == 'E12' for e, _, _ in castig)}; gardianul: 0 abateri")
    mm = [masoara(randuri, castig, nr, ev) for nr, _, _, _ in sf.RANDURI for ev in jp.EVENIMENTE]
    for x in tabel(mm):
        print(x)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
