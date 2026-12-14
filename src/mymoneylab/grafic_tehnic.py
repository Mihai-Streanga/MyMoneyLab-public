"""Graficul paginii companiei (treapta 3 a capitolului „Analiza tehnică”; macheta validată de autor pe 17.11.2026:
un document de lucru privat, `MyMoneyLab-grafic-propunere.md`), prima tranșă.

Desenul e făcut aici, în Python, ca SVG (deciziile închise (private), „Forma”); JavaScript-ul nostru (`JS`) face crucea,
bifele și butoanele, iar la schimbarea perioadei, a intervalului, a scării, la apropiere (rotița) și la mutare (trasul)
cere serverului desenul nou (`/grafic?…`, aceeași funcție, `deseneaza`).

- Barele: pe 1 zi și 5 zile, din tranzacțiile ultimelor ședințe (`tranzactii_zilei`), pe 5, 15, 30 de minute sau o
  oră; de la o lună în sus, din istoricul zilnic (`tehnic.serie`), pe zile, săptămâni sau luni (`tehnic.agrega`).
  Indicatorii se socotesc pe barele alese, pe tot istoricul încărcat, apoi se arată fereastra cerută.
- Peste preț, de bifat: mediile 50 și 200, Bollinger 20/2, Parabolic SAR, norul Ichimoku; pe axa timpului, D (data ex
  a dividendului), R (raportul publicat; „R zi →”, următorul, din calendarul bvb.ro), C (cumpărarea ta); intrarea ta
  (cercul pe bara cumpărării, la prețul plătit), prețul mediu, break-even-ul și ordinele deschise, ca linii.
- Dedesubt, panourile: volumul (în lei), RSI, stocasticul, MACD, ADX cu DMI, OBV.
- „Generează”: fiecare buton desenează ce găsește regula din capitol și scrie deasupra, cu cifrele (`_gasite`).
- Comparația: în procente de la prima bară a ferestrei, titlul și cele bifate în „Compară”: indicii lui și
  companiile cu analiza fundamentală gata (numai acelea, cererea autorului, 17.11.2026).

Exercițiu, netestat: pragurile și regulile sunt reperele capitolului, neîncercate pe BVB.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from html import escape
from urllib.parse import urlencode

from mymoneylab import desene, indici_bvb, tehnic, tranzactii_zilei

W, L, R = 1120, 8, 78                       # lățimea, marginea stângă, axa prețului (în dreapta, ca la TradingView)
H_PRET, H_PANOU, H_AXA, TOP = 430, 96, 22, 8

# cod → (eticheta, ședințe pe 1 zi / 5 zile, altfel zile calendaristice, intervalul implicit)
PERIOADE = {"1Z": ("1 zi", 1, "5m"), "5Z": ("5 zile", 5, "15m"), "1L": ("1 lună", 31, "Z"),
            "3L": ("3 luni", 92, "Z"), "6L": ("6 luni", 183, "Z"), "1A": ("1 an", 365, "Z"),
            "3A": ("3 ani", 3 * 365 + 1, "S"), "5A": ("5 ani", 5 * 365 + 1, "S"), "10A": ("10 ani", 10 * 365 + 2, "L")}
INTRAZI = ("1Z", "5Z")
MINUTE = {"5m": ("5 minute", 5), "15m": ("15 minute", 15), "30m": ("30 de minute", 30), "1h": ("o oră", 60)}
ZILNICE = {tehnic.ZI: "ședințe zilnice", tehnic.SAPTAMANA: "săptămâni", tehnic.LUNA: "luni"}
FELURI = ("lumanari", "bare", "linie")
STRATURI = {"ma": "Mediile mobile 50 și 200", "bollinger": "Benzile Bollinger 20, 2", "sar": "Parabolic SAR",
            "ichimoku": "Norul Ichimoku 9, 26, 52", "ev": "Dividendele (D), rezultatele (R), cumpărările (C)",
            "intrare": "Intrarea mea"}
PANOURI = {"vol": "Volumul, lei", "rsi": "RSI 14", "sto": "Stocasticul 14, 3", "macd": "MACD 12, 26, 9",
           "adx": "ADX, +DI, −DI 14", "obv": "OBV, lei"}
GENERATE = {"trend": "Trend", "sr": "Suport și rezistență", "fib": "Fibonacci", "fig": "Figuri",
            "cap": "Capitulări", "iesire": "Pragul de ieșire", "lum": "Lumânări cu nume"}
LITERE_LUM = {"CI": "Ci", "OS": "Om", "IC": "Îv", "IV": "Îv", "SD": "St", "SS": "St"}
DUPA_LUM = (5, 20, 60)                      # barele după care se arată ce a urmat
IMPLICIT_S, IMPLICIT_P = frozenset({"ma", "ev", "intrare"}), frozenset({"vol", "rsi"})
CULORI = ("#b0402c", "#2a7a3a", "#8a3ab0", "#c07a00", "#0a8a9a", "#6b6b00", "#d0508a", "#5a5aff", "#7a4a2a",
          "#3aa03a", "#999999", "#444444", "#b07070")
MAX_CMP = 13
FIGURI_DESENATE = 6
# bara din stânga: (cheia, semnul, ce spune la mouse); `data-unealta` = o unealtă, `data-comut` = un comutator
UNELTE = (("cursor", "↖", "Cursorul: clic pe un desen îl alege; trasul unui capăt îl mută, trasul desenului îl mută "
           "întreg; Delete îl șterge; Ctrl+Z anulează ultima schimbare"),
          ("linie", "╱", "Linia de trend: apeși pe primul punct, tragi, eliberezi pe al doilea"),
          ("orizontala", "—", "Linia orizontală: un clic, la prețul de sub cruce"),
          ("fib", "F", "Fibonacci de mână: tragi de la începutul mișcării la sfârșitul ei"),
          ("dreptunghi", "▭", "Dreptunghiul: tragi de la un colț la cel opus"),
          ("text", "T", "Textul: un clic, apoi scrii"),
          ("masura", "↔", "Măsurarea: tragi de la A la B; lei, procente, bare, zile; nu se păstrează"))
COMUTATOARE = (("magnet", "🧲", "Magnetul: punctul sare pe deschiderea, maximul, minimul sau închiderea barei"),
               ("ascunde", "👁", "Ascunde / arată desenele tale"))


@dataclass(frozen=True)
class Cerere:
    simbol: str
    perioada: str = "1A"
    interval: str = ""                      # "" = implicitul perioadei
    log: bool = False
    felul: str = "lumanari"
    straturi: frozenset = IMPLICIT_S
    panouri: frozenset = IMPLICIT_P
    generate: frozenset = frozenset()
    cmp: tuple = ()                         # titlurile comparate; gol = prețul
    bare: int | None = None                 # câte bare se văd (apropierea); None = toată perioada
    sfarsit: int = 0                        # câte bare de la capăt sunt lăsate în dreapta (mutarea)

    @property
    def intrazi(self) -> bool:
        return self.perioada in INTRAZI

    @property
    def interval_ales(self) -> str:
        return self.interval or PERIOADE[self.perioada][2]

    def interogare(self, **schimbat) -> str:
        c = Cerere(**{**self.__dict__, **schimbat})
        q = {"simbol": c.simbol, "perioada": c.perioada}
        if c.interval:
            q["interval"] = c.interval
        if c.log:
            q["log"] = "1"
        if c.felul != "lumanari":
            q["felul"] = c.felul
        q["s"] = ",".join(sorted(c.straturi))
        q["p"] = ",".join(sorted(c.panouri))
        if c.generate:
            q["g"] = ",".join(sorted(c.generate))
        if c.cmp:
            q["cmp"] = ",".join(c.cmp)
        if c.bare:
            q["bare"], q["sfarsit"] = str(c.bare), str(c.sfarsit)
        return urlencode(q)


def _multime(text: str | None, permise: dict, implicit: frozenset) -> frozenset:
    if text is None:
        return implicit
    rez = frozenset(x for x in text.split(",") if x)
    if rez - set(permise):
        raise ValueError(f"necunoscute: {', '.join(sorted(rez - set(permise)))}")
    return rez


VECHI = {"1": "1A", "3": "3A", "10": "10A"}  # perioadele graficului de dinainte (`?perioada=1`), în legăturile vechi


def din_interogare(q: dict) -> Cerere:
    """Cererea din parametrii adresei; o valoare necunoscută dă ValueError, cu numele ei."""
    simbol = q.get("simbol", "").strip().upper()
    if not simbol.isalnum():
        raise ValueError("simbolul lipsește")
    perioada = VECHI.get(q.get("perioada", "1A"), q.get("perioada", "1A"))
    if perioada not in PERIOADE:
        raise ValueError(f"perioada „{perioada}” nu există")
    interval = q.get("interval", "")
    if interval and interval not in (MINUTE if perioada in INTRAZI else ZILNICE):
        interval = ""                           # intervalul nu se potrivește perioadei noi: implicitul ei
    felul = q.get("felul", "lumanari")
    if felul not in FELURI:
        raise ValueError(f"felul „{felul}” nu există")
    cmp = tuple(dict.fromkeys(x.strip().upper() for x in q.get("cmp", "").split(",") if x.strip()))[:MAX_CMP]
    if any(not x.replace("-", "").isalnum() for x in cmp):
        raise ValueError("un simbol de comparat nu e simbol")
    bare = int(q["bare"]) if q.get("bare") else None
    return Cerere(simbol, perioada, interval, q.get("log") == "1", felul,
                  _multime(q.get("s"), STRATURI, IMPLICIT_S), _multime(q.get("p"), PANOURI, IMPLICIT_P),
                  _multime(q.get("g"), GENERATE, frozenset()), tuple(x for x in cmp if x != simbol),
                  None if bare is None else max(10, bare), max(0, int(q.get("sfarsit") or 0)))


@dataclass(frozen=True)
class Context:
    """Ce știe pagina despre titlu și despre tine; graficul doar desenează."""
    executii: tuple = ()                    # (momentul: datetime sau date, cantitatea, prețul, suma plătită)
    pret_mediu: float | None = None
    break_even: float | None = None
    ordine: tuple = ()                      # (tipul, cantitatea, prețul)
    ex_div: tuple = ()                      # (data ex, dividendul brut)
    rezultate: tuple = ()                   # (ziua publicării, ce)
    viitoare: tuple = ()                    # (ziua anunțată, ce), din calendarul bvb.ro
    sector: tuple = ()                      # titlurile sectorului (tabelul puterii de sub grafic)
    indici: tuple = ()                      # indicii titlului care au serie
    surse_cmp: str = ""                     # de unde vin listele de mai sus
    analizate: tuple = ()                   # companiile cu analiza gata, în afară de titlu (lista „Compară”)
    desene: tuple = ()                      # desenele tale pe titlu, cu prețurile de pe ecran (`desene.pentru_grafic`)
    sabloane: tuple = ()                    # (numele, cheile lui, e implicit), din `desene.sabloane`


# --- formatul ---

def _n(x, z=2) -> str:
    return "—" if x is None else tehnic._n(x, z)


def _zi(d) -> date:
    return d.date() if isinstance(d, datetime) else d


def _dro(d) -> str:
    return f"{d.day}.{d.month:02d}.{d.year}" + (f" {d:%H:%M}" if isinstance(d, datetime) else "")


def _ascuns(da: bool) -> str:
    return "" if da else ' style="display:none"'


# --- barele ---

@dataclass
class Bare:
    s: tehnic.Serie                         # toate barele încărcate
    i0: int                                 # prima bară vizibilă
    i1: int                                 # după ultima
    sursa: str
    zilnic: tehnic.Serie | None             # ședințele zilnice, pentru figuri, capitulări și verdictul trendului


def bare(c: Cerere, zilnic: tehnic.Serie | None = None, tranz=None) -> Bare:
    """Barele cererii și fereastra vizibilă. `zilnic`, `tranz`: date date din afară (teste); altfel citite."""
    zilnic = zilnic if zilnic is not None else tehnic.serie(c.simbol)
    if c.intrazi:
        tr = tranz if tranz is not None else tranzactii_zilei.aduce(c.simbol)
        s = tranzactii_zilei.bare(tr.lista, MINUTE[c.interval_ales][1], c.simbol)
        zile = sorted({_zi(d) for d in s.zile})[-PERIOADE[c.perioada][1]:]
        i0 = next((i for i, d in enumerate(s.zile) if _zi(d) >= zile[0]), 0) if zile else 0
        sursa = f"tranzacțiile din {tr.sursa}"
    else:
        s = tehnic.agrega(zilnic, c.interval_ales)
        de_la = s.zile[-1] - timedelta(days=PERIOADE[c.perioada][1])
        i0 = next((i for i, d in enumerate(s.zile) if d > de_la), 0)
        sursa = f"istoricul zilnic din contul brokerului, până la {_dro(zilnic.zile[-1])}"
    i1 = len(s.zile)
    if c.bare:
        i1 = max(min(10, i1), len(s.zile) - c.sfarsit)
        i0 = max(0, i1 - c.bare)
    return Bare(s, i0, i1, sursa, zilnic)


def _bara(zile: list, d) -> int | None:
    """Bara în care cade ziua (sau momentul) d: la zile și săptămâni / luni, prima bară care se termină la sau după
    ziua d; la minute, ultima bară care începe la sau înainte de moment (o zi fără moment: prima bară a zilei)."""
    if zile and isinstance(zile[0], datetime):
        if isinstance(d, datetime):
            k = sum(z <= d for z in zile) - 1
            return k if k >= 0 and _zi(zile[k]) == d.date() else None
        return next((i for i, z in enumerate(zile) if z.date() == d), None)
    return next((i for i, z in enumerate(zile) if z >= _zi(d)), None)


# --- desenul ---

class _Scara:
    def __init__(self, jos: float, sus: float, log: bool, top: float = TOP, inalt: float = H_PRET - TOP - 4):
        self.log = log and jos > 0
        f = math.log if self.log else (lambda v: v)
        self.a, self.b, self.f, self.top, self.inalt = f(jos), f(sus), f, top, inalt
        self.jos, self.sus = jos, sus

    def __call__(self, p: float) -> float:
        return self.top + self.inalt * (self.b - self.f(max(p, 1e-12) if self.log else p)) / (self.b - self.a)


def _repere(jos: float, sus: float, log: bool) -> list:
    pasi = [x * 10 ** e for e in range(-4, 6) for x in (1, 2, 2.5, 5)]
    p = next(v for v in pasi if (sus - jos) / v <= 9)
    v = math.floor(jos / p) * p + p
    rez = []
    while v < sus:
        rez.append(round(v, 6))
        v += p
    return rez


def _polilinie(x, y, vals, vis, cls, extra="") -> str:
    pts = " ".join(f"{x(i):.1f},{y(vals[i]):.1f}" for i in vis if vals[i] is not None)
    return f'<polyline class="{cls}" points="{pts}" fill="none"{extra}/>' if pts else ""


def deseneaza(c: Cerere, ctx: Context = Context(), b: Bare | None = None) -> str:
    """Zona graficului (fără bara de butoane): textele butoanelor „Generează”, desenul prețului sau al comparației,
    panourile, datele crucii, sursa."""
    b = b or bare(c)
    s, i0, i1 = b.s, b.i0, b.i1
    if i1 - i0 < 2:
        return (f'<div class="gt-zona" data-n="0"><p class="gt-gol">Prea puține bare de desenat ({i1 - i0}); '
                f'sursa: {escape(b.sursa)}.</p></div>')
    vis = range(i0, i1)
    N, lat = i1 - i0, W - L - R
    bw = lat / N

    def x(i):
        return L + (i - i0 + 0.5) * bw

    cw = max(1.0, bw * 0.7)
    A, cc = s, s.c
    if c.cmp and not c.intrazi:
        zona_pret, gasite = _comparatia(c, A, i0, i1, x), ""
    else:
        zona_pret, gasite = _pretul(c, ctx, b, x, bw, cw)
    panouri = _panourile(c, A, vis, x, cw)
    date_ = _date_crucii(A, vis)
    nota = ""
    if c.cmp and not c.intrazi and ctx.desene:
        nota += (f'<p class="gt-nota">Desenele tale ({len(ctx.desene)}) se văd pe preț, nu în comparație: sunt în lei, '
                 f'comparația e în procente.</p>')
    if c.cmp and c.intrazi:
        nota += ('<p class="gt-nota">Comparația se face pe perioadele de la o lună în sus (pe 1 zi și 5 zile ar cere '
                'tranzacțiile fiecărui titlu comparat).</p>')
    interval = MINUTE[c.interval_ales][0] if c.intrazi else ZILNICE[c.interval_ales]
    return (f'<div class="gt-zona" data-n="{N}" data-bw="{bw:.4f}" data-l="{L}" data-cerere="{escape(c.interogare())}"'
            f' data-total="{len(s.zile)}" data-i0="{i0}" data-i1="{i1}">'
            f'{nota}<div class="gt-gasite">{gasite}</div>{zona_pret}{panouri}'
            f'<script type="application/json" class="gt-date">{json.dumps(date_, ensure_ascii=False)}</script>'
            + (f'<script type="application/json" class="gt-timpi">{json.dumps([_iso(z) for z in s.zile])}</script>'
               if ctx.desene and not c.cmp else "") +
            f'<p class="gt-sursa">{escape(interval)} · {_dro(A.zile[i0])} – {_dro(A.zile[i1 - 1])} · {N} de bare'
            f'{" · scara logaritmică" if c.log else ""} · sursa: {escape(b.sursa)}</p></div>')


def _pretul(c: Cerere, ctx: Context, b: Bare, x, bw: float, cw: float) -> tuple[str, str]:
    A, i0, i1 = b.s, b.i0, b.i1
    vis = range(i0, i1)
    cc = A.c
    valori = [A.l[i] for i in vis] + [A.h[i] for i in vis]
    if "intrare" in c.straturi:
        valori += [v for v in (ctx.pret_mediu, ctx.break_even) if v]
    if "iesire" in c.generate:                  # pragul de ieșire poate sta sub fereastră: scara îl cuprinde
        pr = tehnic.prag_iesire(A.h[:i1], A.l[:i1], A.c[:i1])
        valori += [pr[0]] if pr else []
    if "intrare" in c.straturi:
        valori += [p for _, _, p in ctx.ordine]
    jos, sus = min(valori), max(valori)
    if sus == jos:
        jos, sus = jos * 0.99, sus * 1.01
    if c.log:
        jos, sus = jos / (sus / jos) ** 0.07, sus * (sus / jos) ** 0.07
    else:
        m = (sus - jos) * 0.07
        jos, sus = jos - m, sus + m
    y = _Scara(jos, sus, c.log)
    o = []
    for v in _repere(jos, sus, c.log):
        o.append(f'<line class="grila" x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                 f'<text class="axa" x="{W - R + 6}" y="{y(v) + 4:.1f}">{_n(v)}</text>')
    o += _axa_timpului(A.zile, vis, x, bw)
    o.append(f'<defs><clipPath id="gt-cp"><rect x="{L}" y="0" width="{W - L - R}" height="{H_PRET}"/></clipPath></defs>'
             '<g clip-path="url(#gt-cp)">')
    # norul Ichimoku, Bollinger
    conv, baza, ia, ib = tehnic.ichimoku(A.h, A.l)
    nor = [(i, ia[i], ib[i]) for i in vis if ia[i] is not None and ib[i] is not None]
    g = [f'<g class="gt-strat s-ichimoku"{_ascuns("ichimoku" in c.straturi)}>']
    if nor:
        g.append('<polygon class="nor" points="' + " ".join(f"{x(i):.1f},{y(a):.1f}" for i, a, _ in nor) + " "
                 + " ".join(f"{x(i):.1f},{y(v):.1f}" for i, _, v in reversed(nor)) + '"/>')
    g += [_polilinie(x, y, ia, vis, "l-ichA"), _polilinie(x, y, ib, vis, "l-ichB"),
          _polilinie(x, y, conv, vis, "l-ten"), _polilinie(x, y, baza, vis, "l-kij"), "</g>"]
    o.append("".join(g))
    bj, bm, bs = tehnic.bollinger_serie(cc)
    o.append(f'<g class="gt-strat s-bollinger"{_ascuns("bollinger" in c.straturi)}>' + _polilinie(x, y, bj, vis, "l-boll")
             + _polilinie(x, y, bs, vis, "l-boll") + _polilinie(x, y, bm, vis, "l-boll", ' stroke-dasharray="3 3"')
             + "</g>")
    # lumânările, barele, linia
    lum, bar = [], []
    for i in vis:
        cl = "up" if cc[i] >= A.o[i] else "dn"
        lum.append(f'<line class="{cl}" x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{y(A.h[i]):.1f}" y2="{y(A.l[i]):.1f}"/>'
                   f'<rect class="{cl}" x="{x(i) - cw / 2:.1f}" y="{y(max(A.o[i], cc[i])):.1f}" width="{cw:.1f}" '
                   f'height="{max(0.8, abs(y(A.o[i]) - y(cc[i]))):.1f}"/>')
        bar.append(f'<path class="{cl}" d="M{x(i):.1f} {y(A.h[i]):.1f}V{y(A.l[i]):.1f}M{x(i) - cw / 2:.1f} '
                   f'{y(A.o[i]):.1f}H{x(i):.1f}M{x(i):.1f} {y(cc[i]):.1f}H{x(i) + cw / 2:.1f}"/>')
    o.append(f'<g class="gt-fel f-lumanari"{_ascuns(c.felul == "lumanari")}>{"".join(lum)}</g>'
             f'<g class="gt-fel f-bare"{_ascuns(c.felul == "bare")}>{"".join(bar)}</g>'
             f'<g class="gt-fel f-linie"{_ascuns(c.felul == "linie")}>{_polilinie(x, y, cc, vis, "l-pret")}</g>')
    m50, m200 = tehnic.sma(cc, 50), tehnic.sma(cc, 200)
    o.append(f'<g class="gt-strat s-ma"{_ascuns("ma" in c.straturi)}>' + _polilinie(x, y, m50, vis, "l-ma50")
             + _polilinie(x, y, m200, vis, "l-ma200") + "</g>")
    sar, sar_sus = tehnic.parabolic_sar(A.h, A.l)
    puncte_sar = "".join(f'<circle cx="{x(i):.1f}" cy="{y(sar[i]):.1f}" r="1.9" class="{"sar-sus" if sar_sus[i] else "sar-jos"}"/>'
                         for i in vis)
    o.append(f'<g class="gt-strat s-sar"{_ascuns("sar" in c.straturi or "iesire" in c.generate)}>{puncte_sar}</g>')
    gen_svg, texte = _generate(c, ctx, b, x, y, (m50, m200, sar, sar_sus))
    o += gen_svg
    etichete = [(cc[i1 - 1], "et-ultim")]
    o.append(f'<g class="gt-strat s-intrare"{_ascuns("intrare" in c.straturi)}>' + _intrarea(ctx, A, i0, i1, x, y, etichete)
             + "</g>")
    o.append(f'<g class="gt-strat s-ev"{_ascuns("ev" in c.straturi)}>' + _evenimentele(ctx, A, i0, i1, x) + "</g>")
    in_cadru, pe_axa, afara = _desenele(ctx, A, i0, x, y)
    o.append(in_cadru)
    o.append("</g>")
    o.append(pe_axa)
    pus = []
    et = []
    for p, cl in sorted(etichete, key=lambda e: -e[0]):
        yy = min(max(y(p), 8), H_PRET - 8)
        if pus and yy < pus[-1] + 17:
            yy = pus[-1] + 17
        pus.append(yy)
        ascuns = "" if cl == "et-ultim" else _ascuns("intrare" in c.straturi)
        et.append(f'<g class="{cl}{"" if cl == "et-ultim" else " s-intrare-et"}"{ascuns}><rect x="{W - R + 1}" '
                  f'y="{yy - 8:.1f}" width="{R - 4}" height="16" rx="2"/><text x="{W - R + 6}" y="{yy + 4:.1f}">'
                  f'{_n(p)}</text></g>')
    o.append("".join(et))
    svg = (f'<svg class="gt-pret" viewBox="0 0 {W} {H_PRET + H_AXA}" width="{W}" height="{H_PRET + H_AXA}" '
           f'data-sus="{y.b}" data-jos="{y.a}" data-log="{int(y.log)}" data-top="{y.top}" data-hp="{y.inalt}">'
           f'<rect class="cadru" x="{L}" y="0" width="{W - L - R}" height="{H_PRET}"/>' + "".join(o)
           + f'<g class="gt-cruce" style="display:none"><line class="cx" x1="0" x2="0" y1="0" y2="{H_PRET}"/>'
             f'<line class="cy" x1="{L}" x2="{W - R}" y1="0" y2="0"/><rect class="cy-et" x="{W - R + 1}" y="0" '
             f'width="{R - 4}" height="16" rx="2"/><text class="cy-txt" x="{W - R + 6}" y="0"></text></g></svg>')
    gasite = "".join(f'<div class="gt-gasit g-{k}"{_ascuns(k in c.generate)}>{v}</div>' for k, v in texte.items())
    if afara:
        gasite += (f'<p class="gt-nota">{afara} {"desen" if afara == 1 else "desene"} cu puncte în afara barelor '
                   f'încărcate (altă perioadă sau alt interval): nedesenate aici.</p>')
    return svg, gasite


def _axa_timpului(zile: list, vis: range, x, bw: float) -> list:
    """O linie și o etichetă la fiecare schimbare de zi (la minute), de lună sau de an, după cât de lungă e fereastra."""
    if not vis:
        return []
    a, b_ = zile[vis[0]], zile[vis[-1]]
    if isinstance(a, datetime):
        cheie, et = (lambda d: d.date()), (lambda d: f"{d.day}.{d.month:02d}")
        if a.date() == b_.date():
            cheie, et = (lambda d: d.hour), (lambda d: f"{d.hour}:00")
    elif (b_ - a).days > 2 * 365:
        cheie, et = (lambda d: d.year), (lambda d: str(d.year))
    else:
        luni = ["ian.", "feb.", "mar.", "apr.", "mai", "iun.", "iul.", "aug.", "sep.", "oct.", "nov.", "dec."]
        cheie, et = (lambda d: (d.year, d.month)), (lambda d: f"ian. {d.year}" if d.month == 1 else luni[d.month - 1])
    rez, prev = [], None
    for i in vis:
        k = cheie(zile[i])
        if prev is not None and k != prev:
            rez.append(f'<line class="grila" x1="{x(i) - bw / 2:.1f}" x2="{x(i) - bw / 2:.1f}" y1="0" y2="{H_PRET}"/>'
                       f'<text class="axa-t" x="{x(i) - bw / 2:.1f}" y="{H_PRET + 15}">{et(zile[i])}</text>')
        prev = k
    return rez


def _generate(c: Cerere, ctx: Context, b: Bare, x, y, calc) -> tuple[list, dict]:
    """Desenele și textele butoanelor „Generează”, toate (JS-ul arată doar ce e apăsat)."""
    A, i0, i1 = b.s, b.i0, b.i1
    cc = A.c[:i1]
    m50, m200, sar, sar_sus = calc
    vis = range(i0, i1)
    o, txt = [], {}
    pe = "ședințe zilnice" if not c.intrazi and c.interval_ales == tehnic.ZI else (
        MINUTE[c.interval_ales][0] if c.intrazi else ZILNICE[c.interval_ales])
    # Trend
    lt = tehnic.linii_trend(cc, i0)
    g = [f'<g class="gt-strat s-trend"{_ascuns("trend" in c.generate)}>',
         _polilinie(x, y, m50, vis, "l-ma50 gros"), _polilinie(x, y, m200, vis, "l-ma200 gros")]
    for t in lt:
        g.append(f'<line class="lt-{"sus" if t.fel == tehnic.SUS else "jos"}" x1="{x(t.a):.1f}" y1="{y(cc[t.a]):.1f}" '
                 f'x2="{x(i1 - 1):.1f}" y2="{y(t.la(cc, i1 - 1)):.1f}"><title>linia de trend în {t.fel}: '
                 f'{_dro(A.zile[t.a])} ({_n(cc[t.a])}) → {_dro(A.zile[t.b])} ({_n(cc[t.b])})</title></line>')
    g.append("</g>")
    o.append("".join(g))
    linii = ("Liniile de trend: " + "; ".join(
        f"{t.fel}, prin {_dro(A.zile[t.a])} și {_dro(A.zile[t.b])}"
        + (f", <b>ruptă pe {_dro(A.zile[t.rupta])}</b> (închiderea {_n(cc[t.rupta])} "
           f"{'sub' if t.fel == tehnic.SUS else 'peste'} linie)" if t.rupta is not None else ", neruptă") for t in lt)
             if lt else "nicio pereche de funduri în urcare sau de vârfuri în coborâre în fereastra vizibilă") + "."
    z = b.zilnic
    if z is not None and len(z.c) > 220:
        k = tehnic.la_sau_inainte(z.zile, _zi(A.zile[i1 - 1]))
        zz = z.pana(z.zile[k])
        adx = tehnic.dmi(zz.h, zz.l, zz.c)[2][-1]
        mt = tehnic.sma(zz.tr, 200)
        txt["trend"] = (f"<b>Trendul: {tehnic.trend(zz.tr, adx)}</b>, pe ședințe zilnice, la {_dro(zz.zile[-1])} (regula "
                        f"din capitol: prețul cu dividende peste MA200 care urcă = urcare; sub MA200 care coboară = "
                        f"coborâre; ADX sub 20 = fără direcție): cu dividende {tehnic._p(zz.tr[-1] / mt[-1] - 1)} față "
                        f"de MA200, care s-a mișcat {tehnic._p(mt[-1] / mt[-21] - 1)} în 20 de ședințe; ADX {_n(adx, 1)}. "
                        f"Pe grafic, pe {pe}: MA50 {_n(m50[i1 - 1])} (portocaliu), MA200 {_n(m200[i1 - 1])} (mov). "
                        + linii)
    else:
        txt["trend"] = f"<b>Trendul</b>: istoricul e prea scurt pentru MA200 pe ședințe zilnice. {linii}"
    # Suport și rezistență
    cv = cc[i0:i1]
    sr = tehnic.suport_rezistenta(cv)[:5]
    g, pus = [f'<g class="gt-strat s-sr"{_ascuns("sr" in c.generate)}>'], []
    for niv, at, _ in sorted(sr, key=lambda r: -r[0]):
        ye = y(niv) - 3
        if pus and ye < pus[-1] + 13:
            ye = pus[-1] + 13
        pus.append(ye)
        fel = "suport" if niv < cc[-1] else "rezistență"
        g.append(f'<line class="{"sr-s" if niv < cc[-1] else "sr-r"}" x1="{L}" x2="{W - R}" y1="{y(niv):.1f}" '
                 f'y2="{y(niv):.1f}"/><text class="et-sr" x="{L + 4}" y="{ye:.1f}">{fel} {_n(niv)} · {at} atingeri</text>')
    g.append("</g>")
    o.append("".join(g))
    txt["sr"] = ("<b>Suportul și rezistența</b> în fereastra vizibilă (regula din capitol: nivelurile atinse de cel "
                 "puțin două extreme locale, la ±1%): " + (", ".join(
                     f"{_n(v)} ({a} atingeri, {'suport' if v < cc[-1] else 'rezistență'})" for v, a, _ in sr)
                     if sr else "niciun nivel atins de două ori") + f". Închiderea: {_n(cc[-1])}.")
    # Fibonacci
    g = [f'<g class="gt-strat s-fib"{_ascuns("fib" in c.generate)}>']
    if len(cv) >= 3:
        a, e = tehnic.ultima_miscare(A.zile[i0:i1], cv, len(cv))
        a, e = a + i0, e + i0
        niv = tehnic.fibonacci(cc[a], cc[e])
        g.append(f'<line class="fib-m" x1="{x(a):.1f}" y1="{y(cc[a]):.1f}" x2="{x(e):.1f}" y2="{y(cc[e]):.1f}"/>')
        for p, v in zip((0.0,) + tehnic.FIBONACCI + (1.0,), [cc[e]] + niv + [cc[a]]):
            g.append(f'<line class="fib" x1="{x(min(a, e)):.1f}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                     f'<text class="et-fib" x="{W - R - 4}" y="{y(v) - 3:.1f}" text-anchor="end">{_n(p * 100, 1)}% · '
                     f'{_n(v)}</text>')
        txt["fib"] = (f"<b>Fibonacci</b> pe ultima mișcare mare din fereastra vizibilă: {_n(cc[a])} ({_dro(A.zile[a])}) → "
                      f"{_n(cc[e])} ({_dro(A.zile[e])}); nivelurile de întoarcere: "
                      + " / ".join(f"{_n(p * 100, 1)}% = {_n(v)}" for p, v in zip(tehnic.FIBONACCI, niv))
                      + ". Probele lor sunt slabe (capitolul, întrebarea 6, nivelurile).")
    g.append("</g>")
    o.append("".join(g))
    # Figurile și capitulările: pe ședințele zilnice, desenate pe bara care cuprinde ziua
    figs, cap = [], []
    if z is not None:
        prima, ultima = _zi(A.zile[i0]), _zi(A.zile[i1 - 1])
        figs = [f for f in tehnic.figuri(z.c) if prima <= z.zile[f.puncte[0]] and z.zile[f.puncte[-1]] <= ultima]
        cap = [i for i in tehnic.capitulari(z.tr, z.c, z.valoare) if prima <= z.zile[i] <= ultima]
    g = [f'<g class="gt-strat s-fig"{_ascuns("fig" in c.generate)}>']
    for f in figs[-FIGURI_DESENATE:]:
        pts = [(_bara(A.zile, z.zile[i]), z.c[i]) for i in f.puncte]
        if any(k is None for k, _ in pts):
            continue
        nume = tehnic.NUME_FIGURI[f.nume]
        g.append(f'<polyline class="fig" points="{" ".join(f"{x(k):.1f},{y(v):.1f}" for k, v in pts)}"><title>{nume}: '
                 f'{_dro(z.zile[f.puncte[0]])} → {_dro(z.zile[f.puncte[-1]])}'
                 f'{", ruptă " + _dro(z.zile[f.rupta]) if f.rupta is not None else ""}</title></polyline>'
                 f'<text class="et-fig" x="{x(pts[-1][0]):.1f}" y="{y(max(v for _, v in pts)) - 6:.1f}" '
                 f'text-anchor="middle">{nume}</text>')
        if f.rupta is not None and (k := _bara(A.zile, z.zile[f.rupta])) is not None and k < i1:
            g.append(f'<circle class="rupt" cx="{x(k):.1f}" cy="{y(z.c[f.rupta]):.1f}" r="4"><title>ruptă pe '
                     f'{_dro(z.zile[f.rupta])}, la {_n(z.c[f.rupta])}</title></circle>')
    g.append("</g>")
    o.append("".join(g))
    txt["fig"] = (f"<b>Figurile</b> găsite de program în fereastra vizibilă (regula lui Lo, Mamaysky și Wang, pe "
                  f"închideri zilnice): {len(figs)}" + ("; " + "; ".join(
                      f"{tehnic.NUME_FIGURI[f.nume]} {_dro(z.zile[f.puncte[0]])} → {_dro(z.zile[f.puncte[-1]])}"
                      + (f", ruptă {_dro(z.zile[f.rupta])}" if f.rupta is not None else "")
                      for f in figs[-FIGURI_DESENATE:]) if figs else "")
                  + (f" (desenate ultimele {FIGURI_DESENATE} din {len(figs)})" if len(figs) > FIGURI_DESENATE else "")
                  + ".")
    g = [f'<g class="gt-strat s-cap"{_ascuns("cap" in c.generate)}>']
    for i in cap:
        k = _bara(A.zile, z.zile[i])
        if k is None or k >= i1:
            continue
        dupa = " / ".join(tehnic._p(z.tr[min(i + q, len(z.tr) - 1)] / z.tr[i] - 1) for q in (20, 60, 120))
        g.append(f'<path class="cap" d="M{x(k):.1f} {y(A.l[k]) + 6:.1f}l-6 11h12z"><title>capitulare, '
                 f'{_dro(z.zile[i])}: {_n(z.c[i])}, valoarea {_n(z.valoare[i] / 1e6, 1)} mil. lei; după 20 / 60 / 120 '
                 f'de ședințe, cu dividende: {dupa}</title></path>')
    g.append("</g>")
    o.append("".join(g))
    txt["cap"] = (f"<b>Capitulările</b> în fereastra vizibilă (regula din capitol: cu dividende, cel puțin 20% sub "
                  f"maximul pe 52 de săptămâni, o zi de −3% sau mai rău, cu valoarea de cel puțin 3 ori mediana celor "
                  f"50 de ședințe dinainte): {len(cap)}" + ("; " + ", ".join(_dro(z.zile[i]) for i in cap) if cap else "")
                  + ".")
    # Lumânările cu nume: pe barele graficului (orice interval), ce a urmat pe prețul cu dividende
    o.append(_lumanari(c, A, i0, i1, x, y, txt, pe))
    # Pragul de ieșire
    g = [f'<g class="gt-strat s-iesire"{_ascuns("iesire" in c.generate)}>']
    pr = tehnic.prag_iesire(A.h[:i1], A.l[:i1], cc)
    if pr:
        prag, fu, a_ = pr
        g.append(f'<line class="iesire" x1="{L}" x2="{W - R}" y1="{y(prag):.1f}" y2="{y(prag):.1f}"/>'
                 f'<text class="et-iesire" x="{L + 4}" y="{y(prag) + 13:.1f}">pragul de ieșire {_n(prag)} = fundul '
                 f'din {_dro(A.zile[fu])} ({_n(cc[fu])}) − 2 × ATR ({_n(a_)})</text>')
        txt["iesire"] = (f"<b>Pragul de ieșire</b>: sub fundul recent cu 2 ATR = {_n(cc[fu])} − 2 × {_n(a_)} = "
                         f"<b>{_n(prag)}</b> ({tehnic._p(prag / cc[-1] - 1)} față de închiderea {_n(cc[-1])}); "
                         f"Parabolic SAR {_n(sar[i1 - 1])}, {'sub preț (urcare)' if sar_sus[i1 - 1] else 'peste preț (coborâre)'}"
                         f": punctele verzi și roșii. ATR = intervalul mediu real pe 14 bare ({pe}).")
    else:
        txt["iesire"] = "<b>Pragul de ieșire</b>: fără un fund recent sau fără 15 bare, nu se poate socoti."
    g.append("</g>")
    o.append("".join(g))
    return o, txt


def _indice(zile: list, m) -> int | None:
    """Bara în care cade momentul unui desen (ziua sau ziua și minutul), sau None în afara barelor încărcate."""
    if not zile or _zi(m) < _zi(zile[0]):
        return None
    if isinstance(zile[0], datetime) or not isinstance(m, datetime):
        return _bara(zile, m)
    return _bara(zile, m.date())


def _desenele(ctx: Context, A, i0: int, x, y) -> tuple[str, str, int]:
    """Desenele tale (`ctx.desene`): (ce stă în cadrul prețului, etichetele liniilor orizontale pe axă, câte n-au
    putut fi puse). Fiecare desen e un grup cu datele lui (`data-desen`, prețuri de pe ecran, și indicii barelor,
    pentru mutare) și cu mânerele punctelor, arătate numai când e ales."""
    cadru, axa, afara = [], [], 0
    for d in ctx.desene:
        pts = []
        for m, p in d["puncte"]:
            pts.append((_indice(A.zile, desene.moment(m)), p))
        fel, col = d["fel"], d["culoare"]
        if fel != "orizontala" and any(k is None for k, _ in pts):
            afara += 1
            continue
        date_ = escape(json.dumps({**d, "idx": [k for k, _ in pts]}, ensure_ascii=False))
        cap = f'<g class="desen d-{fel}" data-id="{escape(d["id"])}" data-desen="{date_}">'
        xy = [(x(k) if k is not None else L, y(p)) for k, p in pts]
        maner = "".join(f'<circle class="maner" data-k="{j}" cx="{a:.1f}" cy="{b:.1f}" r="5" stroke="{col}"/>'
                        for j, (a, b) in enumerate(xy))
        if fel == "orizontala":
            yy = xy[0][1]
            axa.append(f'{cap}<line class="atins" x1="{L}" x2="{W - R}" y1="{yy:.1f}" y2="{yy:.1f}"/>'
                       f'<line x1="{L}" x2="{W - R}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{col}" stroke-width="1.4"/>'
                       f'<rect x="{W - R + 1}" y="{yy - 8:.1f}" width="{R - 4}" height="16" rx="2" fill="{col}"/>'
                       f'<text class="d-et" x="{W - R + 6}" y="{yy + 4:.1f}">{_n(pts[0][1])}</text></g>')
            continue
        (x1, y1), (x2, y2) = xy[0], xy[-1]
        if fel == "linie":
            xe, ye = x2, y2
            if d.get("prelungita") and x2 != x1:
                xe = W - R if x2 > x1 else L
                ye = y1 + (y2 - y1) * (xe - x1) / (x2 - x1)
            cadru.append(f'{cap}<line class="atins" x1="{x1:.1f}" y1="{y1:.1f}" x2="{xe:.1f}" y2="{ye:.1f}"/>'
                         f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{xe:.1f}" y2="{ye:.1f}" stroke="{col}" '
                         f'stroke-width="1.6"/>{maner}</g>')
        elif fel == "fib":
            pa, pb = pts[0][1], pts[1][1]
            g = [f'{cap}<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" '
                 f'stroke-dasharray="2 3"/>']
            for f_, v in zip((0.0,) + tehnic.FIBONACCI + (1.0,), [pb] + tehnic.fibonacci(pa, pb) + [pa]):
                g.append(f'<line class="atins" x1="{min(x1, x2):.1f}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                         f'<line x1="{min(x1, x2):.1f}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{col}" '
                         f'stroke-dasharray="5 3"/><text class="d-fib" x="{W - R - 4}" y="{y(v) - 3:.1f}" '
                         f'text-anchor="end" fill="{col}">{_n(f_ * 100, 1)}% · {_n(v)}</text>')
            cadru.append("".join(g) + maner + "</g>")
        elif fel == "dreptunghi":
            cadru.append(f'{cap}<rect x="{min(x1, x2):.1f}" y="{min(y1, y2):.1f}" width="{abs(x2 - x1):.1f}" '
                         f'height="{abs(y2 - y1):.1f}" stroke="{col}" fill="{col}" fill-opacity=".08" '
                         f'stroke-width="1.3"/>{maner}</g>')
        elif fel == "text":
            cadru.append(f'{cap}<text class="d-text" x="{x1:.1f}" y="{y1:.1f}" fill="{col}">{escape(d["text"])}</text>'
                         f'{maner}</g>')
    return (f'<g class="gt-desene">{"".join(cadru)}</g>', f'<g class="gt-desene">{"".join(axa)}</g>', afara)


def _lumanari(c: Cerere, A, i0: int, i1: int, x, y, txt: dict, pe: str) -> str:
    """Literele lumânărilor cu nume (`tehnic.lumanari`) din fereastră, și textul cu numărătoarea și ce a urmat."""
    toate = tehnic.lumanari(A.o[:i1], A.h[:i1], A.l[:i1], A.c[:i1])
    n = i1

    def dupa(i, q):
        return tehnic._p(A.tr[i + q] / A.tr[i] - 1) if i + q < n else "—"

    g = [f'<g class="gt-strat s-lum"{_ascuns("lum" in c.generate)}>']
    vazute = [m for m in toate if m.i >= i0]
    for m in vazute:
        yy = y(A.l[m.i]) + 13 if m.sens > 0 else y(A.h[m.i]) - 5
        g.append(f'<text class="lum {"lum-c" if m.sens > 0 else "lum-v"}" x="{x(m.i):.1f}" y="{yy:.1f}" '
                 f'text-anchor="middle">{LITERE_LUM[m.nume]}<title>{tehnic.NUME_LUMANARI[m.nume]}, '
                 f'{_dro(A.zile[m.i])}; după {" / ".join(map(str, DUPA_LUM))} bare, cu dividende: '
                 f'{" / ".join(dupa(m.i, q) for q in DUPA_LUM)}</title></text>')
    g.append("</g>")
    numar = {k: sum(m.nume == k for m in vazute) for k in tehnic.NUME_LUMANARI}
    urma = [m for m in toate if m.i + 20 < n]
    sus = lambda lst: sum(A.tr[m.i + 20] > A.tr[m.i] for m in lst)
    baza = range(n - 20)
    pe_nume = "; ".join(f"{tehnic.NUME_LUMANARI[k]} {_n(sus(l_), 0)} din {_n(len(l_), 0)}" for k in tehnic.NUME_LUMANARI
                        if (l_ := [m for m in urma if m.nume == k]))
    txt["lum"] = ("<b>Lumânările cu nume</b> în fereastra vizibilă, pe " + pe + ": "
                  + (", ".join(f"{tehnic.NUME_LUMANARI[k]} {v}" for k, v in numar.items() if v) or "niciuna")
                  + ". Regulile: propunerea validată pe 17.11.2026 (ciocanul și omul spânzurat, învăluirea, steaua; "
                  "„după coborâre” = închiderea sub media pe 10 bare). Pe tot istoricul încărcat, câte au fost urmate de "
                  "preț mai sus (cu dividende) după 20 de bare: " + (pe_nume or "niciuna cu 20 de bare după")
                  + (f"; toate barele: {_n(sum(A.tr[i + 20] > A.tr[i] for i in baza), 0)} din {_n(len(baza), 0)}" if baza else "")
                  + ". Descriere, nu semnal; exercițiu, netestat.")
    return "".join(g)


def _intrarea(ctx: Context, A, i0: int, i1: int, x, y, etichete: list) -> str:
    o = []
    if ctx.pret_mediu:
        o.append(f'<line class="pm" x1="{L}" x2="{W - R}" y1="{y(ctx.pret_mediu):.1f}" y2="{y(ctx.pret_mediu):.1f}">'
                 f'<title>prețul tău mediu de cumpărare: {_n(ctx.pret_mediu, 4)}</title></line>')
        etichete.append((ctx.pret_mediu, "et-pm"))
    if ctx.break_even:
        o.append(f'<line class="be" x1="{L}" x2="{W - R}" y1="{y(ctx.break_even):.1f}" y2="{y(ctx.break_even):.1f}">'
                 f'<title>break-even, cu toate costurile: {_n(ctx.break_even, 4)}</title></line>')
        etichete.append((ctx.break_even, "et-be"))
    for moment, cant, pret, suma in ctx.executii:
        k = _bara(A.zile, moment)
        if k is None or not i0 <= k < i1:
            continue
        o.append(f'<g class="cump"><circle cx="{x(k):.1f}" cy="{y(pret):.1f}" r="6"/><text x="{x(k):.1f}" '
                 f'y="{y(pret) + 4:.1f}" text-anchor="middle">C</text><title>ai cumpărat {cant} la {_n(pret, 4)} lei, '
                 f'pe {_dro(moment)}; plătit cu comisioanele {_n(suma)} lei</title></g>')
    for tip, cant, pret in ctx.ordine:
        o.append(f'<line class="ordin" x1="{L}" x2="{W - R}" y1="{y(pret):.1f}" y2="{y(pret):.1f}"/>'
                 f'<text class="et-ordin" x="{W - R - 4}" y="{y(pret) - 3:.1f}" text-anchor="end">ordin de {tip}: '
                 f'{cant} × {_n(pret, 4)}</text>')
    return "".join(o)


def _evenimentele(ctx: Context, A, i0: int, i1: int, x) -> str:
    ev = [(d, "D", "ev-div", f"data ex: dividend {_n(v, 4)} lei brut, {_dro(d)}") for d, v in ctx.ex_div]
    ev += [(d, "R", "ev-rez", f"{ce}, publicat pe {_dro(d)}") for d, ce in ctx.rezultate]
    ev += [(m, "C", "ev-cump", f"cumpărarea ta, {_dro(m)}") for m, *_ in ctx.executii]
    o = []
    for d, lit, cl, ti in ev:
        k = _bara(A.zile, d)
        if k is None or not i0 <= k < i1:
            continue
        o.append(f'<g class="{cl}"><line x1="{x(k):.1f}" x2="{x(k):.1f}" y1="{TOP}" y2="{H_PRET - 16}"/>'
                 f'<rect x="{x(k) - 7:.1f}" y="{H_PRET - 16}" width="14" height="14" rx="2"/>'
                 f'<text x="{x(k):.1f}" y="{H_PRET - 5}" text-anchor="middle">{lit}</text><title>{escape(ti)}</title></g>')
    urm = [(d, ce) for d, ce in ctx.viitoare if d > _zi(A.zile[-1])]
    if urm and i1 == len(A.zile):
        d, ce = min(urm)
        o.append(f'<g class="ev-rez"><rect x="{W - R - 74}" y="{H_PRET - 16}" width="72" height="14" rx="2"/>'
                 f'<text x="{W - R - 38}" y="{H_PRET - 5}" text-anchor="middle">R {d.day}.{d.month:02d} →</text>'
                 f'<title>urmează: {escape(ce)}, {_dro(d)} (calendarul financiar bvb.ro)</title></g>')
    return "".join(o)


def _panourile(c: Cerere, A, vis: range, x, cw: float) -> str:
    cc = A.c

    def panou(cls, serii, praguri=(), hist=None, vol=None, mil=False):
        vals = [v for ser, _ in serii for v in (ser[i] for i in vis) if v is not None]
        vals += [hist[i] for i in vis if hist and hist[i] is not None] + list(praguri)
        if vol:
            vals += [vol[i] for i in vis] + [0]
        a, b_ = (min(vals), max(vals)) if vals else (0, 1)
        if a == b_:
            a, b_ = a - 1, b_ + 1
        yy = lambda v: 6 + (H_PANOU - 10) * (b_ - v) / (b_ - a)
        g = [f'<rect class="cadru" x="{L}" y="0" width="{W - L - R}" height="{H_PANOU}"/>']
        for p in praguri:
            g.append(f'<line class="prag" x1="{L}" x2="{W - R}" y1="{yy(p):.1f}" y2="{yy(p):.1f}"/>'
                     f'<text class="axa" x="{W - R + 6}" y="{yy(p) + 4:.1f}">{_n(p, 0)}</text>')
        if vol:
            for i in vis:
                g.append(f'<rect class="v{"up" if cc[i] >= A.o[i] else "dn"}" x="{x(i) - cw / 2:.1f}" '
                         f'y="{yy(vol[i]):.1f}" width="{cw:.1f}" height="{yy(0) - yy(vol[i]):.1f}"/>')
        if hist:
            for i in vis:
                if hist[i] is not None:
                    g.append(f'<rect class="h{"up" if hist[i] >= 0 else "dn"}" x="{x(i) - cw / 2:.1f}" '
                             f'y="{min(yy(hist[i]), yy(0)):.1f}" width="{cw:.1f}" height="{abs(yy(hist[i]) - yy(0)):.1f}"/>')
        for ser, cl in serii:
            g.append(_polilinie(x, yy, ser, vis, cl))
        if not praguri:
            k = 1e6 if (mil or vol) else 1
            g.append(f'<text class="axa" x="{W - R + 6}" y="{yy(b_) + 10:.1f}">{_n(b_ / k, 1)}{" mil." if k > 1 else ""}</text>')
        return (f'<div class="gt-panou p-{cls}"{_ascuns(cls in c.panouri)}><div class="titlu-p">{PANOURI[cls]} '
                f'<span class="val" data-p="{cls}"></span></div><svg viewBox="0 0 {W} {H_PANOU}" width="{W}" '
                f'height="{H_PANOU}">{"".join(g)}<line class="cx" x1="0" x2="0" y1="0" y2="{H_PANOU}" '
                f'style="display:none"/></svg></div>')

    sk, sd = tehnic.stocastic_serie(A.h, A.l, cc)
    mc, sg = tehnic.macd(cc)
    pdi, ndi, adx = tehnic.dmi(A.h, A.l, cc)
    return "".join([
        panou("vol", [], vol=A.valoare),
        panou("rsi", [(tehnic.rsi(cc), "l-rsi")], (30, 70)),
        panou("sto", [(sk, "l-k"), (sd, "l-d")], (20, 80)),
        panou("macd", [(mc, "l-macd"), (sg, "l-sem")], (0,), hist=[a - b for a, b in zip(mc, sg)]),
        panou("adx", [(adx, "l-adx"), (pdi, "l-pdi"), (ndi, "l-ndi")], (20, 25)),
        panou("obv", [(tehnic.obv(cc, A.valoare), "l-obv")], mil=True)])


def _iso(m) -> str:
    """Momentul unei bare, cum îl ține un desen: ziua sau ziua și minutul."""
    return m.isoformat(timespec="minutes") if isinstance(m, datetime) else m.isoformat()


def _date_crucii(A, vis: range) -> list:
    cc = A.c
    m50, m200 = tehnic.sma(cc, 50), tehnic.sma(cc, 200)
    r_ = tehnic.rsi(cc)
    sk, sd = tehnic.stocastic_serie(A.h, A.l, cc)
    mc, sg = tehnic.macd(cc)
    pdi, ndi, adx = tehnic.dmi(A.h, A.l, cc)
    ob = tehnic.obv(cc, A.valoare)
    r2 = lambda v, z=2: None if v is None else round(v, z)
    return [{"d": _dro(A.zile[i]), "t": _iso(A.zile[i]), "o": r2(A.o[i], 4), "h": r2(A.h[i], 4), "l": r2(A.l[i], 4), "c": r2(cc[i], 4),
             "ch": r2((cc[i] / cc[i - 1] - 1) * 100) if i else None, "v": round(A.valoare[i]),
             "ma50": r2(m50[i]), "ma200": r2(m200[i]), "rsi": r2(r_[i], 1), "k": r2(sk[i], 1), "dd": r2(sd[i], 1),
             "macd": r2(mc[i], 3), "sem": r2(sg[i], 3), "adx": r2(adx[i], 1), "pdi": r2(pdi[i], 1),
             "ndi": r2(ndi[i], 1), "obv": r2(ob[i] / 1e6, 1)} for i in vis]


def serie_comparata(simbol: str):
    """(zilele, valorile) unui titlu de comparat: un indice BVB din buletinele lunare (`indici_bvb`; numele, fără
    deosebire între litere mari și mici: „BETPLUS” = „BETPlus”), BET din `bet-indici.json` dacă fișierul indicilor
    lipsește, altfel titlul din istoricul lui (prețul de pe ecran, fără dividende); None fără istoric."""
    nume = next((i for i in (*indici_bvb.DE_PRET, "BET-TR", "BET-TRN", "BET-XT-TR", "BET-XT-TRN", "ROTX")
                 if i.upper() == simbol.upper()), None)
    if nume:
        zv = indici_bvb.zilnic(nume)
        if zv:
            return zv
        if nume == "BET":
            b = tehnic.bet_zilnic()
            z = sorted(b)
            return z, [b[d] for d in z]
        return None
    try:
        s = tehnic.serie(simbol)
    except FileNotFoundError:
        return None
    return (s.zile, s.c) if s.zile else None


def _comparatia(c: Cerere, A, i0: int, i1: int, x) -> str:
    vis = range(i0, i1)
    baza = A.zile[i0]
    lin, lipsa = {c.simbol: [(i, (A.c[i] / A.c[i0] - 1) * 100) for i in vis]}, []
    for sim in c.cmp:
        zv = serie_comparata(sim)
        if zv is None:
            lipsa.append(sim)
            continue
        zs, vs = zv
        kb = tehnic.la_sau_inainte(zs, baza)
        if kb is None:
            lipsa.append(sim)
            continue
        pts = []
        for i in vis:
            if A.zile[i] > zs[-1]:
                break
            k = tehnic.la_sau_inainte(zs, A.zile[i])
            pts.append((i, (vs[k] / vs[kb] - 1) * 100))
        if pts:
            lin[sim] = pts
    vals = [v for p in lin.values() for _, v in p] + [0]
    a, b_ = min(vals), max(vals)
    m = (b_ - a) * 0.08 or 1
    y = _Scara(a - m, b_ + m, False)
    o = [f'<rect class="cadru" x="{L}" y="0" width="{W - L - R}" height="{H_PRET}"/>']
    for v in _repere(y.jos, y.sus, False):
        o.append(f'<line class="{"zero" if abs(v) < 1e-9 else "grila"}" x1="{L}" x2="{W - R}" y1="{y(v):.1f}" '
                 f'y2="{y(v):.1f}"/><text class="axa" x="{W - R + 6}" y="{y(v) + 4:.1f}">{_n(v, 0)}%</text>')
    o += _axa_timpului(A.zile, vis, x, (W - L - R) / (i1 - i0))
    culoare = {c.simbol: "#1f3a5f", **{s_: CULORI[k % len(CULORI)] for k, s_ in enumerate(c.cmp)}}
    for sim, pts in lin.items():
        o.append(f'<polyline points="{" ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in pts)}" fill="none" '
                 f'stroke="{culoare[sim]}" stroke-width="{2 if sim == c.simbol else 1.4}"><title>{sim}</title></polyline>')
    pus = []
    for sim, pts in sorted(lin.items(), key=lambda kv: -kv[1][-1][1]):
        ye = min(max(y(pts[-1][1]), 8), H_PRET - 8)
        if pus and ye < pus[-1] + 17:
            ye = pus[-1] + 17
        pus.append(ye)
        o.append(f'<rect x="{W - R + 1}" y="{ye - 8:.1f}" width="{R - 2}" height="16" rx="2" fill="{culoare[sim]}"/>'
                 f'<text x="{W - R + 4}" y="{ye + 4:.1f}" fill="#fff" font-size="10.5">{sim} {_n(pts[-1][1], 0)}%</text>')
    date_cmp = {sim: {str(i - i0): round(v, 1) for i, v in pts} for sim, pts in lin.items()}
    nota = ""
    if lipsa:
        nota += f'<p class="gt-nota">Fără istoric de comparat: {escape(", ".join(lipsa))}.</p>'
    opriti = [s_ for s_ in lin if s_ != c.simbol and lin[s_][-1][0] < i1 - 1]
    if opriti:
        nota += ('<p class="gt-nota">Se opresc mai devreme: ' + "; ".join(
            f"{s_} la {_dro(A.zile[lin[s_][-1][0]])}" for s_ in opriti) + ' (indicii vin din buletinul lunar bvb.ro, '
                 'publicat în luna următoare).</p>')
    return (f'{nota}<svg class="gt-cmp" viewBox="0 0 {W} {H_PRET + H_AXA}" width="{W}" height="{H_PRET + H_AXA}">'
            + "".join(o) + f'<line class="cx" x1="0" x2="0" y1="0" y2="{H_PRET}" style="display:none"/></svg>'
            f'<script type="application/json" class="gt-date-cmp">{json.dumps(date_cmp)}</script>')


def tabel_puterii(simbol: str, ctx: Context, zilnic: tehnic.Serie | None = None) -> str:
    """Întrebarea 2 din capitol (impulsul), sub grafic: randamentul pe 3, 6 și 12 luni al titlului și al sectorului, cu dividendele
    reinvestite, până la ultima ședință a titlului, și al indicilor lui, fără dividende, până la ultima lor zi."""
    z = zilnic if zilnic is not None else tehnic.serie(simbol)
    azi = z.zile[-1]
    randuri = []
    for s_ in (simbol, *ctx.sector):
        try:
            se = z if s_ == simbol else tehnic.serie(s_)
        except FileNotFoundError:
            continue
        if se.zile:
            randuri.append((s_, "", [tehnic.randament(se.zile, se.tr, tehnic._luni_inapoi(azi, k), azi) for k in (3, 6, 12)]))
    randuri.sort(key=lambda r: -(r[2][2] if r[2][2] is not None else -9))
    for i in ctx.indici:
        zv = serie_comparata(i)
        if zv:
            zs, vs = zv
            u = min(zs[-1], azi)
            randuri.append((i, f"fără dividende, la {_dro(u)}", [tehnic.randament(zs, vs, tehnic._luni_inapoi(u, k), u)
                                                                  for k in (3, 6, 12)]))
    if len(randuri) < 2:
        return ""
    celula = lambda v: f'<td class="{"plus" if v and v > 0 else "minus"}">{"—" if v is None else tehnic._p(v)}</td>'
    corp = "".join(f'<tr{" class=gt-el" if s_ == simbol else ""}><td class="st">{escape(s_)}'
                   f'{f" <small>({nota})</small>" if nota else ""}</td>{"".join(celula(v) for v in r)}</tr>'
                   for s_, nota, r in randuri)
    sectorul = ('firmele din sectorul lui (lista din fișierul firmei, aceeași ca la analiza fundamentală)' if ctx.sector
                else 'sectorul lui: lista nu e încă scrisă în fișierul firmei')
    return (f'<h3>Puterea față de piață și de sector</h3><p class="nota">Întrebarea 2 din capitolul „Analiza tehnică” (impulsul): '
            f'cât au crescut sau au scăzut (randamentul) titlul și {sectorul}, cu dividendele reinvestite, până la '
            f'{_dro(azi)}; indicii, din buletinul lunar bvb.ro. {escape(ctx.surse_cmp)}</p>'
            f'<table class="gt-putere"><thead><tr><th class="st">Titlul</th><th>3 luni</th><th>6 luni</th>'
            f'<th>12 luni</th></tr></thead><tbody>{corp}</tbody></table>')


# --- bara de butoane și pagina ---

def html(c: Cerere, ctx: Context, nume: str = "", b: Bare | None = None) -> str:
    """Graficul întreg, pentru pagina companiei: capul, butoanele, zona (`deseneaza`), perioadele."""
    bif = lambda k, ales: f' data-{k}{" checked" if ales else ""}'
    straturi = "".join(f'<label><input type="checkbox" data-s="{k}"{" checked" if k in c.straturi else ""}> {v}</label>'
                       for k, v in STRATURI.items() if k != "intrare")
    panouri = "".join(f'<label><input type="checkbox" data-p="{k}"{" checked" if k in c.panouri else ""}> {v}</label>'
                      for k, v in PANOURI.items())
    gen = "".join(f'<button type="button" class="gen{" activ" if k in c.generate else ""}" data-g="{k}">{v}</button>'
                  for k, v in GENERATE.items())
    feluri = "".join(f'<button type="button" data-fel="{k}"{" class=ales" if c.felul == k else ""}>{e}</button>'
                     for k, e in zip(FELURI, ("Lumânări", "Bare", "Linie")))
    perioade = "".join(f'<button type="button" data-perioada="{k}"{" class=ales" if c.perioada == k else ""}>{v[0]}</button>'
                       for k, v in PERIOADE.items())
    intervale = MINUTE if c.intrazi else ZILNICE
    interv = "".join(f'<option value="{k}"{" selected" if c.interval_ales == k else ""}>'
                     f'{v[0] if isinstance(v, tuple) else v}</option>' for k, v in intervale.items())
    def bife(simboluri):
        return "".join(f'<label><input type="checkbox" class="gt-cmp-bifa" value="{escape(s_)}"'
                       f'{" checked" if s_ in c.cmp else ""}> {escape(s_)}</label>' for s_ in simboluri)
    gata = (f'<b>Indicii lui</b>{bife(ctx.indici) or "<p class=mic>niciunul cu valori</p>"}'
            f'<b>Companiile cu analiza gata</b>'
            f'{bife(ctx.analizate) or "<p class=mic>încă niciuna în afară de titlul acesta</p>"}')
    sab = "".join(
        f'<div class="gt-sab"><button type="button" class="gt-sab-aplica" data-q="{escape(qs)}">{escape(n)}</button>'
        f'<button type="button" class="gt-sab-implicit{" activ" if imp else ""}" data-nume="{escape(n)}" '
        f'title="{"implicit: orice titlu se deschide cu el" if imp else "fă-l implicit"}">{"★" if imp else "☆"}</button>'
        f'<button type="button" class="gt-sab-sterge" data-nume="{escape(n)}" title="șterge șablonul">✕</button></div>'
        for n, qs, imp in ctx.sabloane) or '<p class="mic">Niciun șablon încă.</p>'
    sabloane = (f'<span class="grup meniu"><button type="button" class="deschide">Șabloane ▾</button><div class="lista">'
                f'<b>Șabloanele tale</b>{sab}<button type="button" class="gt-sab-salveaza">Salvează ce se vede…</button>'
                + ('<button type="button" class="gt-sab-implicit" data-nume="">Fără șablon implicit</button>'
                   if any(imp for _, _, imp in ctx.sabloane) else "")
                + '<p class="mic">Un șablon ține felul, intervalul, scara, indicatorii, panourile și butoanele '
                  '„Generează”; desenele rămân pe titlu.</p></div></span>')
    unelte = ("".join(f'<button type="button" data-unealta="{k}" title="{escape(tt)}"'
                      f'{" class=activ" if k == "cursor" else ""}>{s_}</button>' for k, s_, tt in UNELTE)
              + "".join(f'<button type="button" data-comut="{k}" title="{escape(tt)}">{s_}</button>'
                        for k, s_, tt in COMUTATOARE)
              + '<button type="button" class="gt-sterge-tot" title="Șterge toate desenele titlului (copia rămâne)">'
                '🗑</button>')
    culori = "".join(f'<button type="button" class="gt-culoare" data-culoare="{k}" style="background:{k}" '
                     f'title="culoarea desenului"></button>' for k in desene.CULORI)
    ales = (f'<span class="gt-ales-bara" style="display:none">Desenul ales: {culori}<label class="gt-prel">'
            f'<input type="checkbox"> prelungită la dreapta</label><button type="button" class="gt-sterge-unul">'
            f'Șterge desenul</button></span>')
    return (f'<div class="gt" data-simbol="{escape(c.simbol)}"><div class="gt-cap">'
            f'<div class="rand1"><b class="simbol">{escape(c.simbol)}</b><span class="nume">{escape(nume)}</span>'
            '<span class="gt-ohlc">D <b data-k="o"></b> M <b data-k="h"></b> m <b data-k="l"></b> Î <b data-k="c"></b> '
            '<b data-k="ch"></b> · volum <b data-k="v"></b> lei · <span data-k="zi"></span></span></div>'
            f'<div class="rand2"><span class="grup"><select class="gt-interval" title="mărimea unei bare">{interv}'
            f'</select></span><span class="grup gt-feluri">{feluri}</span>'
            f'<span class="grup meniu"><button type="button" class="deschide">Indicatori ▾</button><div class="lista">'
            f'<b>Peste preț</b>{straturi}<b>Panouri dedesubt</b>{panouri}</div></span>'
            f'<span class="grup meniu"><button type="button" class="deschide gt-b-cmp{" activ" if c.cmp else ""}">'
            f'Compară ▾</button><div class="lista lata">{gata}<div class="gata">'
            f'<button type="button" class="gt-cmp-da">Compară</button>'
            f'<button type="button" class="gt-cmp-off">Înapoi la preț</button></div>'
            f'<p class="mic">Companiile: numai cele cu analiza fundamentală gata (cererea autorului, 17.11.2026). '
            f'{escape(ctx.surse_cmp)}</p></div></span>'
            f'<span class="grup"><label class="buton-bifa"><input type="checkbox" data-s="intrare"'
            f'{" checked" if "intrare" in c.straturi else ""}> Intrarea mea și ordinele</label></span>'
            f'{sabloane}<span class="grup dreapta"><button type="button" class="gt-log{" activ" if c.log else ""}" '
            f'title="scara logaritmică: aceeași distanță pentru +10%, oriunde pe grafic">log</button>'
            f'<button type="button" class="gt-captura" title="graficul, cum se vede, ca imagine PNG">Captură</button>'
            f'<button type="button" class="gt-ecran" title="graficul pe tot ecranul (Esc: înapoi)">Ecran întreg</button>'
            f'</span></div><div class="rand3"><span class="gen-titlu">Generează:</span>{gen}{ales}</div></div>'
            f'<div class="gt-cu-unelte"><div class="gt-unelte">{unelte}</div>'
            f'<div class="gt-corp">{deseneaza(c, ctx, b)}</div></div>'
            f'<div class="gt-jos"><span class="grup gt-perioade">{perioade}</span>'
            f'<span class="mic">rotița: apropie · trasul: mută · dublu clic: toată perioada</span></div></div>')


CSS = """
.gt { border:1px solid #c9d4e2; margin:8px 0 14px; background:#fff; max-width:1240px; }
.gt:fullscreen { overflow:auto; padding:8px; }
.gt button { font:inherit; font-size:13px; border:1px solid #c9d4e2; background:#fff; padding:4px 10px; border-radius:3px;
  cursor:pointer; color:#1d2733; }
.gt button:hover { background:#eef3f9; } .gt button.ales, .gt button.activ { background:#1f3a5f; color:#fff; border-color:#1f3a5f; }
.gt button.gen.activ { background:#2a7a3a; border-color:#2a7a3a; }
.gt-cu-unelte { display:flex; } .gt-cu-unelte .gt-corp { flex:1; min-width:0; }
.gt-unelte { display:flex; flex-direction:column; gap:3px; padding:6px 4px; border-right:1px solid #dde4ed; background:#fafcfe; }
.gt .gt-unelte button { width:30px; height:30px; padding:0; font-size:15px; }
.gt .gt-unelte button[data-comut].activ { background:#e3edf9; color:#1d2733; border-color:#3a6ea5; }
.gt-ales-bara { margin-left:14px; display:inline-flex; align-items:center; gap:4px; font-size:13px; }
.gt .gt-culoare { width:18px; height:18px; padding:0; border-radius:50%; border:2px solid #fff; box-shadow:0 0 0 1px #c9d4e2; }
.gt-sab { display:flex; gap:3px; margin:2px 0; } .gt .gt-sab .gt-sab-aplica { flex:1; text-align:left; }
.gt .gt-sab-implicit.activ { background:#c07a00; border-color:#c07a00; }
.gt select { font:inherit; font-size:13px; padding:3px 6px; border:1px solid #c9d4e2; border-radius:3px; background:#fff; }
.gt-cap { padding:8px 10px 4px; background:#fafcfe; border-bottom:1px solid #dde4ed; }
.gt .rand1 { display:flex; gap:12px; align-items:baseline; margin-bottom:6px; flex-wrap:wrap; }
.gt .simbol { font-size:18px; color:#1f3a5f; } .gt .nume { color:#5a6570; font-size:12px; }
.gt-ohlc { font-variant-numeric:tabular-nums; font-size:13px; color:#5a6570; } .gt-ohlc b { color:#1d2733; margin-right:4px; }
.gt-ohlc b.plus { color:#17733a; } .gt-ohlc b.minus { color:#b42318; }
.gt .rand2, .gt .rand3 { display:flex; gap:12px; align-items:center; flex-wrap:wrap; margin-bottom:6px; }
.gt .grup { display:inline-flex; gap:3px; align-items:center; } .gt .grup.dreapta { margin-left:auto; }
.gt .buton-bifa { border:1px solid #c9d4e2; padding:3px 8px; border-radius:3px; background:#fff; font-size:13px; }
.gt .meniu { position:relative; }
.gt .lista { display:none; position:absolute; top:30px; left:0; z-index:5; background:#fff; border:1px solid #9fb3cb;
  box-shadow:0 4px 14px rgba(0,0,0,.15); padding:8px 12px; width:320px; font-size:13px; }
.gt .lista.lata { width:560px; } .gt .meniu.deschis .lista { display:block; }
.gt .lista b { display:block; margin:6px 0 2px; font-size:11px; letter-spacing:.05em; color:#5a6570; text-transform:uppercase; }
.gt .lista label { display:block; padding:2px 0; } .gt .gata { display:flex; gap:4px; margin-bottom:8px; flex-wrap:wrap; }
.gt .gen-titlu { font-weight:600; color:#5a6570; font-size:13px; } .gt .mic { font-size:12px; color:#5a6570; }
.gt-corp { position:relative; user-select:none; } .gt-corp.incarca { opacity:.55; }
.gt-gasit { padding:6px 10px; font-size:13px; background:#f1f7f1; border-bottom:1px solid #d5e6d5; }
.gt-nota { margin:0; padding:6px 10px; font-size:13px; background:#fff7e0; border-bottom:1px solid #e8d48a; }
.gt-gol { padding:30px; color:#5a6570; }
.gt-panou { border-top:1px solid #dde4ed; position:relative; }
.gt .titlu-p { position:absolute; left:14px; top:2px; font-size:11.5px; color:#5a6570; background:rgba(255,255,255,.8); }
.gt .titlu-p .val { color:#1d2733; font-variant-numeric:tabular-nums; }
.gt svg { display:block; width:100%; height:auto; font-family:"Segoe UI",sans-serif; font-size:11px; }
.gt-sursa { margin:0; padding:4px 10px; font-size:12px; color:#5a6570; border-top:1px solid #dde4ed; }
.gt-putere { border-collapse:collapse; font-variant-numeric:tabular-nums; min-width:520px; margin-bottom:10px; }
.gt-putere th { background:#1f3a5f; color:#fff; font-size:12px; padding:6px 10px; text-align:right; }
.gt-putere td { padding:5px 10px; text-align:right; border-bottom:1px solid #dde4ed; } .gt-putere .st { text-align:left; }
.gt-putere tr.gt-el td { font-weight:700; background:#eef3f9; } .gt-putere .plus { color:#17733a; } .gt-putere .minus { color:#b42318; }
.gt-jos { display:flex; gap:14px; align-items:center; padding:6px 10px; background:#fafcfe; border-top:1px solid #dde4ed; flex-wrap:wrap; }
"""

# Stilurile desenului: și în pagină, și în SVG-ul capturii (o imagine SVG nu vede stilurile paginii).
CSS_SVG = """
.cadru { fill:none; stroke:#dde4ed; } .grila { stroke:#eef1f5; } .zero { stroke:#9fb3cb; stroke-dasharray:4 3; }
.axa { fill:#5a6570; font-size:11px; } .axa-t { fill:#5a6570; text-anchor:middle; font-size:11px; }
.up { stroke:#17914a; fill:#17914a; } .dn { stroke:#d23c2e; fill:#d23c2e; } path.up, path.dn { fill:none; stroke-width:1.3; }
.vup { fill:#17914a; opacity:.45; } .vdn { fill:#d23c2e; opacity:.45; } .hup { fill:#17914a; opacity:.5; } .hdn { fill:#d23c2e; opacity:.5; }
.l-pret { stroke:#1f3a5f; stroke-width:1.6; }
.l-ma50 { stroke:#e08a00; stroke-width:1.3; } .l-ma200 { stroke:#7a3ab0; stroke-width:1.3; } .gros { stroke-width:2.2; }
.l-boll { stroke:#3a7ab0; stroke-width:1; } .l-ten { stroke:#1a73e8; stroke-width:1; } .l-kij { stroke:#b0402c; stroke-width:1; }
.l-ichA { stroke:#17914a; stroke-width:.8; } .l-ichB { stroke:#d23c2e; stroke-width:.8; } .nor { fill:#7fb3d5; fill-opacity:.18; }
.sar-sus { fill:#17914a; } .sar-jos { fill:#d23c2e; }
.lt-sus { stroke:#17914a; stroke-width:2; } .lt-jos { stroke:#d23c2e; stroke-width:2; }
.sr-s { stroke:#17914a; stroke-width:1.4; stroke-dasharray:8 4; } .sr-r { stroke:#d23c2e; stroke-width:1.4; stroke-dasharray:8 4; }
.et-sr, .et-fib, .et-fig, .et-iesire, .et-ordin { paint-order:stroke; stroke:#fff; stroke-width:3px; font-size:11px; }
.et-sr { fill:#1d2733; font-weight:600; } .fib { stroke:#b08a00; stroke-width:1; } .fib-m { stroke:#b08a00; stroke-dasharray:3 3; }
.et-fib { fill:#8a6d00; } .fig { fill:none; stroke:#1a73e8; stroke-width:2; } .et-fig { fill:#1a73e8; font-weight:600; }
.rupt { fill:#fff; stroke:#1a73e8; stroke-width:2; } .cap { fill:#7a3ab0; }
.desen .maner { display:none; fill:#fff; stroke-width:2; cursor:move; } .desen.ales .maner { display:inline; }
.desen .atins { stroke:transparent; stroke-width:10; cursor:pointer; } .desen line, .desen rect, .desen text { cursor:pointer; }
.desen.ales line:not(.atins), .desen.ales rect { filter:drop-shadow(0 0 2px #1a73e8); }
.d-et { fill:#fff; font-size:11px; font-weight:600; } .d-fib { font-size:10.5px; paint-order:stroke; stroke:#fff; stroke-width:3px; }
.d-text { font-size:13px; font-weight:600; paint-order:stroke; stroke:#fff; stroke-width:3px; }
.gt-provizoriu { pointer-events:none; } .gt-provizoriu text { font-size:12px; font-weight:600; fill:#1f5fbf; paint-order:stroke; stroke:#fff; stroke-width:3px; }
.lum { font-size:10px; font-weight:700; paint-order:stroke; stroke:#fff; stroke-width:2px; }
.lum-c { fill:#17914a; } .lum-v { fill:#d23c2e; }
.iesire { stroke:#b42318; stroke-width:1.6; stroke-dasharray:2 3; } .et-iesire { fill:#b42318; font-weight:600; }
.pm { stroke:#2a7a3a; stroke-width:1.4; stroke-dasharray:6 4; } .be { stroke:#b0402c; stroke-width:1.4; stroke-dasharray:6 4; }
.cump circle { fill:#2a7a3a; stroke:#fff; stroke-width:1.5; } .cump text { fill:#fff; font-weight:700; font-size:10px; }
.ordin { stroke:#1a73e8; stroke-dasharray:4 2; stroke-width:1.4; } .et-ordin { fill:#1a73e8; font-weight:600; }
.ev-div line { stroke:#8a6d1f; stroke-dasharray:2 3; } .ev-div rect { fill:#8a6d1f; }
.ev-rez line { stroke:#1a73e8; stroke-dasharray:2 3; } .ev-rez rect { fill:#1a73e8; }
.ev-cump line { stroke:#2a7a3a; stroke-dasharray:2 3; } .ev-cump rect { fill:#2a7a3a; }
.ev-div text, .ev-rez text, .ev-cump text { fill:#fff; font-weight:700; font-size:10px; }
.et-ultim rect { fill:#1f3a5f; } .et-pm rect { fill:#2a7a3a; } .et-be rect { fill:#b0402c; }
.et-ultim text, .et-pm text, .et-be text { fill:#fff; font-weight:600; font-size:11px; }
.l-rsi { stroke:#7a3ab0; } .l-k { stroke:#1a73e8; } .l-d { stroke:#e08a00; } .l-macd { stroke:#1a73e8; } .l-sem { stroke:#e08a00; }
.l-adx { stroke:#1d2733; stroke-width:1.5; } .l-pdi { stroke:#17914a; } .l-ndi { stroke:#d23c2e; } .l-obv { stroke:#1f3a5f; }
.prag { stroke:#c9d4e2; stroke-dasharray:3 3; }
.gt-cruce, .cx { pointer-events:none; } .gt-cruce line, .cx { stroke:#5a6570; stroke-dasharray:3 3; }
.cy-et { fill:#5a6570; } .cy-txt { fill:#fff; font-size:11px; }
"""

JS = r"""
(function () {
  var W = %(W)d, CSS_SVG = %(css_svg)s;
  function q(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function nr(v, z) {
    if (v === null || v === undefined) return "—";
    var s = Math.abs(v).toFixed(z === undefined ? 2 : z).split(".");
    s[0] = s[0].replace(/(\d)(?=(\d{3})+$)/g, "$1.");
    return (v < 0 ? "−" : "") + s.join(",");
  }
  q(".gt").forEach(function (gt) {
    var corp = gt.querySelector(".gt-corp"), zona, date, dcmp, cerere;
    function citeste() {
      zona = corp.querySelector(".gt-zona");
      cerere = new URLSearchParams(zona.dataset.cerere || "");
      var d = zona.querySelector(".gt-date"); date = d ? JSON.parse(d.textContent) : [];
      var c = zona.querySelector(".gt-date-cmp"); dcmp = c ? JSON.parse(c.textContent) : null;
      q(".gt-perioade button", gt).forEach(function (b) { b.classList.toggle("ales", b.dataset.perioada === cerere.get("perioada")); });
      leaga();
      dupaDesen();
      arata(date.length - 1);
    }
    function lista(k) { var v = cerere.get(k); return v ? v.split(",") : []; }
    function cere(schimb, nou) {
      Object.keys(schimb).forEach(function (k) {
        if (schimb[k] === null || schimb[k] === "") cerere.delete(k); else cerere.set(k, schimb[k]);
      });
      if (nou) { cerere.delete("bare"); cerere.delete("sfarsit"); }
      corp.classList.add("incarca");
      fetch("/grafic?" + cerere.toString()).then(function (r) { return r.text(); }).then(function (t) {
        corp.innerHTML = t; corp.classList.remove("incarca"); citeste();
      });
    }
    function bifa(k, val, pe) {
      var l = lista(k), i = l.indexOf(val);
      if (pe && i < 0) l.push(val); if (!pe && i >= 0) l.splice(i, 1);
      cerere.set(k, l.join(","));
    }
    function arata(i) {
      var z = date[i]; if (!z) return;
      ["o", "h", "l", "c"].forEach(function (k) { gt.querySelector('[data-k="' + k + '"]').textContent = nr(z[k], z[k] < 1 ? 4 : 2); });
      var ch = gt.querySelector('[data-k="ch"]');
      ch.textContent = z.ch === null ? "" : (z.ch >= 0 ? "+" : "") + nr(z.ch) + "%%";
      ch.className = z.ch >= 0 ? "plus" : "minus";
      gt.querySelector('[data-k="v"]').textContent = nr(z.v, 0);
      var t = z.d;
      if (dcmp) {
        t += " · " + Object.keys(dcmp).map(function (s) { var v = dcmp[s][String(i)];
          return s + " " + (v === undefined ? "—" : (v >= 0 ? "+" : "") + nr(v, 1) + "%%"); }).join(" · ");
      } else { t += " · MA50 " + nr(z.ma50) + " · MA200 " + nr(z.ma200); }
      gt.querySelector('[data-k="zi"]').textContent = t;
      var val = {vol: nr(z.v / 1e6, 2) + " mil. lei", rsi: nr(z.rsi, 1), sto: "%%K " + nr(z.k, 1) + " · %%D " + nr(z.dd, 1),
                 macd: nr(z.macd, 3) + " · semnal " + nr(z.sem, 3),
                 adx: nr(z.adx, 1) + " · +DI " + nr(z.pdi, 1) + " · −DI " + nr(z.ndi, 1), obv: nr(z.obv, 1) + " mil. lei"};
      q(".val", zona).forEach(function (s) { s.textContent = val[s.dataset.p]; });
    }
    var trage = null;
    function indice(ev, svg) {
      var r = svg.getBoundingClientRect(), x = (ev.clientX - r.left) * W / r.width;
      return Math.max(0, Math.min(date.length - 1, Math.floor((x - +zona.dataset.l) / +zona.dataset.bw)));
    }
    function muta(ev) {
      var svg = ev.currentTarget, i = indice(ev, svg), cx = +zona.dataset.l + (i + 0.5) * +zona.dataset.bw;
      q(".cx", zona).forEach(function (l) { l.setAttribute("x1", cx); l.setAttribute("x2", cx); l.style.display = ""; });
      var cr = zona.querySelector(".gt-cruce");
      if (cr && svg.classList.contains("gt-pret")) {
        var r = svg.getBoundingClientRect(), y = (ev.clientY - r.top) * W / r.width, d = svg.dataset;
        var f = +d.sus - (y - +d.top) / +d.hp * (+d.sus - +d.jos), pret = d.log === "1" ? Math.exp(f) : f;
        cr.style.display = "";
        q("line", cr).forEach(function (l) { if (l.classList.contains("cx")) { l.setAttribute("x1", cx); l.setAttribute("x2", cx); }
          else { l.setAttribute("y1", y); l.setAttribute("y2", y); } });
        cr.querySelector(".cy-et").setAttribute("y", y - 8);
        var t = cr.querySelector(".cy-txt"); t.setAttribute("y", y + 4); t.textContent = nr(pret, pret < 1 ? 4 : 2);
      } else if (cr) { cr.style.display = "none"; }
      arata(i);
    }
    function iese() {
      q(".cx", zona).forEach(function (l) { l.style.display = "none"; });
      var cr = zona.querySelector(".gt-cruce"); if (cr) cr.style.display = "none";
      arata(date.length - 1);
    }
    var roata = null;
    function leaga() {
      q("svg", zona).forEach(function (s) {
        s.addEventListener("mousemove", muta); s.addEventListener("mouseleave", iese);
        s.addEventListener("wheel", function (ev) {
          ev.preventDefault();
          var n = +zona.dataset.n, total = +zona.dataset.total, sf = total - +zona.dataset.i1;
          var nou = Math.max(10, Math.min(total, Math.round(n * (ev.deltaY > 0 ? 1.25 : 0.8))));
          cerere.set("bare", nou); cerere.set("sfarsit", sf);
          clearTimeout(roata); roata = setTimeout(function () { cere({}); }, 250);
        }, {passive: false});
        s.addEventListener("mousedown", function (ev) {
          if (unealta !== "cursor" || (ev.target.closest && ev.target.closest(".desen") && !ascunse)) return;
          trage = {x: ev.clientX, svg: s}; });
        s.addEventListener("dblclick", function (ev) {
          if (ev.target.closest && ev.target.closest(".desen")) return;
          cere({}, true); });
      });
    }
    document.addEventListener("mouseup", function (ev) {
      if (!trage) return;
      var r = trage.svg.getBoundingClientRect(), dx = (ev.clientX - trage.x) * W / r.width; trage = null;
      var bare = Math.round(dx / +zona.dataset.bw);
      if (Math.abs(bare) < 1) return;
      var total = +zona.dataset.total, sf = Math.max(0, total - +zona.dataset.i1 + bare);
      cere({bare: zona.dataset.n, sfarsit: Math.min(sf, total - 10)});
    });
    function vizibil(sel, da) { q(sel, zona).forEach(function (g) { g.style.display = da ? "" : "none"; }); }
    q("input[data-s]", gt).forEach(function (c) { c.onchange = function () {
      bifa("s", c.dataset.s, c.checked);
      vizibil(".s-" + c.dataset.s + ", .s-" + c.dataset.s + "-et", c.checked);
      if (c.dataset.s === "intrare") cere({}); }; });
    q("input[data-p]", gt).forEach(function (c) { c.onchange = function () {
      bifa("p", c.dataset.p, c.checked); vizibil(".p-" + c.dataset.p, c.checked); }; });
    q("button.gen", gt).forEach(function (b) { b.onclick = function () {
      var pe = !b.classList.contains("activ"); b.classList.toggle("activ", pe); bifa("g", b.dataset.g, pe);
      vizibil(".s-" + b.dataset.g + ", .g-" + b.dataset.g, pe);
      if (b.dataset.g === "iesire") cere({}); }; });   // pragul poate schimba scara
    q(".gt-feluri button", gt).forEach(function (b) { b.onclick = function () {
      q(".gt-feluri button", gt).forEach(function (x) { x.classList.toggle("ales", x === b); });
      cerere.set("felul", b.dataset.fel); q(".gt-fel", zona).forEach(function (g) {
        g.style.display = g.classList.contains("f-" + b.dataset.fel) ? "" : "none"; }); }; });
    q(".gt-perioade button", gt).forEach(function (b) { b.onclick = function () {
      var intrazi = b.dataset.perioada === "1Z" || b.dataset.perioada === "5Z";
      var vechi = cerere.get("perioada"), era = vechi === "1Z" || vechi === "5Z";
      // pagina se reîncarcă; ancora merge în `href`, nu în `search`, unde „#” s-ar codifica și ar strica perioada
      if (intrazi !== era) location.href = location.pathname + "?simbol=" + encodeURIComponent(gt.dataset.simbol) +
        "&perioada=" + b.dataset.perioada + "#pretul";
      else cere({perioada: b.dataset.perioada, interval: null}, true); }; });
    gt.querySelector(".gt-interval").onchange = function (ev) { cere({interval: ev.target.value}, true); };
    gt.querySelector(".gt-log").onclick = function (ev) {
      var pe = !ev.target.classList.contains("activ"); ev.target.classList.toggle("activ", pe); cere({log: pe ? "1" : null}); };
    function compara(lst) {
      gt.querySelector(".gt-b-cmp").classList.toggle("activ", !!lst);
      q(".gt-cmp-bifa", gt).forEach(function (b) { b.checked = !!lst && lst.split(",").indexOf(b.value) >= 0; });
      cere({cmp: lst || null});
    }
    gt.querySelector(".gt-cmp-da").onclick = function () {
      compara(q(".gt-cmp-bifa", gt).filter(function (b) { return b.checked; }).map(function (b) { return b.value; }).join(",")); };
    gt.querySelector(".gt-cmp-off").onclick = function () { compara(""); };
    q(".meniu .deschide", gt).forEach(function (b) { b.onclick = function (e) {
      e.stopPropagation(); var m = b.parentNode, o = m.classList.contains("deschis");
      q(".meniu").forEach(function (x) { x.classList.remove("deschis"); }); if (!o) m.classList.add("deschis"); }; });
    q(".lista", gt).forEach(function (l) { l.onclick = function (e) { e.stopPropagation(); }; });
    document.addEventListener("click", function () { q(".meniu", gt).forEach(function (x) { x.classList.remove("deschis"); }); });
    gt.querySelector(".gt-ecran").onclick = function () {
      if (document.fullscreenElement) document.exitFullscreen(); else gt.requestFullscreen(); };
    gt.querySelector(".gt-captura").onclick = function () {
      var svgs = q("svg", zona).filter(function (s) { return s.getBoundingClientRect().height > 0; });
      var h = svgs.reduce(function (a, s) { return a + s.viewBox.baseVal.height; }, 40);
      var cv = document.createElement("canvas"); cv.width = W * 2; cv.height = h * 2;
      var cx = cv.getContext("2d"); cx.scale(2, 2); cx.fillStyle = "#fff"; cx.fillRect(0, 0, W, h);
      cx.fillStyle = "#1d2733"; cx.font = "13px Segoe UI, sans-serif";
      cx.fillText(gt.dataset.simbol + " · " + zona.querySelector(".gt-sursa").textContent, 10, 22);
      var y = 40, k = 0;
      svgs.forEach(function (s, j) {
        var c = s.cloneNode(true), st = document.createElementNS("http://www.w3.org/2000/svg", "style");
        st.textContent = CSS_SVG; c.insertBefore(st, c.firstChild);
        c.setAttribute("width", W); c.setAttribute("height", s.viewBox.baseVal.height);
        var img = new Image(), yy = y; y += s.viewBox.baseVal.height;
        img.onload = function () {
          cx.drawImage(img, 0, yy); k++;
          if (k === svgs.length) {
            var a = document.createElement("a"), d = new Date(), p = function (v) { return ("0" + v).slice(-2); };
            a.download = gt.dataset.simbol + "-grafic-" + d.getDate() + "." + p(d.getMonth() + 1) + "." + d.getFullYear() +
              "_" + p(d.getHours()) + "." + p(d.getMinutes()) + ".png";
            a.href = cv.toDataURL("image/png"); a.click();
          }
        };
        img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(c));
      });
    };
    // --- desenele de mână și șabloanele (tranșa a doua; desene.py, adresele /desene și /sabloane) ---
    var unealta = "cursor", ales = null, inapoi = [], prov = null;
    var magnet = localStorage.getItem("gt-magnet") === "1", ascunse = localStorage.getItem("gt-ascunse") === "1";
    var FIB = [0, 0.236, 0.382, 0.5, 0.618, 0.786, 1];
    function svgPret() { return zona.querySelector("svg.gt-pret"); }
    function pretLa(yv) { var d = svgPret().dataset, f = +d.sus - (yv - +d.top) / +d.hp * (+d.sus - +d.jos);
      return d.log === "1" ? Math.exp(f) : f; }
    function yLa(p) { var d = svgPret().dataset, f = d.log === "1" ? Math.log(p) : p;
      return +d.top + +d.hp * (+d.sus - f) / (+d.sus - +d.jos); }
    function xLa(j) { return +zona.dataset.l + (j + 0.5) * +zona.dataset.bw; }
    function punct(ev, faraMagnet) {
      var svg = svgPret(), r = svg.getBoundingClientRect(), k = W / r.width;
      var xv = (ev.clientX - r.left) * k, yv = (ev.clientY - r.top) * k;
      var j = Math.max(0, Math.min(date.length - 1, Math.floor((xv - +zona.dataset.l) / +zona.dataset.bw)));
      var z = date[j], p = pretLa(yv);
      if (magnet && !faraMagnet) {
        var bun = null;
        ["o", "h", "l", "c"].forEach(function (c) { var v = z[c]; if (v === null || v === undefined) return;
          if (bun === null || Math.abs(yLa(v) - yv) < Math.abs(yLa(bun) - yv)) bun = v; });
        if (bun !== null) p = bun;
      }
      return {j: j, x: xLa(j), y: yLa(p), t: z.t, p: Math.round(p * 1e4) / 1e4};
    }
    function nou() { return "d" + Date.now().toString(36) + Math.floor(Math.random() * 1296).toString(36); }
    function zile(a, b) { return Math.round((new Date(b.slice(0, 10)) - new Date(a.slice(0, 10))) / 864e5); }
    function forma(fel, a, b, culoare) {     // forma provizorie, în pixelii SVG-ului
      var c = culoare || "#1f5fbf", s = "";
      if (fel === "linie") s = '<line x1="' + a.x + '" y1="' + a.y + '" x2="' + b.x + '" y2="' + b.y + '" stroke="' + c + '" stroke-width="1.6"/>';
      if (fel === "dreptunghi" || fel === "masura")
        s = '<rect x="' + Math.min(a.x, b.x) + '" y="' + Math.min(a.y, b.y) + '" width="' + Math.abs(b.x - a.x) + '" height="' +
            Math.abs(b.y - a.y) + '" stroke="' + c + '" fill="' + c + '" fill-opacity=".1"' + (fel === "masura" ? ' stroke-dasharray="3 2"' : "") + '/>';
      if (fel === "masura") {
        var dp = b.p - a.p, pc = dp / a.p * 100;
        s += '<text x="' + (a.x + b.x) / 2 + '" y="' + (Math.max(a.y, b.y) + 16) + '" text-anchor="middle">' + (dp >= 0 ? "+" : "") +
             nr(dp) + " lei · " + (pc >= 0 ? "+" : "") + nr(pc) + "%% · " + (b.j - a.j) + " bare · " + zile(a.t, b.t) + " zile</text>";
      }
      if (fel === "fib") {
        s = '<line x1="' + a.x + '" y1="' + a.y + '" x2="' + b.x + '" y2="' + b.y + '" stroke="' + c + '" stroke-dasharray="2 3"/>';
        FIB.forEach(function (f) { var v = b.p + (a.p - b.p) * f, y = yLa(v);
          s += '<line x1="' + Math.min(a.x, b.x) + '" x2="' + (W - 78) + '" y1="' + y + '" y2="' + y + '" stroke="' + c + '" stroke-dasharray="5 3"/>' +
               '<text x="' + (W - 82) + '" y="' + (y - 3) + '" text-anchor="end">' + nr(f * 100, 1) + "%% · " + nr(v) + "</text>"; });
      }
      return s;
    }
    function provizoriu(s) {
      var svg = svgPret(); if (!svg) return;
      var g = svg.querySelector(".gt-provizoriu");
      if (!g) { g = document.createElementNS("http://www.w3.org/2000/svg", "g"); g.setAttribute("class", "gt-provizoriu"); svg.appendChild(g); }
      g.innerHTML = s || "";
    }
    function trimite(cale, campuri, invers) {
      return fetch(cale, {method: "POST", body: new URLSearchParams(campuri)})
        .then(function (r) { return r.json().then(function (j) { return [r.ok, j]; }); })
        .then(function (x) {
          if (!x[0]) { alert("Nu s-a salvat: " + x[1].eroare); return false; }
          if (invers) { inapoi.push(invers); if (inapoi.length > 50) inapoi.shift(); }
          return true;
        });
    }
    function schimba(campuri, invers) {
      campuri.simbol = gt.dataset.simbol;
      return trimite("/desene", campuri, invers ? Object.assign({simbol: gt.dataset.simbol}, invers) : null)
        .then(function (ok) { if (ok) cere({}); });
    }
    function curat(d) { var c = Object.assign({}, d); delete c.idx; return c; }
    function desenul(id) { var g = zona.querySelector('.desen[data-id="' + id + '"]'); return g ? JSON.parse(g.dataset.desen) : null; }
    function pune(d, vechi) {
      schimba({actiune: "pune", desen: JSON.stringify(curat(d))},
              vechi ? {actiune: "pune", desen: JSON.stringify(curat(vechi))} : {actiune: "sterge", id: d.id});
    }
    function alege(id) {
      ales = id;
      q(".desen", zona).forEach(function (g) { g.classList.toggle("ales", g.dataset.id === id); });
      var d = id ? desenul(id) : null, bara = gt.querySelector(".gt-ales-bara");
      bara.style.display = d ? "" : "none";
      if (d) { var pr = bara.querySelector(".gt-prel"); pr.style.display = d.fel === "linie" ? "" : "none";
               pr.querySelector("input").checked = !!d.prelungita; }
    }
    function alegeUnealta(u) {
      unealta = u; provizoriu("");
      q("[data-unealta]", gt).forEach(function (b) { b.classList.toggle("activ", b.dataset.unealta === u); });
      var s = svgPret(); if (s) s.style.cursor = u === "cursor" ? "" : "crosshair";
    }
    function dupaDesen() {                    // la fiecare desen nou al zonei: ascunse, alegerea, unealta
      q(".gt-desene", zona).forEach(function (g) { g.style.display = ascunse ? "none" : ""; });
      if (ales && !desenul(ales)) ales = null;
      alege(ales); alegeUnealta(unealta);
      var s = svgPret(); if (s && !s.dataset.legat) { s.dataset.legat = "1"; s.addEventListener("mousedown", jos); }
    }
    function jos(ev) {
      if (ev.button !== 0) return;
      provizoriu("");
      var a = punct(ev);
      if (unealta === "cursor") {
        var g = ev.target.closest ? ev.target.closest(".desen") : null;
        if (!g || ascunse) { alege(null); return; }
        alege(g.dataset.id); ev.preventDefault();
        prov = {fel: "muta", g: g, d: JSON.parse(g.dataset.desen), k: ev.target.classList.contains("maner") ? +ev.target.dataset.k : null,
                start: punct(ev, true)};
        return;
      }
      ev.preventDefault();
      if (unealta === "orizontala") { pune({id: nou(), fel: "orizontala", puncte: [[a.t, a.p]]}); alegeUnealta("cursor"); return; }
      if (unealta === "text") {
        var s = prompt("Textul de pe grafic:");
        if (s && s.trim()) pune({id: nou(), fel: "text", puncte: [[a.t, a.p]], text: s});
        alegeUnealta("cursor"); return;
      }
      prov = {fel: unealta, a: a, b: a};
    }
    function mutat(ev) {                      // desenul mutat: punctele noi și cât s-a mișcat pe ecran
      var d = prov.d, n = punct(ev, prov.k === null), s = prov.start, dj = n.j - s.j, log = svgPret().dataset.log === "1";
      var el = zona.querySelector(".gt-timpi"), timpi = el ? JSON.parse(el.textContent) : [];
      var pts = d.puncte.map(function (p, i) {
        if (prov.k !== null) return i === prov.k ? [n.t, n.p] : p;
        var idx = d.idx[i], t = p[0];
        if (idx !== null && timpi.length) t = timpi[Math.max(0, Math.min(timpi.length - 1, idx + dj))];
        var pret = log ? p[1] * n.p / s.p : p[1] + n.p - s.p;
        return [t, Math.round(pret * 1e4) / 1e4];
      });
      return {puncte: pts, dx: n.x - s.x, dy: n.y - s.y, n: n};
    }
    document.addEventListener("mousemove", function (ev) {
      if (!prov) return;
      if (prov.fel === "muta") {
        var m = mutat(ev);
        if (prov.k === null || prov.d.puncte.length === 1) {
          prov.g.setAttribute("transform", "translate(" + (prov.d.fel === "orizontala" ? 0 : m.dx) + "," + m.dy + ")");
        } else {
          var alt = prov.g.querySelector('.maner[data-k="' + (1 - prov.k) + '"]');
          prov.g.style.opacity = ".25";
          provizoriu(forma(prov.d.fel, {x: +alt.getAttribute("cx"), y: +alt.getAttribute("cy"), p: prov.d.puncte[1 - prov.k][1]}, m.n, prov.d.culoare));
        }
        return;
      }
      prov.b = punct(ev);
      provizoriu(forma(prov.fel, prov.a, prov.b));
    });
    document.addEventListener("mouseup", function (ev) {
      if (!prov) return;
      var p = prov;
      if (p.fel === "muta") {
        var m = mutat(ev); prov = null;
        if (Math.abs(m.dx) < 2 && Math.abs(m.dy) < 2) { p.g.removeAttribute("transform"); p.g.style.opacity = ""; provizoriu(""); return; }
        pune(Object.assign(curat(p.d), {puncte: m.puncte}), p.d);
        return;
      }
      prov = null;
      var a = p.a, b = p.b;
      if (Math.abs(b.x - a.x) < 3 && Math.abs(b.y - a.y) < 3) { provizoriu(""); return; }
      if (p.fel === "masura") { alegeUnealta("cursor"); provizoriu(forma("masura", a, b)); return; }
      provizoriu("");
      pune({id: nou(), fel: p.fel, puncte: [[a.t, a.p], [b.t, b.p]], prelungita: false});
      alegeUnealta("cursor");
    });
    document.addEventListener("keydown", function (ev) {
      var tag = (document.activeElement || {}).tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (ev.key === "Escape") { prov = null; provizoriu(""); alegeUnealta("cursor"); alege(null); }
      if (ev.key === "Delete" && ales) {
        var d = desenul(ales); if (!d) return; ev.preventDefault(); ales = null;
        schimba({actiune: "sterge", id: d.id}, {actiune: "pune", desen: JSON.stringify(curat(d))});
      }
      if ((ev.ctrlKey || ev.metaKey) && (ev.key === "z" || ev.key === "Z") && inapoi.length) {
        ev.preventDefault(); var op = inapoi.pop(); trimite("/desene", op, null).then(function (ok) { if (ok) cere({}); });
      }
    });
    q("[data-unealta]", gt).forEach(function (b) { b.onclick = function () { alegeUnealta(b.dataset.unealta); }; });
    function comut(k, pe) {
      gt.querySelector('[data-comut="' + k + '"]').classList.toggle("activ", pe);
      localStorage.setItem(k === "magnet" ? "gt-magnet" : "gt-ascunse", pe ? "1" : "0");
    }
    comut("magnet", magnet); comut("ascunde", ascunse);
    gt.querySelector('[data-comut="magnet"]').onclick = function () { magnet = !magnet; comut("magnet", magnet); };
    gt.querySelector('[data-comut="ascunde"]').onclick = function () { ascunse = !ascunse; comut("ascunde", ascunse); dupaDesen(); };
    gt.querySelector(".gt-sterge-tot").onclick = function () {
      if (confirm("Ștergi toate desenele de pe " + gt.dataset.simbol + "? Nu se mai poate anula din pagină; copia fișierului rămâne în date/desene/copii."))
        { inapoi = []; ales = null; schimba({actiune: "sterge_tot"}, null); }
    };
    q(".gt-culoare", gt).forEach(function (b) { b.onclick = function () {
      var d = ales && desenul(ales); if (d && d.culoare !== b.dataset.culoare) pune(Object.assign(curat(d), {culoare: b.dataset.culoare}), d); }; });
    gt.querySelector(".gt-prel input").onchange = function (ev) {
      var d = ales && desenul(ales); if (d) pune(Object.assign(curat(d), {prelungita: ev.target.checked}), d); };
    gt.querySelector(".gt-sterge-unul").onclick = function () {
      var d = ales && desenul(ales); if (!d) return; ales = null;
      schimba({actiune: "sterge", id: d.id}, {actiune: "pune", desen: JSON.stringify(curat(d))}); };
    function reincarca() { location.search = "?" + cerere.toString(); }
    q(".gt-sab-aplica", gt).forEach(function (b) { b.onclick = function () {
      location.search = "?simbol=" + gt.dataset.simbol + "&perioada=" + cerere.get("perioada") + "&" + b.dataset.q; }; });
    gt.querySelector(".gt-sab-salveaza").onclick = function () {
      var n = prompt("Numele șablonului (ține felul, intervalul, scara, indicatorii, panourile, butoanele „Generează”):");
      if (n && n.trim()) trimite("/sabloane", {actiune: "salveaza", nume: n, cerere: cerere.toString()}, null).then(function (ok) { if (ok) reincarca(); });
    };
    q(".gt-sab-implicit", gt).forEach(function (b) { b.onclick = function () {
      trimite("/sabloane", {actiune: "implicit", nume: b.dataset.nume}, null).then(function (ok) { if (ok) reincarca(); }); }; });
    q(".gt-sab-sterge", gt).forEach(function (b) { b.onclick = function () {
      if (confirm("Ștergi șablonul „" + b.dataset.nume + "”?"))
        trimite("/sabloane", {actiune: "sterge", nume: b.dataset.nume}, null).then(function (ok) { if (ok) reincarca(); }); }; });
    citeste();
  });
})();
""" % {"W": W, "css_svg": json.dumps(CSS_SVG)}
