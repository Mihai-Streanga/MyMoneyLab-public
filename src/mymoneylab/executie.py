"""Datoria 17: cât de des și în cât timp se execută un ordin cu limită, pe execuțiile reale (`Trades` din API).

Studiu, nu exercițiu (decizia B7): toate variantele, pe tot istoricul, fără alegere și fără verificare.
Alegerea reducerii rămâne a autorului (datoria 11).

Datele: `Trades` pe fiecare emisiune Fidelis din 2025, de la listare (datoria 6: API-ul dă tot istoricul),
într-un singur instantaneu, `date/piata/broker/trades-«zi».json.gz` (date publice de piață, nimic din cont).
Câmpurile, măsurate pe 11.11.2026: `Agres` 1 = a inițiat cumpărătorul (a luat ask-ul), 2 = vânzătorul (a lovit
bid-ul), 4 = licitația (deschiderea, 10:00:00, și închiderea, după 17:45), 9 și gol, rare, necunoscute; `Bid`
și `Ask` sunt registrul **după** tranzacție (R3002A, 20.02.2025: o vânzare de 100 la 100,139, iar după ea ask
100,139 × 50 — restul ordinului vânzătorului).

Ordinul: pus seara, după ziua d, pentru ședințele următoare; valabil 1, 5 sau 20 de ședințe. Referința =
închiderea zilei d (ultima execuție a zilei, ca „Pret referinta”). Limitele, la cumpărare: referința × (1 − r),
r din `REDUCERI` (ca analiza de seară), tăiată în jos la 4 zecimale, și „la bid” = bid-ul rămas după ultima
execuție a zilei d; la vânzare, simetric: × (1 + r), tăiată în sus, și „la ask”.

Execuția, pe fiecare ordin, la cumpărare (vânzarea, în oglindă):
  - **sigur**: o execuție la un preț sub limită. Registrul execută întâi bid-urile cele mai mari, deci un preț
    sub limită înseamnă că tot ce stătea la limită, ordinul inclus, s-a executat întâi. Nu depinde de cantitate
    și nici de locul la coadă; licitația, la fel (prețul unic sub limită execută toate bid-urile peste el);
  - **posibil**: la exact limita s-au vândut (`Agres` 2 sau licitație) cel puțin `cantitate` titluri; numai
    dacă ordinul era primul la coadă. Margine de sus;
  - **atins**: o execuție la limită sau sub ea, oricât de mică: măsura analizei de seară („în zi”), fără volum.
Ședințele = zilele cu cel puțin o execuție pe oricare emisiune; o ședință fără execuții pe emisiune e una
fără execuție a ordinului.

Ce nu acoperă: ordinele puse și retrase în zi (registrul complet nu e în `Trades`), bid-ul de seara ca bid
al dimineții (ordinele de o zi expiră), comisionul, randamentul la limită (analiza de seară îl dă), zilele
edițiilor despărțite de restul.

`py -m mymoneylab.executie --descarca`: aduce instantaneul (o cerere pe emisiune).
`py -m mymoneylab.executie [CALE]`: tabelele, din cel mai nou instantaneu.
"""
import gzip
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_CEILING, ROUND_DOWN, Decimal
from pathlib import Path
from statistics import median

from mymoneylab import emisiuni
from mymoneylab.forma import cu_de, zi_ro

DOSAR = Path(__file__).resolve().parents[2] / "date" / "piata" / "broker"
REDUCERI = (Decimal(0), Decimal("0.001"), Decimal("0.0025"), Decimal("0.005"), Decimal("0.01"))
LA_REGISTRU = "registru"           # varianta „la bid” / „la ask”
ORIZONTURI = (1, 5, 20)            # ședințe
CANTITATI = (48, 96)               # ~5.000 și ~10.000 de lei
CUMPARARE, VANZARE = "cumpărare", "vânzare"
AGRES_CUMPARATOR, AGRES_VANZATOR, AGRES_LICITATIE = 1, 2, 4
ZECIMALE = Decimal("0.0001")
GRUPE = (("sub 2,5 ani", Decimal(0), Decimal("2.5")), ("2,5–6 ani", Decimal("2.5"), Decimal(6)),
         ("peste 6 ani", Decimal(6), Decimal(100)))


@dataclass(frozen=True)
class Tranz:
    moment: datetime
    pret: Decimal
    volum: int
    agres: int | None
    bid: Decimal | None
    ask: Decimal | None

    @property
    def licitatie(self) -> bool:
        return self.agres == AGRES_LICITATIE


def _dec(x) -> Decimal | None:
    return None if x is None else Decimal(str(x))


def din_api(r: dict) -> Tranz:
    # `Date` are „Z”, dar e ora locală (docs/API-broker.md)
    return Tranz(datetime.fromisoformat(r["Date"].rstrip("Z")), _dec(r["Price"]), int(r["Volume"]), r["Agres"],
                 _dec(r["Bid"]), _dec(r["Ask"]))


def pe_zile(tranzactii) -> dict[date, list[Tranz]]:
    zile = defaultdict(list)
    for t in sorted(tranzactii, key=lambda t: t.moment):
        zile[t.moment.date()].append(t)
    return dict(zile)


@dataclass(frozen=True)
class Executie:
    sigur: tuple | None     # (ședința, 0 = prima; momentul; din licitație)
    posibil: tuple | None   # la fel; cel mai devreme dintre „sigur” și volumul la limită
    atins: tuple | None


def executa(sens: str, limita: Decimal, sedinte: list[list[Tranz]], cantitate: int) -> Executie:
    """Prima clipă în care ordinul e executat sigur, posibil și atins, pe ședințele date, în ordine."""
    sigur = posibil = atins = None
    la_limita = 0
    for k, tranz in enumerate(sedinte):
        for t in tranz:
            # execuțiile cu `Agres` necunoscut (9, gol: 4 din 8.190 la R3002A) nu se socotesc: pot fi în afara registrului
            if t.agres not in (AGRES_CUMPARATOR, AGRES_VANZATOR, AGRES_LICITATIE):
                continue
            mai_bun = t.pret < limita if sens == CUMPARARE else t.pret > limita
            if t.pret == limita or mai_bun:
                atins = atins or (k, t.moment, t.licitatie)
            if t.pret == limita and (t.licitatie or t.agres == (AGRES_VANZATOR if sens == CUMPARARE
                                                                   else AGRES_CUMPARATOR)):
                la_limita += t.volum
                if la_limita >= cantitate:
                    posibil = posibil or (k, t.moment, t.licitatie)
            if mai_bun:
                sigur = (k, t.moment, t.licitatie)
                return Executie(sigur, posibil or sigur, atins)
    return Executie(None, posibil, atins)


def limita(sens: str, referinta: Decimal, reducere: Decimal) -> Decimal:
    if sens == CUMPARARE:
        return (referinta * (1 - reducere)).quantize(ZECIMALE, ROUND_DOWN)
    return (referinta * (1 + reducere)).quantize(ZECIMALE, ROUND_CEILING)


@dataclass(frozen=True)
class Ordin:
    simbol: str
    zi: date                # seara în care se pune
    ani: Decimal            # anii rămași până la scadență
    sens: str
    varianta: object        # reducerea sau LA_REGISTRU
    limita: Decimal
    executie: Executie      # pe cel mai lung orizont
    cantitate: int


def ordine(simbol: str, scadenta: date, zile: dict[date, list[Tranz]], sedinte: list[date],
           orizont: int = max(ORIZONTURI)) -> list[Ordin]:
    """Toate ordinele, pe fiecare zi cu execuții a emisiunii care are cel puțin o ședință după ea."""
    rez = []
    for zi in sorted(zile):
        dupa = [s for s in sedinte if s > zi][:orizont]
        if not dupa:
            continue
        urm = [zile.get(s, []) for s in dupa]
        ultima = zile[zi][-1]
        ani = Decimal((scadenta - zi).days) / 365
        for sens, din_registru in ((CUMPARARE, ultima.bid), (VANZARE, ultima.ask)):
            variante = [(r, limita(sens, ultima.pret, r)) for r in REDUCERI]
            if din_registru is not None:
                variante.append((LA_REGISTRU, din_registru))
            for v, lim in variante:
                for q in CANTITATI:
                    rez.append(Ordin(simbol, zi, ani, sens, v, lim, executa(sens, lim, urm, q), q))
    return rez


def in_orizont(x: tuple | None, h: int) -> bool:
    return x is not None and x[0] < h


@dataclass(frozen=True)
class Rand:
    n: int
    sigur: dict          # orizont → procent
    posibil: dict
    atins: dict
    sedinte_mediana: float | None   # ședințe până la execuția sigură, între cele sigure în orizontul cel mai lung
    din_licitatie: float | None     # % din cele sigure în prima ședință venite din licitația de deschidere


def rand(oo: list[Ordin]) -> Rand:
    n = len(oo)
    pc = lambda k: round(100 * k / n, 1) if n else None
    sig = {h: pc(sum(in_orizont(o.executie.sigur, h) for o in oo)) for h in ORIZONTURI}
    pos = {h: pc(sum(in_orizont(o.executie.posibil, h) for o in oo)) for h in ORIZONTURI}
    ati = {h: pc(sum(in_orizont(o.executie.atins, h) for o in oo)) for h in ORIZONTURI}
    sigure = [o.executie.sigur for o in oo if o.executie.sigur]
    prima = [s for s in sigure if s[0] == 0]
    lic = round(100 * sum(1 for s in prima if s[2] and s[1].hour == 10) / len(prima), 1) if prima else None
    return Rand(n, sig, pos, ati, median([s[0] + 1 for s in sigure]) if sigure else None, lic)


def grupa(ani: Decimal) -> str:
    return next(nume for nume, a, b in GRUPE if a <= ani < b)


def tabel(oo: list[Ordin], cantitate: int) -> dict:
    """(sens, varianta, grupa sau „toate”) → Rand, la o cantitate."""
    bucati = defaultdict(list)
    for o in oo:
        if o.cantitate != cantitate:
            continue
        bucati[(o.sens, o.varianta, "toate")].append(o)
        bucati[(o.sens, o.varianta, grupa(o.ani))].append(o)
    return {k: rand(v) for k, v in bucati.items()}


def licitatii(zile_pe_simbol: dict[str, dict[date, list[Tranz]]]) -> tuple:
    """(zile cu execuții, cu licitație de deschidere, cu licitație de închidere), pe toate emisiunile."""
    n = desch = inch = 0
    for zile in zile_pe_simbol.values():
        for tranz in zile.values():
            n += 1
            desch += any(t.licitatie and t.moment.hour == 10 and t.moment.minute == 0 for t in tranz)
            inch += any(t.licitatie and (t.moment.hour, t.moment.minute) >= (17, 45) for t in tranz)
    return n, desch, inch


# --- instantaneul ---

def descarca(client, lista: dict, pana_la: date, dosar: Path = DOSAR) -> Path:
    simboluri = {}
    for s, l in sorted(lista.items()):
        if l.listare <= pana_la:
            simboluri[s] = client.trades(s, l.listare, pana_la)
    cale = dosar / f"trades-{pana_la.isoformat()}.json.gz"
    continut = {"zi": pana_la.isoformat(), "sursa": "API brokerului, Trades, de la listare", "simboluri": simboluri}
    cale.write_bytes(gzip.compress(json.dumps(continut, separators=(",", ":")).encode("utf-8"), mtime=0))
    return cale


def cel_mai_nou(dosar: Path = DOSAR) -> Path:
    toate = sorted(dosar.glob("trades-*.json.gz"))
    if not toate:
        raise FileNotFoundError(f"niciun instantaneu `trades-*.json.gz` în {dosar}: `--descarca`")
    return toate[-1]


def incarca(cale: Path) -> tuple:
    continut = json.loads(gzip.decompress(Path(cale).read_bytes()).decode("utf-8"))
    return date.fromisoformat(continut["zi"]), {s: pe_zile(din_api(r) for r in rr)
                                                 for s, rr in continut["simboluri"].items()}


def masoara(cale: Path, lista: dict | None = None) -> tuple:
    zi, zile = incarca(cale)
    lista = emisiuni.din_2025(emisiuni.incarca()) if lista is None else lista
    zile = {s: z for s, z in zile.items() if s in lista and z}
    sedinte = sorted({d for z in zile.values() for d in z})
    oo = [o for s, z in zile.items() for o in ordine(s, lista[s].emisiune.scadenta, z, sedinte)]
    return zi, zile, sedinte, oo


# --- textul ---

def _v(v) -> str:
    return "la registru" if v == LA_REGISTRU else f"{float(v) * 100:.2f}%".replace(".", ",")


def _p(x) -> str:
    return "—" if x is None else f"{x:.1f}".replace(".", ",")


def text(zi, zile, sedinte, oo) -> list[str]:
    n, desch, inch = licitatii(zile)
    rez = [f"Instantaneul din {zi_ro(zi)}: {cu_de(len(zile), 'emisiuni')}, {cu_de(len(sedinte), 'ședințe')} "
           f"({zi_ro(sedinte[0])} – {zi_ro(sedinte[-1])}), {sum(len(t) for z in zile.values() for t in z.values())} "
           f"de execuții; {len(oo) // len(CANTITATI)} de ordine pe fiecare cantitate.",
           f"Licitațiile: din {n} de zile-emisiune cu execuții, {desch} au licitația de deschidere "
           f"({_p(100 * desch / n)}%), {inch} pe cea de închidere ({_p(100 * inch / n)}%)."]
    for q in CANTITATI:
        t = tabel(oo, q)
        for sens in (CUMPARARE, VANZARE):
            rez += ["", f"{sens.capitalize()}, {q} de titluri; procente din ordine, la 1 / 5 / 20 de ședințe:",
                    f"{'limita':>12s} {'grupa':>12s} {'ordine':>7s} {'sigur':>17s} {'posibil':>17s} "
                    f"{'atins':>17s} {'ședințe':>8s} {'licit.':>6s}"]
            for v in (*REDUCERI, LA_REGISTRU):
                for g in ("toate", *(nume for nume, _, _ in GRUPE)):
                    r = t.get((sens, v, g))
                    if not r:
                        continue
                    trei = lambda d: " / ".join(_p(d[h]) for h in ORIZONTURI)
                    rez.append(f"{_v(v):>12s} {g:>12s} {r.n:>7d} {trei(r.sigur):>17s} {trei(r.posibil):>17s} "
                               f"{trei(r.atins):>17s} {_p(r.sedinte_mediana):>8s} {_p(r.din_licitatie):>6s}")
    rez += ["", "sigur = o execuție la un preț mai bun decât limita (ordinul s-a executat întreg, oricare era locul la "
            "coadă); posibil = și volumul la exact limita, dacă ordinul era primul la coadă; atins = o execuție la "
            "limită sau mai bună, oricât de mică (măsura analizei de seară). ședințe = mediana ședințelor până la "
            "execuția sigură, în 20; licit. = % din execuțiile sigure în prima ședință venite din licitația de "
            "deschidere. Studiu, descriptiv: nicio variantă aleasă (datoria 11)."]
    return rez


def main(argv) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if argv[:1] == ["--descarca"]:
        from mymoneylab import broker
        pana_la = date.fromisoformat(argv[1]) if len(argv) > 1 else date.today()
        coduser, parola = broker.citeste_parola()
        with broker.Client() as c:
            c.login(coduser, parola)
            cale = descarca(c, emisiuni.din_2025(emisiuni.incarca()), pana_la)
        print(f"scris: {cale} ({cale.stat().st_size // 1024} KB)")
        return 0
    cale = Path(argv[0]) if argv else cel_mai_nou()
    print("\n".join(text(*masoara(cale))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
