"""Proba locului în grup pe BET-FI, pe istoric (planul: un document de lucru privat, secțiunea 4;
aprobat de autor pe 2.12.2026, „da”; planul comis înaintea codului, codul comis înaintea primei rulări pe datele reale).

**Ce întreabă**, în cuvinte obișnuite: dacă la sfârșitul fiecărei luni alegeai fondul cel mai ieftin din cele cinci
(față de celelalte și față de propria lui istorie), câștigai mai mult în anul următor decât cu cel mai scump?

**Scorul** la sfârșitul lunii t, numai din ce se știa atunci: P/VUAN = prețul ultimei ședințe din luna t / VUAN-ul lunii
t−1 (publicat până pe 15 ale lunii t); rangul în grup al lui P/VUAN (1, cel mai mic) și rangul raportului P/VUAN /
mediana P/VUAN pe lunile de dinainte (cel mult 120, cel puțin 36); scorul = ½ + ½. Cu VUAN-ul lunii dinainte, prețul și
VUAN-ul stau de aceeași parte a distribuției FP din 2023 (ex 7.09.2023, VUAN-ul din august fără ea), deci adaosul
`cu_distributia` al fișei FP nu se folosește aici.

**Câștigul de după**: `jurnal_forecast.net` (15.000 de lei, comisioanele, impozitul, cursul euro), pe prețul cu
dividendele nete reinvestite în ziua ex: plățile de sub simbolul nou și de sub cel vechi (SIF1–SIF4,
`fundamentale_mf.VECHI`). Prețurile de dinainte de redenumire, din `fundamental_scor.preturi` (închiderea ajustată numai
pentru split-uri și consolidări; verificat pe 2.12.2026: prețul scade în ziua ex cam cu dividendul, deci dividendele
se adaugă).

**Verdictul** (fixat în plan, pe 12 luni): media corelației de rang ≥ 0,10; locul 1 minus locul 5 pe plus în medie și
în cel puțin 60% din date; amândouă pe plus în fiecare jumătate a perioadei. O singură variantă; componentele se arată
alături, fără să schimbe verdictul.

Rulare: `py -m mymoneylab.proba_loc_fonduri`.
"""
import calendar
import json
import statistics
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from mymoneylab.jurnal_forecast import net, rang_procentual, treimi

FONDURI = ("EVER", "FP", "LION", "LONG", "TRANSI")
MIN_ISTORIE, MAX_ISTORIE = 36, 120
PRAG_CORELATIE, PRAG_PLUS = 0.10, 0.60
JUMATATI = (("2019-11", "2022-04"), ("2022-05", "2025-10"))
ORIZONTURI = (12, 6)                     # 12, verdictul; 6, numai arătat
FUNDAMENTALE = Path("date/piata/fundamentale")


def luna_dinainte(luna: str) -> str:
    a, l = int(luna[:4]), int(luna[5:7])
    return f"{a - 1}-12" if l == 1 else f"{a}-{l - 1:02d}"


def ultima_zi(luna: str) -> date:
    a, l = int(luna[:4]), int(luna[5:7])
    return date(a, l, calendar.monthrange(a, l)[1])


def rapoarte(pp: list, vuan: dict) -> dict:
    """Luna t → P/VUAN = prețul ultimei ședințe din t / VUAN-ul lunii t−1; numai lunile cu amândouă."""
    pret_luna = {}
    for z, p in pp:                       # `pp` în ordine: ultima zi a lunii rămâne
        pret_luna[z[:7]] = p
    return {t: p / float(vuan[luna_dinainte(t)]) for t, p in pret_luna.items()
            if luna_dinainte(t) in vuan and float(vuan[luna_dinainte(t)]) > 0}


def scoruri_la(rr: dict, t: str) -> dict:
    """Fond → (scorul, rangul în grup, rangul față de istorie) la luna t; numai fondurile cu P/VUAN în t și cel puțin
    `MIN_ISTORIE` luni de dinainte. Rangurile: 1 la cel mai ieftin (cel mai mic P/VUAN, cel mai mic raport)."""
    azi, fata = {}, {}
    for s, r in rr.items():
        if t not in r:
            continue
        inainte = [r[l] for l in sorted(r) if l < t][-MAX_ISTORIE:]
        if len(inainte) < MIN_ISTORIE:
            continue
        azi[s] = -r[t]
        fata[s] = -r[t] / statistics.median(inainte)
    if len(azi) < 2:
        return {}
    g, h = rang_procentual(azi), rang_procentual(fata)
    return {s: ((g[s] + h[s]) / 2, g[s], h[s]) for s in azi}


def serie_cu_dividende(pp: list, plati: list) -> list:
    """Zilele (`data`, `inchidere_ajustata`) pentru `jurnal_forecast.net`: prețul cu dividendele nete (`plati`: (ziua ex,
    suma pe acțiune)) reinvestite la închiderea zilei ex; seria pornește de la primul preț."""
    pe_zi = {}
    zile = [z for z, _ in pp]
    for ex, d in plati:
        k = next((i for i, z in enumerate(zile) if z >= ex), None)
        if k:                              # înaintea istoricului sau după el: nu contează
            pe_zi[k] = pe_zi.get(k, 0.0) + float(d)
    rez, v = [], None
    for i, (z, p) in enumerate(pp):
        v = p if v is None else v * (p + pe_zi.get(i, 0.0)) / pp[i - 1][1]
        rez.append(SimpleNamespace(data=date.fromisoformat(z), inchidere_ajustata=Decimal(str(round(v, 6)))))
    return rez


def corelatie(x: dict, y: dict) -> float | None:
    """Corelația de rang (Spearman: Pearson pe rangurile procentuale) pe fondurile comune; None sub 3 sau fără varianță."""
    comune = [s for s in x if s in y]
    if len(comune) < 3:
        return None
    rx, ry = rang_procentual({s: x[s] for s in comune}), rang_procentual({s: y[s] for s in comune})
    a, b = [rx[s] for s in comune], [ry[s] for s in comune]
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    sa = sum((u - ma) ** 2 for u in a) ** 0.5
    sb = sum((v - mb) ** 2 for v in b) ** 0.5
    if not sa or not sb:
        return None
    return sum((u - ma) * (v - mb) for u, v in zip(a, b)) / (sa * sb)


def sus_jos(sc: dict) -> tuple:
    """(fondul de pe locul 1, cel de pe ultimul loc), după scor; la egalitate, după simbol, ca `treimi`."""
    tt = treimi({s: (v,) for s, v in sc.items()})
    return next(s for s, k in tt.items() if k == 2), next(s for s, k in tt.items() if k == 0)


def masuri(scor: dict, castig: dict) -> dict:
    """Pe fiecare lună judecată (cu scor și câștig la cel puțin 3 fonduri): corelația și locul 1 minus ultimul."""
    rez = {}
    for t, sc in scor.items():
        c = {s: castig[t][s] for s in sc if castig.get(t, {}).get(s) is not None}
        sc = {s: v for s, v in sc.items() if s in c}
        if len(sc) < 3:
            continue
        r = corelatie(sc, c)
        sus, jos = sus_jos(sc)
        rez[t] = (r, c[sus] - c[jos], sus, jos)
    return rez


def rezumat(valori: list) -> tuple:
    """(media, partea pe plus, câte); (None, None, 0) fără valori."""
    v = [x for x in valori if x is not None]
    if not v:
        return None, None, 0
    return sum(v) / len(v), sum(1 for x in v if x > 0) / len(v), len(v)


def verdict(m: dict) -> tuple:
    """(trece, motivele pe fiecare condiție) pe măsurile la 12 luni (`masuri`)."""
    r, _, _ = rezumat([x[0] for x in m.values()])
    d, plus, _ = rezumat([x[1] for x in m.values()])
    c1 = r is not None and r >= PRAG_CORELATIE
    c2 = d is not None and d > 0 and plus >= PRAG_PLUS
    jum = []
    for a, b in JUMATATI:
        mm = [x for t, x in m.items() if a <= t <= b]
        rj, _, _ = rezumat([x[0] for x in mm])
        dj, _, _ = rezumat([x[1] for x in mm])
        jum.append(rj is not None and rj > 0 and dj is not None and dj > 0)
    c3 = all(jum)
    return c1 and c2 and c3, (c1, c2, c3)


def strategie(scor: dict, castig: dict, luni: list) -> dict:
    """„Ții fondul de pe locul 1, schimbi o dată pe an” față de „ții toate în părți egale”, pe fiecare din cele 12 luni de
    pornire: (randamentul pe an al fiecăreia, câți ani). `castig`: câștigul net pe 12 luni."""
    rez = {}
    for o in range(12):
        ani = [t for t in luni[o::12] if t in scor and all(castig.get(t, {}).get(s) is not None for s in scor[t])]
        if not ani:
            continue
        unu = toate = 1.0
        for t in ani:
            sus, _ = sus_jos(scor[t])
            unu *= 1 + castig[t][sus]
            toate *= 1 + sum(castig[t][s] for s in scor[t]) / len(scor[t])
        n = len(ani)
        rez[luni[o]] = (unu ** (1 / n) - 1, toate ** (1 / n) - 1, n)
    return rez


def incarca() -> dict:
    """Datele de pe disc: P/VUAN lunar, seriile cu dividende, profilurile de cost, cursul euro, ultima zi cu preț."""
    from mymoneylab import costuri, curs_bnr, dividende_bvb, fundamental_scor, fundamentale_mf, univers
    plati = dividende_bvb.incarca()
    tt = {t.simbol: t for t in univers.incarca()}
    prof = costuri.incarca_profiluri()
    bnr = curs_bnr.incarca()
    rr, serii = {}, {}
    for s in FONDURI:
        pp = fundamental_scor.preturi(s)
        r36 = json.loads((FUNDAMENTALE / f"{s}.json").read_text(encoding="utf-8"))["randuri"]["36"]
        rr[s] = rapoarte(pp, r36["vuan_lunar"])
        pl = plati.get(s, []) + plati.get(fundamentale_mf.VECHI.get(s, ""), [])
        serii[s] = serie_cu_dividende(pp, [(p.data_ex.isoformat(), dividende_bvb.net(p)) for p in pl])
    return {"rapoarte": rr, "serii": serii, "profiluri": {s: prof[univers.profil(tt[s])] for s in FONDURI},
            "curs": lambda z: bnr.curs("EUR", z, curs_bnr.IN_ZIUA).valoare,
            "azi": min(serii[s][-1].data for s in FONDURI)}


def calculeaza(d: dict) -> dict:
    """Scorurile și câștigurile pe fiecare lună, apoi măsurile pe fiecare orizont și pe fiecare componentă."""
    toate = sorted({t for r in d["rapoarte"].values() for t in r})
    scor = {t: sc for t in toate if (sc := scoruri_la(d["rapoarte"], t))}
    luni = sorted(scor)
    castig = {h: {} for h in ORIZONTURI}
    for t in luni:
        z = ultima_zi(t)
        for h in ORIZONTURI:
            castig[h][t] = {s: net(d["serii"][s], d["profiluri"][s], z, h, d["curs"](z), d["azi"]) for s in scor[t]}
    rez = {"luni": luni, "scor": scor, "castig": castig}
    for h in ORIZONTURI:
        for nume, k in (("scor", 0), ("grup", 1), ("istorie", 2)):
            rez[(h, nume)] = masuri({t: {s: v[k] for s, v in sc.items()} for t, sc in scor.items()}, castig[h])
    rez["strategie"] = strategie({t: {s: v[0] for s, v in sc.items()} for t, sc in scor.items()}, castig[12], luni)
    return rez


def _pc(x) -> str:
    return "—" if x is None else f"{x * 100:+.2f}%".replace(".", ",").replace("-", "−")


def _n(x) -> str:
    return "—" if x is None else f"{x:+.3f}".replace(".", ",").replace("-", "−")


def raport(rez: dict) -> list:
    linii = []
    for h in ORIZONTURI:
        for nume in ("scor", "grup", "istorie"):
            m = rez[(h, nume)]
            if not m:
                continue
            r, rp, n = rezumat([x[0] for x in m.values()])
            dd, dp, _ = rezumat([x[1] for x in m.values()])
            linii.append(f"{h} luni, {nume}: {n} luni ({min(m)} – {max(m)}); corelația medie {_n(r)}, pe plus în "
                         f"{_pc(rp)[1:]} din luni; locul 1 minus ultimul {_pc(dd)} în medie, pe plus în {_pc(dp)[1:]}")
            if h == 12 and nume == "scor":
                for a, b in JUMATATI:
                    mm = [x for t, x in m.items() if a <= t <= b]
                    rj, _, nj = rezumat([x[0] for x in mm])
                    dj, _, _ = rezumat([x[1] for x in mm])
                    linii.append(f"  jumătatea {a} – {b}: {nj} luni; corelația {_n(rj)}, locul 1 minus ultimul {_pc(dj)}")
    trece, cc = verdict(rez[(12, "scor")])
    linii.append(f"verdict: {'TRECE' if trece else 'NU TRECE'} (condițiile 1, 2, 3: {cc})")
    st = rez["strategie"]
    if st:
        dif = [a - b for a, b, _ in st.values()]
        linii.append(f"strategia, pe {len(st)} luni de pornire: locul 1 {_pc(statistics.mean(a for a, _, _ in st.values()))} "
                     f"pe an, toate cinci {_pc(statistics.mean(b for _, b, _ in st.values()))}; diferența medie "
                     f"{_pc(statistics.mean(dif))}, cea mai proastă {_pc(min(dif))}")
        for o, (a, b, n) in st.items():
            linii.append(f"  pornire {o}: {n} ani; locul 1 {_pc(a)}, toate {_pc(b)}")
    m = rez[(12, "scor")]
    from collections import Counter
    linii.append("locul 1 la 12 luni, de câte ori: " + ", ".join(f"{s} {k}" for s, k in Counter(x[2] for x in m.values()).most_common()))
    linii.append("ultimul loc: " + ", ".join(f"{s} {k}" for s, k in Counter(x[3] for x in m.values()).most_common()))
    return linii


def main(argv) -> int:
    rez = calculeaza(incarca())
    print("\n".join(raport(rez)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
