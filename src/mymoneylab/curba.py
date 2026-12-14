"""Zona 7: curba de randament Fidelis în lei, zi cu zi, și abaterea fiecărei emisiuni față de ea.

Pe fiecare zi de bursă din istoricul lipit (`istoric_lipit.py`), numai emisiunile din 2025 încoace, în lei,
tranzacționate în ziua aceea pe REGT (un preț vechi nu intră):
  - randamentul: la prețul de închidere, cu decontarea T+2 (`randament.py`, zona 3); unde dobânda
    refuză (perioada fără cupon fără data de referință), emisiunea lipsește din ziua aceea,
    numărată;
  - durata: anii rămași, t = (scadența − decontarea) / 365 de zile;
  - curba: Nelson-Siegel cu λ fixat,
        y(t) = b0 + b1 · f1(t) + b2 · f2(t),  f1 = (1 − e^(−λt)) / (λt),  f2 = f1 − e^(−λt),
    cu λ = 0,0609 pe lună = 0,7308 pe an (Diebold și Li, 2006: curbura are maximul la 30 de luni),
    potrivită prin cele mai mici pătrate, nemponderat, pe randamente. Cu λ fixat, potrivirea e liniară
    (trei ecuații), deci exactă și la fel de la o zi la alta; b0 e nivelul lung, b0 + b1 capătul scurt.
    O zi cu mai puțin de 4 emisiuni sau 3 durate diferite nu are curbă (motivul se spune);
  - abaterea: randamentul emisiunii − y(t), în puncte procentuale (pozitivă: peste curbă); și în lei pe
    titlu, prețul net la randamentul curbei − prețul de închidere (pozitivă: titlul costă mai puțin decât
    l-ar pune curba, adică „ieftin”).
Curba se citește numai între cea mai scurtă și cea mai lungă durată a zilei; în afara lor, „—”.

`+1 p.`: emisiunea are cuponul cu exact 1 punct peste o altă emisiune cu aceeași scadență (seriile din
aceeași ediție; `docs/Exercitii-teorie.md`, 5: „un tip de emisiune pe care nu-l poate cumpăra oricine”).
E un semn din date, nu o judecată: dacă o abatere e moment sau capcană de lichiditate judecă autorul.

`py -m mymoneylab.curba [AAAA-LL-ZZ]`: ziua (implicit, cea mai nouă), cu fiecare emisiune.
`py -m mymoneylab.curba --zile`: curba pe fiecare zi. `py -m mymoneylab.curba --emisiuni`: abaterea pe
fiecare emisiune, pe toate zilele ei.
"""
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from statistics import median

from mymoneylab import emisiuni, istoric_bvb, istoric_lipit, randament, zile_bursa
from mymoneylab.dobanda import ZILE_AN
from mymoneylab.exercitiu_sub_piata import zile_bursa_reg
from mymoneylab.forma import zi_ro

LAMBDA = Decimal("0.0609") * 12        # pe an
MIN_EMISIUNI, MIN_DURATE = 4, 3
REPERE = (1, 2, 3, 5, Decimal("9.5"))  # ani, pentru tabelul pe zile; cea mai lungă emisiune are sub 10


@dataclass(frozen=True)
class Punct:
    simbol: str
    durata: Decimal       # ani rămași de la decontare
    randament: Decimal    # %
    pret: Decimal         # închiderea, lei pe titlu
    volum: int
    decontare: date


@dataclass(frozen=True)
class Curba:
    b0: Decimal
    b1: Decimal
    b2: Decimal
    t_min: Decimal
    t_max: Decimal

    def __call__(self, t: Decimal) -> Decimal:
        f1, f2 = incarcari(t)
        return self.b0 + self.b1 * f1 + self.b2 * f2

    def in_interval(self, t) -> bool:
        return self.t_min <= t <= self.t_max


@dataclass(frozen=True)
class Abatere:
    punct: Punct
    pe_curba: Decimal       # y(t), %
    puncte: Decimal         # randament − y(t)
    lei: Decimal            # prețul la y(t) − închiderea, pe titlu


def incarcari(t: Decimal) -> tuple:
    x = LAMBDA * t
    e = (-x).exp()
    f1 = (1 - e) / x
    return f1, f1 - e


def _rezolva(a, b):
    """Sistemul liniar a · x = b, prin eliminare Gauss cu pivot parțial."""
    n = len(b)
    m = [list(r) + [v] for r, v in zip(a, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda k: abs(m[k][i]))
        if m[p][i] == 0:
            raise ValueError("sistem singular")
        m[i], m[p] = m[p], m[i]
        for k in range(i + 1, n):
            f = m[k][i] / m[i][i]
            m[k] = [x - f * y for x, y in zip(m[k], m[i])]
    x = [Decimal(0)] * n
    for i in reversed(range(n)):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def potriveste(puncte) -> Curba:
    """Nelson-Siegel cu λ fixat, prin cele mai mici pătrate, pe (durata, randamentul)."""
    if len(puncte) < MIN_EMISIUNI or len({p.durata for p in puncte}) < MIN_DURATE:
        raise ValueError(f"{len(puncte)} emisiuni, {len({p.durata for p in puncte})} durate: trebuie cel "
                         f"puțin {MIN_EMISIUNI} emisiuni și {MIN_DURATE} durate")
    x = [(Decimal(1),) + incarcari(p.durata) for p in puncte]
    xtx = [[sum(r[i] * r[j] for r in x) for j in range(3)] for i in range(3)]
    xty = [sum(r[i] * p.randament for r, p in zip(x, puncte)) for i in range(3)]
    b0, b1, b2 = _rezolva(xtx, xty)
    return Curba(b0, b1, b2, min(p.durata for p in puncte), max(p.durata for p in puncte))


def cupon_majorat(lista) -> set:
    """Emisiunile cu cuponul exact 1 punct peste o altă emisiune cu aceeași scadență."""
    pe_scadenta = defaultdict(set)
    for l in lista.values():
        pe_scadenta[l.emisiune.scadenta].add(l.emisiune.cupon)
    return {s for s, l in lista.items() if l.emisiune.cupon - 1 in pe_scadenta[l.emisiune.scadenta]}


def puncte_pe_zile(dosar=istoric_bvb.DOSAR, numai_zilele=None):
    """{zi: [Punct]} și numărul închiderilor refuzate de randament, pe emisiune; cu `numai_zilele`, numai
    zilele acelea (toate zilele cer ~1,5 minute)."""
    lista, calendar = emisiuni.din_2025(emisiuni.incarca()), zile_bursa.incarca()
    pe_zi, refuzate = defaultdict(list), defaultdict(int)
    for s in istoric_lipit.simboluri(dosar):
        if s not in lista:
            continue
        e = lista[s].emisiune
        for z in zile_bursa_reg(istoric_lipit.incarca(s, dosar)):
            if numai_zilele is not None and z.zi not in numai_zilele:
                continue
            dec = calendar.decontare(z.zi)
            try:
                y = randament.randament(e, z.inchidere, dec)
            except ValueError:
                refuzate[s] += 1
                continue
            pe_zi[z.zi].append(Punct(s, Decimal((e.scadenta - dec).days) / ZILE_AN, y, z.inchidere, z.volum, dec))
    return dict(pe_zi), dict(refuzate)


def abateri(puncte, curba: Curba, lista) -> list:
    rezultat = []
    for p in sorted(puncte, key=lambda p: (p.durata, p.simbol)):
        y = curba(p.durata)
        lei = randament.pret_net(lista[p.simbol].emisiune, y, p.decontare) - p.pret
        rezultat.append(Abatere(p, y, p.randament - y, lei))
    return rezultat


def curbe(pe_zi) -> tuple:
    """{zi: Curba} și {zi: motivul} pentru zilele fără curbă."""
    rezultat, fara = {}, {}
    for zi, puncte in sorted(pe_zi.items()):
        try:
            rezultat[zi] = potriveste(puncte)
        except ValueError as ex:
            fara[zi] = str(ex)
    return rezultat, fara


def toate_abaterile(pe_zi, curbe_, lista) -> dict:
    """{simbol: [(zi, Abatere)]}, pe zilele cu curbă."""
    rezultat = defaultdict(list)
    for zi, c in curbe_.items():
        for a in abateri(pe_zi[zi], c, lista):
            rezultat[a.punct.simbol].append((zi, a))
    return dict(rezultat)


def _f(x, z=2, semn=False) -> str:
    return f"{x:+.{z}f}" if semn else f"{x:.{z}f}"


def _zi(zi, pe_zi, curbe_, fara, lista, majorate) -> None:
    if zi not in pe_zi:
        print(f"{zi_ro(zi)}: nicio emisiune tranzacționată")
        return
    if zi in fara:
        print(f"{zi_ro(zi)}: fără curbă — {fara[zi]}")
        return
    c = curbe_[zi]
    print(f"Curba din {zi_ro(zi)}, la închidere, decontare T+2; Nelson-Siegel, λ = {LAMBDA} pe an:")
    print(f"  y(t) = {_f(c.b0, 4)} {_f(c.b1, 4, True)}·f1(t) {_f(c.b2, 4, True)}·f2(t), "
          f"pe {len(pe_zi[zi])} emisiuni, t între {_f(c.t_min)} și {_f(c.t_max)} ani")
    ab = abateri(pe_zi[zi], c, lista)
    print(f"  abaterea pătratică medie: {_f((sum(a.puncte ** 2 for a in ab) / len(ab)).sqrt(), 3)} puncte")
    print(f"  {'emisiunea':9s} {'t, ani':>6s} {'randament':>9s} {'curba':>7s} {'abaterea':>8s} {'în lei':>7s} "
          f"{'închidere':>9s} {'volum':>6s}")
    for a in ab:
        p = a.punct
        semn = "  +1 p." if p.simbol in majorate else ""
        print(f"  {p.simbol:9s} {_f(p.durata):>6s} {_f(p.randament, 3):>9s} {_f(a.pe_curba, 3):>7s} "
              f"{_f(a.puncte, 3, True):>8s} {_f(a.lei, 2, True):>7s} {str(p.pret):>9s} {p.volum:>6d}{semn}")


def main(argv) -> int:
    lista = emisiuni.din_2025(emisiuni.incarca())
    pe_zi, refuzate = puncte_pe_zile()
    curbe_, fara = curbe(pe_zi)
    majorate = cupon_majorat(lista)
    if argv[:1] == ["--zile"]:
        print(f"Curba pe zile, Nelson-Siegel, λ = {LAMBDA} pe an; y la t ani, numai în intervalul zilei.")
        print(f"{'ziua':10s} {'n':>3s} " + " ".join(f"{f'y({t})':>6s}" for t in REPERE) + "   b0      b1      b2")
        for zi in sorted(pe_zi):
            if zi in fara:
                print(f"{zi_ro(zi)} {len(pe_zi[zi]):3d}  fără curbă — {fara[zi]}")
                continue
            c = curbe_[zi]
            ys = " ".join(f"{_f(c(Decimal(t)), 2):>6s}" if c.in_interval(t) else f"{'—':>6s}" for t in REPERE)
            print(f"{zi_ro(zi)} {len(pe_zi[zi]):3d} {ys}  {_f(c.b0, 3)} {_f(c.b1, 3, True)} {_f(c.b2, 3, True)}")
    elif argv[:1] == ["--emisiuni"]:
        print("Abaterea de la curbă pe fiecare emisiune, pe zilele ei cu curbă: mediana în puncte și în lei pe "
              "titlu, cât din zile peste curbă (randament mai mare), prima și ultima zi.")
        toate = toate_abaterile(pe_zi, curbe_, lista)
        for s in sorted(toate, key=lambda s: (lista[s].emisiune.scadenta, s)):
            r = toate[s]
            peste = sum(1 for _, a in r if a.puncte > 0)
            semn = "  +1 p." if s in majorate else ""
            print(f"{s:7s} {len(r):4d} zile  {_f(median(a.puncte for _, a in r), 3, True):>7s} p.  "
                  f"{_f(median(a.lei for _, a in r), 2, True):>6s} lei  peste {round(100 * peste / len(r)):3d}%  "
                  f"{zi_ro(r[0][0])} … {zi_ro(r[-1][0])}{semn}")
    else:
        zi = date.fromisoformat(argv[0]) if argv else max(pe_zi)
        _zi(zi, pe_zi, curbe_, fara, lista, majorate)
    print(f"Zile: {len(pe_zi)}, cu curbă {len(curbe_)}; închideri refuzate de randament: {sum(refuzate.values())} "
          f"(" + ", ".join(f"{s} {n}" for s, n in sorted(refuzate.items())) + ")")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
    sys.exit(main(sys.argv[1:]))
