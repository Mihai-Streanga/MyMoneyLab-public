"""Zona 11, primul cititor: fișierele „Istoric tranzactionare «simbol».xlsx” de pe bvb.ro.

Fișierele stau neschimbate în `date/piata/bvb/istoric/`, câte unul pe emisiune, `«simbol».xlsx`;
simbolul nu e în conținut, se ia din nume. Se citesc cu biblioteca standard (`zipfile`, XML).

Cum scrie BVB celulele, numărat pe cele 18 fișiere din 2026:
  - data, „zz.ll.aaaa”, ca text;
  - prețurile, înmulțite cu 10.000 (1005000 = 100,50 lei pe titlu); „Var. (%)”, în sutimi de procent;
  - volumul și numărul de tranzacții: un număr întreg sub 1.000; de la 1.000 în sus, cu punct la mii
    („1.169”; tranzacțiile trec de 1.000 în ziua alocării din ofertă, R3008A și R3608A);
  - valoarea: de la 1.000 de lei în sus, text cu punct la mii și virgulă la bani („15.054,38”); sub
    1.000 de lei, un număr întreg în bani, fără virgulă (92349 = 923,49 lei). Citirea în bani a
    numerelor e verificată pe dobânda acumulată: altfel ar ieși ~10.000 de lei pe titlu.
O celulă care nu are una din formele de aici oprește citirea: forma nouă se vede, nu se ghicește.

Gardianul de completitudine numără rândurile în XML-ul brut, pe alt drum decât citirea pe celule.
"""
import io
import re
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

DOSAR = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "istoric"
DOSAR_EUR = DOSAR.with_name("istoric_eur")   # Fidelis în euro (datoria 21), aceeași formă, separat
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
FOAIA = "xl/worksheets/sheet1.xml"
ANTET = ("Data", "Piata", "Tranzactii", "Volum", "Valoare", "Pret deschidere", "Pret minim",
         "Pret maxim", "Pret mediu", "Pret inchidere", "Var. (%)")
SCALA_PRET = 10000

_INTREG = re.compile(r"-?\d+")
_MII = re.compile(r"\d{1,3}(\.\d{3})+")
_LEI = re.compile(r"\d{1,3}(\.\d{3})+,\d{2}")


@dataclass(frozen=True)
class Zi:
    zi: date
    piata: str
    tranzactii: int
    volum: int
    valoare: Decimal       # lei, cu dobânda acumulată
    deschidere: Decimal    # prețurile, în lei pe titlu (nominal 100)
    minim: Decimal
    maxim: Decimal
    mediu: Decimal
    inchidere: Decimal
    variatie: Decimal      # %

    @property
    def dobanda_observata(self) -> Decimal:
        """Valoare / Volum − preț mediu: dobânda acumulată pe titlu, cum reiese din tranzacții."""
        return self.valoare / self.volum - self.mediu


@dataclass(frozen=True)
class Istoric:
    simbol: str
    zile: tuple            # Zi, în ordinea din fișier (cea mai nouă întâi)
    sursa: str


def _celule(rand, sursa, nr):
    celule = []
    for c in rand.findall(f"{NS}c"):
        tip = c.get("t")
        if tip == "inlineStr":
            text = "".join(t.text or "" for t in c.iter(f"{NS}t"))
        else:
            v = c.find(f"{NS}v")
            text = v.text if v is not None else ""
        celule.append((tip, text))
    if len(celule) != len(ANTET):
        raise ValueError(f"{sursa}: rândul {nr} are {len(celule)} celule, nu {len(ANTET)}")
    return celule


def _intreg(celula, sursa, ce) -> int:
    tip, text = celula
    if tip is None and _INTREG.fullmatch(text):
        return int(text)
    raise ValueError(f"{sursa}: {ce}: formă necunoscută {tip!r} {text!r}")


def _volum(celula, sursa, ce) -> int:
    tip, text = celula
    if tip is None and re.fullmatch(r"\d{1,3}", text):
        return int(text)
    if tip == "n" and _MII.fullmatch(text):
        return int(text.replace(".", ""))
    raise ValueError(f"{sursa}: {ce}: formă necunoscută {tip!r} {text!r}")


def _valoare(celula, sursa, ce) -> Decimal:
    tip, text = celula
    if tip == "inlineStr" and _LEI.fullmatch(text):
        return Decimal(text.replace(".", "").replace(",", "."))
    if tip is None and re.fullmatch(r"\d{1,5}", text):
        return Decimal(text) / 100
    raise ValueError(f"{sursa}: {ce}: formă necunoscută {tip!r} {text!r}")


def citeste(continut: bytes, simbol: str, sursa: str = "?") -> Istoric:
    try:
        xml = zipfile.ZipFile(io.BytesIO(continut)).read(FOAIA)
    except (zipfile.BadZipFile, KeyError) as e:
        raise ValueError(f"{sursa}: nu e un fișier xlsx BVB: {e}") from e
    try:
        foaie = ET.fromstring(xml)
    except ET.ParseError as e:
        raise ValueError(f"{sursa}: foaia nu e XML: {e}") from e
    randuri = list(foaie.iter(f"{NS}row"))
    if not randuri:
        raise ValueError(f"{sursa}: foaia n-are rânduri")
    antet = tuple(text for _, text in _celule(randuri[0], sursa, 1))
    if antet != ANTET:
        raise ValueError(f"{sursa}: antetul nu e cel al istoricului BVB: {antet}")
    zile = []
    for nr, rand in enumerate(randuri[1:], start=2):
        c = _celule(rand, sursa, nr)
        try:
            zi = datetime.strptime(c[0][1], "%d.%m.%Y").date()
        except ValueError as e:
            raise ValueError(f"{sursa}: rândul {nr}: data {c[0][1]!r}") from e
        loc = f"rândul {nr} ({zi})"
        pret = [Decimal(_intreg(c[i], sursa, f"{loc}, {ANTET[i]}")) / SCALA_PRET for i in range(5, 10)]
        volum = _volum(c[3], sursa, f"{loc}, Volum")
        if volum <= 0:
            raise ValueError(f"{sursa}: {loc}: volum {volum}")
        zile.append(Zi(zi, c[1][1], _volum(c[2], sursa, f"{loc}, Tranzactii"), volum,
                       _valoare(c[4], sursa, f"{loc}, Valoare"), *pret,
                       Decimal(_intreg(c[10], sursa, f"{loc}, Var.")) / 100))
    if len({z.zi for z in zile}) != len(zile):
        raise ValueError(f"{sursa}: o zi apare de două ori")
    brute = len(re.findall(rb"<row[\s>]", xml))
    if brute != len(zile) + 1:
        raise ValueError(f"{sursa}: {brute} rânduri în XML, {len(zile) + 1} citite")
    return Istoric(simbol, tuple(zile), sursa)


def incarca(simbol: str, dosar=DOSAR) -> Istoric:
    cale = Path(dosar) / f"{simbol}.xlsx"
    return citeste(cale.read_bytes(), simbol, cale.name)
