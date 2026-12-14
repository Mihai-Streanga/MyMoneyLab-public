"""Cât de împreună se mișcă titlurile universului v2: corelația randamentelor săptămânale și grupurile care ies din ea.

Prima dimensiune strategică pe datele existente (`docs/Actiuni-ETF.md`, „Dimensiunile strategice”): varietatea
unui portofoliu nu se vede numai din eticheta de industrie, ci din cât de des scad titlurile împreună.

Formulele:
  - **titlurile**: cele cu tranzacții în cel puțin `PRAG_DATE` din zilele de bursă ale ferestrei
    (`lichiditate_actiuni`): un titlu tranzacționat rar dă randamente false, nu o corelație. Pragul e al datelor, nu
    pragul de lichiditate al autorului (acela rămâne al lui);
  - **prețul săptămânii** = închiderea ajustată din ultima zi cu tranzacții a săptămânii (luni–vineri, ISO); săptămânal,
    nu zilnic: la BVB multe titluri nu tranzacționează în fiecare zi, iar randamentele zilnice ale unor zile diferite
    scad corelația fără motiv;
  - **randamentul** săptămânii k = preț_k / preț_(k−1) − 1, numai când titlul are preț în amândouă;
  - **corelația** Pearson, pe săptămânile în care ambele titluri au randament; sub `MIN_SAPTAMANI` perechi, lipsește;
  - **grupurile**: legare medie (average linkage): se unesc pe rând cele două grupuri cu cea mai mare corelație medie
    între membrii lor, cât timp ea e cel puțin `PRAG_GRUP`.

Ce nu acoperă: ajustarea API-ului e fără dividende, deci săptămâna ex-dividend are o scădere care nu e pierdere;
corelația trecută nu garantează cea viitoare (în crize, corelațiile cresc); `PRAG_GRUP` = 0,5 e o alegere a
agentului, de văzut pe cifre.

`py -m mymoneylab.corelatie_actiuni [ANI]`.
"""
import sys
from datetime import date
from math import sqrt

from mymoneylab import istoric_actiuni, lichiditate_actiuni, univers

ANI = 2
PRAG_DATE = 0.9
MIN_SAPTAMANI = 40
PRAG_GRUP = 0.5
PIATA = "TVBETETF"      # ETF-ul pe BET, ca reper al pieței


def saptamana(d: date) -> tuple:
    an, sapt, _ = d.isocalendar()
    return an, sapt


def preturi_saptamanale(zile, de_la: date) -> dict:
    """Săptămâna → închiderea ajustată din ultima ei zi cu tranzacții (zilele, crescătoare)."""
    rez = {}
    for z in zile:
        if z.data > de_la:
            rez[saptamana(z.data)] = z.inchidere_ajustata
    return rez


def randamente(preturi: dict, saptamani: list) -> list:
    """Pe fiecare săptămână de după prima, randamentul sau None (lipsește prețul uneia dintre cele două)."""
    rez = []
    for a, b in zip(saptamani, saptamani[1:]):
        pa, pb = preturi.get(a), preturi.get(b)
        rez.append(float(pb / pa - 1) if pa and pb is not None else None)
    return rez


def pearson(x: list, y: list, minim: int = MIN_SAPTAMANI):
    p = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    if len(p) < minim:
        return None
    n = len(p)
    ma, mb = sum(a for a, _ in p) / n, sum(b for _, b in p) / n
    sab = sum((a - ma) * (b - mb) for a, b in p)
    saa = sum((a - ma) ** 2 for a, _ in p)
    sbb = sum((b - mb) ** 2 for _, b in p)
    if not saa or not sbb:
        return None
    return sab / sqrt(saa * sbb)


def grupuri(simboluri: list, c: dict, prag: float = PRAG_GRUP) -> list:
    """Legare medie pe matricea `c` ((a, b) → corelația, None dacă lipsește). Grupurile, de la cel mai mare."""
    gr = [[s] for s in sorted(simboluri)]

    def medie(g, h):
        v = [c.get((a, b)) for a in g for b in h]
        v = [x for x in v if x is not None]
        return sum(v) / len(v) if v else None

    while True:
        best = None
        for i in range(len(gr)):
            for j in range(i + 1, len(gr)):
                m = medie(gr[i], gr[j])
                if m is not None and m >= prag and (best is None or m > best[0]):
                    best = (m, i, j)
        if not best:
            break
        _, i, j = best
        gr[i] = sorted(gr[i] + gr[j])
        del gr[j]
    return sorted(gr, key=lambda g: (-len(g), g))


def calculeaza(ani: int = ANI, dosar=istoric_actiuni.DOSAR, titluri=None):
    titluri = titluri or univers.incarca()
    lich = {x.simbol: x for x in lichiditate_actiuni.lichiditate(ani, dosar=dosar, titluri=titluri)}
    serii = {t.simbol: istoric_actiuni.citeste(t.simbol, dosar) for t in titluri}
    ultima = max(z.data for zz in serii.values() for z in zz)
    de_la = lichiditate_actiuni._ani_inapoi(ultima, ani)
    alese = sorted(s for s, x in lich.items() if x.zile_cu_tranzactii >= PRAG_DATE * x.zile_bursa)
    sapt = sorted({saptamana(z.data) for zz in serii.values() for z in zz if z.data > de_la})
    r = {s: randamente(preturi_saptamanale(serii[s], de_la), sapt) for s in alese}
    c = {}
    for i, a in enumerate(alese):
        for b in alese[i + 1:]:
            c[(a, b)] = c[(b, a)] = pearson(r[a], r[b])
    return alese, c, len(sapt) - 1


def _f(x) -> str:
    return "—" if x is None else f"{x:.2f}".replace(".", ",")


def raport(alese, c, n_sapt, prag=PRAG_GRUP) -> list[str]:
    gr = grupuri(alese, c, prag)
    rr = [f"{len(alese)} titluri, {n_sapt} săptămâni de randamente; grupuri la corelația medie ≥ {_f(prag)}:", ""]
    for g in gr:
        if len(g) > 1:
            v = [c[(a, b)] for i, a in enumerate(g) for b in g[i + 1:] if c.get((a, b)) is not None]
            rr.append(f"- {', '.join(g)} (corelația medie în grup {_f(sum(v) / len(v))})")
    singure = [g[0] for g in gr if len(g) == 1]
    rr += ["", f"Fără grup ({len(singure)}): {', '.join(singure)}", "",
           "| titlu | cu piața (TVBETETF) | cei mai apropiați 3 |", "|---|---|---|"]
    for a in alese:
        vec = sorted(((c.get((a, b)), b) for b in alese if b != a and c.get((a, b)) is not None), reverse=True)[:3]
        rr.append(f"| {a} | {_f(c.get((a, PIATA)))} | {', '.join(f'{b} {_f(v)}' for v, b in vec)} |")
    return rr


def main(argv) -> int:
    ani = int(argv[0]) if argv else ANI
    print("\n".join(raport(*calculeaza(ani))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
