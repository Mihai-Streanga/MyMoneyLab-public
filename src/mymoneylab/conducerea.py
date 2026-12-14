"""Tranzacțiile conducerii (etapa G, pasul 2; planul C1 din `docs/Jurnal-forecast.md`, comis înaintea codului, `b257ea6`).

**Sursa.** Pe fiecare din cele 33 de firme (`istoria_firmei.universul`), fila „Stiri” a simbolului pe bvb.ro, căutarea
„art. 19” (`CAUTARE`): notificările „Tranzacții management – art. 19 Reg. (UE) 596/2014”, fiecare cu PDF-urile ei.
Fila dă cel mult 60 de rânduri pe căutare; trecerea la setul următor nu răspunde la cereri fără browser (încercat de
două ori, 24.11.2026), deci la IMP și TLV se citesc numai ultimele 60 (`PLIN`, spus pe pagină).

**Pașii.** `--lista`: notificările, în `NOTIFICARI` (fără PDF-uri). `--citeste`: PDF-urile, păstrate în `PDF` (un dosar
`tmp-*`, în afara depozitului), și din textul lor tranzacțiile (`tranzactii`), înapoi în `NOTIFICARI`.
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

from mymoneylab import descarca_bvb, istoria_firmei

RADACINA = Path(__file__).resolve().parents[2]
NOTIFICARI = RADACINA / "date" / "piata" / "bvb" / "conducerea.json"
PDF = RADACINA / "tmp-conducerea-pdf"
CAUTARE = "art. 19"
PLIN = 60                                   # câte rânduri dă fila pe o căutare
NEWS = "ctl00$body$newsc$"
_ASCUNSE = re.compile(r'<input type="hidden" name="([^"]+)" id="[^"]*" value="([^"]*)"')
_RAND = re.compile(r'<input type="submit" name="[^"]*lasdf7jsdh" value="([^"]*)".*?<p class="date">([^<]+)</p>(.*?)</tr>', re.S)
_LEGATURA = re.compile(r"<a href='([^']+\.pdf)'", re.I)
TITLU = re.compile(r"art\.?\s*19\b", re.I)


def randuri(pagina: str) -> list[dict]:
    """Rândurile filei „Stiri”: {"zi": „dd.mm.aaaa hh:mm:ss”, "titlu", "pdf": [legăturile]}, numai titlurile cu „art. 19”."""
    import html as h
    rr = []
    for titlu, zi, rest in _RAND.findall(pagina):
        titlu = h.unescape(titlu).strip()
        if TITLU.search(titlu):
            rr.append({"zi": zi.strip(), "titlu": titlu, "pdf": _LEGATURA.findall(rest)})
    return rr


def cauta(simbol: str, deschide) -> list[dict]:
    """Notificările „art. 19” ale simbolului, de pe fila „Stiri” (o căutare, cel mult `PLIN` rânduri)."""
    adresa = descarca_bvb.ADRESA.format(simbol=urllib.parse.quote(simbol))
    p = deschide(adresa, None)
    c = dict(_ASCUNSE.findall(p))
    b = re.search(r'name="([^"]+)" value="Stiri"', p)
    if not c.get("__VIEWSTATE") or b is None:
        raise ValueError(f"{simbol}: pagina BVB n-are formularul sau fila „Stiri”")
    c[b.group(1)] = "Stiri"
    s = deschide(adresa, urllib.parse.urlencode(c).encode())
    c = dict(_ASCUNSE.findall(s))
    c.update({NEWS + "txtSearchNews": CAUTARE, NEWS + "btnSearchNews": "Cauta", NEWS + "chOutVolatility": "on",
              NEWS + "chOutInsiders": "on"})
    return randuri(deschide(adresa, urllib.parse.urlencode(c).encode()))


def lista(simboluri=None, deschizator=None, pauza: float = descarca_bvb.PAUZA) -> tuple[dict, list]:
    """({simbol: [notificări]}, erori) pe cele 33; o conexiune închisă de bvb.ro se reia o dată."""
    deschizator = deschizator or descarca_bvb._deschizator
    rez, erori = {}, []
    for s in simboluri or istoria_firmei.universul():
        for incercare in (1, 2):
            try:
                rez[s] = cauta(s, deschizator()[0])
                break
            except (OSError, ValueError) as ex:
                if incercare == 2:
                    erori.append(f"{s}: {ex}")
                time.sleep(5 * pauza)
        time.sleep(pauza)
    return rez, erori


def cale_pdf(simbol: str, legatura: str, dosar: Path = PDF) -> Path:
    return Path(dosar) / simbol / urllib.parse.unquote(legatura.rsplit("/", 1)[-1])


def descarca_pdf(firme: dict, dosar: Path = PDF, deschizator=None, pauza: float = 0.5) -> tuple[int, list]:
    """PDF-urile notificărilor, în `dosar`, câte unul; cele descărcate deja nu se mai cer. (câte noi, erori)."""
    brut = (deschizator or descarca_bvb._deschizator)()[1]
    noi, erori = 0, []
    for s, x in firme.items():
        for n in x["notificari"]:
            for leg in n["pdf"]:
                c = cale_pdf(s, leg, dosar)
                if c.exists():
                    continue
                try:
                    b = brut(leg, descarca_bvb.ADRESA.format(simbol=s))
                except OSError as ex:
                    erori.append(f"{s}: {leg}: {ex}")
                    continue
                c.parent.mkdir(parents=True, exist_ok=True)
                c.write_bytes(b)
                noi += 1
                time.sleep(pauza)
    return noi, erori


# --- Citirea PDF-urilor (planul C1: felul, prețul, volumul, data; ce nu intră) ---

CUMPARARE, VANZARE, NU_INTRA = "cumpărare", "vânzare", "nu intră"
# felul: întâi ce nu intră (planul C1: gratuit, plan de remunerare, donație, moștenire, gaj, transfer fără plată)
_NU_INTRA = re.compile(r"gratuit|free of charge|\bsop\b|stock option|optiun|option|alocar|allocat|remunera|grant|award|"
                       r"vesting|donat|donation|mosten|inherit|\bgaj\b|pledge|transfer fara|without consideration|"
                       r"aport(ul)? in natura|contribution in kind")
_CUMPARA = re.compile(r"cumpar|achizit|purchase|acquisi|\bbuy|subscri")
_VINDE = re.compile(r"vanzar|vandut|vinde|\bsale\b|\bsell|dispos|instrain")
# capul coloanei, nu valoarea: „(cumpărare/vânzare)”, „vânzare/cumpărare”, „purchase/sale”
_CAP_FEL = re.compile(r"\(?\s*(cumparare|vanzare|achizitie|purchase|sale|buy|sell)\s*/\s*(cumparare|vanzare|"
                      r"instrainare|purchase|sale|buy|sell|disposal)\s*\)?")
# eticheta poate fi ruptă pe două rânduri („natura | tranzactiei”, TLV până în 2024)
_ETICHETA_FEL = re.compile(r"natura(?: \| | )(tranzactiei|tranzactiilor|operatiunii|operatiunilor)|natura(?= \| pretul)|"
                           r"aport(ul)? in natura|"
                           r"nature of(?: \| | )(the(?: \| | ))?transaction")
_DATA = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](20\d\d)\b|\b(20\d\d)-(\d{2})-(\d{2})\b")
LUNI_RO = {"ianuarie": 1, "februarie": 2, "martie": 3, "aprilie": 4, "mai": 5, "iunie": 6, "iulie": 7, "august": 8,
           "septembrie": 9, "octombrie": 10, "noiembrie": 11, "decembrie": 12, "january": 1, "february": 2,
           "march": 3, "april": 4, "may": 5, "june": 6, "july": 7, "september": 9, "october": 10, "november": 11,
           "december": 12}


def normal(text: str) -> str:
    """Litere mici, fără diacritice, spațiile strânse; rândurile despărțite de „ | ”."""
    import unicodedata
    t = unicodedata.normalize("NFKD", text)
    t = "".join(ch for ch in t if not unicodedata.combining(ch)).lower()
    t = re.sub(r"[ \t ]+", " ", t)
    return " | ".join(x.strip() for x in t.splitlines() if x.strip())


def text_pdf(cale: Path) -> str:
    import pymupdf
    with pymupdf.open(cale) as d:
        return "\n".join(p.get_text() for p in d)


def numar(s: str, volum: bool) -> float | None:
    """„1.3060” → 1,306; „127.000.000” → 127 milioane; „4,805,000” → 4.805.000; „0,1889” → 0,1889. La volum, un
    despărțitor urmat de exact trei cifre e al miilor; la preț, ultimul despărțitor e virgula zecimală, afară de
    grupele de câte trei repetate („1.234.567”)."""
    s = s.replace(" ", " ").strip()
    sep = [ch for ch in s if ch in ".,"]
    cifre = re.sub(r"[ .,]", "", s)
    if not cifre:
        return None
    if " " in s and not sep:
        return float(cifre)
    if not sep:
        return float(s)
    if len(set(sep)) == 2:                          # „1.234,56” sau „1,234.56”: ultimul e zecimala
        z = s.rfind(sep[-1])
        return float(re.sub(r"[ .,]", "", s[:z]) + "." + s[z + 1:])
    grupe = re.split(r"[.,]", s.replace(" ", ""))
    if len(grupe) > 2 and all(len(g) == 3 for g in grupe[1:]):
        return float(cifre)                         # „127.000.000”
    if volum and len(grupe) == 2 and len(grupe[1]) == 3:
        return float(cifre)                         # volumul „5.000”
    if len(grupe) == 2:
        return float(grupe[0] + "." + grupe[1])
    return None


def _zi(t: str):
    from datetime import date
    m = _DATA.search(t)
    if m:
        try:
            if m.group(4):
                a, l_, z = int(m.group(4)), int(m.group(5)), int(m.group(6))
                if l_ > 12:                        # „2023-16-11” (LION): ziua și luna inversate
                    l_, z = z, l_
                return date(a, l_, z)
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            pass
    luni = "|".join(LUNI_RO)
    m = re.search(r"\b(\d{1,2}) (" + luni + r"),? (20\d\d)\b", t)             # „30 septembrie 2021”, „30 september, 2021”
    m2 = re.search(r"\b(" + luni + r") (\d{1,2}),? (20\d\d)\b", t)            # „september 30, 2021”
    try:
        if m:
            return date(int(m.group(3)), LUNI_RO[m.group(2)], int(m.group(1)))
        if m2:
            return date(int(m2.group(3)), LUNI_RO[m2.group(1)], int(m2.group(2)))
    except ValueError:
        return None
    return None


def _fel(bucata: str) -> str | None:
    """Felul tranzacției din textul de după eticheta „Natura tranzacției”; None dacă nu se poate spune."""
    b = _CAP_FEL.sub(" ", bucata)
    if _NU_INTRA.search(b):
        return NU_INTRA
    c, v = _CUMPARA.search(b), _VINDE.search(b)
    if c and v:
        return CUMPARARE if c.start() < v.start() else VANZARE
    return CUMPARARE if c else VANZARE if v else None


# după felul tranzacției, cifrele se opresc la prima din etichetele acestea (sau la felul următor)
_OPRIRE = re.compile(r"agregat|aggregat|data(?: \| | )(tranzactiei|efectuarii)|date of (the )?transaction|"
                     r"locul(?: \| | )(tranzactiei|executarii)|place of (the )?transaction|natura(?: \| | )(tranzactiei|"
                     r"operatiunii)|nature of")
_ATOM = re.compile(r"\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?")
_FEL_VALOARE = re.compile(_NU_INTRA.pattern + "|" + _CUMPARA.pattern + "|" + _VINDE.pattern)


def atomi(zona: str) -> list[str]:
    """Numerele întregi din zonă, în ordine: un cuvânt care e numai număr (nu o bucată dintr-un LEI, ISIN sau dintr-o
    dată); fără numerele de secțiune singure pe rând („4.3”)."""
    rez = []
    for rand in zona.split(" | "):
        luni = "|".join(LUNI_RO)
        rand = re.sub(r"\b\d{1,2} (" + luni + r"),? 20\d\d\b|\b(" + luni + r") \d{1,2},? 20\d\d\b", " ", rand)
        rand = re.sub(r"\b(\d{1,3}) (\d{3},\d{2})\b", r"\1\2", rand)                  # „2 545,00” (TGN)
        if "volum" in rand:                                                          # „volumul … 9 200” (IMP)
            rand = re.sub(r"\b\d{1,3}(?: \d{3})+\b", lambda m: m.group(0).replace(" ", ""), rand)
        if re.fullmatch(r"\(?\d\.\d\)?|\(?[a-z]\)\.?|\([a-z0-9]\)", rand.strip()):     # „4.3”, „(c)”, „c)”, „(1)”
            continue
        for cuv in re.split(r"[\s:;=()-]+|/(?=[a-z])", rand):
            cuv = cuv.strip()
            if _ATOM.fullmatch(cuv):
                rez.append(cuv)
    return rez


_CU_PRET = re.compile(r"(?<![\d.,])(\d[\d.,]*)\s*(lei|ron|eur|euro)\b")
_CU_VOLUM = re.compile(r"(?<![\d.,])(\d[\d.,]*)\s*(actiuni|unitati|shares|units)\b")


def dupa_unitate(zona: str, bun=None) -> list[tuple[float, float]] | None:
    """(prețul, volumul) după unitatea de lângă cifră: „1,51 lei/actiune”, „263 actiuni”. Un preț și mai multe volume:
    același preț pe fiecare; tot atâtea prețuri cât volume: în ordine. Altfel, sau cu un preț departe de piață, None."""
    pr = [numar(x, False) for x, _ in _CU_PRET.findall(zona)]
    vo = [numar(x, True) for x, _ in _CU_VOLUM.findall(zona)]
    if not pr or not vo or None in pr or None in vo or (len(pr) > 1 and len(pr) != len(vo)):
        return None
    if bun is not None and not all(bun(p) for p in pr if p > 0):
        return None
    return [(pr[0] if len(pr) == 1 else pr[i], v) for i, v in enumerate(vo)]


def _fara_total(pp: list) -> list:
    """Fără perechea totalului: volumul ei e suma tuturor celorlalte (tabelele cu „informații agregate”); cel mult una,
    ca o coincidență rămasă după ea (500 = 64 + 20 + 300 + 40 + 2 + 74, TLV, 14.10.2026) să nu mai iasă."""
    pp = list(pp)
    if len(pp) > 1:
        tot = sum(v for _, v in pp)
        k = next((i for i, (_, v) in enumerate(pp) if abs(2 * v - tot) < 0.5), None)
        if k is not None:
            pp.pop(k)
    return pp


def fara_total_notificare(tt: list[dict]) -> list[dict]:
    """Pe toată notificarea, pe fiecare fel: o tranzacție cu volumul egal cu suma celorlalte și prețul egal cu media lor
    ponderată (la a patra zecimală, ±0,0006) e totalul unei alte bucăți a documentului (M, 2019; COTE, 2025) și iese."""
    rez = list(tt)
    for fel in (CUMPARARE, VANZARE):
        ale = [t for t in rez if t["fel"] == fel and t["volum"]]
        if len(ale) < 3:
            continue
        for t in ale:
            alte = [u for u in ale if u is not t]
            v = sum(u["volum"] for u in alte)
            if abs(v - t["volum"]) < 0.5 and abs(sum(u["pret"] * u["volum"] for u in alte) / v - t["pret"]) <= 0.0006:
                rez.remove(t)
                break
    return rez


def pe_randuri(zona: str) -> list[tuple[float, float]] | None:
    """Tabelul cu un rând pe tranzacție, încheiat de data ei (TLV): „preț | volum | preț agregat | volum agregat | zi”
    pe primul rând al fiecărei zile, „preț | volum | zi” pe celelalte. None dacă zona nu e așa (un rând fără 2 sau 4
    cifre, sau niciun rând cu 4)."""
    randuri = [atomi(x) for x in re.split(r"\b\d{1,2}[./]\d{1,2}[./]20\d\d\b", zona)]
    if randuri and not randuri[-1]:
        randuri.pop()
    if len(randuri) < 2 or any(len(r) not in (2, 4) for r in randuri) or not any(len(r) == 4 for r in randuri):
        return None
    pp = [(numar(r[0], False), numar(r[1], True)) for r in randuri]
    for (_, v), r in zip(pp, randuri):
        if v is None:
            return None
    return pp


def perechi(zona: str, bun=None) -> list[tuple[float, float]] | None:
    """(prețul, volumul) din cifrele zonei; perechea totalului iese. Așezările încercate, în ordine: preț, volum, preț,
    volum…; volum, preț…; toate prețurile, apoi toate volumele. Se păstrează prima în care `bun(preț)` (prețul aproape
    de piață) ține pe toate; fără `bun`, prima. None când nicio așezare nu se potrivește."""
    r = pe_randuri(zona)
    if r and all(p is not None for p, _ in r) and (bun is None or all(bun(p) for p, _ in r if p > 0)):
        return r
    nn = atomi(zona)
    if not nn or len(nn) % 2:
        return None
    h = len(nn) // 2
    asezari = ([(nn[i], nn[i + 1]) for i in range(0, len(nn), 2)], [(nn[i + 1], nn[i]) for i in range(0, len(nn), 2)],
               list(zip(nn[:h], nn[h:])))
    for a in asezari:
        pp = [(numar(p, False), numar(v, True)) for p, v in a]
        if any(p is None or v is None or v <= 0 for p, v in pp):
            continue
        pp = _fara_total(pp)
        if bun is None or all(bun(p) for p, _ in pp if p > 0):
            return pp
    return None


def tranzactii(text: str, aproape=None, zi_rezerva=None) -> tuple[list[dict], str]:
    """(tranzacțiile din textul unui PDF, motivul când nu iese nimic). Fiecare: felul, prețul, volumul, moneda, ziua
    tranzacției (sau None). O bucată = de la o etichetă „Natura tranzacției” la următoarea; în ea, felul e primul cuvânt
    de fel de după etichetă (fără capul coloanei, „vânzare/cumpărare”), iar cifrele, cele de după el, până la
    `_OPRIRE`. `aproape(preț, zi)`: prețul e aproape de piață în ziua aceea (`PRAG_PIATA`); alege așezarea cifrelor
    și oprește o bucată în care nicio așezare nu se potrivește. `zi_rezerva`: ziua publicării, când textul n-are ziua."""
    t = normal(text)
    if len(t) < 50:
        return [], "fără text (scanat)"
    ee = list(_ETICHETA_FEL.finditer(t))
    if not ee:
        return [], "fără eticheta „Natura tranzacției”"
    rez, motive = [], []
    for i, e in enumerate(ee):
        bucata = _CAP_FEL.sub(" ", t[e.end():ee[i + 1].start() if i + 1 < len(ee) else len(t)])
        f = _FEL_VALOARE.search(bucata)
        fel = _fel(bucata[f.start():f.start() + 120]) if f else None
        if fel is None:
            motive.append("felul necitit")
            continue
        d = re.search(r"(data (tranzactiei|efectuarii tranzactiei)|date of (the )?transaction)", bucata)
        zi = (_zi(bucata[d.end():d.end() + 300]) if d else None) or _zi(bucata) or _zi(t[max(0, e.start() - 600):e.start()])
        bun = None if aproape is None or fel == NU_INTRA else (lambda p, z=zi or zi_rezerva: aproape(p, z))
        dupa = re.sub(r"^[a-z]*", "", bucata[f.end():])            # restul cuvântului felului („vanzar|e”)
        s = _OPRIRE.search(dupa)
        zona = dupa[:s.start()] if s else dupa
        pp = perechi(zona, bun) or dupa_unitate(zona, bun)
        if not pp:                          # tabelul cu felul după cifre (COTE): cifrele dintre etichetă și fel
            pp = perechi(bucata[:f.start()], bun)
        if not pp:                          # numai informațiile agregate (AQ din 2025): „36.894 unitati | 1.41 lei”
            a = re.search(r"agregat", dupa)
            if a:
                s2 = re.search(r"data(?: \| | )tranzactiei|date of (the )?transaction|valoare", dupa[a.end():])
                pp = dupa_unitate(dupa[a.end():a.end() + (s2.start() if s2 else 300)], bun)
        if not pp and fel == NU_INTRA:      # nu intră oricum: prețul („n/a”) nu mai trebuie
            pp = [(0.0, None)]
        if not pp:
            motive.append("prețul sau volumul necitit" if aproape is None or perechi(zona) is None and
                          perechi(bucata[:f.start()]) is None else "prețul departe de piață")
            continue
        moneda = "EUR" if re.search(r"\beur(o)?\b", bucata) and not re.search(r"\b(ron|lei)\b", bucata) else "RON"
        for pr, vo in pp:
            rez.append({"fel": NU_INTRA if pr == 0 else fel, "pret": pr, "volum": vo, "moneda": moneda,
                        "zi": zi.isoformat() if zi else None})
    return rez, "; ".join(sorted(set(motive)))


ERATA = re.compile(r"erat|modificare", re.I)


PRAG_PIATA = 0.30          # prețul citit, cel mult ±30% față de închiderea ședinței (verificarea cititului, nu filtru)


def aproape_de_piata(simbol: str, istoric=None):
    """`aproape(preț, zi)`: prețul e la cel mult `PRAG_PIATA` de închiderea (nemodificată de divizări) din ultima
    ședință a titlului la sau înaintea zilei; fără istoric sau fără zi, nu se poate verifica: adevărat."""
    import bisect
    from mymoneylab import istoric_actiuni
    zz = [z for z in (istoric if istoric is not None else istoric_actiuni.citeste(simbol)) if z.inchidere]
    zile = [z.data for z in zz]

    def aproape(pret: float, zi) -> bool:
        k = bisect.bisect_right(zile, zi) - 1 if zi else -1
        if k < 0:
            return True
        return abs(pret / float(zz[k].inchidere) - 1) <= PRAG_PIATA
    return aproape


def _volume(tt: list) -> "collections.Counter":
    import collections
    return collections.Counter((x["fel"], x["volum"]) for x in tt)


def _aceeasi(a: list, b: list) -> bool:
    """Două liste ale aceleiași notificări sunt același formular: volumele uneia, pe fel, cuprinse în ale celeilalte,
    sau aceeași sumă a volumelor pe fiecare fel (o variantă citită numai cu totalul, cealaltă pe tranzacții; COTE,
    22.12.2025). Două persoane cu exact aceleași volume în PDF-uri diferite s-ar uni greșit: nu s-a văzut, e spus."""
    va, vb = _volume(a), _volume(b)
    suma = lambda tt: {f: round(sum(x["volum"] or 0 for x in tt if x["fel"] == f), 3) for f in {x["fel"] for x in tt}}
    return not (va - vb) or not (vb - va) or suma(a) == suma(b)


def _alege(a: list, b: list) -> list:
    """Din două variante ale aceluiași formular: cea mai scurtă, dacă ce are cealaltă în plus e un total (volumul ei e
    suma celorlalte); altfel cea mai lungă (o tranzacție pierdută la citire nu se ghicește înapoi)."""
    scurta, lunga = sorted((a, b), key=len)
    plus = _volume(lunga) - _volume(scurta)
    if plus and all(abs(v - sum(x["volum"] or 0 for x in scurta if x["fel"] == f)) < 0.5 for (f, v) in plus):
        return scurta
    return lunga


_T = lambda fel, pret, volum, zi: {"fel": fel, "pret": pret, "volum": float(volum), "moneda": "RON", "zi": zi}
# Formularele scanate, citite pe imagine (OCR-ul Windows, verificat pe pagină de agent), pe adresa PDF-ului în română:
# `--citeste` nu le poate citi (fără text), deci le ia de aici, ca să nu se piardă la recitire.
CITITE_PE_IMAGINE = {
    # fișa SFG, 4.12.2026: Wellkept Group (în strânsă legătură cu conducerea), 7.04.2026; p. 2: 20 + 8.034 + 3.500 =
    # 11.554 acțiuni, media 37,0602 (aceeași în formular)
    "https://bvb.ro/infocont/infocont26/SFG_20260415133410_Raport-Curent-SFG-18-2026-RO.pdf": [
        _T("cumpărare", 36.8, 20, "2026-04-07"), _T("cumpărare", 37.0, 8034, "2026-04-07"),
        _T("cumpărare", 37.2, 3500, "2026-04-07")],
    # p. 2: Wellkept, 21.04.2026, rândurile pe prețuri (suma lor, 451.596; formularul scrie la total 452.596, dar media
    # lui, 38,6945, iese la rotunjire numai din rânduri); p. 3: directorul general vinde 53.242 la 38,70, aceeași zi
    "https://bvb.ro/infocont/infocont26/SFG_20260424095026_Raport-Curent-SFG-21-2026-RO.pdf": [
        _T("cumpărare", 38.3, 694, "2026-04-21"), _T("cumpărare", 38.4, 4509, "2026-04-21"),
        _T("cumpărare", 38.5, 3500, "2026-04-21"), _T("cumpărare", 38.6, 1314, "2026-04-21"),
        _T("cumpărare", 38.7, 441579, "2026-04-21"), _T("vânzare", 38.7, 53242, "2026-04-21")],
    # fișa AROBS, 4.12.2026: Aurelian Deaconu, director executiv; p. 2: 1.399.753 la 0,68 lei. Formularul scrie „26 Martie
    # 2023”, dar notificarea e din 30.03.2026, iar pe 26.03.2026 s-au tranzacționat 1.483.114 acțiuni la ~0,68 (în
    # martie 2023, prețul era ~0,97): ziua e 26.03.2026
    "https://bvb.ro/infocont/infocont26/AROBS_20260330164239_AROBS-Raport-curent-15-2026-RO.pdf": [
        _T("vânzare", 0.68, 1399753, "2026-03-26")],
    # p. 2–4: Deaconu, 2.600.000 la 0,72 (15.10.2026), 1.000.000 la 0,73 și 400.000 la 0,72 (19.10.2026), pe XBSE
    "https://bvb.ro/infocont/infocont26/AROBS_20261019174926_AROBS-Raport-curent-60-2026-RO.pdf": [
        _T("vânzare", 0.72, 2600000, "2026-10-15"), _T("vânzare", 0.73, 1000000, "2026-10-19"),
        _T("vânzare", 0.72, 400000, "2026-10-19")],
    # transferuri gratuite din planurile de acțiuni („TRANSFER ACȚIUNI «STOCK OPTION PLAN»”, „0 lei; transferate cu titlu
    # gratuit”), citite din OCR (natura și data; volumele nu contează): nu intră
    "https://bvb.ro/infocont/infocont26/AROBS_20260417113607_AROBS-Raport-curent-19-2026-RO.pdf": [
        {"fel": "nu intră", "pret": 0.0, "volum": None, "moneda": "RON", "zi": "2026-04-15"}],
    "https://bvb.ro/infocont/infocont26/AROBS_20260703120546_AROBS-Raport-curent-33-2026-RO.pdf": [
        {"fel": "nu intră", "pret": 0.0, "volum": None, "moneda": "RON", "zi": "2026-06-30"}] * 2,
    "https://bvb.ro/infocont/infocont26/AROBS_20261016113938_AROBS-Raport-curent-58-2026-RO.pdf": [
        {"fel": "nu intră", "pret": 0.0, "volum": None, "moneda": "RON", "zi": "2026-10-14"}] * 5,
    # fișa IMP, 5.12.2026: 12 formulare scanate, OCR-ul Windows, trei verificate pe imagine (Iaciu 17.12.2025, Swiss
    # Capital 14.04 și 25.11.2026). Formularul scrie „Volumul total al tranzacției” fără unitate; **volumul e în acțiuni**
    # peste tot: Iaciu, 122.435 (volumul zilei, 155.309); FIA Active Invest scrie „6000 acțiuni”; la Swiss Capital, numai
    # formularul inițial din 21.09.2026 are „47.241,00”, cu zecimale de bani (13.050 × 3,62 = 47.241 lei), iar erata din
    # aceeași zi îl înlocuiește cu „13,050”: celelalte, numere întregi, ca erata. 25.11.2026: 215.000 la 3,72, peste
    # volumul zilei (12.912), deci o tranzacție negociată direct. Dacă volumele Swiss Capital ar fi în lei, netul ar fi
    # +869.154 în loc de +1.701.434 lei: tot cumpărări (un document de lucru privat, nota la rândul 32).
    # Gheorghe Iaciu, acționarul majoritar (unitatea: acțiuni, verificat pe imagine)
    "https://bvb.ro/infocont/infocont25/IMP_20251218121024_2025-12-18-Raport-curent-operatiuni-Iaciu-Gheorghe.pdf": [
        _T("cumpărare", 4.3641, 122435, "2025-12-17")],
    # Swiss Capital SA, legată de Sorin Apostol (consiliul de administrație); unitatea: acțiuni (verificat pe imagine)
    "https://bvb.ro/infocont/infocont26/IMP_20260416160102_2026-04-16-Raport-curent-operatiuni-Swiss-Capital-SA.pdf": [
        _T("cumpărare", 4.279805, 25498, "2026-04-14")],
    # unitatea: acțiuni (număr întreg; volumul zilei, 563.725)
    "https://bvb.ro/infocont/infocont26/IMP_20260708143217_2026-07-08-Raport-curent-operatiuni-Swiss-Capital-SA.pdf": [
        _T("cumpărare", 4.0, 42718, "2026-07-07")],
    # FIA Active Invest (SAI Swiss Capital), vânzare; unitatea: acțiuni („6500”; la 4,20, peste prețurile zilei, 4,00–4,05)
    "https://bvb.ro/infocont/infocont26/IMP_20260713144949_2026-07-13-Raport-curent-operatiuni-FIA-ACTIVE.pdf": [
        _T("vânzare", 4.2, 6500, "2026-07-01")],
    # formularul inițial, „47.241,00”: suma în lei; înlocuit de erata din aceeași zi, deci nu intră
    "https://bvb.ro/infocont/infocont26/IMP_20260921114228_2026-09-21-Raport-curent-operatiuni-Swiss-Capital-SA.pdf": [
        {"fel": "nu intră", "pret": 3.62, "volum": None, "moneda": "RON", "zi": "2026-09-18"}],
    # erata: unitatea, acțiuni (13.050 × 3,62 = 47.241, suma formularului inițial)
    "https://bvb.ro/infocont/infocont26/IMP_20260921141250_2026-09-21-Raport-curent-operatiuni-Swiss-Capital-SA-erata.pdf": [
        _T("cumpărare", 3.62, 13050, "2026-09-18")],
    # unitatea: acțiuni (număr întreg, ca erata; volumul zilei, 4.818)
    "https://bvb.ro/infocont/infocont26/IMP_20260924153238_2026-09-24-Raport-curent-operatiuni-Swiss-Capital-SA.pdf": [
        _T("cumpărare", 3.63, 2220, "2026-09-23")],
    # unitatea: acțiuni (volumul zilei, 7.137)
    "https://bvb.ro/infocont/infocont26/IMP_20260930151313_2026-09-30-Raport-curent-operatiuni-Swiss-Capital-SA.pdf": [
        _T("cumpărare", 3.63, 772, "2026-09-29")],
    # unitatea: acțiuni (volumul zilei, 11.402)
    "https://bvb.ro/infocont/infocont26/IMP_20261015143441_2026-10-15-Raport-curent-operatiuni-Swiss-Capital-SA.pdf": [
        _T("cumpărare", 3.66, 462, "2026-10-14")],
    # FIA Active Invest, vânzare; unitatea scrisă în formular: „6000 acțiuni”
    "https://bvb.ro/infocont/infocont26/IMP_20261016102928_2026-10-16-Raport-curent-operatiuni-FIA-ACTIVE.pdf": [
        _T("vânzare", 3.68, 6000, "2026-10-15")],
    # unitatea: acțiuni (volumul zilei, 123.724)
    "https://bvb.ro/infocont/infocont26/IMP_20261016121841_2026-10-16-Raport-curent-operatiuni-Swiss-Capital-SA.pdf": [
        _T("cumpărare", 3.66, 10000, "2026-10-15")],
    # unitatea: acțiuni (verificat pe imagine); peste volumul zilei pe piața obișnuită (12.912): negociată direct
    "https://bvb.ro/infocont/infocont26/IMP_20261126101224_2026-11-26-Raport-curent-operatiuni-Swiss-Capital-SA.pdf": [
        _T("cumpărare", 3.72, 215000, "2026-11-25")],
}


def din_notificare(simbol: str, n: dict, dosar: Path = PDF, aproape=None) -> tuple[list[dict], str]:
    """(tranzacțiile notificării, motivul când nu iese nimic): reunite pe PDF-urile ei, câte o listă pe PDF. Două liste
    cu aceleași volume pe același fel (una cuprinsă în cealaltă) sunt același formular, în română și în engleză, sau
    raportul și anexa (`_aceeasi`): rămâne una. `aproape`: verificarea prețului față de piață (`aproape_de_piata`).
    Un formular din `CITITE_PE_IMAGINE` se ia de acolo."""
    pe_imagine = next((CITITE_PE_IMAGINE[leg] for leg in n["pdf"] if leg in CITITE_PE_IMAGINE), None)
    if pe_imagine is not None:
        return [dict(x) for x in pe_imagine], ""
    liste, motive, partial = [], [], []
    zi_pub = _zi_ora(n["zi"]).date()
    for leg in n["pdf"]:
        c = cale_pdf(simbol, leg, dosar)
        if not c.exists():
            motive.append("PDF nedescărcat")
            continue
        try:
            tt, m = tranzactii(text_pdf(c), aproape, zi_pub)
        except Exception as ex:                    # un PDF stricat nu oprește restul
            tt, m = [], f"PDF necitit ({type(ex).__name__})"
        if tt and m:                       # citit numai în parte: o bucată necitită ar strica netul
            partial.append(m)
            continue
        if m:
            motive.append(m)
        if not tt:
            continue
        k = next((i for i, l in enumerate(liste) if _aceeasi(l, tt)), None)
        if k is None:
            liste.append(tt)
        else:
            liste[k] = _alege(liste[k], tt)
    rez = fara_total_notificare([dict(x) for l in liste for x in l])
    if rez:
        return rez, ""
    if partial:
        return [], "citită numai în parte (" + "; ".join(sorted(set(partial))) + ")"
    scanat = [m for m in motive if "scanat" in m or "eticheta" in m]
    return [], "; ".join(sorted(set(motive))) if not scanat or len(scanat) < len(motive) else "formular scanat sau fără etichete"


def citeste(firme: dict, dosar: Path = PDF) -> dict:
    """Pe fiecare notificare, "tranzactii" și "motiv" (gol când s-a citit); o erată („Erata”, „modificare” în titlu)
    înlocuiește notificarea dinaintea ei a aceleiași firme cu cel puțin o tranzacție de același fel și volum
    („inlocuita”: ziua eratei), ca tranzacția să nu se numere de două ori."""
    for s, x in firme.items():
        nn = x["notificari"]
        aproape = aproape_de_piata(s)
        for n in nn:
            n["tranzactii"], n["motiv"] = din_notificare(s, n, dosar, aproape)
            n.pop("inlocuita", None)
        vechi_intai = sorted(nn, key=lambda n: _zi_ora(n["zi"]))
        for i, n in enumerate(vechi_intai):
            if not ERATA.search(n["titlu"]) or not n["tranzactii"]:
                continue
            ale = {(t["fel"], t["volum"]) for t in n["tranzactii"]}
            inainte = next((m for m in reversed(vechi_intai[:i]) if "inlocuita" not in m
                            and ale & {(t["fel"], t["volum"]) for t in m["tranzactii"]}), None)
            if inainte is not None:
                inainte["inlocuita"] = n["zi"]
    return firme


def _zi_ora(s: str):
    from datetime import datetime
    return datetime.strptime(s, "%d.%m.%Y %H:%M:%S")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--lista"]:
        rez, erori = lista(argv[1:] or None)
        vechi = json.loads(NOTIFICARI.read_text(encoding="utf-8")) if NOTIFICARI.exists() else {"firme": {}}
        vechi.setdefault("firme", {}).update({s: {"notificari": nn} for s, nn in rez.items()})
        NOTIFICARI.write_text(json.dumps(vechi, ensure_ascii=False, indent=1), encoding="utf-8")
        for s, nn in sorted(rez.items()):
            print(f"{s}: {len(nn)}{' (plin: pot fi mai multe)' if len(nn) >= PLIN else ''}")
        print(f"total {sum(len(n) for n in rez.values())}; erori: {erori or 'niciuna'}")
        return 1 if erori else 0
    if argv[:1] == ["--descarca"]:
        noi, erori = descarca_pdf(json.loads(NOTIFICARI.read_text(encoding="utf-8"))["firme"])
        print(f"PDF-uri noi: {noi}; erori: {len(erori)}")
        print("\n".join(erori[:20]))
        return 1 if erori else 0
    if argv[:1] == ["--citeste"]:
        toate = json.loads(NOTIFICARI.read_text(encoding="utf-8"))
        citeste(toate["firme"])
        NOTIFICARI.write_text(json.dumps(toate, ensure_ascii=False, indent=1), encoding="utf-8")
        nn = [n for x in toate["firme"].values() for n in x["notificari"]]
        print(f"notificări: {len(nn)}; citite: {sum(1 for n in nn if n['tranzactii'])}; "
              f"înlocuite de erate: {sum(1 for n in nn if 'inlocuita' in n)}")
        import collections
        for m, k in collections.Counter(n["motiv"] for n in nn if not n["tranzactii"]).most_common():
            print(f"  necitite, {m}: {k}")
        return 0
    print("py -m mymoneylab.conducerea --lista [SIMBOL ...] | --descarca | --citeste")
    return 2


if __name__ == "__main__":
    sys.exit(main())
