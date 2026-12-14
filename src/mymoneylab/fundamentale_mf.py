"""Averea netă (capitalurile proprii) și profitul net pe ani, din formularele depuse la Ministerul Finanțelor, ca PDF pe
bvb.ro (pentru v2: strategia valorii, `docs/Strategii-actiuni.md`, „Valoarea”).

**Sursa.** Tabul „Informatii financiare” al paginii bvb.ro a acțiunii (`ADRESA`, o cerere înapoi pe butonul tabului)
are lista rapoartelor, cu coloana „Format MF (selectie indicatori)”: `/Bilanturi/«S»/«S»_A_«an».pdf` (anuale; `_S_`
semestriale). PDF-ul e formularul S1040 sau S1041 (raportarea contabilă anuală), cu text care se poate citi.
Cifrele sunt ale companiei singure (situațiile individuale), nu ale grupului.

**Ce se citește** (`citeste_pdf`). Formularul cu text: formularul 10 (bilanțul), rândul „CAPITALURI - TOTAL” (sau
„CAPITALURI PROPRII - TOTAL”, unde lipsesc rândurile patrimoniului), începutul și sfârșitul anului; formularul 20
(contul de profit și pierdere), rândurile „- profit” și „- pierdere” de sub „PROFITUL SAU PIERDEREA NET”, anul trecut
și anul curent; profitul net = profit − pierdere. Formularul dinamic (XFA, o singură pagină de text, datele în
XML-ul din PDF): blocul „Indc” (capitalurile, profitul cu semn), anul trecut din rândul cu aceeași valoare.
Fondurile care și-au schimbat simbolul au anii vechi sub simbolul vechi (`VECHI`).
**Datoriile** (12.11.2026, `docs/Cifre-la-data-lor.md`; pentru gradul de îndatorare, `grad_indatorare` = (D + G) /
averea netă): în formularul 10, rândul „TOTAL (rd. …)” de sub titlul „D. DATORII” (cel mult un an) și de sub „G.
DATORII” (mai mult de un an), ambele coloane (`datorii_text`); în forma dinamică cu 115 rânduri F10, rândurile R56 și
R69 (`XFA_DATORII`, identificate pe tabelul de text). Datorii necitite nu opresc averea netă și profitul: rămân goale,
cu motivul (`datorii_motiv`), apoi se completează din formularul anului următor, coloana „începutul anului”
(`completeaza_datorii`, 22.11.2026), cu adresa lui în `datorii_din`. Gardienii 2 și 3 de mai jos le cuprind și pe ele
(gardianul 3, numai pe cele citite din formularul anului lor).

**Gardianul:**
  0. anul scris în formular (pe prima pagină „31 decembrie «an»”, în XML `an_r`) = anul din numele fișierului;
     altfel formularul nu se citește (SFG_A_2020.pdf e formularul pe 2019);
  1. prima pagină (blocul „Indicatori”) față de formularele 10 și 20: o diferență se numără și se arată, nu
     oprește; cifra e a formularelor (situațiile propriu-zise). 8.11.2026: BRK 2016 (30 de lei), BRK 2019 (407.650
     de lei), LION 2024 (1 leu), toate la profit;
  2. pe 2023–2025, cifrele = tabelul de text al paginii („Capitaluri proprii - Total”, „Rezultat net”), unde
     există; o diferență oprește, fără fișier scris. 8.11.2026: 33 din 33;
  3. formularul anului A, coloana „anul trecut” = formularul anului A−1: o diferență se numără și se arată (o
     retratare), nu oprește; se ia cifra publicată atunci, din formularul anului A−1. 8.11.2026: 401 egale, 30
     diferite (SNG, SNN, TGN în 2018 și 2024, IMP, TRP; câțiva lei la ATB, M, TRANSI; BNET 2023).
Un formular de altă formă nu se citește și apare în `necitite`, cu motivul; o formă nouă cere o probă nouă.
8.11.2026: 263 de formulare găsite pe 2016–2025, 254 citite; 9 dinamice cu blocul „Indc” gol (AROBS 2022, BNET
2016–2019, ROCE 2025, SAFE 2020–2022); negăsite pe bvb.ro: BVB 2024, INFINITY 2025.

`py -m mymoneylab.fundamentale_mf`: citește paginile și formularele, verifică și scrie `FISIER`.
`py -m mymoneylab.fundamentale_mf --adauga RRC`: numai simbolurile date (fișele din afara universului strategiilor,
`inventar_firme.IN_AFARA`), puse în `FISIER` lângă celelalte (`adauga`); recitirea întreagă le păstrează (`adaugate`).
21.11.2026, RRC: 10 formulare (2016–2025), datoriile necitite pe 2016–2018 (formular dinamic cu 112–114 rânduri).
"""
import re
from dataclasses import dataclass
from decimal import Decimal

ADRESA = "https://bvb.ro/FinancialInstruments/Details/FinancialInstrumentsDetails.aspx?s={simbol}"
PDF = "https://bvb.ro/Bilanturi/{simbol}/{simbol}_A_{an}.pdf"
_NUMAR = re.compile(r"-?\d{1,3}(?:\.\d{3})*")
_RAND = re.compile(r"\d{1,3}")
_RAND_LA_CAPAT = re.compile(r"\s{2,}\d{1,3}$")


@dataclass(frozen=True)
class Cifre:
    capitaluri: Decimal            # sfârșitul anului
    profit: Decimal                # profitul net al anului (negativ: pierdere)
    capitaluri_inainte: Decimal | None = None   # începutul anului (= sfârșitul anului trecut), din formularul 10
    profit_inainte: Decimal | None = None       # anul trecut, din formularul 20
    prima_pagina: tuple | None = None           # (capitaluri, profit) din blocul „Indicatori”, unde există
    datorii_scurt: Decimal | None = None        # D, datoriile pe cel mult un an, sfârșitul anului (formularul 10)
    datorii_lung: Decimal | None = None         # G, datoriile pe mai mult de un an, sfârșitul anului
    datorii_scurt_inainte: Decimal | None = None    # aceleași, începutul anului
    datorii_lung_inainte: Decimal | None = None
    datorii_motiv: str | None = None            # de ce lipsesc datoriile, când lipsesc
    datorii_din: str | None = None              # completate din formularul anului următor (adresa lui), coloana
                                                # „începutul anului” (`completeaza_datorii`)


def _n(x: str) -> Decimal:
    return Decimal(x.replace(".", ""))


def _e_rand(x: str) -> bool:
    """Un număr care nu poate fi valoare, deci e număr de rând: de cel puțin 10, sau cu zero în față („08”)."""
    return bool(_RAND.fullmatch(x)) and (int(x) >= 10 or (len(x) > 1 and x.startswith("0")))


def _valori_dupa(linii: list, i: int, simbol: str, ce: str) -> list:
    """(anul trecut, anul curent) ale rândului cu eticheta la `i`. După etichetă (și liniile formulei) vin numărul
    rândului, apoi cele două valori; după ele poate urma direct numărul rândului următor. Unele forme au două
    numerotări („101”, „100”; „83”, „69”; în forma prescurtată „13”, „08”): un al doilea număr fără puncte, de cel
    puțin 10 sau cu zero în față (o valoare nu începe cu zero), urmat de încă două, e tot un număr de rând (o valoare
    sub 1.000 de lei, alta decât 0, ar fi luată greșit; tabelul de text și potrivirea an cu an o prind). „08” trecea
    drept valoare până pe 22.11.2026: GREEN 2024 avea profitul anului 2023 (243.581 în loc de 795.185 lei; verificarea
    cifrelor firmei, un document de lucru privat). Când numărul rândului e la capătul
    etichetei, urmează direct valorile."""
    j = i + 1
    while j < len(linii) and not _NUMAR.fullmatch(linii[j]):
        j += 1
    nr = []
    while j < len(linii) and _NUMAR.fullmatch(linii[j]) and len(nr) < 4:
        nr.append(linii[j])
        j += 1
    if _RAND_LA_CAPAT.search(linii[i]):
        val = nr[:2]
    elif len(nr) >= 4 and _RAND.fullmatch(nr[1]) and _e_rand(nr[0]) and _e_rand(nr[1]):
        val = nr[2:4]
    else:
        val = nr[1:3]
    if len(val) != 2 or not _RAND.fullmatch(nr[0] if not _RAND_LA_CAPAT.search(linii[i]) else "0"):
        raise ValueError(f"{simbol}: „{ce}”: numerele rândului {nr}, nu numărul rândului și două valori")
    return [_n(x) for x in val]


_PROFIT = re.compile(r"-\s*profit\b", re.I)
_PIERDERE = re.compile(r"-\s*pierdere\b", re.I)


def _primul(linii: list, de_la: int, tipar: re.Pattern, simbol: str) -> int:
    k = next((k for k in range(de_la, min(de_la + 12, len(linii))) if tipar.match(linii[k])), None)
    if k is None:
        raise ValueError(f"{simbol}: formularul 20: „{tipar.pattern}” lipsește sub „PROFITUL SAU PIERDEREA NET”")
    return k


_SECTIUNE = re.compile(r"^[A-Z]\.\s")


def datorii_text(linii: list, simbol: str) -> tuple:
    """((D început, D sfârșit), (G început, G sfârșit)) din formularul 10: rândul „TOTAL (rd. …)” care urmează primul
    după titlul „D. DATORII” și după „G. DATORII”, înainte de secțiunea următoare („E.”, „H.”). Lipsă: ValueError."""
    rez = []
    for lit in ("D", "G"):
        i = next((i for i, x in enumerate(linii) if x.upper().startswith(f"{lit}. DATORII")), None)
        if i is None:
            raise ValueError(f"{simbol}: formularul 10: lipsește titlul „{lit}. DATORII”")
        k = next((k for k in range(i + 1, min(i + 120, len(linii)))
                  if linii[k].upper().startswith("TOTAL (RD") or _SECTIUNE.match(linii[k])), None)
        if k is None or not linii[k].upper().startswith("TOTAL (RD"):
            raise ValueError(f"{simbol}: formularul 10: „TOTAL (rd. …)” lipsește sub „{lit}. DATORII”")
        rez.append(tuple(_valori_dupa(linii, k, simbol, f"{lit}. DATORII, total")))
    return tuple(rez)


def _cu_datorii(c: Cifre, citeste) -> Cifre:
    from dataclasses import replace
    try:
        (d0, d1), (g0, g1) = citeste()
    except ValueError as e:
        return replace(c, datorii_motiv=str(e))
    return replace(c, datorii_scurt=d1, datorii_lung=g1, datorii_scurt_inainte=d0, datorii_lung_inainte=g0)


def din_texte(pagini: list[str], simbol: str) -> Cifre:
    """`Cifre` din textul paginilor PDF-ului: formularele 10 și 20; prima pagină, alături (gardianul 1)."""
    m = re.search(r"Capitaluri - total\s*\n\s*(-?[\d.]+)\s*\n\s*Profit/ pierdere\s*\n\s*(-?[\d.]+)", pagini[0])
    p1 = (_n(m.group(1)), _n(m.group(2))) if m else None
    cap10 = cap_proprii = prof20 = None
    linii = [x.strip() for t in pagini[1:] for x in t.splitlines()]     # un rând se poate rupe pe pagina următoare
    for i, x in enumerate(linii):
        if cap10 is None and x.startswith("CAPITALURI - TOTAL"):
            cap10 = _valori_dupa(linii, i, simbol, "CAPITALURI - TOTAL")
        if cap_proprii is None and x.startswith("CAPITALURI PROPRII - TOTAL"):
            cap_proprii = _valori_dupa(linii, i, simbol, "CAPITALURI PROPRII - TOTAL")
        if prof20 is None and "PROFITUL SAU PIERDEREA NET" in x.upper():
            k = _primul(linii, i, _PROFIT, simbol)
            pr = _valori_dupa(linii, k, simbol, "- profit")
            k = _primul(linii, k + 1, _PIERDERE, simbol)
            pi = _valori_dupa(linii, k, simbol, "- pierdere")
            prof20 = [pr[0] - pi[0], pr[1] - pi[1]]
    cap10 = cap10 or cap_proprii          # formele fără rândurile patrimoniului au numai „CAPITALURI PROPRII - TOTAL”
    if cap10 is None or prof20 is None:
        raise ValueError(f"{simbol}: lipsește {'formularul 10' if cap10 is None else 'formularul 20'}")
    return _cu_datorii(Cifre(cap10[1], prof20[1], cap10[0], prof20[0], p1), lambda: datorii_text(linii, simbol))


def _randuri_xfa(radacina, formular: str) -> list:
    """(C1, C2) ale rândurilor `Rxx` din tabelul formularului (`F10`, `F20`); o celulă goală e None."""
    rez = []
    for f in radacina.iter(formular):
        for r in f.iter():
            if re.fullmatch(r"R\d+", r.tag):
                c = {x.tag: (x.text or "").strip() for x in r}
                if "C1" in c and "C2" in c:
                    rez.append(tuple(Decimal(c[k]) if re.fullmatch(r"-?\d+", c[k]) else None for k in ("C1", "C2")))
    return rez


def din_xfa(datasets: bytes, simbol: str) -> Cifre:
    """`Cifre` dintr-un formular dinamic (XFA), unde textul nu e pe pagină: blocul „Indc” (capitalurile, profitul cu
    semn, capitalul subscris) e prima pagină; anul trecut, din rândul formularului 10 sau 20 cu aceeași valoare pe
    anul curent (coloana C2; la pierdere, rândul pierderii, cu valoarea fără semn). Un bloc gol oprește."""
    import xml.etree.ElementTree as ET
    rad = ET.fromstring(datasets)
    indc = [(c.text or "").strip() for e in rad.iter("Indc") for c in e]
    if len(indc) < 2 or not all(re.fullmatch(r"-?\d+", x) for x in indc[:2]):
        raise ValueError(f"{simbol}: formular dinamic cu blocul „Indc” gol: {indc}")
    cap, prof = Decimal(indc[0]), Decimal(indc[1])

    def inainte(formular, valoare, semn=1):
        c1 = {r[0] for r in _randuri_xfa(rad, formular) if r[1] == valoare}
        if len(c1) != 1:
            return None
        x = c1.pop()
        return None if x is None else semn * x

    cap0 = inainte("F10", cap)
    prof0 = inainte("F20", prof) if prof > 0 else inainte("F20", -prof, -1) if prof < 0 else None
    if prof0 == 0:
        prof0 = None            # anul trecut cu semn schimbat: rândul găsit e celălalt (profit sau pierdere)
    return _cu_datorii(Cifre(cap, prof, cap0, prof0, (cap, prof)), lambda: datorii_xfa(rad, simbol))


# Formularul dinamic cu 115 rânduri în F10: totalul D e R56, totalul G e R69 (nu numerotarea tipărită, 57 și 69),
# identificate pe AROBS 2023, SAFE 2024, ROCE 2024, egale la leu cu tabelul de text bvb.ro (12.11.2026).
XFA_DATORII = {115: ("R56", "R69")}


def datorii_xfa(rad, simbol: str) -> tuple:
    f10 = next(rad.iter("F10"), None)
    randuri = {} if f10 is None else {r.tag: {c.tag: (c.text or "").strip() for c in r}
                                      for r in f10.iter() if re.fullmatch(r"R\d+", r.tag)}
    if len(randuri) not in XFA_DATORII:
        raise ValueError(f"{simbol}: formular dinamic cu {len(randuri)} rânduri în F10, formă neprobată pentru datorii")
    rez = []
    for r in XFA_DATORII[len(randuri)]:
        v = [randuri[r].get(c, "") for c in ("C1", "C2")]
        rez.append(tuple(Decimal(x) if re.fullmatch(r"-?\d+", x) else Decimal(0) if x == "" else None for x in v))
        if None in rez[-1]:
            raise ValueError(f"{simbol}: formular dinamic, rândul {r}: {v}")
    return tuple(rez)


def anul_textului(pagina1: str) -> set:
    return set(re.findall(r"31\s*(?:decembrie|\.12\.)\s*(\d{4})", pagina1))


def anul_semestrului(pagina1: str) -> set:
    """Anii din „Data raportarii 30.06.«an»” (formularul semestrial S1045)."""
    return set(re.findall(r"30\s*\.\s*06\s*\.\s*(\d{4})", pagina1))


def anul_xfa(datasets: bytes) -> set:
    import xml.etree.ElementTree as ET
    return {(e.text or "").strip() for e in ET.fromstring(datasets).iter("an_r")}


def citeste_pdf(cale, simbol: str, an: int | None = None, semestru: bool = False) -> Cifre:
    """`Cifre` din PDF; cu `an`, formularul trebuie să spună același an (SFG_A_2020.pdf e formularul pe 2019). Cu
    `semestru`, formularul semestrial: anul din „30.06.«an»”; „profit” e al semestrului I, „profit_inainte” al
    semestrului I din anul trecut, din același formular."""
    import pymupdf
    with pymupdf.open(cale) as d:
        pagini = [p.get_text() for p in d]
    if len(pagini) > 2:
        ani = (anul_semestrului if semestru else anul_textului)(pagini[0])
        citeste = lambda: din_texte(pagini, simbol)
    else:
        from pypdf import PdfReader
        x = PdfReader(cale).trailer["/Root"]["/AcroForm"]["/XFA"]
        parti = {x[i]: x[i + 1].get_object().get_data() for i in range(0, len(x), 2)}
        ani, citeste = anul_xfa(parti["datasets"]), lambda: din_xfa(parti["datasets"], simbol)
    if an is not None and ani != {str(an)}:
        raise ValueError(f"{simbol}: formularul anului {an} spune {sorted(ani) or 'niciun an'}")
    return citeste()


def tabel_text(pagina: str) -> dict[int, dict]:
    """An → {"capitaluri", "profit", "datorii_scurt", "datorii_lung"} din tabelul de text al tabului „Informatii financiare” (cele care există)."""
    from mymoneylab.emisiuni_bvb import _text
    i = pagina.find(">Rezultat net<")
    if i < 0:
        return {}
    k, e = pagina.rfind("<table", 0, i), pagina.find("</table>", i)
    randuri = [[_text(x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
               for r in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina[k:e], re.S)]
    ani = [int(a) for a in randuri[0][1:]]
    rez = {a: {} for a in ani}
    for r in randuri[1:]:
        cheie = {"Capitaluri proprii - Total": "capitaluri", "Rezultat net": "profit",
                 "Datorii ce trebuie platite intr-o perioada de un an - Total": "datorii_scurt",
                 "Datorii ce trebuie platite intr-o perioada mai mare de un an - Total": "datorii_lung"}.get(r[0])
        if cheie:
            for a, v in zip(ani, r[1:]):
                if _NUMAR.fullmatch(v):
                    rez[a][cheie] = _n(v)
    return rez


# Cele 40 de acțiuni care au fost între cele mai tranzacționate 20 la vreun sfârșit de lună, 1.2017–10.2026
# (universul strategiilor; numărate pe 8.11.2026, pe istoricul din `istoric_actiuni`). Fără FP (`tinta_actiuni.FARA`).
SIMBOLURI = ("TLV", "SNP", "SNG", "BRD", "TGN", "EL", "M", "SNN", "DIGI", "TEL", "EVER", "EBS", "TRP", "WINE", "COTE",
             "INFINITY", "SFG", "TTS", "ONE", "LION", "TRANSI", "AQ", "LONG", "H2O", "AROBS", "PE", "ATB", "BVB",
             "ALR", "BRK", "BNET", "OIL", "TBM", "SAFE", "CFH", "EAI", "ELGS", "IMP", "CMP", "ROCE")
VECHI = {"LION": "SIF1", "EVER": "SIF2", "TRANSI": "SIF3", "LONG": "SIF4", "INFINITY": "SIF5"}
ANI = range(2016, 2026)
FISIER = __import__("pathlib").Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "fundamentale.json"
AGENT = "Mozilla/5.0 (MyMoneyLab; uz personal)"


def _deschizator():
    import http.cookiejar
    import urllib.request
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    op.addheaders = [("User-Agent", AGENT)]
    return op


def _cu_reincercari(f, *a):
    import time
    for i in range(4):
        try:
            return f(*a)
        except OSError:
            if i == 3:
                raise
            time.sleep(5 * (i + 1))


def pagina_financiara(simbol: str) -> str:
    """Tabul „Informatii financiare”: pagina, apoi cererea înapoi pe butonul tabului, cu câmpurile ascunse."""
    import urllib.parse
    import urllib.request
    op, adresa = _deschizator(), ADRESA.format(simbol=simbol)
    p = op.open(adresa, timeout=60).read().decode("utf-8", "replace")
    buton = re.search(r'<input[^>]*value="Informatii financiare"[^>]*>', p)
    if not buton:
        return ""
    camp = {}
    for x in re.findall(r'<input[^>]*type="hidden"[^>]*>', p):
        n, v = re.search(r'name="([^"]+)"', x), re.search(r'value="([^"]*)"', x)
        if n:
            camp[n.group(1)] = v.group(1) if v else ""
    camp[re.search(r'name="([^"]+)"', buton.group(0)).group(1)] = "Informatii financiare"
    cerere = urllib.request.Request(adresa, data=urllib.parse.urlencode(camp).encode())
    return op.open(cerere, timeout=60).read().decode("utf-8", "replace")


def anii_pdf(pagina: str, simbol: str, fel: str = "A") -> list[int]:
    """Anii formularelor din listă: `fel` „A” anuale, „S” semestriale."""
    return sorted({int(a) for a in re.findall(rf"Bilanturi/{simbol}/{simbol}_{fel}_(\d{{4}})\.pdf", pagina)})


def completeaza_datorii(cifre: dict, surse: dict) -> dict:
    """Unde datoriile anului A n-au putut fi citite din formularul lui (de pildă formularul dinamic cu 112–114 rânduri),
    le ia din formularul anului A+1, coloana „începutul anului” (= sfârșitul anului A), cu adresa lui în `datorii_din`
    (hotărârea autorului, 22.11.2026, pe golurile găsite la verificarea cifrelor firmei: TEL 2016, COTE 2018, OIL 2016,
    PTR 2017; un document de lucru privat). Cifra e cea scrisă un an mai târziu: o retratare
    ar intra aici, nu cifra publicată atunci; de aceea anii completați nu intră în potrivirea an cu an (gardianul 3)."""
    from dataclasses import replace
    rez = dict(cifre)
    for (s, a), c in cifre.items():
        u = cifre.get((s, a + 1))
        if (c.datorii_scurt is None and u is not None and u.datorii_scurt_inainte is not None
                and u.datorii_lung_inainte is not None):
            rez[(s, a)] = replace(c, datorii_scurt=u.datorii_scurt_inainte, datorii_lung=u.datorii_lung_inainte,
                                  datorii_din=surse[(s, a + 1)])
    return rez


def potrivire_an_cu_an(cifre: dict) -> tuple[int, list]:
    """(câte egale, diferențele) între coloana „anul trecut” a anului A și formularul anului A−1 (gardianul 3).
    Datoriile completate din formularul anului următor (`datorii_din`) nu se compară: ar fi cifra cu ea însăși."""
    egale, dif = 0, []
    for (s, a), c in sorted(cifre.items()):
        p = cifre.get((s, a - 1))
        if p is None:
            continue
        cu_datorii = p.datorii_din is None
        for ce, acum, atunci in (("capitaluri", c.capitaluri_inainte, p.capitaluri),
                                 ("profit", c.profit_inainte, p.profit),
                                 ("datorii_scurt", c.datorii_scurt_inainte if cu_datorii else None, p.datorii_scurt),
                                 ("datorii_lung", c.datorii_lung_inainte if cu_datorii else None, p.datorii_lung)):
            if acum is None or atunci is None:
                continue
            if acum == atunci:
                egale += 1
            else:
                dif.append((s, a, ce, atunci, acum))
    return egale, dif


def citeste_tot(simboluri=SIMBOLURI, ani=ANI):
    """(cifre: (simbol, an) → Cifre, surse, necitite: (simbol, an) → motiv, tabele: simbol → tabelul de text)."""
    import tempfile
    import urllib.request
    cifre, surse, necitite, tabele = {}, {}, {}, {}
    with tempfile.TemporaryDirectory(prefix="tmp-mf-") as dosar:
        for s in simboluri:
            pagina = _cu_reincercari(pagina_financiara, s)
            tabele[s] = tabel_text(pagina)
            are = {a: s for a in anii_pdf(pagina, s)}
            if s in VECHI:
                v = VECHI[s]
                for a in anii_pdf(_cu_reincercari(pagina_financiara, v), v):
                    are.setdefault(a, v)
            for a in ani:
                if a not in are:
                    continue
                adresa = PDF.format(simbol=are[a], an=a)
                cale = f"{dosar}/{are[a]}_A_{a}.pdf"
                try:
                    b = _cu_reincercari(lambda: urllib.request.urlopen(
                        urllib.request.Request(adresa, headers={"User-Agent": AGENT}), timeout=120).read())
                except OSError as e:
                    necitite[(s, a)] = f"negăsit pe bvb.ro ({e})"
                    continue
                with open(cale, "wb") as fo:
                    fo.write(b)
                try:
                    cifre[(s, a)], surse[(s, a)] = citeste_pdf(cale, s, a), adresa
                except Exception as e:                   # orice formă necunoscută: formularul nu se citește
                    necitite[(s, a)] = str(e)
    cifre = completeaza_datorii(cifre, surse)
    for s, t in tabele.items():                          # gardianul 2
        for a, d in t.items():
            c = cifre.get((s, a))
            for ce in ("capitaluri", "profit", "datorii_scurt", "datorii_lung"):
                if c is not None and ce in d and getattr(c, ce) is not None and d[ce] != getattr(c, ce):
                    raise ValueError(f"{s} {a}: {ce} {getattr(c, ce)} în formular, {d[ce]} în tabelul de text")
    return cifre, surse, necitite, tabele


def _datorii_json(c: Cifre) -> dict:
    if c.datorii_scurt is None:
        return {"datorii_lipsa": c.datorii_motiv}
    return {"datorii_scurt": str(c.datorii_scurt), "datorii_lung": str(c.datorii_lung),
            **({"datorii_din": c.datorii_din, "datorii_lipsa_in_formular": c.datorii_motiv} if c.datorii_din else {})}


def scrie(cifre: dict, surse: dict, necitite: dict, citit, cale=FISIER):
    import json
    from pathlib import Path
    egale, dif = potrivire_an_cu_an(cifre)
    d = {"sursa": [ADRESA, PDF], "citit": citit.isoformat(),
         "nota": "Lei; situațiile individuale; profitul net cu semn. Formula și gardianul: fundamentale_mf.py.",
         "cifre": [{"simbol": s, "an": a, "capitaluri": str(c.capitaluri), "profit": str(c.profit),
                    **_datorii_json(c),
                    "pdf": surse[(s, a)]} for (s, a), c in sorted(cifre.items())],
         "necitite": [{"simbol": s, "an": a, "motiv": m} for (s, a), m in sorted(necitite.items())],
         "an_cu_an": {"egale": egale, "diferite": [{"simbol": s, "an": a, "ce": ce, "publicat": str(x),
                                                    "un_an_mai_tarziu": str(y)} for s, a, ce, x, y in dif]}}
    afara = sorted({s for s, _ in cifre} - set(SIMBOLURI))   # adăugate cu `--adauga`: rămân la recitirea următoare
    if afara:
        d["adaugate"] = {s: citit.isoformat() for s in afara}
    Path(cale).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return egale, dif


def simboluri_citite(cale=FISIER) -> tuple:
    """`SIMBOLURI` plus simbolurile adăugate cu `--adauga` (fișele din afara universului: RRC, PTR, GREEN). Aceeași
    listă o citesc ziua publicării (`publicare`), numărul de acțiuni (`numar_actiuni`) și formularele pe semestru
    (`profit_12_luni`): până pe 22.11.2026 citeau numai `SIMBOLURI`, iar la RRC, PTR și GREEN fișa arăta ziua de
    rezervă 1 mai în loc de data raportului și niciun P/E la sfârșitul anului (verificarea cifrelor firmei,
    un document de lucru privat)."""
    import json
    from pathlib import Path
    try:
        adaugate = tuple(json.loads(Path(cale).read_text(encoding="utf-8")).get("adaugate", {}))
    except (OSError, ValueError):
        adaugate = ()
    return SIMBOLURI + tuple(s for s in adaugate if s not in SIMBOLURI)


def grad_indatorare(c: Cifre) -> Decimal | None:
    """(D + G) / averea netă; None fără datorii citite sau cu averea netă ≤ 0 (acolo raportul nu are sens)."""
    if c is None or c.datorii_scurt is None or c.datorii_lung is None or c.capitaluri <= 0:
        return None
    return (c.datorii_scurt + c.datorii_lung) / c.capitaluri


def incarca(cale=FISIER) -> dict:
    """(simbol, an) → Cifre (fără anul trecut; datoriile, unde au fost citite)."""
    import json
    from pathlib import Path
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    if not d.get("sursa") or not d.get("cifre"):
        raise ValueError(f"{cale}: lipsesc sursa sau cifrele")
    return {(x["simbol"], x["an"]): Cifre(Decimal(x["capitaluri"]), Decimal(x["profit"]),
                                         datorii_scurt=Decimal(x["datorii_scurt"]) if "datorii_scurt" in x else None,
                                         datorii_lung=Decimal(x["datorii_lung"]) if "datorii_lung" in x else None,
                                         datorii_motiv=x.get("datorii_lipsa"), datorii_din=x.get("datorii_din"))
            for x in d["cifre"]}


def adauga(cifre: dict, surse: dict, necitite: dict, citit, cale=FISIER) -> tuple[int, list]:
    """Pune în fișierul scris de `scrie` numai simbolurile citite acum (fișele din afara universului strategiilor,
    `inventar_firme.IN_AFARA`), fără să le recitească pe celelalte: rândurile lor vechi (cifre, necitite, an cu an)
    se înlocuiesc, restul rămâne. Gardianul 3 se socotește pe simbolurile noi și se adaugă la numărătoare."""
    import json
    from pathlib import Path
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    noi = {s for s, _ in cifre} | {s for s, _ in necitite}
    egale, dif = potrivire_an_cu_an(cifre)
    nou = {"cifre": [{"simbol": s, "an": a, "capitaluri": str(c.capitaluri), "profit": str(c.profit),
                      **_datorii_json(c),
                      "pdf": surse[(s, a)]} for (s, a), c in sorted(cifre.items())],
           "necitite": [{"simbol": s, "an": a, "motiv": m} for (s, a), m in sorted(necitite.items())]}
    for cheie in ("cifre", "necitite"):
        d[cheie] = sorted([x for x in d.get(cheie, []) if x["simbol"] not in noi] + nou[cheie],
                          key=lambda x: (x["simbol"], x["an"]))
    ac = d.setdefault("an_cu_an", {"egale": 0, "diferite": []})
    ac["diferite"] = [x for x in ac.get("diferite", []) if x["simbol"] not in noi] + [
        {"simbol": s, "an": a, "ce": ce, "publicat": str(x), "un_an_mai_tarziu": str(y)} for s, a, ce, x, y in dif]
    pe_simbol = ac.setdefault("egale_adaugate", {})          # câte egale a adus fiecare simbol adăugat
    for s in noi:
        ac["egale"] -= pe_simbol.get(s, 0)
        pe_simbol[s] = potrivire_an_cu_an({k: c for k, c in cifre.items() if k[0] == s})[0]
        ac["egale"] += pe_simbol[s]
    d.setdefault("adaugate", {}).update({s: citit.isoformat() for s in noi})
    Path(cale).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return egale, dif


def main(argv) -> int:
    import sys
    from datetime import date
    if argv[:1] == ["--adauga"]:
        cifre, surse, necitite, _ = citeste_tot(tuple(argv[1:]))
        egale, dif = adauga(cifre, surse, necitite, date.today())
        print(f"{', '.join(argv[1:])}: {len(cifre)} formulare citite, {len(necitite)} necitite; an cu an: {egale} "
              f"egale, {len(dif)} diferite: " + "; ".join(f"{s} {a} {ce} {x} → {y}" for s, a, ce, x, y in dif))
        for (s, a), c in sorted(cifre.items()):
            if c.datorii_scurt is None:
                print(f"  datorii necitite {s} {a}: {c.datorii_motiv}")
            elif c.datorii_din:
                print(f"  datorii {s} {a}, din formularul anului următor: {c.datorii_scurt} + {c.datorii_lung}")
        return 0
    cifre, surse, necitite, tabele = citeste_tot(simboluri_citite())
    egale, dif = scrie(cifre, surse, necitite, date.today())
    in_tabel = sum(1 for s, t in tabele.items() for a, d in t.items() if (s, a) in cifre for _ in d)
    print(f"{len(cifre)} formulare citite, {len(necitite)} necitite; tabelul de text: {in_tabel} cifre egale; "
          f"an cu an: {egale} egale, {len(dif)} diferite; prima pagină diferită: "
          + ", ".join(f"{s} {a}" for (s, a), c in sorted(cifre.items())
                      if c.prima_pagina and c.prima_pagina != (c.capitaluri, c.profit)))
    for (s, a), m in sorted(necitite.items()):
        print(f"  necitit {s} {a}: {m}")
    fara = [s for s in SIMBOLURI if not any(k[0] == s for k in cifre)]
    print("fără niciun formular: " + ", ".join(fara))
    cu = {k: c for k, c in cifre.items() if c.datorii_scurt is not None}
    in_t = sum(1 for s, t in tabele.items() for a, d in t.items() if (s, a) in cu for ce in ("datorii_scurt",
                                                                                              "datorii_lung") if ce in d)
    print(f"datoriile: citite în {len(cu)} formulare din {len(cifre)}; egale cu tabelul de text: {in_t} cifre")
    for (s, a), c in sorted(cifre.items()):
        if c.datorii_scurt is None:
            print(f"  datorii necitite {s} {a}: {c.datorii_motiv}")
        elif c.datorii_din:
            print(f"  datorii {s} {a}, din formularul anului următor: {c.datorii_scurt} + {c.datorii_lung}")
    print("gradul de îndatorare, (D + G) / averea netă, pe ultimul an citit al fiecărei companii:")
    ultim = {}
    for (s, a), c in sorted(cifre.items()):
        ultim[s] = (a, c)
    rand = sorted(ultim.items(), key=lambda x: (grad_indatorare(x[1][1]) is None, -(grad_indatorare(x[1][1]) or 0)))
    for s, (a, c) in rand:
        g = grad_indatorare(c)
        motiv = ("averea netă ≤ 0" if c.capitaluri <= 0 else "datorii necitite") if g is None else f"{float(g):.2f}"
        print(f"  {s} {a}: {motiv}")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
