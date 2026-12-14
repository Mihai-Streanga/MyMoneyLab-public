"""Scorul final (macro + fundamental) pe trecut și proba lui (planul: un document de lucru privat,
aprobat de autor pe 17.11.2026).

**Ce înseamnă.** Scorul final de pe pagină adună scorul macro și pe cel fundamental. Pe anii trecuți se pot reface
numai rândurile care nu cer citirea unui document și au cifrele pe ani: 8 fundamentale (15 puncte din 49) și 9 macro
(14 din 22). Modulul le socotește la fiecare sfârșit de lună Z, numai cu ce se știa la Z, pe titlurile cumpărabile
ale jurnalului forecasturilor, și judecă dacă verdictul („favorabil”, „la mijloc”, „nefavorabil”) ghicește mai bine
decât reperul naiv cele două întâmplări ale jurnalului: E6 (titlul bate fondul în 6 luni) și E12 (peste 20% net în
12 luni).

**Probabilitatea** unui titlu la Z = cât de des s-a întâmplat la perechile (titlu, lună) cu același verdict, încheiate
până la Z; sub `MIN_PERECHI`, reperul. Nicio pondere nu se alege pe cifre: rândurile și ponderile sunt cele aprobate
(`fundamental_scor`, `macro_scor`).

Precizările de calcul (ce nu fixa planul) stau în propunere, „Precizări de calcul, scrise la cod, înaintea rulării”.

`py -m mymoneylab.scor_final`: rularea probei, o singură dată, după commitul codului.
"""
from __future__ import annotations

import random
import statistics
import sys
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal

from mymoneylab import fundamental_scor as fs, jurnal_forecast as jp, macro_scor as ms
from mymoneylab.trend_actiuni import _luni_inapoi

MIN_PERECHI = jp.MIN_TREIME                   # 30, ca la regula „ponderi egale”
LUNI_MEDIANA, MIN_MEDIANA = 120, 36           # rândurile 14 și 15
ZILE_PIB = 45                                 # PIB-ul unui trimestru se știe de la atâtea zile după sfârșitul lui
REESANTIONARI = 2000
FAV, MIJ, NEF = "favorabil", "la mijloc", "nefavorabil"

# (nr, secțiunea, ponderea, ce): rândurile fundamentale care se pot socoti pe trecut
RANDURI = (
    (1, "A", 3, "creșterea profitului pe 12 luni"),
    (13, "C", 3, "E/P față de titlurile de stat pe 10 ani"),
    (14, "C", 2, "P/E față de mediana proprie"),
    (15, "C", 1, "P/BV față de mediana proprie"),
    (20, "D", 1, "gradul de îndatorare"),
    (25, "E", 2, "randamentul dividendului față de titlurile de stat"),
    (27, "E", 1, "creșterea dividendului"),
    (28, "F", 2, "ROE față de titlurile de stat"),
)
# `macro_scor.Factor.ce` → seria din `serii_macro` (cursul vine de la BNR, de pe disc)
MACRO = {
    "dobânda BNR": "bnr",
    "inflația anuală": "inflatie",
    "PIB-ul, creșterea față de același trimestru al anului trecut": "pib",
    "S&P 500, câștigul peste inflația americană": "sp500",
    "dobânda BCE (facilitatea de depozit)": "bce",
    "dobânda Fed (limita de sus)": "fed",
    "leul față de euro (cursul BNR)": "curs",
    "petrolul Brent": "brent",
    "indicele fricii (VIX)": "vix",
}


def maxim_fundamental() -> int:
    return sum(p for _, _, p, _ in RANDURI)


def factori_macro(simbol: str | None = None) -> list:
    """Factorii macro de pe trecut; pe un titlu cu reguli proprii (`macro_titlu`), fără cei care nu-l ating."""
    ff = [f for f in ms.FACTORI if f.ce in MACRO]
    if simbol:
        from mymoneylab import macro_titlu as mt
        zero = {r.ce for r in mt.TITLURI.get(simbol, ()) if r.cum == mt.ZERO}
        ff = [f for f in ff if f.ce not in zero]
    return ff


def maxim_macro(simbol: str | None = None) -> int:
    return sum(f.pondere for f in factori_macro(simbol))


def prag(maxim_: int) -> int:
    return round(maxim_ / 5)


def verdict(scor_: int, maxim_: int) -> str:
    p = prag(maxim_)
    return FAV if scor_ >= p else NEF if scor_ <= -p else MIJ


# --- seriile la o zi ---------------------------------------------------------------------------------------------

def trimestrul_dinainte(z: date) -> date:
    """Ultimul sfârșit de trimestru strict înainte de Z."""
    return date(z.year, ((z.month - 1) // 3) * 3 + 1, 1) - timedelta(days=1)


def la_zi(serie: dict, zi: date, proaspat: int | None = None):
    """Ultima valoare a unei serii zilnice cu ziua ≤ `zi` (și nu mai veche de `proaspat` zile, dacă e dat)."""
    k = zi.isoformat()
    ks = [x for x in serie if x <= k]
    if not ks:
        return None
    if proaspat is not None and (zi - date.fromisoformat(ks[-1])).days > proaspat:
        return None
    return serie[ks[-1]]


def luna_dinainte(zi: date) -> str:
    a, l = (zi.year, zi.month - 1) if zi.month > 1 else (zi.year - 1, 12)
    return f"{a}-{l:02d}"


def ultima_luna(serie: dict, zi: date) -> str | None:
    """Cheia ultimei luni publicate știute la `zi`: cel mult luna dinaintea lunii zilei (cifra unei luni se publică în
    luna următoare); o lună lipsă din serie (BLS n-a publicat octombrie 2025) lasă cifra lunii de dinainte."""
    k = luna_dinainte(zi)
    ks = [x for x in serie if x <= k]
    return ks[-1] if ks else None


def lunar_stiut(serie: dict, zi: date):
    k = ultima_luna(serie, zi)
    return None if k is None else serie[k]


def pib_stiut(serie: dict, zi: date):
    """Creșterea ultimului trimestru publicat până la `zi` (cel mult `ZILE_PIB` zile după sfârșitul lui)."""
    rez = None
    for k, v in serie.items():
        a, t = k.split("-T")
        sf = date(int(a), 3 * int(t), 1) + timedelta(days=31)
        sf = sf.replace(day=1) - timedelta(days=1)
        if sf + timedelta(days=ZILE_PIB) <= zi:
            rez = v
    return rez


def inflatie_sua(cpi: dict, zi: date):
    """Inflația americană pe an, din indicele lunii dinaintea lunii zilei, față de aceeași lună de acum un an."""
    k = luna_dinainte(zi)
    for x in reversed([x for x in cpi if x <= k]):      # cea mai nouă lună cu perechea de acum un an publicată
        a, l = x.split("-")
        k0 = f"{int(a) - 1}-{l}"
        if k0 in cpi:
            return (cpi[x] / cpi[k0] - 1) * 100
    return None


def macro_la(sm: dict, curs, z: date, simbol: str | None = None) -> dict:
    """`Factor.ce` → (punctul sau None, cifra, reperul), cu regula de azi (`macro_scor.punct`) pe cifra știută la Z față
    de cea știută la sfârșitul trimestrului dinainte."""
    q = trimestrul_dinainte(z)
    rez = {}
    for f in factori_macro(simbol):
        k = MACRO[f.ce]
        minus = f.minus
        if k == "inflatie":         # ca „acum”: ultima lună știută față de luna sfârșitului de trimestru
            v = lunar_stiut(sm[k], z)
            kq = min(q.isoformat()[:7], luna_dinainte(z))
            ks = [x for x in sm[k] if x <= kq]
            r = sm[k][ks[-1]] if ks else None
        elif k == "pib":
            v, r = pib_stiut(sm[k], z), None
        elif k == "curs":
            v, r = curs(z), curs(q)
        elif k in ("sp500", "brent", "vix"):
            v, r = la_zi(sm[k], z, 10), la_zi(sm[k], q, 10)
            if k == "sp500":
                i = inflatie_sua(sm["cpi_sua"], z)
                minus = None if i is None else i / 4
        else:
            v, r = la_zi(sm[k], z), la_zi(sm[k], q)
        if v is None or (f.fel in (ms.SCHIMBARE, ms.PROCENT) and (r is None or minus is None)):
            rez[f.ce] = (None, v, r)
            continue
        g = replace(f, valori=(float(v),), reper=None if r is None else float(r), minus=minus or 0.0)
        rez[f.ce] = (ms.punct(g, 0)[0], v, r)
    return rez


# --- fundamentalul la o zi ---------------------------------------------------------------------------------------

@dataclass
class Context:
    brute: dict
    numere: dict
    cifre: dict
    zile_pub: dict
    fisiere: dict
    sem: dict
    zile_sem: dict
    plati: dict                  # simbol → [Plata]
    titluri_10: dict             # lună → randamentul pe 10 ani
    _mult: dict = None

    def __post_init__(self):
        self._mult = {}


def _profit(ctx: Context, s: str, z: date):
    from mymoneylab import profit_12_luni
    return profit_12_luni.la(ctx.cifre, ctx.zile_pub, ctx.fisiere, ctx.sem, ctx.zile_sem, s, z)


def _cap(ctx: Context, s: str, z: date):
    from mymoneylab import exercitiu_valoare_actiuni as ev
    return ev.capitalizare(ctx.brute[s], ctx.numere, s, z)


def _avere(ctx: Context, s: str, z: date):
    from mymoneylab import exercitiu_valoare_actiuni as ev
    c = ev.cifre_la(ctx.cifre, ctx.zile_pub, ctx.fisiere, s, z)
    return None if c is None else c[1]


def multipli(ctx: Context, s: str, z: date) -> tuple:
    """(P/E, P/BV) la Z, cu profitul pe 12 luni și averea netă știute atunci; None unde n-au sens."""
    if (s, z) not in ctx._mult:
        cap, pr, c = _cap(ctx, s, z), _profit(ctx, s, z), _avere(ctx, s, z)
        pe = None if cap is None or pr is None or pr[1] <= 0 else cap / pr[1]
        pb = None if cap is None or c is None or c.capitaluri <= 0 else cap / c.capitaluri
        ctx._mult[(s, z)] = (pe, pb)
    return ctx._mult[(s, z)]


def mediana_proprie(ctx: Context, s: str, z: date, i: int) -> float | None:
    """Mediana multiplului `i` (0: P/E, 1: P/BV) la sfârșiturile de lună strict înainte de Z, cel mult
    `LUNI_MEDIANA`; None sub `MIN_MEDIANA` valori."""
    luni = jp.sfarsituri_de_luna(_luni_inapoi(z, LUNI_MEDIANA), z - timedelta(days=1))
    xs = [float(m[i]) for m in (multipli(ctx, s, x) for x in luni) if m[i] is not None]
    return statistics.median(xs) if len(xs) >= MIN_MEDIANA else None


def _dividende(ctx: Context, s: str, de_la: date, pana_la: date) -> Decimal:
    """Dividendele brute pe acțiune cu ziua ex în (de_la, pana_la]."""
    return sum((p.dividend for p in ctx.plati.get(s, []) if de_la < p.data_ex <= pana_la), Decimal(0))


def _pret(ctx: Context, s: str, z: date):
    x = next((x for x in reversed(ctx.brute[s]) if x.data <= z and x.inchidere), None)
    return None if x is None or (z - x.data).days > jp.PROASPAT else x.inchidere


def fundamental_la(ctx: Context, s: str, z: date) -> dict | None:
    """Nr. rândului → punctul (None: cifra lipsește, 0 în sumă); None dacă titlul n-are profitul pe 12 luni, averea
    netă sau capitalizarea la Z (fără forecast)."""
    from mymoneylab import fundamentale_mf
    cap, pr, c = _cap(ctx, s, z), _profit(ctx, s, z), _avere(ctx, s, z)
    if cap is None or pr is None or c is None:
        return None
    y10 = lunar_stiut(ctx.titluri_10, z)
    profit, avere = float(pr[1]), float(c.capitaluri)
    p = {}
    pr0 = _profit(ctx, s, _luni_inapoi(z, 12))
    p[1] = (fs.crestere((profit / float(pr0[1]) - 1) * 100, 3)
            if pr0 is not None and pr0[1] > 0 else None)
    p[13] = (fs.mare_e_bine(profit / float(cap) * 100 / y10, plus=(0.85, 1, 1.25), minus=(0.65, 0.5, 0.35))
             if y10 else None)
    pe, pb = multipli(ctx, s, z)
    med = mediana_proprie(ctx, s, z, 0)
    p[14] = (fs.mic_e_bine(float(pe) / med, plus=(0.6, 0.8), minus=(1.5 - 1e-9, 2 - 1e-9))
             if pe is not None and med else None)
    med = mediana_proprie(ctx, s, z, 1)
    p[15] = fs.mic_e_bine(float(pb) / med, plus=(0.8,), minus=(1.5,)) if pb is not None and med else None
    if avere <= 0:
        p[20] = -1
    else:
        g = (fundamentale_mf.grad_indatorare(c) if getattr(c, "datorii_scurt", None) is not None
             and getattr(c, "datorii_lung", None) is not None else None)
        p[20] = None if g is None else fs.mic_e_bine(float(g), plus=(0.5 - 1e-9,), minus=(1.5,))
    pret = _pret(ctx, s, z)
    an = _luni_inapoi(z, 12)
    d0 = _dividende(ctx, s, an, z)
    p[25] = (fs.mare_e_bine(float(d0 / pret) * 100 / y10, plus=(1, 1.25), minus=(0.5, 0.25))
             if pret and y10 else None)
    inainte = [_dividende(ctx, s, _luni_inapoi(z, 12 * (k + 1)), _luni_inapoi(z, 12 * k)) for k in (1, 2, 3)]
    m = sum(inainte) / 3
    p[27] = (fs.crestere(float(d0 / m - 1) * 100, 1) if m > 0 else 1 if d0 > 0 else 0)
    p[28] = (fs.mare_e_bine(profit / avere * 100 - y10, plus=(2, 5), minus=(0, -3 + 1e-9))
             if avere > 0 and y10 else None)
    return p


# --- proba -------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Caz:
    simbol: str
    z: date
    fund: dict                   # nr → punct sau None
    macro: dict                  # ce → (punct sau None, cifra, reperul)

    @property
    def scor_f(self) -> int:
        return sum(x or 0 for x in self.fund.values())

    @property
    def scor_m(self) -> int:
        return sum(x[0] or 0 for x in self.macro.values())

    @property
    def max_m(self) -> int:
        return maxim_macro(self.simbol)

    def verdicte(self) -> dict:
        mf, mm = maxim_fundamental(), self.max_m
        return {"final": verdict(self.scor_f + self.scor_m, mf + mm), "fundamental": verdict(self.scor_f, mf),
                "macro": verdict(self.scor_m, mm)}

    def sectiuni(self) -> dict:
        rez = {}
        for nr, sec, _, _ in RANDURI:
            rez[sec] = rez.get(sec, 0) + (self.fund[nr] or 0)
        return {k: ("+" if v > 0 else "−" if v < 0 else "0") for k, v in rez.items()}


def frecventa(inchise: list, grupa: str, z: date) -> tuple:
    """(frecvența sau None, câte) pe perechile încheiate până la Z cu aceeași grupă; `inchise`: (sfârșit, grupă, r)."""
    rr = [r for sf, g, r in inchise if g == grupa and sf <= z]
    return (sum(rr) / len(rr) if len(rr) >= MIN_PERECHI else None), len(rr)


def forecast(cazuri: dict, rez: dict, cheie) -> dict:
    """(ev, simbol, Z) → (p regulii, p reper, rezultatul), pe perechile încheiate cu un caz; `cheie(caz)` = grupa."""
    out = {}
    for ev, luni in jp.EVENIMENTE.items():
        inchise = [(_luni_inapoi(z, -luni), cheie(cazuri[(s, z)]), r) for (e, s, z), r in rez.items()
                   if e == ev and (s, z) in cazuri]
        repere, frecvente = {}, {}
        for (e, s, z), r in rez.items():
            if e != ev or (s, z) not in cazuri:
                continue
            if z not in repere:
                repere[z] = jp.reper(rez, ev, z)[0]
            f = repere[z]
            if f is None:
                continue
            g = cheie(cazuri[(s, z)])
            if (g, z) not in frecvente:
                frecvente[(g, z)] = frecventa(inchise, g, z)[0]
            p = frecvente[(g, z)]
            out[(ev, s, z)] = (f if p is None else p, f, r)
    return out


def masoara(pp: list, grupe: list | None = None) -> dict:
    """Pe o listă de (p, p reper, r[, grupa]): Brier-ul, al reperului, câștigul, și pe grupe (câte s-au întâmplat)."""
    if not pp:
        return {"n": 0}
    b = jp.brier([(p, r) for p, _, r, *_ in pp])
    br = jp.brier([(f, r) for _, f, r, *_ in pp])
    rez = {"n": len(pp), "brier": b, "brier_reper": br, "castig": jp.castig_brier(b, br)}
    for g in grupe or ():
        rr = [x[2] for x in pp if x[3] == g]
        rez[g] = (sum(rr), len(rr))
    return rez


def criterii(m_tot: dict, m_jum: list, titluri: int) -> list[tuple[str, bool]]:
    """Cele trei criterii ale planului, pe o întâmplare."""
    toate = [m_tot] + m_jum

    def frec(m, g):
        a, n = m.get(g, (0, 0))
        return a / n if n else None

    ordine = all(frec(m, FAV) is not None and frec(m, NEF) is not None and frec(m, FAV) > frec(m, NEF) for m in toate)
    return [
        ("câștigul Brier peste zero, pe toată judecata și pe fiecare jumătate",
         all(m.get("n") and m["castig"] > 0 for m in toate)),
        ("„favorabil” peste „nefavorabil”, pe toată judecata și pe fiecare jumătate", ordine),
        ("cel puțin 300 de perechi pe cel puțin 8 titluri, cel puțin 30 „favorabile” și 30 „nefavorabile”",
         m_tot.get("n", 0) >= 300 and titluri >= 8 and m_tot.get(FAV, (0, 0))[1] >= 30
         and m_tot.get(NEF, (0, 0))[1] >= 30),
    ]


def interval(pp_luni: dict, n: int = REESANTIONARI, seed: int = 0) -> tuple:
    """Percentilele 5 și 95 ale câștigului Brier, reeșantionând lunile (cu înlocuire)."""
    rnd, luni, rez = random.Random(seed), sorted(pp_luni), []
    for _ in range(n):
        pp = [x for z in (rnd.choice(luni) for _ in luni) for x in pp_luni[z]]
        b, br = jp.brier([(p, r) for p, _, r in pp]), jp.brier([(f, r) for _, f, r in pp])
        rez.append(jp.castig_brier(b, br))
    rez.sort()
    return rez[int(0.05 * n)], rez[int(0.95 * n) - 1]


def incarca() -> tuple:
    from mymoneylab import curs_bnr, dividende_bvb, serii_macro
    d = jp.incarca_tot()
    sm = serii_macro.incarca()
    ctx = Context(d["brute"], *d["fund"], dividende_bvb.incarca(), sm["titluri_10_ani"])
    bnr = curs_bnr.incarca()
    curs = lambda z: float(bnr.curs("EUR", z, curs_bnr.IN_ZIUA).valoare)
    return d, sm, ctx, curs


def cazuri_toate(d: dict, sm: dict, ctx: Context, curs) -> tuple:
    """(cazurile (simbol, Z) → Caz, rezultatele jurnalului, lunile, fără cifre: [(simbol, Z)])."""
    azi = d["azi"]
    prima = min(zz[0].data for zz in d["brute"].values() if zz)
    luni_z = jp.sfarsituri_de_luna(_luni_inapoi(prima, -12 * jp.ANI_LICHIDITATE), azi)
    liste = {}
    rez = jp.perechi(d["serii"], d["brute"], d["profiluri"], d["comisioane"], d["curs"], azi, luni_z, liste)
    cazuri, fara = {}, []
    for z, cc in liste.items():
        for s in cc:
            f = fundamental_la(ctx, s, z)
            if f is None:
                fara.append((s, z))
                continue
            cazuri[(s, z)] = Caz(s, z, f, macro_la(sm, curs, z, s))
    return cazuri, rez, luni_z, fara


def _pp(x: float) -> str:
    return f"{x:+.3f}".replace("-", "−")


def raport(cazuri: dict, rez: dict, fara: list, azi_caz: Caz | None = None) -> list[str]:
    jud0, jud1 = jp.JUDECATA[0][1], jp.JUDECATA[-1][2]
    perioade = (("2022–2026", jud0, jud1),) + jp.JUDECATA
    out = [f"cazuri cu scor: {len(cazuri)}; fără profitul pe 12 luni, averea netă sau capitalizarea: {len(fara)} "
           f"({', '.join(sorted({s for s, _ in fara}))})"]
    lipsa = {nr: sum(1 for c in cazuri.values() if c.fund[nr] is None) for nr, *_ in RANDURI}
    out.append("rânduri fundamentale fără cifră (0 în sumă), din " + f"{len(cazuri)}: "
               + ", ".join(f"{nr}: {n}" for nr, n in lipsa.items()))
    lipsa_m = {}
    for c in cazuri.values():
        for ce, (pct, _, _) in c.macro.items():
            lipsa_m[ce] = lipsa_m.get(ce, 0) + (pct is None)
    out.append("rânduri macro fără cifră: " + ", ".join(f"{MACRO[k]}: {n}" for k, n in lipsa_m.items()))
    for nume, cheie, grupe in (("final", lambda c: c.verdicte()["final"], (FAV, MIJ, NEF)),
                               ("fundamental", lambda c: c.verdicte()["fundamental"], (FAV, MIJ, NEF)),
                               ("macro", lambda c: c.verdicte()["macro"], (FAV, MIJ, NEF))):
        pr = forecast(cazuri, rez, cheie)
        out.append(f"\n== scorul {nume} ==")
        for ev in jp.EVENIMENTE:
            mm = []
            for per, a, b in perioade:
                pp = [(p, f, r, cheie(cazuri[(s, z)])) for (e, s, z), (p, f, r) in pr.items()
                      if e == ev and a <= z <= b]
                m = masoara(pp, grupe)
                mm.append(m)
                tit = len({s for (e, s, z) in pr if e == ev and a <= z <= b})
                if not m["n"]:
                    out.append(f"{ev} {per}: nicio pereche")
                    continue
                gr = "; ".join(f"{g} {m[g][0]} din {m[g][1]}" for g in grupe)
                out.append(f"{ev} {per}: {m['n']} perechi, {tit} titluri; Brier {m['brier']:.4f}, reper "
                           f"{m['brier_reper']:.4f}, câștig {_pp(m['castig'])}; s-a întâmplat: {gr}")
                if per == "2022–2026":
                    titluri = tit
            if nume == "final":
                for txt, ok in criterii(mm[0], mm[1:], titluri):
                    out.append(f"  {'DA ' if ok else 'NU '} {txt}")
                pl = {}
                for (e, s, z), x in pr.items():
                    if e == ev and jud0 <= z <= jud1:
                        pl.setdefault(z, []).append(x)
                lo, hi = interval(pl)
                out.append(f"  intervalul câștigului Brier (luni reeșantionate, 5%–95%): {_pp(lo)} … {_pp(hi)}")
                for an in range(2022, 2027):
                    pp = [(p, f, r, cheie(cazuri[(s, z)])) for (e, s, z), (p, f, r) in pr.items()
                          if e == ev and z.year == an]
                    m = masoara(pp, grupe)
                    if m["n"]:
                        out.append(f"  {an}: {m['n']} perechi, câștig {_pp(m['castig'])}; favorabil "
                                   f"{m[FAV][0]} din {m[FAV][1]}, nefavorabil {m[NEF][0]} din {m[NEF][1]}")
                pp = [(p, f, r, cheie(cazuri[(s, z)])) for (e, s, z), (p, f, r) in pr.items()
                      if e == ev and s == "TGN" and jud0 <= z <= jud1]
                m = masoara(pp, grupe)
                if m["n"]:
                    out.append(f"  TGN: {m['n']} perechi, câștig {_pp(m['castig'])}; favorabil {m[FAV][0]} din "
                               f"{m[FAV][1]}, la mijloc {m[MIJ][0]} din {m[MIJ][1]}, nefavorabil {m[NEF][0]} din "
                               f"{m[NEF][1]}")
    out.append("\n== secțiunile fundamentalului, pe judecată (s-a întâmplat: plus / minus) ==")
    for ev in jp.EVENIMENTE:
        for sec in sorted({sec for _, sec, _, _ in RANDURI}):
            plus = minus = (0, 0)
            for (e, s, z), r in rez.items():
                if e != ev or not jud0 <= z <= jud1 or (s, z) not in cazuri:
                    continue
                g = cazuri[(s, z)].sectiuni()[sec]
                if g == "+":
                    plus = (plus[0] + r, plus[1] + 1)
                elif g == "−":
                    minus = (minus[0] + r, minus[1] + 1)
            out.append(f"{ev} {sec}: plus {plus[0]} din {plus[1]}, minus {minus[0]} din {minus[1]}")
    if azi_caz is not None:
        c = azi_caz
        out.append(f"\n== {c.simbol} la {c.z}, cu rândurile de pe trecut ==")
        out.append("fundamental: " + ", ".join(f"{nr}: {c.fund[nr]}" for nr, *_ in RANDURI)
                   + f" → {c.scor_f} din {maxim_fundamental()}")
        out.append("macro: " + ", ".join(f"{MACRO[k]}: {v[0]} ({v[1]} față de {v[2]})" for k, v in c.macro.items())
                   + f" → {c.scor_m} din {c.max_m}")
        out.append(f"final: {c.scor_f + c.scor_m} din {maxim_fundamental() + c.max_m}, „{c.verdicte()['final']}”")
    return out


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    d, sm, ctx, curs = incarca()
    cazuri, rez, luni_z, fara = cazuri_toate(d, sm, ctx, curs)
    f = fundamental_la(ctx, "TGN", d["azi"])
    azi_caz = None if f is None else Caz("TGN", d["azi"], f, macro_la(sm, curs, d["azi"], "TGN"))
    print(f"date până la {d['azi']}; sfârșituri de lună {luni_z[0]} – {luni_z[-1]}")
    for x in raport(cazuri, rez, fara, azi_caz):
        print(x)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
