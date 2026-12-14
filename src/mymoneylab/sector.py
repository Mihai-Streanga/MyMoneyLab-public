"""Firma cu tot sectorul (etapa F, pasul 2; autorul, 23.11.2026: „firma cu tot sectorul”, și „da, pune și cu
subsectorul”; un document de lucru privat, „Pasul 2”): pe fișă, sub linie, un tabel mic: pe rânduri P/E, P/BV,
EV/EBITDA, ROE, marja netă și „6 luni”; pe coloane cifra firmei, mediana grupului (azi BET-NG, cele 13), locul firmei
în grup și mediana subsectorului ei.

**Ce înseamnă**, în cuvinte obișnuite: mediana e cifra din mijloc când firmele se pun în ordine (jumătate sub ea,
jumătate peste); nu media, ca o firmă cu o cifră uriașă (RRC +600% în 6 luni, GREEN P/E 631) să n-o tragă. Locul 1 =
cea mai ieftină (P/E, P/BV, EV/EBITDA), cea mai rentabilă (ROE, marja netă), cea care a urcat cel mai mult (6 luni).

**Subsectoarele**, din vecinii pe care îi au deja firmele (`vecini`, aceiași la rândul 17 și la T4): petrol și gaze;
electricitate; rețele și transport, reglementate. `vecini` și regulile 17 și T4 nu se schimbă.

**Ce nu acoperă:** descriere, nu semnal: fără culoare și fără punct. Cifrele sunt cele din linie, cu bazele lor (grupul
sau compania, după fișă); cu 4–5 firme pe subsector, mediana se mișcă ușor. Un P/E negativ (pierdere) intră în mediană
cum e și ia locul cel mai slab.

**Firma față de indicele ei** (pasul 3, `fata_de_indice`): pe 6 luni, cât a urcat firma și cât BET-NG, pe aceeași
fereastră, care se oprește la ultima zi a indicelui (buletinul lunar al bursei, publicat în luna următoare). Diferența
se face pe prețul fără dividende, fiindcă BET-NG se publică numai așa (bursa dă variantă cu dividende numai pentru BET
și BET-XT); firma cu dividendele reinvestite, ca la T4, stă alături, ca informație.

**Pe BET** (planul F pe BET, pașii 2 și 3, 4.12.2026): BET nu e un singur sector. Firmele de energie păstrează tabelul
și propoziția de pe BET-NG; TLV și BRD stau una lângă alta (P/E, P/BV, ROE, „6 luni”); celelalte 9, lângă mediana celor
19 (fără fonduri), locul între ele și vecinii de pe fișă. Firma față de indice: cele 11 care nu sunt de energie, cu
dividende față de BET-TR (BET cu dividendele reinvestite); fără dividende, față de BET, alături, ca informație.
"""
from dataclasses import dataclass
from datetime import date
from statistics import median

from mymoneylab import tehnic

GRUP = "BET-NG"
SUBSECTOARE = {
    "petrol și gaze": ("SNP", "SNG", "RRC", "PTR"),
    "electricitate": ("H2O", "SNN", "PE", "GREEN"),
    "rețele și transport": ("TGN", "TEL", "EL", "COTE", "OIL"),
}
# (numele, cheia, unitatea, „mai mic e primul”)
INDICATORI = (
    ("P/E", "pe", "", True),
    ("P/BV", "pbv", "", True),
    ("EV/EBITDA", "ev_ebitda", "", True),
    ("ROE", "roe", "%", False),
    ("marja netă", "marja", "%", False),
    ("6 luni", "r6", "%", False),
)
INGRIJORARE = ("pe", "pbv", "ev_ebitda")       # la acestea, o cifră negativă (pierdere) ia locul cel mai slab


def subsector(simbol: str) -> str | None:
    return next((n for n, ss in SUBSECTOARE.items() if simbol in ss), None)


def _cheie(v: float, cheie: str, mic: bool) -> float:
    """Valoarea după care se ordonează, crescător = mai bun."""
    if cheie in INGRIJORARE and v < 0:
        return float("inf")
    return v if mic else -v


def locul(simbol: str, valori: dict, cheie: str, mic: bool) -> tuple | None:
    """(locul, din câte) al firmei între cele cu cifră; la egalitate, același loc; None fără cifră."""
    vv = {s: v[cheie] for s, v in valori.items() if v.get(cheie) is not None}
    if simbol not in vv:
        return None
    k = _cheie(vv[simbol], cheie, mic)
    return 1 + sum(1 for s, v in vv.items() if _cheie(v, cheie, mic) < k), len(vv)


def mediana(valori: dict, cheie: str, simboluri=None) -> tuple | None:
    """(mediana, câte firme) pe cifrele care există; None fără niciuna."""
    vv = [v[cheie] for s, v in valori.items() if v.get(cheie) is not None and (simboluri is None or s in simboluri)]
    return (median(vv), len(vv)) if vv else None


def comparatie(simbol: str, valori: dict) -> list:
    """Rândurile tabelului: (numele, unitatea, cifra firmei, (mediana, n) pe grup, (locul, n), (mediana, n) pe
    subsector). `valori`: {simbol: {cheie: float sau None}} pe tot grupul."""
    sub = SUBSECTOARE.get(subsector(simbol) or "", ())
    return [(n, u, valori.get(simbol, {}).get(k), mediana(valori, k), locul(simbol, valori, k, mic),
             mediana(valori, k, sub) if sub else None) for n, k, u, mic in INDICATORI]


# Pe BET (planul F pe BET, pașii 2 și 3, aprobați de autor pe 4.12.2026): BET nu e un singur sector, deci firmele de
# energie păstrează tabelul de pe BET-NG; băncile stau una lângă alta; celelalte, lângă mediana celor 19 (fără fonduri:
# autorul, 4.12.2026) și lângă vecinii de pe fișă (`vecini`).
GRUP_BET = "BET"
INDICE_TR = "BET-TR"                        # BET cu dividendele reinvestite, din buletinul lunar al bursei
INDICATORI_BANCA = tuple(i for i in INDICATORI if i[1] in ("pe", "pbv", "roe", "r6"))   # EV/EBITDA și marja: nu se aplică


def comparatie_cu_vecinii(simbol: str, valori: dict, vecini: dict) -> list:
    """Rândurile tabelului pe BET: (numele, unitatea, cifra firmei, (mediana, n) pe grup, (locul, n), (cifra fiecărui
    vecin, în ordinea din `vecini`)). `valori`: {simbol: {cheie: float sau None}} pe tot grupul; `vecini`: la fel, pe
    vecinii firmei (din grup sau din afara lui)."""
    return [(n, u, valori.get(simbol, {}).get(k), mediana(valori, k), locul(simbol, valori, k, mic),
             tuple(v.get(k) for v in vecini.values())) for n, k, u, mic in INDICATORI]


def una_langa_alta(simboluri, valori: dict) -> list:
    """Băncile, una lângă alta: (numele, unitatea, (cifra fiecăreia, în ordinea `simboluri`)) pe P/E, P/BV, ROE și
    „6 luni”."""
    return [(n, u, tuple(valori.get(s, {}).get(k) for s in simboluri)) for n, k, u, _ in INDICATORI_BANCA]


@dataclass(frozen=True)
class FataDeIndice:
    indice: str
    de_la: date             # ziua de început a ferestrei (6 luni înainte de `pana`)
    pana: date              # ultima zi a indicelui (și a ferestrei)
    firma: float            # randamentul firmei pe prețul de pe ecran, fără dividende
    firma_tr: float         # același, cu dividendele brute reinvestite (seria lui T4)
    ind: float              # randamentul indicelui (fără dividende)
    ind_tr: float | None = None     # randamentul indicelui cu dividende (BET-TR), unde se publică
    indice_tr: str | None = None

    @property
    def diferenta(self) -> float:
        """Puncte procentuale: firma (fără dividende) − indicele."""
        return (self.firma - self.ind) * 100

    @property
    def diferenta_tr(self) -> float | None:
        """Puncte procentuale: firma cu dividende − indicele cu dividende; None unde indicele nu se publică așa."""
        return None if self.ind_tr is None else (self.firma_tr - self.ind_tr) * 100


def fata_de_indice(s: tehnic.Serie, zile_ind: list, val_ind: list, indice: str = GRUP,
                   luni: int = 6, tr: tuple | None = None, indice_tr: str = INDICE_TR) -> FataDeIndice | None:
    """Firma `s` față de indice pe ultimele `luni`, până la ziua cea mai veche dintre ultima a indicelui și ultima a
    firmei; fiecare capăt, ultima ședință de la sau dinainte de zi (`tehnic.randament`). None fără date la un capăt.
    `tr`: (zilele, valorile) indicelui cu dividende (BET-TR); cu el, fereastra se oprește și la ultima lui zi, iar
    diferența de citit e cea cu dividende la amândouă (`diferenta_tr`)."""
    if not s.zile or not zile_ind or (tr is not None and not tr[0]):
        return None
    pana = min(zile_ind[-1], s.zile[-1], *((tr[0][-1],) if tr else ()))
    de_la = tehnic._luni_inapoi(pana, luni)
    r = [tehnic.randament(s.zile, s.c, de_la, pana), tehnic.randament(s.zile, s.tr, de_la, pana),
         tehnic.randament(zile_ind, val_ind, de_la, pana)]
    if tr:
        r.append(tehnic.randament(tr[0], tr[1], de_la, pana))
    if None in r:
        return None
    return FataDeIndice(indice, de_la, pana, *r, *((indice_tr,) if tr else ()))
