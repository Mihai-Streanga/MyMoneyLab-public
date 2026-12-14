"""Averea netă și profitul pe ani ale DIGI și PE, din rapoartele anuale (pentru v2: strategia valorii,
`docs/Strategii-actiuni.md`, „Valoarea”). Amândouă sunt companii-mamă străine (DIGI Communications N.V., Olanda;
Premier Energy PLC, Cipru) care nu depun formularul Ministerului Finanțelor (`fundamentale_mf.py`).

**Excepția (propunerea agentului, 8.11.2026; autorul o poate întoarce):** aici se iau cifrele **grupului**
(consolidate), partea care revine acționarilor companiei-mamă — nu ale companiei singure, ca la celelalte. Motivul:
compania-mamă doar ține firmele operaționale, iar situațiile ei singure ar arăta mai ales dividendele primite de la
filiale. Averea netă = „Equity attributable to owners of the Company” (la DIGI, până în 2021, „…to equity holders of
the parent”); profitul = profitul net atribuibil acelorași acționari.

**Sursa** (`RAPOARTE`, găsite pe 8.11.2026): lista rapoartelor din tabul „Informatii financiare” al paginii bvb.ro a
acțiunii (tabelul „Documente”, cu data fiecărui rând), PDF-ul raportului anual în engleză (versiunea oficială) și,
unde există, pachetul ESEF (raportul cu cifrele etichetate de mașină, iXBRL). Rapoartele sunt în euro: în mii (DIGI;
PE 2024) sau în milioane (PE 2025, deci cifre rotunjite la milionul de euro). Se trec în lei la cursul BNR al ultimei
zile a anului cu curs publicat (`curs_bnr`, regula `IN_ZIUA` pe 31 decembrie), pentru averea netă și pentru profit.

**Ziua de la care se pot folosi** (`publicat`): data rândului din lista bvb.ro de unde e luat PDF-ul. DIGI 2021:
raportul auditat a întârziat (preliminarul, neauditat, cu alte cifre, 30.05.2022; versiunea în română a celui
auditat, 28.11.2022); se ia fișierul englez, aprobat de adunare, 28.12.2022. DIGI 2022: 05.07.2023.
**Anul dinaintea listării** (`DIN_COLOANA_ANTERIOARA`: DIGI 2016, PE 2023) vine din coloana „anul trecut” a primului
raport anual, folosit de la prima zi de tranzacționare (seria de prețuri), fiindcă cifrele erau în prospect;
prospectul nu e citit.

**Ce se citește** (`citeste_pagina`): pe pagina dată, rândul cu eticheta dată (liniile textului unite, ca o etichetă
ruptă pe două linii să se recunoască), apoi cifrele de după el (un „*” lângă cifră, semnul cifrei refăcute, se
sare); se iau
cifra anului și a anului trecut, după poziția lor în rând (DIGI 2017–2019 au coloane pe activități continue și
întrerupte: se ia totalul). Pagina = numărul paginii în fișierul PDF.

**Gardianul:**
  0. pe fiecare pagină citită, în cap, anul raportului și unitatea („thousand EUR”/„TEUR” sau „MEUR”); altfel oprește;
  1. raportul anului A, coloana „anul trecut” = raportul anului A−1, la precizia mai grosieră a celor două (sub o
     jumătate de unitate): o diferență se numără și se arată (o retratare); se ia cifra publicată atunci.
     8.11.2026: 13 egale, 5 diferite — DIGI 2020 (averea și profitul: în 2021 compania a renunțat la reevaluarea
     clădirilor și rețelei și a refăcut anii trecuți), DIGI 2024 (refăcute în raportul 2025), PE 2024, profitul
     (22,453 milioane în raportul 2024, 23 în cel din 2025);
  2. unde există pachetul ESEF, prima și a doua valoare etichetate `ifrs-full:EquityAttributableToOwnersOfParent` și
     `ifrs-full:ProfitLossAttributableToOwnersOfParent` (anul, anul trecut, cu `scale` și `sign`) = cifrele din PDF;
     o diferență oprește, fără fișier scris. 8.11.2026: 24 din 24 (DIGI 2022–2025, PE 2024–2025).

`py -m mymoneylab.fundamentale_grupuri`: descarcă rapoartele și pachetele ESEF (~250 MB), le citește, verifică și scrie
`FISIER`.
"""
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from mymoneylab.fundamentale_mf import AGENT, Cifre, _cu_reincercari

LISTA = "https://bvb.ro/FinancialInstruments/Details/FinancialInstrumentsDetails.aspx?s={simbol}"
_I = "https://bvb.ro/infocont/"
MII, MILIOANE = 1000, 10**6
_EQ_PARENT = r"Equity attributable to equity holders of the parent"
_EQ_OWNERS = r"Equity attributable to owners of the Company"
_PR_PARENT = r"Profit / \(Loss\) attributable to: Equity holders of the parent"


@dataclass(frozen=True)
class Raport:
    pdf: str
    publicat: date
    unitate: int
    capitaluri: tuple      # (pagina, eticheta ca regex, poziția anului, poziția anului trecut)
    profit: tuple
    esef: str | None = None


RAPOARTE = {
    ("DIGI", 2017): Raport(_I + "infocont18/DIGI_20180502172406_Annual-report-2017-EN.pdf", date(2018, 5, 2), MII,
                           (120, _EQ_PARENT, 0, 1), (122, _PR_PARENT, 2, 5)),
    ("DIGI", 2018): Raport(_I + "infocont19/DIGI_20190430161530_Digi-Communications-NV---Annual-Report-2018.pdf",
                           date(2019, 4, 30), MII, (97, _EQ_PARENT, 0, 1), (99, _PR_PARENT, 2, 5)),
    ("DIGI", 2019): Raport(_I + "infocont20/DIGI_20200430145230_Digi-Communications-N-V-Annual-Report-2019.pdf",
                           date(2020, 4, 30), MII, (112, _EQ_PARENT, 0, 1), (114, _PR_PARENT, 0, 3)),
    ("DIGI", 2020): Raport(_I + "infocont21/DIGI_20210406190529_DIGI-FY-2020-Annual-Report.pdf", date(2021, 4, 6),
                           MII, (110, _EQ_PARENT, 0, 1), (111, r"Attributable to owners", 0, 1)),
    ("DIGI", 2021): Raport(_I + "infocont22/DIGI_20221228170044_2021-Annual-Report.pdf", date(2022, 12, 28), MII,
                           (115, _EQ_PARENT, 0, 1), (116, r"Attributable to owners", 0, 1)),
    ("DIGI", 2022): Raport(_I + "infocont23/DIGI_20230705180058_2022-Annual-Report.pdf", date(2023, 7, 5), MII,
                           (237, _EQ_OWNERS, 0, 1), (238, r"Attributable to owners", 0, 1),
                           _I + "infocont23/DIGI_20230705180019_635400XJGDRCVHCKH516-2022-12-31-en.zip"),
    ("DIGI", 2023): Raport(_I + "infocont24/DIGI_20240502084202_DIGI-2023-Annual-Report.pdf", date(2024, 5, 2), MII,
                           (241, _EQ_OWNERS, 0, 1), (242, r"Attributable to owners", 0, 1),
                           _I + "infocont24/DIGI_20240502084125_1-ESEF-1-05.zip"),
    ("DIGI", 2024): Raport(_I + "infocont25/DIGI_20250430205640_Digi-Communications-N-V---2024-Annual-Report.pdf",
                           date(2025, 4, 30), MII, (175, _EQ_OWNERS, 0, 1), (176, r"Attributable to owners", 0, 1),
                           _I + "infocont25/DIGI_20250430205820_635400XJGDRCVHCKH516-2024-12-31-en.zip"),
    ("DIGI", 2025): Raport(_I + "infocont26/DIGI_20260430222641_Digi-Communications-N-V---2025-Annual-Report.pdf",
                           date(2026, 4, 30), MII, (349, _EQ_OWNERS, 0, 1),
                           (351, r"Attributable to owners \(profit/\(loss\)\)", 0, 1),
                           _I + "infocont26/DIGI_20260430222710_635400XJGDRCVHCKH516-2025-12-31-1-en.zip"),
    ("PE", 2024): Raport(_I + "infocont25/PE_20250430184846_EN-Final-PREMIER-ENERGY-PLC-Annual-Report-2024_rv1.pdf",
                         date(2025, 4, 30), MII, (40, _EQ_OWNERS, 0, 1), (41, r"Owners of the Company", 0, 1),
                         _I + "infocont25/PE_20250430184914_213800UAOHO8R16T5W38-2024-12-31-0-en-1.zip"),
    ("PE", 2025): Raport(_I + "infocont26/PE_20260430174027_PE-Annual-Report-2025-EN-30-04-17-19-compressed.pdf",
                         date(2026, 4, 30), MILIOANE, (36, _EQ_OWNERS, 0, 1), (37, r"Owners of the Company", 0, 1),
                         _I + "infocont26/PE_20260430174930_213800UAOHO8R16T5W38-2025-12-31-1-en.zip"),
}
# anul dinaintea listării: (simbol, an) → (raportul din care vine coloana „anul trecut”, prima zi de tranzacționare)
DIN_COLOANA_ANTERIOARA = {("DIGI", 2016): (("DIGI", 2017), date(2017, 5, 16)),
                          ("PE", 2023): (("PE", 2024), date(2024, 5, 28))}
FISIER = __import__("pathlib").Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "fundamentale-grupuri.json"

_NR = re.compile(r"\(?-?\d{1,3}(?:,\d{3})*\)?|-")
_UNITATE = {MII: re.compile(r"thousand EUR|TEUR"), MILIOANE: re.compile(r"MEUR")}


def _eur(x: str, unitate: int) -> Decimal:
    """„1,055,990”, „(81,718)”, „-” → euro."""
    if x == "-":
        return Decimal(0)
    v = Decimal(re.sub(r"[,()]", "", x).lstrip("-")) * unitate
    return -v if x.startswith(("(", "-")) else v


def _bucati(text: str) -> list:
    return [x for x in (" ".join(y.split()) for y in text.split("\n")) if x]


def citeste_pagina(text: str, eticheta: str, i_an: int, i_inainte: int, unitate: int, an: int,
                   ce: str = "?") -> tuple:
    """(anul, anul trecut), în euro, de pe o pagină (gardianul 0 inclus)."""
    b = _bucati(text)
    cap = " ".join(b[:12])
    if str(an) not in cap:
        raise ValueError(f"{ce}: anul {an} nu e în capul paginii: {cap[:120]!r}")
    if not _UNITATE[unitate].search(" ".join(b[:20])):
        raise ValueError(f"{ce}: unitatea ({'mii' if unitate == MII else 'milioane'} de euro) nu e în capul paginii")
    unit = " | ".join(b)
    m = re.search(eticheta.replace(" ", r"(?:\s|\s\|\s)+"), unit)
    if not m:
        raise ValueError(f"{ce}: rândul „{eticheta}” nu e pe pagină")
    nr = []
    for x in unit[m.end():].split(" | ")[1:]:
        x = x.rstrip(" *")
        if not x:
            continue
        if not _NR.fullmatch(x):
            break
        nr.append(x)
    if len(nr) <= max(i_an, i_inainte):
        raise ValueError(f"{ce}: „{eticheta}”: {len(nr)} cifre {nr}, trebuie cel puțin {max(i_an, i_inainte) + 1}")
    return _eur(nr[i_an], unitate), _eur(nr[i_inainte], unitate)


def citeste_pdf(cale, simbol: str, an: int, r: Raport) -> Cifre:
    import pymupdf
    with pymupdf.open(cale) as d:
        cap = citeste_pagina(d[r.capitaluri[0] - 1].get_text(), *r.capitaluri[1:], r.unitate, an,
                             f"{simbol} {an}, averea netă, p. {r.capitaluri[0]}")
        pr = citeste_pagina(d[r.profit[0] - 1].get_text(), *r.profit[1:], r.unitate, an,
                            f"{simbol} {an}, profitul, p. {r.profit[0]}")
    return Cifre(cap[0], pr[0], cap[1], pr[1])


def esef(xhtml: str) -> dict:
    """Primele două valori (anul, anul trecut), în euro, ale celor două etichete IFRS din raportul iXBRL."""
    rez = {}
    for ce, nume in (("capitaluri", "EquityAttributableToOwnersOfParent"),
                     ("profit", "ProfitLossAttributableToOwnersOfParent")):
        v = []
        for atr, val in re.findall(r'<ix:nonFraction([^>]*name="ifrs-full:' + nume + r'"[^>]*)>([^<]*)<', xhtml):
            scale = int((re.search(r'scale="(-?\d+)"', atr) or [0, "0"])[1])
            x = Decimal(val.replace(",", "")) * Decimal(10) ** scale
            v.append(-x if 'sign="-"' in atr else x)
        if len(v) < 2:
            raise ValueError(f"ESEF: {nume}: {len(v)} valori")
        rez[ce] = (v[0], v[1])
    return rez


def verifica_esef(c: Cifre, e: dict, ce: str) -> int:
    """Gardianul 2: câte cifre egale (4); o diferență oprește."""
    for nume, pdf in (("capitaluri", (c.capitaluri, c.capitaluri_inainte)), ("profit", (c.profit, c.profit_inainte))):
        if pdf != e[nume]:
            raise ValueError(f"{ce}: {nume} {pdf} în PDF, {e[nume]} în ESEF")
    return 4


def potrivire_an_cu_an(cifre: dict, unitati: dict) -> tuple:
    """(câte egale, diferențele): coloana „anul trecut” a anului A față de raportul anului A−1, la precizia mai
    grosieră a celor două (gardianul 1)."""
    egale, dif = 0, []
    for (s, a), c in sorted(cifre.items()):
        p = cifre.get((s, a - 1))
        if p is None or (s, a - 1) not in unitati or c.capitaluri_inainte is None:
            continue
        prag = Decimal(max(unitati[(s, a)], unitati[(s, a - 1)])) / 2
        for ce, acum, atunci in (("capitaluri", c.capitaluri_inainte, p.capitaluri),
                                 ("profit", c.profit_inainte, p.profit)):
            if abs(acum - atunci) < prag:
                egale += 1
            else:
                dif.append((s, a - 1, ce, atunci, acum))
    return egale, dif


def cu_anul_dinainte(cifre: dict) -> dict:
    """Adaugă anul dinaintea listării, din coloana „anul trecut” a primului raport (`DIN_COLOANA_ANTERIOARA`)."""
    rez = dict(cifre)
    for (s, a), (sursa, _) in DIN_COLOANA_ANTERIOARA.items():
        c = cifre[sursa]
        rez[(s, a)] = Cifre(c.capitaluri_inainte, c.profit_inainte)
    return rez


def curs_sfarsit_an(cursuri, an: int):
    from mymoneylab.curs_bnr import IN_ZIUA
    return cursuri.curs("EUR", date(an, 12, 31), IN_ZIUA)


def _aduce(adresa: str) -> bytes:
    import urllib.request
    return _cu_reincercari(lambda: urllib.request.urlopen(
        urllib.request.Request(adresa, headers={"User-Agent": AGENT}), timeout=300).read())


def citeste_tot(rapoarte=RAPOARTE):
    """(cifre fără anul dinainte, câte verificate în ESEF) — fiecare fișier într-un dosar temporar al lui."""
    import io
    import tempfile
    import zipfile
    cifre, n_esef = {}, 0
    with tempfile.TemporaryDirectory(prefix="tmp-grupuri-") as dosar:
        for (s, a), r in sorted(rapoarte.items()):
            cale = f"{dosar}/{s}_{a}.pdf"
            with open(cale, "wb") as fo:
                fo.write(_aduce(r.pdf))
            cifre[(s, a)] = citeste_pdf(cale, s, a, r)
            if r.esef:
                z = zipfile.ZipFile(io.BytesIO(_aduce(r.esef)))
                pagini = [n for n in z.namelist() if re.search(r"\.x?html?$", n)]
                if len(pagini) != 1:
                    raise ValueError(f"{s} {a}: ESEF cu {len(pagini)} pagini xhtml")
                n_esef += verifica_esef(cifre[(s, a)], esef(z.read(pagini[0]).decode("utf-8")), f"{s} {a}")
    return cifre, n_esef


def scrie(cifre: dict, n_esef: int, cursuri, citit, cale=FISIER) -> tuple:
    import json
    from pathlib import Path
    unitati = {k: r.unitate for k, r in RAPOARTE.items()}
    egale, dif = potrivire_an_cu_an(cifre, unitati)
    toate = cu_anul_dinainte(cifre)
    randuri = []
    for (s, a), c in sorted(toate.items()):
        k = curs_sfarsit_an(cursuri, a)
        if (s, a) in RAPOARTE:
            r, din, publicat = RAPOARTE[(s, a)], "anul", RAPOARTE[(s, a)].publicat
        else:
            sursa, publicat = DIN_COLOANA_ANTERIOARA[(s, a)]
            r, din = RAPOARTE[sursa], "anul trecut, din raportul următor; folosit de la listare (prospectul)"
        randuri.append({"simbol": s, "an": a, "capitaluri": str((c.capitaluri * k.valoare).quantize(Decimal(1))),
                        "profit": str((c.profit * k.valoare).quantize(Decimal(1))),
                        "capitaluri_eur": str(c.capitaluri), "profit_eur": str(c.profit),
                        "curs_eur": str(k.valoare), "curs_publicat": k.publicat.isoformat(),
                        "publicat": publicat.isoformat(), "coloana": din,
                        "pagina_capitaluri": r.capitaluri[0], "pagina_profit": r.profit[0], "pdf": r.pdf,
                        "esef": r.esef})
    d = {"sursa": [LISTA.format(simbol=s) for s in ("DIGI", "PE")], "citit": citit.isoformat(),
         "nota": "Lei = euro × cursul BNR al ultimei zile a anului; cifrele grupului (consolidate), partea "
                 "acționarilor companiei-mamă (excepție); profitul net cu semn; pagina = pagina din fișierul PDF. "
                 "Formula și gardianul: fundamentale_grupuri.py.",
         "cifre": randuri,
         "an_cu_an": {"egale": egale, "diferite": [{"simbol": s, "an": a, "ce": ce, "publicat": str(x),
                                                    "un_an_mai_tarziu": str(y)} for s, a, ce, x, y in dif]},
         "esef": {"egale": n_esef}}
    Path(cale).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return egale, dif, randuri


def incarca(cale=FISIER) -> dict:
    """(simbol, an) → Cifre în lei (fără anul trecut)."""
    import json
    from pathlib import Path
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    if not d.get("sursa") or not d.get("cifre"):
        raise ValueError(f"{cale}: lipsesc sursa sau cifrele")
    return {(x["simbol"], x["an"]): Cifre(Decimal(x["capitaluri"]), Decimal(x["profit"])) for x in d["cifre"]}


def main(argv) -> int:
    from mymoneylab import curs_bnr
    cifre, n_esef = citeste_tot()
    egale, dif, randuri = scrie(cifre, n_esef, curs_bnr.incarca(), date.today())
    print(f"{len(cifre)} rapoarte citite (+{len(DIN_COLOANA_ANTERIOARA)} ani din coloana „anul trecut”); "
          f"an cu an: {egale} egale, {len(dif)} diferite; ESEF: {n_esef} egale")
    for x in randuri:
        print(f"  {x['simbol']} {x['an']}: averea netă {Decimal(x['capitaluri']) / 10**6:,.0f} mil. lei "
              f"({Decimal(x['capitaluri_eur']) / 10**6:,.3f} mil. euro, p. {x['pagina_capitaluri']}), profitul "
              f"{Decimal(x['profit']) / 10**6:,.0f} mil. lei ({Decimal(x['profit_eur']) / 10**6:,.3f} mil. euro, "
              f"p. {x['pagina_profit']}); curs {x['curs_eur']} ({x['curs_publicat']}); publicat {x['publicat']}")
    for s, a, ce, x, y in dif:
        print(f"  diferit {s} {a} {ce}: publicat {x}, un an mai târziu {y}")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
