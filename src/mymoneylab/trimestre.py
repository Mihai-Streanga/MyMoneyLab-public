"""Rezultatele pe trimestre, la zi („cifrele firmei”, propunerea 1, validată de autor pe 22.11.2026;
un document de lucru privat).

**Sursa.** Cheia `pe_trimestre.cumulate` din fișierul firmei (`date/piata/fundamentale/«SIMBOL».json`): perioadele
cumulate de la începutul anului (3, 6, 9, 12 luni), în lei, pe aceeași bază ca P/E-ul (grupul, unde firma are grup),
fiecare cu documentul (`sursa`, cu pagina) și legătura (`pdf`): veniturile, rezultatul din exploatare, amortizarea,
profitul net. Nu stau în `perioade`: de acolo scorul fundamental ia ultima perioadă, iar o perioadă de 3 sau 6 luni i-ar
schimba baza fără hotărâre. (Cheia `trimestre` e alta: „numai compania”, la firmele care la trimestre nu publică
grupul, `rezultate_la_zi`.)

**Socoteala.** Trimestrul = perioada cumulată − perioada de dinainte din același an (T3 = 9 luni − 6 luni; T4 = anul −
9 luni; T1 = 3 luni, ca atare). EBITDA = rezultatul din exploatare + amortizarea. Un trimestru fără perioada de dinainte
nu se socotește.

**Față de anul trecut** (propunerea 2, `fata_de_anul_trecut`): perioada cumulată cea mai nouă (de ex. 6 luni 2026) și
aceeași perioadă de anul trecut (6 luni 2025), din aceleași cifre: veniturile, EBITDA, profitul; marja = cifra /
venituri; variația în procente numai când anul trecut a fost profit (de la o pierdere, procentul n-are sens).

**Gardianul** (`verifica`): pe perioadele de 9 și 12 luni care sunt și în `perioade`, veniturile, rezultatul din
exploatare și profitul trebuie să fie aceleași (aceeași cifră, transcrisă de două ori); altfel nimic nu se arată.
"""
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

FUNDAMENTALE = Path(__file__).resolve().parents[2] / "date" / "piata" / "fundamentale"
CE = ("venit", "exploatare", "amortizare", "profit")
LUNA = {3: "3 luni", 6: "6 luni", 9: "9 luni", 12: "anul"}


@dataclass(frozen=True)
class Trimestru:
    an: int
    t: int                          # 1–4
    venit: Decimal                  # lei
    ebitda: Decimal
    exploatare: Decimal
    profit: Decimal
    din: str                        # cum s-a socotit: „9 luni − 6 luni” sau „3 luni”
    surse: tuple                    # ((textul sursei, adresa), …): perioada și, unde e, perioada de dinainte

    @property
    def eticheta(self) -> str:
        return f"T{self.t} {self.an}"


def incarca(simbol: str, dosar: Path = FUNDAMENTALE) -> dict:
    """Fișierul firmei, sau {} fără el."""
    try:
        return json.loads((dosar / f"{simbol}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def verifica(firma: dict) -> list:
    """Diferențele dintre `pe_trimestre.cumulate` și `perioade` pe aceleași zile: [(zi, ce, în perioade, în cumulate)]."""
    per = firma.get("perioade", {})
    dif = []
    for zi, c in firma.get("pe_trimestre", {}).get("cumulate", {}).items():
        p = per.get(zi)
        if p is None:
            continue
        for ce in ("venit", "exploatare", "profit"):
            if ce in p and p[ce] != c[ce]:
                dif.append((zi, ce, p[ce], c[ce]))
    return dif


def socoteste(cumulate: dict, n: int = 8) -> tuple:
    """Ultimele `n` trimestre, de la cel mai vechi la cel mai nou, din perioadele cumulate."""
    rez = []
    pe_zi = {zi: c for zi, c in cumulate.items() if zi[:1].isdigit()}
    for zi in sorted(pe_zi):
        c = pe_zi[zi]
        an, luni = int(zi[:4]), c["luni"]
        if luni == 3:
            inainte = None
        else:
            inainte = next((x for z, x in pe_zi.items() if int(z[:4]) == an and x["luni"] == luni - 3), None)
            if inainte is None:
                continue
        v = {ce: Decimal(c[ce]) - (Decimal(inainte[ce]) if inainte else 0) for ce in CE}
        surse = ((f'{LUNA[luni]} {an}: {c["sursa"]}', c.get("pdf", "")),) + (
            ((f'{LUNA[luni - 3]} {an}: {inainte["sursa"]}', inainte.get("pdf", "")),) if inainte else ())
        rez.append(Trimestru(an, luni // 3, v["venit"], v["exploatare"] + v["amortizare"], v["exploatare"],
                             v["profit"], f"{LUNA[luni]} − {LUNA[luni - 3]}" if inainte else LUNA[luni], surse))
    return tuple(rez[-n:])


@dataclass(frozen=True)
class Fata:
    """Perioada cumulată cea mai nouă față de aceeași perioadă de anul trecut (propunerea 2)."""
    luni: int
    an: int                         # anul perioadei de acum; cea de comparație e an − 1
    acum: dict                      # {"venit", "ebitda", "profit"}: lei
    inainte: dict
    surse: tuple                    # ((textul sursei, adresa), …): perioada de acum, apoi cea de anul trecut

    @property
    def perioada(self) -> str:
        return LUNA[self.luni]


def marja(c: dict, ce: str):
    """`ce` / venituri, în procente; None fără venituri."""
    return Decimal(c[ce]) * 100 / Decimal(c["venit"]) if c["venit"] else None


def variatia(acum, inainte):
    """Cât a crescut, în procente, față de anul trecut; None când anul trecut e zero sau pierdere (procentul n-ar
    spune nimic: de la −254 la +168 nu e „−166%”)."""
    return (Decimal(acum) - Decimal(inainte)) * 100 / Decimal(inainte) if inainte and inainte > 0 else None


PRAG_PROFIT = 5          # rândul 1 al scorului: de la +5% creșterea profitului, bine; de la −5%, rău
PESTE_INFLATIE = 5       # rândul 2: veniturile peste inflație cu cel puțin 5 puncte, bine; sub inflație, rău


def culoarea_variatiei(ce: str, var, inflatia: float | None) -> tuple:
    """(sensul, regula) pentru variația din „perioada față de anul trecut” (autorul, 23.11.2026, pasul 0 al etapei F):
    pragurile rândurilor 1 (profitul) și 2 (veniturile) ale scorului, aplicate perioadei; celelalte cifre, fără culoare.
    Scorul e pe ultimele 12 luni, tabelul pe perioada de la începutul anului: culorile pot diferi de punctul din scor."""
    if var is None:
        return 0, ""
    v = float(var)
    nota = "; rândul din scor e pe ultimele 12 luni, deci poate ieși altfel. Exercițiu, netestat"
    if ce == "profit":
        return ((v >= PRAG_PROFIT) - (v <= -PRAG_PROFIT),
                f"pragul rândului 1 al scorului: de la +{PRAG_PROFIT}% bine, de la −{PRAG_PROFIT}% rău, între, fără "
                f"culoare{nota}")
    if ce == "venit" and inflatia is not None:
        return ((v - inflatia >= PESTE_INFLATIE) - (v < inflatia),
                f"pragul rândului 2 al scorului: peste inflație ({f'{inflatia:.1f}'.replace('.', ',')}%) cu cel puțin "
                f"{PESTE_INFLATIE} puncte bine, sub inflație rău, între, fără culoare{nota}")
    return 0, ""


def fata_de_anul_trecut(cumulate: dict) -> Fata | None:
    """Perioada cumulată cea mai nouă (3, 6, 9 luni sau anul) și aceeași perioadă de anul trecut; None fără ea."""
    pe_zi = {zi: c for zi, c in cumulate.items() if zi[:1].isdigit()}
    if not pe_zi:
        return None
    zi = max(pe_zi)
    c = pe_zi[zi]
    an = int(zi[:4])
    b = next((x for z, x in pe_zi.items() if int(z[:4]) == an - 1 and x["luni"] == c["luni"]), None)
    if b is None:
        return None
    val = lambda x: {"venit": Decimal(x["venit"]), "ebitda": Decimal(x["exploatare"]) + Decimal(x["amortizare"]),
                     "profit": Decimal(x["profit"])}
    surse = tuple((f'{LUNA[c["luni"]]} {a}: {x["sursa"]}', x.get("pdf", "")) for a, x in ((an, c), (an - 1, b)))
    return Fata(c["luni"], an, val(c), val(b), surse)


def pe_12_luni(cumulate: dict):
    """(cifrele pe ultimele 12 luni {venit, exploatare, amortizare, profit}, cum s-au socotit, sursele ((text, adresa),
    …)), din perioada cumulată cea mai nouă: anul întreg, sau anul trecut + perioada de anul acesta − aceeași perioadă de
    anul trecut (propunerile 5 și 6). None când lipsește anul trecut întreg sau aceeași perioadă de anul trecut."""
    per = {zi: c for zi, c in cumulate.items() if zi[:1].isdigit()}
    if not per:
        return None
    zi = max(per)
    c, an = per[zi], int(zi[:4])
    sursa = lambda luni, a, x: (f"{LUNA[luni]} {a}: {x['sursa']}", x.get("pdf", ""))
    if c["luni"] == 12:
        return {ce: Decimal(c[ce]) for ce in CE}, f"anul {an}", (sursa(12, an, c),)
    an_t = next((x for z, x in per.items() if int(z[:4]) == an - 1 and x["luni"] == 12), None)
    acel = next((x for z, x in per.items() if int(z[:4]) == an - 1 and x["luni"] == c["luni"]), None)
    if an_t is None or acel is None:
        return None
    p = LUNA[c["luni"]]
    return ({ce: Decimal(an_t[ce]) + Decimal(c[ce]) - Decimal(acel[ce]) for ce in CE},
            f"anul {an - 1} + {p} {an} − {p} {an - 1}",
            (sursa(12, an - 1, an_t), sursa(c["luni"], an, c), sursa(c["luni"], an - 1, acel)))


def pe_fisa(simbol: str, dosar: Path = FUNDAMENTALE) -> tuple:
    """(trimestrele, baza, `pe_pagina`, perioada față de anul trecut sau None) pentru fișă; () fără perioadele
    cumulate. Cu o diferență față de `perioade`, ValueError: cifra transcrisă de două ori nu e aceeași."""
    firma = incarca(simbol, dosar)
    t = firma.get("pe_trimestre")
    if not t or not t.get("cumulate"):
        return ()
    dif = verifica(firma)
    if dif:
        raise ValueError(f"{simbol}: perioadele trimestrelor diferă de `perioade`: {dif}")
    return (socoteste(t["cumulate"]), t.get("baza", "grupul"), t.get("pe_pagina", ""),
            fata_de_anul_trecut(t["cumulate"]))
