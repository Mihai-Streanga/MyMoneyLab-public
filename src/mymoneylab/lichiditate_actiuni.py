"""Lichiditatea acțiunilor și ETF-urilor din universul v2, la câteva sume, pe istoricul din `istoric_actiuni`.

Aceeași măsură ca la Fidelis (`lichiditate.py`, zona 5), adaptată:
  - **zilele de bursă** = zilele în care a tranzacționat cel puțin un titlu din univers (calendarul BVB din depozit
    are numai 2026); o zi de bursă fără rândul titlului e o zi fără tranzacții;
  - **fereastra** = ultimii `ani` ani până la cea mai nouă zi din istoric, sau de la prima zi a titlului, dacă e mai
    târziu (titlurile listate de curând);
  - **o zi acoperă suma S** dacă valoarea tranzacționată în ziua aceea ≥ S / (1 + c): cât cumpără autorul cu S lei,
    după comisionul c al profilului titlului. La Fidelis: volumul ≥ cantitatea autorului, aceeași inegalitate,
    scrisă pe volum. Pe valoare, merge și pe zilele de dinainte de redenumire, fără volum neajustat;
  - valoarea mediană pe zi, pe zilele cu tranzacții; cea mai lungă pauză, în zile de bursă consecutive fără tranzacții.

Ce nu acoperă: valoarea spune cât s-a schimbat într-o zi, nu cât stătea în registru la un preț; o zi acoperită nu
înseamnă că ordinul s-ar fi executat întreg la prețul mediu. Suma autorului pentru acțiuni și pragul nu se fixează
aici: le alege autorul din cifre.

`py -m mymoneylab.lichiditate_actiuni [ANI]`: tabelul, de la cel mai lichid titlu la cel mai subțire.
"""
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from statistics import median

from mymoneylab import costuri, istoric_actiuni, univers

SUME = (Decimal(2000), Decimal(5000), Decimal(10000), Decimal(15000), Decimal(20000))   # 15.000: suma autorului (8.11.2026)
ANI = 2


@dataclass(frozen=True)
class Lichiditate:
    simbol: str
    fel: str
    inceput: date
    zile_bursa: int
    zile_cu_tranzactii: int
    valoare_mediana: Decimal
    pauza: int
    acoperite: dict          # suma -> zile acoperite


def _ani_inapoi(d: date, ani: int) -> date:
    try:
        return d.replace(year=d.year - ani)
    except ValueError:
        return d.replace(year=d.year - ani, day=28)


def masoara(simbol: str, fel: str, zile: list, piata: list, comision: Decimal, sume=SUME) -> Lichiditate:
    """`zile`: rândurile titlului (`istoric_actiuni.Zi`); `piata`: zilele de bursă ale ferestrei, crescătoare."""
    if not piata:
        raise ValueError(f"{simbol}: fereastra n-are zile de bursă")
    pe_zi = {z.data: z for z in zile if piata[0] <= z.data <= piata[-1]}
    inceput = max(piata[0], min((z.data for z in zile), default=piata[0]))
    fereastra = [d for d in piata if d >= inceput]
    cu = [pe_zi[d] for d in fereastra if d in pe_zi]
    pauza = curent = 0
    for d in fereastra:
        curent = 0 if d in pe_zi else curent + 1
        pauza = max(pauza, curent)
    return Lichiditate(
        simbol=simbol, fel=fel, inceput=inceput, zile_bursa=len(fereastra), zile_cu_tranzactii=len(cu),
        valoare_mediana=Decimal(median([z.valoare for z in cu])) if cu else Decimal(0), pauza=pauza,
        acoperite={s: sum(1 for z in cu if z.valoare >= s / (1 + comision)) for s in sume})


def lichiditate(ani: int = ANI, sume=SUME, dosar=istoric_actiuni.DOSAR, titluri=None) -> list[Lichiditate]:
    titluri = titluri or univers.incarca()
    profiluri = costuri.incarca_profiluri()
    serii = {t.simbol: istoric_actiuni.citeste(t.simbol, dosar) for t in titluri}
    toate = sorted({z.data for zz in serii.values() for z in zz})
    if not toate:
        raise ValueError("istoricul e gol")
    de_la = _ani_inapoi(toate[-1], ani)
    piata = [d for d in toate if d > de_la]
    rez = [masoara(t.simbol, t.fel, serii[t.simbol], piata, profiluri[univers.profil(t)].comision, sume)
           for t in titluri]
    return sorted(rez, key=lambda x: (-x.valoare_mediana, x.simbol))


def _nr(x) -> str:
    return f"{int(x):,}".replace(",", ".")


def tabel(rez: list[Lichiditate], sume=SUME) -> list[str]:
    cap = ["titlu", "fel", "de la", "zile bursă", "cu tranzacții", "valoarea mediană", "pauza"] + \
          [f"acoperă {_nr(s)}" for s in sume]
    rr = ["| " + " | ".join(cap) + " |", "|" + "---|" * len(cap)]
    for x in rez:
        rr.append("| " + " | ".join([x.simbol, x.fel, x.inceput.strftime("%d.%m.%Y"), str(x.zile_bursa),
                                     str(x.zile_cu_tranzactii), _nr(x.valoare_mediana), str(x.pauza)] +
                                    [f"{100 * x.acoperite[s] / x.zile_bursa:.0f}%" for s in sume]) + " |")
    return rr


def rezumat(rez: list[Lichiditate], sume=SUME, praguri=(0.9, 0.5)) -> list[str]:
    """Câte titluri acoperă suma în cel puțin `prag` din zilele de bursă, pe fiecare sumă și fel."""
    rr = []
    for s in sume:
        for p in praguri:
            n = {f: sum(1 for x in rez if x.fel == f and x.acoperite[s] >= p * x.zile_bursa)
                 for f in (univers.ACTIUNE, univers.ETF)}
            rr.append(f"la {_nr(s)} lei, în ≥{p:.0%} din zile: {n[univers.ACTIUNE]} acțiuni, {n[univers.ETF]} ETF-uri")
    return rr


def main(argv) -> int:
    ani = int(argv[0]) if argv else ANI
    rez = lichiditate(ani)
    print("\n".join(tabel(rez)))
    print()
    print("\n".join(rezumat(rez)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
