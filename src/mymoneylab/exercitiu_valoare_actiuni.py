"""Exercițiu, netestat: strategia valorii (acțiunile cele mai ieftine față de averea netă sau de profit), față de coșul
ținut.

Strategia 5 din `docs/Strategii-actiuni.md` („Valoarea”). La o zi de sfârșit de lună `me`:
  - **lichidele**: ca la momentum și dividende (`exercitiu_dividende_actiuni.alegere`): cele `LICHIDE` acțiuni cu cea
    mai mare valoare tranzacționată în cele 12 luni până la `me`, cu o tranzacție în ultimele `PROASPAT` zile;
  - **capitalizarea** (cât valora compania pe bursă) = P × Q, cu P închiderea **neajustată** din ultima zi de la sau
    dinainte de `me` care are una (seria din API, fără dividende), cel mult `PROASPAT` zile în urmă, și Q numărul de
    acțiuni la `me` (`numar_actiuni.la`, cu factorul de split dintre buletin și `me`). Unde seria din API n-are prețul
    neajustat (fondurile, înainte de schimbarea numelui), P e prețul din buletinul BVB al lunii (`numar_actiuni.preturi`);
    adăugat după prima rulare, care le lăsase afară în 2018–2020 și 2022 (o lipsă de date, nu o variantă);
  - **cifrele companiei** (averea netă = capitalurile proprii la 31.12.A, profitul net al anului A, în lei): anul A cel
    mai recent cu cifre (`fundamentale_mf`, `fundamentale_banci`, `fundamentale_grupuri`) și cu
    `publicare.ziua(…, A) <= me`, numai dacă A >= an(me) − `VECHIME` (altfel cifrele sunt prea vechi și compania e
    „fără cifre”). Normal, în martie se folosește A = an − 2, din mai A = an − 1;
  - **măsura**: P/BV = capitalizarea / averea netă, sau P/E = capitalizarea / profitul net;
  - **alese**: cele `N` lichide cu măsura cea mai mică (la egalitate, după simbol). **Nu intră**: compania fără cifre
    (EBS, WINE, SFG în anii fără formular), fără număr de acțiuni sau fără preț neajustat proaspăt; la P/E, compania
    cu pierdere sau profit zero (DIGI 2025: P/E n-are sens; „ieftină” nu înseamnă pierdere); la P/BV, compania cu averea
    netă zero sau negativă. Dacă rămân mai puține de N, numai ele. Nu se completează din afara celor `LICHIDE`.
Executarea și fereastra: `exercitiu_momentum_actiuni.fereastra` (a doua zi de bursă, comisioanele, impozitul pe lot,
fără reechilibrare în ultimele luni), cu seriile cu dividendele nete reinvestite; prețul de alegere nu le conține.

**Variantele, numite înainte de orice cifră (8.11.2026):** măsura ∈ `MASURI` (P/BV, P/E) × N ∈ `N_VARIANTE` (5 și 10,
ca la momentum și dividende) × schimbarea la F ∈ `FRECVENTE` luni (3, 6, 12; la 12, alese o dată, la începutul
ferestrei, și ținute). Lunar nu: cifrele companiei se schimbă o dată pe an, deci o schimbare lunară ar tranzacționa mai
ales pe preț. 12 variante. Nu s-au adăugat: o măsură combinată (P/BV și P/E împreună), prețul față de vânzări sau față
de dividende (acesta e strategia 4), pragurile absolute (P/BV sub 1). Alegerea: criteriul (c) (`tinta_actiuni.alege`) pe
ferestrele care încep înainte de `SEPARARE`, cu reperul coșul celor `LICHIDE`, ținut, în trei familii: dintre toate,
dintre cele cu 5 titluri, dintre cele cu 10; judecata pe celelalte. Reperele din tabel: coșul celor 5 și al celor 20,
ținute, și TVBETETF ținut, pe aceleași 83 de ferestre ca momentum și dividendele.

**Ce nu acoperă:** cifrele sunt ale companiei singure (la DIGI și PE, ale grupului, partea acționarilor companiei-mamă);
la TLV 2025, averea netă cuprinde și obligațiunile AT1 (2,53 miliarde de lei); la fondurile închise (EVER, LION, LONG,
TRANSI, INFINITY) averea netă din bilanț nu e activul net raportat lunar; numărul de acțiuni e cel de la sfârșitul
lunii din buletinul BVB, care apare câteva zile după `me` (numărul în sine era public, prin capitalul social);
acțiunile de azi (cele delistate lipsesc); diferența bid-ask.

`py -m mymoneylab.exercitiu_valoare_actiuni`.
"""
import sys
from datetime import date
from decimal import Decimal

from mymoneylab import costuri, curs_bnr, dividende_bvb, exercitiu_momentum_actiuni as em, exercitiu_nucleu_actiuni
from mymoneylab import fundamentale_banci, fundamentale_grupuri, fundamentale_mf, istoric_actiuni, numar_actiuni
from mymoneylab import publicare, tinta_actiuni, univers
from mymoneylab.exercitiu_dividende_actiuni import aleasa as _aleasa_div
from mymoneylab.exercitiu_momentum_actiuni import LICHIDE, PROASPAT, Rezultat
from mymoneylab.exercitiu_trend_actiuni import PROFIL, SEPARARE, TITLU, _rand
from mymoneylab.tinta_actiuni import Tinta, _zi_pret
from mymoneylab.trend_actiuni import _luni_inapoi

MASURI = ("P/BV", "P/E")
N_VARIANTE = (5, 10)
FRECVENTE = (3, 6, 12)
VECHIME = 2
FEL = {3: "trimestrial", 6: "la 6 luni", 12: "ținute pe fereastră"}
LUNI_LICHIDITATE = 12


def cifre_la(cifre: dict, zile_pub: dict, fisiere: dict, simbol: str, me: date):
    """(anul, Cifre) cele mai recente publicate până la `me` și nu mai vechi de `VECHIME` ani; None."""
    for an in range(me.year - 1, me.year - VECHIME - 1, -1):
        c = cifre.get((simbol, an))
        if c is not None and publicare.ziua(zile_pub, simbol, an, fisiere) <= me:
            return an, c
    return None


def capitalizare(zile: list, numere: dict, simbol: str, me: date, preturi: dict | None = None) -> Decimal | None:
    """Prețul neajustat din ultima zi cu unul (cel mult `PROASPAT` zile înainte de `me`) × numărul de acțiuni la `me`.
    Fără el în seria din API (fondurile, înainte de schimbarea numelui: SIF1…SIF5), prețul din buletinul BVB al lunii
    lui `me` (`numar_actiuni.preturi`), numai dacă ultima zi de bursă a seriei e tot proaspătă."""
    z = next((x for x in reversed(zile) if x.data <= me and x.inchidere), None)
    if z is not None and (me - z.data).days <= PROASPAT:
        p = z.inchidere
    else:
        u = next((x for x in reversed(zile) if x.data <= me), None)
        p = (preturi or {}).get((me.year, me.month), {}).get(simbol)
        if p is None or u is None or (me - u.data).days > PROASPAT:
            return None
    q = numar_actiuni.la(numere, simbol, me, zile)
    return None if q is None else p * q


def masura(fel: str, cap: Decimal | None, c) -> Decimal | None:
    """P/BV sau P/E; None unde nu are sens (fără capitalizare, averea netă ≤ 0 la P/BV, profitul ≤ 0 la P/E)."""
    if cap is None or c is None:
        return None
    baza = c.capitaluri if fel == "P/BV" else c.profit
    return cap / baza if baza > 0 else None


def alegere(brute: dict, cifre: dict, zile_pub: dict, fisiere: dict, numere: dict, fel: str,
            lichide: int = LICHIDE, preturi: dict | None = None):
    """Funcția de alegere pentru `em.fereastra`: (serii, me, luni, n) → cele `n` lichide cu măsura `fel` cea mai mică.
    `brute`: seriile din API, fără dividende. Ține minte alegerile (aceleași sfârșituri de lună revin des)."""
    tinute = {}

    def alege(serii, me, luni, n):
        if (me, n) not in tinute:
            de_la = _luni_inapoi(me, LUNI_LICHIDITATE)
            val = {}
            for s, zz in brute.items():
                z = _zi_pret(zz, me)
                if z is None or (me - z.data).days > PROASPAT:
                    continue
                val[s] = sum(x.valoare for x in zz if de_la < x.data <= me)
            lich = sorted((s for s in val if val[s] > 0), key=lambda s: (-val[s], s))[:lichide]
            m = {}
            for s in lich:
                c = cifre_la(cifre, zile_pub, fisiere, s, me)
                x = masura(fel, capitalizare(brute[s], numere, s, me, preturi), c and c[1])
                if x is not None:
                    m[s] = x
            tinute[(me, n)] = sorted(m, key=lambda s: (m[s], s))[:n]
        return tinute[(me, n)]

    alege.masura = lambda me, s: masura(fel, capitalizare(brute[s], numere, s, me, preturi),
                                        (c := cifre_la(cifre, zile_pub, fisiere, s, me)) and c[1])
    return alege


def incarca_cifre() -> dict:
    """(simbol, an) → Cifre, din cele trei surse; aceeași cheie în două surse oprește."""
    rez = {}
    for d in (fundamentale_mf.incarca(), fundamentale_banci.incarca(), fundamentale_grupuri.incarca()):
        dubluri = set(rez) & set(d)
        if dubluri:
            raise ValueError(f"aceleași cifre din două surse: {sorted(dubluri)[:5]}")
        rez.update(d)
    return rez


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
    # aceleași ferestre ca momentum și dividendele
    prima_zi = _luni_inapoi(min(zz[0].data for zz in serii.values() if zz), -(12 + max(em.LUNI_RANDAMENT) + 1))
    ff = tinta_actiuni.ferestre(azi, prima_zi)
    cifre, zile_pub, fisiere, numere = incarca_cifre(), publicare.incarca(), publicare.fisiere_citite(), numar_actiuni.incarca()
    preturi = numar_actiuni.preturi()
    alegeri = {fel: alegere(brute, cifre, zile_pub, fisiere, numere, fel, preturi=preturi) for fel in MASURI}
    rez = []
    for fel in MASURI:
        for n in N_VARIANTE:
            for F in FRECVENTE:
                xs = [em.fereastra(serii, profiluri, inc, sf, curs, 12, F, n=n, alegere=alegeri[fel]) for inc, sf in ff]
                rez.append(Rezultat(f"{n} titluri, {fel}, {FEL[F]}",
                                    Tinta(f"{n} titluri", f"{fel}, {FEL[F]}", [x for x, _ in xs], ff[0][0]),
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
    return azi, curs, ff, rez, alegeri


aleasa = _aleasa_div


def raport(azi: date, curs: Decimal, ff: list, rez: list, alegeri=None) -> list[str]:
    cap = "| regula | măsura, reechilibrare | ferestre | sub 0 | sub Fidelis | peste 20% | peste 30% | mediana | cea mai rea | cea mai bună |"
    sep = "|---|---|---|---|---|---|---|---|---|---|"
    rr = [f"Exercițiu, netestat. Strategia valorii, {' sau '.join(map(str, N_VARIANTE))} titluri cu prețul cel mai mic "
          f"față de averea netă (P/BV) sau de profit (P/E), din cele mai lichide {LICHIDE}, ferestre de 12 luni de la "
          f"{ff[0][0]:%m.%Y} până la {azi:%d.%m.%Y}, 15.000 lei, net după comisioane și impozit (fixul la {curs} "
          f"lei/euro); {tinta_actiuni.DIV}, fără {', '.join(tinta_actiuni.FARA)}. "
          f"{len(MASURI)} × {len(N_VARIANTE)} × {len(FRECVENTE)} variante încercate.", "", "Toate ferestrele:", "",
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
    if alegeri:
        for fel, alege in alegeri.items():
            rr += ["", f"{fel}: cele {max(N_VARIANTE)} alese la sfârșitul fiecărui an (cea mai ieftină întâi; "
                       f"în paranteză, măsura), și câte din cele {LICHIDE} lichide aveau măsura:", ""]
            for an in range(ff[0][0].year - 1, azi.year):
                me = date(an, 12, 31)
                ales = alege(None, me, 12, LICHIDE)
                rr.append(f"- {an} ({len(ales)} cu măsură): " + ", ".join(
                    f"{s} ({alege.masura(me, s):.2f})".replace(".", ",") for s in ales[:max(N_VARIANTE)]))
    return rr


def main(argv) -> int:
    print("\n".join(raport(*calculeaza())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
