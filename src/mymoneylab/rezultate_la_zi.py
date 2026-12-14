"""Rezultatele la zi ale firmelor, din ultimul raport publicat (decizia autorului, 15.11.2026: „e păcat să nu
actualizăm cu datele cele mai noi”).

**Ce înseamnă.** bvb.ro socotește P/E-ul numai din rapoartele pe semestru și pe an; când o firmă publică rezultatele
pe trimestrul I sau III, bvb.ro rămâne pe cele vechi până la raportul următor. Aici se pune profitul din raportul cel
mai nou. Pe prima pagină, P/E și P/BV sunt numai cifrele acestea (decizia autorului, 16.11.2026: „rămâne doar o cifră,
cea corectă și la zi”; `prima_pagina.alege`).

**Cifrele** le transcrie agentul din raportul firmei (situațiile consolidate, când firma are filiale) în
`date/piata/rezultate/rezultate-la-zi.csv`, cu sursa și ziua publicării; codul nu citește PDF-uri. La grup (`tip` C),
toate cifrele sunt **partea acționarilor companiei-mamă** („atribuibil acționarilor/asociaților entității-mamă”), fără
interesele fără control: capitalizarea e valoarea acțiunilor companiei-mamă, deci se împarte la partea ei (definiția
profitului pe acțiune, IAS 33). Pe un rând:
  - `profit_perioada`: profitul net de la începutul anului până la `sfarsit` (`luni` luni);
  - `profit_perioada_an_trecut`: aceeași perioadă, anul trecut (coloana de comparație a aceluiași raport);
  - `profit_an_trecut`: tot anul trecut (raportul anual);
  - `capitaluri`: capitalurile proprii la `sfarsit`.
Profitul pe 12 luni = anul trecut + perioada de anul acesta − aceeași perioadă de anul trecut; la `luni` = 12, chiar
profitul anului. P/E = capitalizarea bvb.ro / profitul pe 12 luni; P/BV = capitalizarea / capitalurile.

**Proba** (TGN, 30.06.2026, raportul semestrial, p. 132 și 134; anul 2025, raportul anual): 857.790.536 +
285.001.580 − 503.574.330 = 639.217.786 lei; P/E = 16.389.190.848 / 639.217.786 = 25,64; P/BV = 16.389.190.848 /
4.818.291.465 = 3,40. Pe totalul grupului (cu interesele fără control) ar fi 24,63 (ca brokerului) și 3,29 (ca
bvb.ro). P/E-ul bvb.ro la aceeași dată, 22,62, iese numai scăzând semestrul I 2025 al companiei singure în loc de al
grupului (`docs/TGN-analiza-fundamentala.md`).

**Ce nu acoperă:** un raport netranscris nu există aici (semnalul vine din calendarul financiar bvb.ro,
`calendar_bvb`); câștigurile o singură dată sau fără bani încasați rămân în profit (TGN:
`docs/TGN-analiza-fundamentala.md`).
"""
import csv
import html
import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

RADACINA = Path(__file__).resolve().parents[2]
FISIER = RADACINA / "date" / "piata" / "rezultate" / "rezultate-la-zi.csv"
CALENDAR = RADACINA / "date" / "piata" / "bvb" / "calendar_bvb.json"   # rescris la fiecare citire
PAGINA = "https://bvb.ro/FinancialInstruments/Details/FinancialInstrumentsDetails.aspx?s={simbol}"
LUNI_RO = {n: i for i, n in enumerate(("ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august",
                                       "septembrie", "octombrie", "noiembrie", "decembrie"), 1)}


@dataclass(frozen=True)
class Rezultat:
    simbol: str
    sfarsit: date
    luni: int
    profit_perioada: Decimal
    profit_perioada_an_trecut: Decimal
    profit_an_trecut: Decimal
    capitaluri: Decimal
    tip: str
    sursa: str
    publicat: date

    @property
    def profit_12_luni(self) -> Decimal:
        if self.luni == 12:
            return self.profit_perioada
        return self.profit_an_trecut + self.profit_perioada - self.profit_perioada_an_trecut


def incarca(cale=FISIER) -> dict[str, Rezultat]:
    """Simbol → rezultatul cu `sfarsit` cel mai nou; un rând stricat oprește citirea, cu rândul numit."""
    rez = {}
    try:
        f = open(cale, encoding="utf-8", newline="")
    except FileNotFoundError:
        return {}
    with f:
        for i, r in enumerate(csv.DictReader(f), 2):
            try:
                x = Rezultat(r["simbol"], date.fromisoformat(r["sfarsit"]), int(r["luni"]),
                             Decimal(r["profit_perioada"]), Decimal(r["profit_perioada_an_trecut"]),
                             Decimal(r["profit_an_trecut"]), Decimal(r["capitaluri"]), r["tip"], r["sursa"],
                             date.fromisoformat(r["publicat"]))
            except (KeyError, ValueError, ArithmeticError) as ex:
                raise ValueError(f"{Path(cale).name}, rândul {i}: {ex}") from ex
            if x.luni not in (3, 6, 9, 12) or x.tip not in ("C", "I") or not x.sursa:
                raise ValueError(f"{Path(cale).name}, rândul {i}: luni 3/6/9/12, tip C/I și sursa sunt obligatorii")
            if x.simbol not in rez or x.sfarsit > rez[x.simbol].sfarsit:
                rez[x.simbol] = x
    return rez


def zile_publicarii(cale=FISIER) -> dict[str, set]:
    """Simbol → zilele publicării tuturor rapoartelor transcrise (nu numai al celui mai nou): ziua din numele PDF-ului
    rămâne și după ce un raport mai nou o înlocuiește în `incarca` (TGN: semestrul I 2026, 13.08, după trimestrul III)."""
    rez = {}
    try:
        f = open(cale, encoding="utf-8", newline="")
    except FileNotFoundError:
        return {}
    with f:
        for r in csv.DictReader(f):
            rez.setdefault(r["simbol"], set()).add(date.fromisoformat(r["publicat"]))
    return rez


def calendar(pagina: str) -> list[tuple[date, str]]:
    """(ziua, ce) din „Calendar Financiar” al paginii unei acțiuni pe bvb.ro („23 noiembrie 2026 Rezultate …”)."""
    i = pagina.find("Calendar Financiar")
    j = pagina.find("Calendar AGA", i)
    if i < 0:
        return []
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", pagina[i:j if j > 0 else i + 20000])))
    rez = []
    for z, l, a, ce in re.findall(r"(\d{1,2}) (\w+) (\d{4}) (.*?)(?= \d{1,2} \w+ \d{4} |$)", text):
        if l.lower() in LUNI_RO:
            rez.append((date(int(a), LUNI_RO[l.lower()], int(z)), ce.strip()))
    return rez


AGA = re.compile(r"\bAGA\b|Adunarea General[aă]", re.I)


def adunari(pagina: str) -> list[tuple[date, str]]:
    """(ziua, „AGA: …”) din „Calendar AGA” (tabelul `gvAGA`) al paginii unei acțiuni pe bvb.ro; fără tabel, []. Intră
    în „Urmează” lângă calendarul financiar (autorul, 21.11.2026, „da”; auditul TGN/SNN, observația 5)."""
    m = re.search(r'id="gvAGA".*?</table>', pagina, re.S)
    if not m:
        return []
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(0))))
    rez = []
    for z, l, a, ce in re.findall(r"(\d{1,2}) (\w+) (\d{4}) (.*?)(?= \d{1,2} \w+ \d{4} |$)", text):
        if l.lower() in LUNI_RO:
            rez.append((date(int(a), LUNI_RO[l.lower()], int(z)), "AGA: " + ce.strip()))
    return rez


def calendar_si_adunari(pagina: str) -> list[tuple[date, str]]:
    """Calendarul financiar și adunările, după zi; o adunare trecută și în calendarul financiar, în aceeași zi, o dată."""
    cf = calendar(pagina)
    zile_aga = {z for z, ce in cf if AGA.search(ce)}
    return sorted((z, cu_diacritice(ce)) for z, ce in cf + [x for x in adunari(pagina) if x[0] not in zile_aga])


# bvb.ro scrie numele adunărilor fără diacritice (B73, auditul v2); pe ecran, cuvintele lor, cu diacritice
DIACRITICE = {"Generala": "Generală", "Ordinara": "Ordinară", "Extraordinara": "Extraordinară",
              "Actionarilor": "Acționarilor", "si": "și", "Adunarii": "Adunării", "Sedinta": "Ședința",
              "Anuala": "Anuală", "anuala": "anuală"}


def cu_diacritice(text: str) -> str:
    return re.sub(r"\b(" + "|".join(DIACRITICE) + r")\b", lambda m: DIACRITICE[m.group(1)], text)


def citeste_calendare(simboluri, cale=CALENDAR, aduce=None) -> int:
    """Calendarele financiare ale simbolurilor, cu adunările (AGA), de pe bvb.ro, în `cale`; întoarce câte s-au citit. Celelalte simboluri
    din fișier rămân (butonul citește acțiunile din cont, seara tot universul fișelor; planul fișelor pe firme, pasul
    2); un simbol a cărui pagină nu vine își păstrează calendarul vechi; nicio pagină venită: eroarea primei."""
    if aduce is None:
        from mymoneylab.fundamentale_mf import _deschizator
        op = _deschizator()
        aduce = lambda s: op.open(PAGINA.format(simbol=s), timeout=60).read().decode("utf-8", "replace")
    try:
        d = json.loads(Path(cale).read_text(encoding="utf-8"))["calendare"]
    except (OSError, ValueError, KeyError):
        d = {}
    citite, prima = 0, None
    for s in sorted(simboluri):
        try:
            d[s] = [(z.isoformat(), ce) for z, ce in calendar_si_adunari(aduce(s))]
            citite += 1
        except (OSError, ValueError) as ex:
            prima = prima or ex
    if not citite and prima is not None:
        raise prima
    Path(cale).parent.mkdir(parents=True, exist_ok=True)   # `date/cache/` nu vine cu clona (instalarea v2)
    Path(cale).write_text(json.dumps({"citit": datetime.now().isoformat(timespec="seconds"),
                                      "calendare": dict(sorted(d.items()))}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
    return citite


ACELASI_RAPORT = 7   # zile: un raport publicat cu cel mult atâtea zile înaintea datei din calendar e chiar cel anunțat


def acoperit(r, zi: date) -> bool:
    """Raportul anunțat în calendar pe `zi` e deja transcris (`r`, rezultatul cel mai nou al firmei, sau None). Firmele
    publică uneori înainte de data anunțată (SNN, trimestrul III 2026: pe 19.11, anunțat pe 20.11); ca la graficul
    tehnic (`tehnic.rapoarte_publicate`), zilele la cel mult 7 zile una de alta sunt același raport."""
    return r is not None and (zi - r.publicat).days <= ACELASI_RAPORT


FUNDAMENTALE = RADACINA / "date" / "piata" / "fundamentale"
NUMAI_COMPANIA = "numai compania"


def numai_compania_la_trimestre(dosar=FUNDAMENTALE) -> set:
    """Firmele care la trimestre publică numai compania singură (`"trimestre": "numai compania"` în fișierul firmei):
    P/E rămâne pe grup, la ultimul semestru sau an, deci raportul pe trimestru nu cere actualizarea rândului. Azi,
    niciuna: RRC a avut cheia între 21 și 23.11.2026, pe o premisă greșită (grupul publică și trimestrele)."""
    rez = set()
    for p in Path(dosar).glob("*.json"):
        try:
            if json.loads(p.read_text(encoding="utf-8")).get("trimestre") == NUMAI_COMPANIA:
                rez.add(p.stem.upper())
        except (OSError, ValueError):
            continue
    return rez


def necitite(azi: date, rezultate: dict, cale=CALENDAR, fara_trimestre=None) -> list[tuple[str, date, str]]:
    """(simbol, ziua, ce): rezultatele anunțate în calendar până azi, mai noi decât ce e transcris (după ziua
    publicării, `acoperit`); fără rapoartele pe trimestru ale firmelor din `fara_trimestre` (implicit,
    `numai_compania_la_trimestre`)."""
    try:
        d = json.loads(Path(cale).read_text(encoding="utf-8"))["calendare"]
    except FileNotFoundError:
        return []
    fara = numai_compania_la_trimestre() if fara_trimestre is None else set(fara_trimestre)
    rez = []
    for s, randuri in d.items():
        for z, ce in randuri:
            z = date.fromisoformat(z)
            if s in fara and re.search(r"trimestr", ce, re.I):
                continue
            if z <= azi and re.search(r"rezultat", ce, re.I) and not re.search(r"teleconferin", ce, re.I) and (
                    not acoperit(rezultate.get(s), z)):
                rez.append((s, z, ce))
    return rez
