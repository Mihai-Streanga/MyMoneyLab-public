"""Când vine următorul dividend și cât, pentru acțiunile din cont și cele 20 din BET (ideea autorului, 9.11.2026: ca
să decidă dacă vinde acum sau așteaptă dividendul). Descriptiv: data și suma, cu sursa, fără verdict.

**Trei surse, de la sigur la nesigur** (probate pe 9.11.2026, pe cele 20 din BET):
  1. **Aprobat** — pagina bvb.ro „Info dividend” (`dividende_bvb.ADRESA`) arată dividendul imediat după ce l-a votat
     adunarea acționarilor (AGA), cu data ex, data înregistrării și data plății, înainte de data ex (SFG, 0,932 lei,
     data ex 12.11.2026, plata 7.12.2026). Sursa sigură.
  2. **Adunarea anunțată** — pagina titlului (`ADRESA_TITLU`) are „Calendar Financiar” (`gvCF`) și „Calendar AGA”
     (`gvAGA`). **Calendarul financiar nu are datele ex-dividend** (pe toate 20: rezultatele trimestriale,
     teleconferințele, la SNP și adunarea anuală din 22.04.2027); are numai ziua în care se votează dividendul. Se
     păstrează adunările viitoare: rândurile din `gvAGA` și cele din `gvCF` care pomenesc AGA.
  3. **După obiceiul anilor trecuți** — plățile din ultimele 12 luni, mutate cu un an înainte (cu aceeași sumă brută).
     Multe companii plătesc de două ori pe an (TLV, SNP, H2O, SFG, FP), deci se mută toate, nu numai ultima. Lângă
     fiecare: în câți din ultimii 3 ani a fost o plată la cel mult `ABATERE` zile de data aceea (ani socotiți numai de
     când titlul are istoric de prețuri). O estimare la cel mult `ACOPERIT` zile de un dividend aprobat nu se mai
     arată: aprobatul o înlocuiește. La fel când dividendul de anul acesta s-a dat deja, mai devreme decât anul trecut
     (SFG: 24.11.2025, apoi 12.11.2026): plata nouă înlocuiește estimarea cea mai apropiată de ea, la cel mult
     `ACOPERIT` zile, și numai pe aceea, ca la două plăți pe an a doua să rămână.

**Ziua ex în anii trecuți** (`ziua_ex`): pe ultimele `ULTIMELE` date ex din istoricul prețurilor, dividendul brut ca
procent din închiderea neajustată din ziua de bursă dinainte, și cât s-a mișcat prețul în prima zi de bursă de la data
ex încolo (închiderea ajustată, fără dividende, deci trecută prin split-uri). Mișcarea zilei cuprinde și piața, nu
numai dividendul. Lăsate deoparte, cu motiv: ziua ex fără tranzacții în `ZILE_FARA` zile, o ajustare chiar în ziua ex
(split, acțiuni gratuite: cele două serii diferă cu peste 0,5%), închidere lipsă.

**Ultima zi în care cumperi ca să primești** = ziua de bursă dinaintea datei ex (`dividende_bvb`, „Cine îl primește”).
**Cât intră în cont, pe pozițiile tale**: cantitatea × brut × (1 − impozitul pe dividende din anul plății,
`dividende_bvb.IMPOZIT`), minus comisionul brokerului de 1% (cel puțin 0,2, cel mult 1 euro, la cursul BNR; SPEC,
„Profilurile de cost”). Pentru estimări, impozitul din anul datei estimate; un an fără cotă cunoscută ia ultima cotă.

Ce nu acoperă: dividendele votate dar încă neapărute pe „Info dividend” (câteva zile după AGA); returnările de
capital (FP) și acțiunile gratuite; suma estimată e cea de anul trecut, nu o prognoză.

`py -m mymoneylab.dividend_urmator [--portofoliu CALE]`: descarcă „Info dividend” și paginile titlurilor, scrie
textul. Fără `--portofoliu`, portofoliul din `portofoliu.FISIER`; lipsă, numai cele 20 din BET.
"""
import argparse
import html
import re
import sys
import time
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from statistics import median

from mymoneylab import bet, curs_bnr, dividende_bvb, istoric_actiuni, portofoliu, univers, zile_bursa

ADRESA_TITLU = "https://bvb.ro/FinancialInstruments/Details/FinancialInstrumentsDetails.aspx?s={s}"
ABATERE = 30          # zile: o plată din alt an „pe atunci”
ACOPERIT = 60         # zile: estimarea înlocuită de un dividend aprobat
ULTIMELE = 5          # date ex măsurate în istoricul prețurilor
ZILE_FARA = 7         # zile fără tranzacții după data ex: mișcarea nu mai e a zilei
COMISION_MIN, COMISION_MAX = Decimal("0.2"), Decimal("1")      # euro
LUNI = ("ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie", "octombrie",
        "noiembrie", "decembrie")


@dataclass(frozen=True)
class Aprobat:
    simbol: str
    data_ex: date
    data_plata: date | None
    dividend: Decimal            # brut, lei pe acțiune
    an: int | None


@dataclass(frozen=True)
class Adunare:
    data: date
    ce: str
    sursa: str                   # „calendar AGA” sau „calendar financiar”


@dataclass(frozen=True)
class Estimat:
    data: date                   # data ex de anul trecut, mutată cu un an
    dividend: Decimal            # suma brută de anul trecut
    anul_trecut: date
    ani_cu_plata: int            # din `ani_posibili`, ani cu o plată la cel mult ABATERE zile
    ani_posibili: int


@dataclass(frozen=True)
class ZiEx:
    data_ex: date
    zi: date                     # prima zi de bursă de la data ex
    dividend_pct: Decimal        # brut / închiderea din ziua de bursă dinainte
    pret_pct: Decimal            # închiderea ajustată din `zi` / cea din ziua dinainte − 1


# ---------------------------------------------------------------- citirea paginilor

def citeste_aprobate(text: str, azi: date) -> list[Aprobat]:
    """Rândurile din „Info dividend” (pagina în română) cu data ex de azi încolo."""
    i = text.find('id="gv"')
    if i < 0:
        raise ValueError("pagina „Info dividend” nu are tabelul `gv`")
    randuri = re.findall(r"<tr.*?</tr>", text[i:text.find("</table>", i)], re.S)
    cap = dividende_bvb._celule(randuri[0])
    def col(nume):
        if nume not in cap:
            raise ValueError(f"„Info dividend”: lipsește coloana {nume}: {cap}")
        return cap.index(nume)
    c_ex, c_div, c_pl, c_an = col("Data ex dividend"), col("Dividend"), col("Data platii"), col("An")
    rez = []
    for r in randuri[1:]:
        c = dividende_bvb._celule(r)
        if not c[c_ex] or not c[c_div]:
            continue
        ex = dividende_bvb._data(c[c_ex])
        if ex < azi:
            continue
        rez.append(Aprobat(c[0].split()[0], ex, dividende_bvb._data(c[c_pl]) if c[c_pl] else None,
                           dividende_bvb._suma(c[c_div], False), int(c[c_an]) if c[c_an] else None))
    return sorted(rez, key=lambda a: (a.simbol, a.data_ex))


def _data_lunga(text: str) -> date:
    """„22 aprilie 2027” → date(2027, 4, 22)."""
    z, l, a = text.split()
    return date(int(a), LUNI.index(l.lower()) + 1, int(z))


def _randuri_calendar(text: str, tabel: str) -> list[tuple[date, str]]:
    m = re.search(r'id="%s".*?</table>' % tabel, text, re.S)
    if not m:
        raise ValueError(f"pagina titlului nu are tabelul `{tabel}`")
    rez = []
    for td in re.findall(r"<tr>\s*<td[^>]*>(.*?)</td>\s*</tr>", m.group(0), re.S):
        data = re.search(r'class="[^"]*evDate[^"]*">(.*?)</div>', td, re.S)
        if not data:
            continue
        ce = td[data.end():]
        curat = lambda x: html.unescape(re.sub(r"<[^>]+>|\s+", " ", x)).strip()
        rez.append((_data_lunga(curat(data.group(1))), curat(ce)))
    return rez


def citeste_adunari(text: str, azi: date) -> list[Adunare]:
    """Adunările acționarilor de azi încolo, din „Calendar AGA” și din rândurile „Calendar Financiar” cu AGA."""
    rez = [Adunare(d, ce, "calendar AGA") for d, ce in _randuri_calendar(text, "gvAGA") if d >= azi]
    rez += [Adunare(d, ce, "calendar financiar") for d, ce in _randuri_calendar(text, "gvCF")
            if d >= azi and re.search(r"\bAGA\b|Adunarea Generala", ce)]
    return sorted(set(rez), key=lambda a: (a.data, a.sursa))


# ---------------------------------------------------------------- socoteala

def _plus_ani(d: date, ani: int) -> date:
    try:
        return d.replace(year=d.year + ani)
    except ValueError:                       # 29 februarie
        return d.replace(year=d.year + ani, day=28)


def _inlocuita(data_ex: date, date_ex: list[date]) -> date | None:
    """Data ex de anul trecut pe care o înlocuiește plata din `data_ex`: cea care, mutată cu un an, e cel mai aproape
    de ea, la cel mult ACOPERIT zile."""
    departe = lambda d: abs((_plus_ani(d, 1) - data_ex).days)
    veche = min((d for d in date_ex if d < data_ex), key=departe, default=None)
    return veche if veche is not None and departe(veche) <= ACOPERIT else None


def dupa_obicei(plati: list, azi: date, aprobate: list[Aprobat] = (), de_la: date | None = None) -> list[Estimat]:
    """Plățile cu data ex în ultimele 12 luni (de la azi − 1 an, inclusiv, până ieri), mutate cu un an.
    `de_la`: prima zi din istoricul prețurilor; anii dinainte nu se socotesc posibili."""
    rez, date_ex = [], sorted({p.data_ex for p in plati})
    date_deja = {_inlocuita(d, date_ex) for d in date_ex if d < azi}
    for p in sorted(plati, key=lambda p: p.data_ex):
        if not _plus_ani(azi, -1) <= p.data_ex < azi:
            continue
        estimat = _plus_ani(p.data_ex, 1)
        if p.data_ex in date_deja or any(abs((a.data_ex - estimat).days) <= ACOPERIT for a in aprobate):
            continue
        cu, posibili = 0, 0
        for k in (1, 2, 3):
            atunci = _plus_ani(estimat, -k)
            if de_la is not None and atunci - timedelta(days=ABATERE) < de_la:
                continue
            posibili += 1
            cu += any(abs((q.data_ex - atunci).days) <= ABATERE for q in plati)
        rez.append(Estimat(estimat, p.dividend, p.data_ex, cu, posibili))
    return rez


def completeaza(istoric: dict, plati: list) -> None:
    """Adaugă în istoric plățile din pagină cu o dată ex pe care titlul nu o are. Datele ex se rețin înainte: două
    plăți noi cu aceeași dată ex intră amândouă (`ziua_ex` le adună)."""
    avute = {(s, q.data_ex) for s, vechi in istoric.items() for q in vechi}
    for p in plati:
        if (p.simbol, p.data_ex) not in avute:
            istoric.setdefault(p.simbol, []).append(p)


def ziua_ex(zile: list, plati: list, ultimele: int = ULTIMELE) -> tuple[list[ZiEx], list[str]]:
    """(ultimele `ultimele` zile ex măsurate, cele lăsate deoparte și de ce). Mai multe plăți cu aceeași dată ex se
    adună."""
    pe_data = {}
    for p in plati:
        pe_data[p.data_ex] = pe_data.get(p.data_ex, Decimal(0)) + p.dividend
    rez, lasate = [], []
    for ex in sorted(pe_data):
        k = next((i for i, z in enumerate(zile) if z.data >= ex), None)
        if k is None or k == 0:
            continue                                     # în afara istoricului de prețuri
        z, inainte = zile[k], zile[k - 1]
        if (z.data - ex).days > ZILE_FARA:
            lasate.append(f"{ex}: prima zi cu tranzacții abia pe {z.data}")
            continue
        if None in (z.inchidere, inainte.inchidere):
            lasate.append(f"{ex}: lipsește închiderea neajustată")
            continue
        r_aj = z.inchidere_ajustata / inainte.inchidere_ajustata
        r_ne = z.inchidere / inainte.inchidere
        if abs(r_aj / r_ne - 1) > Decimal("0.005"):
            lasate.append(f"{ex}: ajustare (split, acțiuni gratuite) chiar în ziua ex")
            continue
        rez.append(ZiEx(ex, z.data, pe_data[ex] / inainte.inchidere, r_aj - 1))
    return rez[-ultimele:], lasate


def ultima_zi_de_cumparare(data_ex: date, calendar) -> date | None:
    """Ziua de bursă dinaintea datei ex; None dacă anul nu e în calendar."""
    zi = data_ex
    for _ in range(15):
        zi -= timedelta(days=1)
        try:
            if calendar.lucratoare(zi):
                return zi
        except ValueError:
            return None
    return None


def impozit(an: int) -> Decimal:
    return dividende_bvb.IMPOZIT.get(an, dividende_bvb.IMPOZIT[max(dividende_bvb.IMPOZIT)])


def in_cont(dividend: Decimal, cantitate: int, an: int, curs_eur: Decimal) -> Decimal:
    """Banii care intră în cont: brut × cantitate − impozitul − comisionul (1%, între 0,2 și 1 euro), la ban."""
    dupa_impozit = dividend * cantitate * (1 - impozit(an))
    comision = min(max(dupa_impozit * dividende_bvb.COMISION, COMISION_MIN * curs_eur), COMISION_MAX * curs_eur)
    return (dupa_impozit - comision).quantize(Decimal("0.01"), ROUND_HALF_UP)


# ---------------------------------------------------------------- textul

def _zi(d: date) -> str:
    return d.strftime("%d.%m.%Y")


def _lei(x: Decimal, zec: int = 4) -> str:
    t = f"{x:,.{zec}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return t.rstrip("0").rstrip(",") if zec > 2 else t


def _pc(x: Decimal) -> str:
    return f"{x * 100:+.1f}%".replace(".", ",").replace("-", "−")


def bloc(simbol: str, eticheta: str, aprobate, estimate, adunari, zile_ex, lasate, ultimul, calendar,
         cantitate: int | None = None, curs_eur: Decimal | None = None) -> list[str]:
    """Rândurile unui titlu. `ultimul`: (ziua, închiderea) din istoric sau None."""
    r = [f"{simbol} — {eticheta}"]
    pret = f" din închiderea de {_zi(ultimul[0])}" if ultimul else ""
    def cat(d, an):
        t = f"{_lei(d)} lei brut pe acțiune"
        if ultimul:
            t += f" ({_pc(d / ultimul[1]).lstrip('+')}{pret})"
        if cantitate and curs_eur:
            t += f"; pe cele {cantitate} ale tale, în cont ~{_lei(in_cont(d, cantitate, an, curs_eur), 2)} lei"
        return t
    for a in aprobate:
        uz = ultima_zi_de_cumparare(a.data_ex, calendar)
        r.append(f"  aprobat (Info dividend, sigur): data ex {_zi(a.data_ex)}"
                 + (f" (cumperi cel târziu pe {_zi(uz)})" if uz else "")
                 + (f", plata {_zi(a.data_plata)}" if a.data_plata else "")
                 + f"; {cat(a.dividend, (a.data_plata or a.data_ex).year)}")
    for e in estimate:
        r.append(f"  după obiceiul anilor trecuți, poate aluneca: ~{_zi(e.data)}, {cat(e.dividend, e.data.year)} "
                 f"(cât anul trecut, data ex {_zi(e.anul_trecut)}); plată pe atunci în {e.ani_cu_plata} din "
                 f"{e.ani_posibili} ani")
    if not aprobate and not estimate:
        r.append("  niciun dividend aprobat și nicio plată în ultimele 12 luni")
    for a in adunari:
        r.append(f"  adunarea acționarilor anunțată ({a.sursa}): {_zi(a.data)}, {a.ce}")
    if len(zile_ex) == 1:
        z = zile_ex[0]
        r.append(f"  în ziua ex, o singură dată măsurată, {_zi(z.data_ex)}: prețul {_pc(z.pret_pct)}, dividendul "
                 f"{_pc(z.dividend_pct).lstrip('+')} din preț")
    elif zile_ex:
        r.append(f"  în ziua ex, pe ultimele {len(zile_ex)} date ex: prețul de obicei "
                 f"{_pc(Decimal(median(z.pret_pct for z in zile_ex)))}, dividendul "
                 f"{_pc(Decimal(median(z.dividend_pct for z in zile_ex))).lstrip('+')} din preț (mediane); "
                 + ", ".join(f"{_zi(z.data_ex)} {_pc(z.pret_pct)} / {_pc(z.dividend_pct).lstrip('+')}" for z in zile_ex))
    for l in lasate:
        r.append(f"  lăsat deoparte: {l}")
    return r


# ---------------------------------------------------------------- rularea

def din_cont(cale: Path) -> dict[str, int]:
    """Simbolul → cantitatea, pentru titlurile din cont care nu sunt Fidelis (acțiuni, ETF-uri)."""
    d = portofoliu.incarca(cale)
    return {h["symbol"]: int(h["quantity"]) for h in d.get("holdings", [])
            if h.get("type") != "CASH" and not univers.FIDELIS.match(h["symbol"])}


def main(argv, deschide=dividende_bvb._descarca, azi: date | None = None, pauza: float = 0.5) -> int:
    ap = argparse.ArgumentParser(prog="mymoneylab.dividend_urmator")
    ap.add_argument("--portofoliu", type=Path, default=None)
    args = ap.parse_args(argv)
    azi = azi or date.today()
    cale = args.portofoliu or portofoliu.FISIER
    cont = din_cont(cale) if Path(cale).is_file() else {}
    _, ponderi = bet.incarca()
    simboluri = list(cont) + [s for s in ponderi if s not in cont]
    calendar = zile_bursa.incarca()
    try:                                     # ultimul curs publicat: comisionul e mărunt, ziua nu contează
        curs_eur = curs_bnr.incarca().curs("EUR", azi, curs_bnr.ZIUA_PRECEDENTA).valoare
    except ValueError as e:
        curs_eur = None
        print(f"fără cursul euro ({e}): banii în cont nu se socotesc")
    pagina = deschide(dividende_bvb.ADRESA)
    aprobate = citeste_aprobate(pagina, azi)
    istoric = dividende_bvb.incarca()
    completeaza(istoric, dividende_bvb.citeste_pagina(pagina)[0])
    print(f"Următorul dividend, {_zi(azi)}. Surse: {dividende_bvb.ADRESA} (citit acum), istoricul din "
          f"{dividende_bvb.FISIER.name}, paginile titlurilor ({ADRESA_TITLU.format(s='…')}).")
    if not cont:
        print(f"Portofoliul nu e în {cale}: numai cele 20 din BET.")
    for s in simboluri:
        time.sleep(pauza)
        ap_s = [a for a in aprobate if a.simbol == s]
        try:
            zile = istoric_actiuni.citeste(s)
        except (OSError, ValueError):
            zile = []
        plati = istoric.get(s, [])
        de_la = zile[0].data if zile else None
        zx, lasate = ziua_ex(zile, plati)
        ultimul = next(((z.data, z.inchidere) for z in reversed(zile) if z.inchidere), None)
        try:
            adunari = citeste_adunari(deschide(ADRESA_TITLU.format(s=s)), azi)
        except ValueError as e:
            adunari, lasate = [], lasate + [f"calendarul titlului: {e}"]
        eticheta = (f"în cont ({cont[s]} acțiuni)" if s in cont else "") + \
                   (" și " if s in cont and s in ponderi else "") + (f"din BET ({ponderi[s]}%)" if s in ponderi else "")
        print()
        print("\n".join(bloc(s, eticheta, ap_s, dupa_obicei(plati, azi, ap_s, de_la), adunari, zx, lasate,
                             ultimul, calendar, cont.get(s), curs_eur)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
