"""Exercițiu, netestat: strategia dividendelor (randamentul dividendului cel mai mare), față de coșul ținut.

Strategia 4 din `docs/Strategii-actiuni.md` („Dogs of the Dow” pe BVB). La o zi de sfârșit de lună `me`:
  - **lichidele**: ca la momentum (`exercitiu_momentum_actiuni.alese`): cele `LICHIDE` acțiuni cu cea mai mare valoare
    tranzacționată în cele 12 luni până la `me`, cu o tranzacție în ultimele `PROASPAT` zile;
  - **randamentul dividendului** = Σ d_k / r_k / A(me), peste plățile cu data ex în (me − 12 luni, me], cu d_k
    dividendul brut pe acțiune (bvb.ro, `dividende_bvb`), r_k = închiderea neajustată / închiderea ajustată din ziua
    de bursă dinainte de data ex, în seria din API, fără dividende, și A(me) închiderea ajustată din ultima zi cu
    tranzacții de la sau dinainte de `me`, în aceeași serie. Împărțirea la r_k trece dividendul în unitățile seriei
    ajustate, deci randamentul nu se strică la split-uri și la acțiunile gratuite (SNG 10:1 în 2024, TGN 16:1 în 2023,
    TLV în fiecare an): fără ea, la TGN în mai 2023 ar ieși de 16 ori mai mare. Fără split, e chiar dividendele pe 12
    luni / prețul de la alegere. Plata fără închiderea neajustată din ziua dinainte (sau înainte de istoric) se lasă
    deoparte, ca în `dividende_bvb.ajusteaza`. Se știa la `me`: data ex a trecut;
  - **alese**: cele `N` lichide cu randamentul cel mai mare și peste 0 (la egalitate, după simbol); dacă plătesc mai
    puține, numai ele.
Executarea și fereastra: `exercitiu_momentum_actiuni.fereastra` (a doua zi de bursă, comisioanele, impozitul pe lot,
fără reechilibrare în ultimele luni), cu seriile cu dividendele nete reinvestite; prețul de alegere nu le conține.

**Variantele, numite înainte de orice cifră (8.11.2026):** N ∈ `N_VARIANTE` (5 și 10, ca la momentum) × schimbarea la
F ∈ `FRECVENTE` luni (3, 6, 12; la 12, alese o dată, la începutul ferestrei, și ținute: forma anuală a „Dogs of the
Dow”). Lunar nu: randamentul se schimbă numai la datele ex (la BVB, mai ales mai–iulie) și cu prețul, deci o
schimbare lunară ar tranzacționa mai ales pe preț. 6 variante. Alegerea: criteriul (c) (`tinta_actiuni.alege`) pe
ferestrele care încep înainte de `SEPARARE`, cu reperul coșul celor `LICHIDE`, ținut; judecata pe celelalte. Reperele
din tabel: coșul celor 5 și al celor 20, ținute, și TVBETETF ținut, pe aceleași 83 de ferestre ca momentum.

`py -m mymoneylab.exercitiu_dividende_actiuni`.
"""
import sys
from datetime import date
from decimal import Decimal

from mymoneylab import costuri, curs_bnr, dividende_bvb, exercitiu_momentum_actiuni as em, exercitiu_nucleu_actiuni
from mymoneylab import istoric_actiuni, tinta_actiuni, univers
from mymoneylab.exercitiu_momentum_actiuni import LICHIDE, PROASPAT, Rezultat
from mymoneylab.exercitiu_trend_actiuni import PROFIL, SEPARARE, TITLU, _rand
from mymoneylab.tinta_actiuni import Tinta, _zi_pret
from mymoneylab.trend_actiuni import _luni_inapoi

N_VARIANTE = (5, 10)
FRECVENTE = (3, 6, 12)
LUNI_DIVIDEND = 12
FEL = {3: "trimestrial", 6: "la 6 luni", 12: "ținute pe fereastră"}


def dividende_ajustate(zile: list, plati: list) -> list[tuple[date, Decimal]]:
    """(data ex, dividendul brut în unitățile seriei ajustate: d / r din ziua de bursă dinainte), în ordinea datelor.
    `zile`: seria din API, fără dividende."""
    rez = []
    for p in plati:
        k = next((i for i, z in enumerate(zile) if z.data >= p.data_ex), None)
        if k is None or k == 0:
            continue
        z = zile[k - 1]
        if z.inchidere is None or not z.inchidere_ajustata:
            continue
        rez.append((p.data_ex, p.dividend * z.inchidere_ajustata / z.inchidere))
    return sorted(rez)


def randament(zile: list, div: list, me: date, luni: int = LUNI_DIVIDEND) -> Decimal | None:
    """Randamentul dividendului la `me` (formula în capul modulului); None fără preț până la `me`."""
    z = _zi_pret(zile, me)
    if z is None:
        return None
    de_la = _luni_inapoi(me, luni)
    return sum((d for ex, d in div if de_la < ex <= me), Decimal(0)) / z.inchidere_ajustata


def alegere(brute: dict, plati: dict, lichide: int = LICHIDE):
    """Funcția de alegere pentru `em.fereastra`: (serii, me, luni, n) → cele `n` cu randamentul dividendului cel mai
    mare, dintre cele `lichide`. `brute`: seriile din API, fără dividende; `plati`: simbol → plăți. Ține minte
    alegerile deja făcute (aceleași sfârșituri de lună revin în multe ferestre)."""
    div = {s: dividende_ajustate(zz, plati.get(s, [])) for s, zz in brute.items()}
    tinute = {}

    def alege(serii, me, luni, n):
        if (me, luni, n) not in tinute:
            de_la = _luni_inapoi(me, 12)
            val = {}
            for s, zz in brute.items():
                z = _zi_pret(zz, me)
                if z is None or (me - z.data).days > PROASPAT:
                    continue
                val[s] = sum(x.valoare for x in zz if de_la < x.data <= me)
            lich = sorted((s for s in val if val[s] > 0), key=lambda s: (-val[s], s))[:lichide]
            rand = {s: randament(brute[s], div[s], me, luni) for s in lich}
            tinute[(me, luni, n)] = sorted((s for s in lich if rand[s]), key=lambda s: (-rand[s], s))[:n]
        return tinute[(me, luni, n)]

    return alege


def calculeaza(dosar=istoric_actiuni.DOSAR, curs: Decimal | None = None, plati=None):
    titluri = [t for t in univers.incarca() if t.fel == univers.ACTIUNE and t.simbol not in tinta_actiuni.FARA]
    plati = dividende_bvb.incarca() if plati is None else plati
    brute = {t.simbol: istoric_actiuni.citeste(t.simbol, dosar) for t in titluri}
    serii = dividende_bvb.serii_cu_dividende(brute, plati)
    etf = istoric_actiuni.citeste(TITLU, dosar)
    azi = max(z.data for zz in serii.values() for z in zz)
    if curs is None:
        curs = curs_bnr.incarca().curs("EUR", azi, curs_bnr.IN_ZIUA).valoare
    prof = costuri.incarca_profiluri()
    profiluri = {t.simbol: prof[univers.profil(t)] for t in titluri}
    # aceleași ferestre ca momentum: un an de lichiditate plus 12 luni de randament, înainte de început
    prima_zi = _luni_inapoi(min(zz[0].data for zz in serii.values() if zz), -(12 + max(em.LUNI_RANDAMENT) + 1))
    ff = tinta_actiuni.ferestre(azi, prima_zi)
    alege = alegere(brute, plati)
    rez = []
    for n in N_VARIANTE:
        for F in FRECVENTE:
            xs = [em.fereastra(serii, profiluri, inc, sf, curs, LUNI_DIVIDEND, F, n=n, alegere=alege) for inc, sf in ff]
            rez.append(Rezultat(f"{n} titluri, {FEL[F]}", Tinta(f"{n} titluri", FEL[F], [x for x, _ in xs], ff[0][0]),
                                tuple(o for _, o in xs)))
    tinut = []
    for inc, sf in ff:
        platit, primit = exercitiu_nucleu_actiuni.nucleu(etf, prof[PROFIL], inc, sf, curs, tinta_actiuni.SUMA)
        tinut.append(float((primit + tinta_actiuni.SUMA - platit) / tinta_actiuni.SUMA - 1))
    rez.insert(0, Rezultat("TVBETETF ținut", Tinta("TVBETETF ținut", "—", tinut, ff[0][0]), (2,) * len(ff)))
    for n in (em.N, LICHIDE):
        cos = tinta_actiuni.cos(serii, profiluri, azi, curs, n)
        pastrate = [x for (inc, _), x in zip(tinta_actiuni.ferestre(azi, cos.prima), cos.ferestre) if inc >= ff[0][0]]
        rez.insert(0, Rezultat(f"coș {n} ținut", Tinta(f"coș {n} ținut", "—", pastrate, ff[0][0]), (2 * n,) * len(ff)))
    return azi, curs, ff, rez, alege


def aleasa(rez: list, ff: list, n: int | None = None) -> Rezultat | None:
    """Varianta aleasă după criteriul (c), pe ferestrele de alegere; reperul: coșul celor `LICHIDE`, ținut."""
    reper = next(r for r in rez if r.eticheta == f"coș {LICHIDE} ținut")
    variante = [r for r in rez if r.eticheta.split(" ")[1] == "titluri," and
                (n is None or r.eticheta.startswith(f"{n} titluri,"))]
    t = tinta_actiuni.alege([em._alegere(r, ff) for r in variante], em._alegere(reper, ff))
    return None if t is None else next(r for r in variante if r.tinta.simbol == t.simbol and r.tinta.fel == t.fel)


def raport(azi: date, curs: Decimal, ff: list, rez: list, alege=None) -> list[str]:
    cap = "| regula | reechilibrare | ferestre | sub 0 | sub Fidelis | peste 20% | peste 30% | mediana | cea mai rea | cea mai bună |"
    sep = "|---|---|---|---|---|---|---|---|---|---|"
    rr = [f"Exercițiu, netestat. Strategia dividendelor, {' sau '.join(map(str, N_VARIANTE))} titluri cu randamentul "
          f"dividendului pe {LUNI_DIVIDEND} luni cel mai mare, din cele mai lichide {LICHIDE}, ferestre de 12 luni de la "
          f"{ff[0][0]:%m.%Y} până la {azi:%d.%m.%Y}, 15.000 lei, net după comisioane și impozit (fixul la {curs} "
          f"lei/euro); {tinta_actiuni.DIV}, fără {', '.join(tinta_actiuni.FARA)}. "
          f"{len(N_VARIANTE)} × {len(FRECVENTE)} variante încercate.", "", "Toate ferestrele:", "",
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
        rr.append(f"Aleasă după criteriul (c) pe ferestrele de alegere, {unde} (reperul: coșul celor {LICHIDE}, "
                  f"ținut): " + (f"{a.eticheta}." if a else "niciuna nu trece de prag."))
    if alege is not None:
        rr += ["", f"Cele {max(N_VARIANTE)} alese la sfârșitul fiecărui an (ordinea: randamentul cel mai mare întâi):", ""]
        for an in range(ff[0][0].year - 1, azi.year):
            rr.append(f"- {an}: " + ", ".join(alege(None, date(an, 12, 31), LUNI_DIVIDEND, max(N_VARIANTE))))
    return rr


def main(argv) -> int:
    print("\n".join(raport(*calculeaza())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
