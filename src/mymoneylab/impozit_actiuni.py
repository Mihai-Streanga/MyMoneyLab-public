"""Netul fiscal al unei vânzări de acțiuni sau ETF-uri: costul mediu ponderat pe simbol, impozitul pe câștig după
vechimea loturilor, pierderile necompensate (pasul 2 al planului v2; planul și proba: `docs/Netul-fiscal.md`).

**Ce înseamnă.** Câștigul unei vânzări se socotește față de prețul mediu plătit pe toate acțiunile aceleiași companii,
cu comisioanele; cota depinde de cât timp a fost ținută fiecare parte vândută; o pierdere nu scade impozitul altei
vânzări; acțiunile primite gratuit nu costă nimic.

**Regula** (art. 97 alin. (8^1), (8^2), (8^5) din Codul fiscal, materialul ANAF Iași din 2.06.2022):
  - costul fiscal = media ponderată pe simbol, cu costurile cumpărării; o vânzare scoate cantitatea × costul mediu;
  - câștigul = primit după costurile vânzării − cantitatea × costul mediu;
  - cota, pe fiecare parte a cantității vândute după vechimea lotului ei (primul intrat, primul ieșit): cel puțin
    `ZILE_AN` zile, cota mică, altfel cea mare (`COTE`, după ziua vânzării);
  - pierderea: impozit zero, fără compensare și fără report;
  - acțiunile gratuite: cantitate fără cost, lot nou cu ziua primirii.
**Concluzia agentului, nu text citit** (de verificat pe nota brokerului la prima vânzare): ziua lotului gratuit = ziua
primirii; vechimea între zilele tranzacțiilor; impozitul rotunjit la ban, jumătatea în sus.
**Cotele 2026** (3% și 6%, Legea 239/2025): numai din presă. O vânzare dinainte de 2023 se refuză: regimul de atunci
nu e cel din materialul citit.

`py -m mymoneylab.impozit_actiuni`: proba pe contul real (numai numărători și diferențe pe ecran).
"""
import sys
from collections import deque
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

CUMPARARE, GRATUITE, VANZARE = "cumpărare", "gratuite", "vânzare"
ZILE_AN = 365
# (de la ziua vânzării, cota la cel puțin un an, cota sub un an), de la cea mai nouă
COTE = ((date(2026, 1, 1), Decimal("0.03"), Decimal("0.06")),
        (date(2023, 1, 1), Decimal("0.01"), Decimal("0.03")))
_BAN = Decimal("0.01")


@dataclass(frozen=True)
class Operatie:
    zi: date
    fel: str                 # CUMPARARE, GRATUITE, VANZARE
    cantitate: int
    suma: Decimal            # plătit cu costurile (cumpărare), primit după costuri (vânzare), 0 (gratuite)


@dataclass(frozen=True)
class Vanzare:
    zi: date
    cantitate: int
    primit: Decimal
    cost: Decimal            # cantitatea × costul mediu, nerotunjit
    castig: Decimal          # primit − cost
    parti: tuple             # (cantitatea, zilele ținute, cota), pe loturi, primul intrat, primul ieșit
    impozit: Decimal         # la ban
    net: Decimal             # primit − impozit


def cote(zi: date) -> tuple[Decimal, Decimal]:
    """(cota la cel puțin un an, cota sub un an) pentru o vânzare din `zi`."""
    for de_la, mica, mare in COTE:
        if zi >= de_la:
            return mica, mare
    raise ValueError(f"vânzare din {zi}: înainte de {COTE[-1][0]}, regimul impozitului nu e cel acoperit aici")


def vanzari(operatii) -> tuple[list[Vanzare], int, Decimal]:
    """(vânzările, cantitatea ținută la sfârșit, costul ei) pentru operațiile unui simbol, în ordinea zilelor (la
    aceeași zi, ordinea dată). O vânzare cu mai multe acțiuni decât sunt ținute oprește."""
    q, cost, loturi, rez = 0, Decimal(0), deque(), []
    for o in sorted(operatii, key=lambda o: o.zi):
        if o.fel in (CUMPARARE, GRATUITE):
            q += o.cantitate
            cost += o.suma if o.fel == CUMPARARE else 0
            loturi.append([o.zi, o.cantitate])
            continue
        if o.fel != VANZARE:
            raise ValueError(f"operație necunoscută: {o.fel}")
        if o.cantitate > q:
            raise ValueError(f"vânzare din {o.zi}: {o.cantitate} acțiuni, ținute numai {q}")
        mica, mare = cote(o.zi)
        vandut = cost * o.cantitate / q
        q, cost = q - o.cantitate, cost - vandut
        parti, rest = [], o.cantitate
        while rest:
            lot = loturi[0]
            k = min(rest, lot[1])
            zile = (o.zi - lot[0]).days
            parti.append((k, zile, mica if zile >= ZILE_AN else mare))
            lot[1] -= k
            rest -= k
            if lot[1] == 0:
                loturi.popleft()
        castig = o.suma - vandut
        imp = Decimal(0)
        if castig > 0:
            imp = sum(castig * k / o.cantitate * c for k, _, c in parti).quantize(_BAN, rounding=ROUND_HALF_UP)
        rez.append(Vanzare(o.zi, o.cantitate, o.suma, vandut, castig, tuple(parti), imp, o.suma - imp))
    return rez, q, cost


def la_precizia_platformei(x: Decimal) -> Decimal:
    """`x` cum îl dă `AvgPrice` din API: float pe 32 de biți (`docs/API-broker.md`), apoi 4 zecimale."""
    import struct
    return Decimal(struct.unpack("f", struct.pack("f", float(x)))[0]).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def din_istoric(ops) -> dict:
    """simbol → [Operatie], din operațiile instantaneului (`istoric.operatie`): cumpărările și vânzările, cu `suma`
    platformei (comisionul real inclus)."""
    from mymoneylab import istoric
    rez = {}
    for o in ops:
        rez.setdefault(o.simbol, []).append(
            Operatie(o.ora.date(), CUMPARARE if o.sens == istoric.CUMPARARE else VANZARE, o.cantitate, o.suma))
    return rez


def main(argv) -> int:
    """Proba 3 din `docs/Netul-fiscal.md`, pe contul real: pe ecran numai numărători și diferențe."""
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from mymoneylab import emisiuni, istoric, portofoliu
    d = portofoliu.incarca_complet()
    if "operatii" not in d:
        print("în instantaneul salvat nu sunt operații (citește din nou din API, pe „Portofoliu”)")
        return 1
    fidelis = emisiuni.incarca()
    ops = [istoric.operatie(x) for x in d["operatii"]]
    pe_simbol = din_istoric(o for o in ops if o.simbol not in fidelis)
    ist = {t.simbol: t for t in istoric.calculeaza(d["operatii"]).titluri}
    avg = {h["symbol"]: (int(h["quantity"]), Decimal(str(h["avgPrice"]))) for h in d.get("holdings", [])}
    pozitii = egale_ist = egale_platf = fara_platf = vanzari_n = 0
    dif = []
    for i, (s, oo) in enumerate(sorted(pe_simbol.items()), 1):
        vv, q, cost = vanzari(oo)
        vanzari_n += len(vv)
        if q == 0:
            continue
        pozitii += 1
        t = ist.get(s)
        cost_ist = None if t is None else t.platit - t.baza
        if cost_ist is not None and abs(cost.quantize(_BAN, rounding=ROUND_HALF_UP) - cost_ist) <= _BAN / 2:
            egale_ist += 1
        else:
            dif.append(f"titlul {i}: față de istoric, {cost_ist and cost - cost_ist}")
        if s not in avg or avg[s][0] != q:
            fara_platf += 1
            continue
        if la_precizia_platformei(cost / q) == avg[s][1]:
            egale_platf += 1
        else:
            dif.append(f"titlul {i}: costul mediu − AvgPrice = {cost / q - avg[s][1]:+.6f} lei pe acțiune "
                       f"({sum(1 for o in oo if o.fel == CUMPARARE)} cumpărări; pe total "
                       f"{cost - q * avg[s][1]:+.2f} lei)")
    print(f"acțiuni și ETF-uri în istoricul contului: {len(pe_simbol)} titluri; poziții ținute: {pozitii}; "
          f"vânzări: {vanzari_n}")
    print(f"costul ținut: egal cu istoric.calculeaza la ban în {egale_ist} din {pozitii}; costul mediu pe acțiune, "
          f"trecut prin float pe 32 de biți și rotunjit la 4 zecimale, egal cu AvgPrice al platformei în {egale_platf} "
          f"din {pozitii - fara_platf} (fără poziția în platformă sau cu altă cantitate: {fara_platf})")
    for x in dif:
        print("  " + x)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
