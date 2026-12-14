"""Știrile macro din e-mailurile primite automat (cererea autorului, 19.11.2026: „dacă poți folosi diverse mail-uri
pentru informații pe care eu le primesc automat”; propunerea, „da”: planul macro, „Pasul 6, adaos”).

**Ce înseamnă.** Dimineața, brokerul trimite „La Prima Oră” (`research@example.com`): numai titluri, 4–5 „știrile
macro ale zilei” și 5–10 „companiile zilei”. Textul întreg stă pe portalul brokerului, care nu se citește din program
(403, apoi Cloudflare, 19.11.2026). Seara, odată cu descărcarea, se citesc titlurile și se păstrează aici; pe pagina
„Analize” → Macro apar titlurile macro din ultimele `ZILE` zile, iar un titlu care atinge un rând al scorului pune
lângă rândul acela „de verificat” (`atinse`). Titlul nu e cifră: cifra se schimbă tot de mână, după sursa oficială.
Titlurile despre firme se păstrează, pentru etapa firmelor; pe „Analize” nu apar.

**Legătura**: aceeași ca la confirmări (`confirmari.py`): IMAP peste TLS, parola de aplicație din Windows Credential
Manager, căsuța „toate mesajele” deschisă numai pentru citire (`readonly`), mesajele cu `BODY.PEEK[]` (nu se marchează
citite). Se caută numai după expeditor și după textul „Stirile macro ale zilei”.

**Ce se scrie**: `FISIER`, câte o zi: titlurile macro și cele despre firme, fără legături, fără codurile de urmărire
din ele și fără nimic din cont. Ieșirea pe ecran: numai numărători.

**Ce nu acoperă**: textul știrilor; cuvintele rândurilor (`CUVINTE`) sunt alese, deci un titlu poate atinge un rând
fără să-i schimbe cifra (de aceea „de verificat”) sau îl poate rata; titlurile despre alte țări se dau la o parte
numai pe rândurile românești, după `AFARA`. Exercițiu, netestat.

`py -m mymoneylab.stiri_macro`: citește ultimele 14 zile și scrie `FISIER`.
"""
from __future__ import annotations

import email
import email.policy
import html
import json
import re
import sys
import unicodedata
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RADACINA = Path(__file__).resolve().parents[2]
FISIER = RADACINA / "date" / "piata" / "macro" / "stiri-la-prima-ora.json"
EXPEDITOR = "research@example.com"
SURSA = "brokerul, „La Prima Oră” (research@example.com), numai titlurile"
PORTAL = "https://portal.example.com/diverse/LPO.htm?data={zi}"
ZILE = 7
BUCURESTI = ZoneInfo("Europe/Bucharest")
MACRO, COMPANII = "stirile macro ale zilei", "companiile zilei"

# Cuvintele care leagă un titlu de un rând al scorului (cheia: `macro_scor.Factor.ce`), fără diacritice, ca titlurile.
CUVINTE = {
    "dobânda BNR": ("bnr", "banca nationala", "politica monetara", "dobanda de politica", "dobanda cheie"),
    "inflația anuală": ("inflatia", "inflatiei", "inflatie", "preturile de consum", "ipc"),
    "dobânda BCE (facilitatea de depozit)": ("bce", "banca centrala europeana"),
    "dobânda Fed (limita de sus)": ("fed", "rezerva federala", "powell"),
    "deficitul bugetar și guvernul": ("deficit bugetar", "deficitul bugetar", "necesarul de finantare",
                                      "necesarul brut de finantare", "bugetul", "guvernul", "datoria publica",
                                      "executia bugetara"),
    "ratingul și perspectiva": ("rating", "ratingul", "fitch", "moody's", "moodys", "s&p global"),
    "CDS-ul pe 5 ani (prețul asigurării împotriva neplății)": ("cds",),
    "PNRR și fondurile UE": ("pnrr", "fonduri europene", "fondurile europene", "fondurile ue", "fonduri ue"),
    "PIB-ul, creșterea față de același trimestru al anului trecut": ("pib", "pib-ul", "economia", "economiei",
                                                                     "cresterea economica"),
    "leul față de euro (cursul BNR)": ("leul", "leu", "cursul", "eur/ron"),
    "S&P 500, câștigul peste inflația americană": ("s&p 500", "s&p500", "wall street", "bursa americana",
                                                    "bursele americane"),
    "petrolul Brent": ("petrol", "petrolul", "petrolului", "brent", "opec"),
    "gazele în Europa (TTF)": ("gaze", "gazele", "gazelor", "ttf"),
    "indicele fricii (VIX)": ("vix",),
    "FTSE, MSCI, OCDE": ("ftse", "msci", "ocde", "oecd"),
}
# Rândurile despre România: un titlu care numește altă țară nu le atinge („Deficit bugetar record în SUA”).
ROMANESTI = ("dobânda BNR", "inflația anuală", "deficitul bugetar și guvernul", "ratingul și perspectiva",
             "CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", "PNRR și fondurile UE",
             "PIB-ul, creșterea față de același trimestru al anului trecut", "leul față de euro (cursul BNR)")
# Titlurile verificate în sursa oficială: ce spune de fapt cifra din titlu, pus în locul lui „de verificat”. Cheia:
# (ziua, titlul, cum stă în `FISIER`). Primul: cererea autorului, 19.11.2026 („a crescut față de trimestrul anterior
# cu 2.1”); comunicatul INS, `insse.ro/cms/sites/default/files/com_presa/com_pdf/pib_tr3r2026.pdf`, citit 19.11.2026.
CITITE = {
    ("2026-11-16", "Economia creste cu 2.1% in T3"):
        "verificat: 2,1% e creșterea față de trimestrul II 2026 (ajustat sezonier); față de același trimestru din "
        "2025, cifra rândului, +0,3% ajustat sezonier și +0,1% brut, neschimbată (INS, estimarea semnal, "
        "comunicatul din 13.11.2026)",
}


def lamurire(zi: str, titlu: str) -> str:
    """Ce spune de fapt titlul, verificat în sursă (`CITITE`); șir gol dacă n-a fost verificat."""
    return CITITE.get((zi, titlu), "")


AFARA = ("sua", "americ", "japoni", "chin", "german", "zona euro", "zonei euro", "marea britanie", "britanic",
         "franta", "frantei", "itali", "ungari", "polonia", "poloniei", "turci", "rusi", "ucrain", "india", "canada")


def _simplu(s: str) -> str:
    """Fără diacritice, cu litere mici, spațiile strânse."""
    s = unicodedata.normalize("NFKD", s.replace("ș", "s").replace("ț", "t").replace("Ș", "s").replace("Ț", "t"))
    return re.sub(r"\s+", " ", "".join(ch for ch in s if not unicodedata.combining(ch))).strip().lower()


def _are(text: str, cuvant: str) -> bool:
    return re.search(r"(?<![\w&])" + re.escape(cuvant) + r"(?![\w&])", text) is not None


def atinse(titlu: str) -> list[str]:
    """Rândurile scorului pe care le atinge titlul (cheile din `CUVINTE`, în ordinea lor)."""
    t = _simplu(titlu)
    strain = any(re.search(r"(?<!\w)" + re.escape(a), t) for a in AFARA)
    return [ce for ce, cc in CUVINTE.items() if any(_are(t, c) for c in cc) and not (strain and ce in ROMANESTI)]


def text_mesaj(m) -> str:
    """Corpul mesajului ca text simplu, fără legături."""
    b = m.get_body(("plain", "html"))
    s = b.get_content() if b is not None else ""
    if b is not None and b.get_content_type() == "text/html":
        s = re.sub(r"(?is)<(script|style).*?</\1>", "", s)
        s = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</h\d>|</tr>|</div>", "\n", s)
        s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\(?\s*https?://[^\s)]*\)?", "", s)


def titluri(text: str) -> tuple[list[str], list[str]]:
    """(titlurile macro, titlurile despre firme) din corpul „La Prima Oră”; liste goale când forma nu se potrivește."""
    parti, cheie = {MACRO: [], COMPANII: []}, None
    for rand in text.splitlines():
        r = re.sub(r"\s+", " ", rand).strip()
        jos = _simplu(r)
        if jos.startswith(MACRO):
            cheie = MACRO
        elif jos.startswith(COMPANII):
            cheie = COMPANII
        elif r.startswith(("*", "•", "-")) and cheie:
            t = r.lstrip("*•- ").strip()
            if t:
                parti[cheie].append(re.sub(r"\s+-\s+", " – ", t) if cheie == COMPANII else t)
        elif r and cheie and not r.startswith(("*", "•")) and parti[cheie]:
            cheie = None                         # primul rând care nu e titlu închide lista
    return parti[MACRO], parti[COMPANII]


def zi_mesaj(m) -> date:
    return parsedate_to_datetime(str(m["Date"])).astimezone(BUCURESTI).date()


# --- IMAP, numai citire ---

def _toate_mesajele(imap) -> str:
    """Numele căsuței „toate mesajele” (Gmail o numește în limba contului; are semnul \\All)."""
    tip, linii = imap.list()
    for l in linii or ():
        l = l.decode() if isinstance(l, bytes) else str(l)
        if "\\All" in l:
            return l.rsplit(' "/" ', 1)[1]
    raise RuntimeError("IMAP: căsuța „toate mesajele” nu s-a găsit")


def mesaje(utilizator: str, parola: str, zile: int = 14, conectare=None) -> list:
    """Mesajele „La Prima Oră” din ultimele `zile`, ca `email.message.EmailMessage`."""
    from mymoneylab import confirmari
    imap = (conectare or confirmari._gmail)()
    imap.login(utilizator, "".join(parola.split()))
    try:
        tip, _ = imap.select(_toate_mesajele(imap), readonly=True)
        if tip != "OK":
            raise RuntimeError("IMAP: căsuța „toate mesajele” nu se deschide")
        tip, d = imap.search(None, "X-GM-RAW", f'"from:{EXPEDITOR} newer_than:{zile}d"')
        rez = []
        for i in (d[0] or b"").split():
            tip, x = imap.fetch(i, "(BODY.PEEK[])")
            rez.append(email.message_from_bytes(x[0][1], policy=email.policy.default))
        return rez
    finally:
        imap.logout()


def incarca(fisier=FISIER) -> dict:
    p = Path(fisier)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"zile": []}


def adauga(mm: list, fisier=FISIER, azi: date | None = None) -> int:
    """Zilele noi din mesaje, în `fisier`; întoarce câte zile au intrat. Un mesaj fără lista macro nu intră."""
    vechi = incarca(fisier)
    zile = {z["zi"]: z for z in vechi["zile"]}
    n = 0
    for m in mm:
        macro, companii = titluri(text_mesaj(m))
        if not macro:
            continue
        zi = zi_mesaj(m).isoformat()
        if zi not in zile:
            n += 1
        zile[zi] = {"zi": zi, "macro": macro, "companii": companii}
    p = Path(fisier)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"tmp-{p.name}")
    tmp.write_text(json.dumps({"sursa": SURSA, "citit": (azi or date.today()).isoformat(),
                               "zile": sorted(zile.values(), key=lambda z: z["zi"])}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    tmp.replace(p)
    return n


def recente(azi: date, fisier=FISIER, zile: int = ZILE) -> list[tuple[str, str, list[str]]]:
    """[(ziua, titlul, rândurile atinse)] din ultimele `zile`, cele mai noi întâi."""
    de_la = (azi - timedelta(days=zile - 1)).isoformat()
    return [(z["zi"], t, atinse(t)) for z in sorted(incarca(fisier)["zile"], key=lambda z: z["zi"], reverse=True)
            if de_la <= z["zi"] <= azi.isoformat() for t in z["macro"]]


def pe_randuri(azi: date, fisier=FISIER) -> dict:
    """{rândul: [(ziua, titlul)]}: știrile recente care ating fiecare rând."""
    rez = {}
    for zi, t, rr in recente(azi, fisier):
        for r in rr:
            rez.setdefault(r, []).append((zi, t))
    return rez


def actualizeaza(azi: date, parola=None) -> str:
    """Pasul serii: citește, adaugă, întoarce rândul de jurnal."""
    from mymoneylab import confirmari
    utilizator, cheia = (parola or confirmari.credentiale)()
    mm = mesaje(utilizator, cheia)
    n = adauga(mm, azi=azi)
    return f"știri macro: {len(mm)} mesaje „La Prima Oră” în 14 zile; {n} zile noi"


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        print(actualizeaza(date.today()))
    except Exception as ex:                      # noqa: BLE001 — se spune, fără parolă, fără adresă
        print(f"știri macro: nu merge: {type(ex).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
