"""F6, modelul care învață din trecut (etapa G, pasul 5; ce se fixează înainte, în
un document de lucru privat, „Pasul 5: ce se fixează înainte”, aprobat de autor pe 24.11.2026).

**Ce face**, în cuvinte obișnuite: pe fiecare firmă din cele 33 și pe fiecare sfârșit de lună din trecut, se iau patru
cifre, așa cum se știau atunci, și ce a urmat în 6 luni; o regresie liniară (cele mai mici pătrate) potrivește cât
contează fiecare cifră. Ponderile se socotesc **o singură dată** (`--antreneaza`, refuză a doua oară), se scriu în
`FISIER` și se comit; apoi nu se mai schimbă. Nota de azi a unei firme = ponderile × locurile ei în grup.

**Cifrele de intrare** (`INTRARI`), fiecare ca loc în grupul lunii (`rang_procentual`: 0, cea mai mică; 1, cea mai
mare): E/P = profitul / capitalizarea (pierderea dă E/P negativ, deci locul cel mai de jos), B/P = averea netă /
capitalizarea (profitul și averea netă din ultimul an publicat până la acea zi, `exercitiu_valoare_actiuni.cifre_la`;
capitalizarea, `capitalizare`), randamentul dividendelor pe 12 luni (Σ dividendul brut / închiderea din ziua dinaintea
datei ex), urcarea prețului pe 12 luni (închiderea ajustată la splituri, fără dividende).
**Ce prezice**: locul în grupul lunii după câștigul pe 6 luni, cu dividendele nete reinvestite
(`dividende_bvb.serii_cu_dividende`).
**Pe ce învață**: sfârșiturile de lună până la `PANA_LA` (ultimele 6 luni încheiate la 31.10.2026), cu cel puțin
`MIN_FIRME` firme cu toate cele cinci cifre.

**Ce nu acoperă**: cele 33 sunt firmele de azi (cele care au supraviețuit pe bursă), deci trecutul e mai bun decât
a fost; lunile se suprapun (6 luni de câștig, scrise lunar), deci rândurile nu sunt independente; cifrele anuale sunt
ale companiei singure, la firmele cu filiale. Cifrele modelului pe trecutul pe care a învățat **nu se arată ca
dovadă**: se judecă numai înainte, ca F5 (`comparatie_grup`).
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

INTRARI = ("E/P", "B/P", "dividendul pe 12 luni", "urcarea pe 12 luni")
ORIZONT = 6
PANA_LA = date(2026, 4, 30)
DE_LA = date(2016, 1, 31)
MIN_FIRME = 10
PROASPAT = 10
FISIER = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "model-f6.json"


def sfarsituri(de_la: date, pana_la: date) -> list[date]:
    import calendar
    rez, a, l = [], de_la.year, de_la.month
    while (a, l) <= (pana_la.year, pana_la.month):
        z = date(a, l, calendar.monthrange(a, l)[1])
        if de_la <= z <= pana_la:
            rez.append(z)
        a, l = (a + 1, 1) if l == 12 else (a, l + 1)
    return rez


def _la(zz: list, zi: date):
    """Ultima zi cu preț până la `zi`, cel mult `PROASPAT` zile mai veche; None."""
    rez = None
    for z in zz:
        if z.data > zi:
            break
        if z.inchidere_ajustata:
            rez = z
    return rez if rez is not None and (zi - rez.data).days <= PROASPAT else None


def dividend_12(zz: list, plati: list, zi: date) -> float | None:
    """Σ dividendul brut / închiderea din ziua dinaintea datei ex, pe plățile cu data ex în cele 12 luni până la `zi`;
    None fără prețuri în fereastră."""
    from mymoneylab.jurnal_forecast import _luni_inapoi
    de_la = _luni_inapoi(zi, 12)
    if not zz or zz[0].data > de_la:
        return None
    s = 0.0
    for p in plati:
        if de_la < p.data_ex <= zi:
            inainte = next((z for z in reversed(zz) if z.data < p.data_ex and z.inchidere), None)
            if inainte is not None:
                s += float(p.dividend) / float(inainte.inchidere)
    return s


class Date:
    """Tot ce citește modelul, o dată."""

    def __init__(self, simboluri=None):
        from mymoneylab import (dividende_bvb, exercitiu_valoare_actiuni as e, istoria_firmei, istoric_actiuni,
                                numar_actiuni, publicare)
        self.simboluri = list(simboluri or istoria_firmei.universul())
        self.cifre, self.zile_pub, self.fisiere = e.incarca_cifre(), publicare.incarca(), publicare.fisiere_citite()
        self.numere, self.preturi = numar_actiuni.incarca(), numar_actiuni.preturi()
        self.plati = dividende_bvb.incarca()
        self.brute = {s: istoric_actiuni.citeste(s) if (istoric_actiuni.DOSAR / f"{s}.csv").exists() else []
                      for s in self.simboluri}   # fără istoric: firma iese fără cifre, nu oprește
        self.cu_div = dividende_bvb.serii_cu_dividende(self.brute, self.plati)


def intrari(d: Date, s: str, zi: date) -> tuple | None:
    """(E/P, B/P, dividendul pe 12 luni, urcarea pe 12 luni) la `zi`, cum se știau atunci; None dacă lipsește una."""
    from mymoneylab import exercitiu_valoare_actiuni as e
    from mymoneylab.jurnal_forecast import _luni_inapoi
    zz = d.brute.get(s) or []
    c = e.cifre_la(d.cifre, d.zile_pub, d.fisiere, s, zi)
    cap = e.capitalizare(zz, d.numere, s, zi, d.preturi)
    if c is None or cap is None or not cap:
        return None
    a, b = _la(zz, zi), _la(zz, _luni_inapoi(zi, 12))
    dy = dividend_12(zz, d.plati.get(s, []), zi)
    if a is None or b is None or dy is None:
        return None
    return (float(c[1].profit / cap), float(c[1].capitaluri / cap), dy,
            float(a.inchidere_ajustata / b.inchidere_ajustata) - 1)


def castig(d: Date, s: str, zi: date, luni: int = ORIZONT) -> float | None:
    """Câștigul pe `luni` de la `zi`, cu dividendele nete reinvestite; None fără prețuri la capete."""
    from mymoneylab.jurnal_forecast import _luni_inapoi
    zz = d.cu_div.get(s) or []
    a, b = _la(zz, zi), _la(zz, _luni_inapoi(zi, -luni))
    return None if a is None or b is None or b.data <= a.data else float(b.inchidere_ajustata / a.inchidere_ajustata) - 1


def locuri(valori: dict) -> dict:
    """{simbol: (locurile celor patru intrări)} în grup."""
    from mymoneylab.jurnal_forecast import rang_procentual
    rr = [rang_procentual({s: v[k] for s, v in valori.items()}) for k in range(len(INTRARI))]
    return {s: tuple(r[s] for r in rr) for s in valori}


def setul(d: Date, luni: list[date]) -> list[tuple]:
    """[(luna, simbolul, locurile intrărilor, locul câștigului)] pe lunile cu cel puțin `MIN_FIRME` firme complete."""
    from mymoneylab.jurnal_forecast import rang_procentual
    rez = []
    for m in luni:
        xx = {s: x for s in d.simboluri if (x := intrari(d, s, m)) is not None}
        yy = {s: y for s in xx if (y := castig(d, s, m)) is not None}
        if len(yy) < MIN_FIRME:
            continue
        lx, ly = locuri({s: xx[s] for s in yy}), rang_procentual(yy)
        rez += [(m, s, lx[s], ly[s]) for s in sorted(yy)]
    return rez


def _rezolva(a: list[list[float]], b: list[float]) -> list[float]:
    """a · x = b, eliminare Gauss cu pivot parțial."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(m[i][k]))
        if abs(m[p][k]) < 1e-12:
            raise ValueError("sistemul nu are soluție unică (o intrare e combinația celorlalte)")
        m[k], m[p] = m[p], m[k]
        for i in range(k + 1, n):
            f = m[i][k] / m[k][k]
            for j in range(k, n + 1):
                m[i][j] -= f * m[k][j]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def potriveste(rr: list[tuple]) -> list[float]:
    """[interceptul, ponderile celor patru intrări]: cele mai mici pătrate, locul câștigului pe locurile intrărilor."""
    xs = [(1.0,) + tuple(x) for _, _, x, _ in rr]
    ys = [y for *_, y in rr]
    k = len(xs[0])
    a = [[sum(x[i] * x[j] for x in xs) for j in range(k)] for i in range(k)]
    b = [sum(x[i] * y for x, y in zip(xs, ys)) for i in range(k)]
    return _rezolva(a, b)


def nota(ponderi: list[float], loc: tuple) -> float:
    return ponderi[0] + sum(w * x for w, x in zip(ponderi[1:], loc))


def citeste(cale=FISIER) -> dict | None:
    p = Path(cale)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def antreneaza(d: Date | None = None, cale=FISIER, azi: date | None = None) -> dict:
    """O singură dată: ponderile, scrise în `cale`; a doua oară, ValueError."""
    if Path(cale).exists():
        raise ValueError(f"ponderile F6 sunt deja scrise ({cale}): nu se mai antrenează")
    d = d or Date()
    rr = setul(d, sfarsituri(DE_LA, PANA_LA))
    w = potriveste(rr)
    luni = sorted({m for m, *_ in rr})
    rez = {"scris": (azi or date.today()).isoformat(), "intrari": list(INTRARI), "interceptul": w[0],
           "ponderi": dict(zip(INTRARI, w[1:])), "orizont_luni": ORIZONT, "pana_la": PANA_LA.isoformat(),
           "luni": len(luni), "prima_luna": luni[0].isoformat(), "ultima_luna": luni[-1].isoformat(), "randuri": len(rr),
           "firme": sorted({s for _, s, *_ in rr})}
    Path(cale).write_text(json.dumps(rez, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return rez


def clasament(simboluri, zi: date, d: Date | None = None, model: dict | None = None) -> dict:
    """{simbol: (nota, locurile intrărilor, cifrele brute)} pe grupul dat, la `zi`; firmele fără o cifră lipsesc."""
    model = model or citeste()
    if model is None:
        raise ValueError("F6 nu e antrenat: py -m mymoneylab.model_f6 --antreneaza")
    d = d or Date(simboluri)
    xx = {s: x for s in simboluri if (x := intrari(d, s, zi)) is not None}
    w = [model["interceptul"]] + [model["ponderi"][k] for k in INTRARI]
    return {s: (nota(w, l), l, xx[s]) for s, l in locuri(xx).items()}


@__import__("functools").lru_cache(maxsize=2)
def pe_univers(zi: date) -> dict:
    """`clasament` pe cele 33, o dată pe zi (fișa îl cere la fiecare deschidere; ~0,5 s)."""
    from mymoneylab import istoria_firmei
    return clasament(istoria_firmei.universul(), zi)


def loc_pe_univers(simbol: str, zi: date) -> tuple | None:
    """(locul, din câte, nota, locurile intrărilor) între cele 33; None fără cifre."""
    cl = pe_univers(zi)
    if simbol not in cl:
        return None
    n = cl[simbol][0]
    return 1 + sum(1 for v in cl.values() if v[0] > n), len(cl), n, cl[simbol][1]


def main(argv) -> int:
    if "--antreneaza" in argv:
        r = antreneaza()
        print(f"F6 antrenat pe {r['randuri']} de rânduri, {r['luni']} de luni ({r['prima_luna']} – {r['ultima_luna']}), "
              f"{len(r['firme'])} firme; ponderile: " + "; ".join(f"{k} {v:+.4f}" for k, v in r["ponderi"].items())
              + f"; interceptul {r['interceptul']:+.4f}. Scrise în {FISIER.name}.")
        return 0
    zi = date.today()
    cl = clasament(Date().simboluri, zi)
    for k, (s, (n, l, x)) in enumerate(sorted(cl.items(), key=lambda t: -t[1][0]), 1):
        print(f"{k:2d}. {s:9s} nota {n:.3f} | locurile " + " · ".join(f"{v:.2f}" for v in l))
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
