"""Zona 5 și datoria 17: licitația de deschidere și ordinele de cumpărare puse dinainte, pe tranzacțiile zilei.

Sursa: `descarcari/«zi»/tranzactii/«simbol».csv` (`descarca_bvb.py`, linkul „Descarcare rapida” de pe
bvb.ro), câte o execuție pe rând: simbolul, piața, prețul net, volumul, valoarea cu dobânda, data și ora
la secundă. Fișierul nu spune partea (BID, ASK, FIX) cum o arată brokerul:
  - **licitația de deschidere** = execuțiile de la ora 10:00:00 (în platforma brokerului, „FIX”; ghidul, tabelul
    fazelor). O licitație are un singur preț: execuții la 10:00:00 cu prețuri diferite opresc citirea;
  - **închiderea precedentă** = prețul de închidere al ultimei zile cu tranzacții pe REGT dinaintea zilei,
    din istoricul lipit (`istoric_lipit.py`): „Pret referinta” de la broker. Variația = preț / închidere − 1;
  - **un ordin de cumpărare la limita L**, în ziua aceea: minimul zilei (cel mai mic preț executat, cu ora
    primei execuții la el) și titlurile schimbate la L sau sub. Fără nicio execuție la L sau sub, ordinul
    sigur nu s-a executat; cu execuții acolo, execuția e posibilă, nu sigură (coada la același preț, ora
    punerii ordinului) — confirmarea e în „Activitate” din platformă. Distanța = minim − L, în lei și
    în procente din L.

Ordinele nu stau în cod: limitele vin pe linia de comandă. Cifrele sunt descriptive; pragurile rămân ale
autorului (datoria 11).

`py -m mymoneylab.deschidere [AAAA-LL-ZZ] [SIMBOL=LIMITA ...]`: fără zi, cea mai nouă descărcare.
"""
import json
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path

from mymoneylab import dobanda, istoric_lipit
from mymoneylab.descarca_bvb import ANTET_TRANZACTII, DIMINEATA, LA_CERERE
from mymoneylab.forma import zi_ro
from mymoneylab.istoric_bvb import DOSAR

ORA_DESCHIDERII = time(10, 0, 0)
_PRET = re.compile(r"\d+,\d{4}")
_VOLUM = re.compile(r"\d+")
_ORA = "%d.%m.%Y %H:%M:%S"


@dataclass(frozen=True)
class Tranzactie:
    piata: str
    pret: Decimal          # net, în lei pe titlu (nominal 100)
    volum: int
    valoare: Decimal       # lei, cu dobânda acumulată
    ora: time


@dataclass(frozen=True)
class Licitatie:
    simbol: str
    zi: date
    pret: Decimal
    volum: int
    executii: int
    zi_precedenta: date | None
    inchidere_precedenta: Decimal | None

    @property
    def variatie(self) -> Decimal | None:
        """%, față de închiderea ultimei zile cu tranzacții."""
        if self.inchidere_precedenta is None:
            return None
        return (self.pret / self.inchidere_precedenta - 1) * 100


@dataclass(frozen=True)
class Ordin:
    simbol: str
    zi: date
    limita: Decimal
    minim: Decimal | None          # None: nicio tranzacție în ziua aceea
    ora_minimului: time | None
    volum_la_limita: int           # titluri schimbate la limită sau sub

    @property
    def neexecutat(self) -> bool:
        return self.volum_la_limita == 0

    @property
    def distanta(self) -> Decimal | None:
        return None if self.minim is None else self.minim - self.limita

    @property
    def distanta_procent(self) -> Decimal | None:
        return None if self.minim is None else self.distanta / self.limita * 100


def _numar(text: str, forma, sursa, ce) -> Decimal:
    if not forma.fullmatch(text):
        raise ValueError(f"{sursa}: {ce}: formă necunoscută {text!r}")
    return Decimal(text.replace(",", "."))


JOS, SUS = -1, 1               # cumpărare: minimul ≤ nivelul; vânzare: maximul ≥ nivelul


def atins(sens: int, minim: Decimal, maxim: Decimal, nivel: Decimal) -> bool:
    return minim <= nivel if sens == JOS else maxim >= nivel


def citeste_csv(octeti: bytes, simbol: str, zi: date, sursa: str = "?") -> tuple:
    """Tranzacțiile zilei, în ordinea din fișier. O altă formă, alt simbol sau altă zi opresc citirea."""
    randuri = octeti.decode("ascii").splitlines()
    if not randuri or randuri[0].encode() != ANTET_TRANZACTII:
        raise ValueError(f"{sursa}: antetul nu e cel al tranzacțiilor zilei: {randuri[:1]}")
    rezultat = []
    for nr, rand in enumerate(randuri[1:], start=1):
        c = rand.split(";")
        if len(c) != 6:
            raise ValueError(f"{sursa}: rândul {nr} are {len(c)} câmpuri, nu 6")
        if c[0] != simbol:
            raise ValueError(f"{sursa}: rândul {nr}: simbolul {c[0]!r}, nu {simbol}")
        cand = datetime.strptime(c[5], _ORA)
        if cand.date() != zi:
            raise ValueError(f"{sursa}: rândul {nr}: ziua {zi_ro(cand.date())}, nu {zi_ro(zi)}")
        rezultat.append(Tranzactie(c[1], _numar(c[2], _PRET, sursa, f"rândul {nr}, Pret"),
                                   int(_numar(c[3], _VOLUM, sursa, f"rândul {nr}, Volum")),
                                   _numar(c[4], _PRET, sursa, f"rândul {nr}, Valoare"), cand.time()))
    return tuple(rezultat)


def tranzactii(simbol: str, zi: date, dosar=DOSAR, subdosar: str = "", piata: str | None = dobanda.PIATA_BURSA) -> tuple:
    """Execuțiile pe `piata` (REGT; None: toate, la titlurile din portofoliu, pe piața lor); fișierul lipsă oprește
    (zi nedescărcată sau emisiune fără descărcare). `subdosar`: `DIMINEATA`, pentru descărcarea de la 10:15."""
    rel = "/".join(x for x in (zi.isoformat(), subdosar, "tranzactii", f"{simbol}.csv") if x)
    toate = citeste_csv((Path(dosar) / "descarcari" / rel).read_bytes(), simbol, zi, rel)
    return tuple(t for t in toate if piata is None or t.piata == piata)


def descarcarile_zilei(zi: date, dosar=DOSAR) -> list:
    """[(ora descărcării, dosarul)] din ziua dată, încheiate (cu `sursa.json`): cea de dimineață și cele la cerere,
    cea mai nouă la urmă."""
    baza = Path(dosar) / "descarcari" / zi.isoformat()
    rez = []
    for s in [baza / DIMINEATA / "sursa.json", *(baza / LA_CERERE).glob("*/sursa.json")]:
        if s.is_file():
            rez.append((datetime.fromisoformat(json.loads(s.read_text(encoding="utf-8"))["descarcat"]), s.parent))
    return sorted(rez)


MARJA_VECHE = timedelta(seconds=5)       # la descărcările fără `ore`: ora registrului scris, minus marja
INTARZIERE_BVB = timedelta(minutes=15)   # tranzacțiile de pe bvb.ro vin cu întârziere în ședință (4.11.2026: până la 9 min)


def _taieturi(d: Path, zi: date) -> dict:
    """{simbol: ora până la care descărcarea are sigur toate tranzacțiile}: `ore` din `sursa.json` (clipa dinaintea
    cererii); la cele mai vechi, ora fișierului de registru, scris după cerere, minus `MARJA_VECHE`. De pe bvb.ro
    (`adresa` în `sursa.json`), încă `INTARZIERE_BVB` mai devreme; API-ul e în timp real."""
    j = json.loads((d / "sursa.json").read_text(encoding="utf-8"))
    inapoi = INTARZIERE_BVB if "adresa" in j else timedelta(0)
    if "ore" in j:
        ore = {s: datetime.fromisoformat(o) for s, o in j["ore"].items()}
    else:
        ore = {r.stem: datetime.fromtimestamp(r.stat().st_mtime) - MARJA_VECHE for r in (d / "registru").glob("*.html")}
    return {s: (o - inapoi).time() for s, o in ore.items() if (o - inapoi).date() == zi}


def _grupat(tranz, pana_la: time) -> dict:
    """{(ora, preț): Σ volum} pe REGT, înainte de `pana_la`: aceeași formă pentru API (comasat) și bvb.ro (separat)."""
    g = {}
    for t in tranz:
        if t.piata == dobanda.PIATA_BURSA and t.ora < pana_la:
            g[(t.ora, t.pret)] = g.get((t.ora, t.pret), 0) + t.volum
    return g


def intrazi_fata_de_seara(zi: date, dosar=DOSAR) -> str:
    """Pentru jurnal, după descărcarea de seară: fiecare descărcare din ședință (dimineața, la cerere), emisiune cu
    emisiune, față de tranzacțiile zilei întregi, tăiate la clipa dinaintea cererii ei (`_taieturi`). Trebuie să fie
    aceleași; o diferență înseamnă date greșite în ședință (5.11.2026: răspunsurile API decalate au scris
    tranzacțiile unei emisiuni la alta, și niciun gardian n-a văzut). Fără descărcări în ședință: nimic."""
    baza = Path(dosar) / "descarcari" / zi.isoformat()
    descarcari = descarcarile_zilei(zi, dosar)
    if not descarcari:
        return ""
    identice, diferite, fara = 0, [], 0
    for _, d in descarcari:
        taieturi = _taieturi(d, zi)
        for c in sorted((d / "tranzactii").glob("*.csv")):
            seara, pana_la = baza / "tranzactii" / c.name, taieturi.get(c.stem)
            if not seara.is_file() or pana_la is None:
                fara += 1
                continue
            rel = c.relative_to(baza).as_posix()
            a = _grupat(citeste_csv(c.read_bytes(), c.stem, zi, rel), pana_la)
            b = _grupat(citeste_csv(seara.read_bytes(), c.stem, zi, seara.name), pana_la)
            if a == b:
                identice += 1
            else:
                diferite.append(c.relative_to(baza).parent.parent.as_posix() + "/" + c.stem)
    return (f"; ședința față de seară: {identice} identice"
            + (f", {len(diferite)} DIFERITE: {', '.join(diferite)}" if diferite else "")
            + (f", {fara} fără seară" if fara else ""))


def la_zi(zi: date, dosar=DOSAR, pana_la: datetime | None = None) -> tuple:
    """(ora celei mai noi descărcări, {simbol: execuțiile pe REGT}, {simbol: ora descărcării lui}): pe fiecare
    emisiune, cea mai nouă descărcare a zilei care o are, de dimineață sau la cerere. Tranzacțiile zilei se adună de
    la deschidere, deci cea mai nouă le cuprinde pe toate de până atunci. Fără nicio descărcare: (None, {}, {}).
    `pana_la`: numai descărcările de până atunci (ce se știa în clipa aceea)."""
    executii, ore = {}, {}
    for cand, d in reversed(descarcarile_zilei(zi, dosar)):
        if pana_la is not None and cand > pana_la:
            continue
        for c in sorted((d / "tranzactii").glob("*.csv")):
            if c.stem not in executii:
                rel = c.relative_to(Path(dosar) / "descarcari").as_posix()
                toate = citeste_csv(c.read_bytes(), c.stem, zi, rel)
                executii[c.stem] = tuple(t for t in toate if t.piata == dobanda.PIATA_BURSA)
                ore[c.stem] = cand
    return (max(ore.values()) if ore else None), executii, ore


def licitatia(simbol: str, zi: date, executii, inchidere=None) -> Licitatie | None:
    """Execuțiile de la 10:00:00, la un singur preț; `inchidere` = (ziua, prețul) precedente, sau None."""
    la_deschidere = [t for t in executii if t.ora == ORA_DESCHIDERII]
    if not la_deschidere:
        return None
    preturi = {t.pret for t in la_deschidere}
    if len(preturi) != 1:
        raise ValueError(f"{simbol}, {zi_ro(zi)}: la 10:00:00, prețuri diferite {sorted(preturi)}: nu e o licitație")
    zi_p, pret_p = inchidere or (None, None)
    return Licitatie(simbol, zi, preturi.pop(), sum(t.volum for t in la_deschidere), len(la_deschidere),
                     zi_p, pret_p)


def inchiderea_precedenta(simbol: str, zi: date, dosar=DOSAR) -> tuple | None:
    """(ziua, prețul de închidere) ale ultimei zile cu tranzacții pe REGT dinaintea zilei."""
    zile = [z for z in istoric_lipit.incarca(simbol, dosar).zile
            if z.piata == dobanda.PIATA_BURSA and z.zi < zi]
    if not zile:
        return None
    z = max(zile, key=lambda z: z.zi)
    return z.zi, z.inchidere


def ordin(simbol: str, zi: date, limita: Decimal, executii) -> Ordin:
    if not executii:
        return Ordin(simbol, zi, limita, None, None, 0)
    minim = min(t.pret for t in executii)
    ora = min(t.ora for t in executii if t.pret == minim)
    return Ordin(simbol, zi, limita, minim, ora, sum(t.volum for t in executii if t.pret <= limita))


def simboluri(zi: date, dosar=DOSAR) -> list:
    tinta = Path(dosar) / "descarcari" / zi.isoformat() / "tranzactii"
    if not tinta.is_dir():
        raise FileNotFoundError(f"{zi_ro(zi)}: tranzacțiile zilei nu sunt descărcate ({tinta})")
    return sorted(c.stem for c in tinta.glob("*.csv"))


def licitatii(zi: date, dosar=DOSAR) -> tuple:
    """(licitațiile zilei, câte emisiuni au avut tranzacții, câte au fost descărcate)."""
    rezultat, cu_tranzactii, toate = [], 0, simboluri(zi, dosar)
    for simbol in toate:
        executii = tranzactii(simbol, zi, dosar)
        cu_tranzactii += bool(executii)
        if any(t.ora == ORA_DESCHIDERII for t in executii):
            rezultat.append(licitatia(simbol, zi, executii, inchiderea_precedenta(simbol, zi, dosar)))
    return rezultat, cu_tranzactii, len(toate)


def ultima_zi(dosar=DOSAR) -> date:
    return date.fromisoformat(max(p.parent.name for p in (Path(dosar) / "descarcari").glob("*/tranzactii")))


def _nr(x: Decimal, zecimale: int = 4) -> str:
    return f"{x:.{zecimale}f}".replace(".", ",")


def _semn(x: Decimal, zecimale: int) -> str:
    return ("+" if x >= 0 else "") + _nr(x, zecimale)


def main(argv) -> int:
    zi = date.fromisoformat(argv.pop(0)) if argv and "=" not in argv[0] else ultima_zi()
    ordine = []
    for a in argv:
        simbol, limita = a.split("=")
        ordine.append((simbol, Decimal(limita.replace(",", "."))))

    rezultat, cu_tranzactii, descarcate = licitatii(zi)
    print(f"Licitația de deschidere, {zi_ro(zi)}: execuțiile de la 10:00:00 din descarcari/{zi}/tranzactii/«simbol».csv.")
    print("Închiderea precedentă: ultima zi cu tranzacții pe REGT, din istoricul lipit."
          " Variația = preț / închidere − 1.")
    print(f"{'simbol':7s} {'titluri':>7s} {'exec.':>5s} {'prețul':>9s} {'închiderea precedentă':>23s} {'variația':>9s}")
    for l in sorted(rezultat, key=lambda l: l.simbol):
        prec = (f"{_nr(l.inchidere_precedenta)} ({zi_ro(l.zi_precedenta)})" if l.inchidere_precedenta is not None
                else "fără zi anterioară")
        var = f"{_semn(l.variatie, 3)}%" if l.variatie is not None else "—"
        print(f"{l.simbol:7s} {l.volum:7d} {l.executii:5d} {_nr(l.pret):>9s} {prec:>23s} {var:>9s}")
    print(f"{len(rezultat)} emisiuni cu licitație, din {cu_tranzactii} cu tranzacții în ziua aceea"
          f" și {descarcate} descărcate.")

    if ordine:
        print()
        print(f"Ordinele de cumpărare, {zi_ro(zi)} (limita de pe linia de comandă): minimul zilei, cu ora primei"
              " execuții la el; distanța = minim − limită, în lei și în % din limită.")
        print(f"{'simbol':7s} {'limita':>9s} {'minimul (ora)':>20s} {'distanța':>18s}  la limită sau sub")
        for simbol, limita in ordine:
            o = ordin(simbol, zi, limita, tranzactii(simbol, zi))
            if o.minim is None:
                print(f"{simbol:7s} {_nr(limita):>9s} {'nicio tranzacție':>20s} {'—':>18s}  neexecutat")
                continue
            dist = f"{_semn(o.distanta, 4)} / {_semn(o.distanta_procent, 3)}%"
            stare = ("0 titluri: neexecutat" if o.neexecutat else
                     f"{o.volum_la_limita} titluri: execuție posibilă, nu sigură (coada, ora punerii);"
                     " confirmarea, în „Activitate”")
            print(f"{simbol:7s} {_nr(limita):>9s} {_nr(o.minim) + ' (' + str(o.ora_minimului) + ')':>20s}"
                  f" {dist:>18s}  {stare}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.exit(main(sys.argv[1:]))
