"""Zona 2: dobânda acumulată pe un titlu Fidelis, la ziua decontării.

Cuponul se plătește o dată pe an, la aniversarea emisiunii. Dobânda acumulată = cupon × zilele de la
ultima plată (sau de la emisiune) până la decontare / zilele perioadei de cupon (365, sau 366 când
perioada cuprinde 29 februarie: convenția actual/actual), pe valoarea nominală. Verificat pe R3202A:
7,25 × 259 / 365 = 5,14452 la decontarea din 4.11.2026 (ordinul de probă, 98,00 + 5,14 = 103,14).

După data de referință a cuponului, titlul se tranzacționează fără cupon: cuponul îl ia cine ținea
titlul la data de referință, iar dobânda acumulată devine negativă, −cupon × zilele până la plată /
zilele perioadei.

Împărțirea la 366 (datoria 18), verificată pe `DailyValues` și `Trades` din API-ul brokerului: dobânda pe
titlu dedusă din zi, (`Value` − Σ preț × volum) / Σ volum, în zilele în care iese la ban (atunci era rotunjită
la ban), față de cupon × zile / 365 și / 366, rotunjite la ban (la jumătate, în sus), la decontarea T+2.
R2612A, perioada 20.12.2023–20.12.2024: oct.–nov. 2024, 31 de zile, toate numai cu 366; ian.–feb. 2024,
6 numai cu 366, 23 cu amândouă. R2509A (scadentă, cupon 8%), perioada 21.09.2023–21.09.2024, oct.–nov. 2023,
cu decontarea într-un an nebisect: 8 numai cu 366, 33 cu amândouă. R2704A, perioada 22.04.2024–22.04.2025,
fără 29 februarie, într-un an bisect: 32 numai cu 365, 1 cu amândouă. Nicio zi nu s-a potrivit numai cu
cealaltă regulă: 366 pe toată perioada care cuprinde 29 februarie, și înainte de el. Prima probă, cu o
toleranță de ± 0,005 în loc de rotunjirea la ban, dădea „numai 366” și unde amândouă rotunjesc la fel; s-a
refăcut. Dobânda negativă dintr-o perioadă de 366 (R2612A, decembrie 2024) nu desparte cele două împărțiri:
diferența, sub 0,001 lei, e sub rotunjire.

Verificat pe istoric (`verifica_istoric`): pe cele patru fișiere BVB din 2026 (R2706A, R2706B, R2906A,
R3606A; 364 de zile pe piața REGT), Valoare / Volum − preț mediu se abate de la calcul cu cel mult
0,0050 lei, inclusiv pe zilele fără cupon din iunie. Abaterea admisă vine din rotunjirile fișierului,
nu din potrivire: dobânda pe titlu, la ban (0,005); prețul mediu, la a patra zecimală (0,00005);
valoarea, la ban, împărțită la volum.

Ce nu se ghicește, ci se refuză:
  - data de referință: când nu e dată, calculul se oprește în ultimele `FEREASTRA_REFERINTA` zile
    dinaintea cuponului, unde ar putea cădea (de obicei cu ~9 zile înainte);
  - emisiunea din 29 februarie: aniversarea într-un an nebisect e neverificată.

Rotunjirea pe titlu, la ban, e a apelantului (datoria 15): calculul nu rotunjește.
"""
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from mymoneylab.forma import zi_ro

ZILE_AN = 365
NOMINAL = Decimal(100)
FEREASTRA_REFERINTA = 30


@dataclass(frozen=True)
class Emisiune:
    simbol: str
    cupon: Decimal           # % pe an din nominal, de exemplu Decimal("7.25")
    emisa: date              # ziua emisiunii; cupoanele cad la aniversările ei
    scadenta: date
    referinte: tuple = ()    # datele de referință cunoscute, câte una pe cupon
    nominal: Decimal = NOMINAL

    def __post_init__(self):
        if not isinstance(self.cupon, Decimal) or not isinstance(self.nominal, Decimal):
            raise TypeError(f"{self.simbol}: cuponul și nominalul se dau ca Decimal")
        if self.scadenta <= self.emisa:
            raise ValueError(f"{self.simbol}: scadența nu e după emisiune")

    @property
    def cupon_lei(self) -> Decimal:
        return self.cupon * self.nominal / 100

    def cupoane(self) -> list[date]:
        """Zilele de plată ale cupoanelor, până la scadență inclusiv (nemutate pe zile de bursă)."""
        zile, an = [], self.emisa.year + 1
        while True:
            zi = _aniversare(self.emisa, an)
            if zi > self.scadenta:
                break
            zile.append(zi)
            an += 1
        if not zile or zile[-1] != self.scadenta:
            raise ValueError(f"{self.simbol}: scadența {zi_ro(self.scadenta)} nu cade la o aniversare")
        return zile


@dataclass(frozen=True)
class Perioada:
    inceput: date            # ultima plată de cupon sau emisiunea
    cupon: date              # următoarea plată
    fara_cupon: bool         # decontarea e după data de referință a cuponului următor

    @property
    def zile(self) -> int:
        """Zilele perioadei de cupon, împărțitorul dobânzii: 365, sau 366 când cuprinde 29 februarie."""
        return (self.cupon - self.inceput).days


def _aniversare(zi: date, an: int) -> date:
    try:
        return zi.replace(year=an)
    except ValueError:
        raise ValueError(f"emisiune din {zi_ro(zi)}: ziua cuponului într-un an nebisect e neverificată")


def perioada(e: Emisiune, decontare: date) -> Perioada:
    if not e.emisa <= decontare < e.scadenta:
        raise ValueError(f"{e.simbol}: decontarea {zi_ro(decontare)} nu e între emisiune ({zi_ro(e.emisa)}) "
                         f"și scadență ({zi_ro(e.scadenta)})")
    inceput = e.emisa
    for cupon in e.cupoane():
        if decontare < cupon:
            break
        inceput = cupon
    referinte = [r for r in e.referinte if inceput < r < cupon]
    if len(referinte) > 1:
        raise ValueError(f"{e.simbol}: două date de referință pentru cuponul din {zi_ro(cupon)}")
    if referinte:
        fara_cupon = decontare > referinte[0]
    elif decontare > cupon - timedelta(days=FEREASTRA_REFERINTA):
        raise ValueError(f"{e.simbol}: decontarea {zi_ro(decontare)} e în ultimele {FEREASTRA_REFERINTA} "
                         f"de zile dinaintea cuponului din {zi_ro(cupon)}; trebuie data de referință")
    else:
        fara_cupon = False
    return Perioada(inceput, cupon, fara_cupon)


def dobanda_acumulata(e: Emisiune, decontare: date) -> Decimal:
    """Dobânda acumulată pe un titlu, în lei, nerotunjită; negativă după data de referință."""
    p = perioada(e, decontare)
    if p.fara_cupon:
        return -e.cupon_lei * (p.cupon - decontare).days / p.zile
    return e.cupon_lei * (decontare - p.inceput).days / p.zile


POTRIVIT = "potrivit"
DIFERIT = "diferit"
REFUZAT = "refuzat"       # calculul se oprește (lipsește o dată) sau rândul nu e tranzacționare pe bursă
PIATA_BURSA = "REGT"


@dataclass(frozen=True)
class Verificare:
    zi: date
    stare: str
    observat: Decimal | None = None
    calculat: Decimal | None = None
    admis: Decimal | None = None
    motiv: str = field(default="")


def abatere_admisa(volum: int) -> Decimal:
    return Decimal("0.005") + Decimal("0.00005") + Decimal("0.005") / volum


def verifica_istoric(e: Emisiune, istoric, calendar) -> list[Verificare]:
    """Dobânda din fiecare zi a istoricului BVB, față de calcul, la decontarea T+2 a zilei."""
    rezultat = []
    for z in istoric.zile:
        if z.piata != PIATA_BURSA:
            rezultat.append(Verificare(z.zi, REFUZAT, motiv=f"piața {z.piata}, nu {PIATA_BURSA}"))
            continue
        try:
            calculat = dobanda_acumulata(e, calendar.decontare(z.zi))
        except ValueError as ex:
            rezultat.append(Verificare(z.zi, REFUZAT, motiv=str(ex)))
            continue
        admis = abatere_admisa(z.volum)
        stare = POTRIVIT if abs(z.dobanda_observata - calculat) <= admis else DIFERIT
        rezultat.append(Verificare(z.zi, stare, z.dobanda_observata, calculat, admis))
    return rezultat
