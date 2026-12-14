"""„Acum” al forecasturilor tehnice pe un titlu, pentru fișa firmei (varianta A, aleasă de autor pe 20.11.2026: „pe
prima pagină tot ce contează, inclusiv forecasturi”; ca pe pagina „Forecast”, „acum” se reface la fiecare deschidere,
iar jurnalul nu se rescrie).

Regulile sunt cele din `docs/Jurnal-forecast.md`, „Planurile T1–T4”, scrise înaintea primei scrieri; aici nu se
schimbă nimic din ele și **nu se scrie nimic**: prima scriere rămâne la etapa firmelor. Exercițiu, netestat.

  - **T1, starea titlului**: direcția după regula din Manual pe prețul cu dividende, cu ADX (`tehnic.trend`); agitația,
    ca la M1 (volatilitatea pe 20 de ședințe față de mediana ei la sfârșiturile de lună din cei 5 ani dinainte, cel
    puțin 24 de luni); vârful, cât e prețul cu dividende sub maximul ultimelor 250 de ședințe (cel mult 5% → „la
    vârf”, cel puțin 30% → „departe de vârf”).
  - **T2, cât se va mișca**: σ = abaterea standard a randamentelor zilnice logaritmice ale prețului cu dividende pe
    ultimele 250 de ședințe; intervalul = prețul × e^(±1,2816 × σ × √20). Reperul: a 10-a și a 90-a percentilă a
    mișcărilor pe 20 de ședințe din ultimii 5 ani (cel puțin 2 ani de istoric).
  - **T3, șansa țintei**: 2 × (1 − Φ(ln(ținta / preț) / (σ × √T))), cel mult 1, pe prețul de pe ecran, T = 20 și 60.
    Reperul: din câte zile ale ultimilor 5 ani maximul următoarelor T ședințe a urcat la fel de mult peste închidere.
  - **T4, puterea**: randamentul pe 6 luni, cu dividende, și același minus media firmelor din sector (`vecini`);
    ordinea în grup vine la etapa F.

Ce nu acoperă: prețurile sunt cele ale descărcării de seară (ședința de ieri, în timpul zilei); σ al unui titlu puțin
lichid e subestimat (planul T2).
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from statistics import NormalDist

from mymoneylab import regim, tehnic

SEDINTE_SIGMA = 250
LA_VARF, DEPARTE = 0.05, 0.30
Z80 = 1.2816                # lasă câte 10 din 100 pe fiecare parte a intervalului
ORIZONT = 20
ANI_REPER, SEDINTE_REPER_MINIM = 5 * 250, 2 * 250
DIRECTIE = regim.DIRECTIE


@dataclass(frozen=True)
class T1:
    directie: str
    agitatie: str | None    # None: mai puțin de 24 de luni de istoric
    varf: str
    volatilitate: float | None
    mediana: float | None
    sub_varf: float         # cât e sub maximul pe 250 de ședințe (0,05 = 5%)


@dataclass(frozen=True)
class T2:
    pret: float
    sigma: float            # pe zi
    jos: float
    sus: float
    reper_jos: float | None
    reper_sus: float | None


@dataclass(frozen=True)
class T3:
    tinta: float
    pret: float
    sanse: dict             # {20: p, 60: p}
    reper: dict             # {20: p, 60: p}; gol cu mai puțin de 2 ani de istoric


def sigma(tr: list, n: int = SEDINTE_SIGMA) -> float:
    """Abaterea standard (de eșantion) a randamentelor zilnice logaritmice pe ultimele n ședințe, pe zi."""
    r = [math.log(tr[i] / tr[i - 1]) for i in range(max(1, len(tr) - n), len(tr))]
    return statistics.stdev(r)


def t1(s: tehnic.Serie) -> T1:
    adx = tehnic.dmi(s.h, s.l, s.c)[2]
    directie = DIRECTIE[tehnic.trend(s.tr, adx[-1])]
    i = len(s.tr) - 1
    vol = tehnic.volatilitate(s.tr, regim.SEDINTE) if i >= regim.SEDINTE else None
    luni = [j for j in regim.sfarsituri_de_luna(s.zile) if regim.SEDINTE <= j < i][-regim.LUNI_MEDIANA:]
    med = (statistics.median(tehnic.volatilitate(s.tr[:j + 1], regim.SEDINTE) for j in luni)
           if len(luni) >= regim.LUNI_MINIM else None)
    agitatie = None if vol is None or med is None else "agitat" if vol > med else "liniștit"
    sub = 1 - s.tr[-1] / max(s.tr[-tehnic.SEDINTE_AN:])
    varf = "la vârf" if sub <= LA_VARF else "departe de vârf" if sub >= DEPARTE else "sub vârf"
    return T1(directie, agitatie, varf, vol, med, sub)


def t2(s: tehnic.Serie) -> T2 | None:
    """None sub 250 de ședințe (planul: titlurile cu cel puțin un an de istoric)."""
    if len(s.tr) <= SEDINTE_SIGMA:
        return None
    sg = sigma(s.tr)
    p = s.c[-1]
    k = Z80 * sg * math.sqrt(ORIZONT)
    rj = rs = None
    tr = s.tr[-(ANI_REPER + ORIZONT):]
    if len(tr) >= SEDINTE_REPER_MINIM + ORIZONT:
        m = sorted(tr[i + ORIZONT] / tr[i] for i in range(len(tr) - ORIZONT))
        q = statistics.quantiles(m, n=10, method="inclusive")
        rj, rs = p * q[0], p * q[-1]
    return T2(p, sg, p * math.exp(-k), p * math.exp(k), rj, rs)


def sansa(tinta: float, pret: float, sg: float, t: int) -> float:
    """Principiul reflexiei: un preț care se mișcă la întâmplare atinge ținta pe drum în cam dublul cazurilor în care
    ajunge peste ea la sfârșit; cel mult 1."""
    if tinta <= pret:
        return 1.0
    return min(1.0, 2 * (1 - NormalDist().cdf(math.log(tinta / pret) / (sg * math.sqrt(t)))))


def t3(s: tehnic.Serie, tinta: float, orizonturi: tuple = (20, 60)) -> T3 | None:
    """None sub 250 de ședințe sau fără țintă peste prețul zilei (planul: pozițiile cu ținta peste preț)."""
    if len(s.tr) <= SEDINTE_SIGMA or tinta <= s.c[-1]:
        return None
    sg = sigma(s.tr)
    p = s.c[-1]
    sanse = {t: sansa(tinta, p, sg, t) for t in orizonturi}
    reper = {}
    urcare = tinta / p
    for t in orizonturi:
        c, h = s.c[-(ANI_REPER + t):], s.h[-(ANI_REPER + t):]
        if len(c) < SEDINTE_REPER_MINIM + t:
            continue
        zile = range(len(c) - t)
        reper[t] = sum(max(h[i + 1:i + 1 + t]) / c[i] >= urcare for i in zile) / len(zile)
    return T3(tinta, p, sanse, reper)


def t4(s: tehnic.Serie, vecini: dict) -> tuple[float | None, float | None]:
    """(randamentul pe 6 luni cu dividende, același minus media sectorului); `vecini`: {simbol: Serie}."""
    azi = s.zile[-1]
    de_la = tehnic._luni_inapoi(azi, 6)
    r = tehnic.randament(s.zile, s.tr, de_la, azi)
    rv = [x for x in (tehnic.randament(v.zile, v.tr, de_la, azi) for v in vecini.values()) if x is not None]
    return r, (r - sum(rv) / len(rv) if r is not None and rv else None)


@dataclass(frozen=True)
class F3:
    estimare: float         # lei pe acțiune
    profit12: float         # lei, profitul pe ultimele 12 luni (baza din `perioade`, de obicei grupul)
    pana_la: str            # sfârșitul celor 12 luni, AAAA-LL-ZZ
    distribuire: float      # partea din profit dată ca dividend, mediana anilor din `ani`
    ani: tuple              # ((an, partea), …), pe profitul companiei singure (formularele MF; `istoric`)
    bucati: int
    reper: float | None     # dividendul pe ultimul an plătit, lei pe acțiune
    reper_an: int | None


def profit_companie(simbol: str) -> dict:
    """An → profitul net al companiei singure, lei, din formularele MF (`fundamentale_mf.FISIER`); {} fără fișier."""
    import json
    from mymoneylab import fundamentale_mf
    try:
        d = json.loads(fundamentale_mf.FISIER.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {int(x["an"]): float(x["profit"]) for x in d.get("cifre", [])
            if x.get("simbol") == simbol.upper() and x.get("profit") is not None}


def f3(simbol: str, cifre: dict | None = None, plati=None, companie: dict | None = None) -> F3 | None:
    """„Acum” al lui F3 (dividendul următor), înainte de rezultatul anual: regula F3 din `docs/Jurnal-forecast.md`
    (profitul × partea mediană dată ca dividend în ultimii 3 ani / numărul de acțiuni), cu profitul pe ultimele 12
    luni în locul celui pe anul încheiat, care nu există încă (autorul, 21.11.2026: „avem finalul anului trecut, deci se
    poate face”). Partea dată ca dividend, pe profitul companiei singure, din care se plătește legal; un an fără
    plată, 0. Profitul companiei singure vine din formularele MF (`companie`, an → lei; implicit
    `date/piata/bvb/fundamentale.json`), fiindcă `istoric` e pe grup la unele firme (TGN; auditul, constatarea 1);
    `istoric`, numai pentru anii fără formular. Nu se scrie în jurnal: scrierea rămâne în seara rezultatului
    preliminar. La un holding (rândul 26 „al grupului” în fișierul firmei, EL), profitul grupului, ca dividendele.
    Fără fișierul firmei, None."""
    from mymoneylab import dividende_bvb
    from mymoneylab import fundamental_scor as fs
    import json
    c = cifre if cifre is not None else fs.CIFRE.get(simbol.upper())
    if not c or "perioade" not in c or "istoric" not in c:
        return None
    if plati is None:
        try:
            plati = json.loads(dividende_bvb.FISIER.read_text(encoding="utf-8")).get("plati", [])
        except (OSError, ValueError):
            plati = []
    pe_an: dict = {}
    for p in plati:
        if p.get("simbol") == simbol.upper():
            pe_an[p["an"]] = pe_an.get(p["an"], 0.0) + float(p["dividend"])
    bucati = c["actiuni"]["bucati"]
    # la un holding (EL), dividendele se socotesc pe grup (rândul 26, „al grupului”): profitul companiei singure e
    # aproape numai dividendele filialelor, iar partea dată ca dividend ar ieși peste 100% (EL: 3,74 lei, față de 0,29)
    pe_grup = c.get("randuri", {}).get("26", {}).get("al") == "al grupului"
    if companie is None:
        companie = {} if pe_grup else profit_companie(simbol)
    profit_ani = {int(a): v["profit"] * 10**6 for a, v in c["istoric"]["ani"].items() if v.get("profit") is not None}
    if not pe_grup:
        profit_ani.update(companie)
    ani = sorted(profit_ani)[-3:]
    rate = tuple((a, (pe_an.get(a, 0.0) * bucati / profit_ani[a]) if profit_ani[a] > 0 else 0.0) for a in ani)
    if not rate:
        return None
    per = c["perioade"]
    try:
        sf = fs._ultima(per)
        p12 = fs._douasprezece(per, sf, "profit")[0]
    except (KeyError, ValueError):
        return None
    d = statistics.median(r for _, r in rate)
    ra = max(pe_an) if pe_an else None
    return F3(p12 * d / bucati, p12, sf, d, rate, bucati, pe_an.get(ra), ra)
