"""Indicatorii analizei tehnice, cu formulele din capitolul „Analiza tehnică” al Manualului (`manual.TEHNICA`;
propunerea validată de autor pe 17.11.2026, capitolul scris validat în aceeași zi:
un document de lucru privat).

Seria unui titlu (`serie`) vine din istoricul ședințelor (`istoric_actiuni.citeste`), numai zilele cu deschidere,
minim, maxim și închidere: prețurile ajustate pentru împărțiri (factorul = închiderea ajustată / închiderea, aplicat și
deschiderii, minimului și maximului) și, alături, „randamentul total” (`tr`): închiderea ajustată cu dividendele brute
reinvestite în ziua ex (`dividende_bvb.ajusteaza`, `valoare=brut`), ca o firmă care împarte mult să nu pară în cădere
în fiecare vară. Trendul, impulsul și căderea maximă se socotesc pe `tr`; nivelurile, figurile, oscilatorii și volumul,
pe prețul de pe ecran (`c`). Volumul se măsoară în lei (`valoare`), fiindcă numărul de acțiuni se schimbă la împărțiri.

Toate funcțiile de calcul primesc liste de numere (cea mai veche zi întâi) și întorc liste de aceeași lungime, cu
`None` unde istoricul e prea scurt, sau o singură cifră. Netezirea lui Wilder (RSI, ATR, DMI / ADX): prima valoare =
media primelor n, apoi v = (v × (n − 1) + x) / n.

`py -m mymoneylab.tehnic TGN [--pana 2026-11-16] [--urmari]`: cifrele capitolului pe un titlu, la ultima ședință până
la ziua dată; cu `--urmari`, și ce a urmat pe tot istoricul după semnele de azi, după figuri și lumânări (`semne_azi`,
`semne_figuri`), apoi tabelul de azi, pe întrebări (`azi`).

Exercițiu, netestat: pragurile sunt repere ale meseriei, nu reguli încercate pe BVB; ponderile în scor, la proba pe
trecut.
"""
from __future__ import annotations

import csv
import json
import math
import statistics
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from mymoneylab import dividende_bvb, indici_bvb, istoric_actiuni

BET = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "bet-indici.json"
SEDINTE_AN = 250            # ședințele unui an de bursă, pentru „52 de săptămâni”


# --- Seria ---

@dataclass(frozen=True)
class Serie:
    simbol: str
    zile: list              # date
    o: list                 # deschiderea, ajustată pentru împărțiri
    h: list                 # maximul
    l: list                 # minimul
    c: list                 # închiderea (prețul de pe ecran)
    tr: list                # închiderea cu dividendele brute reinvestite (randamentul total)
    valoare: list           # lei tranzacționați

    def pana(self, zi: date) -> "Serie":
        k = sum(d <= zi for d in self.zile)
        return Serie(self.simbol, *(x[:k] for x in (self.zile, self.o, self.h, self.l, self.c, self.tr, self.valoare)))


_SERII: dict = {}   # (simbol, dosar) → (semnul fișierelor, seria); numai fără `plati` date din afară


def serie(simbol: str, dosar=istoric_actiuni.DOSAR, plati: dict | None = None) -> Serie:
    """Seria titlului (docstringul modulului). `plati`: simbol → plăți (`dividende_bvb.incarca()` dacă lipsește).
    Fără `plati`, ținută minte cât nu se schimbă nici istoricul titlului, nici fișierul dividendelor (25.11.2026: fișa
    TGN o construia de 19 ori, ~1,3 s); se dă în copie, cu listele ei."""
    if plati is not None:
        return _serie(simbol, dosar, plati)
    fisiere = (Path(dosar) / f"{simbol}.csv", Path(dividende_bvb.FISIER))
    semn = tuple((f.stat().st_mtime_ns, f.stat().st_size) if f.exists() else None for f in fisiere)
    cheie = (simbol, str(Path(dosar).resolve()))
    gasit = _SERII.get(cheie)
    if gasit is None or gasit[0] != semn:
        if len(_SERII) > 64:
            _SERII.clear()
        gasit = _SERII[cheie] = (semn, _serie(simbol, dosar, None))
    s = gasit[1]
    return Serie(s.simbol, *(list(x) for x in (s.zile, s.o, s.h, s.l, s.c, s.tr, s.valoare)))


def _serie(simbol: str, dosar, plati: dict | None) -> Serie:
    zile = [z for z in istoric_actiuni.citeste(simbol, dosar)
            if z.inchidere and z.deschidere and z.minim and z.maxim]
    plati = dividende_bvb.incarca() if plati is None else plati
    cu_div, _ = dividende_bvb.ajusteaza(zile, plati.get(simbol, []), valoare=dividende_bvb.brut)
    f = [float(z.inchidere_ajustata / z.inchidere) for z in zile]
    return Serie(simbol, [z.data for z in zile], [float(z.deschidere) * k for z, k in zip(zile, f)],
                 [float(z.maxim) * k for z, k in zip(zile, f)], [float(z.minim) * k for z, k in zip(zile, f)],
                 [float(z.inchidere_ajustata) for z in zile], [float(z.inchidere_ajustata) for z in cu_div],
                 [float(z.valoare) for z in zile])


# --- 1. Trendul ---

def sma(x: list, n: int) -> list:
    """Media simplă a ultimelor n valori."""
    rez, s = [], 0.0
    for i, v in enumerate(x):
        s += v - (x[i - n] if i >= n else 0)
        rez.append(s / n if i >= n - 1 else None)
    return rez


def ema(x: list, n: int) -> list:
    """Media exponențială: α = 2 / (n + 1), pornită de la prima valoare."""
    a, rez = 2 / (n + 1), []
    for v in x:
        rez.append(v if not rez else a * v + (1 - a) * rez[-1])
    return rez


def macd(x: list, rapid: int = 12, lent: int = 26, semnal: int = 9) -> tuple[list, list]:
    """(MACD = EMA rapid − EMA lent, linia de semnal = EMA pe `semnal` a MACD)."""
    m = [a - b for a, b in zip(ema(x, rapid), ema(x, lent))]
    return m, ema(m, semnal)


def _wilder(x: list, n: int, start: int) -> list:
    """Netezirea lui Wilder pe x[start:], cu prima valoare media primelor n; None înainte."""
    rez = [None] * len(x)
    if len(x) < start + n:
        return rez
    v = sum(x[start:start + n]) / n
    rez[start + n - 1] = v
    for i in range(start + n, len(x)):
        v = (v * (n - 1) + x[i]) / n
        rez[i] = v
    return rez


def interval_real(h: list, l: list, c: list) -> list:
    """Intervalul real al zilei: max(maxim − minim, |maxim − închiderea de ieri|, |minim − închiderea de ieri|);
    prima zi, None."""
    return [None] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, len(c))]


def atr(h: list, l: list, c: list, n: int = 14) -> list:
    return _wilder(interval_real(h, l, c), n, 1)


def dmi(h: list, l: list, c: list, n: int = 14) -> tuple[list, list, list]:
    """(+DI, −DI, ADX), Wilder (1978). +DM = urcarea maximului, când e mai mare decât coborârea minimului și pozitivă;
    −DM invers. Sumele netezite: S = S − S / n + x, pornite de la suma primelor n. +DI = 100 × S(+DM) / S(TR); la fel
    −DI; DX = 100 × |+DI − −DI| / (+DI + −DI); ADX = netezirea Wilder a DX."""
    k = len(c)
    tr = interval_real(h, l, c)
    sus = [None] + [max(h[i] - h[i - 1], 0) if h[i] - h[i - 1] > l[i - 1] - l[i] else 0 for i in range(1, k)]
    jos = [None] + [max(l[i - 1] - l[i], 0) if l[i - 1] - l[i] > h[i] - h[i - 1] else 0 for i in range(1, k)]
    pdi, ndi, dx = [None] * k, [None] * k, [None] * k
    if k <= n:
        return pdi, ndi, [None] * k
    st, sp, sn = sum(tr[1:n + 1]), sum(sus[1:n + 1]), sum(jos[1:n + 1])
    for i in range(n, k):
        if i > n:
            st, sp, sn = st - st / n + tr[i], sp - sp / n + sus[i], sn - sn / n + jos[i]
        pdi[i], ndi[i] = (100 * sp / st, 100 * sn / st) if st else (0.0, 0.0)
        s = pdi[i] + ndi[i]
        dx[i] = 100 * abs(pdi[i] - ndi[i]) / s if s else 0.0
    return pdi, ndi, _wilder([v if v is not None else 0.0 for v in dx], n, n)


def parabolic_sar(h: list, l: list, pas: float = 0.02, maxim: float = 0.2) -> tuple[list, list]:
    """(SAR, urcare?) pe fiecare zi, Wilder (1978). Pornește în urcare, cu SAR = primul minim. În fiecare zi,
    SAR += AF × (EP − SAR), fără să treacă de minimele (în urcare) sau maximele (în coborâre) ultimelor două zile;
    EP = extremul trendului; AF crește cu `pas` la fiecare extrem nou, până la `maxim`. Când prețul atinge SAR, trendul
    se întoarce: SAR = EP-ul vechi, EP = extremul zilei, AF = `pas`."""
    if not h:
        return [], []
    sar, sus, ep, af = l[0], True, h[0], pas
    rs, ru = [sar], [True]
    for i in range(1, len(h)):
        sar += af * (ep - sar)
        if sus:
            sar = min(sar, l[i - 1], l[i - 2] if i > 1 else l[i - 1])
            if l[i] < sar:
                sus, sar, ep, af = False, ep, l[i], pas
            elif h[i] > ep:
                ep, af = h[i], min(af + pas, maxim)
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i > 1 else h[i - 1])
            if h[i] > sar:
                sus, sar, ep, af = True, ep, h[i], pas
            elif l[i] < ep:
                ep, af = l[i], min(af + pas, maxim)
        rs.append(sar)
        ru.append(sus)
    return rs, ru


SUS, JOS, FARA = "urcare", "coborâre", "fără direcție"


def trend(tr: list, adx_: float | None = None, n: int = 200, inapoi: int = 20) -> str:
    """Regula din capitol: prețul peste MA200 care urcă (față de acum `inapoi` ședințe) = urcare; sub MA200 care
    coboară = coborâre; altfel fără direcție. Cu ADX sub 20, „fără direcție” oricum."""
    m = sma(tr, n)
    if len(tr) < n + inapoi or m[-1] is None or m[-1 - inapoi] is None:
        return FARA
    if adx_ is not None and adx_ < 20:
        return FARA
    if tr[-1] > m[-1] and m[-1] > m[-1 - inapoi]:
        return SUS
    if tr[-1] < m[-1] and m[-1] < m[-1 - inapoi]:
        return JOS
    return FARA


SAPT_MEDIE, SAPT_INAPOI = 40, 4     # săptămâni: cam 200 și cam 20 de ședințe, ca regula pe zile


def trend_saptamanal(zile: list, x: list) -> tuple[str, date, float, float] | None:
    """Regula trendului pe săptămâni (planul tehnic, pasul 4, ideea 4: „a doua fereastră” din cursul Investorhood),
    ca informație, nu semn: pe închiderea ultimei ședințe din fiecare săptămână (ISO; ultima, săptămâna în curs),
    media pe 40 de săptămâni (cam 200 de ședințe) și panta ei față de acum 4 săptămâni (cam 20), fără ADX. Parametrii,
    aleși ca echivalentul regulii pe zile, nu căutați pe istoric. (starea, ziua ultimei bare, valoarea, media); None
    cu mai puțin de 44 de săptămâni."""
    sapt = {}
    for d, v in zip(zile, x):
        sapt[d.isocalendar()[:2]] = (d, v)
    b = [sapt[k] for k in sorted(sapt)]
    if len(b) < SAPT_MEDIE + SAPT_INAPOI:
        return None
    v = [y for _, y in b]
    return trend(v, None, SAPT_MEDIE, SAPT_INAPOI), b[-1][0], v[-1], sma(v, SAPT_MEDIE)[-1]


def ultima_cruce(tr: list, scurt: int = 50, lung: int = 200) -> tuple[int, str] | None:
    """(indicele, „aur” / „moarte”) ultimei încrucișări a mediei pe `scurt` cu cea pe `lung` (crucea de aur: MA50 trece
    peste MA200; crucea morții: sub ea), pe prețul cu dividende, ca regula trendului; None dacă n-a fost niciuna."""
    a, b = sma(tr, scurt), sma(tr, lung)
    for i in range(len(tr) - 1, 0, -1):
        if None in (a[i], b[i], a[i - 1], b[i - 1]):
            return None
        if (a[i] > b[i]) != (a[i - 1] > b[i - 1]):
            return i, "aur" if a[i] > b[i] else "moarte"
    return None


# --- 2. Impulsul ---

def la_sau_inainte(zile: list, zi: date) -> int | None:
    """Indicele ultimei ședințe de la sau dinainte de `zi`."""
    k = sum(d <= zi for d in zile) - 1
    return k if k >= 0 else None


def _luni_inapoi(d: date, luni: int) -> date:
    a, m = divmod(d.month - 1 - luni, 12)
    an, luna = d.year + a, m + 1
    for zi in (d.day, 30, 29, 28):
        try:
            return date(an, luna, zi)
        except ValueError:
            continue


def randament(zile: list, x: list, de_la: date, pana: date) -> float | None:
    """x la ultima ședință de la sau dinainte de `pana` / x la cea de la sau dinainte de `de_la` − 1."""
    a, b = la_sau_inainte(zile, de_la), la_sau_inainte(zile, pana)
    return None if a is None or b is None else x[b] / x[a] - 1


def impuls_12_1(zile: list, tr: list) -> float | None:
    """Prețul de acum o lună / prețul de acum 12 luni − 1, pe randamentul total."""
    azi = zile[-1]
    return randament(zile, tr, _luni_inapoi(azi, 12), _luni_inapoi(azi, 1))


# --- 3. Riscul ---

def volatilitate(x: list, sedinte: int | None = None) -> float:
    """Abaterea standard (de eșantion) a randamentelor zilnice logaritmice × √252, pe ultimele `sedinte`."""
    r = [math.log(x[i] / x[i - 1]) for i in range(1, len(x))]
    return statistics.stdev(r[-sedinte:] if sedinte else r) * math.sqrt(252)


def cadere_maxima(zile: list, x: list) -> tuple[float, date, date]:
    """(cea mai mare cădere de la un vârf la un fund ulterior, ziua vârfului, ziua fundului)."""
    varf, zv, rez = x[0], zile[0], (0.0, zile[0], zile[0])
    for d, v in zip(zile, x):
        if v > varf:
            varf, zv = v, d
        if v / varf - 1 < rez[0]:
            rez = (v / varf - 1, zv, d)
    return rez


def bollinger(c: list, n: int = 20, k: float = 2) -> tuple[float, float, float]:
    """(jos, media, sus) pe ultimele n închideri: media ± k abateri standard (ale populației)."""
    m, s = statistics.mean(c[-n:]), statistics.pstdev(c[-n:])
    return m - k * s, m, m + k * s


def keltner(h: list, l: list, c: list, n: int = 20, k: float = 2, n_atr: int = 10) -> tuple[float, float, float]:
    """(jos, media, sus) la ultima ședință: EMA pe n a închiderilor ± k × ATR pe n_atr (canalele Keltner în forma de azi,
    Linda Raschke; Chester Keltner, 1960, folosea media prețului tipic ± media intervalului zilei, pe 10 zile)."""
    m, a = ema(c, n)[-1], atr(h, l, c, n_atr)[-1]
    return m - k * a, m, m + k * a


def bet_zilnic(cale=BET) -> dict:
    """Ziua → BET, din rapoartele lunare bvb.ro (`bet-indici.json`)."""
    z = json.loads(Path(cale).read_text(encoding="utf-8"))["zile"]
    return {date.fromisoformat(d): float(v[0]) for d, v in z.items() if v[0]}


def bet_la_zi(cale=BET) -> dict:
    """`bet_zilnic`, completat cu zilele mai noi din seria zilnică a indicilor (`indici_bvb.zilnic`, aceleași buletine
    lunare bvb.ro; pe zilele comune, egale la 0,00, proba din 17.11.2026). Pentru analiza pe un titlu; cifrele
    capitolului din Manual rămân pe `bet_zilnic`."""
    b = bet_zilnic(cale)
    z = indici_bvb.zilnic("BET")
    if z:
        b.update({d: v for d, v in zip(*z) if d not in b})
    return b


def beta(zile: list, x: list, indice: dict, de_la: date, pana: date) -> tuple[float, float, int]:
    """(beta, corelația, câte randamente) pe randamentele zilnice logaritmice ale zilelor comune cu indicele, din
    intervalul (de_la, pana]. Beta = covarianța / varianța indicelui."""
    p = {d: v for d, v in zip(zile, x)}
    comune = [d for d in sorted(indice) if d in p and de_la < d <= pana]
    rt = [math.log(p[comune[i]] / p[comune[i - 1]]) for i in range(1, len(comune))]
    ri = [math.log(indice[comune[i]] / indice[comune[i - 1]]) for i in range(1, len(comune))]
    cov = statistics.covariance(rt, ri)
    return cov / statistics.variance(ri), statistics.correlation(rt, ri), len(rt)


# --- 4. Piața din jur ---

_PIATA: dict = {}   # (funcția, dosarul, argumentele) → (semnul dosarului, rezultatul)


def _semn_dosar(dosar) -> tuple:
    """Numele, mtime_ns și mărimea fiecărui CSV: se schimbă când se scrie orice fișier din dosar."""
    return tuple((f.name, s.st_mtime_ns, s.st_size) for f in sorted(Path(dosar).glob("*.csv")) for s in (f.stat(),))


def _pe_piata(functia):
    """Rezultatul pe tot dosarul, ținut minte cât dosarul nu se schimbă (25.11.2026: fișa unei firme recitea toate
    fișierele pieței, ~3,4 s din 7, deși rezultatul nu depinde de firmă). Rezultatele sunt tupluri, imuabile."""
    def invelis(dosar=istoric_actiuni.DOSAR, *argumente, **numite):
        cheie = (functia.__name__, str(Path(dosar).resolve()), argumente, tuple(sorted(numite.items())))
        semn = _semn_dosar(dosar)
        gasit = _PIATA.get(cheie)
        if gasit is None or gasit[0] != semn:
            if len(_PIATA) > 32:
                _PIATA.clear()
            gasit = _PIATA[cheie] = (semn, functia(dosar, *argumente, **numite))
        return gasit[1]
    invelis.__name__, invelis.__doc__, invelis.__wrapped__ = functia.__name__, functia.__doc__, functia
    return invelis


@_pe_piata
def latimea(dosar=istoric_actiuni.DOSAR, pana: date | None = None, n: int = 200) -> tuple[int, int]:
    """(câte titluri sunt peste propria MA200, câte s-au numărat): titlurile din `dosar` cu cel puțin n ședințe până
    la `pana` și cu ultima ședință în ultimele 6 zile dinainte de ea; pe închiderea ajustată (fără dividende)."""
    peste = tot = 0
    for f in sorted(Path(dosar).glob("*.csv")):
        with open(f, newline="", encoding="utf-8") as fis:
            r = [x for x in csv.DictReader(fis) if x.get("inchidere_ajustata")
                 and (pana is None or x["data"] <= pana.isoformat())]
        if len(r) < n:
            continue
        ultima = date.fromisoformat(r[-1]["data"])
        if pana is not None and ultima < pana - timedelta(days=6):
            continue
        a = [float(x["inchidere_ajustata"]) for x in r[-n:]]
        tot += 1
        peste += a[-1] > sum(a) / n
    return peste, tot


@_pe_piata
def avansuri(dosar=istoric_actiuni.DOSAR, pana: date | None = None) -> tuple[date, int, int, int] | None:
    """(ziua, câte au urcat, câte au coborât, câte au rămas la fel) pe ultima ședință a pieței până la `pana` (cea mai
    nouă zi din `dosar`), față de ședința dinainte a fiecărui titlu, pe închiderea ajustată; numai titlurile
    tranzacționate în ziua aceea (*advance–decline*). None fără date."""
    ultime = {}
    for f in sorted(Path(dosar).glob("*.csv")):
        with open(f, newline="", encoding="utf-8") as fis:
            r = [x for x in csv.DictReader(fis) if x.get("inchidere_ajustata")
                 and (pana is None or x["data"] <= pana.isoformat())]
        if len(r) >= 2:
            ultime[f.stem] = (date.fromisoformat(r[-1]["data"]), float(r[-1]["inchidere_ajustata"]),
                              float(r[-2]["inchidere_ajustata"]))
    if not ultime:
        return None
    zi = max(d for d, _, _ in ultime.values())
    azi_ = [(a, b) for d, a, b in ultime.values() if d == zi]
    return zi, sum(a > b for a, b in azi_), sum(a < b for a, b in azi_), sum(a == b for a, b in azi_)


# --- 5. Evenimentele ---

def goluri(zile: list, o: list, c: list, prag: float = 0.03, de_la: date | None = None) -> list:
    """Zilele în care deschiderea / închiderea de ieri − 1 e de cel puțin `prag` în valoare absolută."""
    return [(zile[i], o[i] / c[i - 1] - 1) for i in range(1, len(c))
            if abs(o[i] / c[i - 1] - 1) >= prag and (de_la is None or zile[i] > de_la)]


def rapoarte_publicate(simbol: str) -> list:
    """Zilele publicării rapoartelor anuale și semestriale ale titlului (cele de pe grafic, „R”), din
    `profit_12_luni` și `publicare`, plus zilele din `rezultate_la_zi`, din toate rândurile firmei (data din numele
    PDF-ului bvb.ro, mai exactă: la TGN, semestrul I 2026, 13.08 față de 14.08 în lista „Documente”). Zilele la cel mult 7 zile una de alta sunt
    același raport: rămâne cea mai veche (lista bvb.ro greșește numai spre o zi mai târzie, `publicare`)."""
    from mymoneylab import profit_12_luni, publicare, rezultate_la_zi
    _, sem = profit_12_luni.incarca()
    toate = set(sem.get(simbol, {}).values()) | set(publicare.incarca().get(simbol, {}).values())
    toate |= rezultate_la_zi.zile_publicarii().get(simbol, set())
    rez = []
    for d in sorted(toate):
        if not rez or (d - rez[-1]).days > 7:
            rez.append(d)
    return rez


@dataclass(frozen=True)
class Reactie:
    raport: date            # ziua publicării
    zi: float               # randamentul ședinței de după publicare, cu dividende
    sedinte: int            # câte ședințe s-au scurs de la publicare (cel mult 20)
    dupa: float             # randamentul pe acele ședințe
    bet_dupa: float | None  # BET pe aceleași zile, dacă indicele le acoperă


def reactie_rezultate(zile: list, tr: list, rapoarte: list, bet: dict | None = None, n: int = 20) -> Reactie | None:
    """Reacția la ultimul raport publicat (familia 5; *post-earnings announcement drift*, Bernard și Thomas, 1989):
    de la închiderea din ziua publicării (sau ultima dinainte) la închiderea ședinței următoare, apoi pe cel mult n
    ședințe; alături, BET pe aceleași zile. Raportul de după ultima ședință nu are încă reacție: se ia cel dinainte."""
    for d in sorted((x for x in rapoarte if x < zile[-1]), reverse=True):
        k = next((i for i, x in enumerate(zile) if x > d), None)
        if k is None or k == 0:
            continue
        j = min(k - 1 + n, len(zile) - 1)
        bd = None
        if bet:
            a = max((x for x in bet if x <= zile[k - 1]), default=None)
            if a is not None and a >= zile[k - 1] - timedelta(days=6) and max(bet) >= zile[j]:
                bd = bet[max(x for x in bet if x <= zile[j])] / bet[a] - 1
        return Reactie(d, tr[k] / tr[k - 1] - 1, j - k + 1, tr[j] / tr[k - 1] - 1, bd)
    return None


# --- 6. Nivelurile ---

def extreme_locale(x: list, k: int = 5) -> list:
    """(indice, „vârf” / „fund”): valoarea cea mai mare (sau cea mai mică) dintre cele k din stânga și k din dreapta,
    strict față de stânga, ca un platou să dea un singur punct."""
    rez = []
    for i in range(k, len(x) - k):
        st, dr = x[i - k:i], x[i + 1:i + k + 1]
        if x[i] > max(st) and x[i] >= max(dr):
            rez.append((i, "vârf"))
        elif x[i] < min(st) and x[i] <= min(dr):
            rez.append((i, "fund"))
    return rez


def suport_rezistenta(x: list, k: int = 5, toleranta: float = 0.01, atingeri: int = 2) -> list:
    """Nivelurile atinse de cel puțin `atingeri` extreme locale, la ±`toleranta`: (nivelul = media lor, câte
    atingeri, indicele ultimei), de la cel mai atins. Extremele se grupează în ordinea prețului."""
    puncte = sorted((x[i], i) for i, _ in extreme_locale(x, k))
    grupuri, g = [], []
    for v, i in puncte:
        if g and v > g[0][0] * (1 + 2 * toleranta):
            grupuri.append(g)
            g = []
        g.append((v, i))
    if g:
        grupuri.append(g)
    rez = [(statistics.mean(v for v, _ in g), len(g), max(i for _, i in g)) for g in grupuri if len(g) >= atingeri]
    return sorted(rez, key=lambda r: (-r[1], -r[2]))


def ultima_miscare(zile: list, c: list, sedinte: int = SEDINTE_AN) -> tuple[int, int]:
    """(indicele începutului, al sfârșitului) ultimei mișcări mari: de la extremul pe `sedinte` cel mai recent până la
    extremul opus de după el; dacă extremul e chiar ultima zi, de la extremul opus de dinainte până la el."""
    s = max(0, len(c) - sedinte)
    imax = max(range(s, len(c)), key=lambda i: (c[i], i))
    imin = min(range(s, len(c)), key=lambda i: (c[i], -i))
    e = max(imax, imin)
    dupa = range(e + 1, len(c))
    if not dupa:
        alt = min(range(s, e), key=lambda i: c[i]) if e == imax else max(range(s, e), key=lambda i: c[i])
        return alt, e
    alt = min(dupa, key=lambda i: c[i]) if e == imax else max(dupa, key=lambda i: c[i])
    return e, alt


FIBONACCI = (0.236, 0.382, 0.5, 0.618, 0.786)


def fibonacci(a: float, b: float) -> list:
    """Nivelurile după mișcarea de la a la b, socotite de la b înapoi spre a: b + (a − b) × p."""
    return [b + (a - b) * p for p in FIBONACCI]


def pivot(h: float, l: float, c: float) -> float:
    return (h + l + c) / 3


def profil_volum(c: list, valoare: list, treapta: float = 1.0) -> list:
    """(prețul de jos al treptei, lei tranzacționați), de la treapta cu cei mai mulți bani; fiecare zi intră întreagă
    la treapta închiderii ei."""
    p = {}
    for x, v in zip(c, valoare):
        t = math.floor(x / treapta) * treapta
        p[t] = p.get(t, 0.0) + v
    return sorted(p.items(), key=lambda kv: -kv[1])


# --- 7. Volumul ---

def obv(c: list, valoare: list) -> list:
    """Suma valorilor zilelor de urcare minus a celor de coborâre (zilele neschimbate nu contează)."""
    rez = [0.0]
    for i in range(1, len(c)):
        rez.append(rez[-1] + (valoare[i] if c[i] > c[i - 1] else -valoare[i] if c[i] < c[i - 1] else 0))
    return rez


def mfi(h: list, l: list, c: list, valoare: list, n: int = 14) -> float:
    """Indicele fluxului de bani pe ultimele n ședințe: prețul tipic (maxim + minim + închidere) / 3 × valoarea, adunat
    separat pe zilele cu prețul tipic în urcare și în coborâre; 100 − 100 / (1 + urcări / coborâri)."""
    tp = [(a + b + x) / 3 for a, b, x in zip(h, l, c)]
    sus = sum(tp[i] * valoare[i] for i in range(len(c) - n, len(c)) if tp[i] > tp[i - 1])
    jos = sum(tp[i] * valoare[i] for i in range(len(c) - n, len(c)) if tp[i] < tp[i - 1])
    return 100.0 if not jos else 100 - 100 / (1 + sus / jos)


def capitulari(tr: list, c: list, valoare: list, sub_varf: float = 0.20, zi: float = 0.03, ori: float = 3.0,
               mediana: int = 50) -> list:
    """Indicii zilelor de capitulare, regula din capitol: randamentul total cu cel puțin `sub_varf` sub maximul pe 52 de
    săptămâni (cele `SEDINTE_AN` + 1 ședințe până azi), o zi de cel puțin −`zi` și valoarea de cel puțin `ori` ori
    mediana celor `mediana` ședințe dinainte."""
    rez = []
    for i in range(max(SEDINTE_AN, mediana), len(c)):
        if (tr[i] / max(tr[i - SEDINTE_AN:i + 1]) - 1 <= -sub_varf and c[i] / c[i - 1] - 1 <= -zi
                and valoare[i] >= ori * statistics.median(valoare[i - mediana:i])):
            rez.append(i)
    return rez


# --- 8. Figurile ---

@dataclass(frozen=True)
class Figura:
    nume: str
    puncte: tuple           # indicii extremelor care o fac
    rupta: int | None       # indicele zilei în care prețul a trecut de linia ei, sau None


NUME_FIGURI = {"CU": "cap-umeri", "CUI": "cap-umeri inversat", "DV": "dublu vârf", "DF": "dublu fund",
               "TS": "triunghi (vârf)", "TJ": "triunghi (fund)", "LS": "evantai (vârf)", "LJ": "evantai (fund)",
               "DS": "dreptunghi (vârf)", "DJ": "dreptunghi (fund)"}


def _aproape(a: float, b: float, p: float) -> bool:
    m = (a + b) / 2
    return abs(a - m) <= p * m and abs(b - m) <= p * m


def figuri(c: list, k: int = 5, durata: int = 65, rupere: int = 20) -> list:
    """Figurile lui Lo, Mamaysky și Wang (2000), pe câte cinci extreme locale consecutive, alternante, cuprinse în cel
    mult `durata` ședințe (E1 … E5; „vârf” = E1 maxim local):
    cap-umeri: E3 > E1, E3 > E5, E1 și E5 la ±1,5% de media lor, E2 și E4 la fel; triunghi: E1 > E3 > E5 și E2 < E4;
    evantai: E1 < E3 < E5 și E2 > E4; dreptunghi: vârfurile la ±0,75% de media lor, funduri la fel, cel mai mic vârf
    peste cel mai înalt fund; la fund, toate în oglindă. Dublu vârf: un vârf și cel mai înalt vârf de după el, la ±1,5%
    de media lor, la cel puțin 22 de ședințe distanță, în `durata` × 2; dublu fund, în oglindă.
    Ruperea, în cel mult `rupere` ședințe după ultimul punct: la cap-umeri, închiderea sub media lui E2 și E4 (linia
    gâtului); la dublu vârf, sub fundul dintre vârfuri; în oglindă la fund; la celelalte, None."""
    ex = extreme_locale(c, k)
    alt = [ex[0]] if ex else []
    for e in ex[1:]:                                  # alternanța: din două extreme la fel la rând, cel mai extrem
        if e[1] == alt[-1][1]:
            if (c[e[0]] > c[alt[-1][0]]) == (e[1] == "vârf"):
                alt[-1] = e
        else:
            alt.append(e)
    rez = []

    def rupt(dupa: int, linie: float, jos: bool) -> int | None:
        for j in range(dupa + 1, min(len(c), dupa + rupere + 1)):
            if (c[j] < linie) if jos else (c[j] > linie):
                return j
        return None

    for s in range(len(alt) - 4):
        idx = tuple(i for i, _ in alt[s:s + 5])
        if idx[-1] - idx[0] > durata:
            continue
        e1, e2, e3, e4, e5 = (c[i] for i in idx)
        varf = alt[s][1] == "vârf"
        sg = 1 if varf else -1                        # oglinda: la fund, inegalitățile se întorc
        if sg * e3 > sg * e1 and sg * e3 > sg * e5 and _aproape(e1, e5, 0.015) and _aproape(e2, e4, 0.015):
            rez.append(Figura("CU" if varf else "CUI", idx, rupt(idx[-1], (e2 + e4) / 2, varf)))
        elif sg * e1 > sg * e3 > sg * e5 and sg * e2 < sg * e4:
            rez.append(Figura("TS" if varf else "TJ", idx, None))
        elif sg * e1 < sg * e3 < sg * e5 and sg * e2 > sg * e4:
            rez.append(Figura("LS" if varf else "LJ", idx, None))
        else:
            sus, jos = (e1, e3, e5), (e2, e4)
            if not varf:
                sus, jos = jos, sus
            ms, mj = statistics.mean(sus), statistics.mean(jos)
            if (all(abs(v - ms) <= 0.0075 * ms for v in sus) and all(abs(v - mj) <= 0.0075 * mj for v in jos)
                    and min(sus) > max(jos)):
                rez.append(Figura("DS" if varf else "DJ", idx, None))
    for a in range(len(alt)):
        i, fel = alt[a]
        dupa = [e for e in alt[a + 1:] if e[1] == fel and e[0] - i <= 2 * durata]
        if not dupa:
            continue
        j = (max if fel == "vârf" else min)(dupa, key=lambda e: c[e[0]])[0]
        if j - i >= 22 and _aproape(c[i], c[j], 0.015):
            intre = c[i + 1:j]
            linie = min(intre) if fel == "vârf" else max(intre)
            rez.append(Figura("DV" if fel == "vârf" else "DF", (i, j), rupt(j, linie, fel == "vârf")))
    return sorted(rez, key=lambda f: f.puncte[-1])


@dataclass(frozen=True)
class Lumanare:
    nume: str               # cheia din NUME_LUMANARI
    i: int                  # ultima zi a figurii (la stea, a treia)
    sens: int               # +1 de cumpărare (după coborâre), −1 de vânzare (după urcare)


NUME_LUMANARI = {"CI": "ciocanul", "OS": "omul spânzurat", "IC": "învăluirea de cumpărare",
                 "IV": "învăluirea de vânzare", "SD": "steaua dimineții", "SS": "steaua serii"}


def lumanari(o: list, h: list, l: list, c: list, medie: int = 10, corpuri: int = 20) -> list[Lumanare]:
    """Lumânările japoneze cu nume, după regulile din propunerea validată de autor pe 17.11.2026
    (un document de lucru privat). Coborâre înainte = închiderea zilei de dinainte sub media ei pe
    `medie` ședințe; urcare = peste. Corpul = |închiderea − deschiderea|; umbrele = ce iese din corp până la maxim și minim.
    Ciocanul: după coborâre, umbra de jos ≥ 2 × corpul, umbra de sus ≤ 10% din intervalul zilei, corpul nenul; omul
    spânzurat, aceeași formă după urcare. Învăluirea de cumpărare: după coborâre, ieri roșie, azi verde, corpul de azi
    mai mare, deschiderea la sau sub închiderea de ieri, închiderea la sau peste deschiderea de ieri; de vânzare, în
    oglindă. Steaua dimineții, pe trei zile a, m, i, după coborâre (ziua dinaintea lui a): a roșie, cu corpul cel puțin
    cât mediana corpurilor celor `corpuri` ședințe de dinainte; m cu corpul ≤ 30% din al lui a, cu tot corpul la sau sub
    închiderea lui a; i verde, cu închiderea peste mijlocul corpului lui a; steaua serii, în oglindă. „La sau sub”, nu
    gol între zile: pe BVB deschiderea e des chiar închiderea de ieri (TGN: 664 din 2.491 de ședințe)."""
    e = 1e-9                                          # „la sau sub”: egalitatea, fără zgomotul virgulei mobile
    m = sma(c, medie)
    corp = [abs(c[i] - o[i]) for i in range(len(c))]
    fel = [(c[i] > o[i]) - (c[i] < o[i]) for i in range(len(c))]

    def directia(j):                                   # +1 urcare, −1 coborâre, 0 necunoscut, înaintea zilei j + 1
        if j < 0 or m[j] is None:
            return 0
        return (c[j] > m[j]) - (c[j] < m[j])

    rez = []
    for i in range(1, len(c)):
        inainte = directia(i - 1)
        r = h[i] - l[i]
        if inainte and r > 0 and corp[i] > 0 and min(o[i], c[i]) - l[i] >= 2 * corp[i] - e                 and h[i] - max(o[i], c[i]) <= 0.1 * r + e:
            rez.append(Lumanare("CI" if inainte < 0 else "OS", i, -inainte))
        if inainte < 0 and fel[i - 1] < 0 < fel[i] and o[i] <= c[i - 1] + e and c[i] >= o[i - 1] - e and corp[i] > corp[i - 1]:
            rez.append(Lumanare("IC", i, 1))
        if inainte > 0 and fel[i - 1] > 0 > fel[i] and o[i] >= c[i - 1] - e and c[i] <= o[i - 1] + e and corp[i] > corp[i - 1]:
            rez.append(Lumanare("IV", i, -1))
        a, k = i - 2, i - 1
        if a - corpuri < 0:
            continue
        inainte = directia(a - 1)
        med = statistics.median(corp[a - corpuri:a])
        if not inainte or med <= 0 or corp[a] < med - e or corp[k] > 0.3 * corp[a] + e:
            continue
        mijloc = (o[a] + c[a]) / 2
        if inainte < 0 and fel[a] < 0 < fel[i] and max(o[k], c[k]) <= c[a] + e and c[i] >= mijloc - e:
            rez.append(Lumanare("SD", i, 1))
        if inainte > 0 and fel[a] > 0 > fel[i] and min(o[k], c[k]) >= c[a] - e and c[i] <= mijloc + e:
            rez.append(Lumanare("SS", i, -1))
    return rez


# --- 9. Oscilatorii ---

def rsi(c: list, n: int = 14) -> list:
    """RSI, Wilder: 100 − 100 / (1 + media urcărilor / media coborârilor), netezite pe n; 100 fără coborâri."""
    sus = [None] + [max(c[i] - c[i - 1], 0) for i in range(1, len(c))]
    jos = [None] + [max(c[i - 1] - c[i], 0) for i in range(1, len(c))]
    ms, mj = _wilder(sus, n, 1), _wilder(jos, n, 1)
    return [None if a is None else 100.0 if b == 0 else 100 - 100 / (1 + a / b) for a, b in zip(ms, mj)]


def divergenta_rsi(c: list, rs: list | None = None, k: int = 5, fereastra: int = 60) -> tuple[str, int, int] | None:
    """(„de coborâre” / „de urcare”, indicele extremului vechi, al celui nou): divergența dintre preț și RSI pe ultimele
    două vârfuri (sau funduri) locale din ultimele `fereastra` ședințe: prețul face un vârf mai sus, RSI unul mai jos
    (puterea urcării scade: „de coborâre”); prețul, un fund mai jos, RSI unul mai sus („de urcare”). Dintre cele două,
    perechea cea mai nouă; None dacă nu e niciuna."""
    rs = rs if rs is not None else rsi(c)
    ex = [(i, f) for i, f in extreme_locale(c, k) if i >= len(c) - fereastra and rs[i] is not None]
    gasite = []
    for fel, mai, nume in (("vârf", lambda a, b: a > b, "de coborâre"), ("fund", lambda a, b: a < b, "de urcare")):
        e = [i for i, f in ex if f == fel]
        if len(e) >= 2:
            i, j = e[-2], e[-1]
            if mai(c[j], c[i]) and mai(rs[i], rs[j]):
                gasite.append((nume, i, j))
    return max(gasite, key=lambda g: g[2]) if gasite else None


def stocastic_serie(h: list, l: list, c: list, n: int = 14, d: int = 3) -> tuple[list, list]:
    """(%K, %D) pe fiecare zi: %K = (închiderea − minimul pe n) / (maximul pe n − minimul pe n) × 100 (50 când
    maximul = minimul); %D = media ultimelor d valori %K; None cât istoricul e prea scurt."""
    ks = [None] * len(c)
    for i in range(n - 1, len(c)):
        lo, hi = min(l[i - n + 1:i + 1]), max(h[i - n + 1:i + 1])
        ks[i] = (c[i] - lo) / (hi - lo) * 100 if hi > lo else 50.0
    ds = [None if i < n + d - 2 else statistics.mean(ks[i - d + 1:i + 1]) for i in range(len(c))]
    return ks, ds


def stocastic(h: list, l: list, c: list, n: int = 14, d: int = 3) -> tuple[float, float]:
    """(%K, %D) la ultima ședință (`stocastic_serie`)."""
    ks, ds = stocastic_serie(h, l, c, n, d)
    return ks[-1], ds[-1]


def cci(h: list, l: list, c: list, n: int = 20) -> float:
    """(prețul tipic − media lui pe n) / (0,015 × abaterea medie absolută de la medie)."""
    tp = [(a + b + x) / 3 for a, b, x in zip(h[-n:], l[-n:], c[-n:])]
    m = statistics.mean(tp)
    return (tp[-1] - m) / (0.015 * statistics.mean(abs(x - m) for x in tp))


# --- Pentru graficul paginii companiei (`grafic_tehnic`) ---

ZI, SAPTAMANA, LUNA = "Z", "S", "L"


def agrega(s: Serie, fel: str) -> Serie:
    """Barele săptămânale (`SAPTAMANA`, după săptămâna ISO) sau lunare (`LUNA`) din ședințe: deschiderea primei zile,
    maximul și minimul lor, închiderea și randamentul total ale ultimei, valoarea adunată; ziua barei = ultima ședință.
    `ZI`: seria neschimbată."""
    if fel == ZI:
        return s
    cheie = (lambda d: d.isocalendar()[:2]) if fel == SAPTAMANA else (lambda d: (d.year, d.month))
    grupuri = []
    for i, d in enumerate(s.zile):
        if grupuri and cheie(s.zile[grupuri[-1][0]]) == cheie(d):
            grupuri[-1].append(i)
        else:
            grupuri.append([i])
    return Serie(s.simbol, [s.zile[g[-1]] for g in grupuri], [s.o[g[0]] for g in grupuri],
                 [max(s.h[i] for i in g) for g in grupuri], [min(s.l[i] for i in g) for g in grupuri],
                 [s.c[g[-1]] for g in grupuri], [s.tr[g[-1]] for g in grupuri],
                 [sum(s.valoare[i] for i in g) for g in grupuri])


def bollinger_serie(c: list, n: int = 20, k: float = 2) -> tuple[list, list, list]:
    """`bollinger` pe fiecare zi: (jos, media, sus), None în primele n − 1."""
    jos, med, sus = [None] * len(c), [None] * len(c), [None] * len(c)
    for i in range(n - 1, len(c)):
        m, s = statistics.mean(c[i - n + 1:i + 1]), statistics.pstdev(c[i - n + 1:i + 1])
        jos[i], med[i], sus[i] = m - k * s, m, m + k * s
    return jos, med, sus


def ichimoku(h: list, l: list, scurt: int = 9, mediu: int = 26, lung: int = 52) -> tuple[list, list, list, list]:
    """(linia de conversie, linia de bază, marginea A, marginea B a norului), Hosoda: mijlocul dintre maximul și
    minimul pe `scurt` (conversia) și pe `mediu` (baza) ședințe; A = media lor, B = mijlocul pe `lung`, amândouă
    desenate cu `mediu` ședințe mai târziu, deci în ziua i vin din ziua i − `mediu`. None cât istoricul e scurt.
    Linia întârziată (închiderea mutată înapoi) nu intră: e închiderea însăși, desenată mai devreme."""
    def mijloc(i, n):
        return None if i < n - 1 else (max(h[i - n + 1:i + 1]) + min(l[i - n + 1:i + 1])) / 2
    conv = [mijloc(i, scurt) for i in range(len(h))]
    baza = [mijloc(i, mediu) for i in range(len(h))]
    a = [None if i < mediu or conv[i - mediu] is None or baza[i - mediu] is None
         else (conv[i - mediu] + baza[i - mediu]) / 2 for i in range(len(h))]
    b = [None if i < mediu else mijloc(i - mediu, lung) for i in range(len(h))]
    return conv, baza, a, b


@dataclass(frozen=True)
class LinieTrend:
    fel: str                # SUS (prin funduri) sau JOS (prin vârfuri)
    a: int                  # indicele primului punct
    b: int                  # al celui de-al doilea
    panta: float            # pe ședință
    rupta: int | None       # prima închidere de după b de partea cealaltă a liniei, sau None

    def la(self, c: list, i: int) -> float:
        return c[self.a] + self.panta * (i - self.a)


def linii_trend(c: list, de_la: int = 0, k: int = 5) -> list[LinieTrend]:
    """Liniile de trend din capitol („unesc funduri, în urcare, sau vârfuri, în coborâre”), după o regulă fixă: prin
    ultimele două funduri locale (`extreme_locale`, k) de la `de_la` încoace, când al doilea e mai sus, și prin ultimele
    două vârfuri, când al doilea e mai jos; ruptă = prima închidere de după al doilea punct sub linia în urcare (peste
    cea în coborâre)."""
    ex = [(i, f) for i, f in extreme_locale(c, k) if i >= de_la]
    rez = []
    for fel, tip, merge in ((SUS, "fund", lambda x, y: y > x), (JOS, "vârf", lambda x, y: y < x)):
        p = [i for i, f in ex if f == tip]
        if len(p) >= 2 and merge(c[p[-2]], c[p[-1]]):
            a, b = p[-2], p[-1]
            panta = (c[b] - c[a]) / (b - a)
            rupta = next((j for j in range(b + 1, len(c))
                          if (c[j] < c[a] + panta * (j - a)) == (fel == SUS)), None)
            rez.append(LinieTrend(fel, a, b, panta, rupta))
    return rez


def prag_iesire(h: list, l: list, c: list, ori: float = 2, k: int = 5) -> tuple[float, int, float] | None:
    """Pragul de ieșire din capitol („sub fundul recent cu 2–3 ATR”), cu 2: (pragul = închiderea ultimului fund local −
    `ori` × ATR-ul de azi, indicele fundului, ATR-ul); None fără fund sau fără ATR."""
    funduri = [i for i, f in extreme_locale(c, k) if f == "fund"]
    a = atr(h, l, c)[-1] if c else None
    if not funduri or a is None:
        return None
    return c[funduri[-1]] - ori * a, funduri[-1], a


# --- Analiza pe un titlu: ce a urmat după fiecare semn (propunerea validată de autor, 17.11.2026:
#     un document de lucru privat) ---

ORIZONTURI = (20, 60)       # ședințe după semn
DE_LA = SEDINTE_AN          # reperul și stările încep după un an de istoric (MA200 și 52S au nevoie de el)


@dataclass(frozen=True)
class Urmare:
    n: int                  # cazurile cu orizontul întreg în istoric
    urcate: int             # în câte prețul cu dividende a fost mai sus după orizont
    mediana: float | None   # randamentul median, cu dividende

    @property
    def procent(self) -> float | None:
        return self.urcate / self.n if self.n else None


def ce_a_urmat(tr: list, indici, orizont: int) -> Urmare:
    """Pe zilele `indici` (semnul se știe la închiderea lor): tr[i + orizont] / tr[i] − 1; numai zilele cu orizontul
    întreg în istoric. Zile la rând cu același semn intră fiecare: cazurile se suprapun, nu sunt independente."""
    r = [tr[i + orizont] / tr[i] - 1 for i in indici if i + orizont < len(tr)]
    return Urmare(len(r), sum(x > 0 for x in r), statistics.median(r) if r else None)


def reper(tr: list, orizont: int) -> Urmare:
    """Ce a urmat după o zi oarecare: toate zilele de la `DE_LA`."""
    return ce_a_urmat(tr, range(DE_LA, len(tr)), orizont)


def trend_serie(tr: list, adx_: list, n: int = 200, inapoi: int = 20) -> list:
    """`trend` pe fiecare zi, cu aceeași regulă (MA200 calculată o singură dată)."""
    m = sma(tr, n)
    rez = []
    for i in range(len(tr)):
        if i + 1 < n + inapoi or m[i] is None or m[i - inapoi] is None or (adx_[i] is not None and adx_[i] < 20):
            rez.append(FARA)
        elif tr[i] > m[i] and m[i] > m[i - inapoi]:
            rez.append(SUS)
        elif tr[i] < m[i] and m[i] < m[i - inapoi]:
            rez.append(JOS)
        else:
            rez.append(FARA)
    return rez


def impuls_serie(zile: list, tr: list) -> list:
    """`impuls_12_1` pe fiecare zi; None până există 12 luni în urmă."""
    import bisect
    rez = []
    for i, d in enumerate(zile):
        a = bisect.bisect_right(zile, _luni_inapoi(d, 12)) - 1
        b = bisect.bisect_right(zile, _luni_inapoi(d, 1)) - 1
        rez.append(tr[b] / tr[a] - 1 if a >= 0 and zile[0] <= _luni_inapoi(d, 12) else None)
    return rez


def mfi_serie(h: list, l: list, c: list, valoare: list, n: int = 14) -> list:
    """`mfi` pe fiecare zi; None în primele n."""
    tp = [(a + b + x) / 3 for a, b, x in zip(h, l, c)]
    rez = [None] * len(c)
    for i in range(n, len(c)):
        sus = sum(tp[j] * valoare[j] for j in range(i - n + 1, i + 1) if tp[j] > tp[j - 1])
        jos = sum(tp[j] * valoare[j] for j in range(i - n + 1, i + 1) if tp[j] < tp[j - 1])
        rez[i] = 100.0 if not jos else 100 - 100 / (1 + sus / jos)
    return rez


def sub_varf_serie(tr: list) -> list:
    """Cât e randamentul total sub maximul lui pe 52 de săptămâni (`SEDINTE_AN` + 1 ședințe), pe fiecare zi."""
    return [tr[i] / max(tr[max(0, i - SEDINTE_AN):i + 1]) - 1 for i in range(len(tr))]


def bet_stare(bet: dict, n: int = 200, inapoi: int = 20) -> dict:
    """Ziua → starea BET (`SUS`, `JOS`, `FARA`), cu regula trendului, fără ADX (BET n-are minim și maxim zilnic aici)."""
    zile = sorted(bet)
    v = [bet[d] for d in zile]
    return dict(zip(zile, trend_serie(v, [None] * len(v), n, inapoi)))


def cincimea(x: list, i: int) -> tuple[float, float]:
    """(marginea de jos, de sus) a cincimii din istoricul lui x (fără None) în care cade x[i]."""
    v = sorted(a for a in x if a is not None)
    q = [v[min(len(v) - 1, int(len(v) * k / 5))] for k in range(1, 5)]
    margini = [-math.inf] + q + [math.inf]
    k = next(j for j in range(5) if x[i] < margini[j + 1] or j == 4)
    return margini[k], margini[k + 1]


@dataclass(frozen=True)
class Semn:
    familie: int
    ce: str                 # situația, în cuvinte
    indici: list            # zilele cu semnul
    urmari: dict            # orizontul → Urmare


def _semn(familie: int, ce: str, indici, tr: list) -> Semn:
    indici = list(indici)
    return Semn(familie, ce, indici, {k: ce_a_urmat(tr, indici, k) for k in ORIZONTURI})


def _stare(t: str) -> str:
    """„în urcare”, „în coborâre”, „fără direcție”: starea spusă în cuvinte, în textul semnelor."""
    return t if t == FARA else f"în {t}"


def semne_azi(s: Serie, bet: dict | None = None) -> list[Semn]:
    """Pentru familiile 1, 2, 3, 4, 7 și 9: zilele din istoric (de la `DE_LA`) în aceeași situație ca ultima ședință,
    după regula scrisă în `ce`; pentru 5: golurile în jos și în sus. Fiecare, cu ce a urmat (`ce_a_urmat`)."""
    z, c, tr = s.zile, s.c, s.tr
    ultim = len(c) - 1
    toate = range(DE_LA, len(c))
    _, _, adx_ = dmi(s.h, s.l, c)
    ts = trend_serie(tr, adx_)
    rez = [_semn(1, f"trendul {_stare(ts[-1])}, ca azi", (i for i in toate if ts[i] == ts[-1]), tr)]
    im = impuls_serie(z, tr)
    if im[-1] is not None:
        a, b = cincimea(im, ultim)
        cat = (f"între {_p(a)} și {_p(b)}" if math.isfinite(a) and math.isfinite(b) else
               f"peste {_p(a)}" if math.isfinite(a) else f"sub {_p(b)}")
        rez.append(_semn(2, f"impulsul 12−1 {cat}, cincimea istoriei în care e azi ({_p(im[-1])})",
                         (i for i in toate if im[i] is not None and a <= im[i] < b), tr))
    sv = sub_varf_serie(tr)
    jos = math.floor(sv[-1] * 10) / 10
    rez.append(_semn(3, f"între {_p(jos, 0)} și {_p(jos + 0.1, 0)} sub maximul pe 52 de săptămâni, cu dividende "
                        f"(azi {_p(sv[-1])})", (i for i in toate if jos <= sv[i] < jos + 0.1), tr))
    if bet:
        st = bet_stare(bet)
        zb = sorted(st)
        ub = zb[-1]
        rez.append(_semn(4, f"BET {_stare(st[ub])}, ca la ultima zi cu BET ({_d(ub)})",
                         (i for i in toate if z[i] <= ub and st.get(z[i]) == st[ub]), tr))
    g = [(i, s.o[i] / c[i - 1] - 1) for i in range(max(1, DE_LA), len(c)) if abs(s.o[i] / c[i - 1] - 1) >= 0.03]
    rez += [_semn(5, "un gol de deschidere în jos, de cel puțin 3%", (i for i, x in g if x < 0), tr),
            _semn(5, "un gol de deschidere în sus, de cel puțin 3%", (i for i, x in g if x > 0), tr)]
    mf = mfi_serie(s.h, s.l, c, s.valoare)
    if mf[-1] is not None and mf[-1] < 30:
        rez.append(_semn(7, f"MFI sub 30 (azi {_n(mf[-1], 0)})", (i for i in toate if mf[i] is not None and mf[i] < 30), tr))
    elif mf[-1] is not None and mf[-1] > 70:
        rez.append(_semn(7, f"MFI peste 70 (azi {_n(mf[-1], 0)})", (i for i in toate if mf[i] is not None and mf[i] > 70), tr))
    rez.append(_semn(7, "o capitulare (regula din capitol)", (i for i in capitulari(tr, c, s.valoare) if i >= DE_LA), tr))
    ks, _ = stocastic_serie(s.h, s.l, c)
    rs = rsi(c)
    if ks[-1] is not None and ks[-1] < 20:
        rez.append(_semn(9, f"stocasticul %K sub 20 (azi {_n(ks[-1], 1)})",
                         (i for i in toate if ks[i] is not None and ks[i] < 20), tr))
    if rs[-1] is not None and not 30 <= rs[-1] <= 70:
        prag = "sub 30" if rs[-1] < 30 else "peste 70"
        rez.append(_semn(9, f"RSI {prag} (azi {_n(rs[-1], 1)})",
                         (i for i in toate if rs[i] is not None and ((rs[i] < 30) if rs[-1] < 30 else (rs[i] > 70))), tr))
    return rez


def semne_figuri(s: Serie, k: int = 5) -> list[Semn]:
    """Familia 8, pe tot istoricul: fiecare fel de figură și de lumânare cu nume. Ziua de la care se măsoară: la figuri,
    ultimul punct + `k` (un extrem local se vede abia după k ședințe) sau ruptura, dacă e mai târziu; la lumânări, ziua
    lor. Descriere, nu semnal."""
    tr = s.tr
    rez = []
    fg = figuri(s.c, k)
    for cheie, nume in NUME_FIGURI.items():
        zile = sorted({max(f.puncte[-1] + k, f.rupta or 0) for f in fg if f.nume == cheie})
        if zile:
            rez.append(_semn(8, nume, zile, tr))
    lm = lumanari(s.o, s.h, s.l, s.c)
    for cheie, nume in NUME_LUMANARI.items():
        zile = [x.i for x in lm if x.nume == cheie]
        if zile:
            rez.append(_semn(8, nume, zile, tr))
    return rez


@dataclass(frozen=True)
class RandAzi:
    familie: int
    titlu: str
    cifre: str
    semn: str               # „+”, „0”, „−” sau „—” (familia nu dă direcție: descrie riscul, nivelurile, evenimentele)


TITLURI = {1: "Trendul", 2: "Impulsul și puterea față de piață", 3: "Riscul", 4: "Piața din jur",
           5: "Evenimentele", 6: "Nivelurile", 7: "Volumul", 8: "Figurile și lumânările", 9: "Oscilatorii"}


def azi(s: Serie, bet: dict | None = None, rapoarte: list | None = None) -> list[RandAzi]:
    """Tabelul de azi, un rând pe familie, cu semnul după o regulă scrisă (exercițiu, netestat; punctele vin la scorul
    tehnic): 1 urcare +, coborâre −, fără direcție 0; 2 impulsul 12−1 peste zero +, sub −; 4 starea BET, ca la 1;
    7 OBV pe 50 de ședințe în urcare +, în coborâre −; 9 RSI sub 30 +, peste 70 −, altfel 0; 3, 5, 6 și 8: „—”."""
    z, c, tr = s.zile, s.c, s.tr
    _, _, adx_ = dmi(s.h, s.l, c)
    t = trend(tr, adx_[-1])
    m200 = sma(c, 200)[-1]
    im = impuls_12_1(z, tr)
    r3 = randament(z, tr, _luni_inapoi(z[-1], 3), z[-1])
    a_ = atr(s.h, s.l, c)[-1]
    pi = prag_iesire(s.h, s.l, c)
    an = z[-1] - timedelta(days=365)
    y = [i for i, d in enumerate(z) if d > an]
    sr = suport_rezistenta([c[i] for i in y])
    sub = max((v for v, _, _ in sr if v < c[-1]), default=None)
    peste = min((v for v, _, _ in sr if v > c[-1]), default=None)
    ob = obv(c, s.valoare)
    rs = rsi(c)[-1]
    ks, _ = stocastic(s.h, s.l, c)
    fg = [f for f in figuri(c) if z[f.puncte[-1]] > an]
    lm = [x for x in lumanari(s.o, s.h, s.l, c) if x.i >= len(c) - 20]
    g = goluri(z, s.o, c, de_la=an)
    rez = [RandAzi(1, TITLURI[1], f"{_stare(t)}; {_n(c[-1])} față de MA200 (media închiderilor pe 200 de ședințe) {_n(m200)} "
                                  f"({_p(c[-1] / m200 - 1)}); ADX (cât de puternic e trendul; sub 20, slab) {_n(adx_[-1], 1)}; "
                                  + _text_cruce(z, tr) + _text_saptamanal(z, tr), {SUS: "+", JOS: "−"}.get(t, "0")),
           RandAzi(2, TITLURI[2], f"12−1 (randamentul de acum 12 luni până acum o lună) {_p(im)}; 3 luni {_p(r3)}, cu "
                                  "dividende", "+" if im > 0 else "−"),
           RandAzi(3, TITLURI[3], f"volatilitatea pe un an {_p(volatilitate(c, len(y) - 1))[1:]}; ATR (cât se mișcă prețul de obicei "
                                  f"într-o zi) {_n(a_)} lei ({_p(a_ / c[-1])[1:]})" + (f"; pragul de ieșire (fundul recent − 2 × ATR) {_n(pi[0])}" if pi else ""), "—")]
    if bet:
        st = bet_stare(bet)
        ub = max(st)
        rez.append(RandAzi(4, TITLURI[4], f"BET (indicele celor mai mari firme de la bursă): {_stare(st[ub])}, la {_d(ub)}",
                           {SUS: "+", JOS: "−"}.get(st[ub], "0")))
    rez += [RandAzi(5, TITLURI[5], f"goluri de deschidere ≥ 3% în ultimul an: {len(g)}"
                    + ("; " + _text_reactie(reactie_rezultate(z, tr, rapoarte, bet)) if rapoarte is not None else ""), "—"),
            RandAzi(6, TITLURI[6], "suportul cel mai apropiat " + (_n(sub) if sub else "—") + ", rezistența "
                    + (_n(peste) if peste else "—") + f"; 52S (ultimele 52 de săptămâni) pe închideri {_n(min(c[i] for i in y))} – "
                    f"{_n(max(c[i] for i in y))}", "—"),
            RandAzi(7, TITLURI[7], f"OBV (banii din zilele de urcare minus cei din zilele de coborâre) pe 50 de ședințe "
                    f"{_n((ob[-1] - ob[-51]) / 1e6, 1)} mil. lei; MFI (presiunea banilor pe 14 ședințe, 0–100; sub 20, "
                    f"vândut prea mult) {_n(mfi(s.h, s.l, c, s.valoare), 0)}", "+" if ob[-1] > ob[-51] else "−" if ob[-1] < ob[-51] else "0"),
            RandAzi(8, TITLURI[8], (f"ultima figură: {NUME_FIGURI[fg[-1].nume]}, încheiată pe {_d(z[fg[-1].puncte[-1]])}"
                                    if fg else "nicio figură în ultimul an") + "; lumânări cu nume în ultimele 20 de "
                    f"ședințe: {len(lm)}" + (" (" + ", ".join(f"{NUME_LUMANARI[x.nume]} {_d(z[x.i])}" for x in lm) + ")"
                                            if lm else ""), "—"),
            RandAzi(9, TITLURI[9], f"RSI (cât de repede a urcat sau a coborât prețul pe 14 ședințe, 0–100) {_n(rs, 1)}; "
                    f"stocasticul %K (unde e închiderea în intervalul ultimelor 14 ședințe, 0–100) {_n(ks, 1)}; "
                    + _text_divergenta(z, c),
                    "+" if rs < 30 else "−" if rs > 70 else "0")]
    return rez


def schimbare(x: float | None, z: int = 1) -> str:
    """Un randament spus în cuvinte, ca să nu se citească drept frecvență (observația 2 a autorului, 17.11.2026):
    „creștere de 1,6%”, „scădere de 0,3%”, „nicio schimbare”."""
    if x is None:
        return "—"
    v = _p(abs(x), z)[1:]
    return "nicio schimbare" if v == _p(0, z)[1:] else ("creștere de " if x > 0 else "scădere de ") + v


def din_100(w: "Urmare") -> str:
    """Frecvența ca număr de cazuri (observația 2): „în 62 din 100 de cazuri”; nu „62%”, care se citește creștere."""
    return f"în {round(w.procent * 100)} din 100 de cazuri" if w.n else "fără cazuri"


def text_urmari(semne: list[Semn], tr: list) -> list[str]:
    """Rândurile „ce a urmat”, cu reperul alături: frecvența în cazuri, randamentul median în cuvinte."""
    rp = {k: reper(tr, k) for k in ORIZONTURI}
    out = ["reperul, orice zi de la a " + str(DE_LA + 1) + "-a ședință: " + "; ".join(
        f"după {k} de ședințe, prețul era mai sus {din_100(rp[k])} ({rp[k].urcate} din {rp[k].n}), mediana: "
        f"{schimbare(rp[k].mediana)}" for k in ORIZONTURI)]
    for x in semne:
        u = [x.urmari[k] for k in ORIZONTURI]
        out.append(f"{x.familie}. {x.ce}: {len(x.indici)} zile; " + "; ".join(
            f"după {k} de ședințe, " + (f"mai sus în {w.urcate} din {w.n} cazuri ({din_100(w)[3:]}), mediana: "
                                     f"{schimbare(w.mediana)}" if w.n else "fără orizont întreg")
            for k, w in zip(ORIZONTURI, u)))
    return out


# --- Cifrele capitolului pe un titlu ---

def _p(x: float, z: int = 1) -> str:
    return f"{x * 100:+.{z}f}%".replace(".", ",").replace("-", "−")


def _n(x: float, z: int = 2) -> str:
    return f"{x:,.{z}f}".replace(",", " ").replace(".", ",").replace(" ", ".").replace("-", "−")


def _d(d: date) -> str:
    return f"{d.day}.{d.month:02d}.{d.year}"


def _text_cruce(z: list, tr: list) -> str:
    cr = ultima_cruce(tr)
    if not cr:
        return "nicio încrucișare a mediilor pe 50 și 200 de ședințe în istoric"
    return (f"ultima încrucișare a mediilor pe 50 și 200 de ședințe, cu dividende: "
            f"{'crucea de aur (MA50 peste MA200)' if cr[1] == 'aur' else 'crucea morții (MA50 sub MA200)'}, pe {_d(z[cr[0]])}")


def _text_saptamanal(z: list, tr: list) -> str:
    """Trendul pe săptămâni, lângă cel pe zile, ca informație: semnul rândului rămâne cel pe zile."""
    w = trend_saptamanal(z, tr)
    if not w:
        return ""
    return (f"; pe săptămâni (informație, nu semn: media pe 40 de săptămâni, cam 200 de ședințe), "
            f"{w[0] if w[0] == FARA else 'în ' + w[0]}, cu prețul cu dividende {_p(w[2] / w[3] - 1)} față de medie")


def _text_reactie(r: "Reactie | None") -> str:
    if r is None:
        return "reacția la rezultate: niciun raport publicat în date"
    return (f"reacția la raportul din {_d(r.raport)}: ședința de după {_p(r.zi)}; pe {'o ședință' if r.sedinte == 1 else f"{r.sedinte} {'de ' if r.sedinte >= 20 else ''}ședințe"} {_p(r.dupa)}"
            + (f", BET {_p(r.bet_dupa)}" if r.bet_dupa is not None else ", BET nu acoperă zilele"))


def _text_divergenta(z: list, c: list) -> str:
    dv = divergenta_rsi(c)
    if not dv:
        return "divergența RSI: niciuna pe ultimele două vârfuri sau funduri din ultimele 60 de ședințe"
    ce = "vârf mai sus, RSI mai jos" if dv[0] == "de coborâre" else "fund mai jos, RSI mai sus"
    return f"divergența RSI {dv[0]}: {_d(z[dv[1]])} → {_d(z[dv[2]])} (prețul face {ce})"


def raport(s: Serie, bet: dict | None = None, dosar=istoric_actiuni.DOSAR, rapoarte: list | None = None) -> list[str]:
    """Cifrele fiecărei familii din capitol, pe ultima ședință a seriei (`Serie.pana` o taie); `rapoarte`: zilele
    publicării rezultatelor (familia 5, reacția la ultimul)."""
    z, c, tr = s.zile, s.c, s.tr
    azi, an = z[-1], z[-1] - timedelta(days=365)
    y = [i for i, d in enumerate(z) if d > an]
    m50, m200 = sma(c, 50)[-1], sma(c, 200)[-1]
    mt = sma(tr, 200)
    pdi, ndi, adx = dmi(s.h, s.l, c)
    sar, sus = parabolic_sar(s.h, s.l)
    intoarceri = sum(sus[i] != sus[i - 1] for i in y if i > 0)
    ultima_int = max(i for i in range(1, len(sus)) if sus[i] != sus[i - 1])
    mc, sg = macd(c)
    a_ = atr(s.h, s.l, c)[-1]
    bj, bm, bs = bollinger(c)
    cm, cv, cf = cadere_maxima(z, tr)
    cm0, cv0, cf0 = cadere_maxima(z, c)
    out = [f"{s.simbol}, ședința din {_d(azi)}: închiderea {_n(c[-1])}",
           "1. Trendul: " + trend(tr, adx[-1])
           + f"; cu dividende, față de MA200 {_p(tr[-1] / mt[-1] - 1)}, MA200 față de acum 20 de ședințe "
           f"{_p(mt[-1] / mt[-21] - 1)}; pe ecran MA50 {_n(m50)}, MA200 {_n(m200)} ({_p(c[-1] / m200 - 1)})",
           f"   MACD {_n(mc[-1])}, semnal {_n(sg[-1])}; ADX {_n(adx[-1], 1)}, +DI {_n(pdi[-1], 1)}, −DI {_n(ndi[-1], 1)}",
           f"   Parabolic SAR {_n(sar[-1])}, {'sub preț (urcare)' if sus[-1] else 'peste preț (coborâre)'}, din "
           f"{_d(z[ultima_int])}; întoarceri în ultimul an: {intoarceri}",
           "   " + _text_cruce(z, tr)]
    r12 = randament(z, tr, _luni_inapoi(azi, 12), azi)
    out.append(f"2. Impulsul, cu dividende: 12−1 {_p(impuls_12_1(z, tr))}; 12 luni {_p(r12)}; 6 luni "
               f"{_p(randament(z, tr, _luni_inapoi(azi, 6), azi))}; 3 luni {_p(randament(z, tr, _luni_inapoi(azi, 3), azi))}")
    if bet:
        ub = max(d for d in bet if d <= azi)
        out.append(f"   față de BET, fără dividende, 12 luni la {_d(ub)}: {s.simbol} "
                   f"{_p(randament(z, c, _luni_inapoi(ub, 12), ub))}, BET "
                   f"{_p(bet[ub] / bet[max(d for d in bet if d <= _luni_inapoi(ub, 12))] - 1)}")
    out += [f"3. Riscul: volatilitatea {_p(volatilitate(c, len(y) - 1))[1:]} pe un an, {_p(volatilitate(c))[1:]} pe tot "
            f"istoricul ({_d(z[0])} – {_d(azi)}); ATR {_n(a_)} ({_p(a_ / c[-1])[1:]}); Bollinger {_n(bj)} – {_n(bs)} "
            f"(lățime {_p((bs - bj) / bm)[1:]}); Keltner {' – '.join(_n(v) for v in keltner(s.h, s.l, c)[::2])}",
            f"   căderea maximă cu dividende {_p(cm)} ({_d(cv)} → {_d(cf)}); fără {_p(cm0)} ({_d(cv0)} → {_d(cf0)}); "
            f"acum {_p(tr[-1] / max(tr) - 1)} sub vârful din {_d(z[tr.index(max(tr))])}"]
    if bet:
        ub = max(d for d in bet if d <= azi)
        b, r, k = beta(z, c, bet, _luni_inapoi(ub, 24), ub)
        mb = sma([bet[d] for d in sorted(bet)], 200)
        out += [f"   beta {_n(b)}, corelația {_n(r)} ({k} de zile, până la {_d(ub)})",
                f"4. Piața: BET {_n(bet[ub])} la {_d(ub)}, față de MA200 {_p(bet[ub] / mb[-1] - 1)}, MA200 {_n(mb[-1], 0)} "
                f"(acum 20 de ședințe {_n(mb[-21], 0)})"]
    peste, tot = latimea(dosar, azi)
    out.append(f"   lățimea: {peste} din {tot} titluri peste MA200 ({_p(peste / tot, 0)[1:]})")
    av = avansuri(dosar, azi)
    if av:
        out.append(f"   pe {_d(av[0])}: {av[1]} titluri au urcat, {av[2]} au coborât, {av[3]} au rămas la fel")
    g = goluri(z, s.o, c, de_la=an)
    out.append(f"5. Goluri de deschidere ≥ 3% în ultimul an: {len(g)} ({', '.join(_d(d) for d, _ in g)})")
    if rapoarte is not None:
        out.append("   " + _text_reactie(reactie_rezultate(z, tr, rapoarte, bet)))
    a, b = ultima_miscare(z, c)
    sr = suport_rezistenta([c[i] for i in y])
    out += [f"6. Nivelurile: 52S pe ședințe {_n(min(s.l[i] for i in y))} – {_n(max(s.h[i] for i in y))}, pe închideri "
            f"{_n(min(c[i] for i in y))} – {_n(max(c[i] for i in y))}; pivot {_n(pivot(s.h[-1], s.l[-1], c[-1]))}",
            f"   Fibonacci pe {_n(c[a])} ({_d(z[a])}) → {_n(c[b])} ({_d(z[b])}): "
            + " / ".join(_n(v) for v in fibonacci(c[a], c[b])),
            "   suport / rezistență (atingeri): " + ", ".join(f"{_n(v)} ({n})" for v, n, _ in sr[:5]),
            "   profilul volumului: " + ", ".join(f"{_n(t, 0)}–{_n(t + 1, 0)} lei {_n(v / 1e6, 1)} mil."
                                                 for t, v in profil_volum([c[i] for i in y], [s.valoare[i] for i in y])[:3])
            + f", din {_n(sum(s.valoare[i] for i in y) / 1e6, 1)} mil."]
    ob = obv(c, s.valoare)
    cp = capitulari(tr, c, s.valoare)
    out += [f"7. Volumul: mediana valorii pe zi, ultimul an {_n(statistics.median(s.valoare[i] for i in y) / 1e6)} mil. "
            f"lei; OBV pe 50 de ședințe {_n((ob[-1] - ob[-51]) / 1e6, 1)} mil. lei, prețul {_p(c[-1] / c[-51] - 1)}; "
            f"MFI {_n(mfi(s.h, s.l, c, s.valoare), 0)}",
            f"   capitulări: {len(cp)}; după 20 / 60 / 120 de ședințe, cu dividende: "
            + "; ".join(f"{_d(z[i])} " + " / ".join(_p(tr[min(i + k, len(tr) - 1)] / tr[i] - 1) for k in (20, 60, 120))
                        for i in cp)]
    fg = [f for f in figuri(c) if z[f.puncte[-1]] > an]
    out.append(f"8. Figurile în ultimul an: {len(fg)}" + "".join(
        f"; {NUME_FIGURI[f.nume]} {_d(z[f.puncte[0]])} → {_d(z[f.puncte[-1]])}"
        + (f", ruptă {_d(z[f.rupta])}" if f.rupta is not None else "") for f in fg))
    k, d = stocastic(s.h, s.l, c)
    out.append(f"9. Oscilatorii: RSI {_n(rsi(c)[-1], 1)}; stocasticul %K {_n(k, 1)}, %D {_n(d, 1)}; Williams %R "
               f"{_n(k - 100, 1)}; CCI {_n(cci(s.h, s.l, c), 0)}")
    out.append("   " + _text_divergenta(z, c))
    return out


def main(argv) -> int:
    if not argv:
        print("folosire: py -m mymoneylab.tehnic SIMBOL [--pana AAAA-LL-ZZ] [--urmari]")
        return 2
    s = serie(argv[0].upper())
    if "--pana" in argv:
        s = s.pana(date.fromisoformat(argv[argv.index("--pana") + 1]))
    rapoarte = rapoarte_publicate(s.simbol)
    bet = bet_la_zi()       # BET ca pe fișă (până la ultimul buletin); cifrele din 16.11 ale Manualului: `bet_zilnic`
    print("\n".join(raport(s, bet, rapoarte=rapoarte)))
    if "--urmari" in argv:
        print("\nCe a urmat, pe tot istoricul, cu dividende:")
        print("\n".join(text_urmari(semne_azi(s, bet) + semne_figuri(s), s.tr)))
        print("\nAzi, pe cele zece întrebări:")
        print("\n".join(f"{r.familie}. {r.titlu} [{r.semn}]: {r.cifre}" for r in azi(s, bet, rapoarte)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
