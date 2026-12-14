"""Registrul de ordine descărcat (`descarca_bvb.py`: tabelul `gvMMOrderBook` de pe pagina BVB a emisiunii, primele 5
niveluri, „Bid Vol, Bid, Ask, Ask Vol”), citit și măsurat la cantitatea autorului (SPEC, standardul zonei 5:
diferența bid-ask și costul unui ordin prin registru).

  - seara: `descarcari/«zi»/registru/«simbol».html`, după închidere (descărcarea de 18:15): ordinele rămase în
    registru pentru ședința următoare; dimineața: `descarcari/«zi»/dimineata/registru/`, după licitația de deschidere;
  - bid = cel mai mare preț de cumpărare, ask = cel mai mic preț de vânzare; mijlocul = (bid + ask) / 2;
  - diferența = ask − bid, în lei pe titlu și în % din mijloc;
  - un ordin de q titluri prin registru: la cumpărare ia nivelurile ask de sus în jos, la vânzare pe cele bid, cât
    acoperă; prețul mediu = Σ preț × titluri / q; costul față de mijloc = |prețul mediu − mijlocul| × q, în lei și în
    % din mijloc × q: cât plătește ordinul peste prețul „de mijloc”, din diferență și din adâncime. Când cele 5 niveluri
    n-au q titluri, execuția e parțială și se spune.
Nu acoperă: ordinele de sub nivelul 5, ordinele ascunse (iceberg), ce se schimbă până la ședința în care se pune
ordinul; un singur registru pe zi (seara) sau pe dimineață. Descriptiv, nu prag (datoria 11).
"""
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from mymoneylab import istoric_bvb
from mymoneylab.descarca_bvb import DIMINEATA

SEARA = "seara"
CUMPARARE, VANZARE = "cumpărare", "vânzare"

_RAND = re.compile(r"<tr>(.*?)</tr>", re.S)
_CELULA = re.compile(r'<td align="right">([^<]*)</td>')
_ZI = re.compile(r"\d{4}-\d{2}-\d{2}")


@dataclass(frozen=True)
class Nivel:
    bid_vol: int | None
    bid: Decimal | None
    ask: Decimal | None
    ask_vol: int | None


@dataclass(frozen=True)
class Registru:
    simbol: str
    zi: date
    moment: str                       # SEARA sau DIMINEATA
    sursa: str                        # calea, de la `descarcari/`
    niveluri: tuple

    # Un nivel cu prețul 0 sau cu 0 titluri e o parte goală a registrului, nu un preț (B69, auditul v2: R3011A, fără
    # vânzători, „ask 0,0000, 0 titluri”, dădea b-a % −200,00).
    @property
    def bid(self) -> Decimal | None:
        return next((n.bid for n in self.niveluri if n.bid and n.bid_vol != 0), None)

    @property
    def ask(self) -> Decimal | None:
        return next((n.ask for n in self.niveluri if n.ask and n.ask_vol != 0), None)

    @property
    def mijloc(self) -> Decimal | None:
        return None if self.bid is None or self.ask is None else (self.bid + self.ask) / 2

    @property
    def diferenta(self) -> Decimal | None:
        return None if self.mijloc is None else self.ask - self.bid

    @property
    def diferenta_pc(self) -> Decimal | None:
        return None if self.mijloc is None else self.diferenta / self.mijloc * 100


@dataclass(frozen=True)
class Executie:
    parte: str                        # CUMPARARE sau VANZARE
    cantitate: int                    # cerută
    executat: int                     # cât acoperă cele 5 niveluri, cel mult cantitatea
    pasi: tuple                       # ((prețul, titluri), …) în ordinea nivelurilor
    mijloc: Decimal

    @property
    def complet(self) -> bool:
        return self.executat == self.cantitate

    @property
    def valoare(self) -> Decimal:
        return sum((p * v for p, v in self.pasi), Decimal(0))

    @property
    def pret_mediu(self) -> Decimal | None:
        return self.valoare / self.executat if self.executat else None

    @property
    def cost(self) -> Decimal | None:
        """Lei peste mijloc: la cumpărare, plătit în plus; la vânzare, încasat în minus."""
        return None if not self.executat else abs(self.valoare - self.executat * self.mijloc)

    @property
    def cost_pc(self) -> Decimal | None:
        return None if not self.executat else self.cost / (self.executat * self.mijloc) * 100


def _numar(x: str):
    x = x.replace("&nbsp;", "").strip()
    return None if not x else x.replace(".", "").replace(",", ".")


def citeste(html: str) -> tuple:
    """Nivelurile din fragmentul `gvMMOrderBook`, de sus în jos; o celulă goală e None."""
    rez = []
    for rand in _RAND.findall(html):
        c = [_numar(x) for x in _CELULA.findall(rand)]
        if len(c) != 4:
            continue
        rez.append(Nivel(None if c[0] is None else int(c[0]), None if c[1] is None else Decimal(c[1]),
                         None if c[2] is None else Decimal(c[2]), None if c[3] is None else int(c[3])))
    return tuple(rez)


def cale(simbol: str, zi: date, moment: str, dosar=istoric_bvb.DOSAR) -> Path:
    baza = Path(dosar) / "descarcari" / zi.isoformat()
    return (baza / DIMINEATA if moment == DIMINEATA else baza) / "registru" / f"{simbol}.html"


def incarca(simbol: str, zi: date, moment: str = SEARA, dosar=istoric_bvb.DOSAR) -> Registru | None:
    """Registrul emisiunii din ziua și momentul date; None, când nu s-a descărcat."""
    f = cale(simbol, zi, moment, dosar)
    if not f.exists():
        return None
    return Registru(simbol, zi, moment, f.relative_to(Path(dosar)).as_posix(),
                    citeste(f.read_text(encoding="utf-8")))


def ultimul(simbol: str, zi: date, dosar=istoric_bvb.DOSAR) -> Registru | None:
    """Registrul de folosit într-un raport pe ziua `zi`: cel mai nou de seară până la `zi` inclusiv, niciodată unul de
    după ziua raportului. (Cel de dimineață îl lua raportul „după deschidere”, scos pe 18.11.2026.)"""
    radacina = Path(dosar) / "descarcari"
    zile = sorted((date.fromisoformat(d.name) for d in radacina.iterdir() if _ZI.fullmatch(d.name)),
                  reverse=True) if radacina.exists() else []
    for z in zile:
        if z <= zi:
            if (r := incarca(simbol, z, SEARA, dosar)) is not None:
                return r
    return None


def prin_registru(r: Registru, cantitate: int, parte: str = CUMPARARE) -> Executie | None:
    """Ordinul de `cantitate` titluri executat pe nivelurile registrului; None fără bid sau fără ask."""
    if r.mijloc is None:
        return None
    rest, pasi = cantitate, []
    for n in r.niveluri:
        p, v = (n.ask, n.ask_vol) if parte == CUMPARARE else (n.bid, n.bid_vol)
        if not p or not v or not rest:
            continue
        luat = min(v, rest)
        pasi.append((p, luat))
        rest -= luat
    return Executie(parte, cantitate, cantitate - rest, tuple(pasi), r.mijloc)
