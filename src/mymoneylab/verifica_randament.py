"""Zona 3, verdictul cu trei stări: randamentul calculat (`randament.py`) față de cel al brokerul (B12, auditul
din 11.11.2026; `SPEC.md`, „Artefactele finale”: verdictul îl dau testele, pe zone).

Sursa brokerului: comanda `Symbol` din API, pe fiecare emisiune Fidelis în lei nescadentă (`emisiuni.json`).
Probat pe R3202A, 11.11.2026: `YTM` e randamentul la prețul de vânzare cerut (`Ask`), ca pe pagina Piața
Fidelis („la prețul de vânzare cerut”, `SPEC.md`, „Sursele”), iar `Dirty` = `Ask` + dobânda acumulată la
decontarea T+2 a zilei cererii. Pagina Piața Fidelis nu se poate citi din cod (example.com răspunde 403 la
cererile automate); API-ul e aceeași sursă, cu toate zecimalele.

Pe fiecare emisiune, două verdicte, fiecare `potrivit`, `diferit` sau `refuzat` (cu motivul):
  - dobânda: `Dirty` − `Ask` față de `dobanda.dobanda_acumulata` la decontarea zilei; admis `ADMIS_DOBANDA`
    (float-ul API-ului);
  - randamentul: `YTM` față de `randament.randament` la `Ask`, la aceeași decontare; admis `ADMIS_RANDAMENT`
    = jumătate din ultima zecimală pe care o arată pagina (7,659%), adică diferența care nu se vede pe ecranul
    brokerul. Pragul e ales înaintea cifrelor, din afișaj, nu din ce dau ele.
Refuzat: fără `Ask` (nimeni nu vinde), fără `YTM`, sau calculul se oprește (decontarea în afara vieții titlului, fără
data de referință în ultimele zile dinaintea cuponului; ziua fără decontare).

Prima rulare, 11.11.2026, ~12:50 (`symbol-2026-11-11.json`; a doua cerere, la 5 minute, identică byte cu byte):
randamentul 69 potrivite, 15 diferite, 0 refuzate din 84; dobânda 84 din 84. La cele 15, prețul la care YTM-ul
brokerul ar ieși exact e la 0,0004–0,0025 lei de `Ask` pe 13, la 0,023 (R3002A) și 0,090 (R2912C) pe 2.
Nu le explică nici cuponul, data lui sau scadența (aceleași în `Symbol` și în `emisiuni.json`), nici o altă zi de
decontare (10–17.11, încercate). Ipoteza rămasă, neprobată: YTM-ul e calculat pe un `Ask` mai vechi.
Fără emisiunile de dinainte de 2025, scoase din aplicație (decizia autorului, 11.11.2026), același instantaneu
dă 65 potrivite, 11 diferite din 76; dobânda 76 din 76. Pragul nu s-a schimbat: s-au scos 8 emisiuni, 4 potrivite și
4 diferite.

`py -m mymoneylab.verifica_randament`: cere `Symbol` pe toate, scrie instantaneul în
`date/piata/broker/symbol-«zi».json` (date publice de piață, nimic din cont) și tabelul verdictelor.
`py -m mymoneylab.verifica_randament «fișier»`: verdictul pe un instantaneu salvat, fără rețea.
"""
import json
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from mymoneylab import dobanda, emisiuni, randament, zile_bursa

DOSAR = Path(__file__).resolve().parents[2] / "date" / "piata" / "broker"
ADMIS_RANDAMENT = Decimal("0.0005")    # puncte procentuale: jumătate din a treia zecimală afișată
ADMIS_DOBANDA = Decimal("0.000001")    # lei pe titlu
POTRIVIT, DIFERIT, REFUZAT = dobanda.POTRIVIT, dobanda.DIFERIT, dobanda.REFUZAT


@dataclass(frozen=True)
class Verdict:
    simbol: str
    stare: str                  # randamentul
    stare_dobanda: str
    ask: Decimal | None = None
    ytm: Decimal | None = None
    calculat: Decimal | None = None
    motiv: str = ""

    @property
    def abatere(self) -> Decimal | None:
        return None if self.ytm is None or self.calculat is None else self.ytm - self.calculat


def _zec(x) -> Decimal | None:
    return None if x is None else Decimal(str(x))


def judeca(listare: emisiuni.Listare, simbol_api: dict, decontare: date) -> Verdict:
    """Verdictul pe o emisiune, din rândul `Symbol` al ei și decontarea zilei cererii."""
    s = listare.emisiune.simbol
    if simbol_api.get("Symbol") != s:
        raise ValueError(f"{s}: am cerut {s} și a venit Symbol={simbol_api.get('Symbol')}")
    ask, ytm, murdar = _zec(simbol_api.get("Ask")), _zec(simbol_api.get("YTM")), _zec(simbol_api.get("Dirty"))
    if not ask:
        return Verdict(s, REFUZAT, REFUZAT, ytm=ytm, motiv="fără preț de vânzare cerut (Ask)")
    try:
        dob = dobanda.dobanda_acumulata(listare.emisiune, decontare)
        calculat = randament.randament(listare.emisiune, ask, decontare)
    except ValueError as ex:
        return Verdict(s, REFUZAT, REFUZAT, ask, ytm, motiv=str(ex))
    stare_dob = (REFUZAT if murdar is None
                 else POTRIVIT if abs(murdar - ask - dob) <= ADMIS_DOBANDA else DIFERIT)
    if ytm is None:
        return Verdict(s, REFUZAT, stare_dob, ask, None, calculat, "fără YTM")
    stare = POTRIVIT if abs(ytm - calculat) <= ADMIS_RANDAMENT else DIFERIT
    return Verdict(s, stare, stare_dob, ask, ytm, calculat)


def judeca_instantaneu(cale: Path, lista: dict | None = None, calendar=None) -> list[Verdict]:
    continut = json.loads(Path(cale).read_text(encoding="utf-8"))
    lista = emisiuni.incarca() if lista is None else lista
    calendar = zile_bursa.incarca() if calendar is None else calendar
    decontare = calendar.decontare(date.fromisoformat(continut["zi"]))
    # instantaneele de dinainte de 11.11.2026 au și emisiunile de dinainte de 2025, scoase din aplicație
    return [judeca(lista[r["Symbol"]], r, decontare) for r in continut["simboluri"] if r["Symbol"] in lista]


def descarca(azi: date, lista: dict, client, parola) -> Path:
    """`Symbol` pe fiecare emisiune nescadentă din listă; instantaneul, scris o dată pe zi."""
    from mymoneylab import broker
    coduser, p = parola()
    randuri = []
    with client() as c:
        c.login(coduser, p, False)
        for s, l in sorted(lista.items()):
            if l.emisiune.scadenta > azi:
                randuri.append(c.symbol(s) or {"Symbol": s})
    DOSAR.mkdir(parents=True, exist_ok=True)
    cale = DOSAR / f"symbol-{azi.isoformat()}.json"
    cale.write_text(json.dumps({"sursa": f"API brokerului, comanda Symbol ({broker.ADRESA})",
                                "zi": azi.isoformat(), "simboluri": randuri},
                               ensure_ascii=False, indent=1), encoding="utf-8")
    return cale


def _n(x: Decimal | None, z: int) -> str:
    return "—" if x is None else f"{x:.{z}f}".replace(".", ",")


def text(verdicte: list[Verdict]) -> list[str]:
    numar = {st: sum(v.stare == st for v in verdicte) for st in (POTRIVIT, DIFERIT, REFUZAT)}
    numar_dob = {st: sum(v.stare_dobanda == st for v in verdicte) for st in (POTRIVIT, DIFERIT, REFUZAT)}
    abateri = [abs(v.abatere) for v in verdicte if v.abatere is not None]
    rez = [f"Randamentul, față de broker (YTM la Ask), admis ±{_n(ADMIS_RANDAMENT, 4)} puncte: "
           f"{numar[POTRIVIT]} potrivite, {numar[DIFERIT]} diferite, {numar[REFUZAT]} refuzate, din {len(verdicte)}"
           + (f"; cea mai mare abatere {_n(max(abateri), 6)} puncte." if abateri else "."),
           f"Dobânda (Dirty − Ask față de calcul): {numar_dob[POTRIVIT]} potrivite, {numar_dob[DIFERIT]} diferite, "
           f"{numar_dob[REFUZAT]} refuzate.",
           f"{'simbol':7s} {'Ask':>9s} {'YTM':>10s} {'calculat':>10s} {'abatere':>10s} {'randament':>9s} {'dobânda':>8s}"]
    for v in verdicte:
        rez.append(f"{v.simbol:7s} {_n(v.ask, 4):>9s} {_n(v.ytm, 6):>10s} {_n(v.calculat, 6):>10s} "
                   f"{_n(v.abatere, 6):>10s} {v.stare:>9s} {v.stare_dobanda:>8s}" + (f"  {v.motiv}" if v.motiv else ""))
    return rez


def main(argv) -> int:
    if argv:
        cale = Path(argv[0])
    else:
        from mymoneylab import broker
        try:
            cale = descarca(date.today(), emisiuni.incarca(), broker.Client, broker.citeste_parola)
        except (broker.EroareAPI, OSError) as ex:
            print(f"nu merge: {ex}", file=sys.stderr)
            return 1
        print(f"instantaneul: {cale}")
    print("\n".join(text(judeca_instantaneu(cale))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
