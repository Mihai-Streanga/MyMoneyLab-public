"""Confirmările brokerului din e-mail (ideea autorului): ce s-a executat, citit din Gmail, numai citire.

- **Sursa**: mesajele de la broker, puse de un filtru Gmail sub eticheta `ETICHETA`. Fiecare confirmare are forma
  „S-au executat urmatoarele tranzactii (-1,065.90 RON): cumparat 10 R3112A la 106.59 , YTM 7.47% , ora 13:08:50,
  #31825471”: totalul în paranteză (minus la cumpărare), sensul, cantitatea, simbolul, prețul **brut** (cu dobânda,
  în lei pe titlu), randamentul (numai la titluri), ora execuției și numărul ei. Ziua e cea a mesajului, la
  București. Totalul trebuie să fie suma execuțiilor (cantitate × preț, cu semnul sensului): altfel mesajul nu e
  citit, cu motivul.
- **Netul exact** vine din tranzacția BVB a zilei cu același simbol, aceeași oră la secundă și aceeași cantitate
  (`deschidere.py`: descărcarea de seară, altfel cea mai nouă din zi); valoarea ei trebuie să fie cantitate × brut.
  Exemplul de mai sus: BVB, 4.11.2026, R3112A, 13:08:50, 10 titluri, 99,9350 net, 1.065,90 lei. Fără tranzacția
  aceea (zi nedescărcată), netul rămâne gol și se caută din nou la rularea următoare.
- **Legătura**: IMAP peste TLS (`imaplib`), `EXAMINE` pe etichetă (căsuța deschisă numai pentru citire), mesajele
  cu `BODY.PEEK[]` (nu se marchează citite); nicio comandă care schimbă ceva. Parola: o parolă de aplicație Google,
  în Windows Credential Manager, credențialul generic `TINTA`, cu adresa ca utilizator (`broker.citeste_parola`).
- **Ce se scrie**: `FISIER`, în `date/personal/` (ignorat de git), câte o confirmare pe număr; o rulare nouă
  adaugă ce lipsește și completează netul. Ieșirea pe ecran dă numai numărători și, la o eroare, ziua sau numărul
  execuției: nicio sumă, niciun simbol, nicio adresă.

Probat pe texte sintetice și pe un server IMAP fals, local (`tests/test_confirmari.py`), și pe Gmail (4.11.2026):
login, eticheta, prima alertă reală citită, cu netul găsit în BVB. Neverificat: o alertă cu mai multe execuții.

`py -m mymoneylab.confirmari verifica`: legătura, login-ul și câte mesaje are eticheta.
`py -m mymoneylab.confirmari`: citește, potrivește netul și scrie `FISIER`.
"""
import email
import email.policy
import html
import imaplib
import json
import re
import ssl
import sys
from dataclasses import asdict, dataclass, replace
from datetime import date, time
from decimal import Decimal
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from mymoneylab import deschidere, broker
from mymoneylab.istoric_bvb import DOSAR

GAZDA, PORT = "imap.gmail.com", 993
ETICHETA = "brokerul"
TINTA = "MyMoneyLab-Gmail"
FISIER = Path(__file__).resolve().parents[2] / "date" / "personal" / "confirmari.json"
BUCURESTI = ZoneInfo("Europe/Bucharest")
CUM_SE_PUNE = (f"în „Command Prompt”: cmdkey /generic:{TINTA} /user:ADRESA_GMAIL /pass "
               f"(cere parola de aplicație Google, fără s-o afișeze)")

_SUMA = r"-?\d{1,3}(?:,\d{3})*(?:\.\d+)?"
_CAP = re.compile(rf"S-au executat urm[aă]toarele tranzac[tţț]ii \(({_SUMA}) RON\):", re.I)
# Cantitatea poate avea separatorul miilor („1,000”), iar la o vânzare brokerului scrie și „profit N” înaintea YTM-ului:
# amândouă lipseau din tipar, iar trei mesaje din 9 și 10.11.2026 ieșeau „fără nicio execuție citibilă” (B34, auditul
# din 11.11.2026; forma găsită cu o probă care nu arată conținutul mesajelor).
_EXECUTIE = re.compile(
    rf"(cump[aă]rat|v[aâ]ndut) (\d{{1,3}}(?:,\d{{3}})+|\d+) ([A-Z0-9]+) la (\d+(?:\.\d+)?)\s*,"
    rf"(?:\s*profit (?:{_SUMA})\s*,)?"
    r"(?:\s*YTM (-?\d+(?:\.\d+)?)%\s*,)?\s*ora (\d{2}:\d{2}:\d{2}),\s*#(\d+)", re.I)


class EroareConfirmare(Exception):
    """Un mesaj cu forma de confirmare care nu se citește întreg; legătura sau credențialul."""


@dataclass(frozen=True)
class Confirmare:
    numar: str
    zi: date
    ora: time
    sens: str              # „cumparare” sau „vanzare”
    simbol: str
    cantitate: int
    pret_brut: Decimal     # lei pe titlu, cu dobânda acumulată (la acțiuni: prețul)
    ytm: Decimal | None    # %, cum îl dă brokerul
    pret_net: Decimal | None = None    # din tranzacția BVB; None: negăsită încă
    sursa_net: str | None = None

    @property
    def valoare(self) -> Decimal:
        return self.cantitate * self.pret_brut


def _suma(text: str) -> Decimal:
    return Decimal(text.replace(",", ""))


def text_mesaj(octeti: bytes) -> tuple:
    """(ziua mesajului la București, textul lui pe un rând): partea text/plain, altfel HTML-ul fără etichete."""
    m = email.message_from_bytes(octeti, policy=email.policy.default)
    if m["Date"] is None:
        raise EroareConfirmare("mesaj fără antetul Date")
    cand = parsedate_to_datetime(str(m["Date"]))
    zi = (cand.astimezone(BUCURESTI) if cand.tzinfo else cand).date()
    parte = m.get_body(preferencelist=("plain", "html"))
    if parte is None:
        return zi, ""
    text = parte.get_content()
    if parte.get_content_subtype() == "html":
        text = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", " ", text)))
    return zi, " ".join(text.split())


def citeste(text: str, zi: date) -> tuple:
    """Confirmările din textul unui mesaj; () dacă textul nu are forma de confirmare. Execuțiile se iau de la
    capul confirmării până la următorul cap; totalul trebuie să le cuprindă exact."""
    capete = list(_CAP.finditer(text))
    rezultat = []
    for i, cap in enumerate(capete):
        bucata = text[cap.end():capete[i + 1].start() if i + 1 < len(capete) else len(text)]
        executii = list(_EXECUTIE.finditer(bucata))
        if not executii:
            raise EroareConfirmare(f"confirmare din {zi.isoformat()} fără nicio execuție citibilă")
        total, suma = _suma(cap.group(1)), Decimal(0)
        for e in executii:
            sens = "cumparare" if e.group(1).lower().startswith("cump") else "vanzare"
            c = Confirmare(e.group(7), zi, time.fromisoformat(e.group(6)), sens, e.group(3).upper(),
                           int(e.group(2).replace(",", "")), Decimal(e.group(4)), Decimal(e.group(5)) if e.group(5) else None)
            suma += -c.valoare if sens == "cumparare" else c.valoare
            rezultat.append(c)
        if suma != total:
            raise EroareConfirmare(f"confirmare din {zi.isoformat()}: totalul nu e suma execuțiilor")
    return tuple(rezultat)


def executiile_zilei(simbol: str, zi: date, dosar=DOSAR, dosar_titluri=None) -> tuple:
    """(execuțiile pe REGT, sursa): descărcarea de seară; fără ea, cea de seară a titlurilor din portofoliu
    (acțiuni, ETF-uri, pe piața lor: `descarca_bvb.titlurile_serii`); apoi cea mai nouă din zi; fără niciuna,
    ((), None). La un titlu fără dobândă, brutul confirmării e chiar prețul, deci potrivirea e aceeași."""
    try:
        return deschidere.tranzactii(simbol, zi, dosar), "seara"
    except FileNotFoundError:
        pass
    titluri = Path(dosar_titluri) if dosar_titluri else Path(dosar).parent / "titluri"
    try:
        executii = deschidere.tranzactii(simbol, zi, titluri, piata=None)
        sursa = titluri / "descarcari" / zi.isoformat() / "sursa.json"
        fara = simbol in json.loads(sursa.read_text(encoding="utf-8")).get("fara_dobanda", ())
        return executii, FARA_DOBANDA if fara else "seara"
    except FileNotFoundError:
        pass
    _, executii, ore = deschidere.la_zi(zi, dosar)
    if simbol in executii:
        return executii[simbol], f"la {ore[simbol]:%H:%M:%S}"
    return (), None


FARA_DOBANDA = "seara, fără dobândă"    # titlul din portofoliu e acțiune sau ETF (`descarca_api.Sursa.titlul`)
SECUNDA = 1                             # ora diferă cu o secundă între surse (R3002A, TVBETETF, 5.11.2026)


def potriveste(c: Confirmare, executii, sursa: str | None) -> Confirmare:
    """La un titlu fără dobândă (`FARA_DOBANDA`), netul e brutul confirmării, dacă BVB are o execuție la prețul lui
    în ±`SECUNDA`: API-ul comasează execuțiile de la aceeași oră și același preț, deci cantitatea nu se potrivește
    (TVBETETF, 5.11.2026). Altfel, netul din execuția BVB cu aceeași oră și cantitate, a cărei valoare e cantitate × brut. Mai multe execuții
    potrivite, la prețuri diferite, le deosebește valoarea: rămâne cea cu valoarea = cantitate × brut (5.11.2026, două
    execuții la aceeași secundă și cantitate, la prețuri diferite); dacă nu rămâne un singur preț, oprește. Niciuna
    lasă netul gol."""
    if sursa == FARA_DOBANDA:
        def secunde(o):
            return o.hour * 3600 + o.minute * 60 + o.second
        if any(t.pret == c.pret_brut and abs(secunde(t.ora) - secunde(c.ora)) <= SECUNDA for t in executii):
            return replace(c, pret_net=c.pret_brut, sursa_net=sursa)
        return c
    potrivite = [t for t in executii if t.ora == c.ora and t.volum == c.cantitate]
    if not potrivite:
        return c
    if len({t.pret for t in potrivite}) > 1:
        cu_valoarea = [t for t in potrivite if t.valoare == c.valoare]
        if len({t.pret for t in cu_valoarea}) != 1:
            raise EroareConfirmare(f"#{c.numar}: {len(potrivite)} execuții BVB la aceeași oră și cantitate, prețuri "
                                   f"diferite, {len({t.pret for t in cu_valoarea})} cu valoarea = cantitate × brut")
        potrivite = cu_valoarea
    t = potrivite[0]
    if t.valoare != c.valoare:
        raise EroareConfirmare(f"#{c.numar}: valoarea execuției BVB nu e cantitate × brut")
    return replace(c, pret_net=t.pret, sursa_net=sursa)


# --- Fișierul ---

def _in_json(c: Confirmare) -> dict:
    d = asdict(c)
    for k, v in d.items():
        if isinstance(v, (date, time, Decimal)):
            d[k] = v.isoformat() if not isinstance(v, Decimal) else str(v)
    return d


def _din_json(d: dict) -> Confirmare:
    return Confirmare(d["numar"], date.fromisoformat(d["zi"]), time.fromisoformat(d["ora"]), d["sens"], d["simbol"],
                      d["cantitate"], Decimal(d["pret_brut"]), None if d["ytm"] is None else Decimal(d["ytm"]),
                      None if d["pret_net"] is None else Decimal(d["pret_net"]), d["sursa_net"])


def incarca(fisier=FISIER) -> dict:
    p = Path(fisier)
    if not p.is_file():
        return {}
    return {d["numar"]: _din_json(d) for d in json.loads(p.read_text(encoding="utf-8"))["confirmari"]}


def salveaza(confirmari: dict, fisier=FISIER):
    p = Path(fisier)
    p.parent.mkdir(parents=True, exist_ok=True)
    toate = sorted(confirmari.values(), key=lambda c: (c.zi, c.ora, c.numar))
    tmp = p.with_name(f"tmp-{p.name}")
    tmp.write_text(json.dumps({"confirmari": [_in_json(c) for c in toate]}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    tmp.replace(p)


# --- IMAP, numai citire ---

def _verifica(raspuns, ce: str):
    tip, date_ = raspuns
    if tip != "OK":
        raise EroareConfirmare(f"IMAP, {ce}: {tip} {date_!r}")
    return date_


def _deschide(conectare, utilizator: str, parola: str):
    try:
        imap = conectare()
    except OSError as e:
        raise EroareConfirmare(f"IMAP: legătura nu s-a deschis ({e})") from None
    try:
        imap.login(utilizator, "".join(parola.split()))     # Google o arată în grupe de 4, cu spații
    except imaplib.IMAP4.error:
        imap.shutdown()
        raise EroareConfirmare("IMAP: login refuzat (adresa sau parola de aplicație)") from None
    try:
        tip, exista = imap.select(f'"{ETICHETA}"', readonly=True)
    except imaplib.IMAP4.error as e:
        tip, exista = "NO", [str(e)]
    if tip != "OK":
        imap.logout()
        raise EroareConfirmare(f"IMAP: eticheta „{ETICHETA}” nu se deschide ({tip} {exista!r}); filtrul Gmail o "
                               f"pune pe mesajele brokerului")
    return imap, int(exista[0] or 0)


def credentiale() -> tuple:
    """(adresa, parola de aplicație) din Windows Credential Manager: ușa prin care și `stiri_macro` intră în Gmail."""
    return broker.citeste_parola(TINTA, CUM_SE_PUNE)


def _gmail():
    return imaplib.IMAP4_SSL(GAZDA, PORT, ssl_context=ssl.create_default_context(), timeout=30)


def mesaje(utilizator: str, parola: str, conectare=_gmail):
    """Toate mesajele etichetei (octeții întregi). Nu numai cele noi: un mesaj vechi poate primi eticheta mai târziu
    (filtrul aplicat pe conversațiile vechi), iar eticheta are puține mesaje; dublurile le scoate numărul execuției."""
    imap, _ = _deschide(conectare, utilizator, parola)
    try:
        uid = _verifica(imap.uid("SEARCH", "ALL"), "SEARCH")[0].split()
        rezultat = []
        for u in uid:
            parti = _verifica(imap.uid("FETCH", u.decode(), "(BODY.PEEK[])"), "FETCH")
            rezultat.extend(p[1] for p in parti if isinstance(p, tuple))
        return rezultat
    finally:
        imap.logout()


def actualizeaza(utilizator: str, parola: str, fisier=FISIER, dosar=DOSAR, conectare=_gmail) -> dict:
    """Citește mesajele etichetei, adaugă confirmările lipsă, caută netul celor fără el, scrie fișierul. Întoarce
    numărătorile; la cele fără net, de ce: ziua fără nicio descărcare a simbolului, descărcată numai înaintea orei
    execuției (o găsește descărcarea de seară), sau descărcată fără execuția cu aceeași oră și cantitate."""
    vechi = incarca(fisier)
    n = {"mesaje": 0, "fara_forma": 0, "necitite": 0, "noi": 0, "nedescarcate": 0, "inainte": 0, "nepotrivite": 0}
    erori = []
    toate = dict(vechi)
    for octeti in mesaje(utilizator, parola, conectare):
        n["mesaje"] += 1
        try:
            zi, text = text_mesaj(octeti)
            gasite = citeste(text, zi)
        except EroareConfirmare as e:
            n["necitite"] += 1
            erori.append(str(e))
            continue
        if not gasite:
            n["fara_forma"] += 1
        for c in gasite:
            if c.numar not in toate:
                toate[c.numar] = c
                n["noi"] += 1
    cache = {}
    for numar, c in toate.items():
        if c.pret_net is not None:
            continue
        cheie = (c.simbol, c.zi)
        if cheie not in cache:
            cache[cheie] = executiile_zilei(c.simbol, c.zi, dosar)
        try:
            toate[numar] = potriveste(c, *cache[cheie])
        except EroareConfirmare as e:
            erori.append(str(e))
            continue
        if toate[numar].pret_net is None:
            sursa = cache[cheie][1]
            if sursa is None:
                n["nedescarcate"] += 1
            elif sursa not in ("seara", FARA_DOBANDA) and time.fromisoformat(sursa.removeprefix("la ")) < c.ora:
                n["inainte"] += 1          # descărcarea e dinaintea execuției: o găsește cea de seară
            else:
                n["nepotrivite"] += 1
    salveaza(toate, fisier)
    n["total"] = len(toate)
    n["cu_net"] = sum(c.pret_net is not None for c in toate.values())
    n["erori"] = erori
    return n


def pentru_jurnal(dosar=DOSAR, fisier=FISIER, conectare=_gmail,
                  parola=lambda: broker.citeste_parola(TINTA, CUM_SE_PUNE)) -> str:
    """După descărcarea de seară (`descarca_bvb --seara`): citirea și potrivirea, ca fragment de jurnal, numai cu
    numărători; orice eroare devine text, ca descărcarea să nu se oprească din cauza ei."""
    try:
        utilizator, cheia = parola()
        if not cheia.strip():
            return f"; confirmări: credențialul „{TINTA}” are parola goală"
        n = actualizeaza(utilizator, cheia, fisier, dosar, conectare)
    except (broker.EroareAPI, EroareConfirmare, OSError, ValueError) as e:
        return f"; confirmări: eroare: {str(e).splitlines()[0]}"
    fara = n["total"] - n["cu_net"]
    return (f"; confirmări: {n['total']}, cu net: {n['cu_net']}" + (f", fără net: {fara}" if fara else "")
            + (f", erori: {len(n['erori'])}" if n["erori"] else ""))


def main(argv, conectare=_gmail, parola=lambda: broker.citeste_parola(TINTA, CUM_SE_PUNE), fisier=FISIER, dosar=DOSAR) -> int:
    try:
        utilizator, cheia = parola()
    except broker.EroareAPI as e:
        print(e, file=sys.stderr)
        return 2
    if not cheia.strip():
        print(f"credențialul „{TINTA}” are parola goală (lipirea în promptul ascuns al lui cmdkey nu ajunge); "
              f"se pune din nou: Panou de control › Manager acreditări › Acreditări Windows › {TINTA} › Editare",
              file=sys.stderr)
        return 2
    try:
        if argv[:1] == ["verifica"]:
            imap, exista = _deschide(conectare, utilizator, cheia)
            imap.logout()
            print(f"IMAP: login reușit; eticheta „{ETICHETA}”, {exista} mesaje, deschisă numai pentru citire")
            return 0
        if argv:
            print("\n".join(__doc__.strip().splitlines()[-2:]), file=sys.stderr)
            return 2
        n = actualizeaza(utilizator, cheia, fisier, dosar, conectare)
    except EroareConfirmare as e:
        print(e, file=sys.stderr)
        return 1
    print(f"mesaje citite: {n['mesaje']} (fără forma de confirmare: {n['fara_forma']}, necitite: {n['necitite']}); "
          f"confirmări: {n['total']} (noi: {n['noi']}), cu netul din BVB: {n['cu_net']}; fără net: ziua nedescărcată "
          f"{n['nedescarcate']}, descărcată înaintea execuției {n['inainte']}, fără execuția potrivită {n['nepotrivite']}")
    for e in n["erori"]:
        print(f"  {e}", file=sys.stderr)
    return 1 if n["erori"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
