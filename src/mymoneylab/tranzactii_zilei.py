"""Tranzacțiile ultimelor ședințe ale unui titlu, pentru graficul pe 1 zi și pe 5 zile al paginii companiei
(`grafic_tehnic`; autorul, 17.11.2026: „trebuie măcar pe ultima săptămână”).

Sursa: fiecare tranzacție din API (`Trades`: ora, prețul, cantitatea), cerută pentru ultimele `ZILE_CERUTE` zile
calendaristice, ca să cuprindă 5 ședințe și peste o vacanță. Ora din API poartă „Z”, dar e ora României
(`portofoliu._ora_api`, `studiul_zilei.verifica_ora`). Răspunsul se ține minte `TINE_MINTE` secunde în procesul
serverului, ca schimbarea perioadei sau a intervalului să nu ceară API-ul din nou. Fără API (fără parolă, fără
legătură), copia locală a studiului zilei (`date/cache/tranzactii/«SIMBOL»-«AN».csv.gz`, 22 de titluri), cu ziua
până la care ajunge spusă pe pagină.

Barele: tranzacțiile grupate pe câte `minute` de la miezul nopții (10:00–10:05, 10:05–10:10 …): deschiderea =
prima tranzacție, maximul, minimul, închiderea = ultima, valoarea = Σ preț × cantitate; o bară fără tranzacții nu
există (ca la TradingView, axa timpului trece peste ea).
"""
from __future__ import annotations

import csv
import gzip
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from mymoneylab import tehnic

CACHE = Path(__file__).resolve().parents[2] / "date" / "cache" / "tranzactii"
ZILE_CERUTE = 12
TINE_MINTE = 60
_MEMORIE: dict = {}


@dataclass(frozen=True)
class Tranzactie:
    moment: datetime
    pret: float
    volum: int


@dataclass(frozen=True)
class Tranzactii:
    lista: list             # Tranzactie, de la cea mai veche
    sursa: str              # „API, adus la HH:MM” sau „copia locală a studiului zilei, până la Z.LL.AAAA”


def din_api(randuri: list) -> list[Tranzactie]:
    """Rândurile `Trades` (Date, Price, Volume), fără cele cu prețul sau cantitatea zero, în ordinea orei."""
    rez = []
    for r in randuri:
        try:
            p, v = float(r["Price"]), int(float(r["Volume"]))
        except (KeyError, TypeError, ValueError):
            continue
        if p > 0 and v > 0:
            rez.append(Tranzactie(datetime.fromisoformat(str(r["Date"])[:19]), p, v))
    return sorted(rez, key=lambda t: t.moment)


def din_copie(simbol: str, de_la: date, dosar: Path | None = None) -> list[Tranzactie]:
    """Din copia locală a studiului zilei, de la `de_la`; fără fișier, listă goală."""
    rez = []
    for an in range(de_la.year, date.today().year + 1):
        cale = (dosar or CACHE) / f"{simbol}-{an}.csv.gz"
        if not cale.is_file():
            continue
        with gzip.open(cale, "rt", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                m = datetime.fromisoformat(r["data_ora"][:19])
                if m.date() >= de_la and r["pret"] and r["volum"] and float(r["pret"]) > 0:
                    rez.append(Tranzactie(m, float(r["pret"]), int(float(r["volum"]))))
    return sorted(rez, key=lambda t: t.moment)


def ultimele(tranz: list[Tranzactie], sedinte: int) -> list[Tranzactie]:
    """Tranzacțiile ultimelor `sedinte` zile cu tranzacții."""
    zile = sorted({t.moment.date() for t in tranz})[-sedinte:]
    return [t for t in tranz if zile and t.moment.date() >= zile[0]]


def bare(tranz: list[Tranzactie], minute: int, simbol: str = "") -> tehnic.Serie:
    """Barele de câte `minute` (docstringul modulului), ca serie: `zile` = începutul fiecărei bare (datetime),
    randamentul total = închiderea (în câteva zile nu e nicio dată ex de socotit)."""
    grupuri: dict = {}
    for t in tranz:
        inceput = t.moment.replace(second=0, microsecond=0)
        inceput -= timedelta(minutes=(inceput.hour * 60 + inceput.minute) % minute)
        grupuri.setdefault(inceput, []).append(t)
    chei = sorted(grupuri)
    g = [grupuri[k] for k in chei]
    c = [x[-1].pret for x in g]
    return tehnic.Serie(simbol, chei, [x[0].pret for x in g], [max(t.pret for t in x) for x in g],
                        [min(t.pret for t in x) for x in g], c, list(c), [sum(t.pret * t.volum for t in x) for x in g])


def aduce(simbol: str, azi: date | None = None, client=None, parola=None, ceas=time.monotonic) -> Tranzactii:
    """Tranzacțiile din ultimele `ZILE_CERUTE` zile: din memorie (dacă au sub `TINE_MINTE` s), din API, iar la o
    eroare a API-ului din copia locală, cu motivul în sursă."""
    azi = azi or date.today()
    tinut = _MEMORIE.get(simbol)
    if tinut and ceas() - tinut[0] < TINE_MINTE:
        return tinut[1]
    de_la = azi - timedelta(days=ZILE_CERUTE)
    from mymoneylab import broker
    try:
        coduser, p = (parola or broker.citeste_parola)()
        with (client or broker.Client)() as c:
            c.login(coduser, p)
            rez = Tranzactii(din_api(c.trades(simbol, de_la, azi)), f"API, adus la {datetime.now():%H:%M}")
    except (broker.EroareAPI, OSError) as ex:
        lista = din_copie(simbol, de_la)
        pana = f", până la {lista[-1].moment:%d.%m.%Y}" if lista else ", fără nicio tranzacție pentru acest titlu"
        rez = Tranzactii(lista, f"copia locală a studiului zilei{pana} (API-ul n-a răspuns: {ex})")
    _MEMORIE[simbol] = (ceas(), rez)
    return rez
