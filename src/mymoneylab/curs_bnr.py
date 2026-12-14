"""Zona 10: cursurile BNR, din fișierele XML anuale publicate de BNR pe curs.bnr.ro.

Fișierele stau neschimbate în `date/piata/bnr/` (`nbrfxratesAAAA.xml`); se descarcă cu
`py src/mymoneylab/curs_bnr.py descarca 2026`. Pe www.bnr.ro, adresele vechi trimit acum la prima
pagină; sursa e curs.bnr.ro.

Ce zi se aplică comisionului fix e deschis (un document de lucru privat, datoria 4); o alege apelantul:
  - `IN_ZIUA`: cursul publicat în ziua tranzacției; într-o zi fără publicare (weekend,
    sărbătoare), ultimul de dinainte;
  - `ZIUA_PRECEDENTA`: ultimul curs publicat strict înaintea zilei.

Un curs se dă numai dacă fișierul anului e pe disc și acoperă ziua: până la ultima zi cu curs din fișier (nu
mai departe de `PublishingDate` din antet), plus sâmbăta și duminica de după, în care BNR nu publică. Antetul
singur nu ajunge: e ziua descărcării, nu a ultimului curs (16.11.2026, descărcat luni la 11:16, înainte de cursul
zilei: antetul 16.11, ultimul curs 13.11; cursul „în ziua” de luni ar fi fost, fără semn, cel de vineri). O zi
lucrătoare fără curs (sărbătoare) rămâne neacoperită până apare cursul zilei următoare. La începutul lui ianuarie, înainte de
prima publicare a anului, cursul vine din anul precedent, dacă fișierul lui e complet. Altfel se cere
descărcarea, nu se ghicește.

Verdictul cu trei stări, la compararea a două seturi de cursuri, pe fiecare zi și monedă:
`POTRIVIT`, `DIFERIT`, `LIPSA` (în setul vechi, dar nu în cel nou).

Cursurile sunt `Decimal`, pe o unitate de monedă: un curs dat „la 100” (HUF) se împarte la 100.
"""
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

DOSAR = Path(__file__).resolve().parents[2] / "date" / "piata" / "bnr"
URL_AN = "https://curs.bnr.ro/files/xml/years/nbrfxrates{an}.xml"

IN_ZIUA = "in_ziua"
ZIUA_PRECEDENTA = "ziua_precedenta"
REGULI = (IN_ZIUA, ZIUA_PRECEDENTA)

POTRIVIT = "potrivit"
DIFERIT = "diferit"
LIPSA = "lipsa"


@dataclass(frozen=True)
class Curs:
    moneda: str
    valoare: Decimal   # lei pentru o unitate
    publicat: date     # ziua în care l-a publicat BNR
    zi: date           # ziua pentru care s-a cerut
    regula: str


@dataclass(frozen=True)
class Fisier:
    """Conținutul unui fișier anual BNR: cursurile pe zile și ziua până la care e complet."""
    zile: dict          # date -> {moneda: Decimal}
    publicat_pana: date
    sursa: str

    @property
    def an(self) -> int:
        return min(self.zile).year


def _nume(element) -> str:
    """Numele fără spațiul de nume: BNR a folosit și http://, și https://www.bnr.ro/xsd."""
    return element.tag.rsplit("}", 1)[-1]


def _data(text, sursa, ce) -> date:
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError) as e:
        raise ValueError(f"{sursa}: {ce} nu e o dată: {text!r}") from e


def citeste(text: str, sursa: str = "?") -> Fisier:
    """Citește un fișier XML BNR; ce lipsește sau nu e număr oprește citirea, cu sursa numită."""
    try:
        radacina = ET.fromstring(text)
    except ET.ParseError as e:
        raise ValueError(f"{sursa}: nu e XML: {e}") from e
    publicat = [el.text for el in radacina.iter() if _nume(el) == "PublishingDate"]
    if len(publicat) != 1:
        raise ValueError(f"{sursa}: antetul n-are PublishingDate")
    publicat_pana = _data(publicat[0], sursa, "PublishingDate")
    zile = {}
    for cub in (el for el in radacina.iter() if _nume(el) == "Cube"):
        zi = _data(cub.get("date"), sursa, "Cube date")
        if zi in zile:
            raise ValueError(f"{sursa}: ziua {zi} apare de două ori")
        cursuri = {}
        for rata in cub:
            if _nume(rata) != "Rate":
                continue
            moneda = rata.get("currency")
            try:
                valoare = Decimal(rata.text) / Decimal(rata.get("multiplier") or 1)
            except (TypeError, InvalidOperation) as e:
                raise ValueError(f"{sursa}: {zi} {moneda}: cursul nu e număr: {rata.text!r}") from e
            if not moneda or valoare <= 0:
                raise ValueError(f"{sursa}: {zi}: curs fără monedă sau nepozitiv")
            cursuri[moneda] = valoare
        if not cursuri:
            raise ValueError(f"{sursa}: ziua {zi} n-are niciun curs")
        zile[zi] = cursuri
    if not zile:
        raise ValueError(f"{sursa}: niciun curs (lipsește Cube)")
    if len({z.year for z in zile}) != 1:
        raise ValueError(f"{sursa}: nu e un fișier anual (zile din mai mulți ani)")
    return Fisier(zile, max(publicat_pana, max(zile)), sursa)


def _acoperit_pana(publicat_pana: date) -> date:
    """BNR nu publică sâmbăta și duminica: zilele de weekend de după ultimul curs sunt știute."""
    zi = publicat_pana
    while (zi + timedelta(days=1)).weekday() >= 5:
        zi += timedelta(days=1)
    return zi


class Cursuri:
    """Cursurile din fișierele anuale, unite; aceeași zi cu altă valoare oprește unirea."""

    def __init__(self, fisiere):
        if not fisiere:
            raise ValueError("niciun fișier de cursuri BNR; se descarcă: "
                             "py src/mymoneylab/curs_bnr.py descarca <an>")
        self.zile = {}
        self.acoperit = {}  # an -> ziua până la care fișierul anului e complet
        for f in fisiere:
            if f.an in self.acoperit:
                raise ValueError(f"{f.sursa}: anul {f.an} e în două fișiere")
            self.acoperit[f.an] = _acoperit_pana(min(f.publicat_pana, max(f.zile)))
            for zi, cursuri in f.zile.items():
                self.zile[zi] = cursuri
        self._ordonate = sorted(self.zile)

    def _complet(self, an: int, pana: date) -> bool:
        return an in self.acoperit and self.acoperit[an] >= pana

    def curs(self, moneda: str, zi: date, regula: str) -> Curs:
        if regula not in REGULI:
            raise ValueError(f"regula necunoscută: {regula!r}; una din {REGULI}")
        ultima_zi = zi if regula == IN_ZIUA else zi - timedelta(days=1)
        an = ultima_zi.year
        if not self._complet(an, ultima_zi):
            pana = f"se opresc la {self.acoperit[an]}" if an in self.acoperit else "lipsesc"
            raise ValueError(f"cursurile pe {an} {pana}; pentru {zi} ({regula}) "
                             f"se descarcă anul {an}")
        candidate = [z for z in self._ordonate if z.year == an and z <= ultima_zi]
        if not candidate:
            if not self._complet(an - 1, date(an - 1, 12, 31)):
                raise ValueError(f"pe {an} nu s-a publicat încă nimic până la {ultima_zi}; "
                                 f"pentru {zi} ({regula}) se descarcă anul {an - 1}, complet")
            candidate = [z for z in self._ordonate if z.year == an - 1]
        publicat = candidate[-1]
        if moneda not in self.zile[publicat]:
            raise ValueError(f"BNR n-a publicat curs pentru {moneda} pe {publicat}")
        return Curs(moneda, self.zile[publicat][moneda], publicat, zi, regula)


_CITITE: dict = {}   # (calea, mtime_ns, mărimea) → Fisier: un fișier neschimbat pe disc nu se recitește


def _citeste_cale(cale: Path) -> Fisier:
    """`citeste` pe un fișier de pe disc, ținut în memorie cât timp nu se schimbă (data și mărimea lui). Fără memorie,
    o pagină a manualului citea cele 11 fișiere o dată pe fiecare acțiune: ~2 s (cererea autorului, 15.11.2026)."""
    st = cale.stat()
    cheie = (str(cale.resolve()), st.st_mtime_ns, st.st_size)
    if cheie not in _CITITE:
        _CITITE[cheie] = citeste(cale.read_text(encoding="utf-8"), cale.name)
    return _CITITE[cheie]


def incarca(dosar=DOSAR) -> Cursuri:
    fisiere = []
    for cale in sorted(Path(dosar).glob("nbrfxrates*.xml")):
        f = _citeste_cale(cale)
        if cale.name != f"nbrfxrates{f.an}.xml":
            raise ValueError(f"{cale.name}: are cursurile anului {f.an}")
        fisiere.append(f)
    return Cursuri(fisiere)


def verifica(vechi: Fisier, nou: Fisier) -> dict:
    """Verdictul cu trei stări pe fiecare (zi, monedă) din setul vechi, față de cel nou."""
    verdict = {}
    for zi, cursuri in vechi.zile.items():
        for moneda, valoare in cursuri.items():
            if moneda not in nou.zile.get(zi, {}):
                verdict[(zi, moneda)] = LIPSA
            elif nou.zile[zi][moneda] != valoare:
                verdict[(zi, moneda)] = DIFERIT
            else:
                verdict[(zi, moneda)] = POTRIVIT
    return verdict


def _aduce(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def descarca(an: int, dosar=DOSAR, aduce=_aduce) -> tuple[Fisier, dict]:
    """Descarcă fișierul anului; îl scrie numai dacă tot ce era pe disc se regăsește neschimbat.

    Un `DIFERIT` sau `LIPSA` oprește scrierea: fișierul vechi rămâne, iar cel nou se lasă alături,
    `tmp-nbrfxratesAAAA.xml`, ca să se poată compara.
    """
    url = URL_AN.format(an=an)
    continut = aduce(url)
    nou = citeste(continut.decode("utf-8"), url)
    dosar = Path(dosar)
    dosar.mkdir(parents=True, exist_ok=True)
    tinta = dosar / f"nbrfxrates{an}.xml"
    verdict = {}
    if tinta.exists():
        verdict = verifica(citeste(tinta.read_text(encoding="utf-8"), tinta.name), nou)
        rele = {k: v for k, v in verdict.items() if v != POTRIVIT}
        if rele:
            (dosar / f"tmp-nbrfxrates{an}.xml").write_bytes(continut)
            primele = ", ".join(f"{z} {m}: {v}" for (z, m), v in sorted(rele.items())[:5])
            raise ValueError(f"{tinta.name}: {len(rele)} cursuri de pe disc nu se regăsesc în "
                             f"descărcare ({primele}); fișierul de pe disc a rămas neschimbat")
    temporar = dosar / f"tmp-{tinta.name}"
    temporar.write_bytes(continut)
    os.replace(temporar, tinta)
    return nou, verdict


def main(argv) -> int:
    if len(argv) >= 2 and argv[0] == "descarca":
        for an in argv[1:]:
            nou, verdict = descarca(int(an))
            potrivite = sum(1 for v in verdict.values() if v == POTRIVIT)
            print(f"{an}: {len(nou.zile)} zile, până la {nou.publicat_pana}; "
                  f"de pe disc: {potrivite} din {len(verdict)} cursuri potrivite")
        return 0
    if len(argv) == 2:
        cursuri = incarca()
        zi = date.fromisoformat(argv[1])
        for regula in REGULI:
            try:
                c = cursuri.curs(argv[0], zi, regula)
                print(f"{regula}: {c.valoare} lei, publicat pe {c.publicat}")
            except ValueError as e:
                print(f"{regula}: {e}")
        return 0
    print("folosire: curs_bnr.py descarca <an>... | curs_bnr.py <MONEDA> <AAAA-LL-ZZ>")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
