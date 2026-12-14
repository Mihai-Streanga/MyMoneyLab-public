"""Ținta autorului, pe istoric: cât de des a adus ținerea unui titlu un an întreg câștigul net cerut. Descriptiv.

Ținta (autorul): câștig net pe an de cel puțin **20%** (minimul), dezirabil **30%** (9.11.2026; înainte, 50%); sub ~7,7% (reperul
Fidelis, `docs/Trend-actiuni.md`) nu merită riscul de acțiune. Modulul acesta măsoară numai **ținerea** unui titlu
(cumpărat și vândut după 12 luni); strategiile active și combinațiile se măsoară după, pe aceleași ferestre și cu
aceeași formulă, ca să fie comparabile (`docs/Strategii-actiuni.md`).

Pe fiecare titlu ales ca la corelație (tranzacții în cel puțin `corelatie_actiuni.PRAG_DATE` din zilele de bursă ale
ultimilor 2 ani), pe tot istoricul descărcat (până la 10 ani):
  - **ferestrele**: câte una pe lună; sfârșitul = ultima zi din istoric minus k luni (k = 0, 1, 2, …), începutul = cu
    12 luni înainte; intră numai ferestrele care încep după prima zi a titlului;
  - **prețurile**: închiderea ajustată din ultima zi cu tranzacții de la sau dinainte de început, respectiv sfârșit
    (`trend_actiuni.pret_la`). **Fără dividende**: ajustarea API-ului nu le include;
  - **câștigul net**: cantitatea = partea întreagă din `SUMA` / prețul de cumpărare; plătit = totalul cumpărării,
    primit = totalul vânzării (`costuri`, pe profilul titlului, cu fixul de 0,3 euro la cursul `curs`);
    impozitul = rata × max(0, primit − plătit), cu rata 3% dacă între cele două zile de preț sunt cel puțin 365 de
    zile, altfel 6%; net = (primit − impozit − plătit) / plătit. Baza impozitului e citirea agentului (datoria 13).

`py -m mymoneylab.tinta_actiuni`.
"""
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from mymoneylab import (corelatie_actiuni, costuri, curs_bnr, dividende_bvb, istoric_actiuni, lichiditate_actiuni,
                        univers)
from mymoneylab.trend_actiuni import _luni_inapoi

TINTA_MIN = 0.20
TINTA_MAX = 0.30       # dezirabilul (autorul, 9.11.2026; înainte, maximul de 50%)
FIDELIS = 0.077
SUMA = Decimal(15000)
LUNI_TINERE = 12
DIV = ("cu dividendele nete reinvestite în ziua ex-dividend (bvb.ro, `dividende_bvb`; impozitul pe dividende al "
       "anului, 1% comision)")
IMPOZIT_SUB_AN = Decimal("0.06")
IMPOZIT_PESTE_AN = Decimal("0.03")
ZILE_AN = 365
COS = (5, 10)          # coșurile egale de reper: cele mai lichide 5 și 10 acțiuni
# Titlurile scoase din coșul de control: la FP, prețul a căzut pe 7.09.2023 de la 1,984 la 0,381 lei, ziua unei
# distribuții către acționari (suma, neverificată aici); seria ajustată din API nu scade distribuțiile, deci căderea
# apare ca pierdere care n-a existat.
FARA = ("FP",)
MIN_FERESTRE = 60       # 5 ani de ferestre lunare: sub ele, rezultatul e al ultimilor ani, nu al unui ciclu


@dataclass(frozen=True)
class Tinta:
    simbol: str
    fel: str
    ferestre: list          # câștigurile nete, de la cea mai veche fereastră
    prima: date | None      # începutul primei ferestre

    def parte(self, cond) -> float | None:
        return sum(1 for x in self.ferestre if cond(x)) / len(self.ferestre) if self.ferestre else None

    @property
    def mediana(self) -> float | None:
        f = sorted(self.ferestre)
        if not f:
            return None
        m = len(f) // 2
        return f[m] if len(f) % 2 else (f[m - 1] + f[m]) / 2


def _zi_pret(zile, d: date):
    rez = None
    for z in zile:
        if z.data > d:
            break
        rez = z
    return rez


def _lei(profil: costuri.Profil, p0: Decimal, p1: Decimal, zile_tinute: int, curs: Decimal,
         suma: Decimal) -> tuple[Decimal, Decimal]:
    """(plătit la cumpărare, primit la vânzare după impozit), în lei."""
    q = int(suma / p0)
    platit = costuri.cumparare(profil, q, p0, curs=curs).total
    primit = costuri.vanzare(profil, q, p1, curs=curs).total
    rata = IMPOZIT_PESTE_AN if zile_tinute >= ZILE_AN else IMPOZIT_SUB_AN
    return platit, primit - rata * max(Decimal(0), primit - platit)


def castig_net(profil: costuri.Profil, p0: Decimal, p1: Decimal, zile_tinute: int, curs: Decimal,
               suma: Decimal = SUMA) -> float:
    platit, primit = _lei(profil, p0, p1, zile_tinute, curs, suma)
    return float((primit - platit) / platit)


def ferestre(azi: date, prima_zi: date, luni: int = LUNI_TINERE) -> list[tuple[date, date]]:
    """(început, sfârșit) pentru fiecare fereastră lunară, de la cea mai veche; începutul de la `prima_zi` încolo."""
    rez, k = [], 0
    while True:
        sf = _luni_inapoi(azi, k)
        inc = _luni_inapoi(sf, luni)
        if inc < prima_zi:
            return rez[::-1]
        rez.append((inc, sf))
        k += 1


def masoara(simbol: str, fel: str, zile: list, azi: date, profil: costuri.Profil, curs: Decimal,
            luni: int = LUNI_TINERE) -> Tinta:
    zile = [z for z in zile if z.data <= azi]
    rez = []
    ff = ferestre(azi, zile[0].data, luni)
    for inc, sf in ff:
        a, b = _zi_pret(zile, inc), _zi_pret(zile, sf)
        rez.append(castig_net(profil, a.inchidere_ajustata, b.inchidere_ajustata, (b.data - a.data).days, curs))
    return Tinta(simbol=simbol, fel=fel, ferestre=rez, prima=ff[0][0] if ff else None)


def cos(serii: dict, profiluri: dict, azi: date, curs: Decimal, n: int, luni: int = LUNI_TINERE,
        suma: Decimal = SUMA, nume: str | None = None) -> Tinta:
    """Coșul egal: la începutul fiecărei ferestre, cele `n` titluri din `serii` cu cea mai mare valoare tranzacționată
    în cele 12 luni de dinainte (numai zilele până la început, deci fără privire în viitor), câte `suma` / n lei
    fiecare, ținute până la sfârșit. Net = (Σ primit după impozit − Σ plătit) / Σ plătit; impozitul pe fiecare titlu
    cu câștig, fără compensarea pierderilor între titluri. `profiluri`: simbol → profil de cost."""
    prima_zi = _luni_inapoi(min(zz[0].data for zz in serii.values() if zz), -luni)   # un an pe care să se aleagă
    rez, prima = [], None
    for inc, sf in ferestre(azi, prima_zi, luni):
        de_la = _luni_inapoi(inc, luni)
        val = {s: sum(z.valoare for z in zz if de_la < z.data <= inc) for s, zz in serii.items()}
        alese = [s for s in sorted(val, key=lambda s: (-val[s], s)) if val[s] > 0][:n]
        if len(alese) < n:
            continue
        platit = primit = Decimal(0)
        for s in alese:
            a, b = _zi_pret(serii[s], inc), _zi_pret(serii[s], sf)
            x, y = _lei(profiluri[s], a.inchidere_ajustata, b.inchidere_ajustata, (b.data - a.data).days, curs,
                        suma / n)
            platit, primit = platit + x, primit + y
        rez.append(float((primit - platit) / platit))
        prima = prima or inc
    return Tinta(simbol=nume or f"coș {n}", fel="acțiuni", ferestre=rez, prima=prima)


def calculeaza(ani: int = 2, dosar=istoric_actiuni.DOSAR, titluri=None, curs: Decimal | None = None, plati=None):
    """`plati`: simbol → dividende (`dividende_bvb.incarca`), reinvestite nete în serie; `None`: fără dividende."""
    titluri = titluri or univers.incarca()
    lich = {x.simbol: x for x in lichiditate_actiuni.lichiditate(ani, dosar=dosar, titluri=titluri)}
    serii = dividende_bvb.serii_cu_dividende({t.simbol: istoric_actiuni.citeste(t.simbol, dosar) for t in titluri},
                                             plati)
    azi = max(z.data for zz in serii.values() for z in zz)
    if curs is None:
        curs = curs_bnr.incarca().curs("EUR", azi, curs_bnr.IN_ZIUA).valoare
    prof = costuri.incarca_profiluri()
    alese = [t for t in titluri if lich[t.simbol].zile_cu_tranzactii >= corelatie_actiuni.PRAG_DATE *
             lich[t.simbol].zile_bursa]
    actiuni = {t.simbol: serii[t.simbol] for t in titluri if t.fel == univers.ACTIUNE}
    prof_act = {t.simbol: prof[univers.profil(t)] for t in titluri if t.fel == univers.ACTIUNE}
    repere = [cos(actiuni, prof_act, azi, curs, n) for n in COS]
    fara = {k: v for k, v in actiuni.items() if k not in FARA}
    repere += [cos(fara, prof_act, azi, curs, n, nume=f"coș {n} fără {', '.join(FARA)}") for n in COS]
    return azi, curs, repere, sorted((masoara(t.simbol, t.fel, serii[t.simbol], azi, prof[univers.profil(t)], curs)
                              for t in alese), key=lambda x: (-(x.parte(lambda v: v >= TINTA_MIN) or 0), x.simbol))


def alege(variante: list, reper: Tinta) -> Tinta | None:
    """Criteriul (c) al autorului (deciziile închise (private), 8.11.2026), pe ferestrele de alegere: dintre variantele care
    nu au mai multe ferestre sub 0 decât `reper` (piața ținută din același exercițiu), cea cu partea cea mai mare de
    ferestre peste `TINTA_MIN`; la egalitate, mediana mai mare, apoi mai puține ferestre sub 0, apoi ordinea dată.
    None dacă nicio variantă nu trece de prag."""
    prag = reper.parte(lambda v: v < 0)
    bune = [(i, t) for i, t in enumerate(variante) if t.ferestre and t.parte(lambda v: v < 0) <= prag]
    if not bune:
        return None
    return min(bune, key=lambda it: (-it[1].parte(lambda v: v >= TINTA_MIN), -it[1].mediana,
                                     it[1].parte(lambda v: v < 0), it[0]))[1]


def _p(x) -> str:
    return "—" if x is None else f"{100 * x:.0f}%"


def _s(x) -> str:
    return "—" if x is None else f"{100 * x:+.1f}%".replace(".", ",")


def _rand(t: Tinta) -> str:
    if not t.ferestre:
        return f"| {t.simbol} | {t.fel} | 0 | — | — | — | — | — | — | — | — | — |"
    return (f"| {t.simbol} | {t.fel} | {len(t.ferestre)} | {t.prima:%m.%Y} | {_p(t.parte(lambda v: v < 0))} | "
            f"{_p(t.parte(lambda v: v < FIDELIS))} | {_p(t.parte(lambda v: TINTA_MIN <= v < TINTA_MAX))} | "
            f"{_p(t.parte(lambda v: v >= TINTA_MAX))} | {_p(t.parte(lambda v: v >= TINTA_MIN))} | {_s(t.mediana)} | "
            f"{_s(min(t.ferestre))} | {_s(max(t.ferestre))} |")


def raport(azi: date, curs: Decimal, tinte: list, repere: list = (), dividende: bool = False) -> list[str]:
    suma = f"{int(SUMA):,}".replace(",", ".")
    cap = [f"| titlu | fel | ferestre | de la | sub 0 | sub Fidelis ({_s(FIDELIS)}) | {_p(TINTA_MIN)}–{_p(TINTA_MAX)} | "
           f"peste {_p(TINTA_MAX)} | peste {_p(TINTA_MIN)} | mediana | cea mai rea | cea mai bună |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    lungi = [t for t in tinte if len(t.ferestre) >= MIN_FERESTRE]
    scurte = [t for t in tinte if len(t.ferestre) < MIN_FERESTRE]
    return ([f"Ținerea 12 luni, ferestre lunare până la {azi:%d.%m.%Y}, {suma} lei pe titlu, net după comisioane, "
             f"ASF și impozit (fixul la {curs} lei/euro); {DIV if dividende else 'fără dividende'}. {len(tinte)} "
             f"titluri, de la cel mai des peste {_p(TINTA_MIN)}.", "",
             "Coșurile egale de reper (cele mai lichide acțiuni din anul de dinainte, fiecare cu partea ei din sumă):",
             ""] + cap + [_rand(t) for t in repere] +
            ["", f"Cu cel puțin {MIN_FERESTRE} de ferestre (5 ani), {len(lungi)} titluri:", ""] + cap +
            [_rand(t) for t in lungi] +
            ["", f"Cu istoric mai scurt, {len(scurte)} titluri (ferestrele cad mai ales în anii de creștere de după "
                 f"2023; nu se compară cu cele de mai sus):", ""] + cap + [_rand(t) for t in scurte])


def main(argv) -> int:
    """`py -m mymoneylab.tinta_actiuni [--fara-dividende]`: implicit cu dividendele de pe bvb.ro."""
    fara = "--fara-dividende" in argv
    azi, curs, repere, tinte = calculeaza(plati=None if fara else dividende_bvb.incarca())
    print("\n".join(raport(azi, curs, tinte, repere, not fara)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
