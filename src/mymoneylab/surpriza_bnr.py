"""M5, surpriza la BNR (pasul 4 al analizei macro, ideea 2; autorul, „da”, în forma mică, 19.11.2026; planul comis
înaintea primei scrieri: `docs/Jurnal-forecast.md`, „Planul M5”).

**Ce înseamnă.** Bursa se mișcă mai ales pe ce nu se aștepta. Înaintea fiecărei ședințe de politică monetară a BNR se
scrie în jurnal ce se aștepta piața (dobânda la care se așteptau analiștii, din presă, cu sursa); după ședință, decizia
(din seria dobânzii BNR, `serii_macro`, „bnr”), abaterea și ce a făcut BET-ul. **Forma mică**: nimic pe pagină până se
strâng cazuri; numărul lor stă la vedere.

**Regulile** (fixate înaintea primei scrieri):
- **așteptarea**: o singură cifră, dobânda la care se așteaptă majoritatea analiștilor citați (sondajul din presă al
  săptămânii ședinței); scrisă **înaintea zilei ședinței** (în ziua ei sau după, se refuză);
- **decizia**: dobânda din seria BNR (BIS, `WS_CBPOL/D.RO`) la `ZILE_DECIZIE` zile după ședință (decizia intră în
  vigoare a doua zi); fără serie până atunci, „nejudecat încă”;
- **surpriza**: decizia − așteptarea; „surpriză” de la `TREAPTA` (0,25 puncte, o treaptă) în sus, în plus sau în minus;
- **ce a făcut BET**: de la închiderea ședinței de bursă dinaintea zilei ședinței BNR la închiderea zilei ședinței
  (ziua 1) și a celei de-a 5-a ședințe de bursă de la ea (ziua 5); BET din `tehnic.bet_la_zi` (bvb.ro).

**Ce nu acoperă**: o așteptare împărțită (jumătate din analiști pe o cifră, jumătate pe alta) se scrie pe cifra
majorității, cu împărțirea în sursă; BET-ul se mișcă și din alte cauze în aceleași zile; dobânda e neschimbată din
08.08.2024, deci cazurile cu surpriză vin încet.

`py -m mymoneylab.surpriza_bnr`: ce e scris și ce s-a judecat; `--inainte ZI ASTEPTAREA "SURSA"`: rândul dinaintea
ședinței (ZI, ca 2027-01-19, din calendarul BNR, `macro_la_zi.SEDINTE`).
"""
from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

RADACINA = Path(__file__).resolve().parents[2]
JURNAL = RADACINA / "date" / "jurnal" / "surpriza-bnr.jsonl"
TREAPTA = 0.25
ZILE_DECIZIE = 7


def citeste(cale=JURNAL) -> list[dict]:
    cale = Path(cale)
    return [json.loads(x) for x in cale.read_text(encoding="utf-8").splitlines() if x.strip()] if cale.exists() else []


def scrie_inainte(sedinta: date, asteptarea: float, sursa: str, cale=JURNAL, azi: date | None = None,
                  sedinte: tuple | None = None) -> dict:
    """Adaugă așteptarea dinaintea ședinței; refuză în ziua ședinței sau după, o ședință scrisă deja, o zi care nu
    e în calendarul BNR și o sursă goală."""
    from mymoneylab import macro_la_zi
    azi = azi or date.today()
    sedinte = macro_la_zi.SEDINTE["bnr"] if sedinte is None else sedinte
    if sedinta.isoformat() not in sedinte:
        raise ValueError(f"{sedinta} nu e în calendarul ședințelor BNR ({', '.join(sedinte)})")
    if azi >= sedinta:
        raise ValueError(f"așteptarea se scrie înaintea ședinței ({sedinta}); azi e {azi}")
    if not sursa.strip():
        raise ValueError("sursa așteptării lipsește")
    if any(x["sedinta"] == sedinta.isoformat() for x in citeste(cale)):
        raise ValueError(f"ședința din {sedinta} e scrisă deja")
    rand = {"scris": azi.isoformat(), "eveniment": "M5", "sedinta": sedinta.isoformat(),
            "asteptarea": float(asteptarea), "sursa": sursa.strip()}
    Path(cale).parent.mkdir(parents=True, exist_ok=True)
    with open(cale, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rand, ensure_ascii=False) + "\n")
    return rand


def _la_zi(serie: dict, zi: str):
    chei = [k for k in sorted(serie) if k <= zi]
    return serie[chei[-1]] if chei else None


def bet_dupa(bet: dict, sedinta: date) -> tuple[float | None, float | None]:
    """(BET % în ziua 1, BET % în ziua 5), față de închiderea dinaintea zilei ședinței."""
    zile = sorted(bet)
    inainte = [z for z in zile if z < sedinta]
    dupa = [z for z in zile if z >= sedinta]
    if not inainte or not dupa:
        return None, None
    b0 = bet[inainte[-1]]
    z1 = (bet[dupa[0]] / b0 - 1) * 100
    z5 = (bet[dupa[4]] / b0 - 1) * 100 if len(dupa) >= 5 else None
    return z1, z5


def judeca(jurnal: list[dict], bnr: dict, bet: dict) -> list[dict]:
    """Pe fiecare rând scris: decizia, surpriza și ce a făcut BET, când seria ajunge până la ele."""
    rez = []
    for x in jurnal:
        s = date.fromisoformat(x["sedinta"])
        dupa = (s + timedelta(days=ZILE_DECIZIE)).isoformat()
        if not bnr or max(bnr) < dupa:
            rez.append({**x, "judecat": False})
            continue
        decizia = _la_zi(bnr, dupa)
        z1, z5 = bet_dupa(bet, s)
        abatere = round(decizia - x["asteptarea"], 4)
        rez.append({**x, "judecat": True, "decizia": decizia, "abaterea": abatere,
                    "surpriza": abs(abatere) >= TREAPTA - 1e-9, "bet_ziua_1": z1, "bet_ziua_5": z5})
    return rez


def stare(jud: list[dict]) -> str:
    if not jud:
        return "M5: nimic scris încă; primul rând, înaintea ședinței din 19.01.2027"
    j = [x for x in jud if x["judecat"]]
    s = sum(1 for x in j if x["surpriza"])
    return f"M5: {len(jud)} ședințe scrise înainte; {len(j)} judecate, dintre care {s} cu surpriză"


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--inainte"]:
        if len(argv) != 4:
            print('folosire: --inainte ZI ASTEPTAREA "SURSA"')
            return 2
        r = scrie_inainte(date.fromisoformat(argv[1]), float(argv[2].replace(",", ".")), argv[3])
        print(f"scris: ședința din {r['sedinta']}, așteptarea {r['asteptarea']}% ({r['sursa']})")
    from mymoneylab import serii_macro, tehnic
    jud = judeca(citeste(), serii_macro.incarca().get("bnr", {}), tehnic.bet_la_zi())
    for x in jud:
        if x["judecat"]:
            print(f"{x['sedinta']}: așteptat {x['asteptarea']}, decis {x['decizia']}, abaterea {x['abaterea']:+.2f}"
                  f"; BET ziua 1 {x['bet_ziua_1']:+.2f}%" + ("" if x["bet_ziua_5"] is None else
                                                           f", ziua 5 {x['bet_ziua_5']:+.2f}%"))
        else:
            print(f"{x['sedinta']}: așteptat {x['asteptarea']} ({x['sursa']}); nejudecat încă")
    print(stare(jud))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
