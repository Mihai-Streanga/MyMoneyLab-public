"""Numărul de acțiuni al fiecărei companii la sfârșitul fiecărei luni, din buletinul lunar al BVB (pentru v2: strategia
valorii, `docs/Strategii-actiuni.md`, „Valoarea”: capitalizarea = prețul × numărul de acțiuni).

**Sursa.** Buletinul lunar BVB (`ADRESA`, de forma `…/info/Rapoarte/Lunare/DECEMBRIE2023.pdf`; 119 luni, 11.2016–9.2026,
găsite pe 8.11.2026; 10.2026 nu era încă publicat). Tabelul companiilor listate dă, pe fiecare simbol, numele, prețul de
la sfârșitul lunii (cu 4 zecimale), capitalizarea (lei), apoi rulajul, EPS, P/E, randamentul dividendului, P/BV.
**Numărul de acțiuni = capitalizarea / prețul**, rotunjit; capitalizarea BVB numără toate acțiunile (la DIGI, și clasa
A, netranzacționată).

**Ce se citește** (`din_jetoane`): textul paginilor, rând cu rând; un rând numai din cifre despărțite de spațiu se
desparte (două coloane lipite), iar o cifră ruptă după o zecimală („10.573.538.596,8” + „0”) se lipește la loc. Pe
fiecare simbol din `simboluri_citite()` (`SIMBOLURI` și fișele adăugate) (și simbolurile vechi ale fondurilor, `VECHI`, cu un simbol rupt pe două rânduri,
„INFINIT” + „Y”): după el, cel mult 7 rânduri de nume (fără cifre), apoi prețul (4 zecimale) și capitalizarea (2
zecimale, cu puncte la mii). Altă ordine (clasamentele, prețurile de început și de sfârșit) nu se potrivește și se sare.
Un preț „-” (fără tranzacții, la „Categoria International”: EBS, WINE în 12.2021–1.2022) nu dă număr.

**Gardianul:**
  0. numărul × prețul = capitalizarea, la cel mult 1 ban; altfel luna aceea nu se ia pentru simbol (arătat);
  1. același simbol de două ori în aceeași lună, cu alte cifre, oprește;
  2. de la o lună la alta, numărul se schimbă numai cât arată factorul de ajustare din seria de prețuri (split,
     acțiuni gratuite: `inchidere_ajustata / inchidere`); altă schimbare (majorare de capital cu bani, răscumpărare
     anulată, o eroare) se arată, cu mărimea ei, nu oprește.
**Corecția** (`corecteaza`, în `FISIER` la „corectii”): buletinul trece acțiunile gratuite și split-urile cu întârziere
(M: prețul împărțit la 6 în 12.2020, numărul schimbat abia în 2.2021; SNP 7–10.2022; ONE 8–10.2024; OIL 4.2022–3.2023),
deci capitalizarea lui e greșită în lunile acelea. Cât timp numărul din buletin rămâne cel de dinainte unui salt al
factorului (peste 1%), numărul se înmulțește cu saltul.
Luni fără număr: 8 și 9.2023 (tabelul e desenat, fără text) și lunile de dinainte de intrarea pe piața principală.
`la(…)` dă numărul la o zi: luna cu buletin cea mai recentă de la sau dinainte de zi, corectat cu factorul dintre
sfârșitul lunii aceleia și zi (un split de după buletin).

`py -m mymoneylab.numar_actiuni`: descarcă buletinele (~180 MB), le citește, verifică și scrie `FISIER`.
"""
import re
from datetime import date
from decimal import Decimal

from mymoneylab.fundamentale_mf import AGENT, VECHI, _cu_reincercari, simboluri_citite

LUNI = ("IANUARIE", "FEBRUARIE", "MARTIE", "APRILIE", "MAI", "IUNIE", "IULIE", "AUGUST", "SEPTEMBRIE", "OCTOMBRIE",
        "NOIEMBRIE", "DECEMBRIE")
ADRESA = "https://bvb.ro/info/Rapoarte/Lunare/{luna}{an}.pdf"
PRIMA, ULTIMA = (2016, 11), (2026, 9)
SALT = Decimal("0.01")      # un salt al factorului peste 1%: split sau acțiuni gratuite
FISIER = __import__("pathlib").Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "numar-actiuni.json"

_PRET = re.compile(r"\d{1,3}(?:\.\d{3})*,\d{4}")
_CAP = re.compile(r"\d{1,3}(?:\.\d{3})*,\d{2}")
_CAP_RUPT = re.compile(r"\d{1,3}(?:\.\d{3})+,\d")
_CIFRE = re.compile(r"[\d.,%\- ]+")
_ARE_CIFRA = re.compile(r"\d")


def _n(x: str) -> Decimal:
    return Decimal(x.replace(".", "").replace(",", "."))


def jetoane(texte: list) -> list:
    """Rândurile textului paginilor, curățate; rândurile numai din cifre, cu spațiu, despărțite."""
    rez = []
    for t in texte:
        for x in t.split("\n"):
            x = " ".join(x.split())
            if not x:
                continue
            if " " in x and _CIFRE.fullmatch(x):
                rez.extend(x.split(" "))
            else:
                rez.append(x)
    return rez


def din_jetoane(tok: list, simboluri) -> tuple:
    """(simbol → (preț, capitalizare, număr), necitite: simbol → motiv), după regulile din capul modulului."""
    cauta = set(simboluri)
    gasite, necitite = {}, {}
    for i, x in enumerate(tok):
        s, j = (x, i + 1) if x in cauta else ((x + tok[i + 1], i + 2) if i + 1 < len(tok) and x + tok[i + 1] in cauta
                                               else (None, 0))
        if s is None:
            continue
        k = j
        while k < len(tok) and k < j + 7 and not _ARE_CIFRA.search(tok[k]) and tok[k] != "-":
            k += 1
        if k + 1 >= len(tok):
            continue
        pret, cap = tok[k], tok[k + 1]
        if pret == "-" and _CAP.fullmatch(cap) and k > j:
            necitite.setdefault(s, "fără preț („-”)")
            continue
        if _CAP_RUPT.fullmatch(cap) and k + 2 < len(tok) and re.fullmatch(r"\d", tok[k + 2]):
            cap += tok[k + 2]
        if not (_PRET.fullmatch(pret) and _CAP.fullmatch(cap) and k > j):
            continue
        p, c = _n(pret), _n(cap)
        if p == 0:
            continue
        nr = (c / p).quantize(Decimal(1))
        if abs(nr * p - c) > Decimal("0.01"):
            necitite[s] = f"număr neîntreg: {c} / {p}"
            continue
        if s in gasite and gasite[s] != (p, c, nr):
            raise ValueError(f"{s}: de două ori, {gasite[s]} și {(p, c, nr)}")
        gasite[s] = (p, c, nr)
    for s in gasite:
        necitite.pop(s, None)
    return gasite, necitite


def luni(prima=PRIMA, ultima=ULTIMA) -> list:
    rez, (a, l) = [], prima
    while (a, l) <= ultima:
        rez.append((a, l))
        a, l = (a + 1, 1) if l == 12 else (a, l + 1)
    return rez


def _sfarsit(a: int, l: int) -> date:
    from datetime import timedelta
    return date(a + l // 12, l % 12 + 1, 1) - timedelta(days=1)


def citeste_pdf(cale) -> list:
    import pymupdf
    with pymupdf.open(cale) as d:
        return jetoane([p.get_text() for p in d])


def citeste_tot():
    """{(an, lună): (găsite, necitite)} — fiecare buletin într-un dosar temporar al lui; simbolurile vechi → noi."""
    import tempfile
    import urllib.request
    nou = {v: k for k, v in VECHI.items()}
    rez = {}
    with tempfile.TemporaryDirectory(prefix="tmp-buletin-") as dosar:
        for a, l in luni():
            adresa = ADRESA.format(luna=LUNI[l - 1], an=a)
            b = _cu_reincercari(lambda: urllib.request.urlopen(
                urllib.request.Request(adresa, headers={"User-Agent": AGENT}), timeout=180).read())
            cale = f"{dosar}/{a}-{l:02d}.pdf"
            with open(cale, "wb") as fo:
                fo.write(b)
            g, n = din_jetoane(citeste_pdf(cale), set(simboluri_citite()) | set(VECHI.values()))
            rez[(a, l)] = ({nou.get(s, s): v for s, v in g.items()}, {nou.get(s, s): v for s, v in n.items()})
    return rez


def factor(zile: list, zi: date):
    """`inchidere_ajustata / inchidere` în ultima zi cu preț neajustat de la sau dinainte de `zi` (None: nicio zi)."""
    f = None
    for z in zile:
        if z.data > zi:
            break
        if z.inchidere:
            f = z.inchidere_ajustata / z.inchidere
    return f


def schimbari(numere: dict, serii: dict, prag: Decimal = Decimal("0.001")) -> list:
    """Gardianul 2: (simbol, luna, luna dinainte, număr înainte, număr acum, cât explică factorul, rest) pe
    schimbările pe care factorul nu le explică (|rest| peste `prag`, ca parte)."""
    rez = []
    for s in sorted({s for v in numere.values() for s in v}):
        ant = None
        for a, l in sorted(numere):
            if s not in numere[(a, l)]:
                continue
            nr = numere[(a, l)][s]
            if ant is not None and s in serii:
                (a0, l0), nr0 = ant
                f0, f1 = factor(serii[s], _sfarsit(a0, l0)), factor(serii[s], _sfarsit(a, l))
                asteptat = nr0 * f1 / f0 if f0 and f1 else nr0
                rest = nr / asteptat - 1
                if abs(rest) > prag:
                    rez.append((s, f"{a}-{l:02d}", f"{a0}-{l0:02d}", nr0, nr, asteptat.quantize(Decimal(1)), rest))
            ant = ((a, l), nr)
    return rez


def corecteaza(numere: dict, serii: dict, prag: Decimal = SALT) -> tuple:
    """(numerele corectate, corecțiile: (simbol, luna, din buletin, corectat)). Buletinul înregistrează acțiunile
    gratuite și split-urile cu întârziere: dacă factorul sare (peste `prag`) într-o lună în care numărul din buletin
    rămâne cel de dinainte, numărul se înmulțește cu saltul factorului, lună de lună, până se schimbă numărul din
    buletin; de atunci, buletinul."""
    rez = {k: dict(v) for k, v in numere.items()}
    corectii = []
    for s in sorted({s for v in numere.values() for s in v}):
        if s not in serii:
            continue
        ant, intarziat = None, False
        for a, l in sorted(numere):
            if s not in numere[(a, l)]:
                continue
            nr = numere[(a, l)][s]
            if ant is not None:
                (a0, l0), nr0, cor0 = ant
                f0, f1 = factor(serii[s], _sfarsit(a0, l0)), factor(serii[s], _sfarsit(a, l))
                r = f1 / f0 if f0 and f1 else Decimal(1)
                if nr == nr0 and (abs(r - 1) > prag or intarziat):
                    intarziat = intarziat or abs(r - 1) > prag
                    rez[(a, l)][s] = (cor0 * r).quantize(Decimal(1))
                    corectii.append((s, f"{a}-{l:02d}", nr, rez[(a, l)][s]))
                else:
                    intarziat = False
            ant = ((a, l), nr, rez[(a, l)][s])
    return rez, corectii


def scrie(rez: dict, citit, cale=FISIER, corectii=()) -> None:
    import json
    from pathlib import Path
    d = {"sursa": ADRESA.format(luna="«LUNA»", an="«an»"), "citit": citit.isoformat(),
         "nota": "Număr = capitalizarea / prețul de la sfârșitul lunii, din tabelul companiilor listate; [preț, "
                 "capitalizare, număr]. Regula și gardianul: numar_actiuni.py.",
         "luni": {f"{a}-{l:02d}": {s: [str(p), str(c), str(n)] for s, (p, c, n) in sorted(g.items())}
                  for (a, l), (g, _) in sorted(rez.items())},
         "necitite": {f"{a}-{l:02d}": n for (a, l), (_, n) in sorted(rez.items()) if n},
         "corectii": [{"simbol": s, "luna": luna, "buletin": str(b), "corectat": str(c)} for s, luna, b, c in corectii]}
    Path(cale).write_text(json.dumps(d, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")


def incarca(cale=FISIER) -> dict:
    """{(an, lună): {simbol: număr}}, cu corecțiile (`corecteaza`) aplicate."""
    import json
    from pathlib import Path
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    if not d.get("sursa") or not d.get("luni"):
        raise ValueError(f"{cale}: lipsesc sursa sau lunile")
    rez = {(int(k[:4]), int(k[5:])): {s: Decimal(v[2]) for s, v in g.items()} for k, g in d["luni"].items()}
    for x in d.get("corectii", []):
        rez[(int(x["luna"][:4]), int(x["luna"][5:]))][x["simbol"]] = Decimal(x["corectat"])
    return rez


def preturi(cale=FISIER) -> dict:
    """{(an, lună): {simbol: prețul de la sfârșitul lunii, neajustat}}, din buletin (fără corecții: prețul e bun)."""
    import json
    from pathlib import Path
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    return {(int(k[:4]), int(k[5:])): {s: Decimal(v[0]) for s, v in g.items()} for k, g in d["luni"].items()}


def la(numere: dict, simbol: str, zi: date, zile: list | None = None):
    """Numărul la `zi`: ultima lună cu buletin de la sau dinainte, corectat cu factorul (un split de după); None."""
    for a, l in sorted(numere, reverse=True):
        if _sfarsit(a, l) <= zi and simbol in numere[(a, l)]:
            nr = numere[(a, l)][simbol]
            if zile:
                f0, f1 = factor(zile, _sfarsit(a, l)), factor(zile, zi)
                if f0 and f1:
                    nr = (nr * f1 / f0).quantize(Decimal(1))
            return nr
    return None


def main(argv) -> int:
    from mymoneylab import istoric_actiuni
    rez = citeste_tot()
    numere = {k: {s: v[2] for s, v in g.items()} for k, (g, _) in rez.items()}
    serii = {}
    for s in simboluri_citite():
        try:
            serii[s] = istoric_actiuni.citeste(s)
        except (OSError, ValueError):
            pass
    corectate, corectii = corecteaza(numere, serii)
    scrie(rez, date.today(), corectii=corectii)
    print(f"{len(rez)} buletine; {sum(len(g) for g, _ in rez.values())} de numere citite")
    for (a, l), (g, n) in sorted(rez.items()):
        if n or not g:
            print(f"  {a}-{l:02d}: {len(g)} citite" + (f"; necitite: {n}" if n else ""))
    print(f"corectate (buletinul în urma factorului): {len(corectii)}")
    for s, luna, b, c in corectii:
        print(f"  {s} {luna}: {b:,} în buletin, {c:,} corectat")
    sch = schimbari(corectate, serii)
    print(f"schimbări pe care factorul nu le explică (peste 0,1%): {len(sch)}")
    for s, luna, ant, nr0, nr, asteptat, rest in sch:
        print(f"  {s} {ant} → {luna}: {nr0:,} → {nr:,} (factorul: {asteptat:,}), {rest:+.2%}")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
