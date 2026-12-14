"""Istoricul contului: ce ai cumpărat și ce ai vândut, cu totalurile, profitul sau pierderea și cupoanele încasate.

Cererea autorului (9.11.2026): pe „Portofoliu”, un buton care deschide istoricul, „ce am cumpărat/vândut, cu preț total
cumpărare/vânzare și profit/pierdere, iar în plus la Fidelis și rubrica cu venituri din cupoane; așa știu ce am făcut
în timp și poate mă ajută informația pentru achizițiile noi”.

Sursa: execuțiile din API (`Activity`, „Buy” și „Sell”), păstrate în instantaneul portofoliului
(`portofoliu.din_api`, cheia `operatii`). Totalul unei operații e cel al platformei (`Ammount`, cu comisionul ei
real), nu unul refăcut: la acțiuni și ETF-uri, profilul de cost e al v2.

- **Profitul unei vânzări** = încasat − costul titlurilor vândute, după **costul mediu** (ca „Cost mediu” din platformă):
  costul mediu = totalul plătit pe titlurile ținute / câte sunt; o vânzare scoate din cost titlurile vândute × costul
  mediu, iar costul mediu al celor rămase nu se schimbă. La Fidelis, încasatul cuprinde dobânda primită de la
  cumpărător, iar costul, dobânda plătită la cumpărare; cupoanele sunt separat.
- **Profitul operațional** (cererea autorului, 10.11.2026: „cât e profitul operațional și cât e partea cuponului, ca
  altfel cum faci predicții pe profit operațional?”) = profitul vânzării − dobânda din preț. La acțiuni și ETF-uri,
  dobânda e zero: profitul operațional = profitul vânzării.
- **Dobânda din preț** (numai Fidelis), la fiecare vânzare = dobânda primită de la cumpărător − dobânda plătită la
  cumpărare pe titlurile vândute (după costul mediu, ca prețul). Dobânda pe titlu = brutul − netul execuției; fără net,
  dobânda acumulată din calendar la decontare (`dobanda.dobanda_acumulata`). Intră, cu cupoanele plătite, în coloana
  „cupoane încasate”: e partea de cupon a câștigului.
- **Procentul** de lângă fiecare sumă = suma / costul titlurilor vândute (după costul mediu); fără vânzări, / plătit.
- **Cupoanele încasate** (numai Fidelis): din calendarul emisiunii, nu din `Activity` (pe contul real, niciun rând de
  cupon până acum): pe fiecare cumpărare, potrivită cu vânzările în ordinea cumpărărilor (primul intrat, primul ieșit),
  cupoanele care îi revin între decontarea cumpărării și a vânzării (`calculator.cupoane_incasate`), plătite până azi;
  lei = titlurile × cuponul în lei.
- O vânzare cu mai multe titluri decât au intrat în istoric (cumpărate înainte de fereastra citită din API) n-are
  profit: se spune, nu se ghicește.

`py -m mymoneylab.istoric`, cu `src` pe PYTHONPATH: istoricul din instantaneul salvat, ca text.
"""
import sys
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

from mymoneylab import calculator, dobanda, emisiuni, zile_bursa
from mymoneylab.forma import zi_ro
from mymoneylab.raport import _n


def in_ordine(*a, **k):
    from mymoneylab import portofoliu      # aici: `portofoliu` importă `istoric`
    return portofoliu.in_ordine(*a, **k)

CUMPARARE, VANZARE = "cumparare", "vanzare"
_BAN = Decimal("0.01")


@dataclass(frozen=True)
class Operatie:
    numar: str
    simbol: str
    sens: str                      # CUMPARARE sau VANZARE
    ora: datetime
    cantitate: int
    pret: Decimal                  # brutul pe titlu (`Activity.Price`; la Fidelis, cu dobânda)
    net: Decimal | None            # prețul fără dobândă, din `portofoliu.din_api`; None când nu e lămurit
    comision: Decimal
    suma: Decimal                  # plătit (cumpărare) sau încasat (vânzare), cu comisionul, în lei, pozitiv
    profit: Decimal | None = None  # numai la vânzare: profitul operațional = încasat − costul mediu − dobânda din preț
    lipsa: str = ""                # de ce n-are profit
    dobanda: Decimal | None = None # numai la vânzare, Fidelis: dobânda primită − dobânda plătită pe titlurile vândute
    baza: Decimal | None = None    # numai la vânzare: titlurile vândute × costul mediu (baza procentului)


@dataclass(frozen=True)
class Cupon:
    simbol: str
    zi: date                       # ziua plății
    titluri: int
    lei: Decimal
    de_incasat: bool = False       # vândut după data de referință, cuponul încă neplătit: e al tău (R3112A, 8.12.2026)


@dataclass(frozen=True)
class Titlu:
    simbol: str
    fidelis: bool
    cumparate: int = 0
    platit: Decimal = Decimal(0)
    vandute: int = 0
    incasat: Decimal = Decimal(0)
    ramase: int = 0
    cost_ramase: Decimal = Decimal(0)
    profit: Decimal | None = Decimal(0)   # suma profiturilor operaționale pe vânzări; None dacă una n-are
    cupoane: Decimal | None = None        # cupoanele plătite; None la acțiuni și ETF-uri
    dobanda: Decimal = Decimal(0)         # dobânda din preț, pe vânzări (Fidelis)
    baza: Decimal = Decimal(0)            # costul titlurilor vândute (după costul mediu)

    @property
    def cupoane_si_dobanda(self) -> Decimal | None:
        """Coloana „cupoane încasate”: cupoanele plătite + dobânda din preț pe vânzări."""
        return None if self.cupoane is None else self.cupoane + self.dobanda

    @property
    def total(self) -> Decimal | None:
        if self.profit is None or (self.fidelis and self.cupoane is None):
            return None
        return self.profit + (self.cupoane_si_dobanda or 0)

    @property
    def baza_procentului(self) -> Decimal:
        return self.baza if self.vandute else self.platit


@dataclass(frozen=True)
class Istoric:
    operatii: tuple                # cele mai noi întâi
    titluri: tuple                 # după simbol
    cupoane: tuple                 # cele mai noi întâi
    azi: date
    refuzate: tuple = field(default_factory=tuple)   # (simbol, motiv) la cupoanele care nu s-au putut socoti

    def _suma(self, camp):
        valori = [getattr(t, camp) for t in self.titluri]
        return None if None in valori else sum(valori, Decimal(0))

    @property
    def platit(self):
        return self._suma("platit")

    @property
    def incasat(self):
        return self._suma("incasat")

    @property
    def profit(self):
        return self._suma("profit")

    @property
    def total_cupoane(self):
        """None când un titlu are cupoanele nesocotite: o sumă parțială s-ar citi ca întreagă."""
        return None if self.refuzate else sum((c.lei for c in self.cupoane), Decimal(0))

    @property
    def dobanda(self):
        return sum((t.dobanda for t in self.titluri), Decimal(0))

    @property
    def cupoane_si_dobanda(self):
        c = self.total_cupoane
        return None if c is None else c + self.dobanda

    @property
    def total(self):
        p, c = self.profit, self.cupoane_si_dobanda
        return None if p is None or c is None else p + c

    @property
    def baza_procentului(self):
        b = sum((t.baza for t in self.titluri), Decimal(0))
        return b if any(t.vandute for t in self.titluri) else self.platit


def _zec(x, z="0.0001") -> Decimal:
    return Decimal(f"{float(x):.6f}").quantize(Decimal(z), rounding=ROUND_HALF_UP)


def din_activity(a: dict, ora: datetime, net: Decimal | None = None) -> dict:
    """Un rând „Buy”/„Sell” din `Activity`, în forma păstrată în instantaneu (textul zecimalelor, fără float).
    `Comission` și `Ammount` se iau în valoare absolută: semnul ține de sens, nu de mărime."""
    q, pret = int(a["Quantity"]), _zec(a["Price"])
    com = abs(_zec(a["Comission"], "0.01")) if a.get("Comission") is not None else None
    suma = abs(_zec(a["Ammount"], "0.01")) if a.get("Ammount") is not None else None
    return {"numar": str(a.get("TranzNo")), "simbol": a["Symbol"], "sens": CUMPARARE if a["OpType"] == "Buy" else VANZARE,
            "ora": ora.isoformat(timespec="seconds"), "cantitate": q, "pret": str(pret),
            "net": None if net is None else str(net),
            "comision": None if com is None else str(com), "suma": None if suma is None else str(suma)}


def operatie(d: dict) -> Operatie:
    """Din forma păstrată; fără `Ammount`, totalul = cantitatea × brutul ± comisionul; fără comision, el = diferența
    dintre total și cantitatea × brutul."""
    q, pret = int(d["cantitate"]), Decimal(d["pret"])
    valoare = (q * pret).quantize(_BAN, rounding=ROUND_HALF_UP)
    semn = 1 if d["sens"] == CUMPARARE else -1
    com = Decimal(d["comision"]) if d.get("comision") is not None else None
    suma = Decimal(d["suma"]) if d.get("suma") is not None else None
    if suma is None:
        suma = valoare + semn * (com or 0)
    if com is None:
        com = abs(suma - valoare)
    return Operatie(d["numar"], d["simbol"], d["sens"], datetime.fromisoformat(d["ora"]), q, pret,
                    Decimal(d["net"]) if d.get("net") else None, com, suma)


def _cupoane(e, ops, calendar, azi) -> list:
    """[((ziua plății, de încasat), titluri)] pe o emisiune: cumpărările potrivite cu vânzările, primul intrat, primul
    ieșit. Un cupon de după azi intră numai pe titlurile deja vândute după data lui de referință („de încasat”: cine
    ține titlul la ea primește cuponul întreg; vânzarea s-a făcut cu dobânda negativă, deci fără el pare o pierdere).
    Pe titlurile încă ținute, cuponul viitor e în calculul poziției, nu aici."""
    loturi, rez = [], {}                     # [cantitatea rămasă, decontarea cumpărării]
    segmente = []                            # (cantitatea, decontarea cumpărării, decontarea vânzării sau None)
    for o in ops:
        dec = calendar.decontare(o.ora.date())
        if o.sens == CUMPARARE:
            loturi.append([o.cantitate, dec])
            continue
        rest = o.cantitate
        while rest and loturi:
            ia = min(rest, loturi[0][0])
            segmente.append((ia, loturi[0][1], dec))
            loturi[0][0] -= ia
            rest -= ia
            if not loturi[0][0]:
                loturi.pop(0)
    segmente += [(q, d, None) for q, d in loturi]
    for q, dc, dv in segmente:
        for z in calculator.cupoane_incasate(e, dc, dv or azi):
            if z <= azi or dv is not None:
                k = (z, z > azi)
                rez[k] = rez.get(k, 0) + q
    return sorted(rez.items())


def _dobanda_pe_titlu(e, o: Operatie, calendar) -> Decimal:
    """Dobânda plătită sau primită pe un titlu: brutul − netul execuției; fără net, cea acumulată la decontare."""
    if o.net is not None:
        return o.pret - o.net
    return dobanda.dobanda_acumulata(e, calendar.decontare(o.ora.date())).quantize(Decimal("0.0001"),
                                                                                 rounding=ROUND_HALF_UP)


def calculeaza(operatii, azi: date | None = None, lista=None, calendar=None) -> Istoric:
    """Operațiile (forma păstrată sau `Operatie`), în istoric: profitul fiecărei vânzări, pe titluri și cupoanele."""
    azi = azi or date.today()
    lista = lista if lista is not None else emisiuni.incarca()
    calendar = calendar or zile_bursa.incarca()
    ops = sorted((o if isinstance(o, Operatie) else operatie(o) for o in operatii), key=lambda o: (o.ora, o.numar))
    gata, titluri, cupoane, refuzate = [], [], [], []
    for s in in_ordine({o.simbol for o in ops}, lista, simbol=lambda x: x):
        ale = [o for o in ops if o.simbol == s]
        t = Titlu(s, s in lista)
        e = lista[s].emisiune if t.fidelis else None
        q, cost, dob = 0, Decimal(0), Decimal(0)     # dob: dobânda plătită la cumpărare, pe titlurile ținute
        fara_dob = ""                                 # motivul, când dobânda unei cumpărări ținute nu s-a putut socoti
        for o in ale:
            if o.sens == CUMPARARE:
                q, cost = q + o.cantitate, cost + o.suma
                if e:
                    try:
                        dob += o.cantitate * _dobanda_pe_titlu(e, o, calendar)
                    except ValueError as ex:          # fără net și fără data de referință: nu se ghicește
                        fara_dob = str(ex)
                t = replace(t, cumparate=t.cumparate + o.cantitate, platit=t.platit + o.suma)
                gata.append(o)
                continue
            t = replace(t, vandute=t.vandute + o.cantitate, incasat=t.incasat + o.suma)
            if o.cantitate > q:
                gata.append(replace(o, lipsa=f"vândute {o.cantitate}, în istoric numai {q}: cumpărarea e dinaintea "
                                              "ferestrei citite din API"))
                t = replace(t, profit=None)
                q, cost, dob, fara_dob = 0, Decimal(0), Decimal(0), ""
                continue
            vandut, dob_vandut = cost * o.cantitate / q, dob * o.cantitate / q
            baza = vandut.quantize(_BAN, rounding=ROUND_HALF_UP)
            q, cost, dob = q - o.cantitate, cost - vandut, dob - dob_vandut
            t = replace(t, baza=t.baza + baza)
            d = Decimal(0)
            if e:
                try:
                    if fara_dob:
                        raise ValueError(fara_dob)
                    d = (o.cantitate * _dobanda_pe_titlu(e, o, calendar) - dob_vandut).quantize(
                        _BAN, rounding=ROUND_HALF_UP)
                except ValueError as ex:
                    gata.append(replace(o, baza=baza, lipsa=f"dobânda din preț nesocotită: {ex}"))
                    t = replace(t, profit=None)
                    continue
            p = (o.suma - vandut).quantize(_BAN, rounding=ROUND_HALF_UP) - d
            gata.append(replace(o, profit=p, dobanda=d if e else None, baza=baza))
            t = replace(t, dobanda=t.dobanda + d)
            if t.profit is not None:
                t = replace(t, profit=t.profit + p)
        t = replace(t, ramase=q, cost_ramase=cost.quantize(_BAN, rounding=ROUND_HALF_UP))
        if t.fidelis:
            try:
                pe_zile = _cupoane(e, ale, calendar, azi)
            except ValueError as ex:          # fără data de referință, decontarea în afara zilelor de bursă (datoria 19)
                refuzate.append((s, str(ex)))
                titluri.append(replace(t, cupoane=None))
                continue
            cs = [Cupon(s, z, n, (n * e.cupon_lei).quantize(_BAN, rounding=ROUND_HALF_UP), viitor)
                  for (z, viitor), n in pe_zile]
            cupoane += cs
            t = replace(t, cupoane=sum((c.lei for c in cs), Decimal(0)))
        titluri.append(t)
    return Istoric(tuple(sorted(gata, key=lambda o: (o.ora, o.numar), reverse=True)), tuple(titluri),
                   tuple(sorted(cupoane, key=lambda c: (c.zi, c.simbol), reverse=True)), azi, tuple(refuzate))


# --- Afișarea, aceeași în pagină și în terminal ---

# Capul grupat, ca la „Pozițiile Fidelis” (macheta 4; autorul, 18.11.2026: „trebuie făcut frumos tabelul, inclusiv
# exportul PDF și Excel, toate în stilul elegant și curat de la portofoliu”): grupurile peste coloane; paranteza din
# capul coloanei spune ce stă în paranteză în celulă (pe pagină, sub cifră; în Excel, coloana de alături).
GRUPURI_TITLURI = (("", ("simbol",)),
                   ("Cumpărat", ("titluri", "plătit, lei")),
                   ("Vândut", ("titluri", "încasat, lei")),
                   ("Rămas", ("titluri", "costul lor, lei")),
                   ("Câștigul", ("operațional (lei)", "cupoane și dobândă (lei)", "total (lei)")))
GRUPURI_OPERATII = (("Când", ("ziua", "ora")),
                    ("Ordinul", ("simbol", "operația")),
                    ("Execuția", ("titluri", "preț net (cu dobânda)", "comision, lei", "total, lei")),
                    ("", ("profit operațional (lei)",)))
GRUPURI_CUPOANE = (("Cuponul", ("ziua plății", "simbol", "titluri", "lei")),)


def _plate(grupuri) -> tuple:
    return tuple(f"{g}: {c}" if g else c for g, cc in grupuri for c in cc)


COLOANE_TITLURI = _plate(GRUPURI_TITLURI)
COLOANE_OPERATII = _plate(GRUPURI_OPERATII)
COLOANE_CUPOANE = _plate(GRUPURI_CUPOANE)
STANGA = {"simbol", "Ordinul: simbol", "Ordinul: operația", "Când: ziua", "Când: ora", "Cuponul: ziua plății",
          "Cuponul: simbol"}
# câștigul, pe verde sau roșu, după semn (ca „profit net” la „Pozițiile Fidelis”)
CU_SEMN = {"Câștigul: operațional (lei)", "Câștigul: total (lei)", "profit operațional (lei)"}


def cu_procent(suma, baza, semn=True) -> str:
    """„+0,43% (+3,15 lei)”: procentul întâi, suma în paranteză (autorul, 10.11.2026: procentul contează, nu suma;
    18.11.2026: ca la „Pozițiile Fidelis”); procentul = suma / baza."""
    if suma is None:
        return "—"
    s = f"{_n(suma, semn=semn)} lei"
    return f"{_n(suma / baza * 100, semn=semn)}% ({s})" if baza else s


def celule_titlu(t: Titlu) -> list:
    b = t.baza_procentului
    return [t.simbol, str(t.cumparate), _n(t.platit), str(t.vandute) if t.vandute else "—",
            _n(t.incasat) if t.vandute else "—", str(t.ramase), _n(t.cost_ramase) if t.ramase else "—",
            cu_procent(t.profit, b) if t.vandute else "—",
            cu_procent(t.cupoane_si_dobanda, b, False) if t.fidelis else "—",
            cu_procent(t.total, b) if (t.vandute or t.cupoane) else "—"]


def celule_total(i: Istoric) -> list:
    b = i.baza_procentului
    return ["Total", "", _n(i.platit), "", _n(i.incasat), "", "", cu_procent(i.profit, b),
            cu_procent(i.cupoane_si_dobanda, b, False), cu_procent(i.total, b)]


def celule_operatie(o: Operatie) -> list:
    # netul, cu prețul cu dobânda în paranteză la Fidelis; fără net în API, prețul platformei
    pret = _n(o.pret, 4) if o.net is None else _n(o.net, 4) + (f" ({_n(o.pret, 4)})" if o.pret != o.net else "")
    return [zi_ro(o.ora.date()), f"{o.ora:%H:%M}", o.simbol, "cumpărare" if o.sens == CUMPARARE else "vânzare",
            str(o.cantitate), pret, _n(o.comision), _n(o.suma),
            cu_procent(o.profit, o.baza) if o.sens == VANZARE else "—"]


def celule_cupon(c: Cupon) -> list:
    return [zi_ro(c.zi) + (" (de încasat)" if c.de_incasat else ""), c.simbol, str(c.titluri), _n(c.lei)]


LEGENDA = (
    "Plătit: cât te-au costat cumpărările, cu totul: titlurile, dobânda plătită vânzătorului la Fidelis și comisionul "
    "(totalul din platformă). La Fidelis, comisionul e 0,1% din valoarea cu dobânda, la "
    "cumpărare și la vânzare, fără comisionul fix (R3003A: 0,73 și 0,74 lei).",
    "Încasat: cât ai primit din vânzări, după comision (la Fidelis, cu dobânda primită de la cumpărător).",
    "Profit operațional pe vânzări: cât ai câștigat sau pierdut din preț pe titlurile vândute, după comisioane, fără "
    "dobândă: încasat − titlurile vândute × costul mediu − dobânda din preț (costul mediu = totalul plătit pe titlurile "
    "ținute / câte sunt, ca „Cost mediu” din platformă). Pozițiile încă deschise nu intră aici: pe ele, „profit net” "
    "din grupul „Acum” al „Portofoliu”.",
    "Cupoane încasate (numai Fidelis) = cupoanele plătite + dobânda din preț. Cupoanele plătite: din calendarul "
    "emisiunii, titlurile ținute la data de referință a fiecărui cupon plătit până azi × cuponul în lei; „de încasat”: "
    "cuponul încă neplătit al titlurilor vândute după data lui de referință, care ți se cuvine (cumpărările "
    "potrivite cu vânzările în ordinea cumpărării: primul intrat, primul ieșit); socotite, nu citite din cont. Dobânda "
    "din preț, la fiecare vânzare: dobânda primită de la cumpărător − dobânda plătită la cumpărare pe titlurile "
    "vândute (pe titlu: prețul cu dobânda − prețul net), partea de cupon pe zilele ținute.",
    "Total câștigat = profitul operațional + cupoanele încasate (= încasat − costul titlurilor vândute + cupoanele "
    "plătite).",
    "Procentul = suma în lei (în paranteză, sub el) / costul titlurilor vândute (titlurile vândute × costul mediu); fără vânzări, "
    "/ plătit.",
    "Preț net = prețul fără dobândă (din execuțiile din API); sub el, prețul cu dobânda = brutul platformei, pe titlu, "
    "la Fidelis.",
    "Istoricul ține execuțiile din API de la 1 ianuarie, acum 4 ani; o vânzare din titluri cumpărate mai demult n-are "
    "profit („—”, cu motivul).",
)


def text(i: Istoric) -> list:
    def tabel(cap, randuri):
        lat = [max(len(cap[k]), *(len(r[k]) for r in randuri)) for k in range(len(cap))] if randuri else [len(c) for c in cap]
        rez = ["  ".join(c.ljust(w) if c in STANGA else c.rjust(w) for c, w in zip(cap, lat))]
        rez += ["  ".join(x.ljust(w) if c in STANGA else x.rjust(w) for x, c, w in zip(r, cap, lat)) for r in randuri]
        return rez
    linii = [f"Istoricul contului, până la {zi_ro(i.azi)}: {len(i.operatii)} operații. Fără verdicte și fără recomandări.",
             "", "Pe titluri"]
    linii += tabel(COLOANE_TITLURI, [celule_titlu(t) for t in i.titluri] + ([celule_total(i)] if i.titluri else []))
    linii += ["", "Operațiile, cele mai noi întâi"] + tabel(COLOANE_OPERATII, [celule_operatie(o) for o in i.operatii])
    linii += [f"  {o.simbol}, {zi_ro(o.ora.date())}: {o.lipsa}" for o in i.operatii if o.lipsa]
    linii += ["", "Cupoanele încasate"] + (tabel(COLOANE_CUPOANE, [celule_cupon(c) for c in i.cupoane]) if i.cupoane
                                          else ["  niciunul până azi"])
    linii += [f"  {s}: cupoanele nesocotite — {m}" for s, m in i.refuzate]
    return linii + ["", "Formulele:"] + [f"  - {f}" for f in LEGENDA]


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from mymoneylab import portofoliu
    d = portofoliu.incarca_complet()
    if "operatii" not in d:
        print("Istoricul vine din API: în instantaneul salvat nu sunt operații (citește din nou din API, pe „Portofoliu”).")
        return 1
    print("\n".join(text(calculeaza(d["operatii"]))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
