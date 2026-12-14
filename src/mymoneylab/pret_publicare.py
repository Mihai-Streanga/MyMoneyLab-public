"""Ce face prețul înainte și după publicarea rezultatelor (cererea autorului, 18.11.2026: „să analizăm ce se întâmplă
înainte și după publicări, sau poate în momentul publicării indică ce urmează”). Planul, comis înaintea codului:
`docs/Jurnal-forecast.md`, „Planul forecastului P9”, paragraful „Ce face prețul înainte și după publicare”.

**Ce înseamnă.** Pentru fiecare publicare: cât a mers prețul în cele 5 ședințe dinainte, apoi cât a mers după, la 1, 5 și
20 de ședințe, fiecare și față de piață. Despărțite după cum profitul a crescut sau nu față de anul trecut. **Numai
numărat și arătat**: nicio regulă nu se caută pe cifrele acestea (deciziile închise (private), „Probele închise”).

**Ferestrele.** `ref` = ultima ședință a cărei închidere e sigur înaintea publicării; `+1` = prima ședință deschisă
în întregime după publicare; `+k` = a k-a ședință de la ea (`+1` inclusiv). Cu ora știută (din adresa fișierului bvb.ro,
`AAAALLZZhhmmss`): dimineața, înainte de 10:00 → ref = ședința de ieri, +1 = ședința zilei; în ședință (10:00–17:45) →
ref = ședința de ieri, +1 = ședința de mâine (ziua publicării, pe jumătate reacționată, intră în +1 ca drum); seara,
de la 17:45 → ref = ședința zilei, +1 = ședința de mâine. Fără oră (publicările trecute): ca „în ședință”. „Înainte” =
de la închiderea cu 5 ședințe înaintea ref până la ref. Ședințele sunt ale titlului (zilele cu tranzacții).

**Prețul**: închiderea cu dividendele brute reinvestite (`tehnic.serie(...).tr`). **Piața**: TVBETETF, fondul pe BET,
la fel (singura serie de piață zilnică până azi; `bet-indici.json` se oprește la sfârșitul lunii trecute). „Față de
piață” = randamentul titlului − randamentul TVBETETF pe aceleași zile (ultima ședință a fondului la sau înainte de zi).

**Publicările trecute**: rapoartele anuale (`publicare.json`, profitul din `fundamentale.json`, anul față de anul
dinainte) și semestriale (`fundamentale-semestru.json`), anii 2017–2025. **Publicările P9**: `p9-rezultate.csv`, cu
șansa regulii din `p9-aplicat-dupa.jsonl` (aplicat după) sau din jurnal (scris înainte).

**Ce nu acoperă:** la rapoartele anuale, ziua e a raportului anual (aprilie, de obicei), nu a rezultatelor preliminare
(februarie), care aduc de fapt vestea: reacția anuală e deci mai mult zgomot; profitul trecut e cel individual, nu al
grupului; ora publicărilor trecute nu se știe; o ședință fără tranzacții nu se numără.

`py -m mymoneylab.pret_publicare`: tabelele, pe istoric și pe publicările P9.
"""
import bisect
import csv
import json
import re
import statistics
import sys
from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path

from mymoneylab import istoric_actiuni, tehnic

RADACINA = Path(__file__).resolve().parents[2]
BVB = RADACINA / "date" / "piata" / "bvb"
P9_REZULTATE = RADACINA / "date" / "piata" / "rezultate" / "p9-rezultate.csv"
REZULTATE_LA_ZI = RADACINA / "date" / "piata" / "rezultate" / "rezultate-la-zi.csv"
DUPA_JSONL = RADACINA / "date" / "jurnal" / "p9-aplicat-dupa.jsonl"
JURNAL = RADACINA / "date" / "jurnal" / "forecast.jsonl"
PIATA = "TVBETETF"
INAINTE = 5
DUPA = (1, 5, 20)
DESCHIDERE, INCHIDERE = time(10, 0), time(17, 45)
ANI = range(2017, 2026)
MARJA_ZILE = 7          # ref și +1 la cel mult atâtea zile calendaristice de publicare; altfel titlul n-a tranzacționat
_ORA = re.compile(r"_(\d{14})_")


@dataclass(frozen=True)
class Publicare:
    simbol: str
    zi: date
    ora: time | None
    raport: str                 # „anual 2019”, „S1 2019”, „9L 2026”
    crescut: bool
    cresterea: float | None     # (acum − trecut) / trecut; None când anul trecut a fost pierdere sau zero
    p: float | None = None      # șansa regulii P9, unde există


def moment(sursa: str) -> datetime | None:
    """Ora publicării din adresa fișierului bvb.ro (`SIMBOL_AAAALLZZhhmmss_…`); None dacă adresa n-o are."""
    m = _ORA.search(sursa or "")
    return datetime.strptime(m.group(1), "%Y%m%d%H%M%S") if m else None


def ferestre(zile: list, zi: date, ora: time | None) -> tuple[int, int] | None:
    """(ref, +1), indici în `zile` (capul modulului); None dacă una lipsește sau e la peste MARJA_ZILE de publicare."""
    if ora is not None and ora >= INCHIDERE:
        ref = bisect.bisect_right(zile, zi) - 1          # ședința zilei, dacă a fost
    else:
        ref = bisect.bisect_left(zile, zi) - 1           # ședința de ieri
    if ora is not None and ora < DESCHIDERE:
        unu = bisect.bisect_left(zile, zi)               # ședința zilei
    else:
        unu = bisect.bisect_right(zile, zi)              # ședința de mâine
    if ref < 0 or unu >= len(zile) or (zi - zile[ref]).days > MARJA_ZILE or (zile[unu] - zi).days > MARJA_ZILE:
        return None
    return ref, unu


def _la(zile: list, x: list, zi: date) -> float | None:
    k = bisect.bisect_right(zile, zi) - 1
    return x[k] if k >= 0 else None


def miscari(zile: list, x: list, ref: int, unu: int, piata: tuple[list, list] | None = None) -> dict:
    """{"inainte": r, 1: r, 5: r, 20: r}: randamentul titlului (sau, cu `piata`, titlul − piața); None unde lipsesc
    ședințele."""
    def r(a: int, b: int) -> float | None:
        if a < 0 or b >= len(x):
            return None
        v = x[b] / x[a] - 1
        if piata is not None:
            pa, pb = _la(*piata, zile[a]), _la(*piata, zile[b])
            if pa is None or pb is None:
                return None
            v -= pb / pa - 1
        return v
    rez = {"inainte": r(ref - INAINTE, ref)}
    for k in DUPA:
        rez[k] = r(ref, unu + k - 1)
    return rez


def _cresterea(acum: float, trecut: float) -> float | None:
    return (acum - trecut) / trecut if trecut > 0 else None


def istoric(ani=ANI, bvb=BVB) -> list[Publicare]:
    """Publicările trecute: rapoartele anuale și semestriale cu ziua și cu profitul celor doi ani."""
    rez = []
    pub = json.loads((bvb / "publicare.json").read_text(encoding="utf-8"))["zile"]
    fund = json.loads((bvb / "fundamentale.json").read_text(encoding="utf-8"))["cifre"]
    profit = {(c["simbol"], c["an"]): float(c["profit"]) for c in fund if c.get("profit") not in (None, "")}
    for (s, an), v in sorted(profit.items()):
        z = pub.get(s, {}).get(str(an))
        if an in ani and z and (s, an - 1) in profit:
            t = profit[(s, an - 1)]
            rez.append(Publicare(s, date.fromisoformat(z["zi"]), None, f"anual {an}", v > t, _cresterea(v, t)))
    sem = json.loads((bvb / "fundamentale-semestru.json").read_text(encoding="utf-8"))
    for c in sem["semestre"]:
        s, an = c["simbol"], c["an"]
        z = sem["zile"].get(s, {}).get(str(an))
        if an in ani and z and c.get("profit_s1") not in (None, "") and c.get("profit_s1_anul_trecut") not in (None, ""):
            v, t = float(c["profit_s1"]), float(c["profit_s1_anul_trecut"])
            rez.append(Publicare(s, date.fromisoformat(z["zi"]), None, f"S1 {an}", v > t, _cresterea(v, t)))
    return rez


def _sanse() -> dict:
    """simbol → șansa regulii `s1_persistenta`: din jurnal (scrisă înainte) sau din `p9-aplicat-dupa.jsonl`."""
    rez = {}
    for cale in (DUPA_JSONL, JURNAL):
        if cale.exists():
            for rand in cale.read_text(encoding="utf-8").splitlines():
                x = json.loads(rand) if rand.strip() else {}
                if x.get("eveniment") == "P9" and x.get("regula") == "s1_persistenta":
                    rez[x["simbol"]] = float(x["p"])
    return rez


def p9(cale=P9_REZULTATE, la_zi=REZULTATE_LA_ZI) -> list[Publicare]:
    """Publicările pe 9 luni 2026 transcrise în `p9-rezultate.csv`, cu ora din adresa sursei (sau, când sursa trimite
    la `rezultate-la-zi.csv`, din adresa de acolo)."""
    with open(la_zi, newline="", encoding="utf-8") as f:
        adrese = {r["simbol"]: r["sursa"] for r in csv.DictReader(f) if r["sfarsit"] == "2026-09-30"}
    sanse, rez = _sanse(), []
    with open(cale, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            m = moment(r["sursa"]) or moment(adrese.get(r["simbol"], ""))
            zi = date.fromisoformat(r["publicat"])
            if m is not None and m.date() != zi:
                raise ValueError(f"{r['simbol']}: ziua din adresă {m.date()} ≠ publicat {zi}")
            v, t = float(r["profit_9l"]), float(r["profit_9l_an_trecut"])
            rez.append(Publicare(r["simbol"], zi, m.time() if m else None, "9L 2026", v > t, _cresterea(v, t),
                                 sanse.get(r["simbol"])))
    return rez


def masoara(publicari: list[Publicare], dosar=istoric_actiuni.DOSAR) -> list[tuple[Publicare, dict, dict]]:
    """(publicarea, mișcările titlului, mișcările față de piață); fără titlurile fără istoric sau ferestre."""
    pz = tehnic.serie(PIATA, dosar)
    piata, serii, rez = (pz.zile, pz.tr), {}, []
    for pb in publicari:
        if pb.simbol not in serii:
            serii[pb.simbol] = tehnic.serie(pb.simbol, dosar) if (Path(dosar) / f"{pb.simbol}.csv").exists() else None
        s = serii[pb.simbol]
        f = ferestre(s.zile, pb.zi, pb.ora) if s and s.zile else None
        if f is None:
            continue
        rez.append((pb, miscari(s.zile, s.tr, *f), miscari(s.zile, s.tr, *f, piata=piata)))
    return rez


def treapta(c: float | None, crescut: bool) -> str:
    """Treptele regulii P9, pe creșterea profitului (aceleași praguri, doar pentru împărțire)."""
    if c is None:
        return "anul trecut pierdere, mai bine" if crescut else "anul trecut pierdere, mai rău"
    return ("≥ +10%" if c >= 0.10 else "0 … +10%" if c >= 0 else "−10% … 0" if c > -0.10 else "≤ −10%")


def rezumat(valori: list) -> tuple[int, float, float, float] | None:
    """(câte, mediana, media, partea peste zero) pe valorile care nu sunt None."""
    v = [x for x in valori if x is not None]
    if not v:
        return None
    return len(v), statistics.median(v), statistics.fmean(v), sum(x > 0 for x in v) / len(v)


def _pr(x: float | None) -> str:
    return "—" if x is None else f"{x * 100:+.1f}%".replace(".", ",")


def tabel(masurate: list, grup, titlu: str) -> list[str]:
    """Rândurile tabelului: pe fiecare grup, la fiecare fereastră, câte · mediana · media · partea peste zero, față
    de piață."""
    grupuri = {}
    for pb, _, fp in masurate:
        grupuri.setdefault(grup(pb), []).append(fp)
    rr = [f"### {titlu}", "", "| grupul | fereastra | câte | mediana | media | peste zero |", "|---|---|---:|---:|---:|---:|"]
    for g in sorted(grupuri):
        for k in ("inainte", *DUPA):
            z = rezumat([m[k] for m in grupuri[g]])
            if z:
                n, med, mea, peste = z
                fer = "5 ședințe înainte" if k == "inainte" else f"+{k}"
                rr.append(f"| {g} | {fer} | {n} | {_pr(med)} | {_pr(mea)} | {round(peste * 100)}% |")
    return rr + [""]


def main(argv) -> int:
    ist = masoara(istoric())
    print(f"Publicări trecute măsurate: {len(ist)} (anuale {sum(p.raport.startswith('anual') for p, _, _ in ist)}, "
          f"semestriale {sum(p.raport.startswith('S1') for p, _, _ in ist)}); față de {PIATA}\n")
    for tip in ("S1", "anual"):
        sub = [x for x in ist if x[0].raport.startswith(tip)]
        print("\n".join(tabel(sub, lambda p: "a crescut" if p.crescut else "n-a crescut", f"{tip}: după profit")))
        print("\n".join(tabel(sub, lambda p: treapta(p.cresterea, p.crescut), f"{tip}: pe trepte")))
    print("### Publicările pe 9 luni 2026 (față de piață)\n")
    print("| firma | publicat | ora | șansa | a crescut | 5 înainte | +1 | +5 | +20 |\n|---|---|---|---:|---|---:|---:|---:|---:|")
    for pb, _, fp in sorted(masoara(p9()), key=lambda x: (x[0].zi, x[0].ora or time())):
        sansa = "—" if pb.p is None else f"{pb.p:.2f}".replace(".", ",")
        print(f"| {pb.simbol} | {pb.zi:%d.%m} | {pb.ora:%H:%M} | {sansa} | "
              f"{'da' if pb.crescut else 'nu'} | " + " | ".join(_pr(fp[k]) for k in ("inainte", *DUPA)) + " |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
