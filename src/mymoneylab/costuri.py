"""Zona 1: costul unui ordin, break-even-ul și profitul net, pe profilul de cost.

Profilurile sunt date (`profiluri_cost.json`), construite din Anexa 3A brokerului.

Ce rămâne al apelantului, nu al codului (un document de lucru privat, datoriile 3, 4 și 15):
  - baza comisionului la Fidelis: prețul (`BAZA_PRET`) sau valoarea cu dobânda acumulată
    (`BAZA_CU_DOBANDA`); se cere numai când există dobândă, fiindcă altfel nu schimbă nimic;
  - cursul BNR aplicat comisionului fix în euro, ca număr: ziua lui o alege apelantul;
  - rotunjirea: calculul nu rotunjește la pașii intermediari. Exemplul a) din SPEC iese
    10,1145 numai așa; cu comisionul fix rotunjit la 1,60 lei înainte, ar ieși 10,1144.
    `rotunjeste` e numai pentru afișare. Excepția, la cerere (`brut_la_ban=True`, calculatorul): la Fidelis cu
    dobândă, prețul brut pe titlu (prețul + dobânda acumulată) se rotunjește la ban înainte de înmulțirea cu
    cantitatea, cum ies valorile tranzacțiilor pe BVB (toate cele 700 din 2 și 3.11.2026, `docs/Ghid-ordin-Fidelis.md`);
    jumătatea de ban, în sus; dobânda, întâi la 4 zecimale (R2710A, 5.11.2026: 100,2499 + 0,355068 dă 100,61 pe
    BVB, nu 100,60; cu regula aceasta, 1.235 de execuții din 1.235, 2–5.11). Dobânda ordinului devine
    cantitate × (brutul la ban − prețul);
    dobânda câștigată din `Rezultat` rămâne cea acumulată, iar diferența de rotunjire intră în rezultatul din preț.
    Comisionul nu se rotunjește (datoria 15; confirmat de Helpdesk brokerului, 11.11.2026: sistemul ține mai multe
    zecimale, ecranul arată 2).

Banii sunt `Decimal`; un `float` se refuză.

În euro (profilul `incarca_profiluri(moneda="EUR")`, datoria 21) calculul e același, iar sumele sunt în euro: „lei”
din numele câmpurilor înseamnă moneda emisiunii. Baza comisionului pe valoarea cu dobândă e măsurată numai în lei
(datoria 15); în euro e presupusă la fel, fără un ordin real care s-o probeze.
"""
import json
from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from pathlib import Path

BAZA_PRET = "pret"
BAZA_CU_DOBANDA = "cu_dobanda"
BAZE = (BAZA_PRET, BAZA_CU_DOBANDA)

FISIER_PROFILURI = Path(__file__).with_name("profiluri_cost.json")
CAMPURI = ("nume", "comision", "comision_aceeasi_zi", "fix_eur", "asf_cumparare")
ZERO = Decimal(0)
BAN = Decimal("0.01")
PAS_PRET = Decimal("0.0001")   # pasul prețului pe platformă


@dataclass(frozen=True)
class Profil:
    cheie: str
    nume: str
    comision: Decimal
    comision_aceeasi_zi: Decimal | None  # None: același comision și în aceeași zi
    fix_eur: Decimal
    asf_cumparare: Decimal
    sursa: str

    def rata(self, aceeasi_zi: bool) -> Decimal:
        if aceeasi_zi and self.comision_aceeasi_zi is not None:
            return self.comision_aceeasi_zi
        return self.comision


@dataclass(frozen=True)
class Ordin:
    """Un ordin, în lei. `total` = ce plătești la cumpărare, ce primești la vânzare."""
    valoare: Decimal   # cantitate × preț
    dobanda: Decimal   # cantitate × dobânda acumulată pe titlu
    comision: Decimal
    asf: Decimal
    fix: Decimal
    total: Decimal


@dataclass(frozen=True)
class Rezultat:
    cumparare: Ordin
    vanzare: Ordin
    dobanda: Decimal   # câștigată pe perioada deținerii: cantitate × (dobânda la vânzare − la cumpărare) + cupoanele
    din_pret: Decimal  # net − dobanda
    net: Decimal       # vanzare.total − cumparare.total + cupoanele
    cupoane: Decimal = Decimal(0)   # cupoanele încasate între cumpărare și vânzare, în lei, pe toată cantitatea


def incarca_profiluri(cale=FISIER_PROFILURI, moneda: str = "RON") -> dict[str, Profil]:
    """Citește profilurile; un câmp lipsă sau o cifră care nu e număr oprește încărcarea. `moneda="EUR"`: secțiunea
    „eur” (Fidelis în euro, datoria 21), cu sursa ei; separat, ca listele în lei (calculatorul, pagina) să n-o ia."""
    date = json.loads(Path(cale).read_text(encoding="utf-8"))
    if moneda == "EUR":
        date = date.get("eur", {})
    elif moneda != "RON":
        raise ValueError(f"moneda {moneda!r}: RON sau EUR")
    sursa = date.get("sursa")
    if not sursa:
        raise ValueError(f"{cale}: profilurile n-au sursă")
    profiluri = {}
    for cheie, p in date.get("profiluri", {}).items():
        lipsa = [c for c in CAMPURI if c not in p]
        if lipsa:
            raise ValueError(f"{cale}: profilul {cheie} n-are {', '.join(lipsa)}")
        try:
            profiluri[cheie] = Profil(
                cheie=cheie, nume=p["nume"], comision=Decimal(p["comision"]),
                comision_aceeasi_zi=None if p["comision_aceeasi_zi"] is None
                else Decimal(p["comision_aceeasi_zi"]),
                fix_eur=Decimal(p["fix_eur"]), asf_cumparare=Decimal(p["asf_cumparare"]), sursa=sursa)
        except ArithmeticError as e:
            raise ValueError(f"{cale}: profilul {cheie} are o cifră care nu e număr") from e
    if not profiluri:
        raise ValueError(f"{cale}: niciun profil")
    return profiluri


def rotunjeste(suma: Decimal, zecimale: int) -> Decimal:
    """Pentru afișare: jumătatea se rotunjește în sus."""
    return suma.quantize(Decimal(1).scaleb(-zecimale), rounding=ROUND_HALF_UP)


def _bani(*valori):
    for v in valori:
        if not isinstance(v, (Decimal, int)) or isinstance(v, bool):
            raise TypeError(f"banii se dau ca Decimal, nu {type(v).__name__}: {v!r}")


def _pe_dobanda(baza, dobanda: Decimal) -> bool:
    """True dacă comisionul se ia și pe dobânda acumulată."""
    if baza is None:
        if dobanda:
            raise ValueError("baza comisionului (BAZA_PRET sau BAZA_CU_DOBANDA) e deschisă; o dă apelantul")
        return False
    if baza not in BAZE:
        raise ValueError(f"baza comisionului necunoscută: {baza!r}; una din {BAZE}")
    return baza == BAZA_CU_DOBANDA


def _fix(profil: Profil, curs) -> Decimal:
    if not profil.fix_eur:
        return ZERO
    if curs is None:
        raise ValueError(f"{profil.nume}: comisionul fix e în euro; cursul BNR îl dă apelantul")
    _bani(curs)
    return profil.fix_eur * curs


def brut_pe_titlu(pret: Decimal, dobanda: Decimal) -> Decimal:
    """Prețul + dobânda acumulată rotunjită la 4 zecimale, rotunjit la ban (jumătatea în sus, amândouă): cum ies
    valorile tranzacțiilor pe BVB."""
    return (pret + dobanda.quantize(PAS_PRET, rounding=ROUND_HALF_UP)).quantize(BAN, rounding=ROUND_HALF_UP)


def _ordin(profil, cantitate, pret, dobanda, baza, curs, aceeasi_zi, cumpar: bool, brut_la_ban=False) -> Ordin:
    _bani(pret, dobanda)
    valoare = cantitate * pret
    dob = cantitate * (brut_pe_titlu(pret, dobanda) - pret if brut_la_ban and dobanda else dobanda)
    comision = profil.rata(aceeasi_zi) * (valoare + (dob if _pe_dobanda(baza, dobanda) else ZERO))
    asf = profil.asf_cumparare * valoare if cumpar else ZERO
    fix = _fix(profil, curs)
    if cumpar:
        total = valoare + dob + comision + asf + fix
    else:
        total = valoare + dob - comision - fix
    return Ordin(valoare, dob, comision, asf, fix, total)


def cumparare(profil: Profil, cantitate: int, pret: Decimal, *, dobanda: Decimal = ZERO,
              baza=None, curs=None, aceeasi_zi=False, brut_la_ban=False) -> Ordin:
    return _ordin(profil, cantitate, pret, dobanda, baza, curs, aceeasi_zi, True, brut_la_ban)


def vanzare(profil: Profil, cantitate: int, pret: Decimal, *, dobanda: Decimal = ZERO,
            baza=None, curs=None, aceeasi_zi=False, brut_la_ban=False) -> Ordin:
    return _ordin(profil, cantitate, pret, dobanda, baza, curs, aceeasi_zi, False, brut_la_ban)


def profit(profil: Profil, cantitate: int, pret_cumparare: Decimal, pret_vanzare: Decimal, *,
           dobanda_cumparare: Decimal = ZERO, dobanda_vanzare: Decimal = ZERO,
           baza=None, curs=None, aceeasi_zi=False, brut_la_ban=False, cupoane: Decimal = ZERO) -> Rezultat:
    """Profitul net, cu rezultatul din preț și dobânda câștigată arătate separat. `cupoane`: lei încasați ca
    cupon între cumpărare și vânzare (`calculator.cupoane_incasate`); intră în dobândă și în net, nu în rezultatul din
    preț, deci nici în break-even și în prețul țintei.

    Fără impozit: Fidelis e neimpozabil; la acțiuni, baza impozitului e deschisă (datoria 13).
    """
    k = dict(baza=baza, curs=curs, aceeasi_zi=aceeasi_zi, brut_la_ban=brut_la_ban)
    c = cumparare(profil, cantitate, pret_cumparare, dobanda=dobanda_cumparare, **k)
    v = vanzare(profil, cantitate, pret_vanzare, dobanda=dobanda_vanzare, **k)
    net = v.total - c.total + cupoane
    dobanda = cantitate * (dobanda_vanzare - dobanda_cumparare) + cupoane
    return Rezultat(c, v, dobanda, net - dobanda, net, cupoane)


def break_even(profil: Profil, cantitate: int, pret_cumparare: Decimal, *,
               dobanda_cumparare: Decimal = ZERO, dobanda_vanzare: Decimal = ZERO,
               baza=None, curs=None, aceeasi_zi=False, brut_la_ban=False) -> Decimal:
    """Prețul de vânzare la care rezultatul din preț e zero; dobânda nu intră (SPEC, zona 1).

    Rezultatul din preț e liniar în prețul de vânzare S: din_pret(S) = cantitate × S × (1 − c) − K,
    deci S = K / (cantitate × (1 − c)), iar K = −din_pret(0).
    Fără dobândă și fără comision fix: S = preț × (1 + c) / (1 − c).
    """
    return pret_tinta(profil, cantitate, pret_cumparare, ZERO, dobanda_cumparare=dobanda_cumparare,
                      dobanda_vanzare=dobanda_vanzare, baza=baza, curs=curs, aceeasi_zi=aceeasi_zi,
                      brut_la_ban=brut_la_ban)


def pret_tinta(profil: Profil, cantitate: int, pret_cumparare: Decimal, procent: Decimal, *,
               dobanda_cumparare: Decimal = ZERO, dobanda_vanzare: Decimal = ZERO,
               baza=None, curs=None, aceeasi_zi=False, brut_la_ban=False) -> Decimal:
    """Prețul de vânzare la care rezultatul din preț e `procent`% din totalul cumpărării; dobânda nu intră.

    Ca la break-even (procentul 0): S = (procent / 100 × totalul cumpărării + K) / (cantitate × (1 − c)).
    Cu `brut_la_ban` și dobândă la vânzare, rezultatul din preț urcă în trepte (brutul pe titlu sare din ban în ban):
    formula dă punctul de plecare, iar prețul întors e cel mai mic de pe grila de 4 zecimale la care ținta e atinsă.
    """
    k = dict(dobanda_cumparare=dobanda_cumparare, dobanda_vanzare=dobanda_vanzare,
             baza=baza, curs=curs, aceeasi_zi=aceeasi_zi, brut_la_ban=brut_la_ban)
    la_zero = profit(profil, cantitate, pret_cumparare, ZERO, **k)
    tinta = procent / 100 * la_zero.cumparare.total
    s = (tinta - la_zero.din_pret) / (cantitate * (1 - profil.rata(aceeasi_zi)))
    if not (brut_la_ban and dobanda_vanzare):
        return s
    atinsa = lambda x: profit(profil, cantitate, pret_cumparare, x, **k).din_pret >= tinta
    s = s.quantize(PAS_PRET, rounding=ROUND_CEILING)
    while not atinsa(s):
        s += PAS_PRET
    while atinsa(s - PAS_PRET):
        s -= PAS_PRET
    return s
