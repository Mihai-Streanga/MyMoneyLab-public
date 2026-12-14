"""Exercițiu, netestat: trendul pe TVBETETF (media mobilă lunară), față de ținere, pe ținta autorului.

Strategia 7 din `docs/Strategii-actiuni.md` (Faber, 2007): la ultima zi de bursă a fiecărei luni, dacă închiderea
ajustată e peste media ultimelor N închideri de sfârșit de lună (inclusiv cea de acum), semnalul e „în piață”, altfel
„în afara pieței”. Schimbarea se execută **în ziua de bursă următoare**, la închiderea ei (regula 5: nu la prețul din
care s-a calculat semnalul).

Pe fiecare fereastră de 12 luni (`tinta_actiuni.ferestre`), de la 15.000 de lei:
  - la început, poziția e cea dată de ultimul semnal de dinainte; dacă e „în piață”, cumpără la prețul de la început;
  - cumpărarea: cantitatea = partea întreagă din numerar / (preț × 1,005) (loc pentru comisioane), plătit = totalul
    cumpărării (`costuri`, profilul TVBETETF, fixul la `curs`);
  - vânzarea: primit = totalul vânzării; impozitul = rata × max(0, primit − plătit pe lotul acela), rata 3% dacă între
    zilele de preț ale cumpărării și vânzării sunt cel puțin 365 de zile, altfel 6%;
  - în afara pieței, numerarul crește cu `dobanda` pe an, (1 + d)^(zile/365); la fiecare ieșire din piață cu dobândă,
    se scade `COST_FIDELIS` din numerar (dus-întorsul Fidelis, ~0,2%, `docs/Trend-actiuni.md`);
  - la sfârșit, dacă e în piață, vinde la prețul de la sfârșit. Net = numerar / 15.000 − 1.

Variantele, toate spuse: N ∈ `LUNI_MEDIE`; dobânda în afara pieței 0 (limita de jos) sau `tinta_actiuni.FIDELIS`
(randamentul de azi, prea mare pentru 2017–2021, deci limita de sus). N = 0 înseamnă „mereu în piață” (ținerea), ca
verificare față de `tinta_actiuni`. Alegerea pe ferestrele care încep înainte de `SEPARARE`, judecata pe celelalte.

`py -m mymoneylab.exercitiu_trend_actiuni`.
"""
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from mymoneylab import costuri, curs_bnr, istoric_actiuni, tinta_actiuni
from mymoneylab.tinta_actiuni import IMPOZIT_PESTE_AN, IMPOZIT_SUB_AN, SUMA, ZILE_AN, Tinta

TITLU = "TVBETETF"
PROFIL = "tvbetetf"
LUNI_MEDIE = (6, 8, 10, 12)
DOBANZI = (Decimal(0), Decimal(str(tinta_actiuni.FIDELIS)))
COST_FIDELIS = Decimal("0.002")
SEPARARE = date(2022, 1, 1)
LOC_COMISIOANE = Decimal("1.005")


@dataclass(frozen=True)
class Rezultat:
    luni: int
    dobanda: Decimal
    tinta: Tinta
    ordine: tuple           # ordinele de cumpărare și vânzare, pe fiecare fereastră

    @property
    def schimbari(self) -> int:
        return sum(self.ordine)


def sfarsituri_de_luna(zile: list) -> list:
    """Ultima zi cu preț din fiecare lună, în ordine."""
    rez = []
    for z in zile:
        if rez and (rez[-1].data.year, rez[-1].data.month) == (z.data.year, z.data.month):
            rez[-1] = z
        else:
            rez.append(z)
    return rez


def semnale(zile: list, luni: int) -> dict:
    """ziua de sfârșit de lună → True (în piață) / False; fără semnal până sunt `luni` sfârșituri. N = 0: mereu True."""
    sl = sfarsituri_de_luna(zile)
    if luni == 0:
        return {z.data: True for z in sl}
    rez = {}
    for i in range(luni - 1, len(sl)):
        ultimele = [z.inchidere_ajustata for z in sl[i - luni + 1:i + 1]]
        rez[sl[i].data] = sl[i].inchidere_ajustata > sum(ultimele) / luni
    return rez


def fereastra(zile: list, sem: dict, inc: date, sf: date, profil: costuri.Profil, curs: Decimal,
              dobanda: Decimal, suma: Decimal = SUMA) -> tuple[float, int]:
    """(câștigul net, numărul de ordine) pe o fereastră; formula în capul modulului."""
    luni_sem = sorted(sem)
    inainte = [d for d in luni_sem if d <= inc]
    in_piata = sem[inainte[-1]]
    # zilele de execuție: ziua de bursă de după fiecare sfârșit de lună din fereastră
    executii = {}
    for d in luni_sem:
        if inc < d < sf:
            urm = next((z for z in zile if z.data > d), None)
            if urm and urm.data <= sf:
                executii[urm.data] = sem[d]
    numerar, q, platit_lot, zi_lot, ordine = suma, 0, Decimal(0), None, 0
    zi_numerar = inc

    def creste(pana: date):
        nonlocal numerar, zi_numerar
        if dobanda and pana > zi_numerar:
            numerar *= Decimal(str((1 + float(dobanda)) ** ((pana - zi_numerar).days / ZILE_AN)))
        zi_numerar = max(zi_numerar, pana)

    def cumpara(z):
        nonlocal numerar, q, platit_lot, zi_lot, ordine
        creste(z.data)
        q = int(numerar / (z.inchidere_ajustata * LOC_COMISIOANE))
        c = costuri.cumparare(profil, q, z.inchidere_ajustata, curs=curs)
        numerar -= c.total
        platit_lot, zi_lot, ordine = c.total, z.data, ordine + 1

    def vinde(z, iesire: bool):
        nonlocal numerar, q, ordine, zi_numerar
        v = costuri.vanzare(profil, q, z.inchidere_ajustata, curs=curs)
        rata = IMPOZIT_PESTE_AN if (z.data - zi_lot).days >= ZILE_AN else IMPOZIT_SUB_AN
        numerar += v.total - rata * max(Decimal(0), v.total - platit_lot)
        q, ordine, zi_numerar = 0, ordine + 1, z.data
        if iesire and dobanda:
            numerar -= COST_FIDELIS * numerar

    if in_piata:
        cumpara(tinta_actiuni._zi_pret(zile, inc))
    for z in zile:
        if not inc < z.data <= sf or z.data not in executii:
            continue
        vrea = executii[z.data]
        if vrea and not in_piata:
            cumpara(z)
        elif not vrea and in_piata:
            vinde(z, iesire=True)
        in_piata = vrea
    if in_piata:
        vinde(tinta_actiuni._zi_pret(zile, sf), iesire=False)
    else:
        creste(sf)
    return float(numerar / suma - 1), ordine


def masoara(zile: list, azi: date, profil: costuri.Profil, curs: Decimal, luni: int, dobanda: Decimal) -> Rezultat:
    sem = semnale(zile, luni)
    ff = tinta_actiuni.ferestre(azi, min(sem))
    rez, ordine = [], []
    for inc, sf in ff:
        x, n = fereastra(zile, sem, inc, sf, profil, curs, dobanda)
        rez.append(x)
        ordine.append(n)
    eticheta = "mereu în piață" if luni == 0 else f"media pe {luni} luni"
    return Rezultat(luni, dobanda, Tinta(eticheta, f"{100 * dobanda:.1f}% în afară".replace(".", ","), rez,
                                         ff[0][0] if ff else None), tuple(ordine))


def imparte(r: Rezultat, prima_zi: date, azi: date) -> tuple[Tinta, Tinta]:
    """Ferestrele care încep înainte de `SEPARARE` (alegerea) și celelalte (judecata)."""
    ff = tinta_actiuni.ferestre(azi, prima_zi)
    a = [x for (inc, _), x in zip(ff, r.tinta.ferestre) if inc < SEPARARE]
    b = [x for (inc, _), x in zip(ff, r.tinta.ferestre) if inc >= SEPARARE]
    return (Tinta(r.tinta.simbol, r.tinta.fel, a, r.tinta.prima),
            Tinta(r.tinta.simbol, r.tinta.fel, b, SEPARARE))


def calculeaza(dosar=istoric_actiuni.DOSAR, curs: Decimal | None = None):
    zile = istoric_actiuni.citeste(TITLU, dosar)
    azi = zile[-1].data
    if curs is None:
        curs = curs_bnr.incarca().curs("EUR", azi, curs_bnr.IN_ZIUA).valoare
    profil = costuri.incarca_profiluri()[PROFIL]
    rez = [masoara(zile, azi, profil, curs, n, d) for n in (0,) + LUNI_MEDIE for d in DOBANZI]
    # aceleași ferestre pentru toate: cele care au semnal la cea mai lungă medie
    prima = max(r.tinta.prima for r in rez)
    egal = []
    for r in rez:
        ff = tinta_actiuni.ferestre(azi, r.tinta.prima)
        pastrate = [i for i, (inc, _) in enumerate(ff) if inc >= prima]
        egal.append(Rezultat(r.luni, r.dobanda, Tinta(r.tinta.simbol, r.tinta.fel,
                                                      [r.tinta.ferestre[i] for i in pastrate], prima),
                             tuple(r.ordine[i] for i in pastrate)))
    return azi, curs, prima, egal


def _rand(t: Tinta, ordine: int | None = None) -> str:
    p, s = tinta_actiuni._p, tinta_actiuni._s
    if not t.ferestre:
        return f"| {t.simbol} | {t.fel} | 0 |" + " — |" * 8
    return (f"| {t.simbol} | {t.fel} | {len(t.ferestre)} | {p(t.parte(lambda v: v < 0))} | "
            f"{p(t.parte(lambda v: v < tinta_actiuni.FIDELIS))} | "
            f"{p(t.parte(lambda v: v >= tinta_actiuni.TINTA_MIN))} | {p(t.parte(lambda v: v >= tinta_actiuni.TINTA_MAX))} | "
            f"{s(t.mediana)} | {s(min(t.ferestre))} | {s(max(t.ferestre))} |" + (f" {ordine} |" if ordine is not None
                                                                              else ""))


def raport(azi: date, curs: Decimal, prima: date, rez: list) -> list[str]:
    cap = ("| regula | în afara pieței | ferestre | sub 0 | sub Fidelis | peste 20% | peste 30% | mediana | cea mai rea "
           "| cea mai bună |")
    rr = [f"Exercițiu, netestat. Trendul pe {TITLU}, ferestre de 12 luni de la {prima:%m.%Y} până la {azi:%d.%m.%Y}, "
          f"15.000 lei, net după comisioane și impozit (fixul la {curs} lei/euro). Prețul TVBETETF include dividendele "
          f"reinvestite. {len(LUNI_MEDIE)} medii × {len(DOBANZI)} dobânzi încercate.", "",
          "Toate ferestrele:", "", cap + " ordine |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    rr += [_rand(r.tinta, r.schimbari) for r in rez]
    for titlu, k in ((f"Alegerea: ferestrele care încep înainte de {SEPARARE:%d.%m.%Y}", 0),
                     (f"Judecata: ferestrele care încep de la {SEPARARE:%d.%m.%Y}", 1)):
        rr += ["", titlu + ":", "", cap, "|---|---|---|---|---|---|---|---|---|---|"]
        rr += [_rand(imparte(r, prima, azi)[k]) for r in rez]
    i = aleasa(rez, prima, azi)
    rr += ["", "Aleasă după criteriul (c) pe ferestrele de alegere (reperul: ținerea, mereu în piață): " +
           (f"{rez[i].tinta.simbol}, {rez[i].tinta.fel}." if i is not None else "niciuna nu trece de prag.")]
    return rr


def aleasa(rez: list, prima: date, azi: date) -> int | None:
    """Indicele variantei alese după `tinta_actiuni.alege`, pe ferestrele de alegere; reperul e ținerea (N = 0)."""
    variante = [imparte(r, prima, azi)[0] for r in rez if r.luni]
    indici = [i for i, r in enumerate(rez) if r.luni]
    reper = next(imparte(r, prima, azi)[0] for r in rez if r.luni == 0)
    t = tinta_actiuni.alege(variante, reper)
    return None if t is None else indici[variante.index(t)]


def main(argv) -> int:
    azi, curs, prima, rez = calculeaza()
    print("\n".join(raport(azi, curs, prima, rez)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
