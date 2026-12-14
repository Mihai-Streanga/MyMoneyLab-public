"""Ce urmează pe o firmă: evenimentele din calendarul financiar bvb.ro, ce se reface după fiecare și ce forecast se
judecă atunci (cererea autorului, 19.11.2026: „pe fiecare simbol în analiză trebuie să avem un rând undeva la vedere
unde spunem: urmează cutare la data cutare, se reface”; planul: un document de lucru privat,
pasul 2).

**Regula, pentru orice firmă:** forecastul pe un raport se scrie înainte de publicare și se judecă după; analiza de
dinainte (ediția scorului) rămâne, ca să se vadă ce s-a mutat. Un forecast scris după publicare nu se judecă: răspunsul
e deja public, iar prețul l-a prins (la P9, cele 14 firme publicate înainte de 18.11 sunt „informație, nu judecată”).

**Sursa:** `date/cache/calendar_bvb.json` (`rezultate_la_zi.citeste_calendare`, odată cu indicatorii bvb.ro, pe acțiunile
din cont), cu adunările acționarilor din „Calendar AGA” al aceleiași pagini (autorul, 21.11.2026: „da”); forecasturile,
din jurnal (`jurnal_forecast.citeste`). Ce nu acoperă: evenimentele care nu stau în cele două calendare (ratingul,
insiderii, deciziile ANRE).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from mymoneylab import jurnal_forecast as jf
from mymoneylab import rezultate_la_zi

# Rândurile scorului fundamental pe care le reface un raport (`fundamental_scor`, numerele rândurilor): orice raport
# periodic mută profitul pe 12 luni, capitalurile și datoria; numai cel anual aduce fluxul de numerar pe an, auditorul
# și indicatorii pe an.
SE_REFAC_RAPORT = (1, 2, 13, 14, 15, 16, 18, 20, 28, 29)
SE_REFAC_ANUAL = (3, 4, 5, 6, 7, 19, 21, 22, 24, 26)
SE_REFAC_AGA = (8, 9, 25, 26, 27, 30)          # bugetul și dividendul votate
# Pe fiecare rând, evenimentele care îl schimbă, pe orice firmă (pasul 2 al planului analizei fundamentale, „Pe fiecare
# rând, evenimentul care îl schimbă”): (evenimentul, rândurile, de unde se află singur). Pe pagina „Analize” →
# Fundamentală, în grila scorului; numai rapoartele se văd azi singure, din calendar (`evenimente`).
EVENIMENTE = (
    ("raportul periodic (trimestru, semestru, an)", SE_REFAC_RAPORT,
     "calendarul financiar bvb.ro, pe acțiunile din cont; rândul „Urmează” de pe fișa firmei"),
    ("raportul anual, în plus", SE_REFAC_ANUAL, "același calendar („anual”)"),
    ("prețul, în fiecare seară", (13, 14, 15, 16, 17, 25), "descărcarea de seară"),
    ("AGA: bugetul și dividendul", SE_REFAC_AGA,
     "data, din „Calendar AGA” bvb.ro (rândul „Urmează”); ce s-a votat, din știrile bvb.ro (`bugete_noi.py`) și "
     "„Info dividend” (`dividende_bvb.py`)"),
    ("ratingul", (10, 23), "rapoartele curente ale firmei, pe bvb.ro: de citit"),
    ("notificările insiderilor și de prag", (31, 32),
     "rândul 31: rapoartele curente, pe bvb.ro: de citit; rândul 32: notificările „art. 19”, citite din PDF-uri "
     "(`conducerea.py`, la scrierea lunară)"),
    ("decizia autorității (firmele reglementate)", (11,), "rapoartele curente; site-ul autorității: de citit"),
    ("inflația pe an (Eurostat, în februarie)", (2, 11), "`date/piata/macro/inflatie.json`"),
    ("o ediție Fidelis nouă (reperul se mută)", (13, 25, 28), "Fidelis-ul de referință, ca la M2"),
    ("proiectele mari", (12,), "raportul anual, rapoartele curente: de citit"),
)


def pe_rand(nr: int) -> tuple:
    """Numele evenimentelor care schimbă rândul `nr` (`EVENIMENTE`)."""
    return tuple(ce for ce, rr, _ in EVENIMENTE if nr in rr)


# Evenimentul din jurnal judecat de raportul respectiv: P9 (profitul pe 9 luni) de raportul pe trimestrul III.
JUDECA = ((re.compile(r"trimestrul III\b", re.I), "P9"),)


@dataclass(frozen=True)
class Eveniment:
    zi: date
    ce: str
    raport: bool            # rezultate (nu teleconferința)
    randuri: tuple          # rândurile scorului care se refac
    forecast: tuple         # (eveniment, regula, p, scris) din jurnal, judecate de el


def calendar(simbol: str, cale=rezultate_la_zi.CALENDAR) -> tuple[list[tuple[date, str]], str | None]:
    """(evenimentele simbolului, ziua citirii) din calendarul păstrat; fără fișier sau fără simbol, ([], None)."""
    try:
        d = json.loads(Path(cale).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return [], None
    cal = d.get("calendare", {})
    if simbol.upper() not in cal:          # simbolul nu s-a citit: nu „nimic în calendar”
        return [], None
    return [(date.fromisoformat(z), ce) for z, ce in cal[simbol.upper()]], (d.get("citit") or "")[:10] or None


def _e_raport(ce: str) -> bool:
    return bool(re.search(r"rezultat|raport", ce, re.I)) and not re.search(r"teleconferin", ce, re.I)


def evenimente(simbol: str, jurnal: list | None = None, cale=rezultate_la_zi.CALENDAR) -> tuple[list[Eveniment], str | None]:
    """Toate evenimentele din calendar ale simbolului, cu ce se reface și ce se judecă; și ziua citirii."""
    zz, citit = calendar(simbol, cale)
    jurnal = jf.citeste() if jurnal is None else jurnal
    rez = []
    for z, ce in sorted(zz):
        aga = bool(rezultate_la_zi.AGA.search(ce))
        raport = _e_raport(ce) and not aga
        randuri = ((SE_REFAC_RAPORT + (SE_REFAC_ANUAL if re.search(r"anual", ce, re.I) else ())) if raport else
                   SE_REFAC_AGA if aga else ())
        fc = ()
        if raport:
            ev = {e for tipar, e in JUDECA if tipar.search(ce)}
            fc = tuple((f.eveniment, f.regula, f.p, f.scris) for f in jurnal
                       if f.simbol == simbol.upper() and f.eveniment in ev and date.fromisoformat(f.scris) < z)
        rez.append(Eveniment(z, ce, raport, tuple(sorted(randuri)), fc))
    return rez, citit


def intervale(nr) -> str:
    """1, 2, 13, 14, 15, 16, 18 → „1, 2, 13–16, 18”."""
    grupuri = []
    for x in sorted(nr):
        if grupuri and x == grupuri[-1][-1] + 1:
            grupuri[-1].append(x)
        else:
            grupuri.append([x])
    return ", ".join(f"{g[0]}–{g[-1]}" if len(g) > 2 else ", ".join(map(str, g)) for g in grupuri)


def urmatoare(simbol: str, azi: date, jurnal: list | None = None, cale=rezultate_la_zi.CALENDAR,
              transcrise: dict | None = None) -> tuple[list[Eveniment], list[Eveniment], str | None]:
    """(cele care vin, de azi încolo; cele trecute și netranscrise încă în rezultatele la zi; ziua citirii). Un raport
    publicat și transcris înaintea datei anunțate nu mai „vine” (`rezultate_la_zi.acoperit`)."""
    toate, citit = evenimente(simbol, jurnal, cale)
    transcrise = rezultate_la_zi.incarca() if transcrise is None else transcrise
    r = transcrise.get(simbol.upper())
    vin = [e for e in toate if e.zi >= azi and not (e.raport and r is not None and r.publicat <= e.zi
                                                   and rezultate_la_zi.acoperit(r, e.zi))]
    restante = [e for e in toate if e.zi < azi and e.raport and not rezultate_la_zi.acoperit(r, e.zi)]
    return vin, restante, citit
