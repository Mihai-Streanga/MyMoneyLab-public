"""Exercițiu, netestat: nucleul plus partea activă — o parte din bani ținută în TVBETETF, restul în momentum.

Strategia 11 din `docs/Strategii-actiuni.md`. Pe fiecare fereastră de 12 luni a exercițiului de momentum
(`exercitiu_momentum_actiuni`: aceleași ferestre, din 01.2019, cu dividende, fără FP), din 15.000 de lei:
  - **nucleul**: `w` × 15.000 de lei în TVBETETF, cumpărat la început și vândut la sfârșit (`tinta_actiuni._lei`:
    comisioanele profilului `tvbetetf`, impozitul 3% sau 6% pe câștig);
  - **partea activă**: (1 − `w`) × 15.000 de lei în varianta de momentum (`exercitiu_momentum_actiuni.fereastra`, cu
    suma ei);
  - net = (primit din nucleu după impozit + numerarul de la sfârșit al părții active) / 15.000 − 1; impozitul pe
    fiecare parte, fără compensarea pierderilor dintre ele.

**Variantele, numite înainte de orice cifră (8.11.2026, seara):** w ∈ `NUCLEU` (30%, 50%, 70% în TVBETETF) × partea
activă ∈ `ACTIVE`, cele două variante de momentum alese deja după criteriul (c) pe ferestrele de alegere: „5 titluri,
12 luni, la 4 luni” (dintre toate 30) și „10 titluri, 6 luni, la 6 luni” (familia autorului, 10 din 20). 6 variante.
Alegerea: criteriul (c) (`tinta_actiuni.alege`) pe ferestrele care încep înainte de `SEPARARE`, cu reperul **TVBETETF
ținut** (piața, cu dividendele reinvestite), pe aceleași ferestre; judecata pe celelalte. Reperele din tabel:
TVBETETF ținut și coșul celor 20, ținut.

`py -m mymoneylab.exercitiu_nucleu_actiuni`.
"""
import sys
from dataclasses import dataclass
from decimal import Decimal

from mymoneylab import costuri, curs_bnr, dividende_bvb, exercitiu_momentum_actiuni as em, istoric_actiuni, tinta_actiuni
from mymoneylab import univers
from mymoneylab.exercitiu_trend_actiuni import PROFIL, SEPARARE, TITLU, _rand
from mymoneylab.tinta_actiuni import SUMA, Tinta, _zi_pret

NUCLEU = (Decimal("0.3"), Decimal("0.5"), Decimal("0.7"))
ACTIVE = ((5, 12, 4), (10, 6, 6))          # (titluri, luni de randament, schimbarea la câte luni)


@dataclass(frozen=True)
class Rezultat:
    eticheta: str
    tinta: Tinta


def nucleu(zile: list, profil, inc, sf, curs: Decimal, suma: Decimal) -> tuple[Decimal, Decimal]:
    """(plătit, primit după impozit) pentru TVBETETF ținut de la `inc` la `sf`, cu `suma` lei."""
    a, b = _zi_pret(zile, inc), _zi_pret(zile, sf)
    return tinta_actiuni._lei(profil, a.inchidere_ajustata, b.inchidere_ajustata, (b.data - a.data).days, curs, suma)


def fereastra(etf: list, profil_etf, serii: dict, profiluri: dict, inc, sf, curs: Decimal, w: Decimal,
              activa: tuple, suma: Decimal = SUMA, parte_activa=em.fereastra) -> float:
    n, luni, f = activa
    platit, primit = nucleu(etf, profil_etf, inc, sf, curs, suma * w)
    rest = suma * (1 - w)
    activ = parte_activa(serii, profiluri, inc, sf, curs, luni, f, n=n, suma=rest)[0] if rest > 0 else 0.0
    # numerarul nefolosit din nucleu (suma × w − plătit, sub un titlu) rămâne bani, fără dobândă
    final = primit + (suma * w - platit) + rest * (1 + Decimal(str(activ)))
    return float(final / suma - 1)


def _eticheta(w: Decimal, activa: tuple) -> str:
    n, luni, f = activa
    return f"{int(w * 100)}% TVBETETF + {n} titluri, {luni} luni, la {f} luni"


def calculeaza(dosar=istoric_actiuni.DOSAR, curs: Decimal | None = None, plati=None):
    titluri = [t for t in univers.incarca() if t.fel == univers.ACTIUNE and t.simbol not in tinta_actiuni.FARA]
    serii = dividende_bvb.serii_cu_dividende({t.simbol: istoric_actiuni.citeste(t.simbol, dosar) for t in titluri},
                                             plati)
    etf = istoric_actiuni.citeste(TITLU, dosar)
    azi = max(z.data for zz in serii.values() for z in zz)
    if curs is None:
        curs = curs_bnr.incarca().curs("EUR", azi, curs_bnr.IN_ZIUA).valoare
    prof = costuri.incarca_profiluri()
    profiluri = {t.simbol: prof[univers.profil(t)] for t in titluri}
    prima_zi = em._luni_inapoi(min(zz[0].data for zz in serii.values() if zz), -(12 + max(em.LUNI_RANDAMENT) + 1))
    ff = tinta_actiuni.ferestre(azi, prima_zi)
    tinut = [fereastra(etf, prof[PROFIL], serii, profiluri, inc, sf, curs, Decimal(1), ACTIVE[0]) for inc, sf in ff]
    rez = [Rezultat("TVBETETF ținut", Tinta("TVBETETF ținut", "—", tinut, ff[0][0]))]
    cos = tinta_actiuni.cos(serii, profiluri, azi, curs, em.LICHIDE)
    rez.append(Rezultat(f"coș {em.LICHIDE} ținut", Tinta(f"coș {em.LICHIDE} ținut", "—", [
        x for (inc, _), x in zip(tinta_actiuni.ferestre(azi, cos.prima), cos.ferestre) if inc >= ff[0][0]], ff[0][0])))
    for activa in ACTIVE:
        for w in NUCLEU:
            e = _eticheta(w, activa)
            rez.append(Rezultat(e, Tinta(e, "—", [fereastra(etf, prof[PROFIL], serii, profiluri, inc, sf, curs, w,
                                                            activa) for inc, sf in ff], ff[0][0])))
    return azi, curs, ff, rez


def _parte(r: Rezultat, ff: list, cond) -> Tinta:
    return Tinta(r.tinta.simbol, r.tinta.fel, [x for (inc, _), x in zip(ff, r.tinta.ferestre) if cond(inc)], None)


def aleasa(rez: list, ff: list) -> Rezultat | None:
    reper = _parte(rez[0], ff, lambda d: d < SEPARARE)
    variante = [r for r in rez[2:]]
    t = tinta_actiuni.alege([_parte(r, ff, lambda d: d < SEPARARE) for r in variante], reper)
    return None if t is None else next(r for r in variante if r.tinta.simbol == t.simbol)


def raport(azi, curs: Decimal, ff: list, rez: list) -> list[str]:
    cap = "| regula | — | ferestre | sub 0 | sub Fidelis | peste 20% | peste 30% | mediana | cea mai rea | cea mai bună |"
    sep = "|---|---|---|---|---|---|---|---|---|---|"
    rr = [f"Exercițiu, netestat. Nucleul (TVBETETF) plus partea activă (momentum), ferestre de 12 luni de la "
          f"{ff[0][0]:%m.%Y} până la {azi:%d.%m.%Y}, 15.000 lei, net după comisioane și impozit (fixul la {curs} "
          f"lei/euro); {tinta_actiuni.DIV}. {len(NUCLEU)} × {len(ACTIVE)} variante încercate.", ""]
    for titlu, cond in (("Toate ferestrele", lambda d: True),
                        (f"Alegerea: ferestrele care încep înainte de {SEPARARE:%d.%m.%Y}", lambda d: d < SEPARARE),
                        (f"Judecata: ferestrele care încep de la {SEPARARE:%d.%m.%Y}", lambda d: d >= SEPARARE)):
        rr += [titlu + ":", "", cap, sep] + [_rand(_parte(r, ff, cond)) for r in rez] + [""]
    a = aleasa(rez, ff)
    rr.append("Aleasă după criteriul (c) pe ferestrele de alegere (reperul: TVBETETF ținut): " +
              (f"{a.eticheta}." if a else "niciuna nu trece de prag."))
    return rr


def main(argv) -> int:
    print("\n".join(raport(*calculeaza(plati=dividende_bvb.incarca()))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
