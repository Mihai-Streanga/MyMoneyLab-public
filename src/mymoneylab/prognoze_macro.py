"""M4, „cât de bune sunt prognozele macro” (pagina „Analize”, propunerea validată de autor, 18.11.2026; planul comis
înaintea primei scrieri: `docs/Jurnal-forecast.md`, „Planul M4”).

**Ce înseamnă.** Scorul macro își ia trimestrele următoare din prognozele Trading Economics; inflația, din ediția
19.11.2026, din prognoza BNR (Raportul asupra inflației; sursa fiecărui rând, în `sursa`). Le scriem azi, cu reperul
naiv alături („rămâne cum e acum”), și le comparăm cu cifra reală când apare. Eroarea spune cât să ne încredem în
coloanele „T4 2026 … T3 2027” ale scorului.

**Rândurile**: fiecare cifră a scorului macro cu prognoză (`macro_scor.FACTORI`, `valori` pe trimestre, ediția
`macro_scor.EDITIA`), pe fiecare trimestru cu prognoză. **Cifra reală** (`REAL`, fixată în plan): la dobânzi, cea în
vigoare în ultima zi a trimestrului; la inflație, inflația anuală a ultimei luni din trimestru, din primul comunicat
INS; la PIB, creșterea trimestrului față de același trimestru al anului trecut, din estimarea-semnal INS (prima cifră,
ca la „acum”). **Reperul naiv**: valoarea din coloana „acum” a aceleiași ediții, pe toate trimestrele.

**Judecata**: pe fiecare rând, eroarea = cifra reală − prognoza, și a reperului; pe toate rândurile judecate, eroarea
medie absolută a prognozei și a reperului. Informație, nu verdict, până se adună edițiile.

`py -m mymoneylab.prognoze_macro`: rândurile și ce s-a judecat; `--scrie`: le adaugă în jurnal (o ediție, o dată).
"""
from __future__ import annotations

import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from mymoneylab import macro_scor as m

RADACINA = Path(__file__).resolve().parents[2]
JURNAL = RADACINA / "date" / "jurnal" / "prognoze-macro.jsonl"
REALE = RADACINA / "date" / "piata" / "macro" / "cifre-reale.csv"
COLOANE_REALE = ("cifra", "perioada", "valoare", "publicat", "sursa")
REAL = {
    "dobânda BNR": "dobânda de politică monetară în vigoare în ultima zi a trimestrului (bnr.ro)",
    "inflația anuală": "inflația anuală (IPC) a ultimei luni din trimestru, din primul comunicat INS",
    "dobânda BCE (facilitatea de depozit)": "rata facilității de depozit în vigoare în ultima zi a trimestrului "
                                            "(ecb.europa.eu)",
    "dobânda Fed (limita de sus)": "limita de sus a dobânzii Fed în vigoare în ultima zi a trimestrului "
                                   "(federalreserve.gov)",
    "PIB-ul, creșterea față de același trimestru al anului trecut": "creșterea PIB a trimestrului față de același "
                                                                    "trimestru al anului trecut, estimarea-semnal INS",
}


@dataclass(frozen=True)
class Rand:
    cifra: str
    perioada: str
    prognoza: float
    reper: float
    unitate: str
    sursa: str = m.TE


def randuri(factori=None, coloane=m.COLOANE) -> list[Rand]:
    """Rândurile ediției: fiecare factor din `REAL` cu prognoză, pe fiecare trimestru cu valoare."""
    rez = []
    for f in (m.FACTORI if factori is None else factori):
        if f.ce not in REAL or f.valori[0] is None:
            continue
        for c, v in zip(coloane[1:], f.valori[1:]):
            if v is not None:
                rez.append(Rand(f.ce, c, float(v), float(f.valori[0]), f.unitate.strip(), f.prognoza))
    return rez


def scrie(rr=None, cale=JURNAL, scris: str = "", editia: str = m.EDITIA) -> int:
    """Adaugă rândurile ediției în jurnal; o ediție scrisă deja oprește (numai se adaugă)."""
    from datetime import date
    rr = randuri() if rr is None else rr
    cale = Path(cale)
    vechi = [json.loads(x) for x in cale.read_text(encoding="utf-8").splitlines() if x.strip()] if cale.exists() else []
    if any(x["editia"] == editia for x in vechi):
        raise ValueError(f"ediția {editia} e scrisă deja")
    scris = scris or date.today().isoformat()
    with open(cale, "a", encoding="utf-8", newline="\n") as fis:
        for r in rr:
            fis.write(json.dumps({"scris": scris, "editia": editia, "eveniment": "M4", "cifra": r.cifra,
                                  "perioada": r.perioada, "prognoza": r.prognoza, "reper_naiv": r.reper,
                                  "unitate": r.unitate, "sursa": r.sursa, "real": REAL[r.cifra]},
                                 ensure_ascii=False) + "\n")
    return len(rr)


def citeste(cale=JURNAL) -> list[dict]:
    cale = Path(cale)
    return [json.loads(x) for x in cale.read_text(encoding="utf-8").splitlines() if x.strip()] if cale.exists() else []


def reale(cale=REALE) -> dict:
    """(cifra, perioada) → valoarea reală, din `cifre-reale.csv`."""
    if not Path(cale).exists():
        return {}
    with open(cale, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        if tuple(r.fieldnames or ()) != COLOANE_REALE:
            raise ValueError(f"{cale}: capul tabelului nu e {COLOANE_REALE}")
        return {(x["cifra"], x["perioada"]): float(x["valoare"]) for x in r}


def judeca(jurnal: list[dict], real: dict) -> list[dict]:
    """Rândurile cu cifra reală: eroarea prognozei și a reperului (real − prognoză)."""
    rez = []
    for x in jurnal:
        v = real.get((x["cifra"], x["perioada"]))
        if v is not None:
            rez.append({**x, "valoare": v, "eroare": v - x["prognoza"], "eroare_reper": v - x["reper_naiv"]})
    return rez


def stare(jurnal=JURNAL, real=REALE) -> str:
    j = citeste(jurnal)
    if not j:
        return "neînceput: planul se scrie înaintea primei scrieri"
    jud = judeca(j, reale(real))
    if not jud:
        return f"{len(j)} scrise înainte; nejudecat încă"
    ep = sum(abs(x["eroare"]) for x in jud) / len(jud)
    er = sum(abs(x["eroare_reper"]) for x in jud) / len(jud)
    return (f"{len(j)} scrise înainte; {len(jud)} judecate: eroarea medie {ep:.2f} puncte, a reperului „rămâne "
            f"cum e” {er:.2f}").replace(".", ",")


def main(argv) -> int:
    for r in randuri():
        print(f"{r.cifra:62} {r.perioada:8} prognoza {r.prognoza:6} reper {r.reper:6} {r.unitate}")
    if "--scrie" in argv:
        print(f"scrise: {scrie()} rânduri în {JURNAL}")
    print(stare())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
