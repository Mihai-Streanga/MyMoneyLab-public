"""Universul v2: acțiunile și ETF-urile urmărite, în `date/piata/bvb/univers.json`.

Decizia autorului (8.11.2026, un document de lucru privat): piața reglementată BVB (`(BVB) REGS`), adică
acțiunile și ETF-urile; AeRO (`XRS1` și, din 20.11.2026, `XRSC`: `docs/Actiuni-ETF.md`) vine după, iar certificatele (`RGSP`) și acțiunile străine (`XRSI`) nu intră.
AeRO se adaugă în `PIETE`, fără altă schimbare.

Lista se construiește din API (`py -m mymoneylab.univers`): simbolurile tranzacționate în ultimele `ZILE` zile de
bursă (`DailyValues` cu simbolul gol, câte o zi; o zi singură pierde titlurile fără tranzacții în ea), apoi
`Symbol` pe fiecare, pentru piață, nume, ISIN și monedă. Titlurile Fidelis (`FIDELIS`) nu se mai întreabă: au
lista lor (`emisiuni.py`). În fișier intră numai ce nu se schimbă de la o zi la alta; cotația, dividendul și
profitul se citesc la nevoie.

ETF: simbolul se termină în „ETF” și numele conține „ETF”. Probat 8.11.2026 pe cele 10 de pe REGS; când cele două
semne nu se potrivesc, construirea se oprește, ca să nu ajungă un titlu pe profilul de cost greșit. Fondul
Proprietatea (FP) e fond închis, listat ca acțiune: rămâne acțiune.
"""
import json
import re
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from mymoneylab import broker, zile_bursa

FISIER = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "univers.json"
PIETE = ("REGS",)
ZILE = 20
FIDELIS = re.compile(r"^R\d{4}[A-Z]{1,2}$")
ACTIUNE, ETF = "actiune", "etf"


@dataclass(frozen=True)
class Titlu:
    simbol: str
    nume: str
    isin: str
    piata: str
    fel: str        # ACTIUNE sau ETF
    moneda: str


def fel(simbol: str, nume: str) -> str:
    """ETF sau acțiune; oprește când simbolul și numele nu spun același lucru."""
    dupa_simbol, dupa_nume = simbol.upper().endswith("ETF"), "ETF" in (nume or "").upper()
    if dupa_simbol != dupa_nume:
        raise ValueError(f"{simbol} ({nume}): simbolul și numele nu spun la fel dacă e ETF; se hotărăște de mână")
    return ETF if dupa_simbol else ACTIUNE


def profil(t: Titlu) -> str:
    """Cheia profilului de cost (`profiluri_cost.json`): TVBETETF are comisionul lui (Anexa 3A, p. 2), celelalte
    ETF-uri grila cu ASF-ul de ETF (p. 4), acțiunile grila lor."""
    from mymoneylab import calculator
    if t.simbol == "TVBETETF":
        return calculator.TVBETETF
    return calculator.ETF if t.fel == ETF else calculator.ACTIUNI


def zilele(pana: date, n: int = ZILE, calendar=None) -> list[date]:
    """Ultimele `n` zile de bursă, până la `pana` inclusiv, de la cea mai veche."""
    cal = calendar or zile_bursa.incarca()
    zi, rez = pana, []
    while len(rez) < n:
        if cal.lucratoare(zi):
            rez.append(zi)
        zi -= timedelta(days=1)
    return rez[::-1]


def alege(simboluri: dict[str, dict], piete=PIETE) -> list[Titlu]:
    """Din răspunsurile `Symbol` (simbol → câmpuri), titlurile de pe `piete`, în ordinea simbolului."""
    rez = []
    for s in sorted(simboluri):
        d = simboluri[s]
        if not d:
            continue
        p = broker.piata(d)
        if p not in piete:
            continue
        rez.append(Titlu(simbol=s, nume=d.get("Name") or "", isin=d.get("ISIN") or "", piata=p,
                         fel=fel(s, d.get("Name")), moneda=d.get("Ccy") or ""))
    return rez


def construieste(client, pana: date, n: int = ZILE, piete=PIETE, calendar=None) -> dict:
    """Universul din API: simbolurile din ultimele `n` zile de bursă, apoi `Symbol` pe fiecare."""
    zile = zilele(pana, n, calendar)
    vazute = set()
    for z in zile:
        rr = broker.randuri(client.cere("DailyValues", symbol="", dstart=broker.zi_api(z),
                                            dend=broker.zi_api(z)).get("data"))
        vazute |= {r["Symbol"] for r in rr if r.get("Symbol")}
    candidati = sorted(s for s in vazute if not FIDELIS.match(s))
    titluri = alege({s: client.symbol(s) for s in candidati}, piete)
    return {
        "sursa": "API brokerului: `DailyValues` cu simbolul gol, pe fiecare zi; `Symbol` pe fiecare titlu",
        "zile": [z.isoformat() for z in (zile[0], zile[-1])],
        "piete": list(piete),
        "simboluri_vazute": len(vazute),
        "titluri": [t.__dict__ for t in titluri],
    }


def scrie(univers: dict, cale=FISIER) -> None:
    Path(cale).write_text(json.dumps(univers, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def incarca(cale=FISIER) -> list[Titlu]:
    """Titlurile din fișier; un câmp lipsă, un fel necunoscut sau un simbol repetat oprește încărcarea."""
    date_ = json.loads(Path(cale).read_text(encoding="utf-8"))
    rez, vazute = [], set()
    for t in date_.get("titluri", []):
        lipsa = [c for c in Titlu.__dataclass_fields__ if not t.get(c)]
        if lipsa:
            raise ValueError(f"{cale}: {t.get('simbol')} n-are {', '.join(lipsa)}")
        if t["fel"] not in (ACTIUNE, ETF):
            raise ValueError(f"{cale}: {t['simbol']} are felul necunoscut {t['fel']!r}")
        if t["simbol"] in vazute:
            raise ValueError(f"{cale}: {t['simbol']} apare de două ori")
        vazute.add(t["simbol"])
        rez.append(Titlu(**{c: t[c] for c in Titlu.__dataclass_fields__}))
    if not rez:
        raise ValueError(f"{cale}: niciun titlu")
    return rez


def main(argv, client=broker.Client, parola=broker.citeste_parola, azi=None) -> int:
    """`py -m mymoneylab.univers`: reconstruiește lista din API, până la ultima zi de bursă dinaintea zilei de azi."""
    cal = zile_bursa.incarca()
    pana = (azi or date.today()) - timedelta(days=1)
    while not cal.lucratoare(pana):
        pana -= timedelta(days=1)
    try:
        coduser, p = parola()
        with client() as c:
            c.login(coduser, p, False)
            u = construieste(c, pana, calendar=cal)
    except (broker.EroareAPI, OSError, ValueError) as ex:
        print(f"nu merge: {ex}", file=sys.stderr)
        return 1
    scrie(u)
    t = u["titluri"]
    print(f"univers: {len(t)} titluri pe {', '.join(u['piete'])} ({sum(x['fel'] == ACTIUNE for x in t)} acțiuni, "
          f"{sum(x['fel'] == ETF for x in t)} ETF-uri), din {u['simboluri_vazute']} simboluri tranzacționate între "
          f"{u['zile'][0]} și {u['zile'][1]} → {FISIER}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
