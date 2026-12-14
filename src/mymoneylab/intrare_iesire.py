"""Prețul de intrare și de ieșire pe un titlu, din analiza tehnică (observația 4 a autorului, 17.11.2026; propunerea
validată de autor în aceeași zi: un document de lucru privat, deciziile închise (private)).

Regula, pe ultima ședință a seriei:
- **intrarea** = suportul cel mai apropiat sub preț (`tehnic.suport_rezistenta` pe închiderile ultimului an), urcat
  la pasul de preț al titlului;
- **pragul de ieșire** = fundul recent − 2 × ATR (`tehnic.prag_iesire`), coborât la pasul de preț; pentru o poziție
  ținută, cel mai mare prag de la prima cumpărare încoace: **nu coboară niciodată**;
- **ținta** = prima rezistență deasupra la care câștigul net (ordinul la un pas sub rezistență) e de cel puțin
  `RAPORT` ori pierderea netă până la prag, amândouă cu comisioanele, fixul și impozitul (`fisa_actiune.vanzarea`);
- **opririle**: trendul în coborâre (`tehnic.trend`); mai puțin de `INAINTE_DE_REZULTATE` ședințe până la rezultate;
  niciun suport sub preț; pragul nu e sub intrare; nicio rezistență cu raportul cerut;
- **cantitatea** = cea mai mare la care pierderea până la prag a întregii poziții (ce ai plus ce adaugi) nu trece de
  `LIMITA` din valoarea netă a contului; fără cont, `SUMA_PROBA` lei;
- **dacă deții**: ieșirea în câștig la un pas sub rezistența cea mai apropiată de PREȚ VÂNZARE (ținta de pe prima
  pagină), cu P/L-ul net la fiecare nivel, din costul tău.

`proba`: regula pe istoric, ca exercițiu (`docs/Intrare-iesire-proba.md`). Totul e **exercițiu, netestat** până
trece proba; nicio recomandare.

    py -m mymoneylab.intrare_iesire TGN            # nivelurile și planul de intrare pe 15.000 de lei
    py -m mymoneylab.intrare_iesire --proba [SIMBOL ...]   # proba pe istoric (implicit: TGN și titlurile studiului zilei)
"""
from __future__ import annotations

import bisect
import math
import statistics
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

from mymoneylab import costuri, curs_bnr, fisa_actiune, impozit_actiuni, tehnic

LIMITA = Decimal("0.01")          # din valoarea netă a contului: pierderea maximă până la prag (autorul, 17.11.2026)
RAPORT = 2                        # câștigul net / pierderea netă, cel puțin
INAINTE_DE_REZULTATE = 5          # ședințe: mai puține până la rezultate și nu se intră
SUMA_PROBA = Decimal(15000)       # lei, fără valoarea contului (și în proba pe istoric, ca studiul zilei)
VALABIL = 5                       # ședințe cât stă ordinul de cumpărare, în proba pe istoric
TINERE_MAX = 250                  # ședințe; după, ieșirea la închidere, în proba pe istoric
PASI = (0.0001, 0.0005, 0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0)


# --- nivelurile ---

def pasul(c: list) -> float:
    """Pasul de preț al titlului: cel mai mare din `PASI` la care sunt multipli toate închiderile ultimului an (TGN:
    0,10 lei, pe toate cele 250 de ședințe până la 16.11.2026)."""
    ultim = c[-tehnic.SEDINTE_AN:]
    for p in reversed(PASI):
        if all(abs(x / p - round(x / p)) < 1e-6 for x in ultim):
            return p
    return PASI[0]


def _z(p: float) -> int:
    return max(0, -int(math.floor(math.log10(p) + 1e-9)))


def sus(x: float, p: float) -> float:
    """x urcat la pasul p (ordinul de cumpărare la suport, ca să se execute)."""
    return round(math.ceil(x / p - 1e-9) * p, _z(p))


def jos(x: float, p: float) -> float:
    """x coborât la pasul p (pragul)."""
    return round(math.floor(x / p + 1e-9) * p, _z(p))


def sub(x: float, p: float) -> float:
    """Un pas sub x: cel mai mare preț de pe grilă strict sub x (ordinul de vânzare sub rezistență)."""
    t = jos(x, p)
    return round(t - p, _z(p)) if abs(t - x) < p * 1e-6 else t


def prag_serie(h: list, l: list, c: list, ori: float = 2, k: int = 5) -> list:
    """`tehnic.prag_iesire` pe fiecare zi, cu ce se știa la închiderea ei: un fund local se vede abia după k ședințe;
    None până la primul fund și primul ATR. Ultima valoare = `tehnic.prag_iesire`."""
    a = tehnic.atr(h, l, c)
    funduri = [i for i, f in tehnic.extreme_locale(c, k) if f == "fund"]
    rez, fi, ultim = [None] * len(c), 0, None
    for j in range(len(c)):
        while fi < len(funduri) and funduri[fi] + k <= j:
            ultim, fi = funduri[fi], fi + 1
        if ultim is not None and a[j] is not None:
            rez[j] = c[ultim] - ori * a[j]
    return rez


@dataclass(frozen=True)
class Niveluri:
    zi: date
    pret: float
    pas: float | None           # None: fără rotunjire (proba, pe prețuri ajustate)
    suport: float | None        # cel mai apropiat sub preț, nerotunjit
    rezistente: tuple           # deasupra prețului, crescător, nerotunjite
    prag: float | None          # nerotunjit
    trend: str


def niveluri(s: tehnic.Serie, j: int | None = None, prag_s: list | None = None, trend_s: list | None = None,
             pas: float | None = -1.0) -> Niveluri:
    """Nivelurile din ședința j (implicit ultima): suportul și rezistențele din închiderile ultimului an, pragul,
    trendul. `pas` −1: din închideri (`pasul`)."""
    z, c = s.zile, s.c
    j = len(c) - 1 if j is None else j
    lo = bisect.bisect_right(z, z[j] - timedelta(days=365))
    sr = tehnic.suport_rezistenta(c[lo:j + 1])
    if prag_s is None:
        prag_s = prag_serie(s.h[:j + 1], s.l[:j + 1], c[:j + 1])
    if trend_s is None:
        _, _, adx_ = tehnic.dmi(s.h[:j + 1], s.l[:j + 1], c[:j + 1])
        trend_s = tehnic.trend_serie(s.tr[:j + 1], adx_)
    return Niveluri(z[j], c[j], pasul(c[:j + 1]) if pas == -1.0 else pas,
                    max((v for v, _, _ in sr if v < c[j]), default=None),
                    tuple(sorted(v for v, _, _ in sr if v > c[j])), prag_s[j], trend_s[j])


def _r(x: float | None, p: float | None, f) -> float | None:
    return None if x is None else (x if p is None else f(x, p))


# --- costurile, aceleași ca pe prima pagină ---

def _platit(profil, n: int, pret: float, cv: Decimal) -> Decimal:
    return costuri.cumparare(profil, n, Decimal(str(pret)), curs=cv).total


def _net(profil, n: int, platit: Decimal, prima_zi: date, cv: Decimal, pret: float, zi: date,
         zi_cotei: date | None = None) -> Decimal:
    """P/L net dacă vinzi n la `pret` în ziua `zi`, după comisioane, fix și impozit (`fisa_actiune.vanzarea`; cotele
    anului `zi_cotei`, implicit `zi`)."""
    return fisa_actiune.vanzarea(profil, n, platit, prima_zi, SimpleNamespace(valoare=cv), Decimal(str(pret)),
                                 zi_cotei or zi, zi)[4]


# --- cazul A: intrarea (și mărirea poziției) ---

@dataclass(frozen=True)
class Treapta:
    rezistenta: float
    ordin: float                # un pas sub rezistență
    castig: Decimal             # net, pe cantitatea de referință
    raport: float | None        # castig / pierderea până la prag


@dataclass(frozen=True)
class Intrare:
    intrare: float | None       # pe grilă
    prag: float | None          # pe grilă
    cantitate: int              # cât se poate cumpăra în limită (0: nimic)
    referinta: int              # cantitatea pe care s-au socotit treptele
    pierdere: Decimal | None    # net, până la prag, pe cantitatea de referință (cele noi)
    trepte: tuple
    tinta: Treapta | None
    opriri: tuple               # motivele pentru care regula spune „nu se intră”
    limita: Decimal | None      # lei
    pierdere_toata: Decimal | None   # cu poziția ta, la prag, cu cantitatea maximă adăugată
    break_even_nou: Decimal | None


def sedinte_pana(zi: date, rezultate: date | None, lucratoare) -> int | None:
    """Ședințele dintre ultima ședință și ziua rezultatelor (amândouă afară); `lucratoare(zi) -> bool`."""
    if rezultate is None or rezultate <= zi:
        return None
    return sum(1 for k in range(1, (rezultate - zi).days) if lucratoare(zi + timedelta(days=k)))


def _pierdere_toata(profil, poz, n: int, intrare: float, prag: float, cv: Decimal, azi: date,
                    cotei: date | None = None) -> Decimal:
    """Pierderea netă la prag a întregii poziții (ce ai + n noi, vândute într-un ordin), ≥ 0."""
    platit = (poz.platit if poz else Decimal(0)) + (_platit(profil, n, intrare, cv) if n else Decimal(0))
    q = (poz.cantitate if poz else 0) + n
    if not q:
        return Decimal(0)
    return max(Decimal(0), -_net(profil, q, platit, poz.executii[0].zi if poz else azi, cv, prag, azi, cotei))


def intrare(niv: Niveluri, profil, cv: Decimal, azi: date, valoare_cont: Decimal | None = None, poz=None,
            pana_la_rezultate: int | None = None, cotei: date | None = None) -> Intrare:
    """Cazul A (nu deții) sau mărirea poziției (`poz`, `fisa_actiune.Pozitie`): intrarea, pragul, treptele și ținta,
    cantitatea în limită și opririle."""
    p = niv.pas
    opriri = []
    if niv.trend == tehnic.JOS:
        opriri.append("trendul e în coborâre")
    if pana_la_rezultate is not None and pana_la_rezultate < INAINTE_DE_REZULTATE:
        cate = "o ședință" if pana_la_rezultate == 1 else f"{pana_la_rezultate} ședințe"
        opriri.append(f"rezultatele vin peste {cate} (sub {INAINTE_DE_REZULTATE}): la rezultate "
                      "prețul poate deschide direct sub prag")
    pi, pp = _r(niv.suport, p, sus), _r(niv.prag, p, jos)
    if pi is None:
        opriri.append("niciun suport sub preț")
    elif pp is None or pp >= pi:
        opriri.append("pragul de ieșire nu e sub intrare")
    if pi is None or pp is None or pp >= pi:
        return Intrare(pi, pp, 0, 0, None, (), None, tuple(opriri), None, None, None)
    limita = None if valoare_cont is None else (valoare_cont * LIMITA).quantize(Decimal("0.01"))
    n = 0
    if limita is not None:
        if _pierdere_toata(profil, poz, 0, pi, pp, cv, azi, cotei) > limita:
            opriri.append("poziția de azi pierde deja la prag mai mult decât limita")
        else:
            a, b = 0, int(limita / Decimal(str(pi - pp))) + 2
            while _pierdere_toata(profil, poz, b, pi, pp, cv, azi, cotei) <= limita:
                b *= 2
            while a < b - 1:                      # cel mai mare n cu pierderea întregii poziții ≤ limita
                m = (a + b) // 2
                a, b = (m, b) if _pierdere_toata(profil, poz, m, pi, pp, cv, azi, cotei) <= limita else (a, m)
            n = a
    else:
        n = int(SUMA_PROBA / Decimal(str(pi)))
    ref = n or int(SUMA_PROBA / Decimal(str(pi)))
    platit = _platit(profil, ref, pi, cv)
    pierd = -_net(profil, ref, platit, azi, cv, pp, azi, cotei)
    trepte = []
    for r in niv.rezistente:
        o = _r(r, p, sub) if p else r
        if o is None or o <= pi:
            continue
        cs = _net(profil, ref, platit, azi, cv, o, azi, cotei)
        trepte.append(Treapta(r, o, cs, float(cs / pierd) if pierd > 0 else None))
    tinta = next((t for t in trepte if t.raport is not None and t.raport >= RAPORT), None)
    if tinta is None:
        opriri.append(f"nicio rezistență cu câștigul de cel puțin {RAPORT} ori pierderea")
    if limita is not None and n == 0 and not any("limita" in x for x in opriri):
        opriri.append("limita nu ajunge nici pentru o acțiune")
    toata = be = None
    if poz is not None and n:
        toata = _pierdere_toata(profil, poz, n, pi, pp, cv, azi, cotei)
        q, pl = poz.cantitate + n, poz.platit + _platit(profil, n, pi, cv)
        be = ((pl + profil.fix_eur * cv) / (q * (1 - profil.rata(False)))).quantize(costuri.PAS_PRET,
                                                                                  rounding="ROUND_CEILING")
    return Intrare(pi, pp, n, ref, pierd, tuple(trepte), tinta, tuple(opriri), limita, toata, be)


# --- cazul B: deții ---

@dataclass(frozen=True)
class Iesire:
    prag: float | None          # cel mai mare de la prima cumpărare, pe grilă
    prag_azi: float | None      # cel de azi, pe grilă
    atins: bool                 # închiderea de azi e la sau sub prag
    pl_prag: Decimal | None
    rezistenta: float | None    # cea mai apropiată de PREȚ VÂNZARE
    ordin: float | None
    pl_ordin: Decimal | None
    pret_vanzare: Decimal | None
    pl_vanzare: Decimal | None


def iesire(s: tehnic.Serie, niv: Niveluri, poz, profil, azi: date, pret_vanzare: Decimal | None,
           prag_s: list | None = None) -> Iesire:
    """Cazul B, pe poziția ta (`fisa_actiune.Pozitie`): pragul care nu coboară, ordinul sub rezistență, P/L-urile."""
    p = niv.pas
    prag_s = prag_s or prag_serie(s.h, s.l, s.c)
    i0 = bisect.bisect_left(s.zile, poz.executii[0].zi)
    urmarit = max((x for x in prag_s[i0:] if x is not None), default=None)
    pl = lambda x: _net(profil, poz.cantitate, poz.platit, poz.executii[0].zi, poz.curs_vanzare.valoare, x, azi)
    pg = _r(urmarit, p, jos)
    rez = min(niv.rezistente, key=lambda r: abs(r - float(pret_vanzare)), default=None) if pret_vanzare else None
    o = _r(rez, p, sub) if p else rez
    return Iesire(pg, _r(niv.prag, p, jos), pg is not None and niv.pret <= pg, pl(pg) if pg else None, rez, o,
                  pl(o) if o else None, pret_vanzare, pl(float(pret_vanzare)) if pret_vanzare else None)


# --- proba pe istoric ---

@dataclass(frozen=True)
class Tranzactie:
    simbol: str
    semnal: date                # ziua la a cărei închidere s-a pus ordinul
    intrare_zi: date
    intrare: float
    iesire_zi: date
    iesire: float
    motiv: str                  # „țintă”, „prag”, „timp”, „deschisă” (la sfârșitul istoricului)
    sedinte: int
    net: float                  # P/L net / suma plătită
    cb: float                   # costul cumpărării, ca parte din valoare
    cs: float                   # costul vânzării, ca parte din valoare


def ajustata(s: tehnic.Serie) -> tehnic.Serie:
    """Seria cu dividendele adunate în preț (o, h, l, c × tr / c): ziua ex nu mai atinge pragul din senin."""
    f = [t / x for t, x in zip(s.tr, s.c)]
    return tehnic.Serie(s.simbol, s.zile, [a * k for a, k in zip(s.o, f)], [a * k for a, k in zip(s.h, f)],
                        [a * k for a, k in zip(s.l, f)], [a * k for a, k in zip(s.c, f)], s.tr, s.valoare)


def proba(s: tehnic.Serie, rezultate: list, profil, cv: Decimal, azi: date) -> list[Tranzactie]:
    """Regula A, mecanic, pe fiecare ședință: ordin de cumpărare la suport, valabil `VALABIL` ședințe (executat când
    minimul zilei îl atinge, la deschidere dacă deschide sub el); apoi ieșirea la prag (care urcă, nu coboară; la
    deschidere dacă deschide sub el; în ziua cumpărării, prudent, pragul înaintea țintei) sau la țintă (din ziua
    următoare), cel mult `TINERE_MAX` ședințe. Câte o poziție deodată; costurile pe `SUMA_PROBA` lei, cu cotele de
    impozit ale anului `azi`; rezultatele = zilele rapoartelor anuale și semestriale publicate (trimestrele lipsesc)."""
    a = ajustata(s)
    z, n = a.zile, len(a.c)
    ps = prag_serie(a.h, a.l, a.c)
    _, _, adx_ = tehnic.dmi(a.h, a.l, a.c)
    ts = tehnic.trend_serie(s.tr, adx_)
    rz = sorted(rezultate)
    rez, j = [], tehnic.DE_LA
    while j < n - 1:
        k = bisect.bisect_right(rz, z[j])
        pana = (bisect.bisect_left(z, rz[k]) - j - 1) if k < len(rz) and rz[k] <= z[-1] else None
        niv = niveluri(a, j, ps, ts, pas=None)
        pl = intrare(niv, profil, cv, z[j], None, None, pana, azi)
        if pl.opriri:
            j += 1
            continue
        t0 = next((t for t in range(j + 1, min(n, j + 1 + VALABIL)) if a.l[t] <= pl.intrare), None)
        if t0 is None:
            j += 1
            continue
        px, stop, tinta = min(a.o[t0], pl.intrare), pl.prag, pl.tinta.ordin
        q = int(SUMA_PROBA / Decimal(str(px)))
        platit = _platit(profil, q, px, cv)
        iesit = None
        for t in range(t0, min(n, t0 + TINERE_MAX)):
            if t > t0 and ps[t - 1] is not None:
                stop = max(stop, ps[t - 1])           # pragul de la închiderea de ieri, care nu coboară
            if a.l[t] <= stop:
                iesit = (t, min(a.o[t], stop) if t > t0 else stop, "prag")
                break
            if t > t0 and a.h[t] >= tinta:
                iesit = (t, max(a.o[t], tinta), "țintă")
                break
        if iesit is None:
            t = min(n, t0 + TINERE_MAX) - 1
            iesit = (t, a.c[t], "timp" if t0 + TINERE_MAX <= n else "deschisă")
        t, out, motiv = iesit
        net = _net(profil, q, platit, z[t0], cv, out, z[t] if motiv != "deschisă" else azi, azi)
        vanz = costuri.vanzare(profil, q, Decimal(str(out)), curs=cv)
        rez.append(Tranzactie(s.simbol, z[j], z[t0], px, z[t], out, motiv, t - t0, float(net / platit),
                              float(platit / (q * Decimal(str(px))) - 1),
                              float(1 - vanz.total / (q * Decimal(str(out))))))
        j = t + 1
    return rez


def reper(s: tehnic.Serie, tr_: list[Tranzactie], cota: float) -> float | None:
    """Media câștigului net al unei cumpărări la închiderea unei zile oarecare, ținută cât fiecare tranzacție, cu
    aceleași costuri ca ea (impozitul cu `cota` pe câștig); media pe tranzacții."""
    c = ajustata(s).c
    vals, cache = [], {}
    for x in tr_:
        h = max(1, x.sedinte)
        if h not in cache:
            g = [c[i + h] / c[i] for i in range(tehnic.DE_LA, len(c) - h)]
            cache[h] = g
        g = cache[h]
        if not g:
            continue
        net = [((1 - x.cs) * r - (1 + x.cb)) / (1 + x.cb) for r in g]
        vals.append(statistics.mean(v * (1 - cota) if v > 0 else v for v in net))
    return statistics.mean(vals) if vals else None


def rezultate_lui(simbol: str) -> list:
    """Zilele publicării rapoartelor anuale și semestriale (cele de pe grafic, „R”), cum le-au folosit proba regulii
    și proba scorului tehnic (închise; neschimbate). Pentru analiza de azi: `tehnic.rapoarte_publicate`, cu ziua mai
    exactă din `rezultate_la_zi`."""
    from mymoneylab import profit_12_luni, publicare
    _, sem = profit_12_luni.incarca()
    return sorted(set(sem.get(simbol, {}).values()) | set(publicare.incarca().get(simbol, {}).values()))


def _p(x: float) -> str:
    return tehnic._p(x)


def main(argv) -> int:
    azi = date.today()
    cursuri = curs_bnr.incarca()
    cv = cursuri.curs("EUR", min(azi, max(cursuri.zile)), curs_bnr.IN_ZIUA).valoare
    profiluri = costuri.incarca_profiluri()
    if argv and argv[0] == "--proba":
        from mymoneylab import studiul_zilei
        simboluri = argv[1:] or list(dict.fromkeys(("TGN",) + studiul_zilei.TITLURI))
        _, mare = impozit_actiuni.cote(azi)
        toate, rp = [], []
        print("titlul | tranzacții | țintă / prag / timp / deschisă | net mediu | net median | câștigătoare | reperul")
        for sim in simboluri:
            s = tehnic.serie(sim)
            tr_ = proba(s, rezultate_lui(sim), profiluri[fisa_actiune.profil_cost(sim)], cv, azi)
            r = reper(s, tr_, float(mare))
            toate += tr_
            if r is not None:
                rp.append((r, len(tr_)))
            if tr_:
                m = {k: sum(x.motiv == k for x in tr_) for k in ("țintă", "prag", "timp", "deschisă")}
                print(f"{sim} | {len(tr_)} | {m['țintă']} / {m['prag']} / {m['timp']} / {m['deschisă']} | "
                      f"{_p(statistics.mean(x.net for x in tr_))} | {_p(statistics.median(x.net for x in tr_))} | "
                      f"{sum(x.net > 0 for x in tr_)} din {len(tr_)} | {_p(r) if r is not None else '—'}")
            else:
                print(f"{sim} | 0 | — | — | — | — | —")
        if toate:
            print(f"toate | {len(toate)} | " + " / ".join(str(sum(x.motiv == k for x in toate)) for k in
                                                       ("țintă", "prag", "timp", "deschisă"))
                  + f" | {_p(statistics.mean(x.net for x in toate))} | {_p(statistics.median(x.net for x in toate))} | "
                  f"{sum(x.net > 0 for x in toate)} din {len(toate)} | "
                  f"{_p(sum(r * k for r, k in rp) / sum(k for _, k in rp))} | ședințe, mediana "
                  f"{statistics.median(x.sedinte for x in toate)}")
        return 0
    if not argv:
        print(__doc__)
        return 2
    sim = argv[0].upper()
    s = tehnic.serie(sim)
    niv = niveluri(s)
    pl = intrare(niv, profiluri[fisa_actiune.profil_cost(sim)], cv, azi)
    print(f"{sim}, ședința din {niv.zi}: {niv.pret}; pasul {niv.pas}; trendul {niv.trend}")
    print(f"suportul {niv.suport}, rezistențele {niv.rezistente}, pragul {niv.prag}")
    print(f"intrarea {pl.intrare}, pragul {pl.prag}, pe {pl.referinta} acțiuni: pierderea la prag {pl.pierdere}")
    for t in pl.trepte:
        print(f"  rezistența {t.rezistenta:.2f}, ordinul {t.ordin}: câștig net {t.castig}, raport "
              f"{t.raport:.2f}" if t.raport is not None else "")
    print("ținta:", pl.tinta.ordin if pl.tinta else "—", "| opriri:", "; ".join(pl.opriri) or "niciuna")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
