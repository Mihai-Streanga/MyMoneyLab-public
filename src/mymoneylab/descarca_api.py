"""Zona 11 prin API-ul brokerului (recomandarea aprobată, un document de lucru privat, punctul 2):
istoricul și tranzacțiile zilei, scrise în aceleași fișiere și în aceeași formă ca descărcarea de pe bvb.ro
(`descarca_bvb.py`), ca restul codului să le citească neschimbat. Codul de pe bvb.ro rămâne rezerva (`--bvb`).

- **Istoricul** (`«zi»/«simbol».html`, forma tabelului `gvSummar`): `DailyValues` pe simbol — numai REGT, deci
  „Piata” = REGT; deschiderea, minimul, maximul, închiderea, volumul, valoarea și tranzacțiile, cum vin.
  Două coloane nu vin și se refac: „Pret mediu” = Σ preț × volum / Σ volum din `Trades`, pe ziua aceea, la 4
  zecimale; „Var. (%)” = (închiderea / închiderea precedentă − 1) × 100, la 2 zecimale; în prima zi pe REGT,
  față de prețul ofertei primare, 100. Seara, rândul zilei; o dată pe lună, tabelul pe 6 luni, ca verificare:
  rândurile care diferă de istoricul lipit deja se sar și se trec în `sursa.json` (`fara_diferite`).
- **Tranzacțiile** (`tranzactii/«simbol».csv`, forma CSV-ului „Descarcare rapida”): `Trades` pe zi. „Piata” =
  REGT; ora, la secundă (API-ul o dă la milisecundă, ora locală, deși scrie „Z”); „Valoare” = volum × brutul pe
  titlu rotunjit la ban, brutul = preț + dobânda acumulată la decontarea zilei (`dobanda.dobanda_acumulata`; unde
  calculul refuză, dedusă din `Value`). Un rând API comasează execuțiile unui ordin (`Trades` > 1), la prețul
  ultimului nivel atins; bvb.ro le dă separat. La emisiunile Fidelis nivelurile au același preț (gardianul valorii
  trece în fiecare seară); la ETF, nu (TVBETETF, 6.11.2026: 78 × 58,35 + 202 × 58,30 date ca 280 × 58,30; din
  august, 57 de zile din 70 cu valoarea greșită).
- **Titlurile din portofoliu fără dobândă** (acțiuni, ETF-uri; decizia autorului, 7.11.2026): toate trei fișierele
  de pe pagina bvb.ro (`descarca_bvb.DePeBvb`, aceeași pagină care dă registrul), cu tranzacțiile câte una pe
  execuție; `DailyValues` rămâne gardianul (`verifica_de_pe_bvb`).
- **Registrul** (`registru/«simbol».html`): **tot de pe pagina bvb.ro** (`descarca_bvb.registru_bvb`), fiindcă
  `Level2` omite niveluri de cumpărare: 4.11.2026, după închidere, la aceeași clipă, 30 de registre din 76 diferite,
  numai pe partea bid (la R2706B, cel mai bun bid 100,86 × 40 lipsește din `Level2`, deși `Symbol` îl dă).
  `REGISTRU = "api"` trece pe `Level2` (`registru_html`), când se lămurește.

Proba (4.11.2026, aceeași seară, tabelul întreg pe toate 76): 6.056 de rânduri de istoric identice cu bvb.ro, 0
diferite (18 zile sărite: 16 cu `Trades` nepotrivit, 2 diferite la „Pret mediu”); tranzacțiile, grupate pe oră și
preț, identice la 76 din 76, cu valoarea; lipirea trece la toate.

Gardienii, pe fiecare emisiune: Σ volum și Σ `Trades` din `Trades` = `Volume` și `Trades` din `DailyValues` (toate
execuțiile, numai REGT); Σ „Valoare” = `Value`, exact; o cifră care ar pierde zecimale la scriere oprește emisiunea.
Fișierul scris se citește înapoi cu cititorul lui, ca la bvb.ro.

Numai citire: `DailyValues`, `Trades`, `Level2` (nicio comandă de ordine, actul adițional, 4.2); limita API-ului o
ține clientul (`broker.Client`).
"""
import json
import re
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from mymoneylab import costuri, descarca_bvb, dobanda, emisiuni, istoric_bvb, broker, zile_bursa
from mymoneylab.descarca_bvb import ANTET_TRANZACTII, citeste_html
from mymoneylab.istoric_bvb import ANTET

NIVELURI = 5                  # cât arată pagina bvb.ro; `registru.py` măsoară pe ele
PIATA = dobanda.PIATA_BURSA   # REGT
LUNI_INTREG = 6               # tabelul întreg, ca pe bvb.ro: ultimele 6 luni
INAINTE = 400                 # zile cerute înaintea primei zile scrise, pentru închiderea precedentă
OFERTA = Decimal(100)         # prețul ofertei primare Fidelis, referința primei zile pe REGT
REGISTRU = "bvb"              # "bvb": pagina emisiunii; "api": `Level2`, care omite niveluri bid (4.11.2026)
SURSA = {"sursa": "API-ul brokerului (istoricul, tranzacțiile)", "comenzi": "DailyValues, Trades",
         "formule": "Pret mediu = Σ preț × volum / Σ volum (Trades); Var. = închiderea / închiderea precedentă − 1 "
                    "(prima zi pe REGT: față de 100); Valoare (tranzacții) = volum × (preț + dobânda la decontare), "
                    "dobânda la 4 zecimale, brutul la ban; titlurile fără dobândă (acțiuni, ETF-uri, lista "
                    "fara_dobanda): toate trei fișierele de pe pagina bvb.ro, verificate pe DailyValues",
         "registru": "pagina bvb.ro, gvMMOrderBook (Level2 omite niveluri bid)",
         "modul": "descarca_api.py"}


def _zec(x, zecimale: int, ce: str) -> Decimal:
    """Valoarea din API (float în JSON) cu `zecimale`; una care ar pierde zecimale oprește."""
    d = Decimal(str(x))
    q = d.quantize(Decimal(1).scaleb(-zecimale))
    if q != d:
        raise ValueError(f"{ce}: {x} are mai mult de {zecimale} zecimale")
    return q


def _ro(d: Decimal, zecimale: int, mii: bool = True) -> str:
    """„37.029,82”: punctul la mii (cu `mii`), virgula zecimală."""
    s = f"{abs(d):,.{zecimale}f}" if mii else f"{abs(d):.{zecimale}f}"
    s = s.replace(",", " ").replace(".", ",").replace(" ", ".")
    return ("-" if d < 0 else "") + s


def _ziua(t: dict) -> datetime:
    return datetime.fromisoformat(str(t["Date"])[:19])


def ale_lui(simbol: str, randuri: list, ce: str, de_la: date, pana_la: date) -> list:
    """`randuri`, dacă fiecare are simbolul cerut și ziua în intervalul cerut; altfel oprește emisiunea. A doua plasă,
    după ecoul `prm` din `broker.Client`: 5.11.2026, dimineața, răspunsurile decalate au scris tranzacțiile unei
    emisiuni la alta."""
    for r in randuri:
        if r.get("Symbol") != simbol:
            raise ValueError(f"{ce}: am cerut {simbol} și a venit un rând cu Symbol={r.get('Symbol')}")
        z = str(r.get("Date", ""))[:10]
        if not de_la.isoformat() <= z <= pana_la.isoformat():
            raise ValueError(f"{ce} {simbol}: rândul din {z or '?'}, în afara intervalului {de_la} – {pana_la}")
    return randuri


def pret_mediu(tranzactii) -> Decimal:
    v = sum(int(t["Volume"]) for t in tranzactii)
    return (sum(_zec(t["Price"], 4, "Trades.Price") * int(t["Volume"]) for t in tranzactii) / v).quantize(
        Decimal("0.0001"), ROUND_HALF_UP)


def nepotrivire(z: dict, tranzactii) -> str:
    """"" când `Trades` dă exact execuțiile și titlurile din rândul `DailyValues`; altfel, diferența. Pe unele zile
    (4.11.2026: 5.05, 4.09, 5.10, 15.10, la ~20 de emisiuni) `Trades` are în plus sau în minus execuții pe care
    bvb.ro nu le numără la REGT: rândul zilei e cel din bvb.ro, iar media nu se poate reface."""
    v, n = sum(int(t["Volume"]) for t in tranzactii), sum(int(t.get("Trades") or 1) for t in tranzactii)
    if (v, n) == (int(z["Volume"]), int(z["Trades"])):
        return ""
    return f"Trades dă {n} execuții și {v} titluri, DailyValues {z['Trades']} și {z['Volume']}"


def istoric_html(simbol: str, zile: list, tranzactii: list, de_la: date, sarite: list | None = None,
                 oferta: bool = False, piata: str = PIATA, valoare_la_ban: bool = False) -> str:
    """Fragmentul `gvSummar` cu zilele de la `de_la` încoace, cea mai nouă întâi. `zile`: rândurile `DailyValues`,
    și dinaintea lui `de_la`, pentru variație; `tranzactii`: `Trades` pe aceleași zile. O zi la care `Trades` nu se
    potrivește cu `DailyValues` (`nepotrivire`) oprește, dacă e ultima; o zi mai veche se sare și se trece în
    `sarite`, (ziua, motivul). `oferta`: `zile` încep înainte de listare, deci prima zi pe REGT are variația față
    de prețul ofertei primare, `OFERTA` (pe bvb.ro, rândul POFB, care nu vine prin API; 4.11.2026: R2805B, R2806A,
    R2808A și încă 17); fără ea, o zi fără închiderea precedentă oprește. `valoare_la_ban`: la acțiuni și ETF-uri,
    `Value` poate avea 3 zecimale (TVBETETF: 3.724.409,045), iar tabelul are 2: se rotunjește la ban, jumătatea în sus;
    la titlurile de stat, o zecimală în plus oprește."""
    zile = sorted(zile, key=lambda z: str(z["Date"]))
    ultima = max((str(z["Date"])[:10] for z in zile), default="")
    pe_zi = {}
    for t in tranzactii:
        pe_zi.setdefault(_ziua(t).date(), []).append(t)
    randuri, precedenta = [], OFERTA if oferta else None
    for z in zile:
        zi = date.fromisoformat(str(z["Date"])[:10])
        inchidere = _zec(z["Close"], 4, "Close")
        if zi >= de_la:
            tt = pe_zi.get(zi, [])
            if motiv := nepotrivire(z, tt):
                if zi.isoformat() == ultima or sarite is None:
                    raise ValueError(f"{simbol} {zi}: {motiv}")
                sarite.append((zi.isoformat(), motiv))
                precedenta = inchidere
                continue
            if precedenta is None:
                raise ValueError(f"{simbol} {zi}: fără închiderea precedentă, pentru „Var. (%)”")
            var = ((inchidere / precedenta - 1) * 100).quantize(Decimal("0.01"), ROUND_HALF_UP)
            celule = [zi.strftime("%d.%m.%Y"), piata, _ro(Decimal(int(z["Trades"])), 0),
                      _ro(Decimal(int(z["Volume"])), 0),
                      _ro(Decimal(str(z["Value"])).quantize(Decimal("0.01"), ROUND_HALF_UP) if valoare_la_ban
                          else _zec(z["Value"], 2, "Value"), 2),
                      *(_ro(_zec(z[k], 4, k), 4) for k in ("Open", "Low", "High")), _ro(pret_mediu(tt), 4),
                      _ro(inchidere, 4), _ro(var, 2, mii=False)]
            randuri.append("<tr>" + "".join(f'<td align="right">{c}</td>' for c in celule) + "</tr>")
        precedenta = inchidere
    cap = "".join(f"<th>{c}</th>" for c in ANTET)
    fragment = (f'<table id="gvSummar"><thead><tr>{cap}</tr></thead><tbody>'
                + "".join(reversed(randuri)) + "</tbody></table>")
    citeste_html(fragment, simbol, f"{simbol}, din API")      # aceeași formă ca pe bvb.ro, sau oprește
    return fragment


def fara_diferite(fragment: str, simbol: str, existent: dict, sarite: list) -> str:
    """Tabelul întreg fără rândurile care diferă de istoricul lipit deja (`istoric_lipit` oprește la două surse
    diferite pe aceeași zi): fiecare se trece în `sarite`, cu câmpurile diferite. Verificarea lunară rămâne, fără
    să oprească analiza (4.11.2026: R3004A 6.10 și R3610A 19.10, „Pret mediu”, din 6.058 de rânduri)."""
    diferite = {}
    for z in citeste_html(fragment, simbol, simbol).zile:
        vechi = existent.get((z.zi, z.piata))
        if vechi is not None and vechi != z:
            campuri = [f"{c} {getattr(vechi, c)} → {getattr(z, c)}" for c in z.__dataclass_fields__
                       if getattr(vechi, c) != getattr(z, c)]
            diferite[z.zi.strftime("%d.%m.%Y")] = (z.zi.isoformat(), "diferă de istoricul lipit: " + "; ".join(campuri))
    if not diferite:
        return fragment
    sarite += diferite.values()
    taiat = re.sub(r"<tr>(?:(?!</tr>).)*</tr>",
                   lambda m: "" if any(f">{d}</td>" in m.group(0) for d in diferite) else m.group(0), fragment)
    citeste_html(taiat, simbol, simbol)
    return taiat


def registru_html(niveluri: list) -> str:
    """Fragmentul `gvMMOrderBook`: primele `NIVELURI` niveluri din `Level2`, „Bid Vol, Bid, Ask, Ask Vol”."""
    def cel(x, zec):
        return "&nbsp;" if x in (None, "", 0) else _ro(_zec(x, zec, "Level2"), zec)
    randuri = "".join("<tr>" + "".join(f'<td align="right">{c}</td>' for c in (
        cel(n.get("BidQ"), 0), cel(n.get("Bid"), 4), cel(n.get("Ask"), 4), cel(n.get("AskQ"), 0))) + "</tr>"
        for n in niveluri[:NIVELURI])
    return ('<table id="gvMMOrderBook"><thead><tr><th>Bid Vol</th><th>Bid</th><th>Ask</th><th>Ask Vol</th></tr>'
            f"</thead><tbody>{randuri}</tbody></table>")


def tranzactii_csv(simbol: str, tranzactii: list, dob: Decimal | None, piata: str = PIATA) -> bytes:
    """CSV-ul „Descarcare rapida”: o linie pe rând `Trades`, în ordinea orei; `dob` = dobânda pe titlu la
    decontarea zilei (None: titlu fără dobândă, acțiune sau ETF, cu „Valoare” = volum × preț). „Valoare” = volum × brutul pe titlu (`costuri.brut_pe_titlu`: dobânda la 4 zecimale, brutul
    la ban), ca pe BVB (2–5.11.2026: 1.235 de execuții din 1.235); execuțiile comasate au același preț, deci același
    brut, iar suma rămâne exactă."""
    linii = [ANTET_TRANZACTII.decode()]
    for t in sorted(tranzactii, key=lambda t: str(t["Date"])):
        p, v = _zec(t["Price"], 4, "Trades.Price"), int(t["Volume"])
        valoare = v * (p if dob is None else costuri.brut_pe_titlu(p, dob))   # None: fără dobândă (acțiuni, ETF)
        linii.append(f"{simbol};{piata};{_ro(p, 4, False)};{v};{_ro(valoare, 4, False)};"
                     f"{_ziua(t):%d.%m.%Y %H:%M:%S}")
    return ("\n".join(linii) + "\n").encode("ascii")


def _verifica_valoarea(simbol: str, csv: bytes, z: dict | None) -> None:
    """Σ „Valoare” = `Value` din `DailyValues`, exact, când ziua are rândul."""
    if z is None:
        return
    suma = sum(Decimal(r.split(";")[4].replace(",", ".")) for r in csv.decode().splitlines()[1:])
    if suma != Decimal(str(z["Value"])):                  # exact
        raise ValueError(f"{simbol}: valoarea tranzacțiilor refăcută {suma} față de DailyValues {z['Value']}")


def verifica_de_pe_bvb(simbol: str, csv: bytes, zi: date, piata: str, z: dict | None, fragment: str | None) -> None:
    """Tranzacțiile de pe bvb.ro („Descarcare rapida” dă ultima ședință) sunt toate din `zi`, iar pe `piata` dau
    exact execuțiile, titlurile și valoarea din `DailyValues`; fără rândul API încă (seara, înainte de ~18:45), din
    rândul zilei al tabelului de pe aceeași pagină. Fără niciunul (în ședință), numai ziua."""
    data = zi.strftime("%d.%m.%Y")
    randuri = [r.split(";") for r in csv.decode("ascii").splitlines()[1:] if r]
    if alta := next((r[5][:10] for r in randuri if not r[5].startswith(data)), None):
        raise ValueError(f"{simbol}: tranzacțiile de pe bvb.ro sunt din {alta}, nu din {data}")
    ale = [r for r in randuri if r[1] == piata]
    are = (sum(int(r[3]) for r in ale), len(ale), sum(Decimal(r[4].replace(",", ".")) for r in ale))
    if z is not None:
        trebuie, de_unde = (int(z["Volume"]), int(z["Trades"]), Decimal(str(z["Value"]))), "DailyValues"
    elif fragment is not None and (r := next((x for x in citeste_html(fragment, simbol, simbol).zile
                                              if x.zi == zi and x.piata == piata), None)):
        trebuie, de_unde = (r.volum, r.tranzactii, r.valoare), "tabelul bvb.ro"
    else:
        return
    if are != trebuie:
        raise ValueError(f"{simbol}: tranzacțiile de pe bvb.ro dau {are[1]} execuții, {are[0]} titluri și "
                         f"{are[2]} lei, {de_unde} {trebuie[1]}, {trebuie[0]} și {trebuie[2]}")


def dobanda_dedusa(z: dict, tranzactii) -> Decimal:
    """Dobânda pe titlu din rândul zilei: (`Value` − Σ preț × volum) / Σ volum; aproximativă cu ± jumătate de ban
    (fiecare execuție e rotunjită), deci folosită numai unde calculul refuză, cu suma verificată exact după."""
    pv = sum(_zec(t["Price"], 4, "Trades.Price") * int(t["Volume"]) for t in tranzactii)
    return (_zec(z["Value"], 2, "Value") - pv) / int(z["Volume"])


class Sursa:
    """Aduce, pe un client deschis și logat, cele trei fișiere ale unei emisiuni; aceeași formă ca
    `descarca_bvb.descarca`: (istoric sau None, registru, CSV). Registrul, după `registru`: "bvb" (pagina
    emisiunii, cu `deschizator`, și pauza bvb.ro între emisiuni) sau "api" (`Level2`)."""

    def __init__(self, client, zi: date, lista=None, calendar=None, registru: str = REGISTRU, deschizator=None):
        self.c, self.zi = client, zi
        self.lista = lista if lista is not None else emisiuni.incarca()
        self.calendar = calendar or zile_bursa.incarca()
        self.sarite, self.deduse = {}, []
        self.registru, self.deschizator = registru, deschizator
        self._titluri = {}
        self.pauza = descarca_bvb.PAUZA if registru == "bvb" else 0.0     # API-ului, limita i-o ține clientul

    def titlul(self, simbol: str) -> tuple:
        """(piața, fără dobândă): emisiunile din `emisiuni.json`, pe REGT, cu dobânda calculată; altele (titlurile din
        portofoliu: acțiuni, ETF-uri), după `Symbol` (`broker.piata`, `broker.fara_dobanda`)."""
        if simbol in self.lista:
            return PIATA, False
        if simbol not in self._titluri:
            s = self.c.symbol(simbol)
            self._titluri[simbol] = (broker.piata(s), broker.fara_dobanda(s))
        return self._titluri[simbol]

    def piata(self, simbol: str) -> str:
        return self.titlul(simbol)[0]

    def registrul(self, simbol: str) -> str:
        if self.registru == "bvb":
            return descarca_bvb.registru_bvb(simbol, self.deschizator)
        return registru_html(self.c.level2(simbol, NIVELURI))

    def existent(self, simbol: str) -> dict:
        """Istoricul lipit de până acum, pe (zi, piață); gol numai pentru o emisiune fără nicio sursă. Un istoric care
        nu se citește (un fișier stricat, două surse diferite pe aceeași zi) oprește tabelul întreg al emisiunii, cu
        motivul în jurnal: altfel trecea drept gol, iar rândurile care diferă se scriau nefiltrate, fără să spună
        nimeni (B19, auditul din 11.11.2026)."""
        from mymoneylab import istoric_lipit     # aici: `istoric_lipit` importă `descarca_bvb`
        try:
            istorice = istoric_lipit.surse(simbol)
            if not istorice:
                return {}
            return {(z.zi, z.piata): z for z in istoric_lipit.lipeste(istorice, simbol)[0].zile}
        except ValueError as ex:
            raise ValueError(f"istoricul lipit nu se citește ({ex}); tabelul întreg, nescris") from ex

    @property
    def descriere(self) -> dict:
        """Pentru `sursa.json`: de unde, cu formulele, și ce s-a petrecut pe legătură: mesajele fără `cmd` (numai
        câmpurile) și redeschiderile (`broker.Client`)."""
        legatura = {k: v for k in ("nesolicitate", "redeschideri") if (v := getattr(self.c, k, None))}
        return {**SURSA, **({"legatura": legatura} if legatura else {})}

    @property
    def descriere_seara(self) -> dict:
        """Ca `descriere`, cu zilele sărite din tabelul întreg, emisiunile cu dobânda dedusă și titlurile fără dobândă
        (acțiuni, ETF-uri; `confirmari` le ia netul din brutul confirmării)."""
        fara = sorted(s for s, (_, f) in self._titluri.items() if f)
        return {**self.descriere, **({"zile_sarite": self.sarite} if self.sarite else {}),
                **({"dobanda_dedusa": self.deduse} if self.deduse else {}),
                **({"fara_dobanda": fara, "fara_dobanda_sursa": "pagina bvb.ro: istoricul, registrul și "
                    "tranzacțiile, câte una pe execuție (Trades comasează execuțiile unui ordin la prețul ultimului "
                    "nivel); verificate pe DailyValues"} if fara else {})}

    def dobanda(self, simbol: str, rand: dict | None, tranzactii) -> Decimal:
        """Din calcul (`dobanda.dobanda_acumulata`, la decontarea zilei); unde calculul refuză (ultimele 30 de zile
        dinaintea cuponului, fără data de referință), dedusă din rândul zilei (`dobanda_dedusa`)."""
        try:
            if simbol not in self.lista:
                raise ValueError(f"{simbol}: nu e în emisiuni.json")
            return dobanda.dobanda_acumulata(self.lista[simbol].emisiune, self.calendar.decontare(self.zi))
        except ValueError as ex:
            if rand is None:
                raise ValueError(f"„Valoare” fără dobândă: {ex}; rândul zilei din DailyValues lipsește încă")
            self.deduse.append(simbol)
            return dobanda_dedusa(rand, tranzactii)

    def __call__(self, simbol: str, istoric: str | None = "zi"):
        """`istoric`: "zi" (rândul zilei), "intreg" (ultimele `LUNI_INTREG` luni) sau None (numai registrul și
        tranzacțiile, ziua în curs). O eroare a API-ului pe o emisiune e `ValueError`: emisiunea rămâne nescrisă,
        celelalte merg mai departe."""
        try:
            return self._aduce(simbol, istoric)
        except broker.EroareAPI as ex:
            raise ValueError(f"API: {ex}") from ex

    def _de_pe_bvb(self, simbol: str, istoric: str | None, piata: str):
        """Un titlu fără dobândă: istoricul, registrul și tranzacțiile de pe pagina bvb.ro, verificate pe rândul
        zilei din `DailyValues` (`verifica_de_pe_bvb`)."""
        fragment, registru, csv = descarca_bvb.DePeBvb(self.deschizator)(simbol, istoric)
        rand = next((z for z in ale_lui(simbol, self.c.daily_values(simbol, self.zi, self.zi), "DailyValues",
                                        self.zi, self.zi) if str(z["Date"])[:10] == self.zi.isoformat()), None)
        verifica_de_pe_bvb(simbol, csv, self.zi, piata, rand, fragment)
        return fragment, registru, csv

    def _aduce(self, simbol: str, istoric: str | None):
        zi = self.zi
        piata, fara_dobanda = self.titlul(simbol)
        if fara_dobanda:
            return self._de_pe_bvb(simbol, istoric, piata)
        de_la = zi if istoric != "intreg" else zi - timedelta(days=round(LUNI_INTREG * 30.44))
        tranz = ale_lui(simbol, self.c.trades(simbol, de_la, zi), "Trades", de_la, zi)
        azi = [t for t in tranz if _ziua(t).date() == zi]
        fragment = rand = None
        if istoric:
            inceput = de_la - timedelta(days=INAINTE)
            zile = ale_lui(simbol, self.c.daily_values(simbol, inceput, zi), "DailyValues", inceput, zi)
            sarite = []
            oferta = simbol in self.lista and inceput <= self.lista[simbol].listare
            fragment = istoric_html(simbol, zile, tranz, de_la, sarite, oferta, piata, fara_dobanda)
            if istoric == "intreg":
                fragment = fara_diferite(fragment, simbol, self.existent(simbol), sarite)
            if sarite:
                self.sarite[simbol] = dict(sarite)
            rand = next((z for z in zile if str(z["Date"])[:10] == zi.isoformat()), None)
        csv = ANTET_TRANZACTII + b"\n"
        if azi:
            try:
                dob = self.dobanda(simbol, rand, azi)
            except ValueError:
                if istoric or rand is not None:
                    raise
                rand = next((z for z in ale_lui(simbol, self.c.daily_values(simbol, zi, zi), "DailyValues", zi, zi)
                             if str(z["Date"])[:10] == zi.isoformat()),
                            None)            # în ședință, rândul zilei poate lipsi: atunci emisiunea rămâne nescrisă
                dob = self.dobanda(simbol, rand, azi)
            csv = tranzactii_csv(simbol, azi, dob, piata)
        _verifica_valoarea(simbol, csv, rand)
        return fragment, self.registrul(simbol), csv


@contextmanager
def deschide(zi: date, client=None, parola=None):
    """`Sursa` pe o conexiune logată, închisă la ieșire."""
    coduser, p = (parola or broker.citeste_parola)()
    with (client or broker.Client)() as c:
        c.login(coduser, p)
        yield Sursa(c, zi)


# Datoria 21: istoricul emisiunilor Fidelis în euro, de la listare, din API (datoria 6: API-ul dă tot istoricul).
SURSA_EUR = {"sursa": "API-ul brokerului, DailyValues și Trades de la listare (datoria 21)",
             "formule": SURSA["formule"].split("; Valoare (tranzacții)")[0]
             + "; gardianul valorii: pe fiecare zi, Σ volum × (preț + dobânda calculată la decontare, la 4 zecimale), "
               "brutul la ban, = Value din DailyValues, exact (verifică și dobânda pe euro)",
             "modul": "descarca_api.py, istoric_de_la_listare"}
PAS_TRADES = 366              # zile pe o cerere `Trades`: tot istoricul unei emisiuni, în bucăți de un an


def _trades_de_la(c, simbol: str, de_la: date, pana_la: date) -> list:
    tranz, d = [], de_la
    while d <= pana_la:
        p = min(pana_la, d + timedelta(days=PAS_TRADES - 1))
        tranz += ale_lui(simbol, c.trades(simbol, d, p), "Trades", d, p)
        d = p + timedelta(days=1)
    return tranz


def valoarea_pe_zile(emisiune, zile: list, tranzactii: list, calendar) -> dict:
    """Gardianul valorii pe fiecare zi cu tranzacții: {"la_fel": n, "diferite": [(zi, motiv)], "refuzate":
    [(zi, motiv)]}. „Valoare” refăcută cu dobânda calculată (`tranzactii_csv`) față de `Value`; o zi la care
    dobânda nu se poate calcula e refuzată, nu dedusă."""
    pe_zi = {}
    for t in tranzactii:
        pe_zi.setdefault(_ziua(t).date(), []).append(t)
    rez = {"la_fel": 0, "diferite": [], "refuzate": []}
    for z in zile:
        zi = date.fromisoformat(str(z["Date"])[:10])
        tt = pe_zi.get(zi)
        if not tt or nepotrivire(z, tt):
            continue
        try:
            dob = dobanda.dobanda_acumulata(emisiune, calendar.decontare(zi))
        except ValueError as ex:
            rez["refuzate"].append((zi.isoformat(), str(ex)))
            continue
        try:
            _verifica_valoarea(emisiune.simbol, tranzactii_csv(emisiune.simbol, tt, dob), z)
            rez["la_fel"] += 1
        except ValueError as ex:
            rez["diferite"].append((zi.isoformat(), str(ex)))
    return rez


def istoric_de_la_listare(c, listare_, pana_la: date, calendar) -> tuple:
    """(fragmentul `gvSummar` de la listare până la `pana_la`, zilele sărite, gardianul valorii), pe un client logat.
    Prima zi are variația față de prețul ofertei primare (`OFERTA`), ca la lei. Ultima zi cu `Trades` nepotrivit
    se sare ca oricare alta (seara, `istoric_html` oprește pe ea, fiindcă o poate relua; aici e istoric încheiat)."""
    e = listare_.emisiune
    zile = sorted(ale_lui(e.simbol, c.daily_values(e.simbol, listare_.listare, pana_la), "DailyValues",
                          listare_.listare, pana_la), key=lambda z: str(z["Date"]))
    tranz = _trades_de_la(c, e.simbol, listare_.listare, pana_la)
    sarite = []
    if zile:
        ultima = date.fromisoformat(str(zile[-1]["Date"])[:10])
        if motiv := nepotrivire(zile[-1], [t for t in tranz if _ziua(t).date() == ultima]):
            sarite.append((ultima.isoformat(), motiv))
            zile = zile[:-1]
    fragment = istoric_html(e.simbol, zile, tranz, listare_.listare, sarite, oferta=True)
    return fragment, sarite, valoarea_pe_zile(e, zile, tranz, calendar)


def descarca_eur(pana_la: date, dosar=None, client=None, parola=None, lista=None, calendar=None) -> dict:
    """Istoricul tuturor emisiunilor Fidelis în euro din 2025 (`emisiuni.FISIER_EUR`), în
    `«dosar»/descarcari/«pana_la»/«simbol».html`, cu `sursa.json`; întoarce sumarul pe emisiuni (numărători)."""
    dosar = istoric_bvb.DOSAR_EUR if dosar is None else dosar
    lista = emisiuni.din_2025(emisiuni.incarca(emisiuni.FISIER_EUR), "EUR") if lista is None else lista
    calendar = calendar or zile_bursa.incarca(moneda="EUR")    # zilele TARGET2, în plus
    tinta = dosar / "descarcari" / pana_la.isoformat()
    tinta.mkdir(parents=True, exist_ok=True)
    sumar, erori = {}, {}
    coduser, p = (parola or broker.citeste_parola)()
    with (client or broker.Client)() as c:
        c.login(coduser, p)
        for s in sorted(lista):
            if lista[s].listare > pana_la:
                continue
            try:
                fragment, sarite, valoarea = istoric_de_la_listare(c, lista[s], pana_la, calendar)
            except (ValueError, broker.EroareAPI) as ex:
                erori[s] = str(ex)
                continue
            (tinta / f"{s}.html").write_text(fragment, encoding="utf-8", newline="")
            sumar[s] = {"zile": fragment.count("<tr>") - 1, "sarite": dict(sarite),
                        "valoarea": {"la_fel": valoarea["la_fel"], "diferite": dict(valoarea["diferite"]),
                                     "refuzate": dict(valoarea["refuzate"])}}
    (tinta / "sursa.json").write_text(json.dumps(
        {**SURSA_EUR, "pana_la": pana_la.isoformat(), "descarcat": datetime.now().isoformat(timespec="seconds"),
         "emisiuni": sumar, **({"erori": erori} if erori else {})}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    return {"emisiuni": sumar, "erori": erori}
