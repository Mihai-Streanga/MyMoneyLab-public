"""Analiza tehnică a unui titlu, scrisă de program din cifre, la fiecare deschidere a paginii (planul tehnic, pasul 2,
propunerea 1, aprobată de autor pe 19.11.2026: un document de lucru privat).

**Ce înseamnă.** Până acum, analiza tehnică a unei firme era un document scris de mână (`docs/TGN-analiza-tehnica-editia-16.11.2026.md`,
ediția din 16.11.2026, rămasă în git): cifrele îmbătrâneau din a doua zi. Acum textul se face din aceleași cifre ca
tabelul de azi (`tehnic.py`), după reguli scrise aici, pe orice simbol cu istoric; documentul de mână nu se mai
citește. Forma e aceeași (titlul, „Cum se citește”, „Pe scurt, pentru decizie”, secțiunile 1–11, sursele), ca
pagina companiei (`pagina.html_tehnica`) să-l arate la fel, prin `analize.parti`.

**Regulile „Pe scurt”**, câte o propoziție, în ordinea capitolului: direcția (familia 1), impulsul (2), riscul (3),
nivelurile și prețul tău de vânzare (6), ce a urmat după semnele de azi, față de o zi oarecare, evenimentele (5),
intrarea și ieșirea, cu verdictul probei. **Fără sumă de semne** și fără „familiile împreună” ca verdict: ponderile
egale și scorul tehnic n-au trecut proba (un document de lucru privat).

**„De reactualizat”** (propunerea 4), lângă cifra atinsă: prețurile titlului mai vechi decât ziua de bursă de dinainte
de azi; BET mai vechi de o lună față de ultima ședință; un raport anunțat în calendarul bvb.ro, publicat după ultima zi
din lista rapoartelor. **BET între buletine** (propunerea 2): când BET e mai vechi de 5 ședințe ale titlului, trendul
pieței se citește și pe ETF-ul pe BET (`ETF_BET`), zilnic, cu numele lui la vedere, ca la M1. **Sectorul** (propunerea
3): lista `vecini` din fișierul firmei (`date/piata/fundamentale/«SIMBOL».json`), aceeași ca la analiza fundamentală.

Exercițiu, netestat: totul descrie trecutul titlului; nu promite nimic.
"""
from __future__ import annotations

import json
import statistics
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from mymoneylab import istoric_actiuni, tehnic
from mymoneylab.tehnic import _d, _n, _p

RADACINA = Path(__file__).resolve().parents[2]
FUNDAMENTALE = RADACINA / "date" / "piata" / "fundamentale"
ETF_BET = "TVBETETF"
PLAN = "un document de lucru privat"
BET_INTARZIAT = 5           # ședințe ale titlului după ultima zi cu BET, de la care piața se citește și pe ETF
BET_VECHI = 31              # zile după care BET e „de reactualizat”

# --- Șablonul general, pe „Analize” → Tehnică (planul tehnic, pasul 6) ---

_ZILNIC = "ședința zilnică (descărcarea de seară, 19:15, reluări la 20:00 și 22:15)"
_VECHI_PRET = "ultima ședință din fișierul titlului e mai veche decât ziua de bursă de dinainte de azi"


@dataclass(frozen=True)
class RandGrila:
    familia: int                # secțiunea capitolului; regula („ce e bine, ce e semnal”) vine de acolo, un singur text
    indicatori: str             # cu numele standard (pasul 1 al planului)
    de_unde: str                # de unde vine cifra (pasul 1)
    se_schimba: str             # evenimentul care o schimbă (pasul 2, partea întâi)
    vechi: str                  # când e „de reactualizat” (pasul 2)


GRILA = (
    RandGrila(1, "MA50, MA200 (SMA), EMA, crucea de aur / a morții (golden / death cross), trendul pe săptămâni "
                 "(weekly trend, informație), vârfurile și fundurile (Dow theory), liniile de trend (trendlines), MACD "
                 "(Appel), DMI și ADX (Wilder), Parabolic SAR (Wilder), Ichimoku",
              "din date: istoricul ședințelor BVB al titlului, cu dividendele adunate (date/piata/bvb/actiuni/; "
              "dividende.json)", f"{_ZILNIC}; ex-dividendul", f"{_VECHI_PRET}; un ex-dividend trecut, lipsă din "
              "dividende.json (de mână: `py -m mymoneylab.dividende_bvb`)"),
    RandGrila(2, "impulsul 12−1 (momentum; Jegadeesh și Titman), ROC (rate of change), puterea relativă față de BET și "
                 "de sector (relative strength, nu RSI)",
              "din date: istoricul titlului; BET, din buletinul lunar bvb.ro (bet-indici.json); sectorul, lista "
              "`vecini` din fișierul firmei, aceeași ca la fundamentală",
              f"{_ZILNIC}; ex-dividendul; BET, la buletinul lunar (a doua jumătate a lunii următoare, de mână)",
              f"ca la 1; BET mai vechi de {BET_VECHI} de zile"),
    RandGrila(3, "volatilitatea istorică (historical volatility), ATR (Wilder), benzile Bollinger, canalele Keltner, "
                 "căderea maximă (maximum drawdown), beta, pragul de ieșire (ATR stop)",
              "din date: istoricul titlului; beta, cu BET", f"{_ZILNIC}; BET, pentru beta",
              f"ca la 1; beta, cu BET mai vechi de {BET_VECHI} de zile"),
    RandGrila(4, "trendul BET și al ETF-ului pe BET (TVBETETF), lățimea pieței (market breadth, % above 200-day MA), "
                 "câte urcă / câte coboară (advance–decline)",
              "din date: BET, din buletinul lunar; TVBETETF și toate titlurile descărcate, zilnic",
              f"{_ZILNIC}, pe toate titlurile; BET, la buletinul lunar",
              f"BET mai vechi de {BET_INTARZIAT} ședințe: piața se citește și pe TVBETETF; mai vechi de {BET_VECHI} "
              "de zile, de reactualizat; ETF-ul și lățimea, ca la 1"),
    RandGrila(5, "data ex-dividend (ex-dividend date), reacția la rezultate (post-earnings-announcement drift, PEAD; "
                 "Bernard și Thomas), golul de deschidere (opening gap), sezonul (seasonality, descris, nu se "
                 "calculează)",
              "din date: dividendele (bvb.ro, de mână); zilele rapoartelor (`rezultate_la_zi`, calendarul financiar "
              "bvb.ro, lista „Documente”); istoricul titlului",
              "raportul publicat; ex-dividendul; ședința zilnică",
              "calendarul bvb.ro arată un raport publicat după ultima zi din lista rapoartelor"),
    RandGrila(6, "suportul și rezistența (support and resistance), maximul și minimul pe 52 de săptămâni (52-week "
                 "high; George și Hwang), retragerile Fibonacci (Fibonacci retracement), punctul pivot (floor pivot), "
                 "profilul volumului (volume profile), numerele rotunde (round numbers, descrise, nu se calculează)",
              "din date: istoricul titlului, prețul de pe ecran (fără dividende adunate)", _ZILNIC, "ca la 1"),
    RandGrila(7, "volumul față de obicei (relative volume, RVOL), OBV (Granville), acumularea / distribuirea (A/D, "
                 "Chaikin), MFI (Money Flow Index), capitularea (selling climax, regula noastră)",
              "din date: istoricul titlului, valoarea tranzacțiilor în lei", _ZILNIC, "ca la 1"),
    RandGrila(8, "cap-umeri, dublu vârf / fund, triunghiuri, dreptunghiuri (chart patterns; Lo, Mamaysky și Wang), "
                 "lumânările cu nume (candlestick patterns); steagurile și penele, descrise, necăutate de program",
              "din date: istoricul titlului, prețul de pe ecran", _ZILNIC, "ca la 1"),
    RandGrila(9, "RSI (Relative Strength Index; Wilder), stocasticul (Stochastic Oscillator; Lane), Williams %R, CCI "
                 "(Commodity Channel Index; Lambert), divergența RSI",
              "din date: istoricul titlului", _ZILNIC, "ca la 1"),
    RandGrila(10, "valurile Elliott (Elliott Wave Theory), ciclurile (time cycles), unghiurile Gann (Gann angles)",
              "nicio cifră: n-au o regulă care să dea același rezultat la oricine", "—", "—"),
)

# Cât contează fiecare semn: ieșirea **singurei rulări** a probei scorului tehnic, 17.11.2026 (`scor_tehnic`, codul
# `515e5c2`), citită din conversația de atunci (planul tehnic, pasul 4, ideea 2); nicio rulare nouă, nimic schimbat.
# (codul, semnul cu plus, D pe 2017–2021, D pe 2022–2026, avantajul cu plus și zilele, cu minus și zilele, 2022–2026),
# în puncte procentuale; V3 n-are minus.
PROBA = (
    ("T1", "trendul titlului: în urcare", -1.6, -1.6, -0.5, 11003, 1.2, 2802),
    ("T2", "MA50 peste MA200", -0.2, 0.0, 0.0, 16375, 0.0, 5333),
    ("T3", "MACD peste linia de semnal", 0.3, 0.1, 0.0, 10983, 0.0, 10725),
    ("T4", "Parabolic SAR sub preț", 0.1, 0.5, 0.2, 12359, -0.3, 9349),
    ("I1", "impulsul 12−1 peste zero", -1.1, -3.1, -0.7, 16685, 2.4, 5008),
    ("I2", "12 luni peste BET-TR", 1.7, -1.5, -1.0, 9204, 0.5, 11796),
    ("I3", "3 luni peste zero", -0.9, 0.3, 0.1, 14741, -0.2, 6865),
    ("R1", "volatilitatea în treimea cea mai mică", -0.2, 1.6, 0.4, 6948, -1.2, 6948),
    ("P1", "trendul BET: în urcare", -6.6, -4.1, -0.2, 14367, 3.9, 2609),
    ("P2", "lățimea: cel puțin 60 din 100", -1.3, 0.2, 1.0, 11475, 0.9, 4391),
    ("E1", "gol de deschidere în sus (≥ 3%, ultimele 20 de ședințe)", 0.8, 5.5, 2.5, 2493, -3.0, 1276),
    ("E2", "reacția la rezultate: creștere de cel puțin 3%", 2.3, -5.6, -1.7, 990, 3.9, 1984),
    ("N1", "cel mult 5% sub maximul pe 52 de săptămâni", -10.3, -4.9, -0.2, 9953, 4.7, 1342),
    ("N2", "la cel mult 1% deasupra unui suport", 0.1, 0.6, 0.6, 3997, 0.0, 4037),
    ("N3", "lângă un nivel Fibonacci, după o urcare", 0.5, 1.2, 1.0, 3094, -0.2, 9196),
    ("V1", "OBV în urcare pe 50 de ședințe", -1.5, 0.0, 0.0, 13463, 0.0, 8245),
    ("V2", "MFI sub 20", 1.6, 1.3, 1.1, 1439, -0.2, 2737),
    ("V3", "capitulare în ultimele 20 de ședințe", 5.1, 1.0, 1.0, 1162, None, None),
    ("O1", "RSI sub 30", 4.4, 3.6, 2.7, 796, -0.9, 2858),
    ("O2", "stocasticul %K sub 20", 0.4, 1.0, 0.8, 3629, -0.2, 6461),
)
ZGOMOT = 1.5                # puncte: sub atât, D nu se deosebește de întâmplare (socoteala grosieră din ideea 2)

# Intrarea și ieșirea: regula și verdictul probei, un singur text pe fișa firmei (secțiunea 11) și pe „Analize”.
REGULA_II = ("**Regula** (validată de autor pe 17.11.2026; `intrare_iesire.py`): cumperi la prețul la care titlul "
             "s-a oprit din cădere înainte (suportul de sub prețul de azi). Ieși cu pierdere dacă prețul coboară sub un "
             "prag: cel mai jos preț recent, minus de două ori cât se mișcă titlul de obicei într-o zi (2 × ATR); "
             "pragul numai urcă, niciodată nu coboară. Ieși cu câștig la primul preț la care titlul s-a oprit din "
             "urcare înainte (rezistența), dacă acolo câștigul, după comisioane și impozit, e de cel puțin două ori "
             "pierderea până la prag. Nu cumperi când titlul e în coborâre sau cu mai puțin de 5 zile de bursă înaintea "
             "rezultatelor; cumperi atât cât pierderea până la prag să nu treacă de 1% din valoarea contului.")
VERDICT_II = ("**Proba pe trecut: n-a trecut.** Pe 22 de acțiuni lichide, din 2017, regula ar fi cumpărat de 296 de "
              "ori și ar fi câștigat în medie 0,0% pe cumpărare, după costuri; o cumpărare într-o zi oarecare, ținută "
              "la fel de mult, a adus 0,7%. Pricina: prețul care ajunge la suport îl străpunge des și atinge și pragul. "
              "**Nici cele 7 variante încercate după** n-au câștigat mai mult (`docs/Intrare-iesire-proba.md`, "
              "`docs/Intrare-iesire-revizuita.md`).")

# Semnele probei, pe înțeles (pagina „Analize” → Tehnică; autorul, 20.11.2026: „nu înțeleg nimic”), și grupurile
# după ce au arătat, din „Pe înțeles” al ideii 2 (pasul 4 al planului tehnic), nu dintr-o regulă nouă.
SEMNE_PE_INTELES = {
    "T1": "titlul e în urcare: prețul peste media lui pe 200 de zile, iar media crește",
    "T2": "media pe 50 de zile e peste cea pe 200",
    "T3": "MACD peste linia lui de semnal: urcarea prinde viteză",
    "T4": "Parabolic SAR sub preț: pragul care urmărește prețul e dedesubt",
    "I1": "a urcat în ultimul an, fără ultima lună (impulsul 12−1 pe plus)",
    "I2": "a urcat în 12 luni mai mult decât BET cu dividende",
    "I3": "a urcat în ultimele 3 luni",
    "R1": "e printre cele mai liniștite titluri (volatilitatea, în treimea de jos)",
    "P1": "toată bursa e în urcare (BET peste media lui pe 200 de zile)",
    "P2": "cel puțin 60 din 100 de titluri stau peste media lor pe 200 de zile",
    "E1": "o zi a început cu un salt în sus de cel puțin 3%, în ultimele 20 de zile",
    "E2": "prețul a urcat cu cel puțin 3% după ultimele rezultate",
    "N1": "prețul e cel mult 5% sub maximul anului",
    "N2": "prețul e chiar deasupra unui suport (cel mult 1%)",
    "N3": "prețul e lângă un nivel Fibonacci, după o urcare",
    "V1": "banii pe direcție (OBV) au crescut în ultimele 50 de zile",
    "V2": "presiunea banilor (MFI) e sub 20: s-a vândut mult",
    "V3": "a avut o capitulare (o zi de vânzare în panică) în ultimele 20 de zile",
    "O1": "RSI sub 30: a coborât prea repede",
    "O2": "stocasticul sub 20: prețul stă lângă minimul ultimelor 14 zile",
}
GRUPURI_PROBA = (
    ("Au ajutat pe ambele perioade", "după zilele cu semnul, s-a câștigat mai mult în următoarele trei luni: toate "
     "spun „a coborât prea repede”, iar de acolo prețul a revenit mai des", ("O1", "V2", "V3", "O2")),
    ("Au încurcat pe ambele perioade", "după zilele cu semnul, s-a câștigat mai puțin: toate spun „urcă, ține-te de "
     "el”, iar pe bursa noastră, după urcări, a urmat mai des o urcare mai mică decât de obicei",
     ("P1", "N1", "I1", "T1")),
    ("Nesigure: s-au schimbat de la o perioadă la alta", "într-o perioadă au ajutat, în cealaltă nu (la saltul de "
     "deschidere, pe 2017–2021 și zilele cu salt în jos au mers bine), deci nu se poate spune nimic",
     ("E2", "I2", "R1", "E1")),
    ("Prea mici ca să conteze", "diferența, de cel mult 1,5 puncte pe ambele perioade, nu se deosebește de întâmplare",
     ("T2", "T3", "T4", "I3", "P2", "N2", "N3", "V1")),
)


# Tabelul de azi pe fișa firmei (pasul 7 al planului tehnic): semnul spus în cuvinte, și, lângă el, ce a arătat proba
# pe BVB la semnul pe care îl citește rândul, din Manual (`Sectiune.pe_bvb`, același text ca pe „Analize”, citit de
# `pagina.proba_pe_rand`), nu scris din nou. Rândul → al câtelea text din `pe_bvb`: 1 trendul (T1), 2 impulsul 12−1
# (I1), 4 BET (P1), 7 OBV (V1), 9 RSI (O1).
SEMN_IN_CUVINTE = {"+": "bine", "−": "rău", "0": "nici bine, nici rău", "—": "descrie, fără semn"}
PROBA_PE_RAND = {1: 0, 2: 0, 4: 0, 7: 2, 9: 0}


def sectorul(simbol: str, dosar: Path = FUNDAMENTALE) -> tuple:
    """Firmele din același sector, din fișierul firmei (`vecini`); gol fără fișier sau fără listă."""
    try:
        d = json.loads((dosar / f"{simbol.upper()}.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return ()
    return tuple(d.get("vecini", ()))


def de(n: int) -> str:
    """„de ” după numerele care îl cer în română (20, 21…, 100, 120…), nimic după 1–19, 101–119."""
    return "de " if n and (n % 100 >= 20 or n % 100 == 0) else ""


def sedinte(n: int) -> str:
    """„o ședință”, „3 ședințe”, „20 de ședințe”: a doua zi după un raport, numărul e 1 (24.11.2026, TGN: „1 ședințe”)."""
    return "o ședință" if n == 1 else f"{n} {de(n)}ședințe"


def cazuri(w: tehnic.Urmare) -> str:
    """Frecvența spusă ca număr de cazuri (observația autorului, 17.11.2026: „e periculos” altfel)."""
    if not w.n:
        return "fără orizont întreg"
    return (f"în {_n(w.urcate, 0)} din {_n(w.n, 0)} {de(w.n)}cazuri"
            + (f" ({round(w.urcate * 100 / w.n)} din 100)" if w.n >= 20 else ""))


def fata(x: float) -> str:
    """„cu 2,5% sub” / „cu 2,5% peste” (x = raportul − 1)."""
    return f"cu {_p(abs(x))[1:]} {'sub' if x < 0 else 'peste'}"


def stare(t: str) -> str:
    """Starea trendului, ca adjectiv: „în urcare”, „în coborâre”, „fără direcție”."""
    return t if t == tehnic.FARA else f"în {t}"


def scurt_semn(ce: str) -> str:
    """Numele scurt al unui semn din `tehnic.semne_azi`: până la prima virgulă sau paranteză."""
    return ce.split(" (")[0].split(", ")[0]


def schimbare(x: float | None) -> str:
    if x is None:
        return "—"
    if round(x * 1000) == 0:
        return "nicio schimbare"
    return ("o creștere de " if x > 0 else "o scădere de ") + _p(abs(x))[1:]


def _urmare(simbol: str, x: tehnic.Semn) -> str:
    a, b = (x.urmari[k] for k in tehnic.ORIZONTURI)
    n = len(x.indici)
    return (f"**Ce a urmat pe {simbol}** în cele {n} {de(n)}zile cu {x.ce}: după 20 de ședințe, prețul cu dividende a "
            f"fost mai sus {cazuri(a)}, cu mediana {schimbare(a.mediana)}; după 60, {cazuri(b)}, "
            f"{schimbare(b.mediana)}.")


def _fata_de_reper(x: tehnic.Semn, rp: dict) -> str:
    """Cât se depărtează semnul de o zi oarecare, la 20 de ședințe, în cazuri din 100."""
    a, r = x.urmari[20], rp[20]
    if not a.n or not r.n:
        return "fără destule cazuri"
    d = round(a.urcate * 100 / a.n) - round(r.urcate * 100 / r.n)
    if abs(d) < 3:
        return "cât o zi oarecare"
    return f"a urcat {'mai des' if d > 0 else 'mai rar'} decât după o zi oarecare (cu {abs(d)} cazuri din 100)"


@dataclass(frozen=True)
class Date:
    """Ce știe pagina despre titlu, în afară de prețuri (toate opționale)."""
    bet: dict | None = None                 # ziua → BET (`tehnic.bet_la_zi`)
    etf: tehnic.Serie | None = None         # ETF-ul pe BET, zilnic
    rapoarte: tuple = ()                    # zilele publicării rapoartelor (`tehnic.rapoarte_publicate`)
    viitoare: tuple = ()                    # (ziua, ce), din calendarul financiar bvb.ro
    ex_div: tuple = ()                      # (data ex, dividendul brut)
    sector: tuple = ()                      # firmele din același sector (`sectorul`)
    pret_vanzare: float | None = None       # PREȚ VÂNZARE de pe prima pagină, dacă deții
    neprelucrat: tuple = ()                 # rapoarte anunțate în calendar, publicate după lista de rapoarte (zilele)
    zi_bursa: date | None = None            # ziua de bursă de dinainte de azi (pentru „de reactualizat”)
    titluri: tuple = ()                     # titlurile secțiunilor 1–10, cele zece întrebări din Manual


def document(s: tehnic.Serie, d: Date = Date(), dosar=istoric_actiuni.DOSAR) -> str:
    """Analiza tehnică, în Markdown, în forma documentelor din `docs/` (`analize.parti` o citește)."""
    sim, z, c, tr = s.simbol, s.zile, s.c, s.tr
    azi, an = z[-1], z[-1] - timedelta(days=365)
    y = [i for i, x in enumerate(z) if x > an]
    rp = {k: tehnic.reper(tr, k) for k in tehnic.ORIZONTURI}
    bet = d.bet or {}
    semne = tehnic.semne_azi(s, bet or None)
    pe = {f: [x for x in semne if x.familie == f] for f in range(1, 10)}
    vechi = []                                          # ce e „de reactualizat”, pentru capul documentului

    # 1. Trendul
    pdi, ndi, adx = tehnic.dmi(s.h, s.l, c)
    t = tehnic.trend(tr, adx[-1])
    mt = tehnic.sma(tr, 200)
    m50, m200 = tehnic.sma(c, 50)[-1], tehnic.sma(c, 200)[-1]
    mc, sg = tehnic.macd(c)
    sar, sus = tehnic.parabolic_sar(s.h, s.l)
    intoarceri = sum(sus[i] != sus[i - 1] for i in y if i > 0)
    ultima_int = max((i for i in range(1, len(sus)) if sus[i] != sus[i - 1]), default=0)
    cr = tehnic.ultima_cruce(tr)
    s1 = [f"**Azi.** {stare(t).capitalize()}, după regula din Manual: prețul cu dividende e {fata(tr[-1] / mt[-1] - 1)} MA200 "
          f"(media închiderilor pe ultimele 200 de ședințe), iar MA200 s-a mișcat cu {_p(mt[-1] / mt[-21] - 1)} în 20 de "
          f"ședințe. Prețul de pe ecran, {_n(c[-1])}, e {fata(c[-1] / m200 - 1)} MA200 ({_n(m200)}); MA50 (media pe "
          f"50 de ședințe) e {_n(m50)}. ADX (cât de puternic e trendul, oricare ar fi direcția; sub 20, slab; peste 25, "
          f"trend) e {_n(adx[-1], 1)}. MACD (diferența dintre o medie rapidă și una lentă a prețului) e {_n(mc[-1])}, "
          f"{'peste' if mc[-1] > sg[-1] else 'sub'} linia lui de semnal ({_n(sg[-1])}): impulsul pe termen scurt "
          f"{'crește' if mc[-1] > sg[-1] else 'slăbește'}. Parabolic SAR (un prag care urmărește prețul și sare de "
          f"partea cealaltă când trendul se întoarce) e la {_n(sar[-1])}, {'sub preț' if sus[-1] else 'peste preț'}, "
          f"din {_d(z[ultima_int])}; în ultimul an s-a întors de {intoarceri} ori."]
    if cr:
        s1.append(f"**Mediile.** Ultima încrucișare a mediilor pe 50 și pe 200 de ședințe, cu dividende: "
                  + ("crucea de aur (media pe 50 a trecut peste cea pe 200)" if cr[1] == "aur" else
                     "crucea morții (media pe 50 a trecut sub cea pe 200)") + f", pe {_d(z[cr[0]])}.")
    ws = tehnic.trend_saptamanal(z, tr)
    if ws:
        s1.append(f"**Pe săptămâni** (a doua fereastră, informație, nu semn): aceeași regulă pe închiderea fiecărei "
                  f"săptămâni, cu media pe 40 de săptămâni (cam 200 de ședințe), dă **{stare(ws[0])}**: prețul cu "
                  f"dividende e {fata(ws[2] / ws[3] - 1)} medie, la {_d(ws[1])}"
                  + (", la fel ca pe zile." if ws[0] == t else f"; pe zile, {stare(t)}."))
    s1 += [_urmare(sim, x) for x in pe[1]]

    # 2. Impulsul
    im = tehnic.impuls_12_1(z, tr)
    r = {k: tehnic.randament(z, tr, tehnic._luni_inapoi(azi, k), azi) for k in (12, 6, 3)}
    s2 = [f"**Azi.** Impulsul 12−1 (cât a crescut prețul, cu dividende, de acum 12 luni până acum o lună) e "
          f"{schimbare(im)}. Pe 12 luni, {schimbare(r[12])}; pe 6 luni, {schimbare(r[6])}; pe 3 luni, {schimbare(r[3])}."]
    if bet:
        ub = max(x for x in bet if x <= azi)
        rb = bet[ub] / bet[max(x for x in bet if x <= tehnic._luni_inapoi(ub, 12))] - 1
        rt = tehnic.randament(z, c, tehnic._luni_inapoi(ub, 12), ub)
        s2.append(f"Față de bursă, fără dividende, pe 12 luni până la {_d(ub)}: {sim}, {schimbare(rt)}; BET (indicele "
                  f"celor mai mari firme de la bursă), {schimbare(rb)}. {sim} a "
                  + ("urcat mai mult decât piața." if rt > rb else "rămas în urma pieței.")
                  + (f" **De reactualizat**: BET e la {_d(ub)}, din ultimul buletin lunar bvb.ro." if (azi - ub).days > BET_VECHI
                     else ""))
        if (azi - ub).days > BET_VECHI:
            vechi.append(f"BET, la {_d(ub)}")
    s2.append("{{puterea}}")
    s2 += [_urmare(sim, x) for x in pe[2]]

    # 3. Riscul
    a_ = tehnic.atr(s.h, s.l, c)[-1]
    bj, bm, bs = tehnic.bollinger(c)
    kj, _, ks = tehnic.keltner(s.h, s.l, c)
    cm, cv, cf = tehnic.cadere_maxima(z, tr)
    pi = tehnic.prag_iesire(s.h, s.l, c)
    s3 = [f"**Azi.** Volatilitatea (cât de tare variază prețul de la o zi la alta, socotit pe un an) e "
          f"{_p(tehnic.volatilitate(c, len(y) - 1))[1:]} pe ultimul an, față de {_p(tehnic.volatilitate(c))[1:]} pe tot "
          f"istoricul ({_d(z[0])} – {_d(azi)}). ATR (cât se mișcă prețul de obicei într-o zi, media pe 14 ședințe) e "
          f"{_n(a_)} lei, adică {_p(a_ / c[-1])[1:]} pe zi. Benzile Bollinger (media pe 20 de ședințe, plus și minus de "
          f"două ori abaterea obișnuită): {_n(bj)} – {_n(bs)}, lățime {_p((bs - bj) / bm)[1:]}; canalele Keltner (media "
          f"exponențială pe 20, plus și minus de două ori ATR pe 10): {_n(kj)} – {_n(ks)}."]
    if bet:
        ub = max(x for x in bet if x <= azi)
        b, rr, k = tehnic.beta(z, c, bet, tehnic._luni_inapoi(ub, 24), ub)
        s3.append(f"Beta față de BET (cât se mișcă {sim} când bursa se mișcă cu 1%) e {_n(b)}, cu corelația (cât de des "
                  f"merg în același sens, de la 0 la 1) {_n(rr)} ({k} {de(k)}zile, până la {_d(ub)}): {sim} se mișcă "
                  + ("mai mult decât piața." if b > 1 else "mai puțin decât piața."))
    s3.append(f"**Căderea maximă**, cu dividende: {schimbare(cm)} ({_d(cv)} → {_d(cf)}). Acum, {_p(tr[-1] / max(tr) - 1)[1:]}"
              f" sub vârful din {_d(z[tr.index(max(tr))])}.")
    if pi:
        s3.append(f"**Pragul de ieșire** după regula din Manual (fundul recent − 2 × ATR): {_n(c[pi[1]])} (fundul din "
                  f"{_d(z[pi[1]])}) − 2 × {_n(pi[2])} = **{_n(pi[0])}**. Un reper pentru un ordin stop, nu o predicție.")
    s3 += [_urmare(sim, x) for x in pe[3]]

    # 4. Piața din jur
    s4 = []
    if bet:
        st = tehnic.bet_stare(bet)
        ub = max(st)
        mb = tehnic.sma([bet[x] for x in sorted(bet)], 200)
        # în cuvinte obișnuite (autorul, 22.11.2026: „a crescut BET azi cu 12%? sau în 30.10? nu înțeleg”): procentul e
        # distanța față de medie, nu o creștere dintr-o zi, iar ziua e a ultimei valori BET, nu azi
        s4.append(f"**BET** (indicele celor mai mari firme de la bursă) era {stare(st[ub])} pe {_d(ub)}, ultima zi pentru "
                  f"care îi avem valoarea ({_n(bet[ub])} de puncte): stătea {fata(bet[ub] / mb[-1] - 1)} media lui pe "
                  f"ultimele 200 de ședințe ({_n(mb[-1], 0)}; acum 20 de ședințe media era {_n(mb[-21], 0)}). Procentul nu "
                  f"e o creștere dintr-o zi: spune cât de sus stă indicele față de nivelul lui obișnuit din ultimele ~10 "
                  f"luni.")
        dupa = sum(x > ub for x in z)
        if dupa >= BET_INTARZIAT and d.etf is not None and d.etf.zile:
            e = d.etf       # regula pieței, fără ADX, ca BET și M1 (pasul 4: cu ADX dădea alt răspuns pe aceeași piață)
            s4.append(f"Valoarea BET vine cu întârziere: acum e cu {dupa} ședințe în urmă. Mai la zi e {ETF_BET}, fondul "
                      f"care copiază BET și are preț în fiecare zi: pe {_d(e.zile[-1])}, {stare(tehnic.trend(e.tr))}, cu "
                      f"prețul {fata(e.tr[-1] / tehnic.sma(e.tr, 200)[-1] - 1)} media lui pe 200 de ședințe.")
    peste, tot = tehnic.latimea(dosar, azi)
    if tot:
        s4.append(f"**Lățimea pieței**: {peste} din {tot} {de(tot)}titluri sunt peste propria medie pe 200 de ședințe "
                  f"({round(peste * 100 / tot)} din 100).")
    av = tehnic.avansuri(dosar, azi)
    if av:
        s4.append(f"Pe {_d(av[0])}, {av[1]} {de(av[1])}titluri au urcat, {av[2]} au coborât, {av[3]} au rămas la fel.")
    s4 += [_urmare(sim, x) for x in pe[4]]

    # 5. Evenimentele
    s5 = []
    ex = [x for x in d.ex_div if x[0] <= azi]
    if ex:
        u = max(ex)
        s5.append(f"**Dividendul.** Ultima dată ex (prima zi în care cine cumpără nu mai primește dividendul): "
                  f"{_d(u[0])}, {_n(u[1])} lei brut. Căderea din ziua ex e mecanică; cifrele „cu dividende” o scot.")
    re_ = tehnic.reactie_rezultate(z, tr, list(d.rapoarte), bet or None)
    if re_:
        s5.append(f"**Reacția la ultimul raport** (publicat pe {_d(re_.raport)}): în ședința de după, {schimbare(re_.zi)}; "
                  f"pe {sedinte(re_.sedinte)}, {schimbare(re_.dupa)}"
                  + (f", față de BET, {schimbare(re_.bet_dupa)}." if re_.bet_dupa is not None else "; BET nu acoperă zilele."))
    if d.neprelucrat:
        s5.append(f"**De reactualizat**: un raport anunțat pe {', '.join(_d(x) for x in d.neprelucrat)} nu e încă în "
                  "lista rapoartelor citite.")
        vechi.append("raportul nou")
    urm = sorted(x for x in d.viitoare if x[0] > azi)
    if urm:
        s5.append(f"**Ce urmează** (calendarul financiar bvb.ro): {urm[0][1]}, pe **{_d(urm[0][0])}**.")
    g = tehnic.goluri(z, s.o, c, de_la=an)
    s5.append(f"**Golurile de deschidere** de cel puțin 3% (deschiderea față de închiderea de ieri): {len(g)} în ultimul an"
              + (f" ({', '.join(_d(x) for x, _ in g)})." if g else "."))
    s5 += [_urmare(sim, x) for x in pe[5]]

    # 6. Nivelurile
    sr = tehnic.suport_rezistenta([c[i] for i in y])
    sub = sorted((v, n) for v, n, _ in sr if v < c[-1])
    peste_ = sorted((v, n) for v, n, _ in sr if v > c[-1])
    a, b = tehnic.ultima_miscare(z, c)
    pv = tehnic.profil_volum([c[i] for i in y], [s.valoare[i] for i in y])
    s6 = [f"**Pe 52 de săptămâni:** pe ședințe, {_n(min(s.l[i] for i in y))} – {_n(max(s.h[i] for i in y))}; pe "
          f"închideri, {_n(min(c[i] for i in y))} – {_n(max(c[i] for i in y))}.",
          "**Suportul și rezistența** (prețuri la care prețul s-a oprit și s-a întors de mai multe ori: dedesubt, suport; "
          "deasupra, rezistență), găsite de program din extremele ultimului an (nivelul, câte atingeri): "
          + ("sub preț, " + ", ".join(f"**{_n(v)}** ({n})" for v, n in reversed(sub[-3:])) if sub else "niciun suport sub preț")
          + "; " + ("deasupra, " + ", ".join(f"**{_n(v)}** ({n})" for v, n in peste_[:4]) if peste_ else "nicio rezistență deasupra") + ".",
          f"**Fibonacci** (nivelurile la 23,6%, 38,2%, 50%, 61,8% și 78,6% dintr-o mișcare, unde meseria așteaptă opriri) pe "
          f"mișcarea de la {_n(c[a])} ({_d(z[a])}) la {_n(c[b])} ({_d(z[b])}): "
          + " / ".join(_n(v) for v in tehnic.fibonacci(c[a], c[b])) + ".",
          "**Profilul volumului** (unde s-au schimbat cei mai mulți bani în ultimul an): "
          + "; ".join(f"{_n(t_, 0)}–{_n(t_ + 1, 0)} lei, {_n(v / 1e6, 1)} mil." for t_, v in pv[:3])
          + f", din {_n(sum(s.valoare[i] for i in y) / 1e6, 1)} mil. Pivotul (media dintre maximul, minimul și închiderea "
          f"ultimei ședințe) e {_n(tehnic.pivot(s.h[-1], s.l[-1], c[-1]))}."]
    if d.pret_vanzare:
        jos = max((v for v, _ in peste_ if v <= d.pret_vanzare), default=None)
        sus_ = min((v for v, _ in peste_ if v > d.pret_vanzare), default=None)
        s6.append(f"**Pentru ordinul tău de vânzare.** PREȚ VÂNZARE de pe prima pagină e **{_n(d.pret_vanzare)}**: "
                  + (f"peste rezistența de {_n(jos)}" if jos else "sub prima rezistență")
                  + (f", sub cea de {_n(sus_)}." if sus_ else ", peste toate rezistențele ultimului an."))

    # 7. Volumul
    ob = tehnic.obv(c, s.valoare)
    cp = tehnic.capitulari(tr, c, s.valoare)
    s7 = [f"**Azi.** Se tranzacționează de obicei {_n(statistics.median(s.valoare[i] for i in y) / 1e6)} mil. lei pe zi "
          f"(mediana pe un an). Pe ultimele 50 de ședințe, OBV (banii din zilele de urcare minus cei din zilele de "
          f"coborâre, adunați) {'a crescut' if ob[-1] >= ob[-51] else 'a scăzut'} cu {_n(abs(ob[-1] - ob[-51]) / 1e6, 1)} mil. "
          f"lei, iar prețul {'a crescut' if c[-1] >= c[-51] else 'a scăzut'} cu {_p(abs(c[-1] / c[-51] - 1))[1:]}. MFI (presiunea banilor pe 14 ședințe, de la 0 la 100; sub 20, "
          f"„vândut prea mult”) e {_n(tehnic.mfi(s.h, s.l, c, s.valoare), 0)}.",
          f"**Capitulările** (căderi mari, pe volum de trei ori mai mare decât de obicei, la cel puțin 20% sub vârf; "
          f"Manualul, secțiunea 7): {len(cp)} în istoric"
          + (f"; ultima, pe {_d(z[cp[-1]])}." if cp else ".")]
    s7 += [_urmare(sim, x) for x in pe[7]]

    # 8. Figurile
    fg = [f for f in tehnic.figuri(c) if z[f.puncte[-1]] > an]
    lm = [x for x in tehnic.lumanari(s.o, s.h, s.l, c) if x.i >= len(c) - 20]
    s8 = ["**Descriere, nu semnal.** Figurile se găsesc după regula lui Lo, Mamaysky și Wang (Manualul, secțiunea 8). Un "
          "extrem se vede abia la cinci ședințe după el, deci „ce a urmat” se măsoară de la ziua în care figura putea fi "
          "văzută, sau de la ruptură, dacă e mai târziu.",
          f"**În ultimul an**, {len(fg)} {de(len(fg))}figuri"
          + (": " + "; ".join(f"{tehnic.NUME_FIGURI[f.nume]} {_d(z[f.puncte[0]])} → {_d(z[f.puncte[-1]])}"
                             + (f", ruptă {_d(z[f.rupta])}" if f.rupta is not None else "") for f in fg) + "." if fg else ".")]
    sf = tehnic.semne_figuri(s)
    if sf:
        s8.append(f"**Ce a urmat pe {sim}, pe tot istoricul**, după fiecare fel de figură și de lumânare cu nume; reperul, "
                  f"după o zi oarecare: mai sus {cazuri(rp[20])} după 20 de ședințe, {cazuri(rp[60])} după 60.")
        s8.append("| figura sau lumânarea | cazuri | mai sus după 20 de ședințe | mediana după 20 | mai sus după 60 | mediana după 60 |\n"
                  "|---|---:|---|---|---|---|\n"
                  + "\n".join(f"| {x.ce} | {len(x.indici)} | {cazuri(x.urmari[20])[3:]} | {schimbare(x.urmari[20].mediana)} | "
                              f"{cazuri(x.urmari[60])[3:]} | {schimbare(x.urmari[60].mediana)} |" for x in sf))
        s8.append("Cu puține cazuri pe fel, astfel de cifre pot ieși și din întâmplare.")
    s8.append("**În ultimele 20 de ședințe**, lumânări cu nume: "
              + (", ".join(f"{tehnic.NUME_LUMANARI[x.nume]} ({_d(z[x.i])})" for x in lm) if lm else "niciuna") + ".")

    # 9. Oscilatorii
    rs = tehnic.rsi(c)[-1]
    k_, d_ = tehnic.stocastic(s.h, s.l, c)
    dv = tehnic.divergenta_rsi(c)
    s9 = [f"**Azi.** RSI (cât de repede a urcat sau a coborât prețul pe 14 ședințe, de la 0 la 100; sub 30, „vândut prea "
          f"mult”, peste 70, „cumpărat prea mult”) e {_n(rs, 1)}. Stocasticul %K (unde e închiderea în intervalul ultimelor "
          f"14 ședințe, de la 0 la 100) e {_n(k_, 1)}, iar %D (media lui pe 3 zile) {_n(d_, 1)}; Williams %R (același "
          f"lucru, socotit de sus, de la −100 la 0) {_n(k_ - 100, 1)}; CCI (cât de departe e prețul de media lui pe 20 de "
          f"ședințe, față de abaterea obișnuită) {_n(tehnic.cci(s.h, s.l, c), 0)}.",
          "**Divergența** (prețul face un vârf nou, RSI nu, sau invers la funduri): "
          + (f"{dv[0]}, între {_d(z[dv[1]])} și {_d(z[dv[2]])}." if dv else
             "niciuna pe ultimele două vârfuri sau funduri din ultimele 60 de ședințe.")]
    s9 += [_urmare(sim, x) for x in pe[9]]

    s10 = ["Valurile Elliott, ciclurile și unghiurile Gann nu au o regulă care să dea același rezultat la oricine, deci nu "
           "se pot încerca pe trecut (Manualul, secțiunea 10). Nu intră aici."]
    s11 = [REGULA_II,
           VERDICT_II + " Cifrele de azi stau în tabelul „Intrarea și ieșirea” de deasupra: **exercițiu**, arată unde "
           "sunt suportul, pragul și rezistențele, nu când să cumperi."]

    # Pe scurt
    peste_reper = [x for x in semne if x.familie != 5 and x.urmari[20].n and not x.ce.startswith("o capitulare")]
    scurt = [f"{sim} e **{stare(t)}**: prețul ({_n(c[-1])}) e {fata(c[-1] / m200 - 1)} media ultimelor 200 de ședințe "
             f"({_n(m200)})" + (f"; ultima încrucișare a mediilor, {'crucea de aur' if cr[1] == 'aur' else 'crucea morții'}, "
                                f"pe {_d(z[cr[0]])}." if cr else "."),
             f"Pe 12 luni, {schimbare(r[12])}, cu dividende; pe 3 luni, {schimbare(r[3])}.",
             f"Se mișcă de obicei cu {_p(a_ / c[-1])[1:]} pe zi (ATR) și e cu {_p(tr[-1] / max(tr) - 1)[1:]} sub vârful din "
             f"{_d(z[tr.index(max(tr))])}" + (f"; pragul de ieșire după regula din Manual, **{_n(pi[0])}**." if pi else ".")]
    niv = []
    if sub:
        niv.append(f"suportul cel mai apropiat, {_n(sub[-1][0])}")
    if peste_:
        niv.append("rezistențele, " + " și ".join(_n(v) for v, _ in peste_[:2]))
    if niv:
        scurt.append("Nivelurile: " + "; ".join(niv) + "."
                     + (f" Prețul tău de vânzare ({_n(d.pret_vanzare)}) e "
                        + (f"peste {_n(max(v for v, _ in peste_ if v <= d.pret_vanzare))}."
                           if any(v <= d.pret_vanzare for v, _ in peste_) else "sub prima rezistență.")
                        if d.pret_vanzare and peste_ else ""))
    if peste_reper:
        dep = [x for x in peste_reper if _fata_de_reper(x, rp) != "cât o zi oarecare"]
        scurt.append("Pe istoria titlului, după semnele de azi: " + (
            "; ".join(f"după zilele cu {scurt_semn(x.ce)}, prețul {_fata_de_reper(x, rp)}" for x in dep)
            + (f"; celelalte {len(peste_reper) - len(dep)}, cât o zi oarecare" if len(dep) < len(peste_reper) else "")
            if dep else "niciunul nu se depărtează de o zi oarecare") + ".")
    ev = []
    if re_:
        ev.append(f"la ultimul raport ({_d(re_.raport)}), {schimbare(re_.dupa)} în {sedinte(re_.sedinte)}")
    if urm:
        ev.append(f"urmează: {urm[0][1][:1].lower()}{urm[0][1][1:]}, pe {_d(urm[0][0])}")
    if ev:
        scurt.append("Evenimentele: " + "; ".join(ev) + ".")
    scurt.append("Intrarea și ieșirea, în tabelul de deasupra: regula **n-a trecut proba pe istoric**, deci rămâne exercițiu.")

    if d.zi_bursa and azi < d.zi_bursa:
        vechi.insert(0, f"prețurile titlului, la {_d(azi)}")
    cap = (f"# {sim}, analiza tehnică\n\n*Scrisă de program din ședința din {_d(azi)} (închiderea {_n(c[-1])} lei), la "
           f"fiecare deschidere a paginii, după regulile din `analiza_tehnica.py` (`{PLAN}`, pasul 2); formulele, în "
           f"Manualul, capitolul „Analiza tehnică”. Exercițiu, netestat.*"
           + (f"\n\n**De reactualizat:** {'; '.join(vechi)}." if vechi else "")
           + f"\n\n**Cum se citește.** „Ce a urmat” = în câte din zilele cu același semn, din tot istoricul {sim} "
           f"({_d(z[0])} – {_d(azi)}), prețul cu dividende a fost mai sus după 20 de ședințe (o lună de bursă) și după 60 "
           f"(trei luni); alături, randamentul median. Lângă el stă **reperul**, ce a urmat după o zi oarecare: după 20 de "
           f"ședințe, prețul a fost mai sus **{cazuri(rp[20])}**, cu mediana {schimbare(rp[20].mediana)}; după 60, "
           f"**{cazuri(rp[60])}**, cu mediana {schimbare(rp[60].mediana)}. Un semn spune ceva numai cât se depărtează de "
           f"reper. Zilele la rând cu același semn se numără fiecare, deci cazurile nu sunt independente.\n\n"
           f"**Pe scurt, pentru decizie.** " + " ".join(scurt) + "\n\n---\n")
    # titlurile: cele zece întrebări din Manual, date de pagină (`Date.titluri`; pasul 7 al planului tehnic, același
    # limbaj ca „Analize”); fără ele, numele scurte din `tehnic.TITLURI`
    titluri = d.titluri or tuple(tehnic.TITLURI.values()) + ("Ce nu se folosește",)
    sectiuni = [(f"{i}. {x}", p) for i, (x, p) in enumerate(zip(titluri, (s1, s2, s3, s4, s5, s6, s7, s8, s9, s10)), 1)]
    sectiuni.append(("11. Intrarea și ieșirea", s11))
    surse = ["## Sursele", "",
             f"- prețurile și volumele: `date/piata/bvb/actiuni/{sim}.csv` (Brokerul, ședințele până la {_d(azi)}), "
             "ajustate pentru împărțiri; dividendele: `dividende_bvb` (bvb.ro);"]
    if bet:
        surse.append(f"- BET: buletinele lunare bvb.ro, până la {_d(max(bet))} (`tehnic.bet_la_zi`);")
    surse += [f"- sectorul: {', '.join(d.sector)} (`date/piata/fundamentale/{sim}.json`, `vecini`, ca la analiza "
              f"fundamentală);" if d.sector else "- sectorul: nescris încă în fișierul firmei;",
              "- rapoartele: `tehnic.rapoarte_publicate`; calendarul financiar: bvb.ro;",
              "- formulele și studiile: Manualul, capitolul „Analiza tehnică” (`/manual?capitol=tehnica`)."]
    return cap + "\n".join(f"\n## {t}\n\n" + "\n\n".join(p) for t, p in sectiuni) + "\n\n" + "\n".join(surse) + "\n"
