"""Scorul tehnic: proba pe trecut, după planul comis înaintea codului (un document de lucru privat,
`6059917`; „da”-ul autorului, 17.11.2026). Cele 20 de rânduri candidate, socotite în fiecare zi numai cu ce se știa la
închiderea ei; alegerea rândurilor și a ponderilor pe 2017–2021; judecata scorului înghețat pe 2022–2026. Numai proba:
nimic nu ajunge pe pagină fără „da”-ul autorului. Totul e **exercițiu, netestat**.

    py -m mymoneylab.scor_tehnic          # rândurile, alegerea, judecata, informațiile
"""
from __future__ import annotations

import bisect
import csv
import math
import random
import statistics
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from mymoneylab import costuri, curs_bnr, fisa_actiune, impozit_actiuni, intrare_iesire as ii, istoric_actiuni, tehnic

ORIZONT = 60                      # ședințe: orizontul criteriului
INFO = (20, 125)                  # orizonturile arătate alături
ALEGERE_PANA = date(2021, 12, 31)   # zilele de alegere: cu orizontul încheiat până aici
JUDECATA_DE_LA = date(2022, 1, 1)
JUMATATE = 2024                   # a doua jumătate a judecății începe în acest an
MIN_ZILE_RAND, MIN_TITLURI_RAND = 100, 5
MIN_ZILE_SCOR, MIN_TITLURI_SCOR = 300, 8
REESANTIONARI = 2000


@dataclass(frozen=True)
class Rand:
    cod: str
    familie: int
    nume: str
    doar_plus: bool = False       # V3: n-are minus


RANDURI = (
    Rand("T1", 1, "trendul după regula din Manual"),
    Rand("T2", 1, "MA50 față de MA200"),
    Rand("T3", 1, "MACD față de linia de semnal"),
    Rand("T4", 1, "Parabolic SAR"),
    Rand("I1", 2, "impulsul 12−1"),
    Rand("I2", 2, "12 luni față de BET-TR"),
    Rand("I3", 2, "randamentul pe 3 luni"),
    Rand("R1", 3, "volatilitatea pe un an, în treimi"),
    Rand("P1", 4, "trendul BET"),
    Rand("P2", 4, "lățimea pieței"),
    Rand("E1", 5, "golul de deschidere în ultimele 20 de ședințe"),
    Rand("E2", 5, "reacția la rezultate"),
    Rand("N1", 6, "distanța față de maximul pe 52 de săptămâni"),
    Rand("N2", 6, "suportul și rezistența"),
    Rand("N3", 6, "Fibonacci"),
    Rand("V1", 7, "OBV pe 50 de ședințe"),
    Rand("V2", 7, "MFI"),
    Rand("V3", 7, "capitularea în ultimele 20 de ședințe", doar_plus=True),
    Rand("O1", 9, "RSI"),
    Rand("O2", 9, "stocasticul %K"),
)
COD = {r.cod: r for r in RANDURI}


def _semnul(x: float) -> int:
    return 1 if x > 0 else -1 if x < 0 else 0


# --- datele din afara titlului ---

def bet_tr(cale=tehnic.BET) -> tuple[list, list]:
    """(zilele, valorile) BET-TR (BET cu dividendele), din buletinele lunare bvb.ro (`bet-indici.json`, coloana 2)."""
    import json
    z = json.loads(Path(cale).read_text(encoding="utf-8"))["zile"]
    p = sorted((date.fromisoformat(d), float(v[1])) for d, v in z.items() if v[1])
    return [d for d, _ in p], [v for _, v in p]


class Latimea:
    """`tehnic.latimea` pe orice zi, cu seriile citite o singură dată: titlurile din dosar cu cel puțin 200 de ședințe
    până la zi și cu ultima ședință în cele 6 zile dinainte; închiderea ajustată (fără dividende) față de MA200."""

    def __init__(self, dosar=istoric_actiuni.DOSAR, n: int = 200):
        self.n, self.serii = n, []
        for f in sorted(Path(dosar).glob("*.csv")):
            with open(f, newline="", encoding="utf-8") as fis:
                r = [x for x in csv.DictReader(fis) if x.get("inchidere_ajustata")]
            if len(r) < n:
                continue
            c = [float(x["inchidere_ajustata"]) for x in r]
            self.serii.append(([date.fromisoformat(x["data"]) for x in r], c, tehnic.sma(c, n)))

    def __call__(self, zi: date) -> tuple[int, int]:
        peste = tot = 0
        for zile, c, m in self.serii:
            k = bisect.bisect_right(zile, zi) - 1
            if k + 1 < self.n or zile[k] < zi - timedelta(days=6):
                continue
            tot += 1
            peste += c[k] > m[k]
        return peste, tot


# --- rândurile, pe fiecare zi a unui titlu ---

def _randament(zile: list, x: list, i: int, luni: int) -> float | None:
    """x[i] / x la ultima ședință de la sau dinainte de (zile[i] − luni) − 1; None fără istoric atât de vechi."""
    d = tehnic._luni_inapoi(zile[i], luni)
    if zile[0] > d:
        return None
    a = bisect.bisect_right(zile, d) - 1
    return x[i] / x[a] - 1


def semne(s: tehnic.Serie, bet: dict | None = None, bettr: tuple | None = None, rezultate: list | None = None,
          latimea=None) -> dict[str, list]:
    """Rândul → semnul (+1, 0, −1) pe fiecare zi a seriei, cu regulile din propunere; 0 până la `tehnic.DE_LA` și
    unde rândul nu se poate socoti. Fără R1 (se socotește pe toate titlurile deodată, `volatilitati`). Fiecare zi
    folosește numai ședințele până la ea (testul taie seria și compară)."""
    z, c, tr, n = s.zile, s.c, s.tr, len(s.c)
    a = ii.ajustata(s)
    rez = {r.cod: [0] * n for r in RANDURI if r.cod != "R1"}
    _, _, adx_ = tehnic.dmi(s.h, s.l, c)
    ts = tehnic.trend_serie(tr, adx_)
    m50, m200 = tehnic.sma(tr, 50), tehnic.sma(tr, 200)
    md, sg = tehnic.macd(tr)
    _, sar_sus = tehnic.parabolic_sar(a.h, a.l)
    im = tehnic.impuls_serie(z, tr)
    sv = tehnic.sub_varf_serie(tr)
    ob = tehnic.obv(c, s.valoare)
    mf = tehnic.mfi_serie(s.h, s.l, c, s.valoare)
    cap = tehnic.capitulari(tr, c, s.valoare)
    rs = tehnic.rsi(c)
    ks, _ = tehnic.stocastic_serie(s.h, s.l, c)
    bs = tehnic.bet_stare(bet) if bet else {}
    bz = sorted(bs)
    gol = [None] + [a.o[i] / a.c[i - 1] - 1 for i in range(1, n)]
    rz = sorted(rezultate or [])
    reactii = []                  # (ziua în care reacția se știe, reacția)
    for d in rz:
        k = bisect.bisect_left(z, d)
        if 0 < k and k + 3 < n:
            reactii.append((k + 3, tr[k + 3] / tr[k - 1] - 1))
    for i in range(tehnic.DE_LA, n):
        d = z[i]
        rez["T1"][i] = {tehnic.SUS: 1, tehnic.JOS: -1}.get(ts[i], 0)
        if m50[i] is not None and m200[i] is not None:
            rez["T2"][i] = _semnul(m50[i] - m200[i])
        rez["T3"][i] = _semnul(md[i] - sg[i])
        rez["T4"][i] = 1 if sar_sus[i] else -1
        if im[i] is not None:
            rez["I1"][i] = _semnul(im[i])
        if bettr:
            bd, bv = bettr
            j = bisect.bisect_right(bd, d) - 1
            x = _randament(z, tr, i, 12)
            dv = tehnic._luni_inapoi(d, 12)
            if x is not None and j >= 0 and bd[j] >= d - timedelta(days=6) and bd[0] <= dv:
                y = bv[j] / bv[bisect.bisect_right(bd, dv) - 1] - 1
                rez["I2"][i] = _semnul(x - y)
        x = _randament(z, tr, i, 3)
        if x is not None:
            rez["I3"][i] = _semnul(x)
        if bz:
            j = bisect.bisect_right(bz, d) - 1
            if j >= 0 and bz[j] >= d - timedelta(days=6):
                rez["P1"][i] = {tehnic.SUS: 1, tehnic.JOS: -1}.get(bs[bz[j]], 0)
        if latimea:
            p, t = latimea(d)
            if t:
                rez["P2"][i] = 1 if p / t >= 0.6 else -1 if p / t <= 0.4 else 0
        g = next((x for x in reversed(gol[i - 19:i + 1]) if abs(x) >= 0.03), None)
        if g is not None:
            rez["E1"][i] = _semnul(g)
        k = bisect.bisect_right(reactii, (i, math.inf)) - 1
        if k >= 0 and i - reactii[k][0] <= 60 - 3:
            x = reactii[k][1]
            rez["E2"][i] = 1 if x >= 0.03 else -1 if x <= -0.03 else 0
        rez["N1"][i] = 1 if sv[i] >= -0.05 else -1 if sv[i] <= -0.30 else 0
        an = d - timedelta(days=365)
        s0 = bisect.bisect_right(z, an)
        fer = c[s0:i + 1]
        sr = tehnic.suport_rezistenta(fer)
        sup = any(v < c[i] and c[i] / v - 1 <= 0.01 for v, _, _ in sr)
        rzs = any(v > c[i] and v / c[i] - 1 <= 0.01 for v, _, _ in sr)
        rez["N2"][i] = (1 if sup else 0) - (1 if rzs else 0)
        f0 = max(0, i + 1 - tehnic.SEDINTE_AN)
        u, v = tehnic.ultima_miscare(z[f0:i + 1], c[f0:i + 1])
        ca, cb = c[f0 + u], c[f0 + v]
        if ca != cb and any(abs(c[i] / L - 1) <= 0.01 for L in tehnic.fibonacci(ca, cb)):
            rez["N3"][i] = 1 if cb > ca else -1
        if i >= 50:
            rez["V1"][i] = _semnul(ob[i] - ob[i - 50])
        if mf[i] is not None:
            rez["V2"][i] = 1 if mf[i] < 20 else -1 if mf[i] > 80 else 0
        k = bisect.bisect_right(cap, i) - 1
        if k >= 0 and i - cap[k] < 20:
            rez["V3"][i] = 1
        if rs[i] is not None:
            rez["O1"][i] = 1 if rs[i] < 30 else -1 if rs[i] > 70 else 0
        if ks[i] is not None:
            rez["O2"][i] = 1 if ks[i] < 20 else -1 if ks[i] > 80 else 0
    return rez


def volatilitate_serie(tr: list, n: int = tehnic.SEDINTE_AN) -> list:
    """`tehnic.volatilitate(tr[:i + 1], n)` pe fiecare zi (None până există n randamente)."""
    r = [None] + [math.log(tr[i] / tr[i - 1]) for i in range(1, len(tr))]
    rez = [None] * len(tr)
    for i in range(n, len(tr)):
        rez[i] = statistics.stdev(r[i - n + 1:i + 1]) * math.sqrt(252)
    return rez


def volatilitati(serii: dict) -> dict[str, list]:
    """R1, pe toate titlurile deodată: în fiecare zi, titlurile cu volatilitatea pe un an socotită, în ordine; treimea
    cu cea mai mică +1, cea cu cea mai mare −1 (n // 3 titluri la fiecare capăt; sub 3 titluri, 0)."""
    vol = {sim: dict(zip(s.zile, volatilitate_serie(s.tr))) for sim, s in serii.items()}
    rez = {sim: [0] * len(s.zile) for sim, s in serii.items()}
    zile = sorted({d for s in serii.values() for d in s.zile})
    poz = {sim: {d: i for i, d in enumerate(s.zile)} for sim, s in serii.items()}
    for d in zile:
        x = sorted((vol[sim][d], sim) for sim in serii if vol[sim].get(d) is not None and poz[sim][d] >= tehnic.DE_LA)
        t = len(x) // 3
        if not t:
            continue
        for _, sim in x[:t]:
            rez[sim][poz[sim][d]] = 1
        for _, sim in x[-t:]:
            rez[sim][poz[sim][d]] = -1
    return rez


# --- câștigul net și reperul ---

def net(r: float, cb: float, cs: float, cota: float) -> float:
    """Câștigul net pe suma plătită, ca în `intrare_iesire.reper`: (1 − cs) × r − (1 + cb), împărțit la (1 + cb);
    impozitul cu `cota` numai pe câștig."""
    v = ((1 - cs) * r - (1 + cb)) / (1 + cb)
    return v * (1 - cota) if v > 0 else v


def bucata(zi: date, sfarsit: date) -> str | None:
    """„alegere” (orizontul încheiat până la `ALEGERE_PANA`), „J1” (2022–2023), „J2” (2024–2026), altfel None."""
    if sfarsit <= ALEGERE_PANA:
        return "alegere"
    if zi >= JUDECATA_DE_LA:
        return "J1" if zi.year < JUMATATE else "J2"
    return None


@dataclass
class Zi:
    simbol: str
    zi: date
    bucata: str
    net: float
    avantaj: float                # net − reperul titlului în aceeași bucată
    semne: dict                   # rândul → +1 / 0 / −1


def zile_titlu(s: tehnic.Serie, sm: dict, profil, cv: Decimal, cota: float, h: int = ORIZONT) -> list[Zi]:
    """Zilele titlului cu orizontul `h` întreg, încadrate într-o bucată, cu câștigul net (prețul cu dividende, costurile
    pe `ii.SUMA_PROBA` lei la prețul de pe ecran) și avantajul față de reperul titlului în aceeași bucată."""
    z, c, tr = s.zile, s.c, s.tr
    cache = {}

    def frac(p: float, q: int, vinde: bool) -> float:
        k = (round(p, 6), q, vinde)
        if k not in cache:
            v = Decimal(str(p)) * q
            cache[k] = float(1 - costuri.vanzare(profil, q, Decimal(str(p)), curs=cv).total / v) if vinde else \
                float(costuri.cumparare(profil, q, Decimal(str(p)), curs=cv).total / v - 1)
        return cache[k]

    rez = []
    for i in range(tehnic.DE_LA, len(c) - h):
        b = bucata(z[i], z[i + h])
        if b is None:
            continue
        q = max(1, int(ii.SUMA_PROBA / Decimal(str(c[i]))))
        rez.append(Zi(s.simbol, z[i], b, net(tr[i + h] / tr[i], frac(c[i], q, False), frac(c[i + h], q, True), cota),
                      0.0, {k: v[i] for k, v in sm.items()}))
    rep = {b: statistics.mean(x.net for x in rez if x.bucata == b) for b in {x.bucata for x in rez}}
    for x in rez:
        x.avantaj = x.net - rep[x.bucata]
    return rez


# --- alegerea și judecata ---

@dataclass(frozen=True)
class Masura:
    a_plus: float | None
    a_minus: float | None
    n_plus: int
    n_minus: int
    t_plus: int                   # titluri cu zile pe plus
    t_minus: int

    @property
    def d(self) -> float | None:
        if self.a_plus is None:
            return None
        return self.a_plus - (self.a_minus or 0.0) if self.a_minus is not None else self.a_plus


def masura(zile: list[Zi], cheie) -> Masura:
    """Avantajul mediu în zilele cu `cheie(zi)` = +1 și în cele cu −1."""
    p = [x for x in zile if cheie(x) > 0]
    m = [x for x in zile if cheie(x) < 0]
    med = lambda v: statistics.mean(x.avantaj for x in v) if v else None
    return Masura(med(p), med(m), len(p), len(m), len({x.simbol for x in p}), len({x.simbol for x in m}))


def trece_alegerea(r: Rand, m: Masura) -> bool:
    plus = m.a_plus is not None and m.a_plus > 0 and m.n_plus >= MIN_ZILE_RAND and m.t_plus >= MIN_TITLURI_RAND
    if r.doar_plus:
        return plus
    return (plus and m.a_minus is not None and m.a_minus < 0 and m.n_minus >= MIN_ZILE_RAND
            and m.t_minus >= MIN_TITLURI_RAND)


def pondere(d: float) -> int:
    return 1 if d < 0.015 else 2 if d < 0.03 else 3


def alege(zile: list[Zi]) -> dict[str, int]:
    """Pe zilele de alegere: rândurile care trec, câte unul pe familie (D-ul cel mai mare; la egalitate, ordinea din
    `RANDURI`), cu ponderea din D. Gol: „nimic ales”."""
    al = [x for x in zile if x.bucata == "alegere"]
    bune = {}
    for r in RANDURI:
        m = masura(al, lambda x, c=r.cod: x.semne[c])
        if trece_alegerea(r, m) and (r.familie not in bune or m.d > bune[r.familie][1]):
            bune[r.familie] = (r.cod, m.d)
    return {cod: pondere(d) for cod, d in sorted(bune.values(), key=lambda v: [r.cod for r in RANDURI].index(v[0]))}


def scor(semne_: dict, ponderi: dict) -> int:
    return sum(w * semne_[c] for c, w in ponderi.items())


def verdict(s: int, maxim: int) -> int:
    """+1 „favorabil” (de la o cincime din maxim în sus), −1 „nefavorabil”, 0 „la mijloc”."""
    return 1 if s >= maxim / 5 else -1 if s <= -maxim / 5 else 0


def judeca(zile: list[Zi], ponderi: dict) -> tuple[bool, list[str], dict]:
    """Criteriile planului, pe zilele de judecată; (trece, ce lipsește, cifrele pe bucăți)."""
    maxim = sum(ponderi.values())
    v = lambda x: verdict(scor(x.semne, ponderi), maxim)
    cifre, lipsa = {}, []
    for nume, bs in (("toată", ("J1", "J2")), ("2022–2023", ("J1",)), ("2024–2026", ("J2",))):
        zs = [x for x in zile if x.bucata in bs]
        m = masura(zs, v)
        fav = [x for x in zs if v(x) > 0]
        cifre[nume] = (m, statistics.mean(x.net for x in fav) if fav else None)
    m, net_fav = cifre["toată"]
    for nume in ("toată", "2022–2023", "2024–2026"):
        mm = cifre[nume][0]
        if mm.a_plus is None or mm.a_plus <= 0:
            lipsa.append(f"avantajul zilelor „favorabile” pe {nume}: {_pp(mm.a_plus)}")
        if mm.a_plus is None or mm.a_minus is None or mm.a_plus - mm.a_minus <= 0:
            lipsa.append(f"diferența „favorabile” − „nefavorabile” pe {nume}: "
                         f"{_pp(None if mm.a_plus is None or mm.a_minus is None else mm.a_plus - mm.a_minus)}")
    if net_fav is None or net_fav <= 0:
        lipsa.append(f"câștigul net mediu al zilelor „favorabile”: {_p(net_fav)}")
    if m.n_plus < MIN_ZILE_SCOR or m.n_minus < MIN_ZILE_SCOR or m.t_plus < MIN_TITLURI_SCOR or m.t_minus < MIN_TITLURI_SCOR:
        lipsa.append(f"zilele: {m.n_plus} „favorabile” pe {m.t_plus} titluri, {m.n_minus} „nefavorabile” pe "
                     f"{m.t_minus} (cel puțin {MIN_ZILE_SCOR} pe {MIN_TITLURI_SCOR})")
    return not lipsa, lipsa, cifre


def interval(zile: list[Zi], ponderi: dict, n: int = REESANTIONARI, seed: int = 17) -> tuple[float, float] | None:
    """Diferența „favorabile” − „nefavorabile” pe judecată, reeșantionată pe lunile calendaristice: percentilele 5 și 95."""
    maxim = sum(ponderi.values())
    luni = {}
    for x in zile:
        if x.bucata in ("J1", "J2"):
            luni.setdefault((x.zi.year, x.zi.month), []).append((verdict(scor(x.semne, ponderi), maxim), x.avantaj))
    chei = sorted(luni)
    if not chei:
        return None
    rnd, rez = random.Random(seed), []
    for _ in range(n):
        x = [w for k in rnd.choices(chei, k=len(chei)) for w in luni[k]]
        p = [a for v, a in x if v > 0]
        m = [a for v, a in x if v < 0]
        if p and m:
            rez.append(statistics.mean(p) - statistics.mean(m))
    rez.sort()
    return (rez[int(0.05 * len(rez))], rez[int(0.95 * len(rez)) - 1]) if rez else None


# --- rularea ---

def serii_si_semne(simboluri, pana: date | None = None) -> tuple[dict, dict]:
    serii = {sim: (tehnic.serie(sim).pana(pana) if pana else tehnic.serie(sim)) for sim in simboluri}
    serii = {sim: s for sim, s in serii.items() if len(s.c) > tehnic.DE_LA}
    bet, btr, lat = tehnic.bet_la_zi(), bet_tr(), Latimea()
    sm = {sim: semne(s, bet, btr, ii.rezultate_lui(sim), lat) for sim, s in serii.items()}
    for sim, v in volatilitati(serii).items():
        sm[sim]["R1"] = v
    return serii, sm


def ruleaza(simboluri, azi: date, pana: date | None = None, h: int = ORIZONT, gata=None) -> list[Zi]:
    cursuri = curs_bnr.incarca()
    cv = cursuri.curs("EUR", min(pana or azi, max(cursuri.zile)), curs_bnr.IN_ZIUA).valoare
    profiluri = costuri.incarca_profiluri()
    _, mare = impozit_actiuni.cote(azi)
    serii, sm = gata or serii_si_semne(simboluri, pana)
    rez = []
    for sim, s in serii.items():
        rez += zile_titlu(s, sm[sim], profiluri[fisa_actiune.profil_cost(sim)], cv, float(mare), h)
    return rez


def _p(x) -> str:
    return "—" if x is None else tehnic._p(x)


def _pp(x) -> str:
    return "—" if x is None else f"{x * 100:+.1f}".replace(".", ",") + " p.p."


def _rand_text(m: Masura) -> str:
    return (f"A+ {_pp(m.a_plus)} ({m.n_plus} zile, {m.t_plus} titluri) · A− {_pp(m.a_minus)} ({m.n_minus} zile, "
            f"{m.t_minus} titluri) · D {_pp(m.d)}")


def main(argv) -> int:
    from mymoneylab import studiul_zilei
    azi = date.today()
    simboluri = argv or list(studiul_zilei.TITLURI)
    gata = serii_si_semne(simboluri)
    zile = ruleaza(simboluri, azi, gata=gata)
    al = [x for x in zile if x.bucata == "alegere"]
    ju = [x for x in zile if x.bucata in ("J1", "J2")]
    print(f"zile-titlu: alegere {len(al)} pe {len({x.simbol for x in al})} titluri; judecată {len(ju)} pe "
          f"{len({x.simbol for x in ju})} titluri")
    print("rândurile, alegere | judecată:")
    for r in RANDURI:
        f = lambda x, c=r.cod: x.semne[c]
        ma, mj = masura(al, f), masura(ju, f)
        print(f"  {r.cod} {r.nume}: {_rand_text(ma)}{' · TRECE' if trece_alegerea(r, ma) else ''} | {_rand_text(mj)}")
    ponderi = alege(zile)
    print("ales pe 2017–2021:", ", ".join(f"{c} (pondere {w})" for c, w in ponderi.items()) or "nimic ales",
          f"· maximul {sum(ponderi.values())}")
    if not ponderi:
        return 0
    trece, lipsa, cifre = judeca(zile, ponderi)
    print("judecata:", "TRECE" if trece else "NU TRECE")
    for x in lipsa:
        print("  lipsește:", x)
    for nume, (m, nf) in cifre.items():
        print(f"  {nume}: favorabile {_pp(m.a_plus)} ({m.n_plus} zile, {m.t_plus} titluri), nefavorabile "
              f"{_pp(m.a_minus)} ({m.n_minus}, {m.t_minus}), diferența "
              f"{_pp(None if m.a_plus is None or m.a_minus is None else m.a_plus - m.a_minus)}; net mediu favorabile {_p(nf)}")
    iv = interval(zile, ponderi)
    print("  intervalul diferenței pe luni, 5%–95%:", f"{_pp(iv[0])} … {_pp(iv[1])}" if iv else "—")
    egale = {r.cod: 1 for r in RANDURI if trece_alegerea(r, masura(al, lambda x, c=r.cod: x.semne[c]))}
    for nume, p in (("numai impulsul (I1)", {"I1": 1}), ("ponderi egale", egale)):
        if p:
            _, _, cf = judeca(zile, p)
            m, nf = cf["toată"]
            print(f"comparația {nume} ({', '.join(p)}): favorabile {_pp(m.a_plus)} ({m.n_plus}), nefavorabile "
                  f"{_pp(m.a_minus)} ({m.n_minus}), diferența "
                  f"{_pp(None if m.a_plus is None or m.a_minus is None else m.a_plus - m.a_minus)}; "
                  f"2022–2023 {_pp(cf['2022–2023'][0].a_plus)} / {_pp(cf['2022–2023'][0].a_minus)}; "
                  f"2024–2026 {_pp(cf['2024–2026'][0].a_plus)} / {_pp(cf['2024–2026'][0].a_minus)}; net favorabile {_p(nf)}")
    for h in INFO:
        _, _, cf = judeca(ruleaza(simboluri, azi, h=h, gata=gata), ponderi)
        m, nf = cf["toată"]
        print(f"orizontul {h}: favorabile {_pp(m.a_plus)} ({m.n_plus}), nefavorabile {_pp(m.a_minus)} ({m.n_minus}); "
              f"net favorabile {_p(nf)}")
    maxim = sum(ponderi.values())
    v = lambda x: verdict(scor(x.semne, ponderi), maxim)
    print("pe ani (judecată): favorabile · nefavorabile · net mediu favorabile, lei pe 15.000")
    for an in sorted({x.zi.year for x in ju}):
        zs = [x for x in ju if x.zi.year == an]
        m = masura(zs, v)
        fav = [x.net for x in zs if v(x) > 0]
        print(f"  {an}: {_pp(m.a_plus)} ({m.n_plus}) · {_pp(m.a_minus)} ({m.n_minus}) · "
              f"{statistics.mean(fav) * 15000:.0f} lei" if fav else f"  {an}: — ({m.n_plus}) · {_pp(m.a_minus)} ({m.n_minus})")
    print("pe titluri (judecată): favorabile · nefavorabile")
    for sim in simboluri:
        zs = [x for x in ju if x.simbol == sim]
        if zs:
            m = masura(zs, v)
            print(f"  {sim}: {_pp(m.a_plus)} ({m.n_plus}) · {_pp(m.a_minus)} ({m.n_minus})")
    serii, sm = gata
    if "TGN" in serii:
        t = {c: sm["TGN"][c][-1] for c in sm["TGN"]}
        print(f"TGN, {serii['TGN'].zile[-1]}: scorul {scor(t, ponderi)} din {maxim}; rândurile:",
              ", ".join(f"{c} {t[c]:+d}" for c in ponderi))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
