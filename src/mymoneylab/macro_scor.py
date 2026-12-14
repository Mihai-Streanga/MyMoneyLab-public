"""Scorul macro al capitolului „Analiza macroeconomică pentru România” (cererea autorului, 16.11.2026: „la început
ar trebui să aibă o sinteză și un scor pentru momentul ăsta, prognozat pentru fiecare din trimestrele următoare,
dacă există date de prognoză”; ponderea lui între scorurile forecastului se hotărăște la forecast, autorul).

Un rând pe factor (o secțiune poate avea mai mulți: ratingul și CDS-ul, petrolul și gazele); fiecare dă +1 (vântul
bate din spate pentru acțiunile de la BVB), 0 sau −1 (din față), după o regulă scrisă, cu pragul la vedere. Scorul
unei coloane e suma punctelor; fiecare rând are o pondere (1, 2 sau 3: punctul cel mai mare pe care îl poate da), iar
rândurile cu pondere 2 și 3 au trepte (autorul, 16.11.2026: „poate undeva se potrivește 1 din 3 sau minus 2 din 3”).
Fără procente: punctele se adună, cu maximul alături (`maxim`); echilibrul dintre macro, fundamental și tehnic se
face la forecast, prin ponderile rândurilor (autorul, aceeași zi). Coloanele: „acum” (ultima cifră citită, față de reperul ei, de
regulă sfârșitul trimestrului III 2026) și cele patru trimestre următoare, fiecare față de coloana dinainte, pe
prognozele Trading Economics (a doua părere, modelul lor, netestat); la inflație, pe prognoza BNR din Raportul asupra
inflației (decizia autorului, 19.11.2026; sursa fiecărui rând, în `Factor.prognoza`). Unde nu e prognoză: o **stare** (ratingul,
frica pieței, statutul) rămâne cum e azi („la fel”); o **mișcare** (cursul, bursa, petrolul, gazele, CDS-ul) dă 0,
fiindcă nu știm încotro merge („fără prognoză”). Prognozele de preț ale Trading Economics (indici, petrol, gaze) nu
se folosesc: arată toate în jos, la toți indicii deodată (un document de lucru privat).

Exercițiu, netestat: regulile, pragurile, treptele și ponderile sunt alese de agent, nu încercate pe trecut. Ediția: 19.11.2026 (cea dinainte, 16.11.2026); se reface odată cu „România acum”. Pe pagină, coloana „acum” a
rândurilor cu serie publică vine din seriile citite seara (`macro_la_zi`); ediția rămâne pentru M2 și M4."""
from __future__ import annotations

from dataclasses import dataclass, replace

COLOANE = ("acum", "T4 2026", "T1 2027", "T2 2027", "T3 2027")
EDITIA = "19.11.2026"
TE = "Trading Economics, prognoza (a doua părere, modelul lor, netestat), citit 16.11.2026"
BNR_RAI = ("BNR, Raportul asupra inflației, noiembrie 2026, prognoza IPC la sfârșitul trimestrului (seriile de date "
           "ale graficelor, graficul 4.2, citit pe bnr.ro 19.11.2026)")

SCHIMBARE, PROCENT, NIVEL, STARE = "schimbare", "procent", "nivel", "stare"
LA_FEL, FARA = "la fel", "fără prognoză"


@dataclass(frozen=True)
class Factor:
    sectiune: str           # titlul secțiunii din capitol (`manual.MACRO`)
    ce: str                 # cifra urmărită, în cuvinte
    fel: str                # SCHIMBARE (în puncte), PROCENT (în %), NIVEL (praguri), STARE (punct dat cu motiv)
    regula: str             # regula în cuvinte, cu pragul
    valori: tuple           # câte una pe coloană; None = fără prognoză
    zi: str                 # ziua sau perioada cifrei din coloana „acum”
    sursa: str
    reper: float | None = None  # SCHIMBARE, PROCENT: cifra cu care se compară „acum”
    reper_zi: str = ""      # ziua sau perioada reperului
    prag: float = 0.0       # SCHIMBARE, PROCENT: mișcarea minimă care contează
    sens: int = 1           # +1: creșterea ajută acțiunile; −1: le încurcă
    praguri: tuple = ()     # NIVEL: (jos, sus); fiecare, un prag sau trepte (un tuplu): un punct pe fiecare depășit
    pondere: int = 1        # punctul cel mai mare (1, 2 sau 3); la STARE, punctul dat se înmulțește cu ea
    trepte: tuple = ()      # SCHIMBARE, PROCENT: pragurile treptelor, crescător (un punct pe fiecare atins); gol: (prag,)
    minus: float = 0.0      # PROCENT: din mișcare se scade atât pe trimestru (inflația, ca mișcarea să fie reală)
    puncte: tuple = ()      # STARE: punctul pe fiecare coloană, None = rămâne cel de dinainte
    stari: tuple = ()       # STARE: starea pe scurt, pe coloanele cu punct dat
    motive: tuple = ()      # STARE: de ce, pe coloanele cu punct dat
    unitate: str = ""
    zecimale: int = 2
    din_leu: bool = False   # cursul: mișcarea se spune dinspre leu (cât a câștigat sau a pierdut leul)
    prognoza: str = TE      # de unde vin cifrele trimestrelor (inflația: BNR, decizia autorului, 19.11.2026)
    standard: str = ""      # numele standard în investiții, lângă descrierea în cuvinte (datoria 31, punctul 2)


def _semn(x: float) -> int:
    return (x > 0) - (x < 0)


def miscare(f: Factor, i: int) -> float | None:
    """Mișcarea de pe coloana i față de cea dinainte (la „acum”, față de reper): în puncte (SCHIMBARE) sau în %
    (PROCENT; dinspre leu la curs; minus inflația pe trimestru, unde e cazul). None când lipsește o cifră."""
    v, inainte = f.valori[i], (f.reper if i == 0 else f.valori[i - 1])
    if v is None or inainte is None:
        return None
    if f.fel == SCHIMBARE:
        return round(v - inainte, 9)    # 6,9 − 6,6 = 0,30000000000000071: pragul se judecă pe cifra rotunjită
    if f.din_leu:                       # lei pe euro: leul valorează 1/curs; mișcarea leului
        return round((inainte / v - 1) * 100, 9)
    return round((v / inainte - 1) * 100 - f.minus, 9)


def punct(f: Factor, i: int) -> tuple[int, str]:
    """(punctul, nota) pe coloana i. Nota: „” (calculat), LA_FEL (starea de dinainte, rămasă), FARA."""
    if f.fel == STARE:
        j = i
        while f.puncte[j] is None:
            j -= 1
        return f.puncte[j] * f.pondere, ("" if j == i else LA_FEL)
    if f.fel == NIVEL:
        j = i
        while f.valori[j] is None:
            j -= 1
        jos, sus = (_tuplu(x) for x in f.praguri)
        v = f.valori[j]
        return f.sens * (sum(v > s for s in sus) - sum(v < x for x in jos)), ("" if j == i else LA_FEL)
    d = miscare(f, i)
    if d is None:
        return 0, FARA
    return f.sens * _semn(d) * sum(abs(d) >= p for p in trepte(f)), ""


def _tuplu(x) -> tuple:
    return x if isinstance(x, tuple) else (x,)


def trepte(f: Factor) -> tuple:
    """Pragurile mișcării (SCHIMBARE, PROCENT), crescător: un punct pe fiecare atins."""
    return f.trepte or (f.prag,)


def maxim(factori=None) -> int:
    """Punctul cel mai mare pe care îl poate da scorul: suma ponderilor."""
    return sum(f.pondere for f in (FACTORI if factori is None else factori))


def prag(maxim_: int) -> int:
    """Pragul verdictului: o cincime din maxim, rotunjită (autorul, 16.11.2026, propunerea scorului fundamental)."""
    return round(maxim_ / 5)


def scor(factori=None) -> tuple[int, ...]:
    """Suma punctelor pe fiecare coloană."""
    factori = FACTORI if factori is None else factori
    return tuple(sum(punct(f, i)[0] for f in factori) for i in range(len(COLOANE)))


def semn(x: int) -> str:
    """+1, 0, −1 (cu minusul tipografic)."""
    return "0" if x == 0 else f"+{x}" if x > 0 else f"−{-x}"


def citire(s: int, maxim_: int | None = None) -> str:
    """Scorul în cuvinte: de la o cincime din maxim în sus, vânt din spate; de la minus o cincime în jos, vânt din
    față; între, echilibru."""
    p = prag(maxim() if maxim_ is None else maxim_)
    return "vânt din spate" if s >= p else "vânt din față" if s <= -p else "echilibru"


def numar(x: float, zecimale: int = 2) -> str:
    """Cifra în scrierea românească: 7.651,54; minusul tipografic."""
    s = f"{abs(x):,.{zecimale}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return ("−" if x < 0 else "") + s


def _cu_semn(x: float, zecimale: int) -> str:
    return ("+" if x > 0 else "") + numar(x, zecimale)


def cifra(f: Factor, i: int) -> str:
    """Ce se vede în coloana „cifra”: valoarea, starea pe scurt, „la fel” sau „fără prognoză”."""
    _, nota = punct(f, i)
    if f.fel == STARE:
        return LA_FEL if nota == LA_FEL else f.stari[i]
    v = f.valori[i]
    if v is None:
        return LA_FEL if nota == LA_FEL else FARA
    return numar(v, f.zecimale) + f.unitate


def de_ce(f: Factor) -> str:
    """De unde vine punctul de acum, în cuvinte, cu de când până când."""
    p, _ = punct(f, 0)
    if f.fel == STARE:
        return f"{f.motive[0]} → {semn(p)}"
    v = numar(f.valori[0], f.zecimale) + f.unitate
    if f.fel == NIVEL:
        pr = sorted(_tuplu(f.praguri[0]) + _tuplu(f.praguri[1]))
        return f"{v} ({f.zi}); pragurile: {', '.join(numar(x, 0) for x in pr)}{f.unitate} → {semn(p)}"
    d = miscare(f, 0)
    r = numar(f.reper, f.zecimale) + f.unitate
    if f.fel == SCHIMBARE:
        cum = "neschimbată" if abs(d) < 1e-9 else f"{_cu_semn(d, f.zecimale)} puncte"
        prag_ = ("orice schimbare" if f.prag < 0.1 and not f.trepte
                 else ", ".join(numar(x, 2 if x < 1 else 0) for x in trepte(f)) + " puncte")
    elif f.din_leu:
        cum = f"leul {'a câștigat' if d > 0 else 'a pierdut'} {numar(abs(d), 2)}% față de euro"
        prag_ = ", ".join(numar(x, 0) for x in trepte(f)) + "%"
    else:
        brut = (f.valori[0] / f.reper - 1) * 100
        cum = _cu_semn(brut, 2) + "%" + (f", adică {_cu_semn(d, 2)}% după inflație (minus {numar(f.minus, 1)}%)"
                                         if f.minus else "")
        prag_ = ", ".join(numar(x, 0) for x in trepte(f)) + "%"
    return (f"{r} ({f.reper_zi}) → {v} ({f.zi}): {cum}; {'treptele' if len(trepte(f)) > 1 else 'pragul'}: {prag_} → "
            f"{semn(p)}")


CUM_SE_CITESTE = (
    "Cum se citește tabelul: fiecare rând e o cifră urmărită într-o secțiune a capitolului. Pe fiecare perioadă, "
    "coloana „cifra” arată valoarea (sau starea), iar coloana „punct” ce înseamnă ea pentru acțiunile de la BVB: +1, "
    "ajută; minus, încurcă; 0, nu se mișcă destul ca să conteze. Punctul vine din regula rândului, comparând cifra cu "
    "cea din coloana dinainte (la „acum”, cu reperul scris sub tabel). Fiecare rând are o pondere (coloana „pond.”): "
    "punctul lui merge de la minus pondere la plus pondere. Dobânda BNR, de la −3 la +3, cu trepte (+1, +2, +3 după "
    "cât scade); inflația, politica, ratingul de țară, PIB-ul și bursa americană, de la −2 la +2, tot cu trepte unde "
    "cifra se măsoară; celelalte, de la −1 la +1. Sub fiecare rând, numele lui standard în investiții. Scorul e suma "
    "punctelor de pe coloană, din maximum ±22 (de la −22 la +22): de la +4 în sus (o cincime din maxim), vânt din "
    "spate; de la −4 în jos, vânt din față; între, echilibru.",
    "„Acum” e ultima cifră citită (ziua ei, sub tabel), comparată de regulă cu sfârșitul trimestrului III 2026 "
    "(30.09.2026). Trimestrele următoare folosesc, la inflație, prognoza BNR din Raportul asupra inflației, iar la "
    "celelalte rânduri, prognozele Trading Economics (a doua părere, modelul lor, netestat). "
    "Unde nu e prognoză: o stare (ratingul, frica pieței, statutul) rămâne cum e azi („la fel”); o mișcare (cursul, "
    "bursa americană, petrolul, gazele, CDS-ul) dă 0 („fără prognoză”), fiindcă nu știm încotro merge. Prognozele lor "
    "de preț (indici, petrol, gaze) nu se folosesc: arată toate în jos, la toți indicii deodată.",
    "Exercițiu, netestat: regulile, pragurile, treptele și ponderile sunt alese, nu încercate pe trecut. "
    "Cât cântărește scorul între scorurile forecastului se hotărăște la forecast. Se reface o dată pe trimestru, "
    "odată cu „România acum”; ediția de față: 19.11.2026.")


FACTORI = (
    Factor("Dobânzile din România", "dobânda BNR", SCHIMBARE,
           "scade cu cel puțin 0,75 puncte: +3; cu 0,50: +2; cu 0,25: +1; urcă la fel, cu minus; altfel 0",
           (6.50, 6.50, 6.50, 6.25, 5.75), "19.11.2026",
           "acum: BNR, comunicatul din 12.11.2026, citit pe bnr.ro 19.11.2026; trimestrele: " + TE, reper=6.50, reper_zi="30.09.2026", prag=0.01,
           sens=-1, unitate="%", pondere=3, trepte=(0.25, 0.50, 0.75)),
    Factor("Inflația", "inflația anuală", SCHIMBARE,
           "scade cu cel puțin 1 punct: +2; cu cel puțin 0,3: +1; urcă la fel, cu minus; altfel 0",
           (7.0, 7.4, 6.7, 6.1, 4.9),
           "octombrie 2026", "acum: Eurostat, HICP (prc_hicp_minr), citit 19.11.2026 (INS: 6,94%); trimestrele: "
           + BNR_RAI + ", pe indicele INS; Trading Economics, a doua părere: 6,4, 5,5, 5,0, 4,5 (citit 16.11.2026)",
           reper=6.5, reper_zi="septembrie 2026", prag=0.3, sens=-1, unitate="%", zecimale=1, pondere=2,
           trepte=(0.3, 1.0), prognoza=BNR_RAI),
    Factor("Dobânda și economia zonei euro (BCE)", "dobânda BCE (facilitatea de depozit)", SCHIMBARE,
           "scade: +1; urcă: −1; neschimbată: 0", (2.50, 2.75, 3.00, 3.00, 3.00), "19.11.2026",
           "acum: BCE, Data Portal, citit 19.11.2026; trimestrele: " + TE, reper=2.50, reper_zi="30.09.2026",
           prag=0.01, sens=-1, unitate="%"),
    Factor("Dobânda din SUA (Fed)", "dobânda Fed (limita de sus)", SCHIMBARE,
           "scade: +1; urcă: −1; neschimbată: 0", (4.00, 4.25, 4.25, 4.25, 4.25), "19.11.2026",
           "acum: federalreserve.gov, citit 16.11.2026; BIS, citit 19.11.2026; trimestrele: " + TE, reper=4.00, reper_zi="30.09.2026",
           prag=0.01, sens=-1, unitate="%"),
    Factor("Politica și finanțele statului", "deficitul bugetar și guvernul", STARE,
           "deficitul anului scade față de anul trecut și guvernul are majoritate: +2; deficitul crește sau "
           "guvernul a căzut ori nu se poate forma: −2; altfel 0", (None,) * 5, "19.11.2026",
           "Eurostat (deficitul pe 2025, 7,8% din PIB, notificarea din octombrie 2026, citit 16.11.2026); Ministerul "
           "Finanțelor, raportul pe trimestrul III 2026, prin presă (deficitul pe nouă luni și ținta), citit "
           "19.11.2026; guvernul, presa, citit 16.11.2026; T4 2026: " + TE,
           puncte=(1, 1, None, None, None),
           stari=("deficit în scădere, guvern confirmat", "deficit 6,2% din PIB (prognoză)"),
           motive=("deficitul pe nouă luni din 2026, 3,81% din PIB, față de 5,31% cu un an înainte; ținta pe 2026, "
                   "6,2%, sub 7,8% pe 2025; guvernul Niculescu, confirmat de Parlament pe 20.10.2026",
                   "prognoza deficitului pe 2026: 6,2% din PIB, față de 7,8% pe 2025"), pondere=2),
    Factor("Ratingul de țară și riscul văzut de piață", "ratingul și perspectiva", STARE,
           "perspectivă pozitivă la cel puțin două agenții: +2; negativă la cel puțin două: −2; altfel 0",
           (None,) * 5, "19.11.2026", "S&P (2.10.2026), Fitch (31.07.2026), Moody's (10.08.2026), citit 16.11.2026; "
           "nicio revizuire nouă până pe 19.11.2026; calendarele pe 2027, nepublicate (căutat 19.11.2026)",
           puncte=(-1, None, None, None, None), stari=("BBB-, negativă la 3 din 3",),
           motive=("perspectivă negativă la toate trei agențiile, la ultima treaptă „investment grade”",), pondere=2),
    Factor("Ratingul de țară și riscul văzut de piață", "CDS-ul pe 5 ani (prețul asigurării împotriva neplății)",
           SCHIMBARE, "scade cu cel puțin 20 de puncte de bază: +1; urcă cu cel puțin 20: −1; altfel 0",
           (144, None, None, None, None), "15.09.2026",
           "Bloomberg, prin cursdeguvernare.ro (16.09.2026): 167 la sfârșitul lui aprilie 2026, 144 pe 15.09.2026; "
           "fără prognoză", reper=167, reper_zi="sfârșitul lui aprilie 2026", prag=20, sens=-1, unitate=" pb",
           zecimale=0),
    Factor("Banii europeni", "PNRR și fondurile UE", STARE,
           "bani pierduți sau suspendați anunțați în trimestru, peste 5% din alocare: −1; plăți încasate peste 5% "
           "din alocare: +1; altfel 0", (None,) * 5, "19.11.2026",
           "tabloul Comisiei Europene și presa, citit 16.11.2026; cererea nr. 5, presa, citit 19.11.2026",
           puncte=(0, None, None, None, None), stari=("pierderi sub 4% din alocare",),
           motive=("pierderile anunțate, ~770 mil. euro din ~20 mld. (sub 4%); cererea nr. 5 (2,67 mld. euro), "
                   "aprobată parțial pe 16.11.2026, neîncasată încă: o plată peste 5% din alocare ar da +1; cifrele "
                   "finale, după 31.12.2026",)),
    Factor("Creșterea economică", "PIB-ul, creșterea față de același trimestru al anului trecut", NIVEL,
           "peste 4%: +2; peste 2%: +1; sub 0%: −1; sub −2%: −2; între 0% și 2%: 0", (0.3, 0.2, 2.1, 1.2, 2.5),
           "trimestrul III 2026",
           "acum: Eurostat, namq_10_gdp, ajustat sezonier, citit 19.11.2026 (INS, seria brută: +0,1%); trimestrele: "
           + TE, praguri=((0.0, -2.0), (2.0, 4.0)),
           unitate="%", zecimale=1, pondere=2),
    Factor("Cursul leului și cum se mișcă banii după el", "leul față de euro (cursul BNR)", PROCENT,
           "leul câștigă cel puțin 1% față de euro în trimestru: +1; pierde cel puțin 1%: −1; altfel 0",
           (5.3459, None, None, None, None), "18.11.2026",
           "BNR, nbrfxrates2026.xml, citit 19.11.2026; pentru euro nu e prognoză",
           reper=5.2785, reper_zi="30.09.2026", prag=1.0, unitate=" lei/euro", zecimale=4, din_leu=True),
    Factor("Piața americană: bursa și cât o urmează BVB", "S&P 500, câștigul peste inflația americană",
           PROCENT, "câștigă peste inflația americană a trimestrului cu cel puțin 8%: +2; cu cel puțin 3%: +1; "
           "pierde față de ea la fel, cu minus; altfel 0 (un câștig mic, sub inflație, e stagnare, nu veste bună)",
           (7323.63, None, None, None, None), "18.11.2026",
           "Yahoo Finance, ^GSPC (aceleași cifre ca FRED SP500), citit 19.11.2026; inflația americană 3,74% pe an "
           "(BLS, CPI-U, octombrie 2026), adică ~0,93% pe trimestru; prognoza de preț nu se folosește",
           reper=7651.54, reper_zi="30.09.2026", prag=3.0, minus=0.93, zecimale=2, pondere=2, trepte=(3.0, 8.0)),
    Factor("Energia, petrolul, gazele și războaiele", "petrolul Brent", PROCENT,
           "scade cu cel puțin 10% în trimestru: +1; urcă cu cel puțin 10%: −1; altfel 0",
           (92.94, None, None, None, None), "17.11.2026",
           "EIA, RBRTE (aceeași serie ca FRED DCOILBRENTEU), citit 19.11.2026; prognoza de preț nu se folosește",
           reper=115.91, reper_zi="30.09.2026", prag=10.0, sens=-1, unitate=" $"),
    Factor("Energia, petrolul, gazele și războaiele", "gazele în Europa (TTF)", PROCENT,
           "scad cu cel puțin 10% în trimestru: +1; urcă cu cel puțin 10%: −1; altfel 0",
           (83.20, None, None, None, None), "19.11.2026",
           "ICE Endex, contractul pe decembrie 2026, ultimul preț la 07:12 GMT, pagina bursei, citit 19.11.2026 "
           "(reperul de pe 29.09.2026, GMK Center, prin presă); prognoza de preț nu se folosește",
           reper=69.4, reper_zi="29.09.2026", prag=10.0, sens=-1, unitate=" €/MWh"),
    Factor("Refugiile și apetitul de risc", "indicele fricii (VIX)", NIVEL,
           "sub 15 (liniște): +1; peste 25 (frică): −1; între: 0", (24.56, None, None, None, None), "18.11.2026",
           "Cboe, VIX_History (aceeași serie ca FRED VIXCLS), citit 19.11.2026; fără prognoză", praguri=(15.0, 25.0), sens=-1),
    Factor("Statutul pieței și al țării", "FTSE, MSCI, OCDE", STARE,
           "un pas înainte în ultimele 6 luni (un aviz OCDE, lista de observație MSCI, o promovare FTSE): +1; un pas "
           "înapoi (o retrogradare, o firmă mare scoasă din indici): −1; altfel 0", (None,) * 5, "19.11.2026",
           "MAE și Guvernul, prin presă, citit 16.11.2026; nimic nou găsit până pe 19.11.2026",
           puncte=(1, None, None, None, None), stari=("OCDE: 24 din 25 de avize",),
           motive=("OCDE: 24 din 25 de avize ale comitetelor, procesul tehnic încheiat (Guvernul, 5.11.2026)",)),
)

# Numele standard (datoria 31, punctul 2: „indicatori clasici, cu un nume standardizat în investiții”), pus lângă
# descriere fără să schimbe `ce`, care e cheie în `scor_final.MACRO`, `macro_la_zi`, `macro_titlu` și în jurnale.
STANDARD = {
    "dobânda BNR": "policy rate, dobânda de politică monetară",
    "inflația anuală": "CPI / IPC, indicele prețurilor de consum (INS); în coloana „acum”, HICP / IAPC, indicele "
                       "armonizat al UE (Eurostat)",
    "dobânda BCE (facilitatea de depozit)": "ECB deposit facility rate (DFR)",
    "dobânda Fed (limita de sus)": "federal funds target range, upper bound",
    "deficitul bugetar și guvernul": "general government deficit, % din PIB (ESA 2010)",
    "ratingul și perspectiva": "sovereign credit rating și outlook (S&P, Moody's, Fitch)",
    "CDS-ul pe 5 ani (prețul asigurării împotriva neplății)": "5-year sovereign CDS (credit default swap), în puncte "
                                                              "de bază",
    "PNRR și fondurile UE": "RRF, Recovery and Resilience Facility (Mecanismul de redresare și reziliență)",
    "PIB-ul, creșterea față de același trimestru al anului trecut": "real GDP growth, YoY, ajustat sezonier",
    "leul față de euro (cursul BNR)": "EUR/RON, cursul de referință BNR",
    "S&P 500, câștigul peste inflația americană": "S&P 500, randamentul real (minus CPI-U al SUA)",
    "petrolul Brent": "Brent crude oil, $/baril",
    "gazele în Europa (TTF)": "Dutch TTF natural gas, front-month, €/MWh",
    "indicele fricii (VIX)": "Cboe Volatility Index (VIX)",
    "FTSE, MSCI, OCDE": "FTSE Russell și MSCI, clasificarea pieței; aderarea la OECD (OCDE)",
}
FACTORI = tuple(replace(f, standard=STANDARD[f.ce]) for f in FACTORI)

# Ediția trecută, ca s-o compare pagina „Analize” → Macro (planul macro, pasul 6: „ce s-a schimbat de la ediția
# trecută”): pe fiecare rând, punctele și cifra pe cele cinci coloane, cum le dădea ediția aceea. La fiecare ediție
# nouă, ediția de azi trece aici (cea din 16.11.2026, refăcută din git, commitul dinaintea lui 1cadf31).
EDITIA_TRECUTA = "16.11.2026"
TRECUTA = {
    'dobânda BNR': ((0, 0, 0, 1, 2), ('6,50%', '6,50%', '6,50%', '6,25%', '5,75%')),
    'inflația anuală': ((-1, 1, 1, 1, 1), ('6,9%', '6,4%', '5,5%', '5,0%', '4,5%')),
    'dobânda BCE (facilitatea de depozit)': ((0, -1, -1, 0, 0), ('2,50%', '2,75%', '3,00%', '3,00%', '3,00%')),
    'dobânda Fed (limita de sus)': ((0, -1, 0, 0, 0), ('4,00%', '4,25%', '4,25%', '4,25%', '4,25%')),
    'deficitul bugetar și guvernul': ((2, 2, 2, 2, 2), ('deficit în scădere, guvern confirmat',
                                                        'deficit 6,2% din PIB (prognoză)', 'la fel', 'la fel', 'la fel')),
    'ratingul și perspectiva': ((-2, -2, -2, -2, -2), ('BBB-, negativă la 3 din 3', 'la fel', 'la fel', 'la fel',
                                                       'la fel')),
    'CDS-ul pe 5 ani (prețul asigurării împotriva neplății)': ((1, 0, 0, 0, 0), ('144 pb', FARA, FARA, FARA, FARA)),
    'PNRR și fondurile UE': ((0, 0, 0, 0, 0), ('pierderi sub 4% din alocare', 'la fel', 'la fel', 'la fel', 'la fel')),
    'PIB-ul, creșterea față de același trimestru al anului trecut': ((0, 0, 1, 0, 1),
                                                                     ('0,1%', '0,2%', '2,1%', '1,2%', '2,5%')),
    'leul față de euro (cursul BNR)': ((-1, 0, 0, 0, 0), ('5,3494 lei/euro', FARA, FARA, FARA, FARA)),
    'S&P 500, câștigul peste inflația americană': ((0, 0, 0, 0, 0), ('7.561,67', FARA, FARA, FARA, FARA)),
    'petrolul Brent': ((1, 0, 0, 0, 0), ('92,14 $', FARA, FARA, FARA, FARA)),
    'gazele în Europa (TTF)': ((-1, 0, 0, 0, 0), ('90,95 €/MWh', FARA, FARA, FARA, FARA)),
    'indicele fricii (VIX)': ((0, 0, 0, 0, 0), ('19,30', 'la fel', 'la fel', 'la fel', 'la fel')),
    'FTSE, MSCI, OCDE': ((1, 1, 1, 1, 1), ('OCDE: 24 din 25 de avize', 'la fel', 'la fel', 'la fel', 'la fel')),
}
# De ce s-a mutat un rând, când motivul nu se vede din cifre (o sursă schimbată); altfel, motivul e cifra însăși.
DE_CE_TRECUTA = {
    "inflația anuală": "trimestrele vin acum din prognoza BNR (Raportul asupra inflației, noiembrie 2026), nu din "
                       "Trading Economics (decizia ta, 19.11.2026); „acum” vine din Eurostat (HICP)",
}


@dataclass(frozen=True)
class Schimbare:
    ce: str
    puncte_inainte: tuple
    puncte_acum: tuple
    cifre_inainte: tuple
    cifre_acum: tuple
    de_ce: str = ""

    @property
    def s_au_mutat_punctele(self) -> bool:
        return self.puncte_inainte != self.puncte_acum


def scor_trecut() -> tuple[int, ...]:
    """Scorul ediției trecute, pe coloane."""
    return tuple(sum(p[i] for p, _ in TRECUTA.values()) for i in range(len(COLOANE)))


def schimbari(factori=None) -> list[Schimbare]:
    """Rândurile ediției de azi care diferă de ediția trecută (punctele sau cifra), în ordinea scorului; un rând nou
    apare cu punctele de dinainte zero și cifrele „—”."""
    rez = []
    for f in FACTORI if factori is None else factori:
        acum = (tuple(punct(f, i)[0] for i in range(len(COLOANE))), tuple(cifra(f, i) for i in range(len(COLOANE))))
        inainte = TRECUTA.get(f.ce, ((0,) * len(COLOANE), ("—",) * len(COLOANE)))
        if acum != inainte:
            rez.append(Schimbare(f.ce, inainte[0], acum[0], inainte[1], acum[1], DE_CE_TRECUTA.get(f.ce, "")))
    return rez
