"""Scorul macro de acum, cu cifrele citite seara (planul macro, pasul 2, partea a doua, 19.11.2026; lista aprobată de
autor pe 18.11.2026, cu inflația HICP și PIB-ul ajustat sezonier: un document de lucru privat).

**Ce înseamnă.** Ediția scorului (`macro_scor.FACTORI`, 16.11.2026) are cifrele scrise de mână. Aici, coloana „acum” a
rândurilor care au o serie publică (`scor_final.MACRO`) se ia din seriile descărcate seara (`serii_macro`, cursul din
`curs_bnr`), iar reperul, din aceeași serie, la sfârșitul trimestrului dinainte. Rândurile fără serie (deficitul,
ratingul, CDS-ul, PNRR, gazele, statutul) rămân cum le-a scris ediția. Trimestrele următoare rămân prognozele ediției.

**Data și termenul fiecărei cifre** (`Cifra`): ziua sau perioada ei, cum vine (singură, seara, sau de mână), ziua
citirii și ziua până la care e la zi; după ea, „de reactualizat”, cu motivul. Termenul:
- singure: citirea cel mult `ZILE_CITIRE` zile în urmă (descărcarea de seară n-a mers) și cifra nu mai veche decât
  publică sursa de obicei (`_pana_la_cifra`); la dobânzi, și nicio ședință din calendar (`SEDINTE`) după ultima zi
  publicată a seriei;
- de mână: termenul din lista aprobată (`TERMEN_MANA`), de la ziua cifrei.

Ce nu se schimbă: forecasturile scrise pe ediție (M2, `actiuni_fidelis`; M4, `prognoze_macro`) rămân pe ediție.
Exercițiu, netestat, ca scorul: aici se schimbă numai de unde vin cifrele, nu regulile."""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from datetime import date, timedelta

from mymoneylab import macro_scor as m

EDITIA = date(2026, 11, 19)
ZILE_CITIRE = 5          # descărcarea rulează în zilele de bursă; un weekend lung încape
LUNI = ("ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie", "octombrie",
        "noiembrie", "decembrie")
TE = "trimestrele: Trading Economics, prognoza din ediția 16.11.2026"

# ședințele de politică monetară, din calendarul oficial (cum e citit în plan, pasul 2): după una din ele, seria
# trebuie să aibă o zi publicată după ea, altfel decizia nu e încă în cifră
SEDINTE = {
    "bnr": ("2026-11-12", "2027-01-19", "2027-02-17"),   # bnr.ro, comunicatul din 12.11.2026 și prezentarea
                                                          # Raportului asupra inflației, 16.11.2026; citit 19.11.2026;
                                                          # bnr.ro, „Calendarul ședințelor CA pe probleme de politică
                                                          # monetară”, citit 10.12.2026: decembrie 2026, „Nu există
                                                          # evenimente în această lună”; ianuarie 2027, 19.01
    "fed": ("2026-12-09",),
    "bce": ("2026-12-17", "2027-02-04", "2027-03-18", "2027-04-29", "2027-06-10", "2027-07-22", "2027-09-09",
            "2027-10-28", "2027-12-16"),     # ecb.europa.eu, citit 18.11.2026
}
SURSA = {
    "bnr": "BIS, WS_CBPOL/D.RO",
    "fed": "BIS, WS_CBPOL/D.US (mijlocul intervalului + 0,125)",
    "bce": "BCE, Data Portal, FM.D.U2.EUR.4F.KR.DFR.LEV",
    "inflatie": "Eurostat, HICP, prc_hicp_minr (cifra INS rămâne în textul capitolului; prognozele sunt pe indicele "
                "INS)",
    "pib": "Eurostat, namq_10_gdp, ajustat sezonier (SCA)",
    "curs": "BNR, cursul de referință, nbrfxrates",
    "sp500": "Yahoo Finance, ^GSPC",
    "brent": "EIA, RBRTE",
    "vix": "Cboe, VIX_History.csv",
}
# de mână: (zile, termenul în cuvinte), din lista aprobată pe 18.11.2026
TERMEN_MANA = {
    "deficitul bugetar și guvernul": (30, "o lună: execuția bugetară lunară (MF), notificările Eurostat (aprilie, "
                                          "octombrie), un guvern nou"),
    "ratingul și perspectiva": (90, "3 luni, până se citește calendarul revizuirilor S&P, Fitch, Moody's"),
    "CDS-ul pe 5 ani (prețul asigurării împotriva neplății)": (30, "o lună; fără serie gratuită"),
    "PNRR și fondurile UE": (90, "3 luni, sau la o plată ori o cerere"),
    "gazele în Europa (TTF)": (7, "o săptămână; fără sursă oficială gratuită"),
    "FTSE, MSCI, OCDE": (90, "3 luni, sau la revizuirile FTSE (martie, septembrie), MSCI (iunie), OCDE"),
}
# rândurile de pe pagină care nu sunt cifre ale coloanei „acum”
PROGNOZE = ("prognozele pe trimestre (Trading Economics; inflația: Raportul BNR)", date(2026, 12, 31),
            "până la sfârșitul trimestrului IV 2026, când prima coloană de prognoză devine trecut; sau la ediția nouă")
SECTIUNI = ("cifrele din secțiunile capitolului", date(2027, 2, 24),
            "săptămâna de după Raportul BNR asupra inflației din 17.02.2027 (februarie, mai, august, noiembrie)")


@dataclass(frozen=True)
class Cifra:
    ce: str
    singura: bool       # se citește singură, seara
    cifra: str          # cum se vede
    zi: str             # ziua sau perioada cifrei
    citit: date | None  # ziua citirii
    pana_la: date       # ultima zi la zi
    termen: str         # termenul, în cuvinte
    motiv: str = ""     # de ce e de reactualizat, când e

    def de_reactualizat(self, azi: date) -> bool:
        return bool(self.motiv) or azi > self.pana_la


def zi_ro(z: date) -> str:
    return f"{z:%d.%m.%Y}"


def _luna(k: str) -> str:
    a, l = k.split("-")
    return f"{LUNI[int(l) - 1]} {a}"


def _trimestru(k: str) -> str:
    a, t = k.split("-T")
    return f"trimestrul {'I II III IV'.split()[int(t) - 1]} {a}"


def _sfarsit_luna(a: int, l: int) -> date:
    return (date(a + l // 12, l % 12 + 1, 1)) - timedelta(days=1)


def _pana_la_cifra(k: str, cheie: str) -> tuple[date, str]:
    """Până când e la zi cifra unei serii, după cât de des publică sursa (cheia: ziua, luna sau trimestrul)."""
    if k == "inflatie":
        a, l = map(int, cheie.split("-"))
        return _sfarsit_luna(a, l + 1) + timedelta(days=25), "lunar: luna următoare apare în cel mult ~7 săptămâni"
    if k == "pib":
        a, t = map(int, cheie.split("-T"))
        return _sfarsit_luna(a, 3 * t + 3) + timedelta(days=70), "trimestrial: trimestrul următor, ~70 de zile după el"
    z = date.fromisoformat(cheie)
    if k == "brent":
        return z + timedelta(days=14), "EIA publică o dată pe săptămână: cel mult 14 zile în urmă"
    if k in ("bnr", "fed", "bce"):
        return z + timedelta(days=14), "seria publicată cel mult 14 zile în urmă, și fiecare ședință în ea"
    return z + timedelta(days=7), "zilnic: cel mult 7 zile în urmă"


def _de_la(serie: dict, ultima: str) -> str:
    """Ziua din care valoarea ultimei zile e neschimbată (seriile de dobânzi păstrează numai schimbările)."""
    v, start = serie[ultima], ultima
    for k in sorted(serie, reverse=True):
        if serie[k] != v:
            break
        start = k
    return start


def _mana(f: m.Factor, ziua_editiei: date = EDITIA) -> Cifra:
    zile, termen = TERMEN_MANA[f.ce]
    g = re.fullmatch(r"(\d\d)\.(\d\d)\.(\d{4})", f.zi)
    z = date(int(g[3]), int(g[2]), int(g[1])) if g else ziua_editiei
    return Cifra(f.ce, False, m.cifra(f, 0), f.zi, ziua_editiei, z + timedelta(days=zile), termen)


def factori(azi: date | None = None, sm: dict | None = None, citite: dict | None = None, curs=None,
            editie=None) -> tuple[tuple, dict]:
    """(rândurile scorului cu „acum” la zi, `Factor.ce` → `Cifra`). `sm`: seriile (`serii_macro.incarca`);
    `citite`: ziua citirii pe serie; `curs`: ziua → `curs_bnr.Curs` pe euro. Fără ele, de pe disc. O serie lipsă
    lasă cifra ediției, „de reactualizat”."""
    from mymoneylab import scor_final as sf
    azi = azi or date.today()
    if sm is None:
        from mymoneylab import serii_macro
        try:
            sm, citite = serii_macro.incarca(), serii_macro.citite()
        except (OSError, ValueError, KeyError):
            sm, citite = {}, {}
    if curs is None:
        curs = _curs_de_pe_disc()
    q = sf.trimestrul_dinainte(azi)
    rez, cifre = [], {}
    for f in (m.FACTORI if editie is None else editie):
        k = sf.MACRO.get(f.ce)
        if k is None:
            rez.append(f)
            cifre[f.ce] = _mana(f)
            continue
        try:
            g, c = _din_serie(f, k, sm, citite or {}, curs, azi, q, sf)
        except (KeyError, ValueError, TypeError, IndexError) as ex:     # seria lipsă: cifra ediției, marcată
            g = f
            c = Cifra(f.ce, True, m.cifra(f, 0), f.zi, None, EDITIA, "seria, adusă seara",
                      f"seria lipsește ({type(ex).__name__}: {ex}); cifra e a ediției din {zi_ro(EDITIA)}")
        rez.append(g)
        cifre[f.ce] = c
    return tuple(rez), cifre


def _curs_de_pe_disc():
    from mymoneylab import curs_bnr
    try:
        c = curs_bnr.incarca()
    except (OSError, ValueError):
        return None
    def curs(z: date):
        """Ultimul curs publicat până la Z (cel de azi apare la prânz; seara, fișierul îl are)."""
        ultima = max((d for d in c.zile if d <= z), default=None)
        if ultima is None:
            raise ValueError(f"niciun curs BNR până la {z}")
        return c.curs("EUR", ultima, curs_bnr.IN_ZIUA)
    return curs


def _din_serie(f: m.Factor, k: str, sm: dict, citite: dict, curs, azi: date, q: date, sf) -> tuple:
    """(rândul cu „acum” din serie, `Cifra`)."""
    minus, motiv = f.minus, ""
    if k == "curs":
        if curs is None:
            raise ValueError("cursurile BNR lipsesc de pe disc")
        c, cr = curs(azi), curs(q)
        v, cheie, zi = float(c.valoare), c.publicat.isoformat(), zi_ro(c.publicat)
        reper, reper_zi, citit = float(cr.valoare), zi_ro(q), c.publicat
    else:
        s = sm[k]
        cheie = max(x for x in s if x <= azi.isoformat()) if k not in ("inflatie", "pib") else max(s)
        v = s[cheie]
        citit = date.fromisoformat(citite[k]) if citite.get(k) else None
        if k == "inflatie":
            zi, kq = _luna(cheie), q.isoformat()[:7]
            if cheie <= kq:         # luna sfârșitului de trimestru nu e încă publicată: reperul, trimestrul dinainte
                kq = sf.trimestrul_dinainte(q - timedelta(days=1)).isoformat()[:7]
            ks = [x for x in s if x <= kq]
            reper, reper_zi = s[ks[-1]], _luna(ks[-1])
        elif k == "pib":
            zi, reper, reper_zi = _trimestru(cheie), None, ""
        elif k in ("bnr", "fed", "bce"):
            zi = f"{zi_ro(date.fromisoformat(cheie))}, neschimbată din {zi_ro(date.fromisoformat(_de_la(s, cheie)))}"
            reper, reper_zi = sf.la_zi(s, q), zi_ro(q)
            dupa = [x for x in SEDINTE.get(k, ()) if cheie < x <= azi.isoformat()]
            if dupa:
                motiv = (f"ședința din {zi_ro(date.fromisoformat(dupa[0]))} nu e încă în serie (publicată până la "
                         f"{zi_ro(date.fromisoformat(cheie))})")
        else:
            zi = zi_ro(date.fromisoformat(cheie))
            reper, reper_zi = sf.la_zi(s, q, 10), zi_ro(q)
            if k == "sp500":
                i = sf.inflatie_sua(sm["cpi_sua"], azi)
                if i is None:
                    raise ValueError("inflația americană lipsește")
                minus = round(i / 4, 2)
    if reper is None and f.fel in (m.SCHIMBARE, m.PROCENT):
        raise ValueError(f"reperul pe {zi_ro(q)} lipsește")
    sursa = f"acum: {SURSA[k]}, citit {zi_ro(citit) if citit else '?'}"
    if k == "sp500":
        sursa += (f"; inflația americană {m.numar(minus * 4, 1)}% pe an (BLS, CPI-U), adică {m.numar(minus, 2)}% pe "
                  "trimestru")
    sursa += "; " + ((TE if f.prognoza == m.TE else "trimestrele: " + f.prognoza)
                     if any(x is not None for x in f.valori[1:]) else "fără prognoză")
    g = replace(f, valori=(float(v),) + tuple(f.valori[1:]), zi=zi, sursa=sursa, minus=minus,
                reper=None if reper is None else float(reper), reper_zi=reper_zi or f.reper_zi)
    pana, termen = _pana_la_cifra(k if k != "curs" else "zilnic", cheie)
    if citit is not None and citit + timedelta(days=ZILE_CITIRE) < pana:
        pana = citit + timedelta(days=ZILE_CITIRE)
    if citit is None:
        motiv = motiv or "ziua citirii lipsește"
    return g, Cifra(f.ce, True, m.cifra(g, 0), zi, citit, pana, termen, motiv)


def scor(ff=None) -> tuple:
    return m.scor(ff if ff is not None else factori()[0])


def pe_scurt(cifre: dict, azi: date) -> str:
    """„13 la zi, 2 de reactualizat (gazele, CDS-ul)”, pe cifrele coloanei „acum”."""
    vechi = [c for c in cifre.values() if c.de_reactualizat(azi)]
    sing = sum(c.singura for c in cifre.values())
    t = (f"{len(cifre) - len(vechi)} din {len(cifre)} cifre la zi ({sing} citite singure, seara; "
         f"{len(cifre) - sing} de mână)")
    return t + (f"; de reactualizat: {', '.join(c.ce for c in vechi)}" if vechi else "")
