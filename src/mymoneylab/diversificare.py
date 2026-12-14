"""Diversificarea contului: cât de împărțit e riscul pe titluri și cum îl schimbă o cumpărare.

Propunerea, validată de autor pe 17.11.2026 (un document de lucru privat, cu precizările de
calcul scrise înaintea codului; un document de lucru privat). O însușire a contului, nu a firmei: nu intră în
niciun scor.

Formulele:
  - **valoarea** unei poziții = cantitatea × prețul de piață din platformă (`marketPrice`); banii = cash-ul din API;
  - **partea unui titlu** = (ținut direct + valoarea ETF-ului pe BET × ponderea titlului în BET) / partea de acțiuni
    (privirea prin fond, numai pentru `ETF_BET`, cu ponderile din `BET`);
  - **numărul efectiv de titluri** = 1 / Σ (partea titlului)²;
  - **grupurile** care se mișcă împreună: `corelatie_actiuni.calculeaza(2)` și `grupuri` la 0,50, numai acțiunile,
    numai grupurile cu cel puțin două; partea grupului = Σ părțile membrilor;
  - **săptămâna**: ISO; prețul ei = închiderea ajustată din ultima zi cu tranzacții de până vineri, inclusiv
    (fără tranzacții în săptămână, prețul de dinainte); numai săptămânile încheiate (vinerea ≤ ziua calculului);
  - **săptămâna proastă** S = a `A_CATEA`-a cea mai mare pierdere din ultimele `SAPTAMANI`, pierderea săptămânii k =
    −Σ v_i × r_i,k cu sumele de azi v_i (simulare istorică); banii și Fidelis, pierdere 0;
  - **cât scade riscul din împărțire** = 1 − S(cont) / Σ S(fiecare titlu singur, cu suma lui);
  - **standardul** (propunerea validată de autor pe 17.11.2026: un document de lucru privat)
    = aceeași sumă de acțiuni, toată în `ETF_BET`; **cât din standard atingi** = S(standard) / S(acțiunile tale);
    propoziția: peste 1 + `MARJA` „pierzi mai puțin decât piața”, sub 1 − `MARJA` „pierzi mai mult”, altfel „ca
    piața” (`STANDARD`); descrie ultimii doi ani, nu prezice: nu e probată ca prezicere și nu se probează pe același
    istoric (nota cumpărării, care compară tot cu ETF-ul, n-a trecut);
  - **nota** unei cumpărări de suma x: Δ_A = S(cu x în titlu) − S(acum), Δ_B = S(cu x în `ETF_BET`) − S(acum);
    „adaugă varietate” dacă Δ_A ≤ Δ_B − `MARJA` × |Δ_B| și nicio limită depășită după A; „concentrează” dacă
    Δ_A ≥ Δ_B + `MARJA` × |Δ_B| sau o limită depășită; altfel „ca piața”. Limitele: `LIMITA_TITLU` pe titlu,
    `LIMITA_GRUP` pe grup, din partea de acțiuni; la notă contează numai titlul cumpărat și grupul lui (o limită
    depășită de alt titlu nu e a cumpărării; precizarea 5 a planului, citită la cod).

Ce nu acoperă: crizele de dinainte de ultimii doi ani; ajustarea fără dividende (săptămâna ex-dividend apare ca
pierdere); Fidelis vândute înainte de scadență; ponderile BET, cele citite ultima dată. Săptămâna proastă și nota:
exercițiu, netestat până la proba din plan (`diversificare_proba.py` (scos, eticheta git `inainte-de-curatenie`)).

`py -m mymoneylab.diversificare --cont`: cifrele pe contul de azi, fără identificatori.
"""
import json
import sys
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from mymoneylab import corelatie_actiuni, istoric_actiuni, univers

ETF_BET = "TVBETETF"
BET = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "bet.json"
SAPTAMANI = 104
A_CATEA = 6
LIMITA_TITLU = 0.20
LIMITA_GRUP = 0.40
MARJA = 0.10
VARIETATE, PIATA, CONCENTREAZA = "adaugă varietate", "ca piața", "concentrează"


def ponderi_bet(cale=BET) -> dict:
    """Simbolul → ponderea în BET, ca fracție (bvb.ro, profilul BET)."""
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    return {s: float(p) / 100 for s, p in d["ponderi"].items()}


def prin_fond(actiuni: dict, ponderi: dict) -> dict:
    """Sumele pe titlu, cu `ETF_BET` despărțit pe titlurile BET după `ponderi`."""
    rez = {s: float(v) for s, v in actiuni.items() if s != ETF_BET}
    etf = float(actiuni.get(ETF_BET, 0))
    if etf:
        for s, p in ponderi.items():
            rez[s] = rez.get(s, 0.0) + etf * p
    return rez


def parti(sume: dict) -> dict:
    tot = sum(sume.values())
    return {s: v / tot for s, v in sume.items()} if tot else {}


def numar_efectiv(p: dict) -> float | None:
    s = sum(x * x for x in p.values())
    return 1 / s if s else None


def vinerea(sapt: tuple) -> date:
    return date.fromisocalendar(sapt[0], sapt[1], 5)


def saptamani(pana: date, n: int = SAPTAMANI) -> list:
    """Ultimele n + 1 săptămâni ISO încheiate până la `pana` (vinerea ≤ pana), crescător: n randamente."""
    v = pana - timedelta(days=(pana.weekday() - 4) % 7)
    return [corelatie_actiuni.saptamana(v - timedelta(weeks=k)) for k in range(n, -1, -1)]


def preturi(zile: list, sapt: list) -> list | None:
    """Prețul fiecărei săptămâni din `sapt`: ultima închidere ajustată până vineri, inclusiv; None dacă titlul n-are
    preț înainte de prima vineri (istoric prea scurt)."""
    rez, i, ultim = [], 0, None
    for s in sapt:
        v = vinerea(s)
        while i < len(zile) and zile[i].data <= v:
            ultim = float(zile[i].inchidere_ajustata)
            i += 1
        if ultim is None:
            return None
        rez.append(ultim)
    return rez


def randamente(pp: list) -> list:
    return [b / a - 1 for a, b in zip(pp, pp[1:])]


def pierderi(sume: dict, r: dict) -> list:
    """Pierderea în lei pe fiecare săptămână, cu sumele de azi (pozitivă = pierdere)."""
    n = len(next(iter(r.values()))) if r else 0
    return [-sum(float(v) * r[s][k] for s, v in sume.items() if v) for k in range(n)]


def proasta(pp: list, a_catea: int = A_CATEA) -> float:
    return sorted(pp, reverse=True)[a_catea - 1]


@dataclass(frozen=True)
class Imagine:
    bani: float
    fidelis: float
    actiuni: dict                     # simbolul → lei, cum sunt ținute (ETF-ul întreg)
    parti: dict                       # simbolul → partea din acțiuni, cu ETF-ul despărțit
    n_efectiv: float | None
    n_efectiv_etf: float | None       # cu ETF-ul socotit ca un titlu
    grupuri: list                     # (membrii ținuți, toți membrii, partea grupului), descrescător
    s: float | None = None            # săptămâna proastă, lei
    cea_mai: float | None = None      # cea mai proastă, lei
    scade: float | None = None        # cât scade riscul din împărțire
    lipsa: str = ""                   # de ce lipsește S
    zi: date | None = None            # ultima vineri din fereastră
    depasiri: tuple = field(default_factory=tuple)
    s_standard: float | None = None   # săptămâna proastă a aceleiași sume de acțiuni în `ETF_BET`, lei

    @property
    def atinge(self) -> float | None:
        """Cât din standard atingi: S(standard) / S(acțiunile tale); None fără una din ele sau cu S = 0."""
        return self.s_standard / self.s if self.s and self.s_standard is not None else None

    @property
    def total(self) -> float:
        return self.bani + self.fidelis + sum(self.actiuni.values())

    @property
    def total_actiuni(self) -> float:
        return sum(self.actiuni.values())


def grupuri_actiuni(fel: dict, ani: int = 2, dosar=istoric_actiuni.DOSAR) -> list:
    """Grupurile de acțiuni care se mișcă împreună (fără ETF-uri), cu cel puțin două acțiuni."""
    alese, c, _ = corelatie_actiuni.calculeaza(ani, dosar=dosar)
    rez = []
    for g in corelatie_actiuni.grupuri(alese, c):
        a = sorted(s for s in g if fel.get(s) == univers.ACTIUNE)
        if len(a) >= 2:
            rez.append(a)
    return rez


_CACHE: dict = {}


def grupuri_la_zi(dosar=istoric_actiuni.DOSAR) -> list:
    """`grupuri_actiuni`, ținute minte până se schimbă fișierele de istoric (1,7 s pe 99 de titluri)."""
    d = Path(dosar)
    cheie = (str(d), max((p.stat().st_mtime for p in d.glob("*.csv")), default=0))
    if cheie not in _CACHE:
        fel = {t.simbol: t.fel for t in univers.incarca()}
        _CACHE.clear()
        _CACHE[cheie] = grupuri_actiuni(fel, dosar=dosar)
    return _CACHE[cheie]


def depasiri(p: dict, grupuri: list) -> tuple:
    """Limitele depășite: („titlu”, simbol, parte) și („grup”, membrii, parte)."""
    rez = [("titlu", s, x) for s, x in sorted(p.items(), key=lambda t: -t[1]) if x > LIMITA_TITLU]
    for g in grupuri:
        x = sum(p.get(s, 0.0) for s in g)
        if x > LIMITA_GRUP:
            rez.append(("grup", tuple(g), x))
    return tuple(rez)


def serii(simboluri, dosar=istoric_actiuni.DOSAR) -> dict:
    return {s: istoric_actiuni.citeste(s, dosar) for s in simboluri}


def risc(sume: dict, zile: dict, pana: date) -> tuple:
    """(S, cea mai proastă, cât scade riscul, ultima vineri, motivul lipsei) pentru sumele `sume` pe titlu."""
    sapt = saptamani(pana)
    r = {}
    for s, v in sume.items():
        if not v:
            continue
        pp = preturi(zile.get(s, []), sapt)
        if pp is None:
            return None, None, None, vinerea(sapt[-1]), f"{s} n-are prețuri pe {SAPTAMANI} săptămâni"
        r[s] = randamente(pp)
    if not r:
        return 0.0, 0.0, None, vinerea(sapt[-1]), ""
    pc = pierderi(sume, r)
    singure = sum(proasta(pierderi({s: sume[s]}, {s: r[s]})) for s in r)
    s_ = proasta(pc)
    return s_, max(pc), (1 - s_ / singure if singure > 0 else None), vinerea(sapt[-1]), ""


def imagine(actiuni: dict, fidelis: float, bani: float, pana: date, ponderi: dict | None = None,
            grupuri: list | None = None, zile: dict | None = None) -> Imagine:
    actiuni = {s: float(v) for s, v in actiuni.items() if v}
    ponderi = ponderi_bet() if ponderi is None else ponderi
    grupuri = grupuri_la_zi() if grupuri is None else grupuri
    p = parti(prin_fond(actiuni, ponderi))
    pg = []
    for g in grupuri:
        x = sum(p.get(s, 0.0) for s in g)
        if x:
            pg.append((tuple(s for s in g if p.get(s)), tuple(g), x))
    pg.sort(key=lambda t: -t[2])
    zile = serii(set(actiuni) | {ETF_BET}) if zile is None else zile
    s_, cea, scade, zi, lipsa = risc(actiuni, zile, pana)
    std = risc({ETF_BET: sum(actiuni.values())}, zile, pana)[0] if actiuni else None
    return Imagine(bani=float(bani), fidelis=float(fidelis), actiuni=actiuni, parti=p, n_efectiv=numar_efectiv(p),
                   n_efectiv_etf=numar_efectiv(parti(actiuni)), grupuri=pg, s=s_, cea_mai=cea, scade=scade,
                   lipsa=lipsa, zi=zi, depasiri=depasiri(p, grupuri), s_standard=std)


STANDARD = ("pierzi mai puțin decât piața într-o săptămână rea", "ca piața",
            "pierzi mai mult decât piața într-o săptămână rea")


def propozitia(atinge: float | None) -> str:
    """Propoziția de lângă „cât din standard atingi” (`STANDARD`, banda `MARJA`); șir gol fără cifră."""
    if atinge is None:
        return ""
    return STANDARD[0] if atinge > 1 + MARJA else STANDARD[2] if atinge < 1 - MARJA else STANDARD[1]


@dataclass(frozen=True)
class Nota:
    simbol: str
    suma: float
    nota: str | None                  # None: nu se poate da (motivul, în `lipsa`)
    s_acum: float | None
    s_a: float | None
    s_b: float | None
    parte_titlu: float | None         # după A
    grup: tuple | None                # (membrii, partea după A), grupul titlului
    depasiri: tuple = ()
    lipsa: str = ""


def adauga(actiuni: dict, simbol: str, suma: float) -> dict:
    r = dict(actiuni)
    r[simbol] = r.get(simbol, 0.0) + suma
    return r


def noteaza(dA: float, dB: float, depasit: bool) -> str:
    if not depasit and dA == dB:
        return PIATA                  # Δ_B = 0 și Δ_A = Δ_B: ambele inegalități țin; precizarea 5, la cod
    if depasit or dA >= dB + MARJA * abs(dB):
        return CONCENTREAZA
    if dA <= dB - MARJA * abs(dB):
        return VARIETATE
    return PIATA


def nota(actiuni: dict, simbol: str, suma: float, pana: date, ponderi: dict | None = None,
         grupuri: list | None = None, zile: dict | None = None) -> Nota:
    """Nota cumpărării de `suma` lei în `simbol`, față de aceeași sumă în `ETF_BET` (formula, în capul modulului)."""
    actiuni = {s: float(v) for s, v in actiuni.items() if v}
    ponderi = ponderi_bet() if ponderi is None else ponderi
    grupuri = grupuri_la_zi() if grupuri is None else grupuri
    zile = serii(set(actiuni) | {simbol, ETF_BET}) if zile is None else zile
    a, b = adauga(actiuni, simbol, suma), adauga(actiuni, ETF_BET, suma)
    p = parti(prin_fond(a, ponderi))
    g = next(((tuple(x), sum(p.get(s, 0.0) for s in x)) for x in grupuri if simbol in x), None)
    dep = tuple(x for x in depasiri(p, grupuri) if x[1] == simbol or (x[0] == "grup" and simbol in x[1]))
    sa, sb, s0 = risc(a, zile, pana), risc(b, zile, pana), risc(actiuni, zile, pana)
    comun = dict(simbol=simbol, suma=suma, s_acum=s0[0], s_a=sa[0], s_b=sb[0], parte_titlu=p.get(simbol), grup=g,
                 depasiri=dep)
    if simbol == ETF_BET:
        return Nota(nota=None, lipsa="cumpărarea e chiar ETF-ul de comparație", **comun)
    lipsa = sa[4] or sb[4] or s0[4]
    if lipsa:
        return Nota(nota=None, lipsa=lipsa, **comun)
    return Nota(nota=noteaza(sa[0] - s0[0], sb[0] - s0[0], bool(dep)), **comun)


# „Ce poți face” pe pagina „Ponderi” (autorul, 18.11.2026: „ce învăț din ea? cum ar trebui să redistribui ca să am
# risc mai mic?”): numai socoteală pe cifrele și limitele de mai sus, fără nicio regulă nouă.
def loc_pana_la(limita: float, suma: float, total: float) -> float:
    """Câți lei mai intră într-un titlu sau grup care are `suma` lei din `total` lei de acțiuni, cu bani din afara
    acțiunilor (cash, Fidelis), până la `limita`: (suma + x) / (total + x) = limita, deci
    x = (limita × total − suma) / (1 − limita). Negativ: cât trebuie vândut (banii ies din acțiuni) ca să coboare la ea."""
    return (limita * total - suma) / (1 - limita)


def actiuni_pentru(pierdere: float, s: float, total: float) -> float:
    """Suma cea mai mare în acțiuni la care pierderea într-o săptămână rea e `pierdere`, dacă toate pozițiile se
    micșorează în aceeași proporție k: pierderea fiecărei săptămâni, Σ v_i × r_i, se înmulțește cu k, deci și a șasea
    cea mai mare: S(k × v) = k × S(v), iar k = pierdere / S."""
    return total * pierdere / s


def _pc(x) -> str:
    return "—" if x is None else f"{x * 100:.1f}%".replace(".", ",")


def _lei(x) -> str:
    return "—" if x is None else f"{x:,.0f}".replace(",", ".") + " lei"


def text(im: Imagine) -> list:
    t = im.total
    rr = [f"contul: {_lei(t)}; bani {_pc(im.bani / t)}, Fidelis {_pc(im.fidelis / t)}, acțiuni și ETF "
          f"{_pc(im.total_actiuni / t)}",
          f"numărul efectiv de titluri: {im.n_efectiv:.2f} (cu ETF-ul ca titlu: {im.n_efectiv_etf:.2f})"
          if im.n_efectiv else "fără acțiuni",
          "cele mai mari părți: " + ", ".join(f"{s} {_pc(x)}" for s, x in
                                              sorted(im.parti.items(), key=lambda q: -q[1])[:8])]
    rr += [f"grup {'/'.join(g)}: {_pc(x)} (ținute: {', '.join(h)})" for h, g, x in im.grupuri]
    if im.lipsa:
        rr.append(f"pierderea într-o săptămână rea: lipsește ({im.lipsa})")
    else:
        rr.append(f"pierderea într-o săptămână rea (a {A_CATEA}-a din {SAPTAMANI}, până pe {im.zi:%d.%m.%Y}): {_lei(im.s)} "
                  f"({_pc(im.s / t)} din cont); cea mai proastă {_lei(im.cea_mai)}; riscul scade din împărțire cu "
                  f"{_pc(im.scade)}")
    if im.atinge is not None:
        rr.append(f"cât din standard atingi: {_pc(im.atinge)} ({_lei(im.s_standard)} cu aceeași sumă în {ETF_BET} / "
                  f"{_lei(im.s)}): {propozitia(im.atinge)}")
    rr += [f"limită depășită: {k} {s if k == 'titlu' else '/'.join(s)} {_pc(x)}" for k, s, x in im.depasiri]
    return rr


def din_cont(azi: date | None = None):
    """Imaginea pe contul de azi, din instantaneul API (`portofoliu`); pentru linia de comandă."""
    from mymoneylab import emisiuni, portofoliu, prima_pagina
    p = portofoliu.calculeaza(portofoliu.incarca_complet())
    lista = emisiuni.incarca()
    act, fid = {}, 0.0
    for x in p.pozitii:
        v = float(x.cantitate * (x.pret_piata if x.pret_piata is not None else x.cost_mediu))
        if prima_pagina.fel(x.simbol, lista) == prima_pagina.FIDELIS:
            fid += v
        else:
            act[x.simbol] = v
    return imagine(act, fid, float(p.cash), azi or date.today())


def main(argv) -> int:
    if argv[:1] != ["--cont"]:
        print(__doc__.strip().splitlines()[-1])
        return 2
    for r in text(din_cont()):
        print(r)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
