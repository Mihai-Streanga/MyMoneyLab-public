"""Scrierea lunară a planului S6: momentum, judecat numai înainte (`docs/Jurnal-forecast.md`, „Planul S6”, comis
înaintea codului, 4.12.2026; hotărârea autorului: „a”).

**Ce înseamnă**, în cuvinte obișnuite: în fiecare lună se notează cele 5 acțiuni pe care le-ar ține strategia
„câștigătorii recenți” (dintre cele 20 cele mai tranzacționate, fără FP, cele care au urcat cel mai mult în ultimele 6
luni, cu dividendele). Nimic nu se cumpără după ele; peste ani, jurnalul spune dacă regula a bătut fondul pe BET.

**Regula**, neschimbată: `exercitiu_momentum_actiuni.castiguri` (lichidele și câștigul lor pe `LUNI` luni) și `alese`
(primele `N`), la sfârșitul lunii `me`. **Luna**: dacă ultima zi cu date e în ultima săptămână a lunii (ultima ședință,
cum se scrie lunar), luna ei; altfel luna dinainte, încheiată. Un rând scris la mai mult de `ZILE_REFACUTA` zile după
`me` e „refăcut” (planul: o lună lipsă se reface din prețuri, cu aceeași funcție).

**Ce nu acoperă:** numai scrierea; judecata cohortelor (planul, „Cum se judecă”) vine cu prima cohortă încheiată
(decembrie 2027). Prețurile sunt cele din `istoric_actiuni`, cu dividendele nete reinvestite, ca în exercițiu.

`py -m mymoneylab.jurnal_momentum` arată ce s-ar scrie; `--scrie` adaugă rândul în `date/jurnal/momentum.jsonl`.
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

from mymoneylab import dividende_bvb, istoric_actiuni, jurnal_forecast, tinta_actiuni, univers
from mymoneylab.exercitiu_momentum_actiuni import LICHIDE, _sfarsit_luna, alese, castiguri

FISIER = jurnal_forecast.FISIER.with_name("momentum.jsonl")
VERSIUNE = "1"
REGULA = "S6"
LUNI, N = 6, 5                 # varianta aleasă pe anii vechi, la refacerea din 30.11.2026
ZILE_SFARSIT = 7               # ultima zi cu date în ultima săptămână a lunii: luna ei se poate scrie
ZILE_REFACUTA = 7


def luna(ultima: date) -> date:
    """Sfârșitul lunii de scris, după ultima zi cu date (regula din capul modulului)."""
    me = _sfarsit_luna(ultima.year, ultima.month)
    if (me - ultima).days < ZILE_SFARSIT:
        return me
    return ultima.replace(day=1) - timedelta(days=1)


def rand(serii: dict, me: date, scris: date, date_pana_la: date) -> dict:
    """Rândul jurnalului pe luna `me`: lichidele cu câștigul pe `LUNI` luni și cele `N` alese."""
    cc = castiguri(serii, me, LUNI, LICHIDE)
    return {"scris": scris.isoformat(), "luna": me.isoformat(), "date_pana_la": date_pana_la.isoformat(),
            "regula": REGULA, "versiune": VERSIUNE, "refacuta": (scris - me).days > ZILE_REFACUTA,
            "lichide": {s: round(float(v), 6) for s, v in sorted(cc.items(), key=lambda x: (-x[1], x[0]))},
            "alese": alese(serii, me, LUNI, N, LICHIDE)}


def citeste(cale=FISIER) -> list[dict]:
    p = Path(cale)
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def adauga(x: dict, cale=FISIER) -> None:
    """La sfârșitul jurnalului; o lună scrisă deja oprește scrierea."""
    if any(v["luna"] == x["luna"] for v in citeste(cale)):
        raise ValueError(f"luna {x['luna']} e scrisă deja")
    if len(x["alese"]) != N:
        raise ValueError(f"luna {x['luna']}: {len(x['alese'])} alese în loc de {N}")
    Path(cale).parent.mkdir(parents=True, exist_ok=True)
    with open(cale, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")


def serii(dosar=istoric_actiuni.DOSAR) -> dict:
    """Prețurile ajustate cu dividendele nete, pe acțiunile universului fără `tinta_actiuni.FARA` (ca în exercițiu)."""
    tt = [t for t in univers.incarca() if t.fel == univers.ACTIUNE and t.simbol not in tinta_actiuni.FARA]
    return dividende_bvb.serii_cu_dividende({t.simbol: istoric_actiuni.citeste(t.simbol, dosar) for t in tt},
                                            dividende_bvb.incarca())


def _pc(x: float) -> str:
    return f"{x * 100:+.1f}%".replace(".", ",").replace("-", "−")


def main(argv) -> int:
    ss = serii()
    ultima = max(z.data for zz in ss.values() for z in zz)
    me = luna(ultima)
    x = rand(ss, me, date.today(), ultima)
    print(f"S6, luna {me:%d.%m.%Y} (date până la {ultima:%d.%m.%Y}{', refăcută' if x['refacuta'] else ''}): "
          f"alese {', '.join(x['alese'])}")
    print("  lichidele, după câștigul pe 6 luni: " + "; ".join(f"{s} {_pc(v)}" for s, v in x["lichide"].items()))
    if argv[:1] == ["--scrie"]:
        adauga(x)
        print(f"scris în {FISIER}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
