"""Descărcarea automată a acțiunilor și ETF-urilor: sarcina programată a lor, separată de cea Fidelis.

De ce separată (autorul, 15.11.2026): „facem ca la Fidelis, se descarcă automat, dar cu acțiune separată, poate decid
după un timp să nu mai rulez Fidelis”. Planul: un document de lucru privat, „Revizia — orizonturile scurte”,
pasul 1.

`--seara` (19:15, cu reluări la 20:00 și 22:15, din 18.11.2026; rândul zilei apare în `DailyValues` după 18:14):
1. prețurile zilei pe tot universul (`istoric_actiuni --cu-azi`), o dată pe zi: o reluare găsește ziua deja în
   fișierul lui `REPER` și nu mai cere nimic;
2. în ultima ședință a lunii, jurnalul forecasturilor (`jurnal_forecast --scrie`), o dată: o reluare găsește
   forecasturile cu `date_pana_la` = azi și nu mai scrie (jurnalul numai adaugă; o dublură oprește);
3. bugetele noi ale titlurilor din univers, în știrile de pe bvb.ro (`bugete_noi.py`), la fiecare rulare: o știre
   apărută după 19:15 intră la reluare; ce s-a verificat nu se mai descarcă. Pasul merge și când prețurile lipsesc.
4. cursurile BNR ale anului (`curs_bnr.descarca`; și ale anului trecut, cât fișierul lui nu ajunge la 31 decembrie),
   numai când fișierul de pe disc nu are încă ziua: o cumpărare din ziua aceea se reface apoi și pe cursul zilei
   (`fisa_actiune._refacut`), iar fixul vânzării ia cursul cel mai nou (acordul autorului, 16.11.2026; până atunci,
   descărcarea era de mână). Merge și când prețurile lipsesc; un curs de pe disc schimbat în descărcare oprește
   scrierea (`curs_bnr.descarca`) și ajunge în jurnal.
5. seriile macro (`serii_macro.actualizeaza`, din 19.11.2026; planul macro, pasul 2): dobânzile BNR, BCE, Fed,
   inflația HICP, PIB-ul ajustat sezonier, titlurile pe 10 ani, S&P 500, inflația SUA, Brent, VIX, o dată pe zi (o
   reluare găsește toate seriile citite azi); o sursă căzută o lasă pe cea de pe disc și ajunge în jurnal. Din ele,
   coloana „acum” a scorului macro (`macro_la_zi`). Merge și când prețurile lipsesc.
6. știrile macro din „La Prima Oră” (`stiri_macro.actualizeaza`, din 19.11.2026; planul macro, „Pasul 6, adaos”):
   titlurile din Gmail, numai citire, o dată pe zi (o reluare găsește ziua deja citită); Gmail căzut nu oprește
   nimic și ajunge în jurnal. Merge și când prețurile lipsesc.
7. calendarul financiar bvb.ro pe tot universul fișelor (`inventar_firme.universul`, BET-XT; din 20.11.2026, planul
   fișelor pe firme, pasul 2): rândul „Urmează” și „de reactualizat” pe fiecare fișă, nu numai pe acțiunile din cont;
   o dată pe zi (o reluare găsește fișierul citit azi, cu tot universul). Merge și când prețurile lipsesc.
`--calendare`: numai pasul 7, oricând (la instalare, `docs/INSTALARE.md`, pasul 2).
Fiecare rulare lasă un rând în `jurnal.txt`, lângă fișierele de prețuri; ieșirea comenzilor chemate intră acolo, nu pe
ecran (sarcina rulează cu `pythonw`, fără consolă).
"""
import contextlib
import json
import io
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

from mymoneylab import bugete_noi, curs_bnr, istoric_actiuni, jurnal_forecast, univers, zile_bursa

DOSAR = istoric_actiuni.DOSAR
JURNAL = DOSAR / "jurnal.txt"
REPER = "TLV"                                  # cel mai lichid titlu: are rând în fiecare zi de bursă
SEARA_DE_LA = time(18, 15)


def ultima_sedinta_a_lunii(zi: date, cal) -> bool:
    """Nicio zi de bursă după `zi` în aceeași lună (numai zilele lunii: calendarul anului următor nu trebuie)."""
    d = zi + timedelta(days=1)
    while d.month == zi.month:
        if cal.lucratoare(d):
            return False
        d += timedelta(days=1)
    return True


def are_ziua(zi: date, simbol: str = REPER, dosar=DOSAR) -> bool:
    try:
        zz = istoric_actiuni.citeste(simbol, dosar)
    except FileNotFoundError:
        return False
    return bool(zz) and zz[-1].data == zi


def jurnal_scris(zi: date, cale=jurnal_forecast.FISIER) -> bool:
    """E6 și E12 scrise pe ziua aceasta (C1 poartă ca „date până la” ultima zi a lunii: nu contează aici)."""
    return any(x.date_pana_la == zi.isoformat() and x.eveniment in jurnal_forecast.EVENIMENTE
               for x in jurnal_forecast.citeste(cale))


def _ruleaza(functie, argv) -> tuple[int, str]:
    """Rulează `main`-ul unei comenzi cu ieșirea prinsă; o excepție devine cod 1, cu textul ei."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            rc = functie(argv)
        except Exception as ex:                  # noqa: BLE001 — se scrie în jurnal, sarcina nu cade fără urmă
            print(f"{type(ex).__name__}: {ex}")
            rc = 1
    return rc, " | ".join(x.strip() for x in buf.getvalue().splitlines() if x.strip())


def _jurnal(linie: str, cale=JURNAL) -> None:
    Path(cale).parent.mkdir(parents=True, exist_ok=True)
    with open(cale, "a", encoding="utf-8", newline="\n") as f:
        f.write(linie + "\n")


def _bugete() -> str:
    return bugete_noi.ruleaza({t.simbol for t in univers.incarca()})


def _cursuri_bnr(azi: date) -> str:
    """Pasul 4: fișierul BNR al anului (și al anului trecut, cât nu ajunge la 31 decembrie), când nu are ziua."""
    try:
        acoperit = curs_bnr.incarca().acoperit
    except ValueError:                           # niciun fișier pe disc
        acoperit = {}
    ani = [an for an in (azi.year - 1, azi.year)
           if acoperit.get(an, date.min) < (azi if an == azi.year else date(an, 12, 31))]
    if not ani:
        return "cursuri BNR: fișierul avea deja ziua"
    return "cursuri BNR: " + "; ".join(f"{an} până la {curs_bnr.descarca(an)[0].publicat_pana}" for an in ani)


def _serii_macro(azi: date) -> str:
    """Pasul 5: seriile macro, o dată pe zi."""
    from mymoneylab import serii_macro
    try:
        cit = serii_macro.citite()
    except (OSError, ValueError, KeyError):
        cit = {}
    if set(cit) >= set(serii_macro.SURSE) and all(cit[k] == azi.isoformat() for k in serii_macro.SURSE):
        return "serii macro: citite deja azi"
    erori = serii_macro.actualizeaza(azi)[1]
    n = len(serii_macro.SURSE)
    return f"serii macro: {n - len(erori)} din {n} aduse" + (f"; nu merge: {'; '.join(erori)}" if erori else "")


def _stiri_macro(azi: date) -> str:
    """Pasul 6: titlurile din „La Prima Oră”, o dată pe zi."""
    from mymoneylab import stiri_macro
    try:
        d = stiri_macro.incarca()
    except (OSError, ValueError):
        d = {"zile": []}
    if d.get("citit") == azi.isoformat() and any(z["zi"] == azi.isoformat() for z in d["zile"]):
        return "știri macro: citite deja azi"
    return stiri_macro.actualizeaza(azi)


def _calendare(azi: date) -> str:
    """Pasul 7: calendarul financiar bvb.ro pe tot universul fișelor, o dată pe zi."""
    from mymoneylab import inventar_firme, rezultate_la_zi
    u = inventar_firme.universul()
    try:
        d = json.loads(rezultate_la_zi.CALENDAR.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    if str(d.get("citit", ""))[:10] == azi.isoformat() and set(u) <= set(d.get("calendare", {})):
        return "calendare bvb.ro: citite deja azi"
    n = rezultate_la_zi.citeste_calendare(u)
    return f"calendare bvb.ro: {n} din {len(u)} citite"


def seara(acum: datetime, cal, preturi=istoric_actiuni.main, jurnal_pred=jurnal_forecast.main,
          are=are_ziua, scris=jurnal_scris, bugete=_bugete, cursuri=_cursuri_bnr, macro=_serii_macro,
          stiri=_stiri_macro, calendare=_calendare) -> list[str]:
    """Pașii serii; întoarce rândurile de jurnal (fără ora). Fiecare pas sare peste ce e deja făcut."""
    azi = acum.date()
    if not cal.lucratoare(azi):
        return ["seara: nu e zi de bursă"]
    if acum.time() < SEARA_DE_LA:
        return ["seara: înainte de 18:15, nedescărcat"]
    try:
        rez = [bugete()]
    except Exception as ex:                      # noqa: BLE001 — pagina bvb.ro nu oprește prețurile
        rez = [f"bugete: nu merge: {type(ex).__name__}: {ex}"]
    try:
        rez.append(cursuri(azi))
    except Exception as ex:                      # noqa: BLE001 — bnr.ro nu oprește prețurile
        rez.append(f"cursuri BNR: nu merge: {type(ex).__name__}: {ex}")
    try:
        rez.append(macro(azi))
    except Exception as ex:                      # noqa: BLE001 — sursele macro nu opresc prețurile
        rez.append(f"serii macro: nu merge: {type(ex).__name__}: {ex}")
    try:
        rez.append(stiri(azi))
    except Exception as ex:                      # noqa: BLE001 — Gmail nu oprește prețurile; fără parolă în mesaj
        rez.append(f"știri macro: nu merge: {type(ex).__name__}")
    try:
        rez.append(calendare(azi))
    except Exception as ex:                      # noqa: BLE001 — bvb.ro nu oprește prețurile
        rez.append(f"calendare bvb.ro: nu merge: {type(ex).__name__}: {ex}")
    if are(azi):
        rez.append("prețuri: ziua era deja adusă")
    else:
        rc, text = _ruleaza(preturi, ["--cu-azi"])
        rez.append(f"prețuri: cod {rc}: {text}")
        if not are(azi):
            rez.append(f"prețuri: rândul zilei lipsește la {REPER}; se reia la următoarea oră a sarcinii")
            return rez                           # fără prețurile zilei, jurnalul ar folosi ziua de ieri
    if ultima_sedinta_a_lunii(azi, cal):
        if scris(azi):
            rez.append("jurnalul forecasturilor: deja scris pe ziua aceasta")
        else:
            rc, text = _ruleaza(jurnal_pred, ["--scrie"])
            rez.append(f"jurnalul forecasturilor: cod {rc}: {text}")
    return rez


def main(argv) -> int:
    acum = datetime.now()
    cal = zile_bursa.incarca()
    if argv[:1] == ["--seara"]:
        rez = seara(acum, cal)
    elif argv[:1] == ["--calendare"]:    # numai pasul 7, oricând: o clonă nouă n-are calendarul până la prima seară
        try:
            rez = [_calendare(acum.date())]
        except Exception as ex:                  # noqa: BLE001 — se spune în jurnal, ca la seară
            rez = [f"calendare bvb.ro: nu merge: {type(ex).__name__}: {ex}"]
    else:
        print("folosire: py -m mymoneylab.descarca_actiuni --seara | --calendare", file=sys.stderr)
        return 2
    for r in rez:
        _jurnal(f"{acum.isoformat(timespec='seconds')}  {r}")
        if sys.stdout:
            print(r)
    return 1 if any("cod 1" in r or "nu merge" in r or "lipsește" in r or r.startswith("eroare") for r in rez) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
