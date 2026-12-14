"""Lista emisiunilor Fidelis în lei, ținută la zi de pe bvb.ro (ideea autorului, datoria 20).

Pagina „Bonds” (`LISTA`) are toate obligațiunile listate. Fidelis în lei = rândurile cu Societate
„MINISTERUL FINANTELOR”, Tip „Titluri de stat”, moneda RON și simbolul R + 4 cifre + literă: pe 2.11.2026,
84, cât `emisiuni.json` („RBRO…” sunt ale Municipiului București). Simbolul nu e unic pe pagină: aceeași
emisiune are și o pereche în euro (R2706A, cupon 3,90%), deci se filtrează pe monedă.

Un simbol nou se citește din pagina lui (`descarca_bvb.ADRESA`), blocul „Informatii emisiune”: cuponul,
instrumentele emise, valoarea nominală, data start tranzactionare, data maturitatii, moneda; din tabul „Detalii instrument”, datele de referință ale
cupoanelor (`referinte`). Se adaugă în `emisiuni.json` cu ziua citirii; intrările existente nu se rescriu. O emisiune ajunsă la scadență rămâne
în fișier, iar istoricul ei rămâne în `descarcari/`: descărcarea de seară o lasă deoparte
(`tranzactionabile`), nu o șterge.

În euro (datoria 21): aceleași pagini, cu `moneda="EUR"`, în `emisiuni.FISIER_EUR`. Simbolul are „E” la capăt
(R2706AE), lipit de ISIN în coloana „Simbol / ISIN”; pe 11.11.2026, 75 de emisiuni. Datele de referință se citesc
numai pe cele emise din 2025: celelalte stau în fișier ca listă a paginii, `emisiuni.incarca` nu le dă. Lista în euro
nu intră în descărcarea de seară; se reîmprospătează la cerere: `py -m mymoneylab.descarca_bvb --emisiuni EUR`.
"""
import json
import re
import urllib.parse
from datetime import date, datetime
from pathlib import Path

from mymoneylab import emisiuni

LISTA = "https://bvb.ro/FinancialInstruments/Markets/Bonds"
ANTET_LISTA = ("Simbol / ISIN", "Societate", "Pret (%)", "Var. (%)", "Data", "Cupon curent (%)",
               "Moneda de emisiune", "Data maturitatii", "Tip")
ANTET_CUPOANE = ("Nr. cupon", "Rata cupon (%)", "Data cupon precedent", "Data referinta", "Data cupon curent")
SIMBOLURI = {"RON": re.compile(r"R\d{4}[A-Z]"), "EUR": re.compile(r"R\d{4}[A-Z]E")}   # fără ISIN-ul lipit
FISIERE = {"RON": emisiuni.FISIER, "EUR": emisiuni.FISIER_EUR}
_DATA = re.compile(r"\d{2}\.\d{2}\.\d{4}")


def _text(celula: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", celula).replace("&nbsp;", " ")).strip()


def din_lista(pagina: str, moneda: str = "RON") -> set:
    """Simbolurile Fidelis în `moneda` (RON, EUR) de pe pagina „Bonds”."""
    antet = tuple(_text(c) for c in re.findall(r"<th[^>]*>(.*?)</th>", pagina, re.S))[:len(ANTET_LISTA)]
    if antet != ANTET_LISTA:
        raise ValueError(f"pagina „Bonds” are alt antet: {antet}")
    forma, simboluri = SIMBOLURI[moneda], set()
    for rand in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina, re.S):
        c = [_text(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", rand, re.S)]
        if (len(c) == len(ANTET_LISTA) and c[1] == "MINISTERUL FINANTELOR" and c[8] == "Titluri de stat"
                and c[6] == moneda and (m := forma.match(c[0]))):
            simboluri.add(m.group(0))
    if not simboluri:
        raise ValueError(f"pagina „Bonds” n-are nicio emisiune Fidelis în {moneda}")
    return simboluri


def din_pagina(pagina: str, simbol: str, moneda: str = "RON") -> dict:
    """Intrarea din `emisiuni.json`, din blocul „Informatii emisiune”; o formă nouă oprește citirea."""
    i = pagina.find("Informatii emisiune")
    if i < 0:
        raise ValueError(f"{simbol}: pagina n-are blocul „Informatii emisiune”")
    camp = {}
    for rand in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina[i:], re.S):
        c = [_text(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", rand, re.S)]
        if len(c) == 2:
            camp.setdefault(c[0], c[1])

    def ia(nume, forma):
        v = camp.get(nume)
        if v is None or not re.fullmatch(forma, v):
            raise ValueError(f"{simbol}: „{nume}”: formă necunoscută {v!r}")
        return v

    zi = lambda v: datetime.strptime(v, "%d.%m.%Y").date().isoformat()
    pe_pagina = ia("Moneda de emisiune", r"[A-Z]{3}")
    if pe_pagina != moneda:
        raise ValueError(f"{simbol}: moneda {pe_pagina}, nu {moneda}")
    return {"simbol": simbol,
            "cupon": ia("Cupon curent", r"\d+,\d{4}%")[:-1].replace(",", "."),
            "listare": zi(ia("Data start tranzactionare", _DATA.pattern)),
            "scadenta": zi(ia("Data maturitatii", _DATA.pattern)),
            "emise": int(ia("Instrumente emise", r"\d{1,3}(\.\d{3})*").replace(".", "")),
            "nominal": ia("Valoare Nominala", r"\d+,\d{4}").replace(",", "."),
            "moneda": moneda}


def referinte(deschide, adresa: str, pagina: str, simbol: str) -> list:
    """Datele de referință ale cupoanelor (AAAA-LL-ZZ), din tabul „Detalii instrument” al paginii, tabelul
    `gridCoupons` („Informatii cupoane”), deschis prin postback ca tabul „Tranzactionare” (`descarca_bvb._tab`). Fără
    ele, dobânda refuză în ultimele 30 de zile dinaintea cuponului (`dobanda.perioada`); pe 9.11.2026 s-au luat așa pe
    toate cele 84. Un antet nou, un tabel gol sau o dată în afara cuponului ei opresc citirea."""
    campuri = dict(re.findall(r'<input type="hidden" name="([^"]+)" id="[^"]*" value="([^"]*)"', pagina))
    buton = re.search(r'name="([^"]+)" value="Detalii instrument"', pagina)
    if not campuri.get("__VIEWSTATE") or buton is None:
        raise ValueError(f"{simbol}: pagina n-are formularul sau tabul „Detalii instrument”")
    campuri[buton.group(1)] = "Detalii instrument"
    tab = deschide(adresa, urllib.parse.urlencode(campuri).encode())
    tabel = re.search(r'id="gridCoupons".*?</table>', tab, re.S)
    if tabel is None:
        raise ValueError(f"{simbol}: tabul „Detalii instrument” n-are tabelul „Informatii cupoane”")
    antet = tuple(_text(c) for c in re.findall(r"<th[^>]*>(.*?)</th>", tabel.group(0), re.S))
    if antet != ANTET_CUPOANE:
        raise ValueError(f"{simbol}: „Informatii cupoane”, alt antet: {antet}")
    zi = lambda v: datetime.strptime(v, "%d.%m.%Y").date()
    rez = []
    for rand in re.findall(r"<tr[^>]*>(.*?)</tr>", tabel.group(0), re.S)[1:]:
        c = [_text(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", rand, re.S)]
        if len(c) != 5 or not all(_DATA.fullmatch(x) for x in c[2:]) or not zi(c[2]) < zi(c[3]) < zi(c[4]):
            raise ValueError(f"{simbol}: „Informatii cupoane”, rând necunoscut: {c}")
        rez.append(zi(c[3]).isoformat())
    if not rez:
        raise ValueError(f"{simbol}: „Informatii cupoane” fără niciun cupon")
    return sorted(set(rez))


def _gol(zi: date, adresa_emisiunii: str) -> dict:
    """Fișierul unei monede încă necitite (în euro, prima dată pe 11.11.2026), în forma lui `emisiuni.json`."""
    return {"sursa": f"{adresa_emisiunii.format(simbol="«simbol»")}, blocul „Informatii emisiune”; lista simbolurilor din {LISTA}",
            "citit": zi.isoformat(),
            "nota": "Data emisiunii nu e pe pagină: o dă codul, ca aniversarea scadenței cel mult egală cu ziua "
                    "listării. Datele de referință, numai pe emisiunile din 2025 încoace.",
            "referinte": {"sursa": "bvb.ro, pagina emisiunii, tabul „Detalii instrument”, tabelul „Informatii "
                                   "cupoane”, coloana „Data referinta” (`emisiuni_bvb.referinte`)",
                          "citit": zi.isoformat(), "zile": {}},
            "emisiuni": []}


def reimprospateaza(deschide, adresa_emisiunii: str, cale=None, zi: date | None = None, moneda: str = "RON",
                    pauza=lambda: None) -> list:
    """Adaugă în fișierul monedei (`FISIERE`) emisiunile Fidelis noi pe pagina „Bonds”, cu datele de referință ale
    cupoanelor (`referinte`) la cele emise din 2025; întoarce simbolurile. `pauza` se cheamă între pagini."""
    cale, zi = Path(cale or FISIERE[moneda]), zi or date.today()
    continut = json.loads(cale.read_text(encoding="utf-8")) if cale.exists() else _gol(zi, adresa_emisiunii)
    cunoscute = {e["simbol"] for e in continut["emisiuni"]}
    noi = sorted(din_lista(deschide(LISTA, None), moneda) - cunoscute)
    intrari, zile = [], {}
    for s in noi:
        pauza()
        adresa = adresa_emisiunii.format(simbol=s)
        pagina = deschide(adresa, None)
        intrare = din_pagina(pagina, s, moneda)
        intrari.append(intrare | {"citit": zi.isoformat()})
        listare, scadenta = date.fromisoformat(intrare["listare"]), date.fromisoformat(intrare["scadenta"])
        if emisiuni.ziua_emisiunii(scadenta, listare) >= emisiuni.PRAG_FARA_FIX:
            pauza()
            zile[s] = referinte(deschide, adresa, pagina, s)
    if intrari:
        continut["emisiuni"] += intrari
        continut["referinte"]["zile"].update(zile)
        cale.write_text(json.dumps(continut, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return noi


def tranzactionabile(lista: dict, zi: date) -> list:
    """Simbolurile listate până în ziua dată și încă nescadente: cele pe care le descarcă seara."""
    return sorted(s for s, l in lista.items() if l.listare <= zi <= l.emisiune.scadenta)

