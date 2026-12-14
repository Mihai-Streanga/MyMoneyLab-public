"""Jurnalul forecasturilor și reperul naiv (pasul 2 al planului v2; planul și rezultatul: `docs/Jurnal-forecast.md`).

**Ce înseamnă.** Un forecast valorează ceva numai dacă a fost scris înainte de rezultat și n-a mai fost atins după.
Jurnalul o păstrează cu ziua ei și cu versiunea regulii; reperul naiv („spun mereu cât de des s-a întâmplat până
acum”) e ghicirea cu care se compară orice regulă.

**Evenimentele**, pe un titlu, la ziua Z: `E6` — câștigul net pe 6 luni > cel al lui TVBETETF; `E12` — câștigul net
pe 12 luni > 20%. Cumpărarea la închiderea primei zile cu preț de după Z, vânzarea la închiderea ultimei zile cu preț
până la Z + orizontul (`rezultat`); netul: `tinta_actiuni.castig_net` (15.000 de lei, comisioanele, impozitul după
vechime, cursul euro din Z), pe prețul cu dividendele nete reinvestite.
**Titlurile cumpărabile la Z** (`cumparabile`): acțiunile din univers (fără FP) cu ziua care acoperă 15.000 de lei
în cel puțin `PRAG` din zilele de bursă ale ultimilor 2 ani până la Z.
**Reperul naiv** (`reper`): la Z, frecvența evenimentului pe perechile (titlu cumpărabil, sfârșit de lună Z′)
încheiate până la Z (vânzarea ≤ Z), din tot istoricul; aceeași pentru toate titlurile. Varianta pe titlu
(`reper_pe_titlu`) se arată alături.
**Scorul** (`brier`): media lui (p − rezultat)²; câștigul Brier = 1 − Brier / Brier reper.
**Jurnalul** (`FISIER`, JSON pe rânduri): numai se adaugă (`adauga`; testul `test_jurnal_numai_creste` îl compară cu
ultimul commit). Rezultatele nu se scriu în el: se calculează din prețuri.

**Ce nu acoperă:** acțiunile delistate; spread-ul; perioadele vecine se suprapun, deci perechile nu sunt independente.

`py -m mymoneylab.jurnal_forecast`: reperul de azi și Brier-ul reperului pe anii de judecată; `--arata`: forecasturile
de azi, fără scriere; `--scrie`: le adaugă în jurnal (reperul și regula „ponderi egale”, `REGULA`). Locurile în
grup F1, F4, T4, F5 se scriu alături, cu `py -m mymoneylab.pagina --locuri-grup --scrie` (`jurnal_grup`).
"""
import json
import sys
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from mymoneylab.trend_actiuni import _luni_inapoi

FISIER = Path(__file__).resolve().parents[2] / "date" / "jurnal" / "forecast.jsonl"
# Lângă jurnal, tot numai cu adăugare: pe fiecare (zi, titlu) al regulii, semnele, rangurile și treimea, ca pagina să
# arate de unde vine probabilitatea fără să refacă tot calculul.
DETALII = FISIER.with_name("forecast-detalii.jsonl")
FOND = "TVBETETF"
EVENIMENTE = {"E6": 6, "E12": 12}          # evenimentul → orizontul, în luni
# Forecasturile pe rezultatele firmelor (pagina „Analize”, F2): se judecă din rapoarte, nu din prețuri
# (`forecast_rezultate.py`); stau în același jurnal, cu aceeași regulă „numai se adaugă”.
EVENIMENTE_REZULTATE = {"P9": "profitul pe 9 luni 2026 peste cel pe 9 luni 2025"}
# Semnalele fără probabilitate (p = 1: afirmația): se judecă pe partea cazurilor față de reper (`conducerea_c1.judeca`).
EVENIMENTE_SEMNAL = {"C1": "peste BET-TR la 60 de ședințe, după o lună cu cumpărări nete ale conducerii"}
PRAG_E12 = 0.20
PRAG = 0.9                                  # partea din zile care trebuie să acopere suma
SUMA = Decimal(15000)
ANI_LICHIDITATE = 2
PROASPAT = 10                               # zile: cumpărarea după Z, cel mult atât de departe


@dataclass(frozen=True)
class Forecast:
    scris: str              # ziua Z, AAAA-LL-ZZ
    date_pana_la: str       # ultima zi de date folosită
    simbol: str
    eveniment: str          # „E6”, „E12”
    p: str                  # probabilitatea, ca text zecimal
    regula: str             # numele regulii („reper_naiv”, …)
    versiune: str


def citeste(cale=FISIER) -> list[Forecast]:
    p = Path(cale)
    if not p.exists():
        return []
    return [Forecast(**json.loads(x)) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def adauga(noi: list[Forecast], cale=FISIER) -> int:
    """Adaugă la sfârșitul jurnalului; un forecast cu aceeași (zi, titlu, eveniment, regulă, versiune) oprește."""
    vechi = {(x.scris, x.simbol, x.eveniment, x.regula, x.versiune) for x in citeste(cale)}
    for x in noi:
        if x.eveniment not in EVENIMENTE | EVENIMENTE_REZULTATE | EVENIMENTE_SEMNAL or not 0 <= Decimal(x.p) <= 1:
            raise ValueError(f"forecast greșit: {x}")
        k = (x.scris, x.simbol, x.eveniment, x.regula, x.versiune)
        if k in vechi:
            raise ValueError(f"forecastul există deja: {k}")
        vechi.add(k)
    Path(cale).parent.mkdir(parents=True, exist_ok=True)
    with open(cale, "a", encoding="utf-8", newline="\n") as f:
        for x in noi:
            f.write(json.dumps(asdict(x), ensure_ascii=False) + "\n")
    return len(noi)


def _dupa(zz: list, z: date):
    return next((x for x in zz if x.data > z and x.inchidere_ajustata), None)


def _pana_la(zz: list, z: date):
    rez = None
    for x in zz:
        if x.data > z:
            break
        if x.inchidere_ajustata:
            rez = x
    return rez


def net(serie: list, profil, z: date, luni: int, curs: Decimal, azi: date) -> float | None:
    """Câștigul net pe `luni` de la Z (definiția din capul modulului); None dacă orizontul nu s-a încheiat până la
    `azi` sau dacă titlul n-are preț curând după Z."""
    from mymoneylab.tinta_actiuni import castig_net
    sf = _luni_inapoi(z, -luni)
    if sf > azi:
        return None
    a, b = _dupa(serie, z), _pana_la(serie, sf)
    if a is None or b is None or (a.data - z).days > PROASPAT or b.data <= a.data:
        return None
    return castig_net(profil, a.inchidere_ajustata, b.inchidere_ajustata, (b.data - a.data).days, curs, SUMA)


def rezultat(serii: dict, profiluri: dict, simbol: str, z: date, eveniment: str, curs: Decimal,
             azi: date) -> bool | None:
    luni = EVENIMENTE[eveniment]
    x = net(serii[simbol], profiluri[simbol], z, luni, curs, azi)
    if x is None:
        return None
    if eveniment == "E12":
        return x > PRAG_E12
    f = net(serii[FOND], profiluri[FOND], z, luni, curs, azi)
    return None if f is None else x > f


def cumparabile(serii_brute: dict, comisioane: dict, piata: list, z: date) -> list[str]:
    """Titlurile cu ziua care acoperă `SUMA` în cel puțin `PRAG` din zilele de bursă ale ultimilor
    `ANI_LICHIDITATE` ani până la Z (`piata`: toate zilele de bursă, crescătoare)."""
    from mymoneylab.lichiditate_actiuni import _ani_inapoi, masoara
    de_la = _ani_inapoi(z, ANI_LICHIDITATE)
    fer = [d for d in piata if de_la < d <= z]
    if not fer:
        return []
    rez = []
    for s, zz in serii_brute.items():
        if not zz or zz[0].data > fer[0]:
            continue                     # listat în fereastră: fără 2 ani de istoric
        m = masoara(s, "", [x for x in zz if x.data <= z], fer, comisioane[s], (SUMA,))
        if m.zile_bursa and m.acoperite[SUMA] >= PRAG * m.zile_bursa:
            rez.append(s)
    return rez


def sfarsituri_de_luna(de_la: date, pana_la: date) -> list[date]:
    import calendar
    rez, an, luna = [], de_la.year, de_la.month
    while True:
        z = date(an, luna, calendar.monthrange(an, luna)[1])
        if z > pana_la:
            return rez
        if z >= de_la:
            rez.append(z)
        an, luna = (an + 1, 1) if luna == 12 else (an, luna + 1)


def perechi(serii: dict, serii_brute: dict, profiluri: dict, comisioane: dict, curs, azi: date,
            luni_z: list[date], liste: dict | None = None) -> dict:
    """(eveniment, simbol, Z′) → rezultat, pe toate sfârșiturile de lună și titlurile cumpărabile atunci, cu orizontul
    încheiat până la `azi`. `curs`: ziua → cursul euro. `liste`, dacă e dat, primește Z′ → titlurile cumpărabile."""
    piata = sorted({x.data for zz in serii_brute.values() for x in zz})
    actiuni = {s: zz for s, zz in serii_brute.items() if s != FOND}
    rez = {}
    for z in luni_z:
        cc = cumparabile(actiuni, comisioane, piata, z)
        if liste is not None:
            liste[z] = cc
        for ev in EVENIMENTE:
            for s in cc:
                r = rezultat(serii, profiluri, s, z, ev, curs(z), azi)
                if r is not None:
                    rez[(ev, s, z)] = r
    return rez


def reper(rezultate: dict, eveniment: str, z: date) -> tuple[float | None, int]:
    """(frecvența, câte perechi) pe perechile evenimentului încheiate până la Z (vânzarea ≤ Z)."""
    luni = EVENIMENTE[eveniment]
    rr = [r for (ev, _, z0), r in rezultate.items() if ev == eveniment and _luni_inapoi(z0, -luni) <= z]
    return (sum(rr) / len(rr) if rr else None), len(rr)


def reper_pe_titlu(rezultate: dict, eveniment: str, simbol: str, z: date, minim: int = 12) -> float | None:
    """Frecvența pe titlu, din cel puțin `minim` perechi încheiate până la Z; altfel None."""
    luni = EVENIMENTE[eveniment]
    rr = [r for (ev, s, z0), r in rezultate.items()
          if ev == eveniment and s == simbol and _luni_inapoi(z0, -luni) <= z]
    return sum(rr) / len(rr) if len(rr) >= minim else None


def brier(perechi_p: list[tuple[float, bool]]) -> float | None:
    """Media lui (p − rezultat)², rezultat 1 sau 0."""
    return sum((p - (1 if r else 0)) ** 2 for p, r in perechi_p) / len(perechi_p) if perechi_p else None


def castig_brier(b: float, b_reper: float) -> float:
    return 1 - b / b_reper


# --- Regula „ponderi egale”, versiunea 1 (planul: `docs/Jurnal-forecast.md`, „Planul regulii «ponderi egale»”).
# Exercițiu, netestat: Brier-ul ei pe anii de judecată e proba pasului 4, nu se calculează aici.

REGULA, VERSIUNE = "ponderi_egale", "1"
# Formulele, în cuvinte: le arată fișa acțiunii și le citește manualul.
LEGENDA = (
    "Reperul naiv = cât de des s-a întâmplat evenimentul pe toate titlurile cumpărabile, la toate sfârșiturile de "
    "lună din istoric, numărând numai perechile încheiate până în ziua scrierii; aceeași cifră pentru toate titlurile.",
    "Ponderi egale: scorul = ½ × valoarea + ½ × căderea; valoarea = media rangurilor lui E/P (profitul pe 12 luni / "
    "capitalizarea) și B/P (averea netă / capitalizarea); căderea = rangul lui 1 − prețul de azi / prețul de acum 12 "
    "luni; rangul = 0 la cel mai mic, 1 la cel mai mare, între titlurile cumpărabile cu toate trei cifrele.",
    "Treimea = locul scorului între titlurile cumpărabile din aceeași zi: de jos, de mijloc, de sus; probabilitatea "
    "regulii = cât de des s-a întâmplat evenimentul la titlurile din aceeași treime, la sfârșiturile de lună din "
    "istoric, numai pe perechile încheiate; sub 30 de perechi, reperul.",
)
MIN_TREIME = 30                              # perechi încheiate într-o treime; mai puține: reperul


@dataclass(frozen=True)
class Semne:
    ep: Decimal | None                       # profitul pe 12 luni / capitalizarea
    bp: Decimal | None                       # averea netă / capitalizarea
    cadere: Decimal | None                   # 1 − prețul la Z / prețul de acum 12 luni
    profit: tuple | None = None              # profit_12_luni.la: (sfârșitul perioadei, profitul, „anual A”…)
    an_avere: int | None = None              # anul raportului cu averea netă
    capitalizare: Decimal | None = None

    @property
    def complete(self) -> bool:
        return None not in (self.ep, self.bp, self.cadere)


def semne(zz: list, numere: dict, cifre: dict, zile_pub: dict, fisiere: dict, sem: dict, zile_sem: dict,
          simbol: str, z: date) -> Semne:
    """Cele trei semne ale titlului la Z, numai din ce se știa la Z (seria `zz` din API, fără dividende)."""
    from mymoneylab import exercitiu_valoare_actiuni as ev, profit_12_luni
    cap = ev.capitalizare(zz, numere, simbol, z)
    pr = profit_12_luni.la(cifre, zile_pub, fisiere, sem, zile_sem, simbol, z)
    c = ev.cifre_la(cifre, zile_pub, fisiere, simbol, z)
    ep = pr[1] / cap if cap and pr is not None else None
    bp = c[1].capitaluri / cap if cap and c is not None else None
    a, b = _pana_la(zz, z), _pana_la(zz, _luni_inapoi(z, 12))
    cadere = None
    if (a is not None and b is not None and (z - a.data).days <= PROASPAT
            and (_luni_inapoi(z, 12) - b.data).days <= PROASPAT):
        cadere = 1 - a.inchidere_ajustata / b.inchidere_ajustata
    return Semne(ep, bp, cadere, pr, c and c[0], cap)


def rang_procentual(valori: dict) -> dict:
    """Simbol → rangul procentual, 0 la cea mai mică valoare, 1 la cea mai mare; la egalitate, media locurilor; un
    singur titlu: 0,5."""
    n = len(valori)
    if n == 1:
        return {s: 0.5 for s in valori}
    ordine = sorted(valori, key=lambda s: valori[s])
    rez, i = {}, 0
    while i < n:
        j = i
        while j + 1 < n and valori[ordine[j + 1]] == valori[ordine[i]]:
            j += 1
        for k in range(i, j + 1):
            rez[ordine[k]] = ((i + j) / 2) / (n - 1)
        i = j + 1
    return rez


def scoruri(ss: dict) -> dict:
    """Simbol → (scorul, valoarea, căderea), pe titlurile cu toate trei semnele: valoarea = media rangurilor lui E/P și
    B/P, căderea = rangul căderii, scorul = ½ valoarea + ½ căderea; rangurile, între aceleași titluri."""
    ss = {s: x for s, x in ss.items() if x.complete}
    if not ss:
        return {}
    r_ep, r_bp = rang_procentual({s: x.ep for s, x in ss.items()}), rang_procentual({s: x.bp for s, x in ss.items()})
    r_c = rang_procentual({s: x.cadere for s, x in ss.items()})
    rez = {}
    for s in ss:
        v = (r_ep[s] + r_bp[s]) / 2
        rez[s] = (v / 2 + r_c[s] / 2, v, r_c[s])
    return rez


def treimi(sc: dict) -> dict:
    """Simbol → 0 (treimea de jos a scorului), 1 sau 2 (de sus); la egalitate, după simbol. Restul împărțirii la 3
    merge în treimea de mijloc."""
    ordine = sorted(sc, key=lambda s: (sc[s][0], s))
    n, k = len(ordine), len(ordine) // 3
    return {s: (0 if i < k else 2 if i >= n - k else 1) for i, s in enumerate(ordine)}


def frecventa_treime(rezultate: dict, treimi_z: dict, eveniment: str, treime: int, z: date) -> tuple:
    """(frecvența sau None, câte perechi) pe perechile din `treime`, încheiate până la Z; sub `MIN_TREIME`, None."""
    luni = EVENIMENTE[eveniment]
    rr = [r for (ev, s, z0), r in rezultate.items()
          if ev == eveniment and _luni_inapoi(z0, -luni) <= z and treimi_z.get(z0, {}).get(s) == treime]
    return (sum(rr) / len(rr) if len(rr) >= MIN_TREIME else None), len(rr)


def incarca_tot() -> dict:
    """Datele de pe disc pentru reper și regulă: seriile, profilurile, cursurile, cifrele companiilor."""
    from mymoneylab import (costuri, curs_bnr, dividende_bvb, exercitiu_valoare_actiuni as ev, istoric_actiuni,
                            numar_actiuni, profit_12_luni, publicare, tinta_actiuni, univers)
    titluri = [t for t in univers.incarca() if (t.fel == univers.ACTIUNE and t.simbol not in tinta_actiuni.FARA)
               or t.simbol == FOND]
    prof = costuri.incarca_profiluri()
    profiluri = {t.simbol: prof[univers.profil(t)] for t in titluri}
    brute = {t.simbol: istoric_actiuni.citeste(t.simbol) for t in titluri}
    bnr = curs_bnr.incarca()
    sem, zile_sem = profit_12_luni.incarca()
    return {"profiluri": profiluri, "comisioane": {s: p.comision for s, p in profiluri.items()}, "brute": brute,
            "serii": dividende_bvb.serii_cu_dividende(brute, dividende_bvb.incarca()),
            "azi": max(x.data for zz in brute.values() for x in zz),
            "curs": lambda z: bnr.curs("EUR", z, curs_bnr.IN_ZIUA).valoare,
            "fund": (numar_actiuni.incarca(), ev.incarca_cifre(), publicare.incarca(), publicare.fisiere_citite(),
                     sem, zile_sem)}


def semne_la(d: dict, simboluri, z: date) -> dict:
    return {s: semne(d["brute"][s], *d["fund"], s, z) for s in simboluri}


def forecast_la(d: dict, z: date | None = None) -> tuple:
    """(forecasturile, detaliile, numărătorile) la Z (implicit ultima zi cu date): pe fiecare titlu cumpărabil și
    eveniment, reperul naiv și, unde are toate semnele, regula „ponderi egale”."""
    azi = d["azi"]
    z = z or azi
    prima = min(zz[0].data for zz in d["brute"].values() if zz)
    luni_z = [x for x in sfarsituri_de_luna(_luni_inapoi(prima, -12 * ANI_LICHIDITATE), azi) if x < z]
    liste = {}
    rez = perechi(d["serii"], d["brute"], d["profiluri"], d["comisioane"], d["curs"], azi, luni_z, liste)
    treimi_z = {z0: treimi(scoruri(semne_la(d, cc, z0))) for z0, cc in liste.items()}
    piata = sorted({x.data for zz in d["brute"].values() for x in zz})
    cc = cumparabile({s: zz for s, zz in d["brute"].items() if s != FOND}, d["comisioane"], piata, z)
    ss = semne_la(d, cc, z)
    sc = scoruri(ss)
    tt = treimi(sc)
    pred, det, n = [], [], {"cumparabile": len(cc), "fara_semne": sorted(set(cc) - set(sc)), "treime_mica": 0}
    for ev in EVENIMENTE:
        f, _ = reper(rez, ev, z)
        for s in cc:
            if f is not None:
                pred.append(Forecast(z.isoformat(), azi.isoformat(), s, ev, f"{f:.4f}", "reper_naiv", "1"))
            if s in tt:
                p, k = frecventa_treime(rez, treimi_z, ev, tt[s], z)
                if p is None:
                    n["treime_mica"] += 1
                    p = f
                if p is not None:
                    pred.append(Forecast(z.isoformat(), azi.isoformat(), s, ev, f"{p:.4f}", REGULA, VERSIUNE))
    for s in sorted(sc):
        x = ss[s]
        det.append({"scris": z.isoformat(), "simbol": s, "regula": REGULA, "versiune": VERSIUNE,
                    "ep": f"{x.ep:.6f}", "bp": f"{x.bp:.6f}", "cadere": f"{x.cadere:.6f}",
                    "profit": x.profit[2], "an_avere": x.an_avere, "valoare": round(sc[s][1], 4),
                    "rang_cadere": round(sc[s][2], 4), "scor": round(sc[s][0], 4), "treime": tt[s],
                    "perechi": {ev: frecventa_treime(rez, treimi_z, ev, tt[s], z)[1] for ev in EVENIMENTE},
                    "titluri": len(sc)})
    return pred, det, n


def citeste_detalii(cale=DETALII) -> list[dict]:
    p = Path(cale)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def adauga_detalii(noi: list[dict], cale=DETALII) -> int:
    vechi = {(x["scris"], x["simbol"], x["regula"], x["versiune"]) for x in citeste_detalii(cale)}
    for x in noi:
        k = (x["scris"], x["simbol"], x["regula"], x["versiune"])
        if k in vechi:
            raise ValueError(f"detaliile există deja: {k}")
        vechi.add(k)
    Path(cale).parent.mkdir(parents=True, exist_ok=True)
    with open(cale, "a", encoding="utf-8", newline="\n") as f:
        for x in noi:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    return len(noi)


JUDECATA = (("2022–2023", date(2022, 1, 1), date(2023, 12, 31)), ("2024–2026", date(2024, 1, 1), date(2026, 12, 31)))


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--scrie"] or argv[:1] == ["--arata"]:
        d = incarca_tot()
        pred, det, n = forecast_la(d)
        print(f"Z = {d['azi']}: {n['cumparabile']} titluri cumpărabile; regula „{REGULA}” pe {len(det)} "
              f"(fără toate semnele: {', '.join(n['fara_semne']) or 'niciunul'}); treimi sub {MIN_TREIME} perechi, "
              f"cu reperul: {n['treime_mica']}")
        for ev in EVENIMENTE:
            pp = [x for x in pred if x.eveniment == ev and x.regula == REGULA]
            r = next((x.p for x in pred if x.eveniment == ev and x.regula == "reper_naiv"), "—")
            print(f"  {ev}: reperul {r}; regula: " + ", ".join(sorted({x.p for x in pp})))
        if argv[:1] == ["--scrie"]:
            print(f"scrise: {adauga(pred)} forecasturi, {adauga_detalii(det)} rânduri de detalii")
        return 0
    from mymoneylab import costuri, curs_bnr, dividende_bvb, istoric_actiuni, tinta_actiuni, univers
    titluri = [t for t in univers.incarca() if (t.fel == univers.ACTIUNE and t.simbol not in tinta_actiuni.FARA)
               or t.simbol == FOND]
    prof = costuri.incarca_profiluri()
    profiluri = {t.simbol: prof[univers.profil(t)] for t in titluri}
    comisioane = {s: p.comision for s, p in profiluri.items()}
    brute = {t.simbol: istoric_actiuni.citeste(t.simbol) for t in titluri}
    serii = dividende_bvb.serii_cu_dividende(brute, dividende_bvb.incarca())
    azi = max(x.data for zz in brute.values() for x in zz)
    bnr = curs_bnr.incarca()
    curs = lambda z: bnr.curs("EUR", z, curs_bnr.IN_ZIUA).valoare
    prima = min(zz[0].data for zz in brute.values() if zz)
    luni_z = sfarsituri_de_luna(_luni_inapoi(prima, -12 * ANI_LICHIDITATE), azi)
    rez = perechi(serii, brute, profiluri, comisioane, curs, azi, luni_z)
    print(f"date până la {azi}; sfârșituri de lună: {luni_z[0]} – {luni_z[-1]}")
    for ev in EVENIMENTE:
        f, n = reper(rez, ev, azi)
        print(f"{ev}: reperul naiv azi = {f:.1%} din {n} perechi încheiate")
    for ev in EVENIMENTE:
        for nume, a, b in (("toată judecata", JUDECATA[0][1], JUDECATA[-1][2]),) + JUDECATA:
            pp, pt = [], []
            for (e, s, z), r in rez.items():
                if e != ev or not a <= z <= b:
                    continue
                f, n = reper(rez, ev, z)
                if f is None:
                    continue
                pp.append((f, r))
                ft = reper_pe_titlu(rez, ev, s, z)
                pt.append((f if ft is None else ft, r))
            bp, bt = brier(pp), brier(pt)
            if bp is None:
                print(f"{ev}, {nume}: nicio pereche încheiată")
                continue
            frec = sum(r for _, r in pp) / len(pp)
            print(f"{ev}, {nume}: {len(pp)} perechi, s-a întâmplat în {frec:.1%}; Brier reper {bp:.4f}; "
                  f"pe titlu {bt:.4f} (câștig Brier față de reper {castig_brier(bt, bp):+.3f})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
