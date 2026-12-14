"""Rentabilitatea și îndatorarea, într-un chenar („cifrele firmei”, propunerea 6, validată de autor pe 22.11.2026;
un document de lucru privat): ROE, ROA, marjele, datoriile față de averea netă, datoria netă
față de EBITDA, lichiditatea curentă.

**Ce înseamnă**, în cuvinte obișnuite:
  - ROE: cât profit face firma, pe un an, la fiecare 100 de lei ai acționarilor;
  - ROA: același profit, la 100 de lei din tot ce are firma (activele);
  - marjele: cât rămâne din 100 de lei vânduți, după cheltuielile de funcționare (EBITDA, fără amortizare; rezultatul
    din exploatare, cu ea) și după toate, cu dobânzile și impozitul (marja netă);
  - datoriile / averea netă: câți lei datorează firma la un leu al acționarilor;
  - datoria netă / EBITDA: în câți ani de profit operațional s-ar plăti datoria (minus numerarul);
  - lichiditatea curentă: ce se încasează într-un an față de ce se plătește într-un an.

**De unde vin.** ROE și datoria netă / EBITDA sunt cifrele din linia de sus (scorul fundamental, rândurile 28 și 18);
datoriile / averea netă și lichiditatea curentă, rândurile 20 și 21 ale scorului, cu data și baza lor; marjele, pe
ultimele 12 luni, din perioadele cumulate ale fișei (`pe_trimestre`, ca propunerile 1, 2, 4 și 5; aceeași bază ca
P/E-ul). Marja din exploatare e aceeași cu cea din rândul 29 (proba, în teste).

**Culoarea** (verde sau roșu) numai unde scorul fundamental are deja regula și pragul, și e semnul punctului din rândul
acela: marja din exploatare (29, față de acum un an), datoriile / averea netă (20),
datoria netă / EBITDA (18), lichiditatea curentă (21). Marja EBITDA, marja netă și ROA n-au regulă: fără culoare
(pragurile nu se schimbă fără autor). ROE are regula (rândul 28), dar rămâne fără culoare, ca în linie: grupa C,
decizia autorului din 20.11.2026, păstrată la pasul 0 al etapei F (23.11.2026); punctul rândului se scrie alături.
Scorul e exercițiu, netestat; la fel culoarea.

**ROA** (autorul, 23.11.2026: activele totale se transcriu): profitul pe 12 luni, același ca la ROE / activele totale
din bilanțul din care vine averea netă (aceeași zi, aceeași bază), cu pagina, în `capitaluri.active` din fișierul
firmei; fără ele, „—”.

**Ce nu acoperă:** activele totale se reiau de mână la fiecare raport nou, odată cu averea netă. Datoriile / averea
netă din rândul 20 e pe baza scorului (grupul, unde firma are grup); gradul din tabelul „Pe ani” e al companiei
singure, din formularele MF, deci cele două pot diferi.
"""
from dataclasses import dataclass

from mymoneylab import trimestre as tr


@dataclass(frozen=True)
class Indicator:
    nume: str
    ce: str                     # în cuvinte obișnuite
    valoare: float | None
    unitate: str                # „%” sau „” (de câte ori)
    sens: int                   # 1 verde, −1 roșu, 0 fără culoare
    regula: str                 # de ce culoarea (regula scorului) sau de ce nu are
    cum: str                    # formula și sursa, sau de ce lipsește
    scurt: str = ""             # pentru coloana „culoarea”: „rândul 28 al scorului, +2”


FARA_REGULA = "fără regulă în scorul fundamental: fără culoare"
FARA_REGULA_SCURT = "fără regulă: fără culoare"


def _semn(p) -> int:
    return (p > 0) - (p < 0)


def calculeaza(c: dict, cumulate: dict, baza_fisei: str, randuri_json: dict) -> tuple:
    """Rândurile chenarului, din cifrele fișei (`c`, `pagina.cifre_firmei`: `fund`, `randuri_f`), perioadele cumulate
    și rândurile scorului din fișierul firmei (`randuri_json`, pentru valorile rândurilor 20 și 21)."""
    rf = c.get("randuri_f", {})
    fund = c.get("fund", {})

    def din_rand(nr, valoare, nume, ce, unitate="", formula=""):
        r = rf.get(nr)
        if r is None or valoare is None:
            return Indicator(nume, ce, None, unitate, 0, "", f"rândul {nr} al scorului fundamental lipsește pe firmă"
                             if "fund" in c else "la fișa firmei (scorul fundamental)")
        z = f", {r.zi}" if r.zi else ""
        return Indicator(nume, ce, float(valoare), unitate, _semn(r.punct),
                         f"rândul {nr} al scorului: {r.regula} (aici {r.punct:+d})",
                         f"{formula}{r.cifra}; rândul {nr} al scorului fundamental ({r.baza or baza_fisei}{z}), "
                         f"sursa: {r.sursa}", f"rândul {nr} al scorului, {r.punct:+d}")

    v = lambda nr: (randuri_json.get(str(nr)) or {}).get("valoare")
    # chenarul stă pe ziua scorului (`fund["zi"]`, ultima perioadă din `perioade`), ca marja să fie a rândului 29 și
    # culoarea lui; la GREEN, trimestrul III 2026 e în tabelul pe trimestre, dar nu și în scor (fără 9 luni 2024)
    zi = fund.get("zi")
    if zi:
        cumulate = {k: x for k, x in cumulate.items() if not k[:1].isdigit() or k <= zi}
    x12 = tr.pe_12_luni(cumulate)
    marja = []
    for nume, ce, cheie, nr in (("marja EBITDA", "cât rămâne din 100 de lei vânduți, înainte de amortizare, dobânzi "
                                 "și impozit", "ebitda", None),
                                ("marja din exploatare", "cât rămâne din 100 de lei vânduți, după toate cheltuielile "
                                 "de funcționare", "exploatare", 29),
                                ("marja netă", "cât rămâne din 100 de lei vânduți, după toate cheltuielile, cu "
                                 "dobânzile și impozitul", "profit", None)):
        if x12 is None or not x12[0]["venit"]:
            marja.append(Indicator(nume, ce, None, "%", 0, "", "veniturile pe 12 luni nu se pot socoti din perioadele "
                                                                "fișei"))
            continue
        x, cum, surse = x12
        num = x["exploatare"] + x["amortizare"] if cheie == "ebitda" else x[cheie]
        m = float(num * 100 / x["venit"])
        f = (f"{_mil(num)} / {_mil(x['venit'])} lei veniturile, pe 12 luni ({baza_fisei}; {cum}"
             + (", EBITDA = rezultatul din exploatare + amortizarea" if cheie == "ebitda" else "") + ")")
        r = rf.get(nr) if nr else None
        if r is not None:
            marja.append(Indicator(nume, ce, m, "%", _semn(r.punct),
                                   f"rândul {nr} al scorului: {r.regula} (aici {r.punct:+d})",
                                   f"{f}; față de acum un an, rândul {nr} al scorului fundamental: {r.cifra}",
                                   f"rândul {nr} al scorului, {r.punct:+d}"))
        else:
            marja.append(Indicator(nume, ce, m, "%", 0, FARA_REGULA if nr is None else "", f + "; "
                                   + "; ".join(s for s, _ in surse), FARA_REGULA_SCURT if nr is None else ""))
    return (
        _fara_culoare(din_rand(28, fund.get("roe"), "ROE", "profitul pe un an la 100 de lei ai acționarilor", "%")),
        _roa(fund, baza_fisei),
        *marja,
        din_rand(20, v(20), "datoriile / averea netă", "câți lei datorează firma la un leu al acționarilor"),
        din_rand(18, fund.get("datorii_ebitda"), "datoria netă / EBITDA",
                 "în câți ani de profit operațional s-ar plăti datoria, minus numerarul"),
        din_rand(21, v(21), "lichiditatea curentă", "ce se încasează într-un an / ce se plătește într-un an"),
    )


ROE_INVERS = ("fără culoare, ca în linie (grupa C, decizia autorului din 20.11.2026, păstrată la pasul 0 al etapei F, "
              "23.11.2026): pe bursa noastră, firmele cu ROE mare au câștigat cel mai puțin")


def _fara_culoare(i: Indicator) -> Indicator:
    """ROE: punctul rândului 28 rămâne scris, ca informație; culoarea, nu (aceeași cifră ca în linie, unde e albă)."""
    if i.valoare is None:
        return i
    return Indicator(i.nume, i.ce, i.valoare, i.unitate, 0, f"{i.regula}; {ROE_INVERS}", i.cum,
                     f"{i.scurt}; fără culoare, ca în linie")


def _roa(fund: dict, baza_fisei: str) -> Indicator:
    """ROA = profitul pe 12 luni (același ca la ROE, rândul 28) / activele totale, din bilanțul averii nete."""
    nume, ce = "ROA", "profitul pe un an la 100 de lei din tot ce are firma (activele)"
    if fund.get("roa") is None:
        return Indicator(nume, ce, None, "%", 0, FARA_REGULA, "activele totale lipsesc din fișierul firmei: „—”"
                         if fund else "la fișa firmei (scorul fundamental)", FARA_REGULA_SCURT)
    z = fund.get("zi_capitaluri", "")
    la = f" la {z[8:10]}.{z[5:7]}.{z[:4]}" if len(z) == 10 else ""
    return Indicator(nume, ce, float(fund["roa"]), "%", 0, FARA_REGULA,
                     f"{_mil(fund['profit_12'])} lei profitul pe 12 luni (ca la ROE) / {_mil(fund['active'])} lei "
                     f"activele totale{la} ({baza_fisei}), {fund['active_sursa']}", FARA_REGULA_SCURT)


def _mil(lei) -> str:
    s = f"{float(lei) / 10**6:,.1f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".") + " mil."
