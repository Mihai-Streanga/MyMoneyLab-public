"""Zona 11: istoricul de tranzacționare de pe bvb.ro, descărcat din cod, pe toate emisiunile.

**Sursa, din 4.11.2026: API-ul brokerului** (`descarca_api.py`, recomandarea aprobată): sarcinile programate și
butonul din pagină iau istoricul și tranzacțiile din API, în aceleași fișiere și în aceeași formă; registrul de ordine
rămâne de pe pagina de mai jos (`registru_bvb`), fiindcă `Level2` omite niveluri bid. Restul modulului e rezerva
(`--bvb`), neschimbată: pornită de mână, nu singură, când API-ul nu merge.

Pagina instrumentului (`ADRESA`) are tabul „Tranzactionare”, deschis printr-un postback ASP.NET (numele
butonului se schimbă la fiecare încărcare, deci se ia din pagină). În tab, tabelul `gvSummar` e
„Istoric tranzactionare” pe ultimele 6 luni: aceleași coloane ca fișierul xlsx pe care îl exportă butonul
paginii, cu numerele scrise ca pe ecran („15.577,66”, „100,6511”). Se păstrează neschimbat numai
tabelul, în `date/piata/bvb/istoric/descarcari/«AAAA-LL-ZZ»/«simbol».html`, câte un dosar pe zi de
descărcare, cu `sursa.json` alături. Din aceeași pagină, două lucruri care nu se pot lua în urmă:
registrul de ordine (tabelul `gvMMOrderBook`, primele 5 niveluri, „Bid Vol, Bid, Ask, Ask Vol”), în
`«zi»/registru/«simbol».html`, și tranzacțiile zilei cu ora la secundă (linkul „Descarcare rapida”, CSV,
cere sesiunea paginii și antetul Referer), în `«zi»/tranzactii/«simbol».csv`, octet cu octet. Execuțiile
licitației de deschidere au ora 10:00:00.

`citeste_html` îl citește în aceleași `Zi` ca `istoric_bvb.citeste`; o celulă cu altă formă oprește
citirea. Gardianul de completitudine numără rândurile `<tr>` din fragmentul brut.

`py -m mymoneylab.descarca_bvb [SIMBOL ...]`: fără simboluri, toate emisiunile din 2025 încoace, în lei,
listate și încă nescadente (`emisiuni_bvb.tranzactionabile`). `--seara` (sarcina programată, 19:00, 19:45 și
22:00): numai în zilele de bursă; întâi adaugă emisiunile noi de pe pagina „Bonds” (`emisiuni_bvb`),
apoi numai emisiunile încă fără toate trei fișierele de azi; o linie în `descarcari/jurnal.txt`. Din istoric păstrează numai rândurile zilei
(`randurile_zilei`: același fragment, fără celelalte rânduri; zero rânduri când emisiunea n-a avut
tranzacții), iar tabelul întreg la prima descărcare a emisiunii din luna calendaristică (`intreg_luna`),
ca verificare: pe zilele comune cifrele coincid. Istoricul fiecărei emisiuni crește zi cu zi.
Descărcarea de dimineață (`«zi»/dimineata/`, 10:15) s-a oprit pe 18.11.2026 (relansarea, etapa A); dosarele ei
rămân pe disc și se citesc ca înainte. În ședință, datele vin la cerere, din pagină (`descarca_la_cerere`).
Sarcina pornește și la prima pornire a calculatorului după o oră ratată (cererea autorului), deci ora se verifică:
seara numai după închidere (`INCHIDEREA`); înainte, o linie în jurnal și nimic descărcat (o seară pornită dimineața
ar marca ziua completă fără rândurile ei). Seara,
din API, și titlurile din portofoliu care nu sunt printre emisiuni (acțiuni, ETF-uri: `titlurile_serii`), în
`DESCARCARI_TITLURI`.
"""
import http.cookiejar
import json
import re
import socket
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, time as ora, timedelta
from decimal import Decimal
from pathlib import Path

from mymoneylab import emisiuni, emisiuni_bvb, broker, zile_bursa
from mymoneylab.istoric_bvb import ANTET, DOSAR, Istoric, Zi

ADRESA = "https://bvb.ro/FinancialInstruments/Details/FinancialInstrumentsDetails.aspx?s={simbol}"
DESCARCARI = DOSAR / "descarcari"
DESCARCARI_TITLURI = DOSAR.parent / "titluri" / "descarcari"   # titlurile din portofoliu care nu sunt Fidelis
PAUZA = 2.0                    # secunde între emisiuni
DIMINEATA = "dimineata"        # subdosarul descărcării de la 10:15
LA_CERERE = "la-cerere"        # `«zi»/la-cerere/HHMMSS/`: descărcările din pagină, în ședință (cererea autorului)
DESCHIDEREA, INCHIDEREA = ora(10, 0), ora(18, 0)   # ședința REGT 10:00–17:45, cu licitația de închidere
AGENT = "Mozilla/5.0 (MyMoneyLab; uz personal)"

_TABEL = re.compile(r'<table[^>]*id="gvSummar".*?</table>', re.S)
_REGISTRU = re.compile(r'<table[^>]*id="gvMMOrderBook".*?</table>', re.S)
TRANZACTII = ("https://bvb.ro/FinancialInstruments/Details/TabsControlsDetails/TradingDetails/"
              "TodayTradesBySymbolListForDownload.ashx?filetype=csv")
ANTET_TRANZACTII = b"Simbol;Piata;Pret;Volum;Valoare;Data/ora"
_DATA = re.compile(r"\d{2}\.\d{2}\.\d{4}")
_INTREG = re.compile(r"\d{1,3}(\.\d{3})*")
_LEI = re.compile(r"\d{1,3}(\.\d{3})*,\d{2}")
_PRET = re.compile(r"\d{1,3}(\.\d{3})*,\d{4}")
_VAR = re.compile(r"-?\d+,\d{2}")


def _text(celula: str) -> str:
    return re.sub(r"<[^>]+>", "", celula).replace("&nbsp;", " ").strip()


def _numar(text: str, forma, sursa, ce) -> Decimal:
    if not forma.fullmatch(text):
        raise ValueError(f"{sursa}: {ce}: formă necunoscută {text!r}")
    return Decimal(text.replace(".", "").replace(",", "."))


def citeste_html(fragment: str, simbol: str, sursa: str = "?") -> Istoric:
    antet = tuple(_text(c) for c in re.findall(r"<th[^>]*>(.*?)</th>", fragment, re.S))
    if antet != ANTET:
        raise ValueError(f"{sursa}: antetul nu e cel al istoricului BVB: {antet}")
    randuri = [r for r in re.findall(r"<tr[^>]*>(.*?)</tr>", fragment, re.S) if "<td" in r]
    zile = []
    for nr, rand in enumerate(randuri, start=1):
        c = [_text(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", rand, re.S)]
        if len(c) != len(ANTET):
            raise ValueError(f"{sursa}: rândul {nr} are {len(c)} celule, nu {len(ANTET)}")
        if not _DATA.fullmatch(c[0]) or not re.fullmatch(r"[A-Z]+", c[1]):
            raise ValueError(f"{sursa}: rândul {nr}: data sau piața {c[0]!r} {c[1]!r}")
        zi = datetime.strptime(c[0], "%d.%m.%Y").date()
        loc = f"rândul {nr} ({zi})"
        volum = int(_numar(c[3], _INTREG, sursa, f"{loc}, Volum"))
        if volum <= 0:
            raise ValueError(f"{sursa}: {loc}: volum {volum}")
        zile.append(Zi(zi, c[1], int(_numar(c[2], _INTREG, sursa, f"{loc}, Tranzactii")), volum,
                       _numar(c[4], _LEI, sursa, f"{loc}, Valoare"),
                       *(_numar(c[i], _PRET, sursa, f"{loc}, {ANTET[i]}") for i in range(5, 10)),
                       _numar(c[10], _VAR, sursa, f"{loc}, Var.")))
    if len({(z.zi, z.piata) for z in zile}) != len(zile):
        raise ValueError(f"{sursa}: o zi apare de două ori pe aceeași piață")
    brute = len(re.findall(r"<tr[\s>]", fragment))
    if brute != len(zile) + 1:
        raise ValueError(f"{sursa}: {brute} rânduri <tr>, {len(zile) + 1} citite")
    return Istoric(simbol, tuple(zile), sursa)


def randurile_zilei(fragment: str, simbol: str, zi: date) -> str:
    """Fragmentul fără rândurile altor zile; verificat prin citire: exact rândurile zilei din cel întreg."""
    data = zi.strftime("%d.%m.%Y")
    taiat = re.sub(r"<tr[^>]*>(?:(?!</tr>).)*</tr>",
                   lambda m: m.group(0) if "<th" in m.group(0) or f">{data}</td>" in m.group(0) else "",
                   fragment, flags=re.S)
    asteptat = tuple(z for z in citeste_html(fragment, simbol, simbol).zile if z.zi == zi)
    if citeste_html(taiat, simbol, simbol).zile != asteptat:
        raise ValueError(f"{simbol}: rândurile zilei {data} nu se taie curat din tabel")
    return taiat


def intreg_luna(simbol: str, zi: date, dosar=DESCARCARI) -> bool:
    """Tabelul întreg, dacă emisiunea n-are încă o descărcare în luna zilei (alt dosar decât al zilei)."""
    return not any(d.name != zi.isoformat() and (d / f"{simbol}.html").exists()
                   for d in Path(dosar).glob(zi.strftime("%Y-%m-*")))


def _tab(simbol: str, deschide) -> tuple:
    """(adresa, HTML-ul tabului „Tranzactionare”), deschis prin postback."""
    adresa = ADRESA.format(simbol=urllib.parse.quote(simbol))
    pagina = deschide(adresa, None)
    campuri = dict(re.findall(r'<input type="hidden" name="([^"]+)" id="[^"]*" value="([^"]*)"', pagina))
    buton = re.search(r'name="([^"]+)" value="Tranzactionare"', pagina)
    if not campuri.get("__VIEWSTATE") or buton is None:
        raise ValueError(f"{simbol}: pagina BVB n-are formularul sau tabul „Tranzactionare”")
    campuri[buton.group(1)] = "Tranzactionare"
    return adresa, deschide(adresa, urllib.parse.urlencode(campuri).encode())


def registru_bvb(simbol: str, deschizator=None) -> str:
    """Numai registrul de ordine (`gvMMOrderBook`) de pe pagina emisiunii, cu o reluare la conexiunea închisă.
    Îl folosește și sursa API: `Level2` omite niveluri de cumpărare (`descarca_api`, `REGISTRU`)."""
    deschizator = deschizator or _deschizator
    try:
        tab = _tab(simbol, deschizator()[0])[1]
    except OSError:
        time.sleep(5 * PAUZA)
        tab = _tab(simbol, deschizator()[0])[1]
    registru = _REGISTRU.search(tab)
    if registru is None:
        raise ValueError(f"{simbol}: tabul „Tranzactionare” n-are registrul de ordine gvMMOrderBook")
    return registru.group(0)


def descarca(simbol: str, deschide, deschide_brut=None):
    """Fragmentul `gvSummar` din tabul „Tranzactionare”; cu `deschide_brut`, și registrul de ordine și
    tranzacțiile zilei: (istoric, registru, tranzacții CSV în octeți)."""
    adresa, tab = _tab(simbol, deschide)
    tabel = _TABEL.search(tab)
    if tabel is None:
        raise ValueError(f"{simbol}: tabul „Tranzactionare” n-are tabelul gvSummar")
    if deschide_brut is None:
        return tabel.group(0)
    registru = _REGISTRU.search(tab)
    if registru is None:
        raise ValueError(f"{simbol}: tabul „Tranzactionare” n-are registrul de ordine gvMMOrderBook")
    csv = deschide_brut(TRANZACTII, adresa)
    if not csv.startswith(ANTET_TRANZACTII):
        raise ValueError(f"{simbol}: tranzacțiile zilei n-au antetul așteptat: {csv[:60]!r}")
    if any(not r.startswith(simbol.encode() + b";") for r in csv.splitlines()[1:] if r):
        raise ValueError(f"{simbol}: tranzacțiile zilei au alt simbol")
    return tabel.group(0), registru.group(0), csv


def _deschizator():
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    op.addheaders = [("User-Agent", AGENT)]
    deschide = lambda adresa, date_: op.open(adresa, date_, timeout=60).read().decode("utf-8")
    brut = lambda adresa, referer: op.open(urllib.request.Request(adresa, headers={"Referer": referer}),
                                           timeout=60).read()
    return deschide, brut


class DePeBvb:
    """Sursa de rezervă, pagina bvb.ro (`descarca`), în aceeași formă ca `descarca_api.Sursa`: (istoric sau None,
    registru, CSV). Pagina dă mereu tabelul întreg; `descarca_toate` taie din el rândurile zilei."""
    pauza = PAUZA
    descriere = {"adresa": ADRESA}
    descriere_seara = {"adresa": ADRESA, "tabel": "gvSummar, tabul Tranzactionare"}

    def __init__(self, deschizator=None):
        self.deschizator = deschizator or _deschizator

    def __call__(self, simbol: str, istoric: str | None = "zi"):
        try:
            rez = descarca(simbol, *self.deschizator())
        except OSError:            # BVB închide uneori conexiunea (~1 din 75): o singură reluare
            time.sleep(5 * PAUZA)
            rez = descarca(simbol, *self.deschizator())
        return rez if istoric else (None, *rez[1:])


def executii_reg(csv: bytes, zi: date, piata: str = "REGT") -> int:
    """Câte execuții pe `piata` (REGT la titlurile de stat; REGS la acțiuni și ETF-uri), din ziua `zi`, are CSV-ul
    tranzacțiilor zilei."""
    data = zi.strftime("%d.%m.%Y")
    return sum(1 for r in csv.decode("utf-8", "replace").splitlines()[1:]
               if r.split(";")[1:2] == [piata] and r.rsplit(";", 1)[-1].startswith(data))


def complet(tinta: Path, simbol: str) -> bool:
    return all(c.exists() for c in (tinta / f"{simbol}.html", tinta / "registru" / f"{simbol}.html",
                                    tinta / "tranzactii" / f"{simbol}.csv"))


def descarca_toate(simboluri, zi: date | None = None, dosar=DESCARCARI, numai_ziua=False,
                   deschizator=None, sursa=None) -> list:
    """Descarcă, verifică prin citire și scrie; întoarce (simbol, zile scrise sau eroarea). Cu `numai_ziua`,
    din istoric rândurile zilei, iar o dată pe lună tabelul întreg. `sursa`: `descarca_api.Sursa`; fără ea,
    pagina bvb.ro (`DePeBvb`, cu `deschizator`)."""
    sursa = sursa or DePeBvb(deschizator)
    zi = zi or date.today()
    tinta = Path(dosar) / zi.isoformat()
    for d in (tinta / "registru", tinta / "tranzactii"):
        d.mkdir(parents=True, exist_ok=True)
    rezultat = []
    for i, simbol in enumerate(simboluri):
        if i and sursa.pauza:
            time.sleep(sursa.pauza)
        try:
            intreg = not numai_ziua or intreg_luna(simbol, zi, dosar)
            fragment, registru, csv = sursa(simbol, "intreg" if intreg else "zi")
            if not intreg:
                fragment = randurile_zilei(fragment, simbol, zi)
            ist = citeste_html(fragment, simbol, simbol)
            piata = sursa.piata(simbol) if hasattr(sursa, "piata") else "REGT"
            executii = executii_reg(csv, zi, piata)
            if executii and not any(z.zi == zi and z.piata == piata for z in ist.zile):
                # BVB pune rândul zilei în istoric mai târziu decât tranzacțiile (R2706A, R2706B, 3.11.2026, 18:15):
                # fără el, nu se scrie nimic, iar reluarea (19:45, 22:00) îl ia de la capăt
                raise ValueError(f"rândul zilei lipsește din istoric, deși tranzacțiile zilei au {executii} execuții")
            (tinta / f"{simbol}.html").write_text(fragment, encoding="utf-8", newline="")
            (tinta / "registru" / f"{simbol}.html").write_text(registru, encoding="utf-8", newline="")
            (tinta / "tranzactii" / f"{simbol}.csv").write_bytes(csv)
            rezultat.append((simbol, len(ist.zile)))
        except (OSError, ValueError) as e:
            rezultat.append((simbol, f"eroare: {e}"))
    # o a doua rulare în aceeași zi (o eroare reluată) completează lista, nu o înlocuiește
    fisier = tinta / "sursa.json"
    vechi = json.loads(fisier.read_text(encoding="utf-8"))["simboluri"] if fisier.exists() else {}
    fisier.write_text(json.dumps(
        {**sursa.descriere_seara, "descarcat": datetime.now().isoformat(timespec="seconds"),
         "simboluri": vechi | {s: n for s, n in rezultat}}, ensure_ascii=False, indent=1), encoding="utf-8")
    return rezultat


def descarca_la_cerere(simboluri, acum: datetime | None = None, dosar=DESCARCARI, deschizator=None,
                       progres=None, sursa=None) -> list:
    """Registrul și tranzacțiile de până acum, în ședință, în `«zi»/la-cerere/HHMMSS/`: fiecare descărcare în dosarul
    ei. `progres(câte, din)` după fiecare emisiune. Fără
    `deschizator` și fără `sursa`, din API-ul brokerului (butonul din pagină)."""
    acum = acum or datetime.now()
    tinta = Path(dosar) / acum.date().isoformat() / LA_CERERE / f"{acum:%H%M%S}"
    ce = "registrul de ordine și tranzacțiile zilei, la cerere"
    if sursa is None and deschizator is None:
        from mymoneylab import descarca_api       # aici: `descarca_api` importă modulul acesta
        with descarca_api.deschide(acum.date()) as s:
            return descarca_intrazi(simboluri, tinta, ce, progres=progres, sursa=s)
    return descarca_intrazi(simboluri, tinta, ce, deschizator, progres, sursa)


def descarca_intrazi(simboluri, tinta: Path, ce: str, deschizator=None, progres=None, sursa=None) -> list:
    """Registrul și tranzacțiile de până acum, pe fiecare emisiune, în `tinta`; `sursa.json` la urmă, ca semn că
    descărcarea s-a încheiat, cu `ore`: clipa dinaintea cererii, pe emisiune (seara, tranzacțiile de până atunci se
    compară cu ale zilei întregi, `deschidere.intrazi_fata_de_seara`). Întoarce (simbol, execuții sau eroarea).
    `sursa`: ca la `descarca_toate`."""
    sursa = sursa or DePeBvb(deschizator)
    for d in (tinta / "registru", tinta / "tranzactii"):
        d.mkdir(parents=True, exist_ok=True)
    rezultat, ore = [], {}
    for i, simbol in enumerate(simboluri):
        if i and sursa.pauza:
            time.sleep(sursa.pauza)
        ore[simbol] = datetime.now().isoformat(timespec="seconds")     # înaintea cererii: tăietura de seară
        try:
            _, registru, csv = sursa(simbol, None)
            (tinta / "registru" / f"{simbol}.html").write_text(registru, encoding="utf-8", newline="")
            (tinta / "tranzactii" / f"{simbol}.csv").write_bytes(csv)
            rezultat.append((simbol, len([r for r in csv.splitlines()[1:] if r])))
        except (OSError, ValueError) as e:
            rezultat.append((simbol, f"eroare: {e}"))
        if progres:
            progres(len(rezultat), len(simboluri))
    (tinta / "sursa.json").write_text(json.dumps(
        {**sursa.descriere, "ce": ce,
         "descarcat": datetime.now().isoformat(timespec="seconds"), "simboluri": dict(rezultat), "ore": ore},
        ensure_ascii=False, indent=1), encoding="utf-8")
    return rezultat


def zi_de_bursa(zi: date) -> bool:
    """Un an fără listă BVB (datoria 19) nu oprește descărcarea: se descarcă, mai bine o zi în plus."""
    try:
        return zile_bursa.incarca().lucratoare(zi)
    except ValueError:
        return zi.weekday() < 5


def intrazi_zilei(zi: date) -> str:
    """Pentru jurnal: descărcările din ședință față de tranzacțiile zilei întregi (`deschidere.intrazi_fata_de_seara`)."""
    from mymoneylab import deschidere      # aici: `deschidere` importă modulul acesta
    try:
        return deschidere.intrazi_fata_de_seara(zi)
    except (OSError, ValueError) as e:
        return f"; ședința față de seară: eroare: {e}"


def confirmari_zilei() -> str:
    """Confirmările brokerului din Gmail, după descărcarea de seară, care le dă netul (`confirmari.pentru_jurnal`)."""
    from mymoneylab import confirmari      # aici: `confirmari` importă, prin `deschidere`, modulul acesta
    return confirmari.pentru_jurnal()


def jurnal_zilei() -> str:
    """Jurnalul de decizii: ordinele și execuțiile noi din API (`jurnal.pentru_jurnal`), după confirmări."""
    from mymoneylab import jurnal          # aici: `jurnal` importă, prin `seara`, modulul acesta
    return jurnal.pentru_jurnal()


def _jurnal(linie: str) -> None:
    DESCARCARI.mkdir(parents=True, exist_ok=True)
    with open(DESCARCARI / "jurnal.txt", "a", encoding="utf-8") as f:
        print(linie, file=f)


def titlurile_serii(azi: date, emisiunile, dosar=None) -> str:
    """Titlurile din portofoliu (API, `Portfolio`, fără cash) care nu sunt printre `emisiunile` descărcate seara —
    acțiuni, ETF-uri, alte obligațiuni (cererea autorului, 5.11.2026: „tot ce găsește API-ul în portofoliu”) — în
    `DESCARCARI_TITLURI`, aceeași formă ca `DESCARCARI`, pe piața fiecăruia (`descarca_api.Sursa.titlul`). Separat, ca
    analizele titlurilor de stat (`istoric_lipit.simboluri`, `deschidere.simboluri`) să nu le ia. Fragment de jurnal;
    o eroare devine text, ca seara titlurilor de stat să nu se oprească din cauza ei."""
    from mymoneylab import descarca_api       # aici: `descarca_api` importă modulul acesta
    dosar = Path(dosar or DESCARCARI_TITLURI)
    try:
        with descarca_api.deschide(azi) as s:
            titluri = sorted({str(r["Symbol"]) for r in s.c.portfolio() if r.get("PType") != "B"} - set(emisiunile))
            lipsa = [x for x in titluri if not complet(dosar / azi.isoformat(), x)]
            rez = descarca_toate(lipsa, azi, dosar, numai_ziua=True, sursa=s) if lipsa else []
    except (OSError, ValueError, broker.EroareAPI) as e:
        return f"; titlurile din portofoliu: eroare: {str(e).splitlines()[0] if str(e) else type(e).__name__}"
    if not titluri:
        return ""
    erori = [(x, n) for x, n in rez if isinstance(n, str)]
    return (f"; titlurile din portofoliu: {len(rez) - len(erori)} descărcate, {len(erori)} erori"
            + (f", {len(titluri) - len(lipsa)} complete deja" if len(titluri) > len(lipsa) else "")
            + "".join(f"; {x}: {n}" for x, n in erori))


RETEAUA, PAS_RETEA = 600, 15   # secunde: cât se așteaptă rețeaua după trezire și cât între încercări
rezolva_numele = socket.getaddrinfo   # testele îl înlocuiesc (`tests/__init__.py`): nicio cerere DNS reală


def asteapta_reteaua(gazda: str, limita: float = RETEAUA, pas: float = PAS_RETEA, rezolva=None,
                     ceas=time.time, dormi=time.sleep) -> float:
    """Așteaptă până se rezolvă numele `gazda` (DNS), cel mult `limita` secunde pe ceasul de perete, și întoarce cât a
    așteptat; după limită, eroarea ultimei încercări. 6.11.2026: calculatorul, în standby de la 8:54, s-a trezit la
    10:53:08, sarcina de dimineață a pornit la 10:53:09, înainte de rețea, și a căzut pe `getaddrinfo failed`. Ceasul
    de perete, nu cel monoton: un standby în timpul așteptării consumă din limită, iar după trezire mai e o încercare."""
    rezolva, inceput = rezolva or rezolva_numele, ceas()
    while True:
        try:
            rezolva(gazda, 443)
            return ceas() - inceput
        except OSError:
            if ceas() - inceput >= limita:
                raise
            dormi(pas)


def cu_sursa(bvb: bool, zi: date, lucru):
    """`lucru(sursa)` pe API-ul brokerului (o conexiune, logată o dată) sau, cu `bvb`, pe pagina bvb.ro (rezerva).
    Întâi rețeaua (`asteapta_reteaua`); o așteptare de peste o secundă, o linie în jurnal."""
    adresa = ADRESA if bvb else broker.ADRESA
    asteptat = asteapta_reteaua(urllib.parse.urlsplit(adresa).hostname)
    if asteptat >= 1:
        _jurnal(f"{datetime.now().isoformat(timespec='seconds')}  rețeaua: așteptată {asteptat:.0f} s")
    if bvb:
        return lucru(DePeBvb())
    from mymoneylab import descarca_api       # aici: `descarca_api` importă modulul acesta
    with descarca_api.deschide(zi) as s:
        return lucru(s)


def emisiuni_noi(moneda: str, deschizator=None, dormi=time.sleep) -> str:
    """`--emisiuni EUR` (sau `RON`): emisiunile Fidelis noi de pe pagina „Bonds”, în fișierul monedei
    (`emisiuni_bvb.FISIERE`; în euro numai la cerere, datoria 21); numără, nu scrie cifre."""
    d = (deschizator or _deschizator)()[0]

    def deschide(adresa, date_):
        try:
            return d(adresa, date_)
        except OSError:            # BVB închide uneori conexiunea (~1 din 75): o singură reluare, ca `DePeBvb`
            dormi(5 * PAUZA)
            return d(adresa, date_)

    noi = emisiuni_bvb.reimprospateaza(deschide, ADRESA, moneda=moneda, pauza=lambda: dormi(PAUZA))
    lista = emisiuni.incarca(emisiuni_bvb.FISIERE[moneda])
    return f"{moneda}: {len(noi)} noi; în fișier, emise din 2025: {len(emisiuni.din_2025(lista, moneda))}"


def main(argv) -> int:
    """Sursa: API-ul brokerului; `--bvb`, pagina bvb.ro (rezerva, decizia din 2.11.2026). Fără legătura cu API-ul
    (login, parola, rețeaua), o linie în jurnal și nimic descărcat: rezerva nu pornește singură."""
    if argv[:1] == ["--emisiuni"]:
        moneda = (argv[1:] or ["RON"])[0]
        if moneda not in emisiuni_bvb.FISIERE:
            print(f"moneda: una din {', '.join(emisiuni_bvb.FISIERE)}")
            return 2
        print(emisiuni_noi(moneda))
        return 0
    if argv[:1] == ["--istoric-eur"]:
        from mymoneylab import descarca_api
        pana_la = date.fromisoformat(argv[1]) if argv[1:] else date.today() - timedelta(days=1)
        r = descarca_api.descarca_eur(pana_la)
        v = [e["valoarea"] for e in r["emisiuni"].values()]
        print(f"istoricul în euro, până la {pana_la}: {len(r['emisiuni'])} emisiuni, "
              f"{sum(e['zile'] for e in r['emisiuni'].values())} de zile, "
              f"{sum(len(e['sarite']) for e in r['emisiuni'].values())} sărite; valoarea: "
              f"{sum(x['la_fel'] for x in v)} la fel, {sum(len(x['diferite']) for x in v)} diferite, "
              f"{sum(len(x['refuzate']) for x in v)} refuzate; erori: {len(r['erori'])}")
        return 1 if r["erori"] else 0
    seara, bvb = "--seara" in argv, "--bvb" in argv
    argv = [a for a in argv if a not in ("--seara", "--bvb")]
    # ce s-a descărcat și nu mai e folosit (regula autorului, 8.12.2026); numai la sarcina programată, fără simboluri:
    # cu simboluri (o rulare de mână, testele) nu se atinge nimic — la prima legare, testele au șters `tmp-*` adevărate
    if seara and not argv:
        from mymoneylab import curata_cache
        if curatat := curata_cache.seara():
            _jurnal(f"{datetime.now().isoformat(timespec='seconds')}  {curatat}")
    azi, lista_noua, acum = date.today(), "", datetime.now()
    din = " din bvb.ro" if bvb else " din API"
    fara_legatura = (OSError, ValueError, broker.EroareAPI)
    if seara and zi_de_bursa(azi) and acum.time() < INCHIDEREA:
        _jurnal(f"{acum.isoformat(timespec='seconds')}  seara: înainte de închidere, nedescărcat")
        return 0
    if seara and zi_de_bursa(azi):
        try:
            noi = emisiuni_bvb.reimprospateaza(_deschizator()[0], ADRESA)
            lista_noua = f"; emisiuni noi: {', '.join(noi)}" if noi else ""
        except (OSError, ValueError) as e:     # lista veche rămâne; descărcarea merge mai departe
            lista_noua = f"; lista emisiunilor: eroare: {e}"
    simboluri = argv or emisiuni_bvb.tranzactionabile(emisiuni.din_2025(emisiuni.incarca()), azi)
    emisiunile = list(simboluri)
    if seara:
        if not zi_de_bursa(azi):
            rezultat = None
        else:
            simboluri = [s for s in simboluri if not complet(DESCARCARI / azi.isoformat(), s)]
            try:
                rezultat = (cu_sursa(bvb, azi, lambda s: descarca_toate(simboluri, azi, DESCARCARI, numai_ziua=True, sursa=s))
                            if simboluri else [])
            except fara_legatura as e:
                _jurnal(f"{datetime.now().isoformat(timespec='seconds')}  legătura{din}: {e}; nedescărcat"
                        + lista_noua)
                return 1
        erori = sum(1 for _, n in rezultat or [] if isinstance(n, str))
        linie = (f"{datetime.now().isoformat(timespec='seconds')}  "
                 + ("nu e zi de bursă" if rezultat is None else
                    f"{len(rezultat) - erori} descărcate{din if rezultat else ''}, {erori} erori"
                    + "".join(f"; {s}: {n}" for s, n in rezultat if isinstance(n, str)) + lista_noua
                    + intrazi_zilei(azi)
                    + ("" if bvb or argv else titlurile_serii(azi, emisiunile))     # înaintea confirmărilor:
                    + confirmari_zilei()                                            # le dă netul titlurilor
                    + ("" if bvb or argv else jurnal_zilei())))
        _jurnal(linie)
        return 1 if erori else 0
    rezultat = cu_sursa(bvb, azi, lambda s: descarca_toate(simboluri, azi, DESCARCARI, sursa=s))   # nu implicitul:
    # acela e fixat la încărcare, iar un test care schimbă `DESCARCARI` ar scrie în datele reale (18.11.2026)
    for s, n in rezultat:
        print(f"{s}: {n}")
    erori = sum(1 for _, n in rezultat if isinstance(n, str))
    print(f"{len(rezultat) - erori} descărcate{din}, {erori} erori")
    return 1 if erori else 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.exit(main(sys.argv[1:]))
