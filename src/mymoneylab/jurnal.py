"""Jurnalul de decizii (decizia autorului, 3.11.2026: „nu se scrie de mână, se scrie singur, dintr-o sursă”; propunerea,
un document de lucru privat): ordinele și execuțiile din API-ul brokerului, numai citire, într-un
fișier care doar crește, `date/personal/jurnal/ordine.jsonl` (ignorat de git; codul îl citește, agentul nu).

Un rând JSON pe fiecare lucru nou:
  - `ordin`: un ordin din `Orders` văzut prima dată, sau cu starea schimbată (`Status`, `TrdStatus`, `ActiveQty`,
    `Price`); câmpurile `CAMPURI`, cum vin, prețul net la 4 zecimale. La prima vedere, și **contextul** din ziua
    ordinului, care rămâne cum era atunci (`context`):
      - referința = închiderea din analiza de seară pe datele zilei de bursă dinaintea ordinului (`seara.analiza`),
        ca la ordinele pe care le arată „Seara”;
      - reducerea = (1 − prețul ordinului / referința) × 100, %;
      - varianta dedusă, numai la cumpărare: cea din `seara.REDUCERI_DESCHIDERE` cu reducerea la cel mult
        `TOLERANTA` puncte procentuale de a ordinului; altfel „altul” (propunerea: „strategia, dedusă, nu întrebată”);
      - la emisiunile Fidelis: randamentul la limită (`randament.py`, la decontarea zilei ordinului) și, la cumpărare,
        break-even-ul pe cantitatea ordinului (`calculator.py`, primul rând);
    o cifră care nu se poate calcula lasă motivul în `context_eroare`, fără să oprească jurnalul;
  - `executie`: o execuție din `Activity` (`TranzNo` nou), cu cantitatea, brutul, comisionul și suma.
Codul de client, numărul de cont și numele nu intră (`CAMPURI`, `CAMPURI_EXECUTIE`).

Nu acoperă încă (propunerea, „Ce pune codul lângă fiecare ordin”): abaterea de la curbă, bid-ask-ul, costul prin
registru și locurile din scor — vin când scorul are ponderi.

Rulează singur seara, după descărcare (`descarca_bvb`, linia din jurnalul descărcărilor: „jurnal: …”), și la cerere:
`py -m mymoneylab.jurnal` — pe ecran numai numărători.
"""
import json
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from mymoneylab import calculator, emisiuni, randament, seara, broker, zile_bursa

FISIER = Path(__file__).resolve().parents[2] / "date" / "personal" / "jurnal" / "ordine.jsonl"
CAMPURI = ("OrderId", "Symbol", "OpType", "Date", "Quantity", "ActiveQty", "Price", "Status", "TrdStatus")
STARE = ("Status", "TrdStatus", "ActiveQty", "Price")      # o schimbare aici = un rând nou
CAMPURI_EXECUTIE = ("TranzNo", "Symbol", "OpType", "Date", "Quantity", "Price", "Comission", "Ammount")
TOLERANTA = Decimal("0.05")    # puncte procentuale între reducerea ordinului și a variantei
ANI_ACTIVITATE = 4             # cât de departe se cere `Activity`, ca la portofoliu


def _pret(x) -> str | None:
    return None if x is None else str(Decimal(str(x)).quantize(Decimal("0.0001")))


def stare(o: dict) -> dict:
    return {k: (_pret(o.get(k)) if k == "Price" else o.get(k)) for k in CAMPURI}


def citeste(fisier=FISIER) -> tuple:
    """(ultima stare pe `OrderId`, mulțimea `TranzNo` scrise)."""
    ordine, executii = {}, set()
    if Path(fisier).is_file():
        for linie in Path(fisier).read_text(encoding="utf-8").splitlines():
            if not linie.strip():
                continue
            r = json.loads(linie)
            if r["fel"] == "ordin":
                ordine[str(r["stare"]["OrderId"])] = r["stare"]
            elif r["fel"] == "executie":
                executii.add(str(r["executie"]["TranzNo"]))
    return ordine, executii


def ziua_ordinului(o: dict) -> date:
    return datetime.fromisoformat(str(o["Date"])[:19]).date()


def varianta(reducere: Decimal) -> str:
    """Eticheta variantei din seara cu reducerea cea mai apropiată, la cel mult `TOLERANTA`; altfel „altul”."""
    r, eticheta = min(((abs(reducere - v * 100), v) for v in seara.REDUCERI_DESCHIDERE), key=lambda x: x[0])
    if r > TOLERANTA:
        return "altul"
    return "la ref." if not eticheta else f"−{seara._n(eticheta * 100, 2).rstrip('0').rstrip(',')}%"


class Context:
    """Contextul ordinelor, cu analiza de seară ținută pe zi (o rulare poate vedea mai multe ordine din aceeași zi)."""

    def __init__(self, analiza=None, lista=None, calendar=None):
        self.analiza = analiza or (lambda zi: seara.analiza(zi))
        self.lista = lista if lista is not None else emisiuni.incarca()
        self.calendar = calendar or zile_bursa.incarca()
        self._zile = {}

    def referinta(self, simbol: str, zi: date):
        inainte = zi - timedelta(days=1)
        while not self.calendar.lucratoare(inainte):
            inainte -= timedelta(days=1)
        if inainte not in self._zile:
            self._zile[inainte] = {r.simbol: r for r in self.analiza(inainte)[3]}
        r = self._zile[inainte].get(simbol)
        return (r.referinta, r.zi_referintei) if r else (None, None)

    def __call__(self, s: dict) -> dict:
        ctx, erori = {}, []
        zi, simbol, pret = ziua_ordinului(s), s["Symbol"], Decimal(s["Price"])
        cumparare = s["OpType"] == "Buy"
        try:
            ref, zi_ref = self.referinta(simbol, zi)
            if ref is not None:
                red = (1 - pret / ref) * 100
                ctx.update(referinta=str(ref), zi_referintei=zi_ref.isoformat(),
                           reducere_pct=str(red.quantize(Decimal("0.0001"))))
                if cumparare:
                    ctx["varianta"] = varianta(red)
            else:
                erori.append(f"{simbol}: fără rând în analiza de seară")
        except (OSError, ValueError) as ex:
            erori.append(f"referința: {ex}")
        if simbol in self.lista:
            try:
                e = self.lista[simbol].emisiune
                ctx["y_la_limita_pct"] = str(randament.randament(e, pret, self.calendar.decontare(zi)).quantize(
                    Decimal("0.0001")))
            except ValueError as ex:
                erori.append(f"randamentul: {ex}")
            if cumparare:
                try:
                    c = calculator.calculeaza(int(s["Quantity"]), pret, simbol=simbol, zi=zi, lista=self.lista,
                                              calendar=self.calendar)
                    ctx["break_even"] = str(c.variante[0].break_even.quantize(Decimal("0.0001")))
                except ValueError as ex:
                    erori.append(f"break-even: {ex}")
        if erori:
            ctx["context_eroare"] = erori
        return ctx


def inregistreaza(client, acum: datetime | None = None, fisier=FISIER, context=None) -> tuple:
    """Adaugă în jurnal ce e nou în `Orders` și `Activity`; (ordine noi, schimbări de stare, execuții noi)."""
    acum = acum or datetime.now()
    vazut = acum.isoformat(timespec="seconds")
    ordine, executii = citeste(fisier)
    context = context or Context()
    randuri, noi, schimbate = [], 0, 0
    for o in sorted(client.orders(None, None), key=lambda o: str(o.get("Date"))):
        s = stare(o)
        vechi = ordine.get(str(s["OrderId"]))
        if vechi is None:
            randuri.append({"fel": "ordin", "vazut": vazut, "stare": s, "context": context(s)})
            noi += 1
        elif any(vechi.get(k) != s.get(k) for k in STARE):
            randuri.append({"fel": "ordin", "vazut": vazut, "stare": s})
            schimbate += 1
    activ = client.activity(date(acum.year - ANI_ACTIVITATE, 1, 1), acum.date())
    ex_noi = [a for a in activ if a.get("OpType") in ("Buy", "Sell") and str(a.get("TranzNo")) not in executii]
    for a in sorted(ex_noi, key=lambda a: str(a.get("Date"))):
        randuri.append({"fel": "executie", "vazut": vazut, "executie": {k: a.get(k) for k in CAMPURI_EXECUTIE}})
    if randuri:
        Path(fisier).parent.mkdir(parents=True, exist_ok=True)
        with open(fisier, "a", encoding="utf-8", newline="\n") as f:
            for r in randuri:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return noi, schimbate, len(ex_noi)


def text(noi: int, schimbate: int, executii: int) -> str:
    return f"{noi} ordine noi, {schimbate} schimbări de stare, {executii} execuții noi"


def pentru_jurnal(client=None, parola=None) -> str:
    """Fragmentul din linia de seară a descărcărilor; o eroare devine text, ca seara să nu se oprească."""
    try:
        coduser, p = (parola or broker.citeste_parola)()
        with (client or broker.Client)() as c:
            c.login(coduser, p)
            return "; jurnal: " + text(*inregistreaza(c))
    except (OSError, ValueError, broker.EroareAPI) as e:
        return f"; jurnal: eroare: {str(e).splitlines()[0] if str(e) else type(e).__name__}"


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    linie = pentru_jurnal()
    print(linie[2:])
    return 1 if "eroare" in linie else 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.exit(main(sys.argv[1:]))
