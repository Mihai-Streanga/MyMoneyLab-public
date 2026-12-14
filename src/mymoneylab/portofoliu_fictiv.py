"""A1, portofoliul fictiv: tu față de piață, după toate costurile (pasul 3 al planului autorului, punctul 5,
un document de lucru privat; regulile 1–5, aprobate de autor pe 28.11.2026: „facem”).

**Ce înseamnă.** La fiecare cumpărare reală de acțiuni, un „tu din altă variantă” dă aceeași sumă, în aceeași zi, pe
ETF-ul pe BET (TVBETETF), adică pe toată bursa, fără să aleagă firme. Azi se pun alături: cât ai avea în mână din
fiecare alegere și cât ai fi avut din aceiași bani în piață. Răspunde la „alegerile mele bat piața, după toate
costurile?”.

**Regulile** (aprobate):
  1. intră numai cumpărările de acțiuni (`prima_pagina.fel` = acțiune; FP e acțiune); ETF-urile și Fidelis, nu;
  2. suma = tot ce a ieșit din cont la cumpărarea reală (`Ammount` din `Activity`: valoarea, comisionul, ASF), adunată
     pe titlu și zi (un ordin executat în bucăți are comisionul fix o dată, pe prima). Partea fictivă face un ordin pe
     zi: TVBETETF la închiderea zilei (sau ultima de dinainte), profilul `tvbetetf` (0,35%, ASF 0,04%, 0,3 euro la
     cursul BNR din ziua tranzacției); unități întregi, cât încap în sumă; restul rămâne numerar;
  3. la o vânzare reală, se vinde în aceeași zi, la închidere, aceeași parte din TVBETETF-ul legat de titlul acela
     (unitățile × cantitatea vândută / cantitatea ținută, în jos; toate, când titlul se vinde întreg), cu comisionul și
     impozitul pe câștig (`impozit_actiuni`: costul mediu, 3% sau 6% după vechimea lotului); banii rămân numerar pe
     ambele părți;
  4. dividendele titlului intră pe partea reală ca bani, din ziua ex (`dividende_bvb`): cantitatea ținută înainte de
     ziua ex × dividendul brut × (1 − impozitul anului), minus comisionul de 1% (cel puțin 0,2, cel mult 1 euro).
     TVBETETF nu plătește dividende: le are în preț;
  5. „azi” = ce ai avea în mână dacă ai vinde azi, pe amândouă părțile: închiderea ultimei ședințe, minus comisionul
     de vânzare și impozitul pe câștig, plus numerarul.

**Ce nu acoperă** (concluzia agentului, nu text citit): ora cumpărării reale (partea fictivă ia închiderea zilei);
impozitul pe partea fictivă se socotește pe fiecare titlu în parte, deși un cont real ar avea un singur cost mediu pe
TVBETETF; dividendul se numără din ziua ex, nu din ziua plății, iar baza comisionului lui (netul după impozit) și
dacă `Ammount` la vânzare e înainte de impozit sunt de verificat la primul dividend și la prima vânzare; acțiunile
gratuite și splitul nu apar în jurnal.

**Scrierea lunară** (cererea autorului, 28.11.2026: „trebuie să facem asta de comparație la finalul fiecărei luni ca să
vedem”): în ultima ședință a lunii (după calendarul bursei, ca M1), totalul și rândurile pe titluri, în `LUNAR`, un rând
pe lună; o lună scrisă nu se rescrie. Fișierul stă lângă jurnalul de decizii, în `date/personal/` (sumele contului;
ignorat de git). Pe „Ponderi”, sub tabel, lunile scrise.

`py -m mymoneylab.portofoliu_fictiv`: tabelul pe ecran (din contul autorului: cifre, fără identificatori);
`--scrie`: și rândul lunii, în ultima ședință a ei.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_FLOOR, Decimal
from pathlib import Path

from mymoneylab import costuri, curs_bnr, dividende_bvb, emisiuni, impozit_actiuni, istoric_actiuni, prima_pagina

PIATA = "TVBETETF"
LUNAR = Path(__file__).resolve().parents[2] / "date" / "personal" / "jurnal" / "fata-de-piata.jsonl"
ACTIUNI, ETF = "actiuni_bvb", "tvbetetf"          # profilurile din `profiluri_cost.json`
ZERO = Decimal(0)
DIV_MIN_EUR, DIV_MAX_EUR = Decimal("0.2"), Decimal("1")


@dataclass(frozen=True)
class Operatie:
    """O zi pe un titlu: cumpărare (suma plătită, pozitivă) sau vânzare (suma primită, înainte de impozit)."""
    simbol: str
    zi: date
    fel: str                 # impozit_actiuni.CUMPARARE sau VANZARE
    cantitate: int
    suma: Decimal


@dataclass
class Rand:
    simbol: str
    prima_zi: date
    dat: Decimal = ZERO              # suma cumpărărilor reale
    cantitate: int = 0               # ținută azi, real
    unitati: int = 0                 # TVBETETF fictiv, ținut azi
    numerar_real: Decimal = ZERO     # din vânzări (după impozit) și dividende
    numerar_fictiv: Decimal = ZERO   # restul cumpărărilor și vânzările fictive (după impozit)
    dividende: Decimal = ZERO
    real_azi: Decimal = ZERO         # numerarul + ce ai primi azi din ce ții, după costuri și impozit
    fictiv_azi: Decimal = ZERO
    ordine_fictive: list = field(default_factory=list)   # (zi, fel, unități, prețul, totalul), pentru verificare

    @property
    def diferenta(self) -> Decimal:
        return self.real_azi - self.fictiv_azi


@dataclass(frozen=True)
class Rezultat:
    zi: date                         # ultima ședință TVBETETF: ziua lui „azi”
    randuri: tuple
    dat: Decimal
    real_azi: Decimal
    fictiv_azi: Decimal
    lipsa: tuple = ()                # titluri lăsate deoparte, cu motivul

    @property
    def diferenta(self) -> Decimal:
        return self.real_azi - self.fictiv_azi


def din_jurnal(fisier=None, lista=None) -> list[Operatie]:
    """Execuțiile de acțiuni din jurnalul de decizii (regula 1), adunate pe (titlu, zi, sens) (regula 2)."""
    from mymoneylab import jurnal
    fisier = Path(fisier or jurnal.FISIER)
    lista = emisiuni.incarca() if lista is None else lista
    adunat: dict = {}
    if not fisier.is_file():
        return []
    for linie in fisier.read_text(encoding="utf-8").splitlines():
        if not linie.strip():
            continue
        r = json.loads(linie)
        if r.get("fel") != "executie":
            continue
        e = r["executie"]
        s, op = str(e["Symbol"]), e["OpType"]
        if op not in ("Buy", "Sell") or prima_pagina.fel(s, lista) != prima_pagina.ACTIUNE:
            continue
        fel = impozit_actiuni.CUMPARARE if op == "Buy" else impozit_actiuni.VANZARE
        cheie = (s, date.fromisoformat(str(e["Date"])[:10]), fel)
        q, suma = adunat.get(cheie, (0, ZERO))
        adunat[cheie] = (q + abs(int(Decimal(str(e["Quantity"])))), suma + abs(Decimal(str(e["Ammount"]))))
    return [Operatie(s, z, f, q, suma) for (s, z, f), (q, suma) in sorted(adunat.items(), key=lambda kv: (kv[0][1], kv[0][0]))]


def _pret(inchideri: dict, zi: date) -> tuple[date, Decimal] | None:
    """(ziua, închiderea) la `zi` sau ultima de dinainte."""
    zile = [z for z in inchideri if z <= zi]
    if not zile:
        return None
    z = max(zile)
    return z, inchideri[z]


_INCHIDERI: dict = {}     # (simbol, dosarul) → (data și mărimea fișierului, închiderile): citite o dată cât nu se schimbă


def inchideri(simbol: str, dosar=None) -> dict[date, Decimal]:
    dosar = Path(dosar or istoric_actiuni.DOSAR)
    f = dosar / f"{simbol}.csv"
    semn = (f.stat().st_mtime_ns, f.stat().st_size) if f.exists() else None
    cheie = (simbol, str(dosar.resolve()))
    gasit = _INCHIDERI.get(cheie)
    if gasit is None or gasit[0] != semn:
        gasit = _INCHIDERI[cheie] = (semn, {z.data: z.inchidere for z in istoric_actiuni.citeste(simbol, dosar)
                                            if z.inchidere})
    return dict(gasit[1])


def _unitati(profil, suma: Decimal, pret: Decimal, fix_curs: Decimal) -> int:
    """Cele mai multe unități întregi cu totalul cumpărării (cu costurile) cel mult `suma`."""
    k = 1 + profil.comision + profil.asf_cumparare
    u = max(int(((suma - profil.fix_eur * fix_curs) / (pret * k)).to_integral_value(ROUND_FLOOR)), 0)
    while u > 0 and costuri.cumparare(profil, u, pret, curs=fix_curs).total > suma:
        u -= 1
    return u


def _vanzare_neta(ops: list, profil, q: int, pret: Decimal, zi: date, curs: Decimal) -> tuple[Decimal, Decimal]:
    """(primit după costuri, impozitul) pe q bucăți vândute în `zi`, cu istoria `ops` (impozit_actiuni.Operatie)."""
    primit = costuri.vanzare(profil, q, pret, curs=curs).total
    v, _, _ = impozit_actiuni.vanzari(ops + [impozit_actiuni.Operatie(zi, impozit_actiuni.VANZARE, q, primit)])
    return primit, v[-1].impozit


def _dividende(simbol: str, ops: list[Operatie], plati: list, pana: date, curs) -> Decimal:
    """Regula 4: dividendele nete cu ziua ex după prima cumpărare și până la `pana`, pe cantitatea ținută înainte."""
    tot = ZERO
    for p in plati:
        if p.data_ex > pana:
            continue
        q = sum(o.cantitate if o.fel == impozit_actiuni.CUMPARARE else -o.cantitate for o in ops if o.zi < p.data_ex)
        if q <= 0:
            continue
        dupa = q * p.dividend * (1 - dividende_bvb.IMPOZIT[p.data_ex.year])
        eur = curs(p.data_ex)
        com = min(max(dupa * dividende_bvb.COMISION, DIV_MIN_EUR * eur), DIV_MAX_EUR * eur)
        tot += dupa - com
    return tot


def calculeaza(ops: list[Operatie], preturi, plati: dict | None = None, curs=None, profiluri=None,
               azi: date | None = None) -> Rezultat:
    """Regulile 1–5 pe operațiile `ops` (`din_jurnal`). `preturi(simbol)` → {zi: închiderea}; `curs(zi)` → euro în
    lei (BNR, în ziua tranzacției); `plati`: simbol → plățile `dividende_bvb`."""
    profiluri = profiluri or costuri.incarca_profiluri()
    pa, pe = profiluri[ACTIUNI], profiluri[ETF]
    if curs is None:
        cc = curs_bnr.incarca()
        curs = lambda z: cc.curs("EUR", z, curs_bnr.IN_ZIUA).valoare
    plati = dividende_bvb.incarca() if plati is None else plati
    etf = preturi(PIATA)
    zi = max(z for z in etf if azi is None or z <= azi)
    pe_titlu: dict[str, list[Operatie]] = {}
    for o in ops:
        if o.zi <= zi:
            pe_titlu.setdefault(o.simbol, []).append(o)
    randuri, lipsa = [], []
    for s, oo in pe_titlu.items():
        try:
            randuri.append(_titlu(s, oo, preturi(s), etf, plati.get(s, []), curs, pa, pe, zi))
        except (ValueError, KeyError) as ex:
            lipsa.append((s, str(ex)))
    randuri.sort(key=lambda r: (r.prima_zi, r.simbol))
    dat = sum((r.dat for r in randuri), ZERO)
    return Rezultat(zi, tuple(randuri), dat, sum((r.real_azi for r in randuri), ZERO),
                    sum((r.fictiv_azi for r in randuri), ZERO), tuple(lipsa))


def _titlu(s, oo, pret_s, etf, plati, curs, pa, pe, zi) -> Rand:
    r = Rand(s, oo[0].zi)
    real, fictiv = [], []                      # impozit_actiuni.Operatie, pe fiecare parte
    for o in oo:
        x = _pret(etf, o.zi)
        if x is None:
            raise ValueError(f"{PIATA} n-are închidere până la {o.zi}")
        p, eur = x[1], curs(o.zi)
        if o.fel == impozit_actiuni.CUMPARARE:
            r.dat += o.suma
            r.cantitate += o.cantitate
            real.append(impozit_actiuni.Operatie(o.zi, o.fel, o.cantitate, o.suma))
            u = _unitati(pe, o.suma, p, eur)
            if u:
                b = costuri.cumparare(pe, u, p, curs=eur).total
                fictiv.append(impozit_actiuni.Operatie(o.zi, o.fel, u, b))
                r.unitati += u
            else:
                b = ZERO
            r.numerar_fictiv += o.suma - b
            r.ordine_fictive.append((o.zi, o.fel, u, p, b))
            continue
        if o.cantitate > r.cantitate:
            raise ValueError(f"vânzare pe {o.zi}: {o.cantitate} bucăți, ținute {r.cantitate}")
        v, _, _ = impozit_actiuni.vanzari(real + [impozit_actiuni.Operatie(o.zi, o.fel, o.cantitate, o.suma)])
        real.append(impozit_actiuni.Operatie(o.zi, o.fel, o.cantitate, o.suma))
        r.numerar_real += v[-1].net
        k = r.unitati if o.cantitate == r.cantitate else r.unitati * o.cantitate // r.cantitate
        r.cantitate -= o.cantitate
        if k:
            primit, imp = _vanzare_neta(fictiv, pe, k, p, o.zi, eur)
            fictiv.append(impozit_actiuni.Operatie(o.zi, o.fel, k, primit))
            r.numerar_fictiv += primit - imp
            r.unitati -= k
            r.ordine_fictive.append((o.zi, o.fel, k, p, primit - imp))
    r.dividende = _dividende(s, oo, plati, zi, curs)
    r.numerar_real += r.dividende
    eur = curs(zi)
    r.real_azi = r.numerar_real
    if r.cantitate:
        x = _pret(pret_s, zi)
        if x is None:
            raise ValueError(f"{s} n-are închidere până la {zi}")
        primit, imp = _vanzare_neta(real, pa, r.cantitate, x[1], zi, eur)
        r.real_azi += primit - imp
    r.fictiv_azi = r.numerar_fictiv
    if r.unitati:
        primit, imp = _vanzare_neta(fictiv, pe, r.unitati, etf[zi], zi, eur)
        r.fictiv_azi += primit - imp
    return r


def _b(x: Decimal) -> str:
    return str(x.quantize(Decimal("0.01")))


def scrie_luna(r: Rezultat, cale=LUNAR, cal=None, scris: date | None = None) -> bool:
    """Rândul lunii lui `r.zi` în `cale`, numai dacă `r.zi` e ultima ședință a lunii; False dacă nu e, sau dacă luna e
    scrisă deja."""
    from mymoneylab import regim, zile_bursa
    cal = cal or zile_bursa.incarca()
    if not regim._ultima_a_lunii(r.zi, cal):
        return False
    luna = f"{r.zi:%Y-%m}"
    cale = Path(cale)
    if luna in {x["luna"] for x in citeste_lunile(cale)}:
        return False
    cale.parent.mkdir(parents=True, exist_ok=True)
    rand = {"scris": (scris or date.today()).isoformat(), "luna": luna, "zi": r.zi.isoformat(), "dat": _b(r.dat),
            "real": _b(r.real_azi), "piata": _b(r.fictiv_azi), "diferenta": _b(r.diferenta),
            "titluri": [{"simbol": x.simbol, "dat": _b(x.dat), "real": _b(x.real_azi), "piata": _b(x.fictiv_azi)}
                        for x in r.randuri]}
    with open(cale, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rand, ensure_ascii=False) + "\n")
    return True


def citeste_lunile(cale=LUNAR) -> list[dict]:
    cale = Path(cale)
    if not cale.is_file():
        return []
    return [json.loads(x) for x in cale.read_text(encoding="utf-8").splitlines() if x.strip()]


def al_autorului(azi: date | None = None) -> Rezultat:
    return calculeaza(din_jurnal(), inchideri, azi=azi)


def main(argv) -> int:
    r = al_autorului()
    f = lambda x: f"{x:,.2f}".replace(",", " ")
    print(f"A1 la închiderea din {r.zi:%d.%m.%Y}: ai dat {f(r.dat)} lei; al tău azi {f(r.real_azi)}; "
          f"în {PIATA} {f(r.fictiv_azi)}; diferența {f(r.diferenta)}")
    for x in r.randuri:
        print(f"  {x.simbol:6} {x.prima_zi:%d.%m} dat {f(x.dat):>10} | real {f(x.real_azi):>10} | {PIATA} "
              f"{f(x.fictiv_azi):>10} ({x.unitati} u., rest {f(x.numerar_fictiv)}) | dif {f(x.diferenta)}")
    for s, m in r.lipsa:
        print(f"  lipsește {s}: {m}")
    if "--scrie" in argv:
        print(f"luna {r.zi:%m.%Y}: " + ("scrisă" if scrie_luna(r) else
                                         "nescrisă (nu e ultima ședință a lunii, sau e scrisă deja)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
