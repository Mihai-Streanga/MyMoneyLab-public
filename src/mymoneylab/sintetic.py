"""Instanța de probă a paginii, pe date sintetice (B33, auditul din 11.11.2026; un document de lucru privat, 3).

`py -m mymoneylab.pagina --sintetic [--port N] [--fara-browser]` pornește pagina lângă cea a autorului (portul
implicit 8795, alături de 8790 și de myXTBmoney, pe 8791; `opreste_vechi` închide numai instanțele de probă, B38), fără să atingă
`date/personal/`:
  - fiecare cale de sub `date/personal/` ținută de un modul din `mymoneylab` — constantă de modul sau valoare
    implicită a unei funcții — se mută sub `tmp-sintetic/personal/`, cu aceeași cale relativă. Se caută pe toate
    modulele pachetului, nu pe o listă: o constantă nouă de date personale se mută de la sine;
  - în `tmp-sintetic/personal/portofoliu.json` se scrie un portofoliu sintetic (`PORTOFOLIU`, de aici; îl folosesc și testele);
  - contul rămâne închis: `broker.citeste_parola` refuză, deci nici API-ul, nici Gmail-ul (confirmările) nu
    se cer, iar `portofoliu.FISIER_AUTOR` nu mai e portofoliul de probă (`la_zi` nu-l reîmprospătează);
  - exporturile (xlsx, pdf) merg în `tmp-sintetic/Descarcari/`, nu în Descărcările autorului.
`tmp-sintetic/` se golește la fiecare pornire; `.gitignore` îl acoperă (`tmp-*`).

Nu acoperă: datele publice de piață (`date/piata/`, descărcările BVB) sunt aceleași ca ale autorului, iar o
descărcare pornită din instanța de probă le scrie acolo, ca instanța lui.
"""
import importlib
import inspect
import json
import pkgutil
import shutil
from datetime import date, timedelta
from pathlib import Path

import mymoneylab
from mymoneylab import portofoliu, broker

RADACINA = Path(__file__).resolve().parents[2]
PERSONAL = RADACINA / "date" / "personal"
DOSAR = RADACINA / "tmp-sintetic"
PORT = 8795   # B77 (auditul v2): pe 8791 stă permanent myXTBmoney
# ordinele deschise, valabile 30 de zile de la rulare (1.12.2026: „până la 30.11.2026”, scris fix, le scotea din pagină)
VALABIL = (date.today() + timedelta(days=30)).isoformat()
PORTOFOLIU = {"holdings": [{"symbol": "R3202A", "quantity": 2, "avgPrice": 103.2431, "type": "BOND"},
                           {"symbol": "CASH", "quantity": 500, "avgPrice": 1, "type": "CASH"}],
              "cumparari": {"R3202A": {"zi": "2026-10-28", "pret": "98.00"}},
              "ordine": [{"simbol": "R3201A", "cantitate": 2, "pret": "99.1814", "pana_la": VALABIL},
                         {"simbol": "R3204A", "cantitate": 1, "pret": "99.00", "pana_la": "2026-10-30"},
                         {"simbol": "R3202A", "cantitate": 2, "pret": "98.52", "pana_la": VALABIL,
                          "tip": "vanzare"}]}


def personala(v) -> bool:
    """Calea e sub `date/personal/`."""
    return isinstance(v, Path) and v.resolve().is_relative_to(PERSONAL.resolve())


def _module() -> list:
    """Modulele pachetului, fără acesta: `PERSONAL` de aici e reperul, nu o cale de date."""
    return [importlib.import_module(f"mymoneylab.{m.name}") for m in pkgutil.iter_modules(mymoneylab.__path__)
            if m.name != __name__.split(".")[-1]]


def _functii(mod) -> list:
    """Funcțiile definite în modul, și metodele claselor lui."""
    rez = []
    for v in vars(mod).values():
        if inspect.isfunction(v) and v.__module__ == mod.__name__:
            rez.append(v)
        elif inspect.isclass(v) and v.__module__ == mod.__name__:
            rez += [f for f in vars(v).values() if inspect.isfunction(f)]
    return rez


def ramase() -> list[str]:
    """Ce mai arată spre `date/personal/`: constantele modulelor și valorile implicite ale funcțiilor."""
    rez = []
    for mod in _module():
        rez += [f"{mod.__name__}.{k}" for k, v in vars(mod).items() if personala(v)]
        for f in _functii(mod):
            valori = list(f.__defaults__ or ()) + list((f.__kwdefaults__ or {}).values())
            rez += [f"{mod.__name__}.{f.__qualname__}()" for v in valori if personala(v)]
    return rez


def _fara_cont(*_a, **_k):
    raise broker.EroareAPI("instanța de probă pe date sintetice nu se conectează la cont")


def muta(dosar: Path = DOSAR) -> list[str]:
    """Mută datele personale sub `dosar` și închide contul; întoarce ce s-a mutat („modul.NUME”, „modul.f()”)."""
    if dosar.exists():
        shutil.rmtree(dosar)
    (dosar / "personal").mkdir(parents=True)
    (dosar / "Descarcari").mkdir()
    nou = lambda v: dosar / "personal" / v.resolve().relative_to(PERSONAL.resolve())
    parola = broker.citeste_parola
    schimba = lambda v: nou(v) if personala(v) else _fara_cont if v is parola else v
    mutate = []
    for mod in _module():
        for k, v in list(vars(mod).items()):
            if personala(v):
                setattr(mod, k, nou(v))
                mutate.append(f"{mod.__name__.split('.')[-1]}.{k}")
        for f in _functii(mod):
            if f.__defaults__ and any(personala(v) or v is parola for v in f.__defaults__):
                f.__defaults__ = tuple(schimba(v) for v in f.__defaults__)
                mutate.append(f"{mod.__name__.split('.')[-1]}.{f.__qualname__}()")
            if f.__kwdefaults__ and any(personala(v) or v is parola for v in f.__kwdefaults__.values()):
                f.__kwdefaults__ = {k: schimba(v) for k, v in f.__kwdefaults__.items()}
                mutate.append(f"{mod.__name__.split('.')[-1]}.{f.__qualname__}()")
    broker.citeste_parola = _fara_cont
    portofoliu.FISIER_AUTOR = None
    portofoliu.DESCARCARI = dosar / "Descarcari"
    portofoliu.FISIER.write_text(json.dumps(PORTOFOLIU, ensure_ascii=False, indent=1), encoding="utf-8")
    return mutate
