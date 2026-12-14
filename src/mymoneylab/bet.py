"""Cele 20 de titluri ale BET-ului, împărțite în jumătatea de sus și cea de jos după randamentul pe 12 luni. Descriptiv.

Ideea autorului (8.11.2026): TVBETETF urmărește BET-ul; dacă din cele 20 de titluri le păstrezi pe cele de sus și le
scoți pe cele de jos, care ies cele mai bune? Tabelul de aici e **privirea înapoi** (cine a fost sus); dacă jumătatea
de sus de ieri rămâne sus și mâine se măsoară în `exercitiu_momentum_actiuni` (10 din 20, ales și judecat pe ani
diferiți).

Componența și ponderile: `date/piata/bvb/bet.json` (bvb.ro, 6.11.2026; ponderile pe capitalizarea liberă, nu egale).
Pe fiecare titlu, la ultima zi din istoric: randamentul pe 3 și 12 luni (`trend_actiuni.masoara`, închiderea ajustată,
cu dividendele nete reinvestite, `dividende_bvb`); scăderea maximă pe un an; ținerea 12 luni pe tot istoricul (`tinta_actiuni.masoara`): partea
ferestrelor peste 20% net și mediana. Jumătatea de sus = cele 10 cu randamentul pe 12 luni cel mai mare (la egalitate,
după simbol); un titlu fără 12 luni de istoric stă la sfârșit.

`py -m mymoneylab.bet`.
"""
import json
import sys
from pathlib import Path

from mymoneylab import costuri, curs_bnr, dividende_bvb, istoric_actiuni, tinta_actiuni, trend_actiuni, univers

FISIER = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "bet.json"


def incarca(cale=FISIER) -> tuple[str, dict]:
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    if not d.get("sursa") or not d.get("ponderi"):
        raise ValueError(f"{cale}: lipsesc sursa sau ponderile")
    return d["data"], {s: float(p) for s, p in d["ponderi"].items()}


def imparte(randament: dict) -> tuple[list, list]:
    """(sus, jos): ordonate după randament descrescător; cele cu None la sfârșitul jumătății de jos."""
    cu = sorted((s for s in randament if randament[s] is not None), key=lambda s: (-randament[s], s))
    fara = sorted(s for s in randament if randament[s] is None)
    toate = cu + fara
    k = len(toate) // 2
    return toate[:k], toate[k:]


def main(argv) -> int:
    data, ponderi = incarca()
    titluri = {t.simbol: t for t in univers.incarca()}
    prof = costuri.incarca_profiluri()
    serii = dividende_bvb.serii_cu_dividende({s: istoric_actiuni.citeste(s) for s in ponderi}, dividende_bvb.incarca())
    azi = max(z.data for zz in serii.values() for z in zz)
    curs = curs_bnr.incarca().curs("EUR", azi, curs_bnr.IN_ZIUA).valoare
    tr = {s: trend_actiuni.masoara(s, titluri[s].fel, serii[s], azi) for s in ponderi}
    ti = {s: tinta_actiuni.masoara(s, titluri[s].fel, serii[s], azi, prof[univers.profil(titluri[s])], curs)
          for s in ponderi}
    sus, jos = imparte({s: tr[s].randament[12] for s in ponderi})
    p, sg = tinta_actiuni._p, tinta_actiuni._s
    rr = [f"BET la {data} (bvb.ro), istoricul până la {azi:%d.%m.%Y}; randamente cu dividendele nete reinvestite; privire înapoi, "
          f"nu recomandare.", ""]
    for titlu, grup in (("Jumătatea de sus (12 luni)", sus), ("Jumătatea de jos (12 luni)", jos)):
        rr += [f"{titlu}: {len(grup)} titluri, {sum(ponderi[s] for s in grup):.2f}% din BET".replace(".", ","), "",
               "| titlu | pondere în BET | 3 luni | 12 luni | scăderea maximă pe un an | ținut 12 luni: ferestre | "
               "peste 20% net | mediana |", "|---|---|---|---|---|---|---|---|"]
        for s in grup:
            t = ti[s]
            rr.append(f"| {s} | {ponderi[s]:.2f}% | {sg(tr[s].randament[3])} | {sg(tr[s].randament[12])} | "
                      f"{sg(tr[s].scadere_maxima)} | {len(t.ferestre)} | {p(t.parte(lambda v: v >= 0.2))} | "
                      f"{sg(t.mediana)} |".replace(f"{ponderi[s]:.2f}%", f"{ponderi[s]:.2f}%".replace(".", ",")))
        rr.append("")
    print("\n".join(rr))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
