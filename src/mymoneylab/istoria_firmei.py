"""Istoria firmei: ce a urmat după fiecare fel de întâmplare (etapa G, pasul 1; observația autorului: „pe o companie
putem vedea de câte ori în trecut a crescut, a scăzut și în funcție de ce”).

**Pragurile, fixate înaintea codului**: un document de lucru privat, „Pasul 1: pragurile” (commitul `d910748`).
Pe fiecare din cele 33 de firme (BET-XT și GREEN, OIL, PTR, RRC) și pe fiecare fel de întâmplare (`FELURI`): câte cazuri,
în câte prețul (cu dividendele brute reinvestite) a fost mai sus după 20 și 60 de ședințe, mediana, în câte a fost peste
BET-TR și mediana diferenței. Alături, două repere: o zi oarecare a aceleiași firme și același fel pe toate cele 33.
Câte tabele arată o diferență mare (partea „mai sus” la cel puțin 20 de puncte de a zilei oarecare, cu cel puțin 5 cazuri)
și câte ar ieși din noroc (aceleași numere de cazuri în ședințe luate la întâmplare, de 1.000 de ori, sămânța 2026).

**Numai informație**: fără puncte, fără culori, nimic în jurnal (un document de lucru privat, „Probele închise”).

Calculul pe toate firmele durează (seriile și simularea); se face o dată și se scrie în `REZULTAT`, iar fișa îl citește.

  py -m mymoneylab.istoria_firmei --scrie      refă fișierul
  py -m mymoneylab.istoria_firmei [SIMBOL]     tabelul unei firme (din fișier), sau numărătoarea pe toate

**Ce nu acoperă**: firmele ieșite de pe bursă lipsesc; cazurile din aceleași zile nu sunt independente, iar simularea le
tratează ca și cum ar fi; profitul e al companiei singure; ziua dividendului e ziua raportului anual (propunerea poate veni
mai devreme sau mai târziu); un dividend lipsă din arhiva bvb.ro iese „oprit”; BET-TR are dividendele brute, ca prețul.
"""
import bisect
import json
import random
import statistics
import sys
from datetime import date
from pathlib import Path

from mymoneylab import dividende_bvb, indici_bvb, istoric_actiuni, numar_actiuni, pret_publicare, tehnic

RADACINA = Path(__file__).resolve().parents[2]
BVB = RADACINA / "date" / "piata" / "bvb"
REZULTAT = BVB / "istoria-firmei.json"
PLANUL = "un document de lucru privat, „Pasul 1: pragurile” (d910748)"

ORIZONTURI = (20, 60)               # ședințe: o lună, trei luni de bursă
MIN_CAZURI = 5                      # sub atâtea, „prea puține”, fără procente
DIFERENTA_MARE = 0.20               # 20 de puncte procentuale față de ziua oarecare
LUNA, PRAG_LUNA = 20, 0.10          # o lună de bursă cu prețul cu cel puțin 10% mai jos / mai sus
BANDA = 1.1                         # dividendul: banda „egal” a aplicației (`pagina.BANDA`): ≥ 1,1 mărit, ≤ 1/1,1 tăiat
ANI_DIV = range(2017, 2026)         # dividendul pe anul N față de N−1
ULTIMUL_AN_OPRIT = 2024             # plățile pe 2025 pot fi încă necitite
ANI_EX = range(2017, 2027)          # zilele ex-dividend
INCEPUT = date(2016, 11, 1)         # BET-TR zilnic, din buletinele lunare
RULARI, SAMANTA = 1000, 2026
IN_PLUS = ("GREEN", "OIL", "PTR", "RRC")
PIATA = "BET-TR"

PESTE, SUB = "rezultate peste anul trecut", "rezultate sub anul trecut"
MARIT, TAIAT, OPRIT = "dividend mărit", "dividend tăiat", "dividend oprit"
EX, CADERE, URCARE = "ziua ex-dividend", "o lună de cădere (−10%)", "o lună de urcare (+10%)"
FELURI = (PESTE, SUB, MARIT, TAIAT, OPRIT, EX, CADERE, URCARE)
OARECARE = "o zi oarecare"


def universul(cale=indici_bvb.COMPONENTA) -> list[str]:
    """Cele 33: componența BET-XT și `IN_PLUS`."""
    comp = json.loads(Path(cale).read_text(encoding="utf-8"))["indici"]["BET-XT"]
    return sorted(set(comp) | set(IN_PLUS))


def piata(cale=indici_bvb.ZILNIC) -> tuple[list, list]:
    """(zilele, valorile) BET-TR, în ordine."""
    v = json.loads(Path(cale).read_text(encoding="utf-8"))["indici"][PIATA]
    zz = sorted(v)
    return [date.fromisoformat(z) for z in zz], [float(v[z]) for z in zz]


def _la(pz: tuple, zi: date) -> float | None:
    """BET-TR la ultima zi a indicelui la sau înaintea lui `zi`; None înainte de prima sau după ultima zi."""
    zile, x = pz
    if not zile or zi > zile[-1]:
        return None
    k = bisect.bisect_right(zile, zi) - 1
    return x[k] if k >= 0 else None


def miscare(zile: list, tr: list, ref: int, unu: int, k: int, pz: tuple | None) -> tuple | None:
    """(randamentul, randamentul minus BET-TR sau None) de la ședința `ref` la a k-a ședință numărată de la `unu`."""
    i = unu + k - 1
    if ref < 0 or i >= len(tr):
        return None
    r = tr[i] / tr[ref] - 1
    a, b = (_la(pz, zile[ref]), _la(pz, zile[i])) if pz else (None, None)
    return r, (None if a is None or b is None else r - (b / a - 1))


def cazuri_rezultate(simbol: str, zile: list, publicari: list) -> list[tuple]:
    """(fel, ce, ref, unu) pe publicările din `pret_publicare.istoric()`, cu ferestrele lor."""
    rez = []
    for p in publicari:
        if p.simbol != simbol:
            continue
        f = pret_publicare.ferestre(zile, p.zi, None)
        if f and zile[f[0]] >= INCEPUT:
            rez.append((PESTE if p.crescut else SUB, p.raport, *f))
    return rez


def totaluri_dividend(plati: list, numere: dict, simbol: str) -> dict:
    """{an: dividendul total al anului, în lei} = suma plăților × numărul de acțiuni la ziua ex; un an cu numărul lipsă
    nu intră."""
    rez, lipsa = {}, set()
    for p in plati:
        n = numar_actiuni.la(numere, simbol, p.data_ex)
        if n is None:
            lipsa.add(p.an)
            continue
        rez[p.an] = rez.get(p.an, 0.0) + float(p.dividend) * float(n)
    return {a: v for a, v in rez.items() if a not in lipsa}


def felul_dividendului(acum: float | None, trecut: float | None, an: int) -> str | None:
    """MARIT, TAIAT, OPRIT sau None (în banda „egal”, fără dividend pe N−1, sau anul neacoperit)."""
    if not trecut:
        return None
    if acum is None:
        return OPRIT if an <= ULTIMUL_AN_OPRIT else None
    r = acum / trecut
    return MARIT if r >= BANDA else TAIAT if r <= 1 / BANDA else None


def cazuri_dividend(simbol: str, zile: list, plati: list, numere: dict, pub: dict, ani_platiti: set) -> list[tuple]:
    """Dividendul pe anul N față de N−1, la ziua raportului anual pe N; zilele ex."""
    rez = []
    tot = totaluri_dividend(plati, numere, simbol)
    for an in ANI_DIV:
        if an in ani_platiti and an not in tot:
            continue                                   # a plătit, dar numărul de acțiuni lipsește: nu se poate spune
        fel = felul_dividendului(tot.get(an), tot.get(an - 1), an)
        z = pub.get(simbol, {}).get(str(an))
        if fel and z:
            f = pret_publicare.ferestre(zile, date.fromisoformat(z["zi"]), None)
            if f and zile[f[0]] >= INCEPUT:
                rez.append((fel, f"anul {an}", *f))
    for p in plati:
        if p.data_ex.year in ANI_EX:
            ref = bisect.bisect_left(zile, p.data_ex) - 1
            if ref >= 0 and zile[ref] >= INCEPUT and (p.data_ex - zile[ref]).days <= pret_publicare.MARJA_ZILE:
                rez.append((EX, f"ex {p.data_ex:%d.%m.%Y}", ref, ref + 1))
    return rez


def cazuri_luna(zile: list, tr: list) -> list[tuple]:
    """Prima ședință cu prețul la cel puțin 10% sub / peste cel de acum 20 de ședințe; următorul caz de același fel,
    numai după alte 20 de ședințe."""
    rez, ultim = [], {CADERE: -LUNA, URCARE: -LUNA}
    for i in range(LUNA, len(tr)):
        if zile[i - LUNA] < INCEPUT:
            continue
        r = tr[i] / tr[i - LUNA] - 1
        fel = CADERE if r <= -PRAG_LUNA else URCARE if r >= PRAG_LUNA else None
        if fel and i - ultim[fel] >= LUNA:
            ultim[fel] = i
            rez.append((fel, f"{zile[i]:%d.%m.%Y}", i, i + 1))
    return rez


def masuri(valori: list) -> dict | None:
    """Pe (randament, față de BET) ale unor cazuri: câte, partea „mai sus”, mediana, câte cu BET, partea peste BET,
    mediana diferenței."""
    v = [x for x in valori if x is not None]
    if not v:
        return None
    d = [x[1] for x in v if x[1] is not None]
    return {"n": len(v), "sus": sum(x[0] > 0 for x in v) / len(v), "mediana": statistics.median(x[0] for x in v),
            "n_bet": len(d), "peste_bet": (sum(x > 0 for x in d) / len(d)) if d else None,
            "mediana_bet": statistics.median(d) if d else None}


def firma(simbol: str, pz: tuple, publicari: list, plati: dict, numere: dict, pub: dict,
          dosar=istoric_actiuni.DOSAR) -> dict | None:
    """{"cazuri": {fel: [(ce, ref)]}, "masuri": {fel: {k: măsuri}}, "sus_toate": {k: [bool pe fiecare ședință]}}."""
    if not (Path(dosar) / f"{simbol}.csv").exists():
        return None
    s = tehnic.serie(simbol, dosar, plati)
    if len(s.zile) < LUNA + max(ORIZONTURI):
        return None
    pl = plati.get(simbol, [])
    cazuri = (cazuri_rezultate(simbol, s.zile, publicari)
              + cazuri_dividend(simbol, s.zile, pl, numere, pub, {p.an for p in pl})
              + cazuri_luna(s.zile, s.tr))
    zi0 = bisect.bisect_left(s.zile, INCEPUT)
    toate = [(OARECARE, "", i, i + 1) for i in range(zi0, len(s.zile))]
    rez = {"cazuri": {}, "masuri": {}, "sus_toate": {}, "de_la": s.zile[zi0].isoformat(), "pana_la": s.zile[-1].isoformat()}
    for fel in FELURI + (OARECARE,):
        ale = [c for c in (cazuri if fel != OARECARE else toate) if c[0] == fel]
        if fel != OARECARE:
            rez["cazuri"][fel] = [(c[1], s.zile[c[2]].isoformat()) for c in ale]
        rez["masuri"][fel] = {k: masuri([miscare(s.zile, s.tr, c[2], c[3], k, pz) for c in ale]) for k in ORIZONTURI}
        rez["masuri"][fel]["valori"] = {k: [m for c in ale if (m := miscare(s.zile, s.tr, c[2], c[3], k, pz))]
                                        for k in ORIZONTURI} if fel != OARECARE else {}
    for k in ORIZONTURI:
        rez["sus_toate"][k] = [m[0] > 0 for c in toate if (m := miscare(s.zile, s.tr, c[2], c[3], k, None))]
    return rez


def mare(m: dict | None, reper: dict | None) -> bool:
    """Diferența mare (pragurile din plan): cel puțin 5 cazuri și partea „mai sus” la cel puțin 20 de puncte de reper."""
    return bool(m and reper and m["n"] >= MIN_CAZURI and abs(m["sus"] - reper["sus"]) >= DIFERENTA_MARE - 1e-12)


def noroc(firme: dict, rulari: int = RULARI, samanta: int = SAMANTA) -> dict:
    """{k: (câte tabele, câte cu diferență mare, câte de așteptat din noroc)}: pe fiecare firmă și fel cu cel puțin 5
    cazuri, de `rulari` ori, atâtea ședințe ale firmei luate la întâmplare (fără repetare), aceeași măsură."""
    rng = random.Random(samanta)
    rez = {}
    for k in ORIZONTURI:
        tabele = []
        for s in sorted(firme):
            f = firme[s]
            reper, sus = f["masuri"][OARECARE][k], f["sus_toate"][k]
            for fel in FELURI:
                m = f["masuri"][fel][k]
                if m and reper and m["n"] >= MIN_CAZURI and m["n"] <= len(sus):
                    tabele.append((m["n"], reper["sus"], sus, mare(m, reper)))
        sim = 0
        for _ in range(rulari):
            for n, rs, sus, _m in tabele:
                p = sum(rng.sample(sus, n)) / n
                sim += abs(p - rs) >= DIFERENTA_MARE - 1e-12
        rez[k] = (len(tabele), sum(t[3] for t in tabele), sim / rulari)
    return rez


def calculeaza(simboluri: list | None = None, dosar=istoric_actiuni.DOSAR, rulari: int = RULARI) -> dict:
    """Totul, pe cele 33 (sau pe `simboluri`): firmele, reperul „același fel pe toate” și numărătoarea norocului."""
    pz = piata()
    publicari = pret_publicare.istoric()
    plati = dividende_bvb.incarca()
    numere = numar_actiuni.incarca()
    pub = json.loads((BVB / "publicare.json").read_text(encoding="utf-8"))["zile"]
    firme = {}
    for s in simboluri or universul():
        f = firma(s, pz, publicari, plati, numere, pub, dosar)
        if f:
            firme[s] = f
    pe_toate = {fel: {k: masuri([v for f in firme.values() for v in f["masuri"][fel]["valori"][k]])
                      for k in ORIZONTURI} for fel in FELURI}
    pe_toate[OARECARE] = {k: None for k in ORIZONTURI}
    n = noroc(firme, rulari)
    return {"firme": firme, "pe_toate": pe_toate, "noroc": n, "lipsa": sorted(set(simboluri or universul()) - set(firme)),
            "piata_pana_la": pz[0][-1].isoformat()}


def scrie(rez: dict, cale=REZULTAT, azi: date | None = None) -> None:
    """Fișierul citit de fișă: fără listele mari (valorile și „mai sus” pe fiecare ședință)."""
    firme = {s: {"cazuri": f["cazuri"], "de_la": f["de_la"], "pana_la": f["pana_la"],
                 "masuri": {fel: {str(k): v for k, v in m.items() if k != "valori"} for fel, m in f["masuri"].items()}}
             for s, f in rez["firme"].items()}
    d = {"planul": PLANUL, "scris": (azi or date.today()).isoformat(), "piata": PIATA,
         "piata_pana_la": rez["piata_pana_la"], "rulari": RULARI, "samanta": SAMANTA, "lipsa": rez["lipsa"],
         "noroc": {str(k): list(v) for k, v in rez["noroc"].items()},
         "pe_toate": {fel: {str(k): v for k, v in m.items()} for fel, m in rez["pe_toate"].items()}, "firme": firme}
    Path(cale).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def citeste(cale=REZULTAT) -> dict | None:
    p = Path(cale)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _pc(x) -> str:
    return "—" if x is None else f"{x * 100:.0f}%"


def _r(x) -> str:
    return "—" if x is None else f"{x * 100:+.1f}%".replace(".", ",").replace("-", "−")


def randuri(d: dict, simbol: str) -> list[tuple]:
    """(felul, k, câte, „mai sus”, mediana, peste BET, mediana față de BET, „mai sus” pe toate 33, diferență mare) pe
    fiecare fel și orizont; „prea puține” sub `MIN_CAZURI`."""
    f = d["firme"].get(simbol)
    if f is None:
        return []
    rez = []
    for fel in (OARECARE,) + FELURI:
        for k in ORIZONTURI:
            m, rp = f["masuri"][fel][str(k)], f["masuri"][OARECARE][str(k)]
            t = d["pe_toate"].get(fel, {}).get(str(k))
            n = m["n"] if m else 0
            if n < MIN_CAZURI and fel != OARECARE:
                rez.append((fel, k, n, None, None, None, None, t["sus"] if t else None, False))
            else:
                rez.append((fel, k, n, m["sus"], m["mediana"], m["peste_bet"], m["mediana_bet"],
                            t["sus"] if t else None, fel != OARECARE and mare(m, rp)))
    return rez


def text_firma(d: dict, simbol: str) -> str:
    rr = randuri(d, simbol)
    if not rr:
        return f"{simbol}: fără istoric în {REZULTAT.name}"
    out = [f"{simbol}: ce a urmat, pe istoria firmei ({d['firme'][simbol]['de_la']} – {d['firme'][simbol]['pana_la']})",
           "felul | ședințe | cazuri | mai sus | mediana | peste BET | față de BET | mai sus, pe toate 33"]
    for fel, k, n, sus, med, pb, mb, t, mr in rr:
        out.append(f"{fel} | {k} | {n} | " + (" | ".join((_pc(sus), _r(med), _pc(pb), _r(mb))) if sus is not None
                                              else "prea puține | | |") + f" | {_pc(t)}" + (" ← diferență mare" if mr else ""))
    return "\n".join(out)


def text_noroc(d: dict) -> str:
    return "; ".join(f"la {k} ședințe, din {n} tabele, {m} arată o diferență mare; din noroc, de așteptat ~{e:.0f}"
                     for k, (n, m, e) in d["noroc"].items())


def main(argv) -> int:
    if "--scrie" in argv:
        rez = calculeaza()
        scrie(rez)
        d = citeste()
        print(f"scris {REZULTAT.relative_to(RADACINA)}: {len(d['firme'])} firme; lipsă: {', '.join(d['lipsa']) or 'niciuna'}")
        print(text_noroc(d))
        return 0
    d = citeste()
    if d is None:
        print(f"lipsește {REZULTAT}: py -m mymoneylab.istoria_firmei --scrie")
        return 1
    sim = [a.upper() for a in argv if not a.startswith("-")]
    print(text_firma(d, sim[0]) if sim else text_noroc(d))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
