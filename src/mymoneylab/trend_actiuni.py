"""Trendul titlurilor din universul v2 și costul dus-întors al unui ordin, descriptiv, fără verdict.

A doua și a treia dimensiune strategică pe datele existente (`docs/Actiuni-ETF.md`, „Dimensiunile strategice”).

Pe fiecare titlu ales ca la corelație (tranzacții în cel puțin `corelatie_actiuni.PRAG_DATE` din zilele de bursă ale
ultimilor 2 ani), la ultima zi din istoric:
  - **randamentul pe N luni** = închiderea ajustată de azi / închiderea ajustată din ultima zi cu tranzacții de la
    sau dinainte de (azi − N luni) − 1. **Fără dividende**: ajustarea API-ului nu le include, deci la titlurile cu
    dividend mare randamentul real e mai mare;
  - **volatilitatea pe un an** = abaterea standard (de eșantion) a randamentelor săptămânale din ultimul an × √52;
  - **față de media pe 200** = închiderea ajustată / media închiderilor ajustate din ultimele 200 de zile cu
    tranzacții − 1;
  - **scăderea maximă pe un an** = cea mai mare cădere de la un vârf la un minim ulterior, pe închiderile ajustate
    zilnice ale ultimului an.

Costul dus-întors (`cost_dus_intors`): cumpărare și vânzare la același preț, pe profilul titlului, cu comisionul fix
la cursul BNR dat; procentul = (ce plătești − ce primești) / valoare. E pragul pe care trebuie să-l treacă un câștig.

`py -m mymoneylab.trend_actiuni`.
"""
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from math import sqrt
from statistics import stdev

from mymoneylab import corelatie_actiuni, costuri, curs_bnr, istoric_actiuni, lichiditate_actiuni, univers

LUNI = (1, 3, 6, 12)
ZILE_MEDIE = 200
SUME_ORDIN = (Decimal(1500), Decimal(3000), Decimal(15000))


@dataclass(frozen=True)
class Trend:
    simbol: str
    fel: str
    randament: dict          # luni -> float sau None (istoric prea scurt)
    volatilitate: float | None
    fata_de_medie: float | None
    scadere_maxima: float | None


def _luni_inapoi(d: date, luni: int) -> date:
    an, luna = divmod(d.year * 12 + d.month - 1 - luni, 12)
    luna += 1
    for zi in (d.day, 30, 29, 28):
        try:
            return date(an, luna, zi)
        except ValueError:
            continue


def pret_la(zile, d: date):
    """Închiderea ajustată din ultima zi cu tranzacții de la sau dinainte de `d`; None dacă istoricul începe după."""
    rez = None
    for z in zile:
        if z.data > d:
            break
        rez = z.inchidere_ajustata
    return rez


def scadere_maxima(preturi: list) -> float | None:
    if len(preturi) < 2:
        return None
    varf, cea_mai = preturi[0], 0.0
    for p in preturi:
        varf = max(varf, p)
        cea_mai = min(cea_mai, float(p / varf - 1))
    return cea_mai


def masoara(simbol: str, fel: str, zile: list, azi: date) -> Trend:
    zile = [z for z in zile if z.data <= azi]
    acum = zile[-1].inchidere_ajustata
    rand = {}
    for n in LUNI:
        p = pret_la(zile, _luni_inapoi(azi, n))
        rand[n] = float(acum / p - 1) if p else None
    an_in_urma = _luni_inapoi(azi, 12)
    ultimul_an = [z for z in zile if z.data > an_in_urma]
    sapt = corelatie_actiuni.preturi_saptamanale(zile, an_in_urma)
    chei = sorted(sapt)
    r = [x for x in corelatie_actiuni.randamente(sapt, chei) if x is not None]
    vol = stdev(r) * sqrt(52) if len(r) >= 20 and zile[0].data <= an_in_urma else None
    ultimele = [z.inchidere_ajustata for z in zile[-ZILE_MEDIE:]]
    medie = sum(ultimele) / len(ultimele) if len(ultimele) == ZILE_MEDIE else None
    return Trend(simbol=simbol, fel=fel, randament=rand, volatilitate=vol,
                 fata_de_medie=float(acum / medie - 1) if medie else None,
                 scadere_maxima=scadere_maxima([z.inchidere_ajustata for z in ultimul_an])
                 if zile[0].data <= an_in_urma else None)


def cost_dus_intors(profil: costuri.Profil, suma: Decimal, curs: Decimal, pret: Decimal = Decimal(10)) -> Decimal:
    """Procentul pierdut la cumpărare plus vânzare la același preț, pentru un ordin de `suma` lei (cantitatea
    întreagă la prețul `pret`; prețul contează numai prin rotunjirea cantității)."""
    q = int(suma / pret)
    c = costuri.cumparare(profil, q, pret, curs=curs)
    v = costuri.vanzare(profil, q, pret, curs=curs)
    return (c.total - v.total) / c.valoare


def calculeaza(ani: int = 2, dosar=istoric_actiuni.DOSAR, titluri=None):
    titluri = titluri or univers.incarca()
    lich = {x.simbol: x for x in lichiditate_actiuni.lichiditate(ani, dosar=dosar, titluri=titluri)}
    serii = {t.simbol: istoric_actiuni.citeste(t.simbol, dosar) for t in titluri}
    azi = max(z.data for zz in serii.values() for z in zz)
    alese = [t for t in titluri if lich[t.simbol].zile_cu_tranzactii >= corelatie_actiuni.PRAG_DATE *
             lich[t.simbol].zile_bursa]
    return azi, sorted((masoara(t.simbol, t.fel, serii[t.simbol], azi) for t in alese), key=lambda x: x.simbol)


def _p(x) -> str:
    return "—" if x is None else f"{100 * x:+.1f}%".replace(".", ",")


def raport(azi: date, trenduri: list, curs: curs_bnr.Curs) -> list[str]:
    prof = costuri.incarca_profiluri()
    rr = [f"Costul dus-întors (cumpărare + vânzare la același preț), cu fixul de 0,3 euro la {curs.valoare} lei "
          f"(BNR, publicat {curs.publicat:%d.%m.%Y}):", "",
          "| profil | " + " | ".join(f"{int(s):,} lei".replace(",", ".") for s in SUME_ORDIN) + " |",
          "|---|" + "---|" * len(SUME_ORDIN)]
    for k in ("actiuni_bvb", "etf_bvb", "tvbetetf"):
        rr.append(f"| {prof[k].nume} | " + " | ".join(f"{100 * cost_dus_intors(prof[k], s, curs.valoare):.2f}%"
                                                       .replace(".", ",") for s in SUME_ORDIN) + " |")
    rr += ["", f"Trendul la {azi:%d.%m.%Y}, {len(trenduri)} titluri (randamentele fără dividende):", "",
           "| titlu | fel | " + " | ".join(f"{n} {'lună' if n == 1 else 'luni'}" for n in LUNI) +
           " | volatilitatea pe un an | față de media pe 200 | scăderea maximă pe un an |",
           "|---|---|" + "---|" * (len(LUNI) + 3)]
    for t in trenduri:
        rr.append(f"| {t.simbol} | {t.fel} | " + " | ".join(_p(t.randament[n]) for n in LUNI) +
                  f" | {_p(t.volatilitate)} | {_p(t.fata_de_medie)} | {_p(t.scadere_maxima)} |")
    return rr


def main(argv) -> int:
    azi, tr = calculeaza()
    curs = curs_bnr.incarca().curs("EUR", azi, curs_bnr.IN_ZIUA)
    print("\n".join(raport(azi, tr, curs)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
