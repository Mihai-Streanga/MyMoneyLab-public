"""Istoricul zilnic al universului v2 (acțiuni, ETF-uri), din API, în `date/piata/bvb/actiuni/«SIMBOL».csv`.

`DailyValues` dă cel mult 5 ani pe cerere (probat 8.11.2026: o cerere de 11 ani a întors un singur rând), deci
istoricul se cere pe tranșe de `TRANSA_ANI`, fără zile comune. Pe fiecare tranșă se cer două serii: neajustată
(prețurile tranzacționate, volumul, valoarea) și ajustată (`adj=True`: split-uri, consolidări, fuziuni, **fără
dividende**). În fișier intră rândul neajustat și închiderea ajustată din aceeași zi. Seria ajustată se rescrie
retroactiv după fiecare eveniment corporativ, deci fișierul se reface întreg la fiecare rulare (nu se lipește).

Gardieni: cele două serii au aceleași zile și, în fiecare zi, aceeași valoare și același număr de tranzacții; o zi
apare o singură dată; altfel se oprește, fără fișier scris. Volumul nu se compară: seria ajustată îl împarte la
factorul prețului (TLV, 8.11.2016: 1.583.912 neajustat, 550.642 ajustat, aceeași valoare 3.687.781,60; probat
8.11.2026). Cele două serii vin în ordini opuse; se potrivesc după zi. Prețurile se rotunjesc la 4 zecimale (API-ul dă float), valoarea la ban, jumătatea în sus.

Perioada: `ANI` = 10 ani până la ultima zi de bursă (TVBETETF are istoric din 8.11.2016). Alegerea agentului, nu a
autorului: lichiditatea se măsoară pe 1–2 ani, iar exercițiile au nevoie de mai multe regimuri de piață.

**Zilele vechi rămân** (`pastreaza`; datoria 30): fereastra de 10 ani se mută cu o zi la fiecare descărcare, iar o
probă închisă, tăiată la ziua ei (`.pana(ZI)`), ar pierde la început ce câștigă istoricul la coadă (17.11.2016 a ieșit
pe 17.11.2026 și proba prețului de intrare a dat 295 de intrări în loc de 296). Rândurile fișierului vechi de dinaintea
primei zile descărcate se păstrează, neschimbate, cu închiderea ajustată înmulțită cu închiderea ajustată nouă / cea
veche din prima zi descărcată (un eveniment corporativ nou mută toată coada veche cu același factor), rotunjită la 4
zecimale. Gardianul: prima zi descărcată trebuie să fie și în fișierul vechi, cu aceeași închidere, valoare și același
număr de tranzacții; altfel se oprește, fără fișier scris. Ce nu acoperă: un eveniment care ar schimba factorul în
interiorul cozii vechi (API-ul nu-l mai dă pe zilele acelea).

**Corecțiile ajustării** (`CORECTII`, aplicate la citire, nu în fișier, ca o descărcare nouă să nu le piardă): un salt
al factorului din API (închiderea ajustată / închiderea, ziua ex față de ziua dinainte) care contrazice documentul
oficial al emitentului. Zilele dinainte de ziua ex se înmulțesc cu factorul API / factorul corect. Gardianul: se aplică
numai cât saltul din fișier e cel greșit (abatere sub `_TOLERANTA`); dacă API-ul dă deja factorul corect, nimic;
alt salt oprește. Singura azi: TLV, 20.07.2023, API 1,14757; raportul curent TLV din 24.07.2023 (bvb.ro,
`TLV_20230724073112`): majorarea cu 910.000.000 lei, capitalul după 7.986.582.330 lei, deci 91.000.000 de acțiuni noi
la 707.658.233, factorul 798.658.233 / 707.658.233 = 1,12859 (`docs/Randament-total.md`, B.1; datoria 28).
"""
import csv
import sys
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from mymoneylab import broker, univers, zile_bursa

DOSAR = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "actiuni"
ANI = 10
TRANSA_ANI = 5
COLOANE = ("data", "deschidere", "minim", "maxim", "inchidere", "volum", "valoare", "tranzactii",
           "inchidere_ajustata")
_PRET, _BAN = Decimal("0.0001"), Decimal("0.01")
# (simbol, ziua ex) → (factorul din API, factorul din documentul emitentului); sursa, în docstring
CORECTII = {("TLV", date(2023, 7, 20)): (Decimal("1.14757"), Decimal(798658233) / Decimal(707658233))}
_TOLERANTA = Decimal("0.0001")


@dataclass(frozen=True)
class Zi:
    data: date
    deschidere: Decimal | None      # None: zile vechi fără deschidere în API
    minim: Decimal | None           # None, ca și volumul: ziua e numai în seria ajustată (înainte de redenumire)
    maxim: Decimal | None
    inchidere: Decimal | None
    volum: int | None
    valoare: Decimal
    tranzactii: int
    inchidere_ajustata: Decimal


def _ani_inapoi(d: date, ani: int) -> date:
    try:
        return d.replace(year=d.year - ani)
    except ValueError:                       # 29 februarie
        return d.replace(year=d.year - ani, day=28)


def transe(de_la: date, pana: date, ani: int = TRANSA_ANI) -> list[tuple[date, date]]:
    """Intervalele de cel mult `ani` ani (fără o zi), consecutive, fără zile comune, de la `de_la` la `pana`."""
    rez, a = [], de_la
    while a <= pana:
        b = min(_ani_inapoi(a, -ani) - timedelta(days=1), pana)
        rez.append((a, b))
        a = b + timedelta(days=1)
    return rez


def _pret(x) -> Decimal | None:
    return None if x is None else Decimal(str(x)).quantize(_PRET, ROUND_HALF_UP)


def _ban(x) -> Decimal:
    return Decimal(str(x or 0)).quantize(_BAN, ROUND_HALF_UP)


def uneste(simbol: str, neajustat: list[dict], ajustat: list[dict]) -> list[Zi]:
    """Zilele, de la cea mai veche. Rândurile fără tranzacții nu intră (sunt prețuri de referință, nu ședințe: TVBETETF,
    30.11.2021, toate prețurile 0; DIGI, 10.05.2017, volum 1 și 0 tranzacții). Zilele numai din seria ajustată se
    primesc dacă stau toate înaintea primei zile neajustate: istoricul de dinainte de o redenumire (LION, 1.622 de zile
    până la 10.05.2023; probat 8.11.2026), cu prețurile neajustate goale. Altfel oprește: zile diferite, valoare sau
    tranzacții diferite în aceeași zi, o zi repetată."""
    def pe_zi(rr, cum):
        d = {}
        for r in rr:
            if not int(r.get("Trades") or 0):
                continue
            z = r["Date"][:10]
            if z in d:
                raise ValueError(f"{simbol}: ziua {z} apare de două ori în seria {cum}")
            d[z] = r
        return d
    n, a = pe_zi(neajustat, "neajustată"), pe_zi(ajustat, "ajustată")
    numai_n = sorted(n.keys() - a.keys())
    inainte = sorted(a.keys() - n.keys())
    if numai_n or (inainte and n and inainte[-1] > min(n)):
        dif = sorted(n.keys() ^ a.keys())
        raise ValueError(f"{simbol}: seriile neajustată și ajustată au zile diferite ({len(dif)}, prima {dif[0]})")
    rez = []
    for z in sorted(a):
        ra = a[z]
        if z not in n:
            rez.append(Zi(data=date.fromisoformat(z), deschidere=None, minim=None, maxim=None, inchidere=None,
                          volum=None, valoare=_ban(ra["Value"]), tranzactii=int(ra["Trades"]),
                          inchidere_ajustata=_pret(ra["Close"])))
            continue
        r = n[z]
        if _ban(r["Value"]) != _ban(ra["Value"]) or int(r["Trades"]) != int(ra["Trades"]):
            raise ValueError(f"{simbol}: pe {z}, valoarea sau tranzacțiile diferă între seriile neajustată și ajustată")
        rez.append(Zi(data=date.fromisoformat(z), deschidere=_pret(r.get("Open")), minim=_pret(r["Low"]),
                      maxim=_pret(r["High"]), inchidere=_pret(r["Close"]), volum=int(r["Volume"] or 0),
                      valoare=_ban(r["Value"]), tranzactii=int(r["Trades"]), inchidere_ajustata=_pret(ra["Close"])))
    return rez


def descarca(client, simbol: str, de_la: date, pana: date) -> list[Zi]:
    neaj, aj = [], []
    for a, b in transe(de_la, pana):
        prm = dict(symbol=simbol, dstart=broker.zi_api(a), dend=broker.zi_api(b))
        neaj += broker.randuri(client.cere("DailyValues", **prm).get("data"))
        aj += broker.randuri(client.cere("DailyValues", adj=True, **prm).get("data"))
    return uneste(simbol, neaj, aj)


def scrie(simbol: str, zile: list[Zi], dosar=DOSAR) -> Path:
    dosar = Path(dosar)
    dosar.mkdir(parents=True, exist_ok=True)
    cale = dosar / f"{simbol}.csv"
    with open(cale, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLOANE)
        for z in zile:
            w.writerow([z.data.isoformat()] + ["" if v is None else v for v in (z.deschidere, z.minim, z.maxim,
                        z.inchidere, z.volum)] + [z.valoare, z.tranzactii, z.inchidere_ajustata])
    return cale


def pastreaza(vechi: list[Zi], noi: list[Zi]) -> list[Zi]:
    """`noi`, cu rândurile din `vechi` de dinaintea primei lor zile în față (docstringul modulului, „Zilele vechi")."""
    if not vechi or not noi or vechi[0].data >= noi[0].data:
        return noi
    a = next((z for z in vechi if z.data == noi[0].data), None)
    b = noi[0]
    if a is None or (a.inchidere, a.valoare, a.tranzactii) != (b.inchidere, b.valoare, b.tranzactii):
        raise ValueError(f"{noi[0].data}: prima zi descărcată nu se potrivește cu fișierul vechi; zilele vechi nu se "
                         f"pot lega")
    f = b.inchidere_ajustata / a.inchidere_ajustata
    coada = [z if f == 1 else replace(z, inchidere_ajustata=(z.inchidere_ajustata * f).quantize(_PRET, ROUND_HALF_UP))
             for z in vechi if z.data < b.data]
    return coada + noi


def citeste_brut(simbol: str, dosar=DOSAR) -> list[Zi]:
    """Rândurile fișierului, fără `CORECTII` (cum le-a scris `scrie`); `[]` dacă fișierul lipsește."""
    cale = Path(dosar) / f"{simbol}.csv"
    if not cale.exists():
        return []
    return _citeste(cale)


def citeste(simbol: str, dosar=DOSAR) -> list[Zi]:
    return corecteaza(simbol, _citeste(Path(dosar) / f"{simbol}.csv"))


_CITITE: dict = {}   # cale → ((mtime_ns, mărimea), zilele); cele mai noi la urmă
_CITITE_MAX = 64     # analiza pe toată bursa citește sute de fișiere: memoria rămâne mică


def _citeste(cale: Path) -> list[Zi]:
    """Zilele din fișier. Ținute minte cât fișierul nu se schimbă (25.11.2026: fișa TGN citea același fișier de 45 de
    ori, ~1,6 s din 7); `Zi` e imuabil, iar lista se dă în copie."""
    st = Path(cale).stat()
    cheie, semn = str(Path(cale).resolve()), (st.st_mtime_ns, st.st_size)
    gasit = _CITITE.pop(cheie, None)
    zile = gasit[1] if gasit and gasit[0] == semn else _citeste_disc(cale)
    _CITITE[cheie] = (semn, zile)
    while len(_CITITE) > _CITITE_MAX:
        del _CITITE[next(iter(_CITITE))]
    return list(zile)


def _citeste_disc(cale: Path) -> list[Zi]:
    with open(cale, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        if tuple(next(r)) != COLOANE:
            raise ValueError(f"{cale}: capul tabelului nu e cel așteptat")
        def d(v):
            return Decimal(v) if v else None
        zile = [Zi(data=date.fromisoformat(x[0]), deschidere=d(x[1]), minim=d(x[2]), maxim=d(x[3]),
                   inchidere=d(x[4]), volum=int(x[5]) if x[5] else None, valoare=Decimal(x[6]), tranzactii=int(x[7]),
                   inchidere_ajustata=Decimal(x[8])) for x in r]
    return zile


def corecteaza(simbol: str, zile: list[Zi], corectii=None) -> list[Zi]:
    """`zile` cu `CORECTII` aplicate (docstring-ul modulului); fără ziua ex sau ziua dinainte în serie, neschimbate."""
    for (s, ex), (gresit, corect) in (CORECTII if corectii is None else corectii).items():
        k = next((i for i, z in enumerate(zile) if z.data == ex), None)
        if s != simbol or not k or not zile[k - 1].inchidere or not zile[k].inchidere:
            continue
        a, b = zile[k - 1], zile[k]
        salt = (b.inchidere_ajustata / b.inchidere) / (a.inchidere_ajustata / a.inchidere)
        if abs(salt / corect - 1) < _TOLERANTA:
            continue                                 # API-ul dă deja factorul corect
        if abs(salt / gresit - 1) >= _TOLERANTA:
            raise ValueError(f"{simbol}: pe {ex}, saltul ajustării e {salt:.5f}, nici {gresit} (API, de corectat), "
                             f"nici {corect:.5f} (emitentul)")
        f = gresit / corect
        zile = [replace(z, inchidere_ajustata=z.inchidere_ajustata * f) for z in zile[:k]] + zile[k:]
    return zile


def main(argv, client=broker.Client, parola=broker.citeste_parola, azi=None) -> int:
    """`py -m mymoneylab.istoric_actiuni [--cu-azi] [SIMBOL ...]`: reface fișierele, pe tot universul sau pe simbolurile
    date. Implicit până ieri; `--cu-azi` include și ziua de azi (seara, după 18:14, când `DailyValues` are rândul
    zilei; sarcina de seară a acțiunilor, `descarca_actiuni.py`)."""
    cal = zile_bursa.incarca()
    cu_azi = "--cu-azi" in argv
    argv = [a for a in argv if a != "--cu-azi"]
    pana = (azi or date.today()) - timedelta(days=0 if cu_azi else 1)
    while not cal.lucratoare(pana):
        pana -= timedelta(days=1)
    de_la = _ani_inapoi(pana, ANI) + timedelta(days=1)
    simboluri = [a.upper() for a in argv] or [t.simbol for t in univers.incarca()]
    goale, erori, randuri, mai_lungi = [], [], 0, []
    try:
        coduser, p = parola()
        with client() as c:
            c.login(coduser, p, False)
            for s in simboluri:
                try:
                    zile = descarca(c, s, de_la, pana)
                except ValueError as ex:
                    erori.append(str(ex))
                    continue
                if not zile:
                    goale.append(s)
                    continue
                try:
                    zile = pastreaza(citeste_brut(s), zile)
                except ValueError as ex:
                    erori.append(f"{s}: {ex}")
                    continue
                scrie(s, zile)
                randuri += len(zile)
                fara = [z for z in zile if z.inchidere is None]
                if fara:
                    mai_lungi.append(f"{s} {len(fara)} (până la {fara[-1].data})")
    except (broker.EroareAPI, OSError) as ex:
        print(f"nu merge: {ex}", file=sys.stderr)
        return 1
    scrise = len(simboluri) - len(goale) - len(erori)
    print(f"istoric acțiuni: {scrise} din {len(simboluri)} titluri scrise, {randuri} de zile, {de_la} – {pana}, "
          f"în {DOSAR}")
    if goale:
        print(f"fără niciun rând: {', '.join(goale)}")
    if mai_lungi:
        print(f"zile numai în seria ajustată, înainte de prima zi neajustată (altă denumire): {'; '.join(mai_lungi)}")
    for e in erori:
        print(f"oprit: {e}", file=sys.stderr)
    return 1 if erori else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
