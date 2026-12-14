"""Exercițiu, netestat: momentum între acțiuni (câștigătorii recenți), față de coșul ținut, pe ținta autorului.

Strategia 6 din `docs/Strategii-actiuni.md` (Jegadeesh și Titman, 1993). La o zi de sfârșit de lună `me`:
  - **lichidele**: cele `LICHIDE` acțiuni cu cea mai mare valoare tranzacționată în cele 12 luni până la `me`, cu o
    tranzacție în ultimele `PROASPAT` zile (prețul nu e vechi);
  - **randamentul pe L luni** = prețul la `me` / prețul la sfârșitul lunii de acum L luni − 1 (închiderea ajustată din
    ultima zi cu tranzacții de la sau dinainte; cu dividendele nete reinvestite, din `main`);
  - **alese**: cele `N` lichide cu randamentul cel mai mare (la egalitate, după simbol).
Executarea: în ziua de bursă de după `me`, la închiderea ei, pentru fiecare titlu (regula 5).

Pe fiecare fereastră de 12 luni (`tinta_actiuni.ferestre`), de la 15.000 de lei, fără titlurile din
`tinta_actiuni.FARA`:
  - la început, cumpără cele N alese la ultimul sfârșit de lună de dinainte, câte numerar / N fiecare, la prețul de la
    început (`tinta_actiuni._zi_pret`);
  - la fiecare reechilibrare (sfârșitul lunilor la `F` - 1, 2F - 1, … luni după luna începutului, până la luna a 10-a),
    vinde titlurile care au ieșit din alese și cumpără intrările, numerarul împărțit egal între ele; cele rămase nu se
    ating;
  - cumpărarea: cantitatea = partea întreagă din suma titlului / (preț × 1,005); vânzarea: impozitul pe lot, 3% la
    cel puțin 365 de zile între zilele de preț, altfel 6%, pe max(0, primit − plătit) (`exercitiu_trend_actiuni`);
  - la sfârșit vinde tot. Net = numerar / 15.000 − 1.

Variantele, toate spuse: L ∈ `LUNI_RANDAMENT`, F ∈ `FRECVENTE` (la 1, 2, 3, 4 și 6 luni), N ∈ `N_VARIANTE` (5: ~3.000
de lei pe titlu; 10: jumătatea de sus a celor `LICHIDE`). Cele mai lichide 20 aproximează BET-ul (19 din 20 la
6.11.2026, `date/piata/bvb/bet.json`), fără ponderile lui. Reperele, pe aceleași ferestre (`tinta_actiuni.cos`):
coșul celor mai lichide 5 și coșul tuturor celor `LICHIDE`, ținute; al doilea e „piața ținută” din criteriul (c). Alegerea pe
ferestrele care încep înainte de `exercitiu_trend_actiuni.SEPARARE`, judecata pe celelalte.

`py -m mymoneylab.exercitiu_momentum_actiuni`.
"""
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from mymoneylab import costuri, curs_bnr, dividende_bvb, istoric_actiuni, tinta_actiuni, univers
from mymoneylab.exercitiu_trend_actiuni import LOC_COMISIOANE, SEPARARE, _rand
from mymoneylab.tinta_actiuni import IMPOZIT_PESTE_AN, IMPOZIT_SUB_AN, SUMA, ZILE_AN, Tinta, _zi_pret
from mymoneylab.trend_actiuni import _luni_inapoi

LICHIDE = 20
PROASPAT = 10
N = 5
N_VARIANTE = (5, 10)     # 10 din 20: jumătatea de sus a BET-ului aproximat (ideea autorului, 8.11.2026)
LUNI_RANDAMENT = (3, 6, 12)
FRECVENTE = (1, 2, 3, 4, 6)     # 2, 4, 6: ideea autorului, perioadele intermediare (8.11.2026)
FEL = {1: "lunar", 3: "trimestrial"}
ULTIMA_LUNA = 10          # nicio reechilibrare în ultima lună a ferestrei: s-ar vinde peste câteva zile


@dataclass(frozen=True)
class Rezultat:
    eticheta: str
    tinta: Tinta
    ordine: tuple


def _sfarsit_luna(an: int, luna: int) -> date:
    urm = date(an + luna // 12, luna % 12 + 1, 1)
    return urm - timedelta(days=1)


def alese(serii: dict, me: date, luni: int, n: int = N, lichide: int = LICHIDE) -> list[str]:
    """Cele `n` titluri cu randamentul pe `luni` cel mai mare, dintre cele `lichide` (formula în capul modulului)."""
    rand = castiguri(serii, me, luni, lichide)
    return sorted(rand, key=lambda s: (-rand[s], s))[:n]


def castiguri(serii: dict, me: date, luni: int, lichide: int = LICHIDE) -> dict:
    """{titlu: randamentul pe `luni`} pe cele `lichide` care au preț la începutul perioadei (formula în capul
    modulului); `alese` ia primele n. Scris și în jurnal, la planul S6 (`jurnal_momentum`)."""
    de_la = _luni_inapoi(me, 12)
    val = {}
    for s, zz in serii.items():
        z = _zi_pret(zz, me)
        if z is None or (me - z.data).days > PROASPAT:
            continue
        val[s] = sum(x.valoare for x in zz if de_la < x.data <= me)
    lich = sorted((s for s in val if val[s] > 0), key=lambda s: (-val[s], s))[:lichide]
    inainte = _luni_inapoi(me, luni)
    inainte = _sfarsit_luna(inainte.year, inainte.month)
    rand = {}
    for s in lich:
        a, b = _zi_pret(serii[s], inainte), _zi_pret(serii[s], me)
        if a is not None:
            rand[s] = b.inchidere_ajustata / a.inchidere_ajustata - 1
    return rand


def _urmatoarea(zz: list, d: date):
    return next((z for z in zz if z.data > d), None)


def fereastra(serii: dict, profiluri: dict, inc: date, sf: date, curs: Decimal, luni: int, frecventa: int,
              n: int = N, suma: Decimal = SUMA, alegere=alese) -> tuple[float, int]:
    numerar, poz, ordine = suma, {}, 0       # poz: simbol → (cantitate, plătit, ziua prețului de cumpărare)

    def cumpara(s, z, buget):
        nonlocal numerar, ordine
        q = int(buget / (z.inchidere_ajustata * LOC_COMISIOANE))
        if q <= 0:
            return
        c = costuri.cumparare(profiluri[s], q, z.inchidere_ajustata, curs=curs)
        numerar -= c.total
        poz[s] = (q, c.total, z.data)
        ordine += 1

    def vinde(s, z):
        nonlocal numerar, ordine
        q, platit, zi = poz.pop(s)
        v = costuri.vanzare(profiluri[s], q, z.inchidere_ajustata, curs=curs)
        rata = IMPOZIT_PESTE_AN if (z.data - zi).days >= ZILE_AN else IMPOZIT_SUB_AN
        numerar += v.total - rata * max(Decimal(0), v.total - platit)
        ordine += 1

    prec = _luni_inapoi(inc, 1)
    start = alegere(serii, _sfarsit_luna(prec.year, prec.month), luni, n)
    buget = numerar / len(start) if start else 0
    for s in start:
        cumpara(s, _zi_pret(serii[s], inc), buget)
    luna0 = inc.year * 12 + inc.month - 1
    for k in range(frecventa - 1, ULTIMA_LUNA + 1, frecventa):
        an, luna = divmod(luna0 + k, 12)
        me = _sfarsit_luna(an, luna + 1)
        noi = alegere(serii, me, luni, n)
        iesiri = [s for s in poz if s not in noi]
        intrari = [s for s in noi if s not in poz]
        for s in iesiri:
            z = _urmatoarea(serii[s], me)
            if z is not None and z.data <= sf:
                vinde(s, z)
        intrari = [s for s in intrari if (z := _urmatoarea(serii[s], me)) is not None and z.data <= sf]
        if intrari:
            buget = numerar / len(intrari)
            for s in intrari:
                cumpara(s, _urmatoarea(serii[s], me), buget)
    for s in list(poz):
        vinde(s, _zi_pret(serii[s], sf))
    return float(numerar / suma - 1), ordine


def calculeaza(dosar=istoric_actiuni.DOSAR, titluri=None, curs: Decimal | None = None, plati=None):
    titluri = [t for t in (titluri or univers.incarca())
               if t.fel == univers.ACTIUNE and t.simbol not in tinta_actiuni.FARA]
    serii = dividende_bvb.serii_cu_dividende({t.simbol: istoric_actiuni.citeste(t.simbol, dosar) for t in titluri},
                                             plati)
    azi = max(z.data for zz in serii.values() for z in zz)
    if curs is None:
        curs = curs_bnr.incarca().curs("EUR", azi, curs_bnr.IN_ZIUA).valoare
    prof = costuri.incarca_profiluri()
    profiluri = {t.simbol: prof[univers.profil(t)] for t in titluri}
    # primele ferestre: un an de lichiditate plus cea mai lungă perioadă de randament, înainte de început
    prima_zi = _luni_inapoi(min(zz[0].data for zz in serii.values() if zz), -(12 + max(LUNI_RANDAMENT) + 1))
    ff = tinta_actiuni.ferestre(azi, prima_zi)
    rez = []
    for n in N_VARIANTE:
        for L in LUNI_RANDAMENT:
            for F in FRECVENTE:
                xs = [fereastra(serii, profiluri, inc, sf, curs, L, F, n=n) for inc, sf in ff]
                fel = FEL.get(F, f"la {F} luni")
                rez.append(Rezultat(f"{n} titluri, {L} luni, {fel}", Tinta(f"{n} titluri, {L} luni", fel,
                                                                          [x for x, _ in xs], ff[0][0]),
                                    tuple(o for _, o in xs)))
    for n in (N, LICHIDE):
        cos = tinta_actiuni.cos(serii, profiluri, azi, curs, n)
        pastrate = [x for (inc, _), x in zip(tinta_actiuni.ferestre(azi, cos.prima), cos.ferestre)
                    if inc >= ff[0][0]]
        rez.insert(0, Rezultat(f"coș {n} ținut", Tinta(f"coș {n} ținut", "—", pastrate, ff[0][0]),
                               (2 * n,) * len(ff)))
    return azi, curs, ff, rez


def _alegere(r: Rezultat, ff: list) -> Tinta:
    return Tinta(r.tinta.simbol, r.tinta.fel, [x for (inc, _), x in zip(ff, r.tinta.ferestre) if inc < SEPARARE], None)


def aleasa(rez: list, ff: list, n: int | None = None) -> Rezultat | None:
    """Varianta aleasă după criteriul (c) (`tinta_actiuni.alege`), pe ferestrele de alegere; reperul: coșul tuturor
    celor `LICHIDE`, ținut. `n`: numai variantele cu `n` titluri (familia numită înainte de cifre)."""
    reper = next(r for r in rez if r.eticheta == f"coș {LICHIDE} ținut")
    variante = [r for r in rez if not r.eticheta.startswith("coș") and
                (n is None or r.eticheta.startswith(f"{n} titluri,"))]
    t = tinta_actiuni.alege([_alegere(r, ff) for r in variante], _alegere(reper, ff))
    return None if t is None else next(r for r in variante if r.tinta.simbol == t.simbol and r.tinta.fel == t.fel)


def raport(azi: date, curs: Decimal, ff: list, rez: list, dividende: bool = False) -> list[str]:
    cap = "| regula | reechilibrare | ferestre | sub 0 | sub Fidelis | peste 20% | peste 30% | mediana | cea mai rea | cea mai bună |"
    sep = "|---|---|---|---|---|---|---|---|---|---|"
    rr = [f"Exercițiu, netestat. Momentum între acțiuni, {' sau '.join(map(str, N_VARIANTE))} titluri din cele mai "
          f"lichide {LICHIDE}, ferestre de 12 "
          f"luni de la {ff[0][0]:%m.%Y} până la {azi:%d.%m.%Y}, 15.000 lei, net după comisioane și impozit (fixul la "
          f"{curs} lei/euro); {tinta_actiuni.DIV if dividende else 'fără dividende'}, "
          f"fără {', '.join(tinta_actiuni.FARA)}. "
          f"{len(N_VARIANTE)} × {len(LUNI_RANDAMENT)} × {len(FRECVENTE)} variante încercate.", "", "Toate ferestrele:", "",
          cap + " ordine |", sep + "---|"]
    rr += [_rand(r.tinta, sum(r.ordine)) for r in rez]
    for titlu, cond in ((f"Alegerea: ferestrele care încep înainte de {SEPARARE:%d.%m.%Y}", lambda d: d < SEPARARE),
                        (f"Judecata: ferestrele care încep de la {SEPARARE:%d.%m.%Y}", lambda d: d >= SEPARARE)):
        rr += ["", titlu + ":", "", cap, sep]
        for r in rez:
            xs = [x for (inc, _), x in zip(ff, r.tinta.ferestre) if cond(inc)]
            rr.append(_rand(Tinta(r.tinta.simbol, r.tinta.fel, xs, None)))
    rr.append("")
    for n, unde in [(None, "dintre toate")] + [(n, f"dintre cele cu {n} titluri") for n in N_VARIANTE]:
        a = aleasa(rez, ff, n)
        rr.append(f"Aleasă după criteriul (c) pe ferestrele de alegere, {unde} (reperul: "
                  f"coșul celor {LICHIDE}, ținut): " + (f"{a.eticheta}." if a else "niciuna nu trece de prag."))
    return rr


def main(argv) -> int:
    """`py -m mymoneylab.exercitiu_momentum_actiuni [--fara-dividende]`: implicit cu dividendele de pe bvb.ro."""
    fara = "--fara-dividende" in argv
    print("\n".join(raport(*calculeaza(plati=None if fara else dividende_bvb.incarca()), dividende=not fara)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
