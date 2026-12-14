"""Istoricul dividendelor de pe bvb.ro („Info dividend”) și seria cu dividendele nete reinvestite (randament total).

**Sursa.** Pagina `ADRESA` arată numai plățile cu data ex-dividend în ultimii ~2–3 ani (8.11.2026: 140 de rânduri, ex-date
din 2023 până în 2026), fără filtru de an (probat: niciun control în pagină, niciun postback). Anii de dinainte vin
din **copiile aceleiași pagini păstrate de Internet Archive** (`COPII`: câte una din decembrie a fiecărui an,
2016–2024, și noiembrie 2025), luate brut (`id_`), fără bara arhivei. Fiecare copie acoperă ~3 ani de ex-date,
deci fiecare an apare în 2–3 copii. Alte căi probate pe 8.11.2026, fără rezultat: tabul „Informatii financiare” al
titlului (bilanțul, fără dividende); `DailyValues` cu `adj` și alți parametri (`div`, `adjdiv`, `dividends`: aceleași
închideri, H2O 177 → 171 în ziua ex-dividend); example.com (403, verificarea Cloudflare, neocolită).

**Forma.** Copiile până în 2019: „Symbol / ISIN, Company, Year, Ex-dividend Date, Dividends Total, Dividend”, datele
„5/13/2016”, numerele „3,750,000.00”. Din 2020 coloanele se reordonează („Dividend, DIVY, Ex-dividend Date, Payment
date, Year …”), din decembrie 2023 pagina e în română („27.10.2025”, „0,223000”). Coloanele se găsesc după nume.

**Gardianul.** Pe fiecare copie: (simbol, data ex) → lista sumelor pe acțiune. Unde aceeași pereche apare în mai
multe copii, listele trebuie să fie identice; altfel se oprește, fără fișier scris. Un rând fără dată ex sau fără
sumă se numără și se lasă deoparte (3 în copia din 2016, toate din 2012–2013).

**Seria cu dividende** (`ajusteaza`): în ziua ex-dividend (prima zi de bursă de la data ex încolo), dividendul se
reinvestește la închiderea zilei ex: r = dividendul net / închiderea neajustată din ziua ex, iar închiderea ajustată
din ziua aceea încolo se înmulțește cu (1 + r), cumulat; plățile din aceeași zi se adună în r. Așa, în ziua ex,
valoarea unei acțiuni ținute = prețul ex + dividendul, întreg. Dacă în aceeași zi vin și acțiuni gratuite sau un split,
dividendul e pe acțiunea veche, iar prețul ex se înmulțește cu acțiunile noi pe una veche (saltul factorului
închidere ajustată / neajustată); formula: r = dividendul × (ajustata / neajustata din ziua dinainte) / ajustata din
ziua ex. Dividendul net = brut × (1 − impozitul pe dividende din anul datei ex) × (1 − `COMISION`). Aceeași formă ca
TVBETETF, care își reinvestește dividendele în preț.
**Corectat pe 12.11.2026** (`docs/Randament-total.md`): până atunci r = dividendul / închiderea din ziua *dinainte*,
care subnumăra fiecare dividend cu cât scădea acțiunea în ziua ex (la SNP pe 14.05.2026, ~5% din dividend); găsit de
proba BET-TR (`proba_bet_tr` (scos, eticheta git `inainte-de-curatenie`)).

Cotele impozitului (`IMPOZIT`), pe anul distribuirii (aici aproximat cu anul datei ex): 5% din 2016 până în 2022, 8% din
2023, 10% din 2025, 16% din 2026 (fiscalitatea.ro și contabilul.manager.ro, citite 8.11.2026; legea 141/2025 pentru
16%). Comisionul brokerului pe dividendul încasat: 1% (minimum 0,2, maximum 1 euro; SPEC, „Profilurile de cost”);
aici 1% fără minim și maxim, fiindcă seria nu știe mărimea poziției.

Ce nu acoperă: plata vine la câteva săptămâni după data ex, dar e reinvestită în ziua ex, fără comisionul cumpărării;
returnările de capital (FP, 2014–2019) nu sunt dividende și nu apar în tabel; impozitul pe câștig (3% sau 6%) se
aplică apoi pe tot prețul, deci și pe partea venită din dividende (cel mult 6% din dividend în plus, prudent).

`py -m mymoneylab.dividende_bvb`: descarcă toate copiile, le verifică și scrie `FISIER`.
"""
import gzip
import html
import json
import re
import sys
import urllib.request
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from pathlib import Path

FISIER = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "dividende.json"
ADRESA = "https://bvb.ro/FinancialInstruments/CorporateActions/InfoDividend"
ARHIVA = "https://web.archive.org/web/{t}id_/https://bvb.ro/FinancialInstruments/CorporateActions/InfoDividend"
COPII = ("20161218194859", "20171203104437", "20181202022140", "20191206150836", "20201211024658",
         "20211208024351", "20221221142707", "20231208045650", "20241208131618", "20251105041714")
AGENT = "Mozilla/5.0 (MyMoneyLab; uz personal)"
IMPOZIT = {**{a: Decimal("0.16") for a in range(2005, 2016)}, **{a: Decimal("0.05") for a in range(2016, 2023)},
           2023: Decimal("0.08"), 2024: Decimal("0.08"), 2025: Decimal("0.10"), 2026: Decimal("0.16")}
COMISION = Decimal("0.01")


@dataclass(frozen=True)
class Plata:
    simbol: str
    data_ex: date
    dividend: Decimal          # brut, lei pe acțiune
    an: int | None             # anul financiar din care se plătește


def _celule(rand: str) -> list[str]:
    return [html.unescape(re.sub(r"<[^>]+>|\s+", " ", x)).strip() for x in re.findall(r"<t[dh].*?</t[dh]>", rand, re.S)]


def _data(text: str) -> date:
    if "/" in text:
        l, z, a = text.split("/")
    else:
        z, l, a = text.split(".")
    return date(int(a), int(l), int(z))


def _suma(text: str, engleza: bool) -> Decimal:
    t = text.replace(",", "") if engleza else text.replace(".", "").replace(",", ".")
    return Decimal(t)


def citeste_pagina(text: str) -> tuple[list[Plata], int]:
    """(plățile din tabelul `gv`, câte rânduri fără dată ex sau fără sumă)."""
    i = text.find('id="gv"')
    if i < 0:
        raise ValueError("pagina nu are tabelul `gv`")
    randuri = re.findall(r"<tr.*?</tr>", text[i:text.find("</table>", i)], re.S)
    cap = _celule(randuri[0])
    def col(*nume):
        for k, h in enumerate(cap):
            if h in nume:
                return k
        raise ValueError(f"lipsește coloana {nume[0]}: {cap}")
    c_ex, c_div = col("Ex-dividend Date", "Data ex dividend"), col("Dividend")
    c_an = col("Year", "An")
    engleza = cap[0].startswith("Symbol")
    rez, lasate = [], 0
    for r in randuri[1:]:
        c = _celule(r)
        if not c[c_ex] or not c[c_div]:
            lasate += 1
            continue
        d = _suma(c[c_div], engleza)
        if d <= 0:
            raise ValueError(f"dividend nepozitiv: {c}")
        rez.append(Plata(c[0].split()[0], _data(c[c_ex]), d, int(c[c_an]) if c[c_an] else None))
    return rez, lasate


def _pe_pereche(plati) -> dict:
    rez = {}
    for p in plati:
        rez.setdefault((p.simbol, p.data_ex), []).append(p.dividend)
    return {k: sorted(v) for k, v in rez.items()}


def _zecimale(x: Decimal) -> int:
    return -x.normalize().as_tuple().exponent if x.normalize().as_tuple().exponent < 0 else 0


def _aceleasi(a: list, b: list) -> bool:
    """Aceleași sume, la precizia celei mai puțin precise (copiile până în 2017 dau 4 zecimale, cele de după 6:
    TLV, 3.08.2017, 0,0601 și 0,060065): diferența cel mult o jumătate din ultima zecimală a celei mai puțin precise
    (STIB, 3.05.2016, 0,9411 și 0,941050: jumătatea în sus)."""
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        z = min(_zecimale(x), _zecimale(y))
        if abs(x - y) > Decimal(5).scaleb(-z - 1):
            return False
    return True


def uneste(copii: dict) -> list[Plata]:
    """`copii`: nume → plăți. Aceeași (simbol, data ex) în mai multe copii trebuie să aibă aceleași sume (`_aceleasi`);
    se păstrează suma cu cele mai multe zecimale."""
    vazut = {}
    for nume, plati in copii.items():
        pp = _pe_pereche(plati)
        ani = {}
        for p in plati:
            ani.setdefault((p.simbol, p.data_ex), p.an)
        for k, sume in pp.items():
            if k in vazut:
                if not _aceleasi(vazut[k][1], sume):
                    raise ValueError(f"{k[0]} {k[1]}: {vazut[k][0]} dă {vazut[k][1]}, {nume} dă {sume}")
                if sum(map(_zecimale, sume)) <= sum(map(_zecimale, vazut[k][1])):
                    continue
            vazut[k] = (nume, sume, ani[k])
    rez = [Plata(s, d, x, an) for (s, d), (_, sume, an) in vazut.items() for x in sume]
    return sorted(rez, key=lambda p: (p.simbol, p.data_ex, p.dividend))


def _descarca(adresa: str) -> str:
    op = urllib.request.build_opener()
    op.addheaders = [("User-Agent", AGENT), ("Accept-Encoding", "gzip")]
    b = op.open(adresa, timeout=120).read()
    if b[:2] == b"\x1f\x8b":
        b = gzip.decompress(b)
    return b.decode("utf-8", "replace")


def descarca(deschide=_descarca) -> tuple[dict, list[str], int]:
    surse = [ARHIVA.format(t=t) for t in COPII] + [ADRESA]
    copii, lasate = {}, 0
    for s in surse:
        plati, n = citeste_pagina(deschide(s))
        copii[s], lasate = plati, lasate + n
    return copii, surse, lasate


def scrie(plati: list[Plata], surse: list[str], citit: date, cale=FISIER):
    d = {"sursa": surse, "citit": citit.isoformat(),
         "plati": [{"simbol": p.simbol, "data_ex": p.data_ex.isoformat(), "dividend": str(p.dividend), "an": p.an}
                   for p in plati]}
    Path(cale).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def incarca(cale=FISIER) -> dict[str, list[Plata]]:
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    if not d.get("sursa") or not d.get("plati"):
        raise ValueError(f"{cale}: lipsesc sursa sau plățile")
    rez = {}
    for x in d["plati"]:
        p = Plata(x["simbol"], date.fromisoformat(x["data_ex"]), Decimal(x["dividend"]), x["an"])
        rez.setdefault(p.simbol, []).append(p)
    return rez


def net(p: Plata) -> Decimal:
    if p.data_ex.year not in IMPOZIT:
        raise ValueError(f"{p.simbol} {p.data_ex}: cota impozitului pe dividende din {p.data_ex.year} nu e în IMPOZIT")
    return p.dividend * (1 - IMPOZIT[p.data_ex.year]) * (1 - COMISION)


def brut(p: Plata) -> Decimal:
    return p.dividend


def ajusteaza(zile: list, plati: list[Plata], valoare=net, la: str = "ex") -> tuple[list, list[str]]:
    """(zilele cu închiderea ajustată înmulțită cu dividendele nete reinvestite, plățile lăsate deoparte și de ce).
    Lăsată: data ex înainte de prima zi + 1 sau după ultima, ori fără închiderea neajustată din ziua dinainte.
    `valoare=brut`: dividendul brut, fără impozit și comision (ca BET-TR, `proba_bet_tr` (scos, eticheta git `inainte-de-curatenie`)).
    `la="ex"`: reinvestit la închiderea zilei ex (valoarea reală: prețul ex + dividendul). `la="teoretic"`: ca BVB în
    BET-TR, la prețul ex teoretic (închiderea dinainte − dividendul); câștigul zilei ex = prețul ex / (închiderea
    dinainte − dividendul). Numai pentru probă."""
    sume, lasate = {}, []
    for p in plati:
        k = next((i for i, z in enumerate(zile) if z.data >= p.data_ex), None)
        if k is None or k == 0:
            if zile and zile[0].data < p.data_ex:
                lasate.append(f"{p.simbol} {p.data_ex}: după ultima zi din istoric")
            continue                                   # înainte de istoric: nu contează
        if zile[k - 1].inchidere is None:
            lasate.append(f"{p.simbol} {p.data_ex}: fără închiderea neajustată din {zile[k - 1].data}")
            continue
        sume[k] = sume.get(k, Decimal(0)) + valoare(p)   # pe acțiunea veche, în lei
    factori = {}
    for k, d in sume.items():
        inainte = zile[k - 1].inchidere
        if la == "teoretic":
            factori[k] = 1 + d / (inainte - d)
        else:
            # dividendul / valoarea acțiunii vechi în ziua ex (prețul ex × acțiunile noi pe una veche, din saltul
            # factorului ajustării): f_ant / ajustata_ex = 1 / (prețul ex × saltul factorului)
            factori[k] = 1 + d * (zile[k - 1].inchidere_ajustata / inainte) / zile[k].inchidere_ajustata
    rez, f = [], Decimal(1)
    for i, z in enumerate(zile):
        f *= factori.get(i, Decimal(1))
        rez.append(z if f == 1 else replace(z, inchidere_ajustata=z.inchidere_ajustata * f))
    return rez, lasate


def serii_cu_dividende(serii: dict, plati: dict | None) -> dict:
    """`serii` cu dividendele din `plati` (simbol → plăți); `None`: neschimbate (testele, seriile sintetice)."""
    if plati is None:
        return serii
    return {s: ajusteaza(zz, plati.get(s, []))[0] for s, zz in serii.items()}


def main(argv) -> int:
    copii, surse, lasate = descarca()
    plati = uneste(copii)
    scrie(plati, surse, date.today())
    ani = {}
    for p in plati:
        ani[p.data_ex.year] = ani.get(p.data_ex.year, 0) + 1
    print(f"{len(plati)} plăți din {len(surse)} copii ({lasate} rânduri fără dată ex sau sumă); pe anul datei ex: "
          + ", ".join(f"{a}: {n}" for a, n in sorted(ani.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
