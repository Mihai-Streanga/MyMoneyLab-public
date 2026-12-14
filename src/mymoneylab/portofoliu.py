"""Portofoliul autorului (cererea lui, 3.11.2026): într-un singur loc ce a cumpărat, la cât, cum stă acum, la ce preț
se vinde pentru ținta lui și câți bani are disponibili, fără drumul prin trei pagini ale platformei.

Sursa e API-ul brokerului (`din_api`, `la_zi`, de la 4.11.2026): pozițiile, cash-ul, ordinele deschise și ziua cu netul
din execuții; instantaneul stă lângă portofoliul salvat. Fără el (API-ul necitit), sursa rămâne lipitura de la broker: „Portofoliu” → asistentul AI → „Alt asistent
AI” → „Copiați”. E un JSON cu `holdings`: simbolul, cantitatea, `avgPrice` (costul mediu pe titlu, cu dobânda și
comisionul: R3202A 103,2431 = 103,14 × 1,001), `marketPrice` (brutul la prețul curent: ultimul preț + dobânda la T+2)
și cash-ul (`type` „CASH”, cantitatea în lei). Lipitura n-are ziua cumpărării și nici prețul net: le dă autorul, o dată
pe poziție (din lista „Ordine”), sau le dau confirmările din e-mail (`din_confirmari`: o cumpărare confirmată cât
poziția, cu netul găsit; la citire, fără scriere; pe 4.11.2026, la cele trei poziții date de mână, ziua și netul din
e-mail ies la fel). Totul stă în `date/personal/portofoliu.json`, ignorat de git.

Pe fiecare poziție cu ziua și prețul net, cifrele vin din `calculator.calculeaza`, fără formule proprii:
  - cumpărarea, cu dobânda plătită și comisionul; verificată față de platformă: cantitatea × `avgPrice`, la ban;
  - ultimul preț = închiderea ultimei zile cu tranzacții pe REGT (`istoric_lipit`), și evoluția față de prețul net;
  - vânzarea la ultimul preț, în ședința următoare: profitul pe cele trei rânduri (din preț, din cupon, net);
  - break-even-ul și prețul pentru ținta P% din totalul cumpărării (`--tinta`, implicit 0,3, schimbabilă: fără țintă fixă, 11a);
  - randamentul la prețul cumpărării și la prețul țintei (`randament.py`): cât ar trebui să scadă dobânda pieței.
Ședința vânzării: azi, dacă e zi de bursă și e înainte de 17:45; altfel, următoarea zi de bursă.

Câștigul pe tot portofoliul (cererea autorului, 7.11.2026: la fiecare deschidere a aplicației, pe pagina de pornire):
`castig_total` = cash + cupoanele de încasat pe titlurile vândute după data de referință (`cupoane_de_incasat`) +
încasarea netă a vânzării la ultimul preț, pe fiecare poziție − (depunerile − retragerile) din API (`Activity`
„In” și „Out”); numai cu API-ul, fiindcă lipitura n-are depunerile.

Banii pentru ordine noi (cererea autorului: platforma arată cash-ul, nu cât rămâne după ordinele deschise): lipitura n-are
ordinele, deci autorul le trece (simbolul, cantitatea, prețul net, valabil până la). Fiecare ordin de cumpărare blochează
totalul lui din calculator, pe ședința de acum: valoarea + dobânda + comisionul; cele expirate nu mai blochează.
Disponibil pentru ordine noi = cash − Σ blocat. Cât blochează platforma exact nu e verificat: se compară cu mesajul ei la
primul ordin respins. Ordinele de vânzare (cele deschise pe pozițiile ținute) nu blochează bani; intră în „Forecast”
cu limita lor.

Prețul din lista „Ordine” a platformei nu e cel net (refăcut din capturile autorului, 4.11.2026, pe 10 ordine):
  - la vânzare: prețul net + dobânda acumulată la decontarea ședinței de acum (R2709A 100,46 + 0,9863 = 101,4463);
  - la cumpărare: prețul net + cuponul întreg pe un an, în lei pe titlu (R3003A și R3005A, ambele cu cuponul 7,80,
    apar amândouă la 107,5677 = 99,7677 + 7,80, deși dobânzile lor acumulate diferă); cu prețurile nete astfel, nicio
    cumpărare nu atinge tranzacțiile zilei, ca în listă (0 executate). Prețul net dedus e de confirmat de autor.
Ce blochează platforma pe o cumpărare („Sume blocate”): cantitatea × prețul din listă, la ban, + comisionul pe ea, la
ban; plus cumpărările nedecontate. Pe capturile din 4.11.2026: 4.702,18, refăcut la ban. Lista se poate lipi întreagă
(`din_lista`): rândurile cu simbolul, tipul, cantitatea, cantitatea executată și prețul. Fără verdicte și fără recomandări.

`py -m mymoneylab.portofoliu [--tinta P] [--api [--instantaneu]]`, cu `src` pe PYTHONPATH; `--api` citește contul și tipărește proba
sursei, numai cu numărători; cu `--instantaneu`, pe ultima citire salvată, fără conectare (B78).
"""
import json
import os
import re
import sys
import threading
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from mymoneylab import calculator, costuri, dobanda, emisiuni, istoric, istoric_lipit, randament, zile_bursa
from mymoneylab.forma import zi_ro
from mymoneylab.raport import _n

FISIER = Path(__file__).resolve().parents[2] / "date" / "personal" / "portofoliu.json"
FISIER_AUTOR = FISIER          # API-ul se citește numai pentru el, nu pentru un portofoliu de probă (`la_zi`)
TINTA = Decimal("0.3")       # valoarea de pornire a câmpului, % din totalul cumpărării; nu un prag (datoria 11a, 11.11.2026)
SFARSITUL_SEDINTEI = time(17, 45)
CUMPARARE, VANZARE = "cumparare", "vanzare"
DEPUNERE = "In"              # `Activity.OpType` al depunerii de bani în cont (2 din 2 pe contul real, 7.11.2026)
RETRAGERE = "Out"            # al retragerii, cu suma negativă: 2 din 2 pe contul real, 10.12.2026 (−1.100 și −1.050 lei,
                             # în ziua decontării; cash-ul din `Portfolio` scăzut cu amândouă, la ban)


def e_retragere(tip, moneda, suma) -> bool:
    """O operație din `Activity` e retragere: „Out”, în lei (moneda lipsă se ia lei, ca la depuneri), suma negativă."""
    return tip == RETRAGERE and moneda in ("RON", "", None) and suma is not None and Decimal(suma) < 0


def _necunoscuta(tip, moneda) -> str:
    """Eticheta unei operații pe care calculul n-o știe socoti: depunerea sau retragerea în altă monedă poartă moneda."""
    return f"{tip} ({moneda})" if tip in (DEPUNERE, RETRAGERE) and moneda not in ("RON", "", None) else str(tip)


@dataclass(frozen=True)
class Pozitie:
    simbol: str
    cantitate: int
    cost_mediu: Decimal               # `avgPrice` din platformă, pe titlu
    zi: date | None                   # ziua cumpărării, dată de autor
    pret: Decimal | None              # prețul net al cumpărării, dat de autor
    calcul: calculator.Calcul | None  # cu vânzarea la ultimul preț și ținta
    ultimul: tuple | None             # (ziua, închiderea), sau (ziua, ultimul preț de azi, ora sau None) din API
    y_cumparare: Decimal | None
    y_tinta: Decimal | None
    lipsa: str                        # de ce nu se calculează, când nu se calculează
    y_ultimul: Decimal | None = None  # randamentul la ultimul preț, pe decontarea vânzării
    pret_piata: Decimal | None = None # `marketPrice` din platformă (brutul la prețul curent), pe titlu
    loturi: tuple = ()                # cumpărările în tranșe, (ziua, netul, cantitatea); gol la o singură cumpărare
    nume: str = ""                    # numele firmei, la acțiuni și ETF-uri (`Symbol.Name` din API)

    @property
    def investit(self) -> Decimal:
        return self.cantitate * self.cost_mediu

    @property
    def potrivit(self) -> bool | None:
        """Costul din calculator, la ban, față de platformă; None fără calcul."""
        if self.calcul is None:
            return None
        return abs(self.calcul.variante[0].cumparare.total - self.investit) < Decimal("0.01")


@dataclass(frozen=True)
class Portofoliu:
    copiat: datetime | None
    cash: Decimal
    pozitii: tuple
    tinta: Decimal
    zi_vanzare: date
    ordine: tuple = ()                # (Ordin deschis, …), în ordinea trecerii
    acum: date | None = None
    sursa: str = "lipitura"         # „api” cu instantaneul `din_api`
    depuneri: Decimal | None = None   # Σ `Activity` „In”, în lei; None fără API (lipitura nu le are)
    necunoscute: tuple = ()           # tipurile din `Activity` care nu sunt cumpărare, vânzare, depunere sau retragere
    lista_depuneri: tuple | None = None   # (ziua, suma), fiecare depunere; None în instantaneele de dinainte de 9.11.2026
    alte_operatii: tuple | None = None    # (ziua, tipul, suma, moneda): nici cumpărare, nici vânzare, nici depunere în lei
    cupoane_de_incasat: tuple = ()    # (CuponDeIncasat, …): titluri vândute după data de referință, cupon neplătit încă
    lista_retrageri: tuple | None = None  # (ziua, suma pozitivă): „Out” în lei din `alte_operatii`

    @property
    def retrageri(self) -> Decimal:
        return sum((s for _, s in self.lista_retrageri or ()), Decimal(0))

    @property
    def depus_net(self) -> Decimal | None:
        """Banii puși în cont și rămași acolo: Σ depunerile − Σ retragerile."""
        return None if self.depuneri is None else self.depuneri - self.retrageri

    @property
    def de_incasat(self) -> Decimal:
        return sum((c.suma for c in self.cupoane_de_incasat), Decimal(0))

    @property
    def blocat(self) -> Decimal:
        """Ce blochează platforma („Sume blocate”): ordinele de cumpărare active + cumpărările încă nedecontate."""
        return sum((o.total for o in self.ordine if o.activ and o.tip == CUMPARARE and o.total is not None),
                   Decimal(0)) + self.nedecontat

    @property
    def nedecontat(self) -> Decimal:
        """Totalul cumpărărilor cu decontarea (T+2) după ziua de acum: platforma le ține în „Sume blocate” până atunci."""
        # fiecare la ban, cum o ține platforma (1.066,9659 → 1.066,97, „Cost Total” pe R3112A, 4.11.2026)
        return sum((x.calcul.variante[0].cumparare.total.quantize(_BAN, rounding=ROUND_HALF_UP)
                    for x in self.pozitii if x.calcul is not None and
                    self.acum is not None and x.calcul.decontare > self.acum), Decimal(0))

    @property
    def ordine_blocate(self) -> Decimal:
        """Ordinele de cumpărare active, fiecare la ban (cantitatea × prețul din listă + comisionul)."""
        return self.blocat - self.nedecontat

    @property
    def disponibil(self) -> Decimal:
        """Cash − ordinele de cumpărare active, ca „Disponibil” din fereastra ordinului (5.11.2026: la 2 bani, cu 6
        ordine; platforma nu rotunjește ordinele la ban). Cumpărările nedecontate sunt deja scăzute din cash, deși
        platforma le numără în „Sume blocate” (`blocat`); scăzute încă o dată, disponibilul ieșea cu ele mai mic."""
        return self.cash - self.ordine_blocate


@dataclass(frozen=True)
class OrdinDeschis:
    simbol: str
    cantitate: int
    pret: Decimal
    pana_la: date | None              # None: deschis („Open” în platformă), până la anulare
    activ: bool                       # valabil azi sau mai târziu
    total: Decimal | None             # cât blochează, ca platforma; None cu eroare sau la vânzare
    eroare: str = ""
    tip: str = "cumparare"            # CUMPARARE sau VANZARE
    brut: Decimal | None = None       # prețul din lista „Ordine” a platformei, refăcut (`in_lista`)
    calcul: calculator.Calcul | None = None   # vânzarea: la limita ta; cumpărarea: dacă se execută acum (`_la_ordin`)
    brut_decontare: Decimal | None = None     # cumpărarea: net + dobânda la decontare, fără comision

    @property
    def stare(self) -> str:
        if not self.activ:
            return "expirat, nu mai blochează" if self.tip == CUMPARARE else "expirat"
        if self.tip == VANZARE:
            return "vânzare, nu blochează bani"
        return f"eroare: {self.eroare}" if self.total is None else f"blochează {_lei(self.total)}"


PROFIL_BLOCARE = "fidelis_din_2025"   # comisionul pe ordinele de cumpărare; emisiunile vechi au și fixul (neverificat)
_BAN = Decimal("0.01")
_ZEC4 = Decimal("0.0001")


ZILE_LISTA_CUMPARARE = 356   # măsurat, nu documentat: vezi `in_lista`


def in_lista(e, tip: str, pret: Decimal, decontare: date) -> Decimal:
    """Prețul din lista „Ordine” a platformei. La vânzare: net + dobânda la decontarea ședinței de acum (3 din 3). La
    cumpărare: net + cuponul × 356/365 — netul din API (`Orders.Price`) față de capturile listei, 4.11.2026: 8 din 12
    (R3606A: 355/365; R2709A, R3010A, R3201A: net + dobânda la decontarea zilei ordinului, nelămurit). Cu cuponul
    întreg, cum se dedusese din capturi, nicio potrivire, iar netul ieșea mai mic cu ~0,19 (R3005A 99,7677 în loc
    de 99,96)."""
    if tip == CUMPARARE:
        return pret + e.cupon_lei * ZILE_LISTA_CUMPARARE / dobanda.ZILE_AN
    return pret + dobanda.dobanda_acumulata(e, decontare)


def din_pret_lista(e, tip: str, pret_lista: Decimal, decontare: date) -> Decimal:
    """Invers: prețul net, la 4 zecimale, din prețul din listă."""
    return (pret_lista - in_lista(e, tip, Decimal(0), decontare)).quantize(_ZEC4, rounding=ROUND_HALF_UP)


def blocat_platforma(cantitate: int, pret_lista: Decimal, rata: Decimal) -> Decimal:
    """Ce blochează platforma pe o cumpărare: valoarea la prețul din listă, la ban, + comisionul pe ea, la ban."""
    valoare = (cantitate * pret_lista).quantize(_BAN, rounding=ROUND_HALF_UP)
    return valoare + (valoare * rata).quantize(_BAN, rounding=ROUND_HALF_UP)


_RAND_LISTA = re.compile(r"(R\d{4}[A-Z])\s+(Cumparare|Cumpărare|Vanzare|Vânzare)\s+(\d+)\s+(\d+)\s+(\d+[.,]\d+)",
                         re.IGNORECASE)


def din_lista(text: str, d: dict, acum: datetime | None = None, calendar=None, lista=None) -> dict:
    """Lista „Ordine” copiată din platformă (rândurile selectate, Ctrl+C) peste ordinele salvate: le înlocuiește pe toate,
    deschise până la anulare, cu prețul net dedus din cel din listă, pe ședința de acum. Ordinele executate parțial
    intră cu cantitatea rămasă."""
    calendar = calendar or zile_bursa.incarca()
    lista = lista or emisiuni.incarca()
    decontare = calendar.decontare(ziua_vanzarii(acum or datetime.now(), calendar))
    ordine = []
    for s, tip, q, executat, pret in _RAND_LISTA.findall(text):
        s, tip = s.upper(), CUMPARARE if tip.lower().startswith("cump") else VANZARE
        if s not in lista:
            raise ValueError(f"{s} nu e în lista emisiunilor Fidelis")
        ramas = int(q) - int(executat)
        if ramas <= 0:
            continue
        net = din_pret_lista(lista[s].emisiune, tip, Decimal(pret.replace(",", ".")), decontare)
        ordine.append({"simbol": s, "cantitate": ramas, "pret": str(net), "pana_la": None, "tip": tip})
    if not ordine:
        raise ValueError("niciun ordin recunoscut: se copiază rândurile din „Ordine” (simbolul, tipul, cantitatea, "
                         "cantitatea executată, prețul)")
    return {**d, "ordine": ordine}


DESCARCARI = Path.home() / "Downloads"


def incarca(cale=None) -> dict:
    """Calea implicită e `FISIER` din momentul apelului, nu din cel al importului: un test care îl schimbă nu
    ajunge la portofoliul autorului (4.11.2026, o probă prin server a scris în el, cu `cale=FISIER` ca implicit)."""
    cale = Path(cale or FISIER)
    return json.loads(cale.read_text(encoding="utf-8")) if cale.is_file() else {"cumparari": {}}


def inainte(cale) -> Path:
    """Copia de dinaintea ultimei salvări, lângă fișier."""
    cale = Path(cale)
    return cale.with_name(f"{cale.stem}-inainte-de-ultima-salvare{cale.suffix}")


def salveaza(d: dict, cale=None) -> None:
    """Scrie portofoliul; versiunea de dinainte rămâne în `inainte(cale)` (o operație care înlocuiește face întâi
    copie)."""
    cale = Path(cale or FISIER)
    cale.parent.mkdir(parents=True, exist_ok=True)
    if cale.is_file():
        inainte(cale).write_bytes(cale.read_bytes())
    cale.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def lipeste(text: str, d: dict, acum: datetime | None = None) -> dict:
    """Lipitura de la broker peste portofoliul salvat: pozițiile se înlocuiesc, ziua și prețul date rămân."""
    try:
        nou = json.loads(text)
    except json.JSONDecodeError as e:
        # cu text în jur (un rând înainte, ```json … ```): obiectul dintre prima „{” și ultima „}”
        a, b = text.find("{"), text.rfind("}")
        try:
            nou = json.loads(text[a:b + 1]) if 0 <= a < b else None
        except json.JSONDecodeError:
            nou = None
        if nou is None:
            raise ValueError(f"nu e textul copiat de la broker (JSON): {e}") from None
    if not isinstance(nou, dict) or not isinstance(nou.get("holdings"), list):
        raise ValueError("lipsește lista „holdings”: se copiază „Portofoliul dumneavoastră”, nu listele urmărite")
    for h in nou["holdings"]:
        for camp in ("symbol", "quantity", "avgPrice", "type"):
            if camp not in h:
                raise ValueError(f"o poziție fără „{camp}”: {h}")
    return {**d, "copiat": (acum or datetime.now()).isoformat(timespec="seconds"), "holdings": nou["holdings"],
            "cumparari": d.get("cumparari", {})}


def din_confirmari(d: dict, confirmari_: dict, de_unde: str = "confirmările din e-mail", eticheta: str = "e-mail") -> dict:
    """Ziua și prețul net ale pozițiilor fără ele, din confirmările brokerului din e-mail (cererea autorului, 4.11.2026;
    `confirmari.py`), la citire, fără să scrie portofoliul. Ce a dat autorul rămâne. Se completează numai când nu e
    nimic de ghicit: cumpărările confirmate ale emisiunii, toate cu netul găsit, dau exact cantitatea deținută, iar
    emisiunea n-are vânzări confirmate; mai multe cumpărări în aceeași zi dau media netului, ponderată cu cantitatea, la
    4 zecimale; cumpărările din zile diferite (tranșele) intră fiecare în `loturi`, cu ziua, netul și cantitatea ei, iar
    ziua și netul poziției sunt prima zi și media, numai pentru afișare. Altfel, motivul intră în `nefolosite`, iar poziția arată de ce n-are calcul. Aceeași regulă
    pe execuțiile din API (`din_api`), cu `de_unde` și `eticheta` lor."""
    date_ = dict(d.get("cumparari", {}))
    nefolosite = {}
    for h in d.get("holdings", []):
        s = h.get("symbol")
        if h.get("type") == "CASH" or s in date_:
            continue
        ale = [c for c in confirmari_.values() if c.simbol == s]
        cump = [c for c in ale if c.sens == "cumparare"]
        if not cump:
            continue
        q = int(h["quantity"])
        if any(c.sens != "cumparare" for c in ale):
            nefolosite[s] = f"{de_unde} au și vânzări: ziua și prețul net se dau de mână"
        elif any(c.pret_net is None for c in cump):
            nefolosite[s] = f"{de_unde}: o cumpărare n-are încă netul (îl găsește descărcarea de seară)"
        elif sum(c.cantitate for c in cump) != q:
            nefolosite[s] = (f"{de_unde} dau {sum(c.cantitate for c in cump)} titluri, nu {q}: ziua și "
                             "prețul net se dau de mână")
        elif len({c.zi for c in cump}) > 1:          # în tranșe: fiecare cumpărare cu ziua și netul ei (9.11.2026)
            cump = sorted(cump, key=lambda c: (c.zi, c.ora))
            net = (sum(c.cantitate * c.pret_net for c in cump) / q).quantize(_ZEC4, rounding=ROUND_HALF_UP)
            date_[s] = {"zi": cump[0].zi.isoformat(), "pret": str(net),
                        "loturi": [{"zi": c.zi.isoformat(), "pret": str(c.pret_net), "cantitate": c.cantitate}
                                   for c in cump],
                        "sursa": f"{eticheta}: " + ", ".join(f"#{c.numar}" for c in cump)}
        else:
            net = (sum(c.cantitate * c.pret_net for c in cump) / q).quantize(_ZEC4, rounding=ROUND_HALF_UP)
            date_[s] = {"zi": cump[0].zi.isoformat(), "pret": str(net),
                        "sursa": f"{eticheta}: " + ", ".join(f"#{c.numar}" for c in sorted(cump, key=lambda c: c.ora))}
    return {**d, "cumparari": date_, **({"nefolosite": nefolosite} if nefolosite else {})}


# --- Sursa din API (decizia autorului, 4.11.2026: un document de lucru privat) ---

VECHIME_API = timedelta(minutes=15)


@dataclass(frozen=True)
class Executie:
    """O execuție din `Activity`, în forma confirmărilor din e-mail, ca `din_confirmari` să le citească la fel."""
    numar: str
    simbol: str
    sens: str
    zi: date
    ora: datetime
    cantitate: int
    pret_net: Decimal | None


def _zec4(x) -> Decimal:
    """Valorile API vin ca float (pe 32 de biți, la `Portfolio`): la 4 zecimale, ca în platformă."""
    return Decimal(f"{float(x):.4f}")


def _ora_api(text: str) -> datetime:
    """„2026-11-03T10:39:00.123Z” → 10:39:00: „Z”-ul API-ului e pus degeaba, ora e deja cea locală (licitația de
    deschidere vine la 10:00:00, `docs/API-broker.md`; vânzarea R3003A, „14:29:45.337Z”, e la 14:29:45 pe BVB).
    Socotită ca UTC, ieșea cu 2 ore mai târziu în istoric și la ora ultimului preț (găsit pe 10.11.2026)."""
    return datetime.fromisoformat(str(text)[:19])


def instantaneu(cale=None) -> Path:
    """Ultimul răspuns al API-ului, prelucrat, lângă portofoliul salvat (în `date/personal/`)."""
    return Path(cale or FISIER).with_name("portofoliu-api.json")


NET_EXACT = "tranzactie"     # `operatii[].net_din`: netul luat din tranzacția BVB; „aproximat”: brutul − dobânda


def _net_si_sursa(client, simbol: str, ora: datetime, brut: Decimal, dob: Decimal) -> tuple:
    """Netul exact al execuției: prețul tranzacției BVB din aceeași zi (`Trades`) al cărui brut (preț + dobânda) e,
    la ban, `Activity.Price`, cea mai apropiată de ora execuției. Fără ea, brutul − dobânda: `Activity.Price` e rotunjit
    la ban, deci netul iese cu până la o jumătate de ban alături (4.11.2026: 6 din 6 la ≤ 0,01 de confirmările din
    e-mail, 1 din 6 la 0,0001)."""
    from mymoneylab.broker import EroareAPI
    try:
        tt = client.trades(simbol, ora.date(), ora.date())
    except (EroareAPI, OSError):   # rămâne netul aproximativ; portofoliul nu pică din cauza ei
        tt = []
    potrivite = [t for t in tt if abs(_zec4(t["Price"]) + dob - brut) <= Decimal("0.005")]
    if potrivite:
        t = min(potrivite, key=lambda t: abs((_ora_api(t["Date"]) - ora).total_seconds()))
        return _zec4(t["Price"]), True
    return (brut - dob).quantize(_ZEC4, rounding=ROUND_HALF_UP), False


def _simbolul(client, simbol: str, cache: dict) -> dict:
    """`Symbol`, o dată pe simbol; o eroare a cererii dă {}: titlul rămâne fără net și fără nume (nu se ghicește)."""
    from mymoneylab import broker
    if simbol not in cache:
        try:
            cache[simbol] = client.symbol(simbol)
        except (broker.EroareAPI, OSError):
            cache[simbol] = {}
    return cache[simbol]


def din_api(client, acum: datetime | None = None, calendar=None, lista=None, cunoscute=None) -> dict:
    """Portofoliul din API, în forma lipiturii: `Portfolio` dă pozițiile și cash-ul (`PType` B, „RON”); `Orders` cu
    `Status` R („la executie”), ordinele deschise, cu cantitatea rămasă (`ActiveQty`) și prețul net (`Price`; `NetPrice`
    e același, diferit numai prin rotunjirea float); `Activity`, cumpărările și vânzările, din care ziua și netul
    pozițiilor ies cu regula din `din_confirmari`. `Activity.Price` e brutul execuției (comisionul = 0,1% × cantitatea ×
    `Price`, 6 din 6), deci netul = brutul − dobânda la decontare. Clientul e deschis și autentificat.
    `cunoscute`: execuțiile citirii de dinainte ({numărul: rândul din `operatii`}); netul uneia aflat exact din `Trades`
    (`net_din` = „tranzactie”), cu același simbol, preț și oră, se ia de acolo, fără cerere: o execuție trecută nu se mai
    schimbă (autorul, 18.11.2026: „Actualizează API” dura 20 s, din care 19 s pauze pentru limita de 18 cereri la 10 s,
    cu 24 de cereri `Trades`)."""
    acum = acum or datetime.now()
    calendar = calendar or zile_bursa.incarca()
    lista = lista or emisiuni.incarca()
    holdings = []
    for r in client.portfolio():
        if r.get("PType") == "B":
            if r.get("Ccy") != "RON":
                raise ValueError(f"cash în {r.get('Ccy')}: portofoliul socotește numai în lei")
            holdings.append({"symbol": r["Symbol"], "quantity": float(r["Quantity"]), "avgPrice": 1, "type": "CASH"})
        else:
            holdings.append({"symbol": r["Symbol"], "quantity": int(r["Quantity"]), "avgPrice": float(_zec4(r["AvgPrice"])),
                             "marketPrice": float(_zec4(r["MarketPrice"])), "type": "ASSET"})
    ordine = [{"simbol": o["Symbol"], "cantitate": int(o["ActiveQty"]), "pret": str(_zec4(o["Price"])), "pana_la": None,
               "tip": CUMPARARE if o["OpType"] == "Buy" else VANZARE}
              for o in client.orders(None, None) if o.get("Status") == "R" and int(o.get("ActiveQty") or 0) > 0]
    from mymoneylab import broker
    executii, tipuri, motive, operatii, cache = {}, {}, {}, [], {}
    depuneri, necunoscute, lista_depuneri, alte = Decimal(0), set(), [], []
    for a in client.activity(date(acum.year - 4, 1, 1), acum.date()):
        if a.get("OpType") == DEPUNERE and a.get("Ccy", "RON") == "RON":
            depuneri += _zec4(a["Ammount"])
            lista_depuneri.append({"zi": _ora_api(a["Date"]).date().isoformat(), "suma": str(_zec4(a["Ammount"]))})
            continue
        if a.get("OpType") not in ("Buy", "Sell"):
            # retragerile („Out” în lei) stau tot aici, în `alte`; `calculeaza` le scoate în `lista_retrageri`
            if not e_retragere(a.get("OpType"), a.get("Ccy"), a.get("Ammount")):
                necunoscute.add(_necunoscuta(a.get("OpType"), a.get("Ccy")))
            alte.append({"zi": _ora_api(a["Date"]).date().isoformat() if a.get("Date") else None,
                         "tip": str(a.get("OpType")), "moneda": str(a.get("Ccy") or ""),
                         "suma": str(_zec4(a["Ammount"])) if a.get("Ammount") is not None else None})
            continue
        ora = _ora_api(a["Date"])
        net, s, net_din = None, a["Symbol"], None
        n = str(a.get("TranzNo"))
        vechi = (cunoscute or {}).get(n)
        if s in lista and vechi and vechi.get("net_din") == NET_EXACT and vechi.get("net") is not None and (
                vechi.get("simbol"), vechi.get("pret"), vechi.get("ora")) == (
                s, istoric.din_activity(a, ora)["pret"], ora.isoformat(timespec="seconds")):
            net, net_din = Decimal(vechi["net"]), NET_EXACT
        elif s in lista:
            dob = dobanda.dobanda_acumulata(lista[s].emisiune, calendar.decontare(ora.date()))
            net, exact = _net_si_sursa(client, s, ora, _zec4(a["Price"]), dob)
            net_din = NET_EXACT if exact else "aproximat"
        else:
            if s not in tipuri:
                tipuri[s] = broker.fara_dobanda(_simbolul(client, s, cache))
            if tipuri[s]:
                net = _zec4(a["Price"])      # acțiune, ETF: fără dobândă, prețul execuției e netul
            else:
                motive[s] = ("execuțiile din API: obligațiune din afara listei Fidelis, fără calculul dobânzii: "
                             "ziua și prețul net se dau de mână")
        operatii.append({**istoric.din_activity(a, ora, net), **({"net_din": net_din} if net_din else {})})
        executii[n] = Executie(n, a["Symbol"], CUMPARARE if a["OpType"] == "Buy" else VANZARE, ora.date(), ora,
                               int(a["Quantity"]), net)
    d = din_confirmari({"holdings": holdings, "cumparari": {}}, executii, "execuțiile din API", "API, tranzacția")
    if motive:
        d = {**d, "nefolosite": {**d.get("nefolosite", {}), **motive}}
    fara = sorted(s for s, f in tipuri.items() if f)
    # numele firmei lângă simbol (cererea autorului, 9.11.2026: M → Medlife), la acțiuni și ETF-uri: `Symbol.Name`,
    # cum îl arată platforma în „Nume”; la Fidelis numele e al emitentului, același la toate, deci nu se cere
    nume = {s: str(n) for s in dict.fromkeys(h["symbol"] for h in holdings if h["type"] != "CASH") if s not in lista
            for n in [_simbolul(client, s, cache).get("Name")] if n}
    return {**d, "copiat": acum.isoformat(timespec="seconds"), "sursa": "api", "ordine": ordine,
            "bid": bid_uri(client, [h["symbol"] for h in holdings if h["type"] != "CASH"], cache),
            "depuneri": str(depuneri), "operatii": operatii, "operatii_necunoscute": sorted(necunoscute),
            "lista_depuneri": sorted(lista_depuneri, key=lambda x: x["zi"]),
            "alte_operatii": sorted(alte, key=lambda x: x["zi"] or ""),
            **({"fara_dobanda": fara} if fara else {}), **({"nume": nume} if nume else {}),
            "preturi": preturi_azi(client, [h["symbol"] for h in holdings if h["type"] != "CASH"]
                                   + [o["simbol"] for o in ordine], acum, calendar, cache)}


def bid_uri(client, simboluri, cache: dict) -> dict:
    """Cea mai bună cerere de cumpărare pe fiecare poziție, din `Symbol` („Bid”, „BidQ”), la ora citirii:
    {simbol: {"pret", "cantitate"}} (cererea autorului, 15.11.2026: valoarea „pentru o vânzare pe care poți să o
    realizezi, adică pentru care există cel puțin un bid”). Fără bid (zero, gol, cererea căzută), simbolul lipsește;
    prima pagină ia atunci ultimul preț, marcat. Și la Fidelis: `Level2` omite niveluri bid, `Symbol` nu."""
    rez = {}
    for s in dict.fromkeys(simboluri):
        info = _simbolul(client, s, cache)
        try:
            pret, q = _zec4(info.get("Bid")), int(info.get("BidQ") or 0)
        except (TypeError, ValueError, ArithmeticError):
            continue
        if pret > 0 and q > 0:
            rez[s] = {"pret": str(pret), "cantitate": q}
    return rez


DESCHIDEREA = time(10, 0)      # ședința REGT, ca `deschidere.ORA_DESCHIDERII`


def ziua_si_ora(azi_api: dict) -> tuple:
    """(ziua, ora sau None) unui preț din `preturi_azi`: {"zi"} de la 18.11.2026, fără oră; {"ora"} în citirile
    de dinainte, cu ora ultimei tranzacții (`Trades`)."""
    if "ora" in azi_api:
        ora = datetime.fromisoformat(azi_api["ora"])
        return ora.date(), ora.time()
    return date.fromisoformat(azi_api["zi"]), None


def preturi_azi(client, simboluri, acum: datetime, calendar, cache: dict | None = None) -> dict:
    """Ultimul preț de azi pe fiecare simbol, din `Symbol` (`Price`, când `DayVolume` > 0): {simbol: {"pret", "zi"}},
    fără ora tranzacției (autorul, 18.11.2026, „da”: „Actualizează API” în ~1–2 s în loc de ~10 s; înainte, o cerere
    `Trades` pe fiecare simbol, cu ora). `Symbol` se cere oricum pentru bid (`cache`), deci nicio cerere în plus.
    `Symbol` n-are dată: prețul e „de azi” numai într-o zi de bursă, de la deschidere; înainte, volumul poate fi al
    zilei trecute, iar tranzacții de azi încă nu sunt. Probat pe cont, 18.11.2026, 13:10, 10 titluri: același preț ca
    ultima tranzacție din `Trades`; la R2709A, două tranzacții în aceeași milisecundă (100,2999 și 100,3), `Symbol`
    dă 100,3. Fără volum azi sau cu cererea căzută, simbolul lipsește, iar portofoliul ia închiderea ultimei zile."""
    try:
        zi_bursa = calendar.lucratoare(acum.date())
    except ValueError:                 # anul nu e încă în calendar: numai sfârșitul de săptămână
        zi_bursa = acum.weekday() < 5
    if not zi_bursa or acum.time() < DESCHIDEREA:
        return {}
    cache = {} if cache is None else cache
    rez = {}
    for s in dict.fromkeys(simboluri):
        info = _simbolul(client, s, cache)
        try:
            pret, volum = _zec4(info.get("Price")), float(info.get("DayVolume") or 0)
        except (TypeError, ValueError, ArithmeticError):
            continue
        if pret > 0 and volum > 0:
            rez[s] = {"pret": str(pret), "zi": acum.date().isoformat()}
    return rez


def reimprospateaza(cale=None, acum: datetime | None = None, client=None, parola=None) -> dict:
    """Citește API-ul și scrie instantaneul; întoarce portofoliul. O eroare a legăturii trece mai departe."""
    from mymoneylab import broker
    client = client or broker.Client
    coduser, p = (parola or broker.citeste_parola)()
    tinta = instantaneu(cale)
    try:                                   # execuțiile citirii de dinainte: netul lor exact nu se mai cere
        cunoscute = {o["numar"]: o for o in json.loads(tinta.read_text(encoding="utf-8")).get("operatii", [])}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        cunoscute = {}
    with client() as c:
        c.login(coduser, p)
        d = din_api(c, acum, cunoscute=cunoscute)
    tinta.parent.mkdir(parents=True, exist_ok=True)
    # întâi alături, apoi peste cel vechi (B67, auditul v2): un cititor nu prinde niciodată fișierul pe jumătate
    temporar = tinta.with_name(tinta.name + ".tmp")
    temporar.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(temporar, tinta)
    return d


def de_reimprospatat(cale=None, acum: datetime | None = None) -> bool:
    """La deschiderea paginii: fără instantaneu, cu unul mai vechi de `VECHIME_API`, sau cu unul de dinaintea
    depunerilor (scris înainte de 7.11.2026, fără `depuneri`; înainte de 9.11.2026, fără lista lor)."""
    f = instantaneu(cale)
    if not f.is_file():
        return True
    d = json.loads(f.read_text(encoding="utf-8"))
    return "depuneri" not in d or "lista_depuneri" not in d or (acum or datetime.now()) - datetime.fromisoformat(d["copiat"]) >= VECHIME_API


_LACAT_API = threading.Lock()   # o singură citire a contului odată, din oricare fir al serverului


def la_zi(acum: datetime | None = None, fortat: bool = False) -> str:
    """La deschiderea „Portofoliu”: API-ul, citit din nou când instantaneul are `VECHIME_API` sau mai mult; numai pentru
    portofoliul autorului (un test care schimbă `FISIER` nu ajunge la cont). `fortat`: „Citește din nou”. Întoarce eroarea, ca text, sau gol."""
    from mymoneylab import broker
    if FISIER != FISIER_AUTOR:
        return ""
    with _LACAT_API:   # B67: firul paginii, „/istoric” și „Actualizează API” nu se conectează deodată
        if not (fortat or de_reimprospatat(acum=acum)):
            return ""
        try:
            reimprospateaza(acum=acum)
            return ""
        except (broker.EroareAPI, OSError, ValueError, KeyError) as ex:
            return f"API-ul brokerului n-a răspuns ({str(ex).splitlines()[0] if str(ex) else type(ex).__name__})"


def incarca_complet(cale=None) -> dict:
    """Cu instantaneul API-ului: el, iar pozițiile pe care execuțiile nu le lămuresc iau ziua și netul date de autor
    (din portofoliul salvat). Fără el: portofoliul salvat (lipitura), completat din confirmările din e-mail."""
    f = instantaneu(cale)
    if f.is_file():
        d = json.loads(f.read_text(encoding="utf-8"))
        de_mana = {s: c for s, c in incarca(cale).get("cumparari", {}).items() if s not in d["cumparari"]}
        return {**d, "cumparari": {**d["cumparari"], **de_mana}}
    from mymoneylab import confirmari      # aici: `confirmari` trage, prin `deschidere`, descărcarea
    return din_confirmari(incarca(cale), confirmari.incarca())


def cumparare(d: dict, simbol: str, zi: str, pret: str) -> dict:
    """Ziua și prețul net ale unei poziții, date de autor."""
    z, p = date.fromisoformat(zi), Decimal(pret)
    if p <= 0:
        raise ValueError(f"prețul net e peste zero, nu {pret}")
    return {**d, "cumparari": {**d.get("cumparari", {}), simbol: {"zi": z.isoformat(), "pret": str(p)}}}


def ordin(d: dict, simbol: str, cantitate: int, pret: str, pana_la: str | None, tip: str = CUMPARARE) -> dict:
    """Un ordin deschis, de cumpărare sau de vânzare, dat de autor; prețul e cel net."""
    if cantitate <= 0 or Decimal(pret) <= 0:
        raise ValueError("cantitatea și prețul sunt peste zero")
    if tip not in (CUMPARARE, VANZARE):
        raise ValueError(f"tipul ordinului e „{CUMPARARE}” sau „{VANZARE}”, nu „{tip}”")
    o = {"simbol": simbol, "cantitate": cantitate, "pret": str(Decimal(pret)),
         "pana_la": date.fromisoformat(pana_la).isoformat() if pana_la else None, "tip": tip}
    return {**d, "ordine": d.get("ordine", []) + [o]}


def ziua_vanzarii(acum: datetime, calendar) -> date:
    zi = acum.date()
    if calendar.lucratoare(zi) and acum.time() < SFARSITUL_SEDINTEI:
        return zi
    zi += timedelta(days=1)
    while not calendar.lucratoare(zi):
        zi += timedelta(days=1)
    return zi


def ultimul_pret(simbol: str) -> tuple | None:
    """(ziua, închiderea) ultimei zile cu tranzacții pe REGT, din istoricul lipit."""
    try:
        ist = istoric_lipit.incarca(simbol)
    except (OSError, ValueError):
        return None
    return next(((z.zi, z.inchidere) for z in ist.zile if z.piata == "REGT" and z.volum), None)


def y_loturi(e, calcul) -> Decimal:
    """Randamentul la cumpărare al unei poziții în tranșe: randamentul fiecărei tranșe, la netul și decontarea ei,
    ponderat cu totalul plătit pe ea (media pe bani, o aproximare: nu e randamentul fluxurilor puse la un loc)."""
    ponderi = [(c.variante[0].cumparare.total, randament.randament(e, c.pret, c.decontare)) for c in calcul.loturi]
    return sum((t * y for t, y in ponderi), Decimal(0)) / sum((t for t, _ in ponderi), Decimal(0))


ETF, ACTIUNE, FIDELIS = 0, 1, 2     # ordinea pozițiilor pe pagină (cererea autorului, 9.11.2026)


def fel(simbol: str, lista) -> int:
    """Felul titlului, pentru ordine: Fidelis = în `emisiuni.json`; ETF = simbolul se termină în „ETF” (toate cele 10
    de pe piața reglementată BVB, `docs/Actiuni-ETF.md`); altfel, acțiune."""
    return FIDELIS if simbol in lista else ETF if simbol.upper().endswith("ETF") else ACTIUNE


def in_ordine(simboluri_sau_obiecte, lista, simbol=lambda x: x.simbol) -> list:
    """ETF-urile, apoi acțiunile, apoi Fidelis; în fiecare grup, după simbol."""
    return sorted(simboluri_sau_obiecte, key=lambda x: (fel(simbol(x), lista), simbol(x)))


def calculeaza(d: dict, tinta: Decimal = TINTA, acum: datetime | None = None) -> Portofoliu:
    calendar = zile_bursa.incarca()
    zi_v = ziua_vanzarii(acum or datetime.now(), calendar)
    lista = emisiuni.incarca()
    poz, cash = [], Decimal(0)
    for h in d.get("holdings", []):
        if h["type"] == "CASH":
            cash += Decimal(str(h["quantity"]))
            continue
        s, q, cm = h["symbol"], int(h["quantity"]), Decimal(str(h["avgPrice"]))
        c = d.get("cumparari", {}).get(s)
        zi, pret = (date.fromisoformat(c["zi"]), Decimal(c["pret"])) if c else (None, None)
        loturi = tuple((date.fromisoformat(l["zi"]), Decimal(l["pret"]), int(l["cantitate"]))
                       for l in c.get("loturi", ())) if c else ()
        ultimul = ultimul_pret(s)
        azi_ = d.get("preturi", {}).get(s)
        if azi_:                           # ultimul preț de azi, din API: (ziua, prețul, ora sau None)
            zi_azi, ora_azi = ziua_si_ora(azi_)
            ultimul = (zi_azi, Decimal(azi_["pret"]), ora_azi)
        calcul = y_c = y_t = y_u = None
        lipsa = ""
        if c is None:
            lipsa = d.get("nefolosite", {}).get(s) or "lipsesc ziua cumpărării și prețul net (din lista „Ordine”)"
        elif s not in lista and s in d.get("fara_dobanda", ()):
            lipsa = (f"acțiune sau ETF, cumpărat pe {zi:%d.%m.%Y} la "
                     f"{str(pret.quantize(Decimal('0.0001'))).replace('.', ',')} (din API): costul, profitul și "
                     "ținta se calculează deocamdată numai la titlurile de stat")
        elif s not in lista:
            lipsa = "nu e în lista emisiunilor Fidelis"
        else:
            try:
                e = lista[s].emisiune
                if loturi:
                    if sum(l[2] for l in loturi) != q:
                        raise ValueError(f"tranșele dau {sum(l[2] for l in loturi)} titluri, nu {q}")
                    calcul = calculator.calculeaza_loturi(loturi, ultimul[1] if ultimul else None, simbol=s,
                                                          zi_vanzare=zi_v, tinta=tinta, calendar=calendar, lista=lista)
                    y_c = y_loturi(e, calcul)
                else:
                    calcul = calculator.calculeaza(q, pret, ultimul[1] if ultimul else None, simbol=s, zi=zi,
                                                   zi_vanzare=zi_v, tinta=tinta, calendar=calendar, lista=lista)
                    y_c = randament.randament(e, pret, calcul.decontare)
                la_tinta = calcul.variante[0].la_tinta
                if la_tinta and calcul.decontare_vanzare:
                    y_t = randament.randament(e, la_tinta[0], calcul.decontare_vanzare)
                if ultimul and calcul.decontare_vanzare:
                    y_u = randament.randament(e, ultimul[1], calcul.decontare_vanzare)
            except ValueError as ex:
                lipsa = str(ex)
        piata = Decimal(str(h["marketPrice"])) if h.get("marketPrice") is not None else None
        poz.append(Pozitie(s, q, cm, zi, pret, calcul, ultimul, y_c, y_t, lipsa, y_u, piata, loturi,
                           d.get("nume", {}).get(s, "")))
    ordine, rata = [], costuri.incarca_profiluri()[PROFIL_BLOCARE].comision
    for o in d.get("ordine", []):
        q, pret = int(o["cantitate"]), Decimal(o["pret"])
        pana = date.fromisoformat(o["pana_la"]) if o.get("pana_la") else None
        activ = pana is None or pana >= (acum or datetime.now()).date()
        tip = o.get("tip", CUMPARARE)
        try:
            brut = in_lista(lista[o["simbol"]].emisiune, tip, pret, calendar.decontare(zi_v))
        except KeyError:
            ordine.append(OrdinDeschis(o["simbol"], q, pret, pana, activ, None, "nu e în lista emisiunilor Fidelis", tip))
            continue
        except ValueError as ex:
            ordine.append(OrdinDeschis(o["simbol"], q, pret, pana, activ, None, str(ex), tip))
            continue
        total = blocat_platforma(q, brut, rata) if tip == CUMPARARE else None
        ordine.append(OrdinDeschis(o["simbol"], q, pret, pana, activ, total, "", tip, brut,
                                   *_la_ordin(o["simbol"], tip, q, pret, poz, zi_v, tinta, calendar, lista)))
    copiat = datetime.fromisoformat(d["copiat"]) if d.get("copiat") else None
    alte = (tuple((date.fromisoformat(x["zi"]) if x["zi"] else None, x["tip"],
                   Decimal(x["suma"]) if x["suma"] is not None else None, x["moneda"])
                  for x in d["alte_operatii"]) if "alte_operatii" in d else None)
    # retragerile și operațiile necunoscute se socotesc din listă, ca instantaneele de dinainte de 10.12.2026 (cu
    # „Out” printre necunoscute) să se citească la fel ca cele noi
    retrageri = None if alte is None else tuple((z, -s) for z, tip, s, m in alte if e_retragere(tip, m, s))
    necunoscute = (tuple(d.get("operatii_necunoscute", ())) if alte is None else
                   tuple(sorted({_necunoscuta(tip, m) for _, tip, s, m in alte if not e_retragere(tip, m, s)})))
    return Portofoliu(copiat, cash, tuple(in_ordine(poz, lista)), tinta, zi_v, tuple(ordine), (acum or datetime.now()).date(),
                      d.get("sursa", "lipitura"), Decimal(d["depuneri"]) if "depuneri" in d else None,
                      necunoscute,
                      tuple((date.fromisoformat(x["zi"]), Decimal(x["suma"])) for x in d["lista_depuneri"])
                      if "lista_depuneri" in d else None,
                      alte,
                      cupoane_de_incasat(d.get("operatii", ()), lista, calendar, (acum or datetime.now()).date()),
                      retrageri)


@dataclass(frozen=True)
class CuponDeIncasat:
    simbol: str
    cantitate: int          # titlurile ținute la data de referință și vândute după ea
    referinta: date
    plata: date
    suma: Decimal           # cantitatea × cuponul în lei pe titlu


def cupoane_de_incasat(operatii, lista, calendar, azi: date) -> tuple:
    """Cupoanele care ți se cuvin pe titluri deja vândute (R3112A, 8.12.2026: „am pierdut 71 de lei, trebuia să am și
    ceva cupon”). Cine ține titlul la data de referință primește cuponul întreg, chiar dacă vinde după ea; vânzarea se
    face atunci cu dobânda negativă (`dobanda.perioada`, `fara_cupon`), deci încasarea ei pare o pierdere până la plată.
    Pe fiecare emisiune Fidelis și fiecare cupon încă neplătit (plata după `azi`): titlurile ținute la data de referință
    (cumpărările decontate până la ea − vânzările decontate până la ea), cel mult cât s-a vândut după ea. Ce e încă în
    portofoliu nu intră: cuponul lui e în calculul poziției (`calculator.cupoane_incasate`).
    **Nu acoperă**: ziua în care banii ajung efectiv în cont (aici, ziua cuponului); taxele Depozitarului Central."""
    dupa = {}
    for o in operatii:
        if o.get("simbol") in lista:
            dupa.setdefault(o["simbol"], []).append(o)
    rez = []
    for s, ops in sorted(dupa.items()):
        e = lista[s].emisiune
        dec = [(calendar.decontare(datetime.fromisoformat(o["ora"]).date()), o["sens"], int(o["cantitate"])) for o in ops]
        inceput = e.emisa
        for plata in e.cupoane():
            ref = next((r for r in e.referinte if inceput < r < plata), None)   # ca în `dobanda.perioada`
            inceput = plata
            if ref is None or plata <= azi:
                continue
            tinute = sum((q if sens == CUMPARARE else -q) for d_, sens, q in dec if d_ <= ref)
            vandute = sum(q for d_, sens, q in dec if sens == VANZARE and ref < d_ <= plata)
            q = min(max(tinute, 0), vandute)
            if q:
                rez.append(CuponDeIncasat(s, q, ref, plata, q * e.cupon_lei))
    return tuple(rez)


@dataclass(frozen=True)
class Castig:
    """Câștigul sau pierderea pe tot portofoliul, dacă vinzi tot acum (cererea autorului, 7.11.2026)."""
    valoare: Decimal | None           # cash + încasarea netă a vânzării fiecărei poziții la ultimul preț
    depus: Decimal | None             # Σ depunerile − Σ retragerile, din API
    la_platforma: int = 0             # poziții la `marketPrice`, fără comisionul vânzării
    motiv: str = ""                   # de ce nu se calculează
    retras: Decimal = Decimal(0)      # Σ retragerile, scăzute deja din `depus`

    @property
    def suma(self) -> Decimal | None:
        return None if self.motiv else self.valoare - self.depus

    @property
    def procent(self) -> Decimal | None:
        return None if self.motiv or not self.depus else self.suma / self.depus * 100


def castig_total(p: Portofoliu) -> Castig:
    """Câștigul = cash + cupoanele de încasat + Σ încasarea netă a vânzării la ultimul preț − (Σ depunerile − Σ
    retragerile): banii scoși din cont nu mai sunt în cash, deci se scad și din ce ai pus (10.12.2026). Încasarea netă pe o poziție de
    titluri de stat e `vanzare.total` din calculator (valoarea + dobânda la decontarea vânzării − comisionul); pe una
    fără calcul (ETF, cumpărare de azi fără netul ei), cantitatea × `marketPrice` din platformă, fără comisionul
    vânzării, numărată în `la_platforma`. Câștigul cuprinde tot: vânzările încheiate și cupoanele (ajunse în cash),
    pozițiile deschise, comisioanele plătite. Pe 7.11.2026, Σ depunerile = cash + cantitatea × costul mediu, la ban,
    pe contul real (fără vânzări încă). O operație necunoscută în `Activity` (alt tip decât cumpărare, vânzare, „In”
    sau „Out” în lei) oprește totalul: ar putea schimba banii puși, deci nu se ghicește."""
    if p.depuneri is None:
        return Castig(None, None, motiv="lipsesc depunerile: le dă numai API-ul brokerului (lista operațiilor din cont); "
                                        "instantaneul e de dinaintea lor sau sursa e lipitura")
    if p.necunoscute:
        return Castig(None, p.depus_net, motiv=f"operații necunoscute în lista operațiilor din cont: {', '.join(p.necunoscute)}; "
                                               "ar putea schimba banii puși, deci totalul nu se ghicește")
    valoare, la_platforma = p.cash + p.de_incasat, 0      # cupoanele vândute după referință: `cupoane_de_incasat`
    for x in p.pozitii:
        r = x.calcul.variante[0].rezultat if x.calcul is not None else None
        if r is not None:
            valoare += r.vanzare.total
        elif x.pret_piata is not None:
            valoare += x.cantitate * x.pret_piata
            la_platforma += 1
        else:
            return Castig(None, p.depus_net, motiv=f"{x.simbol}: fără preț de vânzare", retras=p.retrageri)
    return Castig(valoare, p.depus_net, la_platforma, retras=p.retrageri)


def _la_ordin(s, tip, q, pret, poz, zi_v, tinta, calendar, lista) -> tuple:
    """(calculul ordinului, brutul la decontare). Vânzarea: profitul net la limita ta, pe cantitatea ordinului, cu ziua
    și netul poziției. Cumpărarea: costul dacă se execută în ședința de acum (valoarea + dobânda + comisionul) și brutul
    = net + dobânda la decontare, fără comision. Fără ce trebuie (poziția fără net), (None, None)."""
    try:
        if tip == VANZARE:
            x = next((x for x in poz if x.simbol == s and x.pret is not None), None)
            if x is None:
                return None, None
            if x.loturi:
                return calculator.calculeaza_loturi(x.loturi, pret, simbol=s, zi_vanzare=zi_v, tinta=tinta,
                                                    cantitate=q, calendar=calendar, lista=lista), None
            return calculator.calculeaza(q, x.pret, pret, simbol=s, zi=x.zi, zi_vanzare=zi_v, tinta=tinta,
                                         calendar=calendar, lista=lista), None
        c = calculator.calculeaza(q, pret, simbol=s, zi=zi_v, calendar=calendar, lista=lista)
        return c, pret + c.dobanda
    except ValueError:
        return None, None


def valabil(o: OrdinDeschis) -> str:
    return "deschis, până la anulare" if o.pana_la is None else f"valabil până la {zi_ro(o.pana_la)}"


def _lei(x: Decimal) -> str:
    return f"{_n(x, 2)} lei"


def _pc(x: Decimal, din: Decimal) -> str:
    return f"{_n(x / din * 100, 2, True)}%"


def text(p: Portofoliu) -> list:
    investit = sum((x.investit for x in p.pozitii), Decimal(0))
    linii = [f"Portofoliul, din lipitura brokerului din {zi_ro(p.copiat.date())}, {p.copiat:%H:%M}." if p.copiat else
             "Portofoliul: nicio lipitură de la broker.",
             f"Cash: {_lei(p.cash)}; blocat (ordine de cumpărare {_lei(p.blocat - p.nedecontat)} + cumpărări nedecontate "
             f"{_lei(p.nedecontat)}, ca „Sume blocate”): {_lei(p.blocat)}; disponibil pentru ordine noi: "
             f"{_lei(p.disponibil)}; investit în titluri: {_lei(investit)} (cantitatea × costul mediu din "
             f"platformă). Vânzarea, în ședința din {zi_ro(p.zi_vanzare)}; ținta: {_n(p.tinta, 2)}% din totalul "
             f"cumpărării, din preț. Fără verdicte și fără recomandări."]
    for o in p.ordine:
        brut = f" (în lista platformei {_n(o.brut, 4)})" if o.brut is not None else ""
        linii.append(f"  Ordin deschis de {'vânzare' if o.tip == VANZARE else 'cumpărare'}: {o.simbol}, {o.cantitate} × "
                     f"{_n(o.pret, 4)}{brut}, {valabil(o)}; {o.stare}.")
    for x in p.pozitii:
        linii.append("")
        if x.calcul is None:
            linii.append(f"{x.simbol}: {x.cantitate} titluri, investit {_lei(x.investit)}; {x.lipsa}.")
            continue
        v = x.calcul.variante[0]
        b = v.cumparare
        verif = "ca în platformă" if x.potrivit else f"platforma: {_lei(x.investit)}, NU se potrivește"
        linii.append(f"{x.simbol}: {x.cantitate} × {_n(x.pret, 4)}, cumpărat în {zi_ro(x.zi)}; total "
                     f"{_lei(b.total)} ({verif}) = valoarea {_lei(b.valoare)} + dobânda {_lei(b.dobanda)} + "
                     f"comisionul {_lei(b.comision + b.asf + b.fix)}; randamentul la cumpărare {_n(x.y_cumparare, 2)}%.")
        if x.ultimul:
            zi_u, pret_u = x.ultimul[:2]
            linii.append(f"   Ultimul preț: {_n(pret_u, 4)} ({zi_ro(zi_u)}), {_pc(pret_u - x.pret, x.pret)} față de "
                         f"cumpărare.")
        r = v.rezultat
        if r:
            linii.append(f"   Vândut la el: din preț {_n(r.din_pret, 2, True)} lei, din cupon {_n(r.dobanda, 2, True)} "
                         f"lei, net {_n(r.net, 2, True)} lei ({_pc(r.net, b.total)} din totalul cumpărării).")
        elif x.calcul.refuz_profit:
            linii.append(f"   Vândut la ultimul preț: {x.calcul.refuz_profit}.")
        linii.append(f"   Break-even: {_n(v.break_even, 4)}.")
        if v.la_tinta:
            pret_t, rt = v.la_tinta
            y_t = f"; randamentul la el {_n(x.y_tinta, 2)}%" if x.y_tinta is not None else ""
            linii.append(f"   Ținta {_n(p.tinta, 2)}%: vânzarea la {_n(pret_t, 4)}, din preț {_n(rt.din_pret, 2, True)} lei, "
                         f"net {_n(rt.net, 2, True)} lei{y_t}.")
    linii += ["", "Formulele: totalul cumpărării, break-even-ul, ținta și profitul, ca în Calculator, "
                  "pe ziua cumpărării și pe ședința vânzării; ultimul preț = închiderea ultimei zile cu tranzacții pe "
                  "REGT; evoluția = ultimul preț / prețul net − 1; randamentul la preț, ca în raport."]
    return linii


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    tinta = Decimal(argv[argv.index("--tinta") + 1]) if "--tinta" in argv else TINTA
    if "--api" in argv:
        # B78 (auditul v2): `--instantaneu` face proba pe ultima citire salvată, fără conectare la broker; ora
        # citirii, în primul rând, spune cât de veche e
        d = (json.loads(instantaneu().read_text(encoding="utf-8")) if "--instantaneu" in argv else reimprospateaza())
        print("\n".join(rezumat_api(d, tinta)))
        return 0
    print("\n".join(text(calculeaza(incarca_complet(), tinta))))
    return 0


def fara_calcul_pe_motive(pozitii, lista) -> str:
    """Pozițiile fără calcul, numărate pe motive (B42), fără cifrele contului: „6 (acțiune sau ETF 5, …)”."""
    motive = dict.fromkeys(("acțiune sau ETF", "fără ziua și prețul cumpărării", "în afara listei Fidelis",
                            "calculul refuzat"), 0)
    for x in (x for x in pozitii if x.calcul is None):
        m = ("acțiune sau ETF" if x.lipsa.startswith("acțiune sau ETF") else
             "fără ziua și prețul cumpărării" if x.zi is None else
             "în afara listei Fidelis" if x.simbol not in lista else "calculul refuzat")
        motive[m] = motive.get(m, 0) + 1
    pe_motive = ", ".join(f"{m} {n}" for m, n in motive.items() if n)
    return f"{sum(motive.values())}" + (f" ({pe_motive})" if pe_motive else "")


def rezumat_api(d: dict, tinta: Decimal = TINTA) -> list:
    """Proba sursei din API, numai cu numărători (pe ecranul agentului nu intră cifrele contului): pozițiile cu ziua
    și netul din execuții, costul refăcut la ban, ordinele, și netul din API față de cel din confirmările din e-mail."""
    from mymoneylab import confirmari
    poz = [h for h in d["holdings"] if h["type"] != "CASH"]
    din_mail = din_confirmari({"holdings": poz, "cumparari": {}}, confirmari.incarca())["cumparari"]
    p = calculeaza(incarca_complet(), tinta)
    comune = [s for s in d["cumparari"] if s in din_mail]
    la_fel = sum(d["cumparari"][s]["zi"] == din_mail[s]["zi"] and
                 Decimal(d["cumparari"][s]["pret"]) == Decimal(din_mail[s]["pret"]) for s in comune)
    tipuri = [o["tip"] for o in d["ordine"]]
    return [f"API citit la {d['copiat']}; instantaneul: {instantaneu().name}",
            f"poziții: {len(poz)}; cu ziua și netul din execuțiile API: {len(d['cumparari'])}; "
            f"nelămurite de API: {len(d.get('nefolosite', {}))}",
            f"costul din calculator = cantitatea × AvgPrice, la ban: {sum(1 for x in p.pozitii if x.potrivit)} "
            f"din {len(p.pozitii)}; fără calcul: {fara_calcul_pe_motive(p.pozitii, emisiuni.incarca())} "
            "(acțiunile și ETF-urile, la ban: `py -m mymoneylab.fisa_actiune --cont`)",
            f"ordine deschise: {len(tipuri)} ({tipuri.count(CUMPARARE)} cumpărări, {tipuri.count(VANZARE)} vânzări)",
            f"netul și ziua din API = cele din confirmările din e-mail: {la_fel} din {len(comune)} poziții comune"]


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.exit(main(sys.argv[1:]))


# Legenda paginii „Portofoliu” (formulele de sub tabel; fără casetele contului, ieșite pe 18.11.2026); manualul ia de aici rândul fiecărei coloane (`manual.formula`).
LEGENDA = (
    "Cumpărarea: preț net = prețul tău fără dobândă (în paranteză, brut = net + dobânda plătită); cost pe titlu = cât "
    "te-a costat de fapt "
    "un titlu: totalul plătit, cu dobânda și comisionul, împărțit la titluri (în paranteză, totalul; „≠ platforma” "
    "când nu iese, la ban, cantitatea × costul mediu din platformă); randament = cât câștigi pe an la prețul tău, ținând titlul "
    "până la capăt (randamentul până la scadență). Ziua și netul: din execuțiile din API (netul = prețul tranzacției "
    "BVB a execuției). Cumpărată în tranșe (în zile diferite): ziua = zilele tranșelor, netul = media lor ponderată cu "
    "cantitatea, cost pe titlu = suma tranșelor, fiecare cu dobânda și comisionul ei, ca „Cost mediu” din platformă; "
    "randament = media randamentelor tranșelor, ponderată cu banii plătiți pe ele; ținta și break-even se caută pe toate "
    "tranșele deodată, cu o singură vânzare.",
    "Acum: ultimul preț = cel mai nou preț de azi, cu „azi” (ultima tranzacție a zilei, la ora citirii; altfel închiderea ultimei zile, cu data ei); evoluția "
    "= cât s-a mișcat prețul față de cât ai dat TU (ultimul preț față de netul tău de cumpărare); profit net = dacă vinzi acum, cât "
    "îți rămâne câștig sau pierdere după toate comisioanele, la ultimul preț (profitul net, în ședința vânzării), în % "
    "din totalul plătit (lei); dobânda ta = cât câștigi din cupon de când deții, dacă vinzi în ședința vânzării: "
    "cantitatea × (dobânda la decontarea vânzării − dobânda plătită la cumpărare) + cupoanele încasate între ele, în % "
    "din totalul plătit (lei), fără preț și fără comisioane (sunt în profitul net); cuponul = ziua în care se plătește "
    "următoarea dobândă anuală (aniversarea emisiunii), iar în paranteză ziua după care cine are titlul primește cuponul "
    "(data de referință); cu „~”, neconfirmată, socotită cu 9 zile înainte (singurul caz verificat, iunie 2026); "
    "break-even = prețul de vânzare la care ieși exact pe zero din preț, după toate comisioanele, fără câștig și fără "
    "pierdere (break-even: profitul operațional zero; dobânda strânsă nu intră, vine peste).",
    "Ținta ta: prețul la care ar trebui să vinzi ca să rămână câștigul ales (implicit 0,30%) din totalul plătit, din "
    "preț, după toate comisioanele (profitul operațional; dobânda strânsă nu intră, vine peste). randament = cât ar câștiga pe an cine ți-l cumpără la prețul țintei "
    "(randamentul unui cumpărător); în paranteză, cel la ultimul preț: ținta se atinge când randamentul pieței coboară "
    "de la cel din paranteză la cel din față.",
    "Ordinul tău de vânzare: cât îți rămâne exact dacă se vinde la limita ta, pe cantitatea ordinului (profitul net); "
    "poate fi sub sau peste țintă.",
    "Ordinele de cumpărare: ofertat la = limita ta, fără dobândă (net; brut = net + dobânda la decontare, fără "
    "comision); cost cu comisionul = cât plătești dacă se execută în ședința de acum; în paranteză, cât ține platforma "
    "deoparte, mai mult: cantitatea × prețul din listă (net + cuponul × 356/365, măsurat) + comisionul; diferența se "
    "eliberează la execuție.",
    "Comisioanele la Fidelis (emisiunile din 2025–2026): 0,1% din valoarea cu dobânda, la cumpărare și la vânzare; "
    "fără comisionul fix de 0,3 euro, nici la vânzare (confirmat pe prima vânzare, R3003A, 10.11.2026: 0,73 și 0,74 "
    "lei, fără altceva). „Profit/pierdere” din platformă scade totuși ~1,60 lei pe fiecare poziție: estimarea ei e "
    "mai mică cu atât decât ce primești. Acțiunile și ETF-urile, cu comisionul vânzării și impozitul, stau pe prima "
    "pagină.",
    "Ordinea pozițiilor: titlurile Fidelis, după simbol; acțiunile și ETF-urile, pe prima pagină (15.11.2026). "
    "Istoricul (butonul de sus): ce ai cumpărat și vândut, cu formulele lui.",
    "Locul după randament: al câtelea e titlul după cât câștigi pe an la prețul de aseară, printre toate emisiunile "
    "(randamentul la referință, analiza de seară).",
)
