"""Scorul fundamental pe o firmă (cererea autorului, 16.11.2026: „trebuie să găsim o modalitate de a da scor pe analiza
fundamentală, așa cum am făcut la macro”; propunerea validată de autor în aceeași zi, a treia ediție:
un document de lucru privat).

32 de rânduri în 7 secțiuni (profitul, privirea înainte, prețul, datoriile, dividendele, rentabilitatea, cine decide).
Fiecare rând are o pondere, 1, 2 sau 3: punctul cel mai mare pe care îl poate da. Rândurile cu pondere 1 dau +1 / 0 /
−1 după un prag; cele cu pondere 2 și 3 au trepte, unde cifra se măsoară continuu (autorul: „poate undeva se potrivește
1 din 3 sau minus 2 din 3”), iar unde răspunsul e da / nu, dau maximul, 0 sau minus maximul. Scorul = suma punctelor,
scrisă cu maximul alături (fără procente: punctele macro, fundamentale și tehnice se adună la forecast, iar echilibrul
dintre ele se face atunci, prin ponderile rândurilor; autorul, 16.11.2026). Verdictul: de la o cincime din maxim în
sus, „firmă solidă la prețul ăsta”; de la minus o cincime în jos, „slabă sau scumpă”; între, „la mijloc”.

Macro pe titlu nu intră aici: el e scorul macro al firmei (`macro_titlu`); altfel s-ar număra de două ori.

**Acum, din date** (pasul 2 al planului analizei fundamentale, un document de lucru privat):
P/E și P/BV ca pe prima pagină și în linia de sus a fișei (`prima_pagina.alege`: raportul transcris, cu capitalizarea bvb.ro), la fel
pe firmele din sector (rândul 17); randamentul dividendului, de pe bvb.ro; titlurile de stat: **Fidelis-ul de
referință** al lui M2 (`actiuni_fidelis.referinta`; decizia autorului, 19.11.2026, în locul celui mai bun randament
din cont); inflația: media anuală Eurostat (HICP) a ultimului an din `date/piata/macro/inflatie.json`. Restul cifrelor
vin din rapoartele firmei, transcrise în fișierul ei, `date/piata/fundamentale/«SIMBOL».json`, cu sursa și data
fiecăreia, și se refac după raportul următor (`urmeaza`). **Regulile sunt aceleași pe orice firmă** (`_din_cifre`): o
firmă nouă cere un fișier nou, nu cod nou (pasul 7 al planului, 19.11.2026).
**Ediția de dinainte** (ultima din `editii`, în fișierul firmei; `EDITII`) rămâne, cu intrările ei și cu rândurile
cum le-a dat ea (punctul și cifra, înghețate: `trecuta`), ca să se vadă ce s-a mutat și de ce (`schimbari`, `de_ce`;
datoria 34, hotărârea autorului „a”, 5.12.2026).

Exercițiu, netestat: regulile, pragurile, treptele și ponderile sunt alese de agent, nu încercate pe trecut."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

SECTIUNI = (
    ("A", "Profitul: cât, încotro merge și cât e de adevărat", 2),
    ("B", "Privirea înainte", 3),
    ("C", "Prețul față de ce primești", 7),
    ("D", "Datoriile", 6),
    ("E", "Dividendele", 8),
    ("F", "Rentabilitatea", 9),
    ("G", "Cine decide", 10),
)  # (litera, titlul, secțiunea analizei la care trimite)

SOLIDA, MIJLOC, SLABA = "firmă solidă la prețul ăsta", "la mijloc", "slabă sau scumpă"


# --- Regulile: din cifră, punctul (teste: `tests/test_fundamental_scor.py`) ---

def _semn(x: float) -> int:
    return (x > 0) - (x < 0)


def crestere(pct: float, pondere: int) -> int:
    """Treptele de creștere, în %: la pondere 3, ≥ 5: +1, ≥ 10: +2, ≥ 20: +3 (în jos la fel, cu minus); la pondere 2,
    ≥ 10: +1, ≥ 20: +2; la pondere 1, ≥ 10: +1."""
    trepte = {3: (5, 10, 20), 2: (10, 20), 1: (10,)}[pondere]
    return _semn(pct) * sum(abs(pct) >= t for t in trepte)


def crestere_pct(nou: float, vechi: float) -> float:
    """Schimbarea în %, față de mărimea bazei: (nou − vechi) / |vechi| × 100. Pe o bază pozitivă e „nou / vechi − 1”;
    pe o pierdere, semnul rămâne al schimbării (RRC, 12 luni la 30.06.2026: de la −224,7 la +497,2 mil. e +321%, nu
    −321%, cât dădea „nou / vechi − 1”; fișa RRC, 21.11.2026)."""
    return (nou - vechi) / abs(vechi) * 100


def mare_e_bine(x: float, plus: tuple = (), minus: tuple = ()) -> int:
    """Un punct pe fiecare prag din `plus` atins (x ≥ p) și minus unul pe fiecare prag din `minus` sub care e x."""
    return sum(x >= p for p in plus) - sum(x < m for m in minus)


def mic_e_bine(x: float, plus: tuple = (), minus: tuple = ()) -> int:
    """Un punct pe fiecare prag din `plus` sub care e x (x ≤ p) și minus unul pe fiecare prag din `minus` depășit."""
    return sum(x <= p for p in plus) - sum(x > m for m in minus)


def da_nu(bine: bool | None, pondere: int) -> int:
    """Răspuns da / nu: +pondere (bine), −pondere (rău), 0 (None: nici, nici)."""
    return 0 if bine is None else pondere if bine else -pondere


def verdict(scor_: int, maxim_: int) -> str:
    p = round(maxim_ / 5)
    return SOLIDA if scor_ >= p else SLABA if scor_ <= -p else MIJLOC


def mediana(xs) -> float:
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


@dataclass(frozen=True)
class Rand:
    nr: int
    sectiune: str           # litera din `SECTIUNI`
    ce: str
    regula: str
    pondere: int
    cifra: str              # cifra pe firmă, cu calculul la vedere
    punct: int
    sursa: str              # de unde vine cifra: secțiunea analizei sau documentul
    doar_acum: bool = False  # cere citirea unui document: numai pe „acum”
    zi: str = ""            # data cifrei (sfârșitul perioadei din raport sau ziua citirii)
    baza: str = ""          # a cui e cifra: grupul sau compania singură (`BAZA`)
    de_refacut: str = ""    # baza cifrei nu e cea hotărâtă: ce se reface și din ce (`DE_REFACUT`)
    necitit: bool = False   # cifra lipsește din fișierul firmei: punct 0, în afara maximului (`_completat`)
    nu_se_aplica: bool = False   # cifra n-are sens la familia firmei (băncile, `NU_SE_APLICA_BANCA`): punct 0, în afara maximului


def _n(x: float, z: int = 2) -> str:
    s = f"{abs(x):,.{z}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return ("−" if x < 0 else "") + s


def numerar_liber_net(r: dict) -> dict:
    """{an: (numerarul liber al companiei, banii ieșiți spre filiale și asociați, ce rămâne)}, din `numerar_liber` și
    `filiale` (plățile nete din fluxul de investiții: aporturi la capital și împrumuturi date; o sumă întoarsă e cu
    minus). Rândurile 26 și 30: autorul, 21.11.2026, „da” și „și asociații” (auditul TGN/SNN, secțiunea H)."""
    fil = {int(a): v for a, v in r.get("filiale", {}).items()}
    return {a: (v, fil.get(a, 0.0), v - fil.get(a, 0.0))
            for a, v in sorted((int(a), v) for a, v in r["numerar_liber"].items())}


def _an_net(v: float, f: float) -> str:
    """„1.602,2 − 648,5 = +953,7”; fără filiale, numai „+139,0”."""
    semn = lambda x: ("+" if x >= 0 else "") + _n(x, 1)
    if not f:
        return semn(v)
    return f"{_n(v, 1)} {'−' if f > 0 else '+'} {_n(abs(f), 3 if abs(f) < 0.05 else 1)} = {semn(v - f)}"


def _numerar_pe_ani(r: dict) -> str:
    # „al grupului” la holdinguri (fișa EL, 21.11.2026): compania singură n-are bani din exploatare, ci dividendele filialelor
    return (f"numerarul liber {r.get('al', 'al companiei')}" + (", după filiale și asociați" if "filiale" in r else "") + ": "
            + "; ".join(f"{a}: {_an_net(v, f)}" for a, (v, f, _) in numerar_liber_net(r).items()))


def _pc(x: float, z: int = 1) -> str:
    return ("+" if x > 0 else "") + _n(x, z) + "%"


def cota_impozit(zi: str) -> float:
    """Cota impozitului pe dividende în anul zilei (`dividende_bvb.IMPOZIT`; după ultimul an scris, cea mai nouă). Rândul
    25 compară dividendul net cu Fidelis-ul, care nu se impozitează (autorul, 21.11.2026, „da”; auditul TGN/SNN,
    constatarea 11); comisionul depozitarului (1%, cel mult 1 euro) nu intră: la o poziție obișnuită e neglijabil."""
    from mymoneylab import dividende_bvb
    an = int(zi[:4])
    ani = [a for a in dividende_bvb.IMPOZIT if a <= an]
    return float(dividende_bvb.IMPOZIT[max(ani)]) if ani else 0.0


def _datorii_nete(x: float) -> str:
    """Termenul datoriilor nete în EV: „+ 1.234,5 datoriile nete”, iar sub zero „− 361,3 numerarul net” (nu „+ −361,3”;
    auditul TGN/SNN, constatarea 3)."""
    return f"+ {_n(x, 1)} datoriile nete" if x >= 0 else f"− {_n(-x, 1)} numerarul net"


def _zi_ro(iso: str) -> str:
    return f"{iso[8:10]}.{iso[5:7]}.{iso[:4]}"



# --- Cifrele firmei: din fișierul ei, nu din cod ---
# Fiecare firmă cu scor are un fișier `date/piata/fundamentale/«SIMBOL».json` (cifrele transcrise din rapoartele ei,
# cu sursa și data fiecăreia); regulile de mai jos (`_din_cifre`) sunt aceleași pe orice firmă. O firmă nouă = un
# fișier nou, nu cod nou (pasul 7 al planului analizei fundamentale, „ce nu merge pe TGN se întoarce în șablon”).
FUNDAMENTALE = Path(__file__).resolve().parents[2] / "date" / "piata" / "fundamentale"


@dataclass(frozen=True)
class Intrari:
    """Cifrele care se mută fără un raport nou al firmei: prețul (prin P/E, P/BV, randamentul dividendului),
    reperul Fidelis, inflația, firmele din sector."""
    zi: str                 # ziua ediției, AAAA-LL-ZZ
    pe: float
    pbv: float
    pe_ce: str              # de unde vin P/E și P/BV
    dy: float               # randamentul dividendului, %
    dy_ce: str
    titluri: float          # reperul Fidelis, % pe an
    titluri_ce: str
    inflatia: float
    inflatia_an: int
    pe_17: float            # P/E-ul firmei la rândul 17 (la 16.11, cel de pe bvb.ro)
    vecini: tuple           # ((simbol, P/E), …), aceeași sursă ca `pe_17`
    vecini_ce: str
    cap: float              # capitalizarea, mil. lei (rândul 16, EV/EBITDA)
    cap_ce: str


def _intrari(d: dict) -> Intrari:
    """Intrările unei ediții; restul cheilor ei (rândurile înghețate, `trecuta`) nu sunt intrări."""
    from dataclasses import fields
    return Intrari(**{f.name: d[f.name] for f in fields(Intrari)} | {"vecini": tuple(tuple(v) for v in d["vecini"])})


def incarca_cifre(dosar=FUNDAMENTALE) -> dict:
    """{simbol: cifrele din fișierul firmei}, pe toate fișierele din dosar."""
    return {p.stem.upper(): json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(dosar).glob("*.json"))}


CIFRE = incarca_cifre()
# Ediția de dinainte a fiecărei firme (ultima scrisă în fișierul ei), ca să se vadă ce s-a mutat (`schimbari`).
EDITII = {s: _intrari(c["editii"][-1]) for s, c in CIFRE.items() if c.get("editii")}
EDITIA = _zi_ro(EDITII["TGN"].zi) if "TGN" in EDITII else ""
VECINI = {s: tuple(c.get("vecini", ())) for s, c in CIFRE.items()}    # firmele din același sector (rândul 17)

# A cui e cifra fiecărui rând (decizia autorului, 19.11.2026): **grupul** (partea acționarilor companiei-mamă, ca la
# P/E) pe toate rândurile; **compania singură** numai la rândurile despre cât dividend se poate plăti (dividendul se
# plătește legal din profitul ei). Formularul MF (`fundamentale_mf`) are cifrele companiei singure: intră numai la
# firmele fără filiale; la TGN, care are, rândurile „din date, neaduse” (2, 16, 18, 19, 21, 22, 29) rămân din
# situațiile consolidate. Bugetul și faptele emitentului (ratingul, licența, acționarii) sunt ale companiei, fiindcă
# altele nu există.
GRUPUL, COMPANIA = "grupul", "compania singură"
_EMITENTUL = "compania, ca emitent"
BAZA_GENERALA = {**{n: GRUPUL for n in (1, 2, 3, 4, 5, 6, 7, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 24, 28, 29)},
                 8: f"{COMPANIA}: bugetul se aprobă numai pe ea", 9: f"{COMPANIA}: bugetul se aprobă numai pe ea",
                 10: _EMITENTUL, 11: f"{_EMITENTUL} (licența autorității)", 12: _EMITENTUL, 23: _EMITENTUL,
                 25: f"{COMPANIA}: dividendul ei, la prețul acțiunii", 26: COMPANIA, 27: COMPANIA, 30: COMPANIA,
                 31: _EMITENTUL, 32: _EMITENTUL, 33: GRUPUL, 34: GRUPUL, 35: GRUPUL,
                 36: "fondul (VUAN-ul raportat lunar)", 37: "fondul", 38: "fondul (VUAN-ul raportat lunar)"}
BAZA = {s: {**BAZA_GENERALA, **{int(n): t for n, t in c.get("baza", {}).items()}} for s, c in CIFRE.items()}

# De unde vine cifra fiecărui rând, pe orice firmă (pasul 1 al planului analizei fundamentale, „din date” sau „cere
# citirea documentelor”): DIN_DATE, cu ce citește aplicația azi; NEADUSA, cifra e în formularul MF de pe bvb.ro (al
# companiei singure, deci numai la firmele fără filiale), dar codul n-o citește încă; DIN_DOCUMENTE, cere citirea
# raportului firmei, a ratingului, a deciziilor. Pe pagina „Analize” → Fundamentală, în grila scorului.
DIN_DATE, NEADUSA, DIN_DOCUMENTE = "din date", "din date, neadusă încă", "din documente"
SURSA = {
    1: (DIN_DATE, "profitul pe ultimele 12 luni, din rezultatele la zi (raportul periodic, transcris)"),
    2: (NEADUSA, "veniturile pe 12 luni, din raport; inflația, din fișierul Eurostat"),
    3: (DIN_DOCUMENTE, "fluxurile de numerar din raportul anual"),
    4: (DIN_DOCUMENTE, "banii din activitate și profitul, din rapoartele anuale pe 5 ani"),
    5: (DIN_DOCUMENTE, "situațiile financiare pe ultimii 2 ani (nouă criterii)"),
    6: (DIN_DOCUMENTE, "situațiile financiare pe ultimii 2 ani (opt rapoarte)"),
    7: (DIN_DOCUMENTE, "raportul auditorului, pe ultimii 3 ani"),
    8: (DIN_DATE, "bugetele aprobate de acționari, din știrile bvb.ro"),
    9: (DIN_DOCUMENTE, "bugetele și realizatul pe ultimii 5 ani"),
    10: (DIN_DOCUMENTE, "raportul agenției de rating sau al analiștilor"),
    11: (DIN_DOCUMENTE, "decizia autorității (la energie, ANRE)"),
    12: (DIN_DOCUMENTE, "raportul anual și rapoartele curente despre proiecte"),
    13: (DIN_DATE, "P/E ca pe prima pagină și în linia de sus a fișei; Fidelis-ul de referință"),
    14: (DIN_DATE, "P/E ca pe prima pagină; mediana pe 10 ani, din formularele MF"),
    15: (DIN_DATE, "P/BV ca pe prima pagină; mediana pe 10 ani, din formularele MF"),
    16: (NEADUSA, "capitalizarea bvb.ro, din date; datoria netă și EBITDA, din raport"),
    17: (DIN_DATE, "P/E-urile aplicației pe firmele din același sector"),
    18: (NEADUSA, "datoria netă și EBITDA, din raport"),
    19: (NEADUSA, "profitul din exploatare și dobânzile, din raport"),
    20: (DIN_DATE, "datoriile și capitalurile proprii"),
    21: (NEADUSA, "activele și datoriile curente, din raport"),
    22: (NEADUSA, "patru rapoarte din bilanț și din contul de profit"),
    23: (DIN_DOCUMENTE, "comunicatul agenției de rating"),
    24: (DIN_DOCUMENTE, "notele raportului anual despre credite"),
    25: (DIN_DATE, "randamentul dividendului, bvb.ro; Fidelis-ul de referință"),
    26: (DIN_DOCUMENTE, "fluxurile de numerar ale companiei singure, pe 3 ani"),
    27: (DIN_DATE, "dividendele pe acțiune, din „Info dividend” bvb.ro"),
    28: (DIN_DATE, "profitul pe 12 luni și capitalurile; Fidelis-ul de referință"),
    29: (NEADUSA, "veniturile și profitul din exploatare pe 12 luni, din raport"),
    30: (DIN_DOCUMENTE, "hotărârile AGA despre dividend și numerarul liber"),
    31: (DIN_DOCUMENTE, "structura acționariatului (Depozitarul Central)"),
    32: (DIN_DATE, "notificările conducerii „art. 19”, pe bvb.ro, citite din PDF-uri (conducerea_c1)"),
    # numai la bănci (`_la_banca`)
    33: (DIN_DOCUMENTE, "ratele capitalului și cerința globală, din raportul periodic sau raportul „Pilonul 3”"),
    34: (DIN_DOCUMENTE, "rata creditelor neperformante și provizioanele lor, din raportul periodic sau „Pilonul 3”"),
    35: (DIN_DOCUMENTE, "raportul cost / venit, din raportul periodic"),
    # numai la fonduri (`_la_fond`)
    36: (DIN_DOCUMENTE, "VUAN-ul din raportul lunar al fondului (și istoria lui, și ale celorlalte fonduri BET-FI); "
                        "prețul zilei, din date"),
    37: (DIN_DOCUMENTE, "cheltuielile de funcționare din rapoartele periodice; activul net mediu din rapoartele lunare"),
    38: (DIN_DOCUMENTE, "randamentul VUAN-ului din rapoartele fondului; BET-TR, din date (buletinele lunare BVB)"),
}
# Rândurile a căror cifră nu e încă pe baza hotărâtă (`de_refacut` în fișierul firmei): ce se reface și din ce.
DE_REFACUT = {s: {int(n): t for n, t in c.get("de_refacut", {}).items()} for s, c in CIFRE.items()}


def _douasprezece(per: dict, sfarsit: str, ce: str) -> tuple:
    """(suma pe 12 luni la `sfarsit`, anul încheiat, perioada, aceeași perioadă cu un an înainte), din `perioade`:
    anul trecut întreg + perioada de anul acesta − aceeași perioadă de anul trecut; la sfârșit de an, anul însuși."""
    p = per[sfarsit]
    if p["luni"] == 12:
        return p[ce], p[ce], 0, 0
    an = per[f"{int(sfarsit[:4]) - 1}-12-31"][ce]
    inainte = per[f"{int(sfarsit[:4]) - 1}{sfarsit[4:]}"][ce]
    return an + p[ce] - inainte, an, p[ce], inainte


def _ultima(per: dict) -> str:
    return max(k for k in per if k[:1].isdigit())


def _an_inainte(zi: str) -> str:
    return f"{int(zi[:4]) - 1}{zi[4:]}"


def _zi_crestere(c: dict, per: dict) -> str:
    """Ziua la care rândurile 1, 2 și 29 pun cele 12 luni lângă cele de acum un an: ultima perioadă sau, la o firmă
    fără perioada de acum un an, cea din `crestere_la` (fișa EAI, 4.12.2026: listată în martie 2026, fără 9 luni 2024
    publice; hotărârea autorului, „a”: 12 luni la 30.06.2026 față de 30.06.2025). ROE-ul și P/E-ul rămân pe ultima."""
    return c.get("crestere_la", {}).get("zi") or _ultima(per)


PRETURI = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "actiuni"


_BULETINE = {}


def _buletine() -> dict:
    """Acțiunile din buletinele lunare BVB (`numar_actiuni.incarca`), citite o singură dată; {} dacă fișierul lipsește."""
    if "n" not in _BULETINE:
        from mymoneylab import numar_actiuni
        try:
            _BULETINE["n"] = numar_actiuni.incarca()
        except (OSError, ValueError):
            _BULETINE["n"] = {}
    return _BULETINE["n"]


def actiuni_la(simbol: str, zi, preturi: dict, numere: dict):
    """Câte acțiuni avea firma la `zi` (date), din buletinul lunar BVB al lunii de la sau dinainte (`numere`:
    {(an, lună): {simbol: număr}}), adus la `zi` cu factorul acțiunilor gratuite și al split-urilor (`preturi`: {zi ISO:
    (prețul, prețul ajustat)}); fără buletin până atunci (firma încă pe AeRO, ca AROBS în 2021–2022), primul buletin de
    după, adus înapoi cu același factor: o emisiune pentru bani dintre cele două zile nu se vede. None: niciun buletin."""
    from datetime import date
    luni = sorted((k for k in numere if simbol in numere[k]))
    if not luni:
        return None

    def sfarsit(a, l):
        return date(a + (l == 12), l % 12 + 1, 1).toordinal() - 1

    def factor(z_ord):
        f = None
        for z in sorted(preturi):
            if date.fromisoformat(z).toordinal() > z_ord:
                break
            p, pa = preturi[z]
            if p:
                f = pa / p
        return f
    inainte = [k for k in luni if sfarsit(*k) <= zi.toordinal()]
    k = inainte[-1] if inainte else luni[0]
    f0, f1 = factor(sfarsit(*k)), factor(zi.toordinal())
    nr = float(numere[k][simbol])
    return nr * f1 / f0 if f0 and f1 else nr


def capitalizari(simbol: str, bucati: int, preturi: dict | None = None, numere: dict | None = None) -> dict:
    """{an: capitalizarea la ultima ședință a anului, mil. lei} = prețul de atunci × acțiunile de atunci, din buletinul
    lunar BVB (`actiuni_la`; datoria 35, hotărârea autorului, 5.12.2026: înainte, prețul ajustat × acțiunile de azi,
    care umfla anii dinaintea unei emisiuni pentru bani sau pentru firme cumpărate). Fără buletin pe simbol, ca
    înainte: prețul ajustat × `bucati`. `preturi`: {zi ISO: (prețul, prețul ajustat)}; fără ele, din
    `PRETURI/«SIMBOL».csv`. `numere`: ale buletinelor; fără ele, `numar-actiuni.json`."""
    from datetime import date
    if preturi is None:
        import csv
        with open(PRETURI / f"{simbol}.csv", encoding="utf-8") as f:
            preturi = {r["data"]: (float(r["inchidere"]) if r["inchidere"] else None, float(r["inchidere_ajustata"]))
                       for r in csv.DictReader(f)}
    numere = _buletine() if numere is None else numere
    ultima = {}
    for zi in sorted(preturi):
        ultima[int(zi[:4])] = zi
    rez = {}
    for a, zi in ultima.items():
        p, pa = preturi[zi]
        nr = actiuni_la(simbol, date.fromisoformat(zi), preturi, numere) if p else None
        rez[a] = (p * nr if nr else pa * bucati) / 1e6
    return rez


def istoric(c: dict, preturi: dict | None = None, numere: dict | None = None) -> list:
    """[(an, P/E, P/BV)] pe anii din `istoric`: capitalizarea la sfârșitul anului (cu acțiunile de atunci,
    `capitalizari`) / profitul, / capitalurile; P/BV dat direct unde capitalurile pe bază hotărâtă lipsesc (scris în
    `baza` anului)."""
    cap = capitalizari(c["simbol"], c["actiuni"]["bucati"], preturi, numere)
    rez = []
    for a, d in sorted(c["istoric"]["ani"].items()):
        k = cap[int(a)]
        rez.append((int(a), k / d["profit"], d["pbv"] if "pbv" in d else k / d["capitaluri"]))
    return rez


NECITIT = "lipsește din fișierul firmei"
# Pierderea pe 12 luni (fișa M, 25.11.2026): P/E-ul intră negativ (capitalizarea / pierderea), ca E/P-ul rândului 13 să
# arate pierderea (sub prag: −3); comparațiile P/E-ului cu mediana proprie (14) și cu vecinii (17) n-au sens pe un
# P/E negativ (ar ieși „ieftin”: +2 și +1), deci rămân necitite, cu motivul acesta.
PIERDERE = "pierdere pe 12 luni: P/E-ul e negativ, deci comparația lui nu are sens (ar ieși „ieftin”)"
# Golurile unui fișier de firmă, cu valori neutre, ca regulile să meargă pe celelalte rânduri (planul fișelor pe firme,
# pasul 5, aprobat de autor pe 20.11.2026: „un rând care nu se găsește repede rămâne «necitit», cu motivul, și nu
# oprește fișa”). Rândul umplut așa iese „necitit”: punct 0, cifra cu motivul (`necitite` din fișier, sau `NECITIT`).
_GOL = {
    2: {}, 3: {"fara_bani": 0, "inainte_de_impozit": 1, "ce": ""}, 4: {"valori": [1], "ani": ""},
    5: {"valoare": 0, "an": ""}, 6: {"valoare": -9, "an": ""}, 7: {"cifra": "", "bine": True},
    8: {"buget": 1, "buget_anterior": 1}, 9: {"realizat_pe_bugetat": [1], "realizat_anterior": 1, "ani": "0000"},
    10: {"cifra": "", "bine": None}, 11: {}, 12: {"cifra": "", "bine": None}, 13: {},
    14: {"valori": [1], "ani": ""}, 15: {"valori": [1], "ani": ""},
    16: {"datorii_nete": 0, "minoritari": 0, "ebitda_12": 1}, 17: {}, 18: {"zi": ""},
    19: {"valoare": 0, "ce": ""}, 20: {"valoare": 0, "ce": ""}, 21: {"valoare": 0, "ce": ""},
    22: {"valoare": 0, "ce": ""}, 23: {"cifra": "", "bine": None}, 24: {"cifra": "", "valoare": 0}, 25: {},
    26: {"cifra": "", "bine": None}, 27: {"dividende": {"0": 1, "1": 1, "2": 1, "3": 1}}, 28: {}, 29: {},
    30: {"cifra": "", "bine": True}, 31: {"valoare": 100, "cifra": ""}, 32: {"cifra": "", "net": 0},
}
_DIN_PERIOADE = {"profit": {1, 28}, "venit": {2, 29}, "exploatare": {29}}
_PER_GOL = {"2024-12-31": {"luni": 12, "profit": 1, "venit": 1, "exploatare": 1},
            "2025-12-31": {"luni": 12, "profit": 1, "venit": 1, "exploatare": 1}}


def _completat(c: dict) -> tuple:
    """(fișierul firmei cu golurile umplute din `_GOL`, rândurile umplute). Un rând lipsește când nu e în `randuri`,
    când îi lipsește o cheie pe care o citește regula, sau când cifrele din care se socotește lipsesc: perioadele
    (profitul, veniturile, profitul din exploatare, pe 12 luni la ultima zi și cu un an înainte), capitalurile (ROE),
    bugetul (rândul 9 îl cere pe 8), datoria și EBITDA (rândul 18 le ia din 16)."""
    rd = {int(k): v for k, v in c.get("randuri", {}).items()}
    lipsa = set()
    for n, gol in _GOL.items():
        are = set(rd.get(n, {})) | ({"valori", "ani"} if n in (14, 15) and "istoric" in c else set()) | (
            {"cifra", "bine"} if n == 26 and {"numerar_liber", "dividende_platite"} <= set(rd.get(n, {})) else
            {"bine"} if n == 30 and "numerar_liber" in rd.get(n, {}) else set())
        if n not in rd or not set(gol) <= are:
            rd[n] = {**gol, **rd.get(n, {}), "sursa": rd.get(n, {}).get("sursa", "")}
            lipsa |= {n} if gol or n == 11 else set()    # 2, 13, 17, 25, 28, 29: cifra vine din altă parte
    if 11 in lipsa:                            # fără cifră: regula nu se aplică pe golul ei (punctul, oricum, 0)
        rd[11] = {"nu_se_aplica": True, "sursa": ""}
    lipsa |= {9} if 8 in lipsa else set()
    lipsa |= {18} if 16 in lipsa else set()
    per = {k: dict(v) for k, v in c.get("perioade", {}).items() if k[:1].isdigit()}
    for ce, randuri_ in _DIN_PERIOADE.items():
        try:
            zi, zc = _ultima(per), _zi_crestere(c, per)
            _douasprezece(per, zi, ce), _douasprezece(per, zc, ce), _douasprezece(per, _an_inainte(zc), ce)
        except (KeyError, ValueError):
            lipsa |= randuri_
    if 1 in lipsa:                             # fără profit pe 12 luni, nici veniturile și marja n-au pe ce sta
        per, lipsa = dict(_PER_GOL), lipsa | {1, 2, 28, 29}
    elif lipsa & {2, 29}:                      # profitul e bun: golurile veniturilor se umplu pe perioadele lui
        per = {k: {**v, "venit": v.get("venit", 1), "exploatare": v.get("exploatare", 1)} for k, v in per.items()}
    cap = c.get("capitaluri", {})
    if "lei" not in cap:
        cap, lipsa = {"lei": 1}, lipsa | {28}
    return {**c, "randuri": {str(n): v for n, v in rd.items()}, "perioade": per, "capitaluri": cap,
            "sursa_perioade": c.get("sursa_perioade", "")}, lipsa


def _numere(c: dict, i: Intrari, la_banca: bool = True) -> dict:
    """`_numere_complet` pe fișierul completat; cifrele care ar ieși din golurile lui sunt None, iar la o bancă și cele
    care nu i se aplică (`la_banca`; `_toate` le cere pe toate, fiindcă socotește întâi cele 32 de rânduri)."""
    from dataclasses import replace
    cc, lipsa = _completat(c)
    if la_banca and c.get("familia") == BANCA:   # EV/EBITDA și datoria / EBITDA n-au sens la o bancă (rândurile 16, 18)
        lipsa |= set(NU_SE_APLICA_BANCA)
    if la_banca and c.get("familia") == FOND:    # la un fond, nici ROE-ul din profit (rândul 28 e pe VUAN)
        lipsa |= set(NU_SE_APLICA_FOND) | {28}
    nn = _numere_complet(cc, i)
    for cheie, rand in (("crestere_profit", 1), ("roe", 28), ("roa", 28), ("ev_ebitda", 16), ("datorii_ebitda", 16),
                        ("mediana_pbv", 15)):
        if rand in lipsa:
            nn[cheie] = None
    return nn


def _numere_complet(c: dict, i: Intrari) -> dict:
    """Cifrele-cheie ale scorului, ca numere (pentru linia standard și sinteza fișei; aceleași în rânduri): creșterea
    profitului pe 12 luni (rândul 1), P/BV și mediana lui pe 10 ani (15), E/P și Fidelis-ul (13), EV/EBITDA (16),
    datoriile nete / EBITDA (18), ROE (28), dividendul din banii firmei sau din credite (26)."""
    rd = {int(k): v for k, v in c["randuri"].items()}
    per = c["perioade"]
    zi, zc = _ultima(per), _zi_crestere(c, per)
    p12 = _douasprezece(per, zi, "profit")[0]
    p12c, p12_ant = _douasprezece(per, zc, "profit")[0], _douasprezece(per, _an_inainte(zc), "profit")[0]
    r15, r16 = rd[15], rd[16]
    if "istoric" in c:
        r15 = {**r15, "valori": [x[2] for x in istoric(c)]}
    return {"zi": zi, "zi_crestere": zc, "crestere_profit": crestere_pct(p12c, p12_ant), "pe": i.pe, "pbv": i.pbv,
            "mediana_pbv": mediana(r15["valori"]), "ep": 100 / i.pe, "titluri": i.titluri,
            "roe": p12 / c["capitaluri"]["lei"] * 100,
            # ROA, pentru chenarul rentabilității („cifrele firmei”, propunerea 6; autorul, 23.11.2026: activele
            # totale se transcriu): același profit, la activele totale din bilanțul averii nete
            "roa": p12 / c["capitaluri"]["active"] * 100 if c["capitaluri"].get("active") else None,
            "profit_12": p12, "active": c["capitaluri"].get("active"), "active_sursa": c["capitaluri"].get("active_sursa", ""),
            "zi_capitaluri": c["capitaluri"].get("zi", ""),
            "ev_ebitda": (i.cap + r16["datorii_nete"] + r16["minoritari"]) / r16["ebitda_12"],
            "datorii_ebitda": round(r16["datorii_nete"] / r16["ebitda_12"], 2)}


def numere(simbol: str, intrari: Intrari | None = None) -> dict:
    """`_numere` pe firmă, cu intrările date (fără ele, cele de azi), și punctul rândului 26 (`dividend_26`: +2 din
    banii firmei, −2 din credite, 0 altfel); KeyError dacă firma n-are scor."""
    s = simbol.upper()
    i = intrari or la_zi(s)
    return {**_numere(CIFRE[s], i), "dividend_26": next(r.punct for r in randuri(s, i) if r.nr == 26)}


def _din_cifre(c: dict, i: Intrari) -> tuple:
    """Cele 32 de rânduri pe o firmă: regulile, aceleași pe orice firmă; cifrele, din fișierul ei (`c`) și din
    intrările zilei (`i`). Rândurile fără cifre în fișier ies „necitite” (`_completat`)."""
    from dataclasses import replace
    c = _cu_conducerea(c, i)
    c, lipsa = _completat(c)
    if not i.vecini:
        i, lipsa = replace(i, vecini=(("—", 1.0),)), lipsa | {17}
    motiv = {int(k): v for k, v in c.get("necitite", {}).items()}
    if i.pe < 0:
        lipsa |= {14, 17}
        motiv |= {14: PIERDERE, 17: PIERDERE}
    rr = tuple(replace(r, cifra=f"necitit: {motiv.get(r.nr, NECITIT)}", punct=0, necitit=True) if r.nr in lipsa
               else r for r in _toate(c, i))
    familia = c.get("familia")
    return _la_banca(rr, c, i, motiv) if familia == BANCA else _la_fond(rr, c, i, motiv) if familia == FOND else rr


# --- Băncile (familia „banca” în fișierul firmei) ---
# Rândurile aprobate de autor pe 25.11.2026 („da”, cu cele trei alegeri de definiție): `un document de lucru privat
# banci.md`; un document de lucru privat, „Rândurile scorului la bănci”. 14 rânduri nu se aplică (punct 0, în afara
# maximului, cu motivul; altceva decât „necitit”: cifra n-are sens la o bancă, deci nu se caută); 2 și 30 cu definiția
# băncii; 15 la pondere 2; trei rânduri proprii, 33–35, cu pragurile EBA. Maximul la o bancă: ±37. Exercițiu, netestat.
BANCA = "banca"
CAPITALUL = "Capitalul: cât are banca peste ce i se cere"
NU_SE_APLICA_BANCA = {
    3: "la o bancă, banii „din activitate” cuprind creditele date și depozitele primite: arată cum se mișcă bilanțul, "
       "nu cât de adevărat e profitul; calitatea profitului la o bancă e rândul 34",
    4: "același motiv ca la rândul 3: banii din activitate ai unei bănci cuprind creditele și depozitele",
    5: "criteriile Piotroski (lichiditatea curentă, marja brută, vânzările la un leu de active, datoria pe termen lung) "
       "sunt făcute pentru firme care produc și vând; la o bancă jumătate nu există",
    6: "Beneish a scos băncile din studiu; formula cere creanțe comerciale, marjă brută, amortizare",
    11: "banca e reglementată pe capital și pe lichiditate, nu pe venit; capitalul cerut de lege e rândul 33",
    16: "EBITDA scoate dobânzile, dar la o bancă dobânzile sunt chiar venitul și costul de bază; „datoria netă” ar fi "
        "depozitele",
    18: "același motiv ca la rândul 16: la o bancă dobânzile sunt marfa, iar datoria, depozitele",
    19: "dobânzile plătite deponenților sunt costul mărfii, nu o povară a datoriei",
    20: "o bancă are datorii de 8–12 ori capitalul prin construcție; acoperirea cu capital, pe riscuri, e rândul 33",
    21: "bilanțul unei bănci nu se împarte în „curent” și „pe termen lung”; echivalentul (LCR) e informație, fără puncte",
    22: "scorul Altman e construit pe capitalul de lucru al unei firme care produce; la bănci dă o cifră fără sens",
    24: "banca are și credite, și depozite în valută; poziția deschisă în valută e limitată prin lege (BNR) și raportată",
    26: "„numerarul liber” nu există la o bancă (vezi rândul 3); cât dividend își permite banca spune surplusul de "
        "capital, rândul 33",
    29: "la o bancă nu există „profit din exploatare” standard; echivalentul e cât o costă un leu de venit, rândul 35",
}
SURPLUS_CRIZA = 3.7   # puncte procentuale: pierderea medie de capital CET1 în testul de rezistență EBA 2025 (370 pb)


def reguli_banca(rr: tuple) -> tuple:
    """Rândurile la o bancă, numai cu regulile, ponderile și motivele (grila de pe „Analize”): din rândurile oricărei
    firme, fără cifre; rândurile 33–35 ies necitite."""
    from dataclasses import replace
    return _la_banca(tuple(replace(r, necitit=True) if r.nr == 15 else r for r in rr), {"randuri": {}}, None, {})


def _la_banca(rr: tuple, c: dict, i: Intrari, motiv: dict) -> tuple:
    """Rândurile unei bănci, din cele 32: „nu se aplică” pe `NU_SE_APLICA_BANCA`; 2 și 30 cu definiția băncii; 15 la
    pondere 2, cu treptele rândului 14; apoi rândurile 33–35, din fișierul băncii (lipsă: necitit, cu motivul)."""
    from dataclasses import replace
    rd = {int(k): v for k, v in c["randuri"].items()}
    rez = []
    for r in rr:
        if r.nr in NU_SE_APLICA_BANCA:
            r = replace(r, cifra=f"nu se aplică la o bancă: {NU_SE_APLICA_BANCA[r.nr]}", punct=0, necitit=False,
                        nu_se_aplica=True)
        elif r.nr == 2:
            r = replace(r, ce="creșterea venitului operațional net pe 12 luni (dobânzile nete + comisioanele nete + "
                              "restul), față de inflație")
        elif r.nr == 15:
            pb = i.pbv / _numere(c, i)["mediana_pbv"] if not r.necitit else 0
            r = replace(r, regula="≤ 0,6 × mediana: +2; ≤ 0,8 ×: +1; ≥ 1,5 ×: −1; ≥ 2 ×: −2 (la bănci, prețul se "
                                  "judecă prin P/BV: pondere 2, treptele rândului 14)", pondere=2,
                        punct=0 if r.necitit else mic_e_bine(pb, plus=(0.6, 0.8), minus=(1.5 - 1e-9, 2 - 1e-9)))
        elif r.nr == 30:
            r = replace(r, regula="în ultimii 2 ani, un dividend peste profitul anului pentru care s-a plătit (banca "
                                  "singură), sau care a coborât banca sub capitalul cerut: −1; altfel 0")
        rez.append(r)
    nec = lambda n, sect, ce, regula, pondere: Rand(n, sect, ce, regula, pondere,
                                                   f"necitit: {motiv.get(n, NECITIT)}", 0, SURSA[n][1], necitit=True)
    pc = lambda x: _n(x, 2) + "%"
    # 33. Capitalul (secțiunea D)
    ce33 = "capitalul băncii: rata CET1 și surplusul capitalului total peste cerința globală"
    reg33 = ("rata CET1: peste 14%: +1; sub 11%: −1; plus surplusul (rata fondurilor proprii totale − cerința globală, "
             f"cu amortizoarele): cel puțin {_n(SURPLUS_CRIZA, 1)} puncte: +2; între 0 și {_n(SURPLUS_CRIZA, 1)}: 0; "
             "sub cerință: −2")
    r33 = rd.get(33, {})
    if "cet1" not in r33:
        rez.append(nec(33, "D", ce33, reg33, 3))
    else:
        p1 = mare_e_bine(r33["cet1"], plus=(14 + 1e-9,), minus=(11,))
        cifra = f"CET1 {pc(r33['cet1'])}"
        if "cerinta" in r33:
            surplus = r33["total"] - r33["cerinta"]
            p2 = 2 if surplus >= SURPLUS_CRIZA - 1e-9 else -2 if surplus < 0 else 0
            cifra += (f"; capitalul total {pc(r33['total'])} − cerința globală {pc(r33['cerinta'])} = "
                      f"{_pc(surplus, 2)[:-1]} puncte")
            pondere = 3
        else:      # partea a doua necitită: rândul merge numai cât partea întâi, ca maximul să rămână cinstit
            p2, pondere = 0, 1
            cifra += (f"; capitalul total {pc(r33['total'])}" if "total" in r33 else "") + (
                f"; surplusul peste cerința globală, necitit: {r33.get('cerinta_lipsa', NECITIT)}; până atunci, "
                "rândul merge numai de la −1 la +1")
        rez.append(Rand(33, "D", ce33, reg33, pondere, cifra + (f" ({r33['ce']})" if r33.get("ce") else ""), p1 + p2,
                        r33.get("sursa", ""), doar_acum=True))
    # 34. Creditele proaste și acoperirea lor (secțiunea A)
    ce34 = "creditele proaste (rata NPL) și cât din ele e acoperit cu provizioane"
    reg34 = "rata NPL: sub 3%: +1; peste 8%: −1; plus acoperirea cu provizioane: peste 55%: +1; sub 40%: −1"
    r34 = rd.get(34, {})
    if "provizioane" in r34:
        r34 = {**r34, "acoperire": r34["provizioane"] / r34["neperformante"] * 100}
    if not {"npl", "acoperire"} <= set(r34):
        rez.append(nec(34, "A", ce34, reg34, 2))
    else:
        cum = (f" ({_n(r34['provizioane'], 1)} / {_n(r34['neperformante'], 1)} mil.)" if "provizioane" in r34 else "")
        rez.append(Rand(34, "A", ce34, reg34, 2,
                        f"NPL {pc(r34['npl'])}; acoperirea {pc(r34['acoperire'])}{cum}"
                        + (f" ({r34['ce']})" if r34.get("ce") else ""),
                        mic_e_bine(r34["npl"], plus=(3 - 1e-9,), minus=(8,))
                        + mare_e_bine(r34["acoperire"], plus=(55 + 1e-9,), minus=(40,)), r34.get("sursa", ""),
                        doar_acum=True))
    # 35. Cât o costă un leu de venit (secțiunea F)
    ce35 = "cât o costă pe bancă un leu de venit (cheltuielile de funcționare / venitul operațional net)"
    reg35 = "sub 50%: +1; peste 60%: −1; altfel 0 (cu taxa pe cifra de afaceri a băncilor)"
    r35 = rd.get(35, {})
    if "cir" not in r35:
        rez.append(nec(35, "F", ce35, reg35, 1))
    else:
        rez.append(Rand(35, "F", ce35, reg35, 1,
                        f"{pc(r35['cir'])} cu taxa pe cifra de afaceri"
                        + (f"; fără ea, {pc(r35['cir_fara_taxa'])} (fără puncte)" if "cir_fara_taxa" in r35 else "")
                        + (f" ({r35['ce']})" if r35.get("ce") else ""),
                        mic_e_bine(r35["cir"], plus=(50 - 1e-9,), minus=(60,)), r35.get("sursa", ""),
                        doar_acum=True))
    return tuple(rez)


# --- Fondurile de investiții (familia „fond” în fișierul firmei: BET-FI) ---
# Rândurile aprobate de autor pe 25.11.2026 („da”, cu cele patru alegeri de definiție): `un document de lucru privat
# fonduri.md`; un document de lucru privat, „Rândurile scorului la fonduri”. 20 de rânduri nu se aplică (ca la
# bănci: punct 0, în afara maximului, cu motivul); 2, 12, 25, 27, 28 și 30 cu definiția fondului (rentabilitatea pe
# VUAN, nu pe profitul contabil; restituirile de capital, „dividend”); trei rânduri proprii, 36–38. Maximul: ±20.
# Exercițiu, netestat.
FOND = "fond"
NU_SE_APLICA_FOND = {
    1: "profitul unui fond e mai ales schimbarea prețurilor din portofoliu: creșterea lui spune cum a mers bursa; "
       "rezultatul fondului e rândul 38",
    3: "la un fond, câștigurile nevândute sunt fără bani prin natura lor: rândul ar da mereu „prost”",
    4: "același motiv ca la rândul 3; în plus, cumpărările și vânzările de acțiuni intră în „activitate”",
    5: "criteriile Piotroski (marja brută, lichiditatea curentă, vânzările la un leu de active) sunt făcute pentru "
       "firme care produc și vând",
    6: "formula Beneish cere creanțe comerciale, marjă brută, amortizare; un fond nu le are",
    8: "profitul bugetat al unui fond e o presupunere despre prețurile de pe bursă, nu un plan al firmei",
    9: "același motiv ca la rândul 8",
    10: "o prognoză a profitului unui fond ar fi o prognoză a bursei; țintele de preț ale brokerilor sunt lăsate",
    11: "fondul e supravegheat (ASF) pe ce are voie să cumpere și cât să se împrumute, nu pe venit",
    13: "E/P ar spune cât a crescut bursa anul trecut, nu cât de ieftin e fondul; prețul unui fond se judecă prin "
        "discount, rândul 36",
    14: "profitul unui fond sare de la un an la altul cu bursa, deci și P/E-ul; treptele lui trec la rândul 36",
    15: "la un fond capitalurile sunt chiar averea, deci P/BV e aproape prețul / VUAN: ar număra discountul de două "
        "ori; e rândul 36",
    16: "un fond n-are profit operațional (EBITDA)",
    17: "același motiv ca la rândul 13; comparația cu celelalte fonduri se face pe discount, în rândul 36",
    18: "același motiv ca la rândul 16: un fond n-are EBITDA",
    19: "„profitul din exploatare” al unui fond e tot schimbarea prețurilor; datoria se judecă la rândul 20",
    21: "bilanțul unui fond nu se împarte în „curent” și „pe termen lung”; cât din avere e în bani e informație, "
        "fără puncte",
    22: "scorul Altman e construit pe capitalul de lucru al unei firme care produce",
    26: "„numerarul liber” al unui fond cuprinde cumpărările și vânzările de acțiuni; să dea acționarilor banii dintr-o "
        "vânzare e chiar rostul lui; distribuția plătită cu împrumut e la rândul 30",
    29: "un fond n-are vânzări, deci nici marjă; echivalentul e cât îl costă administrarea, rândul 37",
}
# De unde vine cifra rândurilor cu altă definiție la un fond (grila de pe „Analize”, „La fonduri”); numele standard
# al rândului 28, schimbat odată cu definiția.
SURSA_FOND = {
    2: (DIN_DOCUMENTE, "dividendele și dobânzile încasate, din rapoartele fondului"),
    12: (DIN_DOCUMENTE, "planurile anunțate și hotărârile AGA ale fondului"),
    25: (DIN_DATE, "dividendele, bvb.ro; restituirile de capital, din hotărârile AGA; Fidelis-ul de referință"),
    27: (DIN_DATE, "dividendele, „Info dividend” bvb.ro; restituirile de capital, din hotărârile AGA"),
    28: (DIN_DOCUMENTE, "VUAN-ul din rapoartele lunare ale fondului, cu distribuțiile; Fidelis-ul de referință"),
    30: (DIN_DOCUMENTE, "hotărârile AGA despre distribuții și datoriile fondului"),
}
STANDARD_FOND = {28: "NAV total return față de randamentul fără risc"}
COST_MEDIU, COST_MARE = 1.32, 2.3   # % pe an: ESMA, Costs and Performance… 2025 (3.03.2026), p. 12 (MR-CP.4) și p. 30


def preturi(simbol: str) -> list:
    """[(AAAA-LL-ZZ, prețul de închidere neajustat, ca VUAN-ul)], în ordine; [] fără istoric.

    Zilele de dinainte de o redenumire (SIF2 → EVER, 29.03.2021; `istoric_actiuni.uneste`) au numai închiderea
    ajustată (split-uri și consolidări, fără dividende): prețul lor e ea, adusă la prima zi neajustată (× închiderea /
    închiderea ajustată din ziua aceea; la EVER, × 1). Fișa EVER (2.12.2026): ajustata e chiar prețul scris de fond în
    rapoartele VAN, în toate cele 104 luni din 120 în care raportul îl dă."""
    from mymoneylab import istoric_actiuni
    try:
        zile = istoric_actiuni.citeste(simbol)
    except OSError:
        return []
    prima = next((z for z in zile if z.inchidere is not None), None)
    f = float(prima.inchidere) / float(prima.inchidere_ajustata) if prima and prima.inchidere_ajustata else None
    return [(z.data.isoformat(), float(z.inchidere)) if z.inchidere is not None
            else (z.data.isoformat(), round(float(z.inchidere_ajustata) * f, 4))
            for z in zile
            if z.inchidere is not None   # după prima zi neajustată, o zi fără tranzacții n-are preț
            or (f and z.inchidere_ajustata and z.data < prima.data)]


def pret_la(pp: list, zi: str) -> float | None:
    """Prețul din `preturi` în ultima zi de bursă la sau înaintea lui `zi` (AAAA-LL-ZZ, sau AAAA-LL pentru ultima zi
    a lunii); None înainte de prima zi."""
    import bisect
    k = bisect.bisect_right([z[:len(zi)] for z, _ in pp], zi)
    return pp[k - 1][1] if k else None


def _bet_tr_pe_an(de_la: str, pana: str) -> float:
    """Randamentul BET-TR pe an (compus) între două zile (AAAA-LL-ZZ), la ultima zi a indicelui la sau înaintea lor."""
    from datetime import date as _d
    from mymoneylab import istoria_firmei
    pz = istoria_firmei.piata()
    a, b = _d.fromisoformat(de_la), _d.fromisoformat(pana)
    x, y = istoria_firmei._la(pz, a), istoria_firmei._la(pz, b)
    return ((y / x) ** (365.25 / (b - a).days) - 1) * 100


def _distributii_25(simbol: str, i: Intrari, pret: float, r25: dict, plati: list | None = None) -> dict:
    """Rândul 25 la un fond (cifra, punctul, sursa): tot ce s-a plătit pe acțiune cu ziua ex în cele 12 luni de până la
    ziua ediției (dividende, din „Info dividend” bvb.ro, `dividende_bvb`), la prețul zilei. bvb.ro nu dă randamentul
    la FP (fișa FP, 25.11.2026: câmpul gol, pe care `la_zi` l-ar fi citit „niciun dividend”, adică −2)."""
    from datetime import date as _d, timedelta
    from mymoneylab import dividende_bvb
    if plati is None:
        try:
            plati = json.loads(dividende_bvb.FISIER.read_text(encoding="utf-8")).get("plati", [])
        except (OSError, ValueError):
            plati = []
    zi = _d.fromisoformat(i.zi)
    de_la = zi.replace(year=zi.year - 1) if (zi.month, zi.day) != (2, 29) else zi - timedelta(days=365)
    ale = sorted((x["data_ex"], float(x["dividend"])) for x in plati
                 if x.get("simbol") == simbol and de_la < _d.fromisoformat(x["data_ex"]) <= zi)
    brut = sum(s for _, s in ale)
    dy = brut / pret * 100
    cota = cota_impozit(i.zi)
    net = dy * (1 - cota)
    platite = " + ".join(f"{_n(s, 4)} (ex {_zi_ro(z)})" for z, s in ale) or "nimic"
    return {"cifra": f"{platite} lei pe acțiune în 12 luni / prețul {_n(pret, 4)} = {_n(dy)}% brut × {_n(1 - cota, 2)} "
                     f"(impozitul pe dividende, {_n(cota * 100, 0)}%) = {_n(net)}% / {_n(i.titluri)}% = "
                     f"{_n(net / i.titluri)}",
            "punct": mare_e_bine(net / i.titluri, plus=(1, 1.25), minus=(0.5, 0.25)),
            "sursa": f"plățile cu ziua ex de la {_zi_ro(de_la.isoformat())} la {_zi_ro(i.zi)}, „Info dividend” bvb.ro "
                     f"(dividende.json); prețul zilei, din date; {i.titluri_ce}"
                     + (f"; {r25['sursa']}" if r25.get("sursa") else "")}


def fonduri() -> set:
    """Simbolurile fondurilor BET-FI cunoscute: cele cu fișă (familia „fond”) și vecinii lor din rândul 36 (coloanele
    fondurilor, aprobate de autor pe 1.12.2026, un document de lucru privat)."""
    ff = {s for s, c in CIFRE.items() if c.get("familia") == FOND}
    return ff | {v for s in ff for v in CIFRE[s].get("randuri", {}).get("36", {}).get("vecini", {})}


def vuan(simbol: str) -> tuple | None:
    """(VUAN-ul, ziua lui ZZ.LL.AAAA, de unde) pe un fond: din fișierul lui (rândul 36) sau, fără fișă, din vecinii
    rândului 36 ai unui fond cu fișă (cel mai nou); None dacă nu e citit."""
    s = simbol.upper()
    r36 = CIFRE.get(s, {}).get("randuri", {}).get("36", {})
    if "vuan" in r36:
        return r36["vuan"], r36["zi_vuan"], f"raportul lunar al fondului (rândul 36 al scorului, fișa {s})"
    zi = lambda x: x["zi"][6:] + x["zi"][3:5] + x["zi"][:2]
    vv = [(x, f) for f, c in CIFRE.items() if c.get("familia") == FOND
          for x in [c.get("randuri", {}).get("36", {}).get("vecini", {}).get(s)] if x and "vuan" in x]
    if not vv:
        return None
    x, f = max(vv, key=lambda t: zi(t[0]))
    return x["vuan"], x["zi"], f"raportul lunar al fondului, citit odată cu fișa {f} (rândul 36, vecinii)"


def distribuit_12(simbol: str, zi: str, plati: list | None = None) -> tuple:
    """(suma brută pe acțiune, [(ziua ex, suma)]) plătită cu ziua ex în cele 12 luni de până la `zi` (AAAA-LL-ZZ):
    dividende și restituiri de capital, ca la rândul 25 al fondului (`_distributii_25`)."""
    from datetime import date as _d, timedelta
    from mymoneylab import dividende_bvb
    if plati is None:
        try:
            plati = json.loads(dividende_bvb.FISIER.read_text(encoding="utf-8")).get("plati", [])
        except (OSError, ValueError):
            plati = []
    z = _d.fromisoformat(zi)
    de_la = z.replace(year=z.year - 1) if (z.month, z.day) != (2, 29) else z - timedelta(days=365)
    ale = sorted((x["data_ex"], float(x["dividend"])) for x in plati
                 if x.get("simbol") == simbol.upper() and de_la < _d.fromisoformat(x["data_ex"]) <= z)
    return sum(s for _, s in ale), ale


def istorie_pvuan(r36: dict, pp: list) -> list:
    """P/VUAN pe fiecare lună din `vuan_lunar` (rândul 36): prețul de la sfârșitul lunii / VUAN-ul ei (cu distribuția
    adăugată înapoi în lunile `cu_distributia`, metoda FP); numai lunile cu preț."""
    adaos = r36.get("cu_distributia", {})
    return [p / (v + adaos.get(luna, 0)) for luna, v in sorted(r36.get("vuan_lunar", {}).items())
            for p in [pret_la(pp, luna)] if p is not None]


def mediana_pvuan(simbol: str) -> tuple | None:
    """(mediana P/VUAN pe 10 ani, câte luni, prima lună, ultima lună), aceeași cifră ca în rândul 36 (locul în grup pe
    BET-FI, `loc_grup.fond`); None fără istoria VUAN-ului sau fără prețuri."""
    r36 = CIFRE.get(simbol.upper(), {}).get("randuri", {}).get("36", {})
    if not r36.get("vuan_lunar"):
        return None
    ist = istorie_pvuan(r36, preturi(simbol.upper()))
    if not ist:
        return None
    return mediana(ist), len(ist), min(r36["vuan_lunar"]), max(r36["vuan_lunar"])


def cifre_fond(simbol: str) -> dict:
    """Cifrele coloanelor fondului din linia standard, fără preț (prețul îl pune linia): `vuan` (VUAN, zi, sursa),
    `vuan_12` (randamentul pe 12 luni, %, perioada, sursa), `vuan_5` (pe an, %, BET-TR pe an, perioada, sursa), `cost`
    (%, perioada, sursa). Ce nu e citit lipsește."""
    s = simbol.upper()
    rd = CIFRE.get(s, {}).get("randuri", {})
    c: dict = {}
    v = vuan(s)
    if v is not None:
        c["vuan"] = v
    r28, r37, r38 = rd.get("28", {}), rd.get("37", {}), rd.get("38", {})
    if "vuan" in r28:
        c["vuan_12"] = (r28["vuan"], r28.get("perioada", ""), r28.get("sursa", ""))
    if "randament" in r38:
        try:
            bet = _bet_tr_pe_an(r38["de_la"], r38["pana"])
        except (OSError, ValueError, KeyError, ZeroDivisionError):
            bet = None
        c["vuan_5"] = (r38["randament"], bet, f"{_zi_ro(r38['de_la'])} – {_zi_ro(r38['pana'])}", r38.get("sursa", ""))
    if {"cheltuieli", "activ_net"} <= set(r37):
        c["cost"] = (r37["cheltuieli"] / r37["activ_net"] * 100, r37.get("ce", ""), r37.get("sursa", ""))
    m = mediana_pvuan(s)                # din prețurile trecute, nu din prețul de azi: pentru locul în grup (BET-FI)
    if m is not None:
        c["mediana_pvuan"] = m
    return c


def reguli_fond(rr: tuple) -> tuple:
    """Rândurile la un fond, numai cu regulile, ponderile și motivele (grila de pe „Analize”): din rândurile oricărei
    firme, fără cifre; rândurile 28 și 36–38 ies necitite."""
    return _la_fond(rr, {"randuri": {}}, None, {})


def _la_fond(rr: tuple, c: dict, i: Intrari, motiv: dict) -> tuple:
    """Rândurile unui fond, din cele 32: „nu se aplică” pe `NU_SE_APLICA_FOND`; 2, 12, 25, 27, 28 și 30 cu definiția
    fondului; apoi rândurile 36–38, din fișierul fondului (lipsă: necitit, cu motivul)."""
    from dataclasses import replace
    rd = {int(k): v for k, v in c["randuri"].items()}
    nec = lambda n, sect, ce, regula, pondere: Rand(n, sect, ce, regula, pondere,
                                                   f"necitit: {motiv.get(n, NECITIT)}", 0, SURSA[n][1], necitit=True)
    pc = lambda x: _n(x, 2) + "%"
    ce28 = ("randamentul VUAN-ului pe 12 luni (creșterea lui plus ce s-a plătit acționarilor pe acțiune) față de "
            "randamentul Fidelis-ului de referință")
    reg28 = "peste cu cel puțin 5 puncte: +2; peste cu cel puțin 2: +1; sub: −1; sub cu cel puțin 3 puncte: −2"
    rez = []
    for r in rr:
        if r.nr in NU_SE_APLICA_FOND:
            r = replace(r, cifra=f"nu se aplică la un fond: {NU_SE_APLICA_FOND[r.nr]}", punct=0, necitit=False,
                        nu_se_aplica=True)
        elif r.nr == 2:
            r = replace(r, ce="creșterea venitului care se repetă pe 12 luni (dividendele și dobânzile încasate, fără "
                              "câștigurile din vânzări și din reevaluări), față de inflație")
        elif r.nr == 12:
            r = replace(r, ce="cum își ține fondul planurile: cel mai mare plan anunțat în ultimii 10 ani (o vânzare "
                              "din portofoliu, o listare, o distribuție specială)",
                        regula="făcut la termenul și la valoarea anunțate: +1; cu cel puțin 2 ani întârziere sau "
                               "abandonat: −1; altfel 0")
        elif r.nr == 25:
            r = replace(r, ce="randamentul distribuțiilor (dividende și restituiri de capital), net de impozit, / "
                              "randamentul Fidelis-ului de referință (fără impozit)")
            pret25 = pret_la(preturi(c["simbol"]), i.zi) if i is not None and c.get("simbol") else None
            if pret25:
                r = replace(r, **_distributii_25(c["simbol"], i, pret25, rd.get(25, {})))
        elif r.nr == 27:
            r = replace(r, ce="creșterea distribuțiilor (dividende și restituiri de capital)")
        elif r.nr == 28:
            r28 = rd.get(28, {})
            if "vuan" not in r28:      # ROE-ul din profit nu e definiția fondului: fără randamentul VUAN, necitit
                r = nec(28, "F", ce28, reg28, 2)
            else:
                d = r28["vuan"] - i.titluri
                r = replace(r, ce=ce28, regula=reg28,
                            cifra=f"{_pc(r28['vuan'], 2)} pe 12 luni ({r28['perioada']}), față de {_n(i.titluri)}%: "
                                  f"{_pc(d, 2)[:-1]} puncte",
                            punct=mare_e_bine(d, plus=(2, 5), minus=(0, -3 + 1e-9)), sursa=r28.get("sursa", ""),
                            necitit=False)
        elif r.nr == 30:
            r = replace(r, regula="în ultimii 2 ani, o distribuție plătită cu bani împrumutați: −1; altfel 0")
        rez.append(r)
    # 36. Discountul față de VUAN (secțiunea C)
    ce36 = ("discountul: prețul acțiunii / VUAN (P/VUAN), față de mediana proprie pe 10 ani și față de celelalte "
            "fonduri din BET-FI")
    reg36 = ("P/VUAN / mediana lui pe 10 ani: ≤ 0,6 ×: +2; ≤ 0,8 ×: +1; ≥ 1,5 ×: −1; ≥ 2 ×: −2; plus, față de media "
             "celorlalte fonduri: cu cel puțin 15% sub: +1; cu cel puțin 15% peste: −1")
    r36 = rd.get(36, {})
    pp = preturi(c["simbol"]) if "vuan" in r36 else []
    pret = pret_la(pp, i.zi) if pp else None
    if pret is None:
        rez.append(nec(36, "C", ce36, reg36, 3))
    else:
        pv = pret / r36["vuan"]
        # lunile cu VUAN-ul deja fără distribuție și prețul încă cu ea (`cu_distributia`: luna → suma pe acțiune,
        # adăugată la VUAN, ca prețul și VUAN-ul să fie de aceeași parte a distribuției; metoda FP, fișa FP)
        adaos = r36.get("cu_distributia", {})
        istorie = istorie_pvuan(r36, pp)
        vec = [(s, p / x["vuan"]) for s, x in sorted(r36.get("vecini", {}).items())
               for p in [pret_la(preturi(s), i.zi)] if p is not None]
        cifra = (f"P/VUAN {_n(pret, 4)} / {_n(r36['vuan'], 4)} (VUAN la {r36['zi_vuan']}) = {_n(pv)}, discount "
                 f"{_n((1 - pv) * 100, 1)}%")
        p1 = p2 = 0
        pondere = 3
        if istorie:
            med = mediana(istorie)
            p1 = mic_e_bine(pv / med, plus=(0.6, 0.8), minus=(1.5 - 1e-9, 2 - 1e-9))
            cifra += (f"; față de mediana {_n(med)} ({len(istorie)} de luni, {min(r36['vuan_lunar'])}–"
                      f"{max(r36['vuan_lunar'])}"
                      + "".join(f"; {l[5:]}.{l[:4]} cu distribuția de {_n(s, 4)} adăugată la VUAN"
                                for l, s in sorted(adaos.items())) + f"): {_n(pv / med)} ×")
        else:
            pondere -= 2
            cifra += "; mediana pe 10 ani, necitită (istoria VUAN-ului lipsește)"
        if vec:
            media = sum(x for _, x in vec) / len(vec)
            fata = (pv / media - 1) * 100
            p2 = mic_e_bine(fata, plus=(-15,), minus=(15,))
            cifra += ("; față de media " + " și ".join(f"{s} ({_n(x)})" for s, x in vec)
                      + f", {_n(media)}: {_pc(fata)}")
        else:
            pondere -= 1
            cifra += "; celelalte fonduri, necitite"
        rez.append(Rand(36, "C", ce36, reg36, pondere, cifra, p1 + p2, r36.get("sursa", "")))
    # 37. Cât costă fondul pe an (secțiunea F)
    ce37 = "cât costă fondul pe an: cheltuielile de funcționare pe 12 luni / activul net mediu"
    reg37 = (f"sub {_n(COST_MEDIU)}%: +1; peste {_n(COST_MARE, 1)}%: −1; altfel 0 (cu toate comisioanele "
             "administratorului)")
    r37 = rd.get(37, {})
    if not {"cheltuieli", "activ_net"} <= set(r37):
        rez.append(nec(37, "F", ce37, reg37, 1))
    else:
        cost = r37["cheltuieli"] / r37["activ_net"] * 100
        rez.append(Rand(37, "F", ce37, reg37, 1,
                        f"{_n(r37['cheltuieli'], 1)} / {_n(r37['activ_net'], 1)} mil. = {pc(cost)}"
                        + (f"; comisionul de bază singur, {pc(r37['baza'] / r37['activ_net'] * 100)} (fără puncte)"
                           if "baza" in r37 else "") + (f" ({r37['ce']})" if r37.get("ce") else ""),
                        mic_e_bine(cost, plus=(COST_MEDIU - 1e-9,), minus=(COST_MARE,)), r37.get("sursa", ""),
                        doar_acum=True))
    # 38. Averea pe acțiune față de bursă, pe 5 ani (secțiunea A)
    ce38 = "randamentul VUAN-ului pe 5 ani, pe an (cu distribuțiile), față de BET-TR pe aceeași perioadă"
    reg38 = "peste BET-TR: +1; sub: −1"
    r38 = rd.get(38, {})
    if "randament" not in r38:
        rez.append(nec(38, "A", ce38, reg38, 1))
    else:
        bet = _bet_tr_pe_an(r38["de_la"], r38["pana"])
        d = r38["randament"] - bet
        rez.append(Rand(38, "A", ce38, reg38, 1,
                        f"{_pc(r38['randament'], 2)} pe an ({_zi_ro(r38['de_la'])} – {_zi_ro(r38['pana'])}), față de "
                        f"BET-TR {_pc(bet, 2)}: {_pc(d, 2)[:-1]} puncte",
                        1 if d > 0 else -1 if d < 0 else 0, r38.get("sursa", ""), doar_acum=True))
    return tuple(rez)


def _cu_conducerea(c: dict, i: Intrari) -> dict:
    """Rândul 32 din date (etapa G, pasul 2; planul C1, `docs/Jurnal-forecast.md`): notificările conducerii publicate în
    cele 12 luni de dinaintea zilei ediției (`conducerea_c1.rand_32`), în locul cifrei scrise de mână; firma fără listă
    citită își păstrează rândul din fișier."""
    from datetime import date as _date
    from mymoneylab import conducerea_c1
    r = conducerea_c1.rand_32(c.get("simbol", ""), _date.fromisoformat(i.zi)) if c.get("simbol") else None
    if r is None:
        return c
    nec = {k: v for k, v in c.get("necitite", {}).items() if k != "32"}
    return {**c, "randuri": {**c.get("randuri", {}), "32": r}, "necitite": nec}


def _toate(c: dict, i: Intrari) -> tuple:
    rd = {int(k): v for k, v in c["randuri"].items()}
    per = c["perioade"]
    zi = _ultima(per)
    zc = _zi_crestere(c, per)                  # rândurile 1, 2, 29; ROE-ul (28) rămâne pe `zi`
    zi_ant = _an_inainte(zc)
    mil = lambda x: _n(x / 1e6, 1)
    p12 = _douasprezece(per, zi, "profit")[0]
    p12c, p_an, p_per, p_per_ant = _douasprezece(per, zc, "profit")
    p12_ant, p_an_ant, _, p_per_ant2 = _douasprezece(per, zi_ant, "profit")
    nn = _numere(c, i, la_banca=False)
    cr_profit = nn["crestere_profit"]
    v12, v12_ant = _douasprezece(per, zc, "venit")[0], _douasprezece(per, zi_ant, "venit")[0]
    cr_venit = crestere_pct(v12, v12_ant)
    e12, e12_ant = _douasprezece(per, zc, "exploatare")[0], _douasprezece(per, zi_ant, "exploatare")[0]
    marja, marja_ant = e12 / v12 * 100, e12_ant / v12_ant * 100
    z, zcr, z_ant = _zi_ro(zi), _zi_ro(zc), _zi_ro(zi_ant)
    # de ce nu la ultima perioadă (`crestere_la`), scris pe fiecare din cele trei rânduri
    de_ce = f"; {c['crestere_la']['de_ce']}" if zc != zi else ""
    anual = per[zc]["luni"] == 12              # la sfârșit de an, cele 12 luni sunt anul însuși: fără calcul
    # fără „+ −” și „− −” (fișa RRC, 21.11.2026: perioadele cu pierdere): semnul termenului intră în operator
    termen = lambda x, plus: f" {'+' if (x >= 0) == plus else '−'} {mil(abs(x))}"
    calc = lambda a, b, c_: "" if anual else f" ({mil(a)}{termen(b, True)}{termen(c_, False)})"
    capitaluri = c["capitaluri"]["lei"]
    r3, r4, r8, r9, r11 = rd[3], rd[4], rd[8], rd[9], rd.get(11)
    fara_bani = r3["fara_bani"] / r3["inainte_de_impozit"] * 100
    peste_1 = sum(x >= 1 for x in r4["valori"])
    sub_1 = len(r4["valori"]) - peste_1
    cr_buget = crestere_pct(r8["buget"], r8["buget_anterior"])
    k = min(r9["realizat_pe_bugetat"])
    anticipat = r8["buget"] * k
    cr_anticipat = crestere_pct(anticipat, r9["realizat_anterior"])
    ep = nn["ep"]
    r14, r15, r16 = rd[14], rd[15], rd[16]
    if "istoric" in c:
        ist = istoric(c)
        ani_ist = f"{ist[0][0]}–{ist[-1][0]}"
        cu_profit = [x[1] for x in ist if x[1] > 0]     # P/E-ul unui an cu pierdere nu există (fișa RRC, 21.11.2026)
        r14 = {**r14, "valori": cu_profit, "ani": ani_ist + (
            f", {len(cu_profit)} ani cu profit din {len(ist)}" if len(cu_profit) < len(ist) else "")}
        r15 = {**r15, "valori": [x[2] for x in ist], "ani": ani_ist}
    med_pe, med_pb = mediana(r14["valori"]), nn["mediana_pbv"]
    pe_ani = lambda r, z: (f"; pe ani: {' · '.join(_n(x, z) for x in r['valori'])}" if "istoric" in c else "")
    r26 = rd[26]
    if "numerar_liber" in r26:
        net = numerar_liber_net(r26)
        total_fcf = sum(x for _, _, x in net.values())
        bine_26 = (True if r26["dividende_platite"] <= total_fcf else
                   False if total_fcf < 0 and r26["dividende_platite"] > 0 else None)
        cifra_26 = (f"{_numerar_pe_ani(r26)}; pe {min(net)}–{max(net)}, {_n(total_fcf, 1)} mil.; "
                    f"dividende {_n(r26['dividende_platite'], 1)} mil. plătite")
    else:
        bine_26, cifra_26 = r26["bine"], r26["cifra"]
    r30 = rd[30]
    if "numerar_liber" in r30:                 # −1 dacă, într-unul din anii cu dividend, rămâne negativ (semnul)
        bine_30 = all(x >= 0 for _, _, x in numerar_liber_net(r30).values())
        cifra_30 = f"{r30['cifra']}; {_numerar_pe_ani(r30)} mil."
    else:
        bine_30, cifra_30 = r30["bine"], r30["cifra"]
    sector = sum(pe for _, pe in i.vecini) / len(i.vecini)
    fata_sector = (i.pe_17 / sector - 1) * 100
    div = {int(a): v for a, v in rd[27]["dividende"].items()}
    ultimul = max(div)
    div_med = sum(div[a] for a in range(ultimul - 3, ultimul)) / 3
    cr_div = crestere_pct(div[ultimul], div_med)
    roe, ev_ebitda, datoria_ebitda = nn["roe"], nn["ev_ebitda"], nn["datorii_ebitda"]
    cota = cota_impozit(i.zi)
    dy_net = i.dy * (1 - cota)
    val = lambda n: rd[n]["valoare"]
    cifra_val = lambda n: f'{_n(val(n))} ({rd[n]["ce"]})'
    src = lambda n: rd[n]["sursa"]
    if r11 and not r11.get("nu_se_aplica"):
        real_reg = r11["crestere"] - i.inflatia
        cifra_11 = (f"{r11['ce']}: {_pc(r11['crestere'])}, față de inflația {_n(i.inflatia, 1)}% ({i.inflatia_an}): "
                    f"{_pc(real_reg)[:-1]} puncte" + (f"; {r11['dupa']}" if r11.get("dupa") else ""))
        punct_11 = mare_e_bine(real_reg, plus=(0, 5), minus=(0, -5))
    else:
        cifra_11, punct_11 = "nu e firmă reglementată: rândul nu se aplică", 0
    return (
        # A. Profitul
        Rand(1, "A", "creșterea profitului pe 12 luni, față de cel de acum un an",
             "treptele de creștere: ≥ +5%: +1; ≥ +10%: +2; ≥ +20%: +3; în jos la fel, cu minus", 3,
             f"{mil(p12c)} mil. pe 12 luni la {zcr}{calc(p_an, p_per, p_per_ant)}, față de "
             f"{mil(p12_ant)} la {z_ant}{calc(p_an_ant, p_per_ant, p_per_ant2)}: {_pc(cr_profit)}{de_ce}",
             crestere(cr_profit, 3), c["sursa_perioade"]),
        Rand(2, "A", "creșterea veniturilor pe 12 luni, față de inflație",
             "peste inflație cu cel puțin 5 puncte: +1; sub inflație: −1; altfel 0", 1,
             f"{mil(v12)} mil. față de {mil(v12_ant)}: {_pc(cr_venit)}, față de inflația {_n(i.inflatia, 1)}% "
             f"({i.inflatia_an}){de_ce}", mare_e_bine(cr_venit - i.inflatia, plus=(5,), minus=(0,)), src(2)),
        Rand(3, "A", "cât din profit nu vine cu bani încasați (din profitul înainte de impozit)",
             "sub 5%: +2; 5–10%: +1; 10–20%: 0; 20–30%: −1; de la 30% în sus: −2", 2,
             f"{_n(r3['fara_bani'], 1)} / {_n(r3['inainte_de_impozit'], 1)} mil. = {_n(fara_bani, 1)}% ({r3['ce']})",
             mic_e_bine(fara_bani, plus=(5, 10), minus=(20, 30 - 1e-9)), src(3)),
        Rand(4, "A", "calitatea profitului (banii din activitate / profitul)",
             "cel puțin 1 în cel puțin 4 din ultimii 5 ani: +1; sub 1 în cel puțin 3: −1", 1,
             "; ".join(_n(x) for x in r4["valori"]) + f" ({r4['ani']}): {peste_1} din {len(r4['valori'])} peste 1",
             1 if peste_1 >= 4 else -1 if sub_1 >= 3 else 0, src(4)),
        Rand(5, "A", "scorul Piotroski (sănătatea firmei, 0–9)", "8–9: +2; 7: +1; 4–6: 0; 3: −1; 0–2: −2", 2,
             f"{val(5)} din 9 ({rd[5]['an']})", mare_e_bine(val(5), plus=(7, 8), minus=(4, 3)), src(5)),
        Rand(6, "A", "scorul Beneish (semnalul de profit „cosmetizat”)", "peste −1,78: −1; altfel 0", 1,
             f"{_n(val(6))} ({rd[6]['an']})", -1 if val(6) > -1.78 else 0, src(6)),
        Rand(7, "A", "auditorul",
             "opinie cu rezerve ori contrară, sau situații retratate în ultimii 3 ani: −1; altfel 0", 1,
             rd[7]["cifra"], 0 if rd[7]["bine"] else -1, src(7), doar_acum=True),
        # B. Privirea înainte
        Rand(8, "B", "profitul bugetat pe anul acesta, față de bugetul de anul trecut (prudența e aceeași în "
             "amândouă)", "≥ +10%: +1; ≥ +20%: +2; în jos la fel, cu minus", 2,
             f"{mil(r8['buget'])} față de {mil(r8['buget_anterior'])} mil.: {_pc(cr_buget)}", crestere(cr_buget, 2),
             src(8)),
        Rand(9, "B", "profitul anticipat corectat (bugetul × cel mai mic raport realizat / bugetat din ultimii 5 ani), "
             "față de profitul realizat anul trecut; amândouă ale companiei singure",
             "treptele de creștere: ≥ +5%: +1; ≥ +10%: +2; ≥ +20%: +3; în jos la fel, cu minus", 3,
             f"{mil(r8['buget'])} × {_n(k, 2)} = {mil(anticipat)} mil., față de {mil(r9['realizat_anterior'])} pe "
             f"{int(r9['ani'][-4:])}: {_pc(cr_anticipat)}", crestere(cr_anticipat, 3), src(9)),
        Rand(10, "B", "prognoza publică a unei agenții de rating sau a analiștilor",
             "profitul sau EBITDA în creștere și numerarul liber pozitiv: +2; numerarul liber negativ sau profitul "
             "în scădere: −2; amestecat: 0", 2, rd[10]["cifra"], da_nu(rd[10]["bine"], 2), src(10), doar_acum=True),
        Rand(11, "B", "venitul aprobat de autoritate pe perioada următoare (numai firmele reglementate)",
             "peste inflație cu cel puțin 5 puncte: +2; peste inflație: +1; sub inflație: −1; sub cu cel puțin 5 "
             "puncte: −2", 2, cifra_11, punct_11, src(11) if r11 else "", doar_acum=True),
        Rand(12, "B", "cum își ține firma planurile: cel mai mare proiect din ultimii 10 ani",
             "cost cu cel puțin 25% peste plan sau cel puțin 2 ani întârziere: −1; în buget și la timp: +1", 1,
             rd[12]["cifra"], da_nu(rd[12]["bine"], 1), src(12), doar_acum=True),
        # C. Prețul
        Rand(13, "C", "E/P (profitul la 100 de lei plătiți pe acțiune) / randamentul Fidelis-ului de "
             "referință", "≥ 1,25: +3; ≥ 1: +2; ≥ 0,85: +1; 0,65–0,85: 0; sub 0,65: −1; sub 0,5: −2; sub 0,35: −3", 3,
             f"100 / {_n(i.pe)} = {_n(ep)}% / {_n(i.titluri)}% ({i.titluri_ce}) = {_n(ep / i.titluri)}",
             mare_e_bine(ep / i.titluri, plus=(0.85, 1, 1.25), minus=(0.65, 0.5, 0.35)), f"{i.pe_ce}; {src(13)}"),
        Rand(14, "C", "P/E față de mediana proprie pe 10 ani",
             "≤ 0,6 × mediana: +2; ≤ 0,8 ×: +1; ≥ 1,5 ×: −1; ≥ 2 ×: −2", 2,
             f"{_n(i.pe)} / {_n(med_pe)} (mediana {r14['ani']}"
             + (f", {r14['baza']}" if r14.get("baza") else "") + f"{pe_ani(r14, 1)}) = {_n(i.pe / med_pe)} ×",
             mic_e_bine(i.pe / med_pe, plus=(0.6, 0.8), minus=(1.5 - 1e-9, 2 - 1e-9)), src(14)),
        Rand(15, "C", "P/BV față de mediana proprie pe 10 ani", "sub 0,8 × mediana: +1; peste 1,5 ×: −1", 1,
             f"{_n(i.pbv)} / {_n(med_pb)} (mediana {r15['ani']}"
             + (f", {r15['baza']}" if r15.get("baza") else "") + f"{pe_ani(r15, 2)}) = {_n(i.pbv / med_pb)} ×",
             mic_e_bine(i.pbv / med_pb, plus=(0.8,), minus=(1.5,)), src(15)),
        Rand(16, "C", "EV/EBITDA (prețul întregii firme, cu datoria, față de profitul operațional)",
             "sub 6: +1; peste 12: −1", 1,
             f"({_n(i.cap, 1)} capitalizarea {_datorii_nete(r16['datorii_nete'])} + "
             f"{_n(r16['minoritari'], 1)} interesele fără control) / {_n(r16['ebitda_12'], 1)} EBITDA pe 12 luni = "
             f"{_n(ev_ebitda)}", mic_e_bine(ev_ebitda, plus=(6,), minus=(12,)), f"{i.cap_ce}; {src(16)}"),
        Rand(17, "C", "P/E față de firmele din același sector de la BVB (aceeași sursă: P/E ca pe prima pagină)",
             "cu cel puțin 15% sub media lor: +1; cu cel puțin 15% peste: −1", 1,
             f"{_n(i.pe_17)}, față de media "
             + " și ".join(f"{s} ({_n(pe)})" for s, pe in i.vecini) + f", {_n(sector)}: {_pc(fata_sector)}",
             mic_e_bine(fata_sector, plus=(-15,), minus=(15,)), f"{i.vecini_ce}; {src(17)}"),
        # D. Datoriile
        Rand(18, "D", "datoriile nete / EBITDA (în câți ani de profit operațional s-ar plăti datoria)",
             "sub 1: +2; sub 1,5: +1; 1,5–3,5: 0; peste 3,5: −1; peste 5: −2", 2,
             f"{_n(datoria_ebitda)} ({rd[18]['zi']})",
             mic_e_bine(datoria_ebitda, plus=(1 - 1e-9, 1.5 - 1e-9), minus=(3.5, 5)), src(18)),
        Rand(19, "D", "acoperirea dobânzilor (profitul din exploatare / dobânzile plătite)", "≥ 5: +1; sub 2: −1",
             1, cifra_val(19), mare_e_bine(val(19), plus=(5,), minus=(2,)), src(19)),
        Rand(20, "D", "gradul de îndatorare (datoriile / capitalurile proprii)", "sub 0,5: +1; peste 1,5: −1", 1,
             cifra_val(20), mic_e_bine(val(20), plus=(0.5 - 1e-9,), minus=(1.5,)), src(20)),
        Rand(21, "D", "lichiditatea curentă (ce se încasează într-un an / ce se plătește într-un an)",
             "≥ 1,5: +1; sub 1: −1", 1, cifra_val(21), mare_e_bine(val(21), plus=(1.5,), minus=(1,)), src(21)),
        Rand(22, "D", "scorul Altman Z″ (riscul de faliment)", "peste 2,6: +1; sub 1,1: −1", 1, cifra_val(22),
             mare_e_bine(val(22), plus=(2.6 + 1e-9,), minus=(1.1,)), src(22)),
        Rand(23, "D", "ratingul firmei, dacă are",
             "urcat sau perspectivă pozitivă în ultimul an: +2; coborât sau perspectivă negativă: −2; altfel 0", 2,
             rd[23]["cifra"], da_nu(rd[23]["bine"], 2), src(23), doar_acum=True),
        Rand(24, "D", "datoria în valută, fără acoperire", "peste 40% din credite: −1; altfel 0", 1,
             rd[24]["cifra"], -1 if val(24) > 40 else 0, src(24)),
        # E. Dividendele
        Rand(25, "E", "randamentul dividendului, net de impozit, / randamentul Fidelis-ului de referință (fără impozit)",
             "≥ 1,25: +2; ≥ 1: +1; 0,5–1: 0; sub 0,5: −1; sub 0,25: −2", 2,
             f"{_n(i.dy)}% brut × {_n(1 - cota, 2)} (impozitul pe dividende, {_n(cota * 100, 0)}%) = {_n(dy_net)}% / "
             f"{_n(i.titluri)}% = {_n(dy_net / i.titluri)}",
             mare_e_bine(dy_net / i.titluri, plus=(1, 1.25), minus=(0.5, 0.25)), f"{i.dy_ce}; {src(25)}"),
        Rand(26, "E", "dividendul plătit din banii firmei sau din credite",
             "dividendele pe 3 ani ≤ numerarul liber pe 3 ani (după banii puși în filiale și asociați): +2; plătite cu "
             "numerar liber negativ: −2", 2,
             cifra_26, da_nu(bine_26, 2), src(26)),
        Rand(27, "E", "creșterea dividendului", "pe ultimul an față de media celor 3 dinainte: ≥ +10%: +1; "
             "≤ −10%: −1", 1,
             f"{_n(div[ultimul], 1)} față de {_n(div_med, 1)} mil. ({ultimul - 3}–{ultimul - 1}): {_pc(cr_div, 2)}",
             crestere(cr_div, 1), src(27)),
        # F. Rentabilitatea
        Rand(28, "F", "ROE (profitul la 100 de lei ai acționarilor) față de randamentul Fidelis-ului de "
             "referință", "peste cu cel puțin 5 puncte: +2; peste cu cel puțin 2: +1; sub: −1; sub cu cel puțin "
             "3 puncte: −2", 2,
             f"{mil(p12)} / {mil(capitaluri)} = {_n(roe)}% pe 12 luni la {z}, față de {_n(i.titluri)}%: "
             f"{_pc(roe - i.titluri, 2)[:-1]} puncte",
             mare_e_bine(roe - i.titluri, plus=(2, 5), minus=(0, -3 + 1e-9)), src(28)),
        Rand(29, "F", "marja din exploatare, pe 12 luni, față de acum un an",
             "crește cu cel puțin 2 puncte: +1; scade cu cel puțin 2: −1", 1,
             f"{_n(marja, 1)}% la {zcr} ({mil(e12)} / {mil(v12)}), față de {_n(marja_ant, 1)}% la {z_ant} "
             f"({mil(e12_ant)} / {mil(v12_ant)}){de_ce}", mare_e_bine(marja - marja_ant, plus=(2,), minus=(-2 + 1e-9,)),
             src(29)),
        # G. Cine decide
        Rand(30, "G", "acționarul majoritar și dividendul",
             "a cerut în ultimii 2 ani dividend peste puterea firmei (numerar liber negativ, după banii puși în filiale "
             "și asociați): −1; altfel 0", 1,
             cifra_30, 0 if bine_30 else -1, src(30), doar_acum=True),
        Rand(31, "G", "cât e la persoanele fizice", "sub 10% din acțiuni: −1 (ședințe subțiri); altfel 0", 1,
             rd[31]["cifra"], -1 if val(31) < 10 else 0, src(31)),
        Rand(32, "G", "insiderii (conducerea și rudele)",
             "cumpărări nete în ultimele 12 luni: +1; vânzări nete: −1; nimic: 0", 1,
             rd[32]["cifra"], _semn(rd[32]["net"]), src(32)),
    )


def _zile(c: dict, i: Intrari) -> dict:
    """Data cifrei pe fiecare rând: rândurile din rezultate, sfârșitul ultimei perioade; cele din preț (13–17, 25),
    ziua intrărilor; restul, data scrisă în fișierul firmei."""
    din_rezultate = _zi_ro(_ultima(c["perioade"]))
    crestere = _zi_ro(_zi_crestere(c, c["perioade"]))       # 1, 2, 29: ziua comparației (`crestere_la`)
    zile = {int(n): r["zi"] for n, r in c["randuri"].items() if r.get("zi")}
    return {**zile, 28: din_rezultate, **{n: crestere for n in (1, 2, 29)}}


SURSA_27 = ("dividendul brut pe acțiune, pe anul profitului („Info dividend” bvb.ro, dividende.json) × numărul de "
            "acțiuni la data ex (buletinul lunar BVB, numar_actiuni.py), socotite de aplicație")


def dividende_pe_ani(simbol: str, plati=None, numere=None, zile=None, azi=None) -> dict:
    """An (al profitului) → dividendele brute, mil. lei: fiecare plată × numărul de acțiuni din ziua ex (autorul,
    21.11.2026: rândul 27 socotit din date, nu transcris; auditul TGN/SNN, observația 4). Un an fără plată, între
    primul și ultimul an cu plată, e 0. O plată fără numărul acțiunilor (dinaintea primului buletin, 11.2016) scoate
    anul ei și pe cei de dinainte; plățile, buletinele sau seria prețurilor lipsă: {}.
    **După ultimul an cu plată** (autorul, 4.12.2026, „b”, la BVB): anul A intră cu 0 când anul A + 1 s-a încheiat
    fără nicio plată a firmei cu data ex în el. Anul întreg, nu numai adunarea din aprilie: din 669 de plăți, 5 au data
    ex în decembrie anului următor, alte 14 după el (`dividende.json`, 4.12.2026); „nicio plată”, nu „nicio plată pe
    anul A”, fiindcă bvb.ro pune uneori plata pe alt an (EVER, iunie 2026: pe 2024, AGOA din 18.12.2025)."""
    from datetime import date as _date
    from mymoneylab import dividende_bvb, istoric_actiuni, numar_actiuni
    s = simbol.upper()
    try:
        if plati is None:
            plati = json.loads(dividende_bvb.FISIER.read_text(encoding="utf-8")).get("plati", [])
        if numere is None:
            numere = numar_actiuni.incarca()
        if zile is None:
            zile = istoric_actiuni.citeste(s)
    except (OSError, ValueError):
        return {}
    pe_an: dict = {}
    fara = set()
    ani_ex = {int(x["data_ex"][:4]) for x in plati if x.get("simbol") == s}
    for x in plati:
        if x.get("simbol") != s:
            continue
        n = numar_actiuni.la(numere, s, _date.fromisoformat(x["data_ex"]), zile)
        if n is None:
            fara.add(int(x["an"]))
            continue
        pe_an[int(x["an"])] = pe_an.get(int(x["an"]), 0.0) + float(x["dividend"]) * float(n) / 10**6
    prim = max(fara) + 1 if fara else min(pe_an, default=0)
    pe_an = {a: v for a, v in pe_an.items() if a >= prim}
    if not pe_an:
        return {}
    an_azi = (azi or _date.today()).year
    ultimul = max(pe_an)
    while ultimul + 2 < an_azi and ultimul + 2 not in ani_ex:     # anul A = ultimul + 1; A + 1, încheiat, fără plăți
        ultimul += 1
    return {a: pe_an.get(a, 0.0) for a in range(prim, ultimul + 1)}


def _cu_dividende(simbol: str, c: dict, div: dict | None = None, azi=None) -> dict:
    """Fișierul firmei cu rândul 27 din `dividende_pe_ani` (ultimul an socotit și cei 3 dinainte), în ziua ediției;
    fără ei, rândul rămâne cum e în fișier (gol: necitit)."""
    div = dividende_pe_ani(simbol, azi=azi) if div is None else div
    if not div or max(div) - 3 not in div:
        return c
    ultimul = max(div)
    # media celor 3 ani dinainte, zero (un dividend reluat după 3 ani fără, fișa TRP, 25.11.2026): creșterea față de zero
    # nu e definită de regulă, deci rândul rămâne cum e în fișier (necitit, cu motivul din `necitite`), fără regulă nouă
    if not any(div[a] for a in range(ultimul - 3, ultimul)):
        return c
    r27 = {"dividende": {str(a): div[a] for a in range(ultimul - 3, ultimul + 1)}, "sursa": SURSA_27,
           "zi": str(ultimul)}
    # motivul din „necitite” ține pentru zilele în care datele nu dau cifra (LION: −1 în 2026, când 2022–2024 intră cu
    # zero față de 2021; din 2027, 2025 față de 2022–2024, toate zero: iar necitit, cu motivul din fișier)
    necitite = {k: v for k, v in c.get("necitite", {}).items() if k != "27"}
    return {**c, "randuri": {**c.get("randuri", {}), "27": r27}, "necitite": necitite}


def _scor_firma(simbol: str):
    from datetime import date as _date
    return lambda i: _din_cifre(_cu_dividende(simbol, CIFRE[simbol], azi=_date.fromisoformat(i.zi)), i)


FIRME = {s: _scor_firma(s) for s in CIFRE}


def la_zi(simbol: str, azi=None, bvb: tuple | None = None, rezultate: dict | None = None, fidelis: list | None = None,
          inflatie: dict | None = None) -> Intrari:
    """Intrările de azi, din date (capul modulului). Fără o cifră (firma lipsește de pe bvb.ro, nicio emisiune
    Fidelis), rămâne cea din ediția trecută, cu „din ediția …” ca sursă."""
    import json
    from datetime import date as _date
    from pathlib import Path
    from mymoneylab import actiuni_fidelis, indicatori_bvb, prima_pagina, rezultate_la_zi
    s = simbol.upper()
    vechi = EDITII.get(s)            # prima ediție a unei firme noi: fără cifre de rezervă (ValueError, când lipsesc)
    azi = azi or _date.today()
    citit, ind = bvb if bvb is not None else indicatori_bvb.incarca()
    rez = rezultate if rezultate is not None else rezultate_la_zi.incarca()
    zi_bvb = _zi_ro(citit[:10]) if citit else "?"
    din_editie = f"din ediția {_zi_ro(vechi.zi)}" if vechi else ""

    def rezerva(camp: str):
        if vechi is None:
            # pe o mașină nouă, indicatorii nu sunt încă citiți (`date/cache/` nu vine cu clona; instalarea v2)
            cum = ("; indicatorii bvb.ro nu sunt citiți încă: pe „Portofoliu”, „Actualizează API”, sau "
                   "`py -m mymoneylab.indicatori_bvb`" if not citit else "")
            raise ValueError(f"{s}: lipsește {camp} și firma n-are încă o ediție scrisă{cum}")
        return getattr(vechi, camp)

    def pe_pbv(x):
        a = prima_pagina.alege(ind.get(x), rez.get(x))
        pe, pbv = a.get("pe"), a.get("pbv")
        din = (f"raportul la {a['zi_raport']:%d.%m.%Y}, cu capitalizarea bvb.ro din {zi_bvb}"
               if a.get("zi_raport") else f"bvb.ro, {zi_bvb}")
        return (float(pe) if pe else None), (float(pbv) if pbv else None), din

    pe, pbv, din = pe_pbv(s)
    vecini = tuple((v, x[0]) for v in VECINI.get(s, ()) for x in [pe_pbv(v)] if x[0])
    toti = len(vecini) == len(VECINI.get(s, ()))
    b = ind.get(s)
    r = rez.get(s)
    if pe is None and r is not None and r.profit_12_luni < 0 and b is not None and b.capitalizare:
        pe = float(b.capitalizare) / float(r.profit_12_luni)   # negativ: `PIERDERE`
        din = (f"pierdere pe 12 luni: capitalizarea bvb.ro din {zi_bvb} / pierderea din raportul la "
               f"{r.sfarsit:%d.%m.%Y} (pe prima pagină, „—”)")
    ref = actiuni_fidelis.referinta(azi, fidelis if fidelis is not None else actiuni_fidelis.emisiuni())
    if inflatie is None:
        inflatie = inflatii()
    an_inf = max(inflatie) if inflatie else rezerva("inflatia_an")
    are_dy = b is not None and b.divy is not None
    # fără niciun dividend plătit vreodată (fișa GREEN, 22.11.2026): bvb.ro nu dă nici randamentul, nici anul; e 0
    nicicand = b is not None and b.divy is None and b.an_dividend is None
    if not toti and vechi is None:   # prima ediție: vecinii fără P/E rămân afară, cu numele lor la sursă
        fara = [v for v in VECINI.get(s, ()) if v not in dict(vecini)]
        vecini_ce = (f"P/E-urile aplicației, ca pe prima pagină și în linia de sus a fiecărei fișe, {zi_bvb}"
                     + (f"; fără P/E: {', '.join(fara)}" if fara else ""))
    else:
        vecini_ce = (f"P/E-urile aplicației, ca pe prima pagină și în linia de sus a fiecărei fișe, {zi_bvb}" if toti
                     else din_editie)
    return Intrari(
        azi.isoformat(),
        pe or rezerva("pe"), pbv or rezerva("pbv"),
        f"P/E și P/BV ca pe prima pagină și în linia de sus a fișei: {din}" if pe else din_editie,
        float(b.divy) if are_dy else 0.0 if nicicand else rezerva("dy"),
        f"bvb.ro, {zi_bvb}" if are_dy else f"bvb.ro, {zi_bvb}: niciun dividend plătit" if nicicand else din_editie,
        ref.cupon if ref else rezerva("titluri"),
        f"{ref.simbol}, Fidelis-ul de referință, listat {ref.listare:%d.%m.%Y}" if ref else din_editie,
        float(inflatie[an_inf]) if an_inf in inflatie else rezerva("inflatia"), an_inf,
        pe or rezerva("pe_17"),
        vecini if toti or vechi is None else vechi.vecini,
        vecini_ce,
        float(b.capitalizare) / 1e6 if b is not None and b.capitalizare else rezerva("cap"),
        f"capitalizarea bvb.ro, {zi_bvb}" if b is not None and b.capitalizare else din_editie)


def randuri(simbol: str, intrari: Intrari | None = None) -> tuple:
    """Rândurile scorului pe firmă, cu intrările date (fără ele, cele de azi, `la_zi`), fiecare cu data cifrei;
    KeyError dacă firma n-are scor."""
    from dataclasses import replace
    s = simbol.upper()
    f = FIRME[s]
    i = intrari or la_zi(s)
    from datetime import date as _date
    zi, baza, refacut = (_zile(_cu_dividende(s, CIFRE[s], azi=_date.fromisoformat(i.zi)), i), BAZA.get(s, {}),
                         DE_REFACUT.get(s, {}))
    return tuple(replace(r, zi=zi.get(r.nr, _zi_ro(i.zi)), baza=baza.get(r.nr, ""), de_refacut=refacut.get(r.nr, ""))
                 for r in f(i))


@dataclass(frozen=True)
class RandTrecut:
    """Un rând al ediției de dinainte, cum l-a dat ea."""
    nr: int
    punct: int
    cifra: str


def trecuta(simbol: str) -> tuple:
    """Rândurile ediției de dinainte, cum le-a dat ea: punctul și cifra, înghețate în fișierul firmei (`randuri` din
    ultima ediție; datoria 34, hotărârea autorului „a”, 5.12.2026). Înainte se refăceau cu prețul ediției și cifrele din
    rapoarte de azi, deci după un raport nou ieșea un scor care n-a existat (TGN: −14 în loc de −11). La prima ediție a
    firmei, nimic; o ediție fără rândurile înghețate e o greșeală a fișierului (KeyError), nu se reface."""
    s = simbol.upper()
    if s not in EDITII:
        return ()
    e = CIFRE[s]["editii"][-1]
    return tuple(RandTrecut(int(n), p, c) for n, (p, c) in sorted(e["randuri"].items(), key=lambda x: int(x[0])))


def scor_trecut(simbol: str) -> tuple:
    """(scorul, maximul) ediției de dinainte, cum le-a publicat ea."""
    e = CIFRE[simbol.upper()]["editii"][-1]
    return e["scor"], e["maxim"]


def de_ce(simbol: str, acum: tuple) -> dict:
    """{rândul: de ce s-a mutat} pe rândurile mutate față de ediția de dinainte. Se desparte cu un pas la mijloc: scorul
    pe intrările ediției (prețul, Fidelis-ul, inflația, vecinii de atunci) și pe cifrele firmei de azi. Ce s-a mutat
    până la el vine din cifrele firmei: raportul nou, dacă ultima perioadă e alta decât a ediției, altfel regulile
    schimbate de atunci; ce s-a mutat de la el până azi vine din cifrele zilei. Nu acoperă: un raport nou și o regulă
    schimbată pe același rând se scriu numai ca raport."""
    s = simbol.upper()
    vechi = {r.nr: r.punct for r in trecuta(s)}
    mijloc = {r.nr: r.punct for r in randuri(s, EDITII[s])}
    e, c = CIFRE[s]["editii"][-1], CIFRE[s]
    ultima = _ultima(c["perioade"]) if c.get("perioade") else None
    cifre = (f"raportul nou, la {_zi_ro(ultima)}" if ultima and ultima != e.get("raport")
             else "regulile, schimbate de atunci")
    rez = {}
    for r in acum:
        if r.nr not in vechi or vechi[r.nr] == r.punct:
            continue
        parti = ([cifre] if mijloc.get(r.nr, r.punct) != vechi[r.nr] else []) + (
            ["cifrele zilei (prețul, Fidelis-ul de referință, inflația, vecinii)"]
            if mijloc.get(r.nr, r.punct) != r.punct else [])
        rez[r.nr] = "din " + " și din ".join(parti)
    return rez


def schimbari(acum: tuple, inainte: tuple) -> list:
    """(rândul de acum, cel de dinainte) pe rândurile al căror punct s-a mutat."""
    vechi = {r.nr: r for r in inainte}
    return [(r, vechi[r.nr]) for r in acum if r.nr in vechi and vechi[r.nr].punct != r.punct]


def pret(i: Intrari) -> str:
    """Rândul de sub titlul tabelului: de unde vin P/E și P/BV."""
    return f"P/E {_n(i.pe)} și P/BV {_n(i.pbv)} ({i.pe_ce})"


def maxim(rr) -> int:
    """Suma ponderilor rândurilor citite: un rând necitit, sau unul care nu se aplică firmei, nu poate da nimic, deci
    nu intră în maxim."""
    return sum(r.pondere for r in rr if not (r.necitit or r.nu_se_aplica))


def scor(rr) -> int:
    return sum(r.punct for r in rr)


def pe_sectiuni(rr) -> tuple:
    """(litera, titlul, secțiunea analizei, punctele, maximul) pe fiecare secțiune; la o bancă (are rândul 33),
    secțiunea D se numește „Capitalul” (un document de lucru privat)."""
    banca = any(r.nr == 33 for r in rr)
    return tuple((l, CAPITALUL if banca and l == "D" else t, a, scor([r for r in rr if r.sectiune == l]),
                  maxim([r for r in rr if r.sectiune == l])) for l, t, a in SECTIUNI)


AFARA = (
    "P/E FWD ca atare (prețul / profitul din buget): bugetele prudente, depășite de câteva ori an de an, ar pedepsi "
    "orice firmă prudentă; intră corectat, la rândurile 8 și 9.",
    "PEG (P/E împărțit la creșterea profitului): n-are sens când profitul scade, iar creșterea are rândul 1.",
    "Partea distribuită din profit (payout): dividendul are deja trei rânduri (25–27), iar dividendul cerut de "
    "majoritar, rândul 30.",
    "Diluarea (acțiuni noi): e deja criteriul 7 din Piotroski (rândul 5).",
    "Lichiditatea acțiunii (cât se tranzacționează pe zi): ține de cumpărare și vânzare, deci de scorul tehnic.",
    "Riscurile: rămân text; fiecare are deja rândul lui (datoria, cursul, statul, proiectele).",
    "Ce face firma și ce parte din plan e decisă: descrieri, fără o cifră care să se compare cu un prag la orice firmă.",
    "Macro pe firmă: are scorul lui (secțiunea 12 a analizei); aici s-ar număra de două ori.")


CUM_SE_CITESTE = (
    "Fiecare rând e o cifră din analiza fundamentală, cu regula ei, iar sub ea, numele ei standard în investiții. "
    "Ponderea (coloana „pond.”) spune cât de departe merge punctul rândului: de la minus pondere la plus pondere. "
    "De la −3 la +3 la cele care spun direct cât plătești pentru profit față de titlurile de stat și "
    "încotro merge profitul; de la −2 la +2 la indicatorii consacrați (Piotroski, profitul fără bani, prețul față de "
    "istoric, datoria față de EBITDA, ratingul, dividendul sustenabil, ROE); de la −1 la +1 la cele care confirmă alt "
    "rând. Rândurile care merg până la ±2 și ±3 au trepte (de exemplu, −2 pe un rând de la −3 la +3), unde cifra se "
    "măsoară; unde răspunsul e da / nu, dau plus pondere, 0 sau minus pondere.",
    "Scorul e suma punctelor, din maximum ±49 (de la −49 la +49, cu toate cele 32 de rânduri). De la o cincime din "
    "maxim în sus (+10): firmă solidă la prețul ăsta; de la minus o cincime în jos (−10): slabă sau scumpă; între: la "
    "mijloc. Pe secțiuni se vede de unde vine, la fel: „−4 puncte, din maximum ±11” pe o secțiune. "
    "Macro pe firmă nu intră aici: are scorul lui, în secțiunea 12 a analizei; la forecast, scorurile macro, "
    "fundamental și tehnic se adună, iar echilibrul dintre ele se hotărăște atunci.",
    "Titlurile de stat: Fidelis-ul de referință (cel mai scurt din ultima ediție), fiindcă pe el l-ai cumpăra azi în locul acțiunii. Inflația: media "
    "anuală Eurostat a ultimului an încheiat. Rândurile marcate „document” cer citirea unui raport și se dau numai "
    "pe „acum”; celelalte se pot calcula și pe anii trecuți, la data lor (pasul următor, cu forecastul pe trecut).",
    "A cui e cifra (scris pe fiecare rând): a grupului, adică partea acționarilor companiei-mamă, ca la P/E, fiindcă "
    "acțiunea îți dă tot ce deține firma; a companiei singure numai la rândurile despre cât dividend se poate plăti, "
    "fiindcă dividendul se plătește din profitul ei. Bugetul, ratingul și acționarii sunt ale companiei, fiindcă "
    "altele nu există. Unde cifra nu e încă pe baza aceasta, rândul spune ce se reface.",
    "Exercițiu, netestat: regulile, pragurile, treptele și ponderile sunt alese, nu încercate pe trecut.")


# Numele standard (datoria 31, punctul 2: „indicatori clasici, cu un nume standardizat în investiții”), sub descrierea
# în cuvinte; cheia, numărul rândului. Verificate pe 19.11.2026: accruals ratio (Sloan, The Accounting Review 71(3),
# 1996: împarte la active; aici, la profitul înainte de impozit, deci „înrudit”), cash conversion (CFO / net income),
# yield gap (earnings yield − randamentul titlurilor de stat), Altman Z″ (1995, fără constanta 3,25 a variantei EMS;
# pragurile 1,1 și 2,6), free float, FCF dividend coverage, interest coverage (EBIT / dobânzi), net debt / EBITDA
# (definițiile din manualele de analiză: CFI, Wall Street Prep, AccountingTools ș.a.). Fără nume standard, spus așa.
STANDARD = {
    1: "TTM net income growth, YoY (creșterea profitului pe ultimele 12 luni, an la an)",
    2: "real revenue growth, TTM (creșterea reală a veniturilor)",
    3: "înrudit cu accruals ratio (Sloan, 1996), care împarte la active",
    4: "cash conversion ratio (CFO / net income)",
    5: "Piotroski F-score (2000)",
    6: "Beneish M-score (1999)",
    7: "audit opinion (qualified / adverse) și restatements",
    8: "budgeted net income growth (management guidance)",
    9: "fără nume standard: guidance corectat cu istoricul realizat / bugetat (forward earnings)",
    10: "rating agency forecast / analyst consensus estimates",
    11: "regulatory allowed revenue, real (venitul reglementat aprobat)",
    12: "capex execution track record (cost overrun, delay)",
    13: "earnings yield / bond yield (yield gap)",
    14: "P/E relative to its 10-year median",
    15: "P/BV (price-to-book) relative to its 10-year median",
    16: "EV/EBITDA (enterprise value multiple)",
    17: "relative P/E (față de sector, peers)",
    18: "net debt / EBITDA (net leverage)",
    19: "interest coverage ratio (EBIT / interest expense)",
    20: "debt-to-equity ratio (D/E)",
    21: "current ratio",
    22: "Altman Z″-score (1995, pentru firmele care nu sunt fabrici și piețele emergente)",
    23: "issuer credit rating și outlook",
    24: "unhedged FX debt (currency mismatch)",
    25: "dividend yield / bond yield",
    26: "FCF dividend coverage (dividendele față de free cash flow)",
    27: "dividend growth",
    28: "ROE (return on equity) față de randamentul fără risc",
    29: "operating margin change, TTM",
    30: "controlling shareholder și politica de dividend (payout cerut)",
    31: "retail ownership (partea din free float la persoanele fizice)",
    32: "insider transactions (net insider buying / selling)",
    33: "CET1 ratio și surplusul de capital peste cerința globală (OCR, cu amortizoarele)",
    34: "NPL ratio și NPL coverage ratio (definițiile EBA)",
    35: "cost-to-income ratio (CIR)",
    36: "discount to NAV (P/NAV față de mediana proprie și față de fondurile vecine)",
    37: "ongoing charges / total expense ratio (TER)",
    38: "NAV total return față de indicele bursei (BET-TR)",
}

# Știrile despre firmă din „La Prima Oră” (`stiri_macro`, titlurile „companiile zilei”): un titlu cu numele firmei
# pune „de verificat” lângă rândurile atinse; cifra se schimbă tot din raport, nu din titlu.
NUME = {s: tuple(c.get("nume_in_stiri", ())) for s, c in CIFRE.items() if c.get("nume_in_stiri")}
CUVINTE_RANDURI = (
    ((1, 13, 14, 28, 29), ("profit", "pierdere", "rezultat", "ebitda")),
    ((2,), ("venit", "cifra de afaceri")),
    ((25, 26, 27), ("dividend",)),
    ((10, 23), ("rating", "fitch", "moody")),
    ((8, 9), ("buget", "bvc")),
    ((18, 20, 24), ("datori", "credit", "imprumut", "obligatiun")),
    ((11,), ("anre", "tarif")),
    ((12,), ("investiti", "proiect", "contract")),
    ((31, 32), ("actionar", "insider")),
)


RANDURI_RAPORT = frozenset((1, 2, 13, 14, 28, 29))   # rândurile atinse de un titlu despre profit sau venituri


def din_raportul_citit(zi, randuri, rezultat) -> bool:
    """Un titlu despre profit sau venituri, apărut la cel mult `ACELASI_RAPORT` zile după raportul deja transcris
    (`rezultat`, cel mai nou din `rezultate-la-zi.csv`, sau None), e ecoul raportului acela, nu o cifră nouă (autorul,
    22.11.2026, pe TEL: „profit multiplicat la nouă luni” pe 16.11, după raportul din 12.11, deja în cifre)."""
    from mymoneylab.rezultate_la_zi import ACELASI_RAPORT
    return (rezultat is not None and bool(RANDURI_RAPORT & set(randuri))
            and 0 <= (zi - rezultat.publicat).days <= ACELASI_RAPORT)


def stiri_firma(simbol: str, azi, stiri: dict | None = None, zile: int | None = None) -> list:
    """(ziua, titlul, rândurile atinse) din ultimele `zile` zile, pe titlurile care numesc firma; fără cuvânt
    potrivit, rândurile sunt ()."""
    from datetime import date as _date, timedelta
    from mymoneylab import stiri_macro as sm
    stiri = sm.incarca() if stiri is None else stiri
    zile = sm.ZILE if zile is None else zile
    nume = NUME.get(simbol.upper(), (simbol.lower(),))
    rez = []
    for z in stiri.get("zile", []):
        zi = _date.fromisoformat(z["zi"])
        if not (azi - timedelta(days=zile) < zi <= azi):
            continue
        for t in z.get("companii", []):
            s = sm._simplu(t)
            if any(sm._are(s, n) for n in nume):
                rr = sorted({n for nn, cc in CUVINTE_RANDURI if any(c in s for c in cc) for n in nn})
                rez.append((zi, t, tuple(rr)))
    return sorted(rez, key=lambda x: x[0], reverse=True)


def inflatii() -> dict:
    """Inflația anuală, {an: procente}, din `date/piata/macro/inflatie.json` (rândurile 2 și 11; și culoarea
    veniturilor din „perioada față de anul trecut”, pasul 0 al etapei F)."""
    cale = Path(__file__).resolve().parents[2] / "date" / "piata" / "macro" / "inflatie.json"
    return {int(a): v for a, v in json.loads(cale.read_text(encoding="utf-8"))["procente"].items() if v is not None}
