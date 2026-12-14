"""Fișa unei acțiuni (pasul 3 al planului v2, prima etapă: TGN, alegerea autorului din 12.11.2026).

**Ce înseamnă.** Într-un singur loc, despre o acțiune: cum a mers prețul, ce ai cumpărat și cât te-a costat, de la ce
preț de vânzare ieși pe zero după toate costurile, ce dividende a dat, și trei cifre despre firmă (P/E-ul, averea netă,
gradul de îndatorare), fiecare cu ziua de la care se știe și cu sursa ei.

**Fără formule proprii de cost sau de fundamentale**; fișa doar adună:
  - prețurile: `istoric_actiuni` (zilele din API, închiderea ajustată pentru acțiunile gratuite și split-uri, fără
    dividende), plus ultimul preț de azi din portofoliu, când API-ul îl dă (`portofoliu.preturi_azi`);
  - cumpărarea: execuțiile din API (`Activity`: ziua, cantitatea, prețul, suma plătită) și costul refăcut cu
    `costuri.cumparare` pe profilul „Acțiuni BVB” (comisionul 0,38% + 0,3 euro la cursul BNR, taxa ASF 0,06%), pe
    ambele reguli ale cursului (`curs_bnr.REGULI`, datoria 4 deschisă); diferența față de API, la ban;
  - break-even-ul: formula din `costuri.break_even`, S = (plătit + fixul vânzării) / (cantitatea × (1 − comisionul)),
    cu suma plătită din API în locul celei refăcute (aceeași la ban, când costul se potrivește) și fixul la cursul BNR
    cel mai nou; rotunjit în sus la pasul platformei (0,0001); impozitul nu-l mută (la zero câștig, impozitul e zero);
  - vânzarea la ultimul preț: `costuri.profit`, apoi impozitul pe câștig cu regula din `impozit_actiuni` (cota după
    vechimea lotului: sub un an, cota mare; costul fiscal = suma plătită, cu comisioanele);
  - P/E-ul pe 12 luni: capitalizarea (prețul × numărul de acțiuni din buletinul BVB, `numar_actiuni.la`) / profitul pe
    ultimele 12 luni știut la acea zi (`profit_12_luni.la`); la sfârșitul fiecărui an și azi;
  - gradul de îndatorare: `fundamentale_mf.grad_indatorare` pe cifrele anuale publicate (`publicare.ziua`);
  - dividendele: `dividende_bvb` (brutul pe acțiune, data ex), cota impozitului din anul plății (`IMPOZIT`) și
    randamentul brut la închiderea din ziua dinaintea datei ex.

**P/E FWD** (din profitul bugetat pe anul care vine) nu are sursă citită automat: rămâne gol, cu motivul,
până decide autorul calea (`docs/Actiuni-ETF.md`, „Ce nu se știe încă”, 9).

**Ce nu acoperă:** profitul companiei singure, nu al grupului; trimestrele I și III; zilele de după ultima descărcare
a istoricului (până se adaugă rândul zilei pe acțiuni în descărcarea de seară), afară de prețul de azi din API.

`py -m mymoneylab.fisa_actiune SIMBOL`: fișa în text, cu portofoliul autorului (cantitățile și cifrele ordinului).
"""
import sys
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from decimal import Decimal

from mymoneylab import (bugete, costuri, curs_bnr, dividende_bvb, fundamentale_mf, impozit_actiuni, istoric_actiuni,
                        numar_actiuni, profit_12_luni, publicare, trimestre, univers)

PROFIL = "actiuni_bvb"
BAN = Decimal("0.01")

# Formulele fișei, în cuvinte: pagina le arată sub fișă, manualul le citește de aici (`manual.formula`), ca să nu
# poată spune altceva decât codul de mai jos.
LEGENDA = (
    "Prețul pe grafic = închiderea fiecărei zile de bursă, ajustată pentru acțiunile gratuite și split-uri (fără "
    "dividende), din istoricul zilnic al contului brokerului; ultimul punct, prețul de azi din cont, când e mai nou.",
    "Costul refăcut = cantitatea × prețul + comisionul (0,38% din valoare) + fixul (0,3 euro × cursul BNR) + taxa ASF "
    "(0,06%), din grila brokerului (Anexa 3A); fixul se ia o dată pe ordin, deci un ordin executat în bucăți îl are numai pe prima (bucățile, legate de ordin prin jurnalul ordinelor); se face pe amândouă cursurile, al zilei și al zilei dinainte, fiindcă "
    "grila nu spune pe care îl ia. Diferența = refăcut − plătit din cont, la ban.",
    "Break-even = (plătit + fixul vânzării, 0,3 euro × cursul BNR cel mai nou) / (cantitatea × (1 − comisionul "
    "vânzării, 0,38%)), rotunjit în sus la pasul de preț 0,0001: cel mai mic preț de vânzare la care primești înapoi "
    "tot ce ai plătit. Impozitul nu-l mută: la câștig zero, impozitul e zero.",
    "Vânzarea acum: încasezi = cantitatea × ultimul preț − comisionul − fixul; câștigul = încasezi − plătit; impozitul = "
    "câștigul × cota (3% pentru acțiunile ținute cel puțin un an, 6% sub un an, din 2026; pe pierdere, zero); rămâne "
    "net = câștigul − impozitul.",
    "P/E la sfârșitul anului = capitalizarea / profitul pe ultimele 12 luni știut în acea zi; capitalizarea = prețul × numărul "
    "de acțiuni (buletinul BVB); profitul pe 12 luni = profitul anului trecut + semestrul I de anul acesta − semestrul "
    "I de anul trecut, din formularele depuse la Ministerul Finanțelor, numai de la ziua publicării lor.",
    "Gradul de îndatorare = datoriile (pe sub un an + pe peste un an) / averea netă (capitalurile proprii), din "
    "raportul anual, de la ziua publicării lui.",
    "Randamentul dividendului = dividendul brut pe acțiune / prețul de închidere din ziua de bursă dinaintea datei ex; "
    "pe cont intră brutul − impozitul (cota anului plății) − comisionul depozitarului (1%).",
)


@dataclass(frozen=True)
class Pret:
    zi: date
    pret: Decimal
    sursa: str                                  # „istoricul BVB” sau „API, azi la HH:MM”


@dataclass(frozen=True)
class Executie:
    zi: date
    cantitate: int
    pret: Decimal
    suma: Decimal                               # plătită, cu comisioanele, din API
    comision: Decimal                           # comisionul cu fixul, din API
    ora: datetime | None = None
    continuare: bool = False                    # a doua (a treia…) execuție a aceluiași ordin: fără fix


@dataclass(frozen=True)
class CostRefacut:
    regula: str                                 # curs_bnr.IN_ZIUA sau ZIUA_PRECEDENTA
    curs: object                                # curs_bnr.Curs
    ordin: costuri.Ordin

    def diferenta(self, e: Executie) -> Decimal:
        return self.ordin.total.quantize(BAN) - e.suma


@dataclass(frozen=True)
class Pozitie:
    cantitate: int
    executii: tuple                             # (Executie, …)
    refacute: tuple                             # pe fiecare execuție: (CostRefacut pe fiecare regulă, …)
    platit: Decimal                             # Σ suma din API
    curs_vanzare: object                        # curs_bnr.Curs, cel mai nou, pentru fixul vânzării
    break_even: Decimal
    vanzare: costuri.Ordin | None               # vânzarea la ultimul preț
    castig_fiscal: Decimal | None               # primit după costurile vânzării − plătit
    cota: Decimal | None
    impozit: Decimal | None
    net: Decimal | None                         # după impozit


@dataclass(frozen=True)
class Per:
    zi: date
    pret: Pret | None
    actiuni: Decimal | None                     # numărul de acțiuni
    profit: tuple | None                        # (sfârșitul perioadei, profitul, „anual A”/„semestrial A”)
    valoare: Decimal | None

    @property
    def capitalizare(self) -> Decimal | None:
        return None if self.pret is None or self.actiuni is None else self.pret.pret * self.actiuni


@dataclass(frozen=True)
class An:
    an: int
    profit: Decimal
    capitaluri: Decimal
    datorii_scurt: Decimal | None
    datorii_lung: Decimal | None
    grad: Decimal | None
    publicat: date
    pdf: str
    grup: str = ""                              # gol: compania singură (formularul MF); altfel cum s-a luat grupul
    datorii_din: str = ""                       # datoriile, din formularul anului următor (adresa), unde lipseau


@dataclass(frozen=True)
class Dividend:
    data_ex: date
    an: int | None
    brut: Decimal
    cota: Decimal | None
    inchidere_inainte: Decimal | None           # neajustată, în ziua de bursă dinaintea datei ex
    randament: Decimal | None                   # brut / închiderea dinainte
    pe_azi: Decimal | None = None               # brut pe acțiunea de azi: brut × factorul acțiunilor gratuite și
                                                # split-urilor de după (închiderea ajustată / neajustată din ziua
                                                # dinainte, față de ultima zi); None fără ziua dinainte


@dataclass(frozen=True)
class Fisa:
    simbol: str
    nume: str
    zile: tuple                                 # istoric_actiuni.Zi
    ultimul: Pret | None
    pozitie: Pozitie | None
    per_azi: Per
    per_ani: tuple                              # Per la 31.12 (ultima zi de bursă) a fiecărui an
    ani: tuple                                  # An, de la cel mai vechi
    dividende: tuple                            # Dividend, de la cel mai vechi
    lipsuri: tuple = field(default=())
    profil: object = None                       # costuri.Profil al simbolului (`univers.profil`)
    forecast: tuple = ()                       # (ziua scrierii, {eveniment: {regula: p}}, detaliile regulii) sau ()
    trimestre: tuple = ()                      # (trimestrele, baza, nota, față de anul trecut) din `trimestre.pe_fisa`, sau ()
    buget: object = None                       # `bugete.pe_fisa`: Realizare, textul „nu publică buget” sau None


def ultimul_pret(zile, azi_api: dict | None) -> Pret | None:
    """Prețul cel mai nou: al zilei din API (`portofoliu.preturi_azi`: {"pret", "zi"}, sau {"pret", "ora"} în
    citirile de dinainte de 18.11.2026), dacă e mai nou decât istoricul; altfel ultima închidere din istoric."""
    from mymoneylab.portofoliu import ziua_si_ora
    ist = next((z for z in reversed(zile) if z.inchidere), None)
    if azi_api:
        zi, ora = ziua_si_ora(azi_api)
        if ist is None or zi > ist.data:
            cand = f"{zi:%d.%m.%Y}" + (f" {ora:%H:%M}" if ora else ", ultima tranzacție a zilei")
            return Pret(zi, Decimal(azi_api["pret"]), f"API brokerului, {cand}")
    return Pret(ist.data, ist.inchidere, "istoricul BVB, închiderea") if ist else None


def executii(operatii: list, simbol: str) -> tuple:
    """Cumpărările simbolului din execuțiile API-ului (`portofoliu.din_api`, „operatii”), de la cea mai veche."""
    rez = [Executie(datetime.fromisoformat(o["ora"]).date(), int(o["cantitate"]), Decimal(o["net"] or o["pret"]),
                    Decimal(o["suma"]), Decimal(o["comision"]), datetime.fromisoformat(o["ora"]))
           for o in operatii if o["simbol"] == simbol and o["sens"] == "cumparare"]
    return tuple(sorted(rez, key=lambda e: (e.zi, e.ora or datetime.min)))


def acelasi_ordin(ex: tuple, ordine: dict, simbol: str) -> tuple:
    """Execuțiile, cu `continuare` pusă pe a doua (a treia…) execuție a aceluiași ordin. Comisionul fix se ia o dată
    pe ordin (Anexa 3A, p. 1; probat pe cont pe FP, 9.11.2026: a doua execuție are comisionul cu exact fixul mai mic,
    `docs/Actiuni-ETF.md`, „Ce nu se știe încă”, 6). Execuțiile nu poartă numărul ordinului, deci legătura e: aceeași
    zi, același preț, iar cantitățile adunate = cantitatea unui singur ordin de cumpărare al simbolului din jurnalul
    ordinelor (`jurnal.citeste`, ziua ordinului cel mult ziua execuției). Fără un asemenea ordin, fiecare execuție
    rămâne cu fixul ei."""
    grupe = {}
    for i, e in enumerate(ex):
        grupe.setdefault((e.zi, e.pret), []).append(i)
    rez = list(ex)
    for (zi_, pret), ii in grupe.items():
        if len(ii) < 2:
            continue
        total = sum(ex[i].cantitate for i in ii)
        if any(o.get("Symbol") == simbol and o.get("OpType") == "Buy" and int(o.get("Quantity") or 0) == total
               and o.get("Price") is not None and Decimal(str(o["Price"])) == pret
               and datetime.fromisoformat(str(o["Date"])[:19]).date() <= zi_ for o in ordine.values()):
            for i in ii[1:]:
                rez[i] = replace(ex[i], continuare=True)
    return tuple(rez)


def _fara_fix(o: costuri.Ordin, continuare: bool) -> costuri.Ordin:
    return replace(o, fix=Decimal(0), total=o.total - o.fix) if continuare else o


def _refacut(e, cursuri, profil) -> tuple:
    """Costul execuției refăcut pe fiecare regulă de curs al cărei curs e publicat. O execuție de azi n-are încă
    cursul zilei (BNR îl dă după-amiaza, iar fișierul se descarcă de mână): regula aceea se sare, nu oprește tot
    rândul (16.11.2026, TVBETETF cumpărat dimineața: rândul primei pagini, tot „—”). Niciuna: eroarea cursului."""
    rez, eroare = [], None
    for r in curs_bnr.REGULI:
        try:
            c = cursuri.curs("EUR", e.zi, r)
        except ValueError as ex:
            eroare = ex
            continue
        rez.append(CostRefacut(r, c, _fara_fix(costuri.cumparare(profil, e.cantitate, e.pret, curs=c.valoare),
                                               e.continuare)))
    if not rez:
        raise eroare
    return tuple(rez)


def pozitie(cantitate: int, ex: tuple, ultimul: Pret | None, cursuri, azi: date, profil=None) -> Pozitie | None:
    """Costul refăcut, break-even-ul și vânzarea la ultimul preț, pe cantitatea ținută. Cu mai multe execuții, prețul
    break-even-ului e prețul mediu ponderat (costul fiecărei execuții intră întreg în suma plătită)."""
    if not ex or cantitate <= 0:
        return None
    profil = profil or costuri.incarca_profiluri()[PROFIL]
    refacute = tuple(_refacut(e, cursuri, profil) for e in ex)
    platit = sum((e.suma for e in ex), Decimal(0))
    cv = cursuri.curs("EUR", min(azi, max(cursuri.zile)), curs_bnr.IN_ZIUA)
    rata = profil.rata(False)
    be = ((platit + profil.fix_eur * cv.valoare) / (cantitate * (1 - rata))).quantize(costuri.PAS_PRET,
                                                                                     rounding="ROUND_CEILING")
    vanz = castig = cota = imp = net = None
    if ultimul is not None:
        vanz, castig, cota, imp, net = vanzarea(profil, cantitate, platit, ex[0].zi, cv, ultimul.pret,
                                                max(azi, ultimul.zi), azi)
    return Pozitie(cantitate, ex, refacute, platit, cv, be, vanz, castig, cota, imp, net)


def vanzarea(profil, cantitate: int, platit: Decimal, prima_zi: date, cv, pret: Decimal, zi_cotei: date,
             azi: date) -> tuple:
    """(vânzarea, câștigul, cota, impozitul, netul) dacă vinzi `cantitate` la `pret`: comisionul și fixul vânzării
    (la cursul `cv`), câștigul = încasarea − plătit, impozitul pe câștig cu cota după vechimea primei cumpărări (cotele
    anului `zi_cotei`); pe pierdere, zero. Aceeași pe fișă și pe prima pagină (`prima_pagina`)."""
    vanz = costuri.vanzare(profil, cantitate, pret, curs=cv.valoare)
    castig = vanz.total - platit
    mica, mare = impozit_actiuni.cote(zi_cotei)
    cota = mica if (azi - prima_zi).days >= impozit_actiuni.ZILE_AN else mare
    imp = (castig * cota).quantize(BAN, rounding="ROUND_HALF_UP") if castig > 0 else Decimal(0)
    return vanz, castig, cota, imp, castig - imp


def per_la(zi: date, pret: Pret | None, zile, numere, cifre, zile_pub, fisiere, sem, zile_sem, simbol) -> Per:
    q = numar_actiuni.la(numere, simbol, zi, list(zile)) if pret else None
    profit = profit_12_luni.la(cifre, zile_pub, fisiere, sem, zile_sem, simbol, zi)
    cap = None if pret is None or q is None else pret.pret * q
    return Per(zi, pret, q, profit, profit_12_luni.per(cap, profit and profit[1]))


def ani(cifre: dict, zile_pub: dict, fisiere: dict, surse: dict, simbol: str) -> tuple:
    rez = []
    for (s, a), c in sorted(cifre.items()):
        if s != simbol:
            continue
        pdf, grup = surse.get((s, a), ("", ""))
        rez.append(An(a, c.profit, c.capitaluri, c.datorii_scurt, c.datorii_lung,
                      fundamentale_mf.grad_indatorare(c), publicare.ziua(zile_pub, simbol, a, fisiere), pdf, grup,
                      getattr(c, "datorii_din", None) or ""))
    return tuple(rez)


def dividende(plati: list, zile) -> tuple:
    """Dividendele, de la cel mai vechi, cu prețul din ziua de bursă dinaintea datei ex și suma pe acțiunea de azi.
    `pe_azi`: TGN 2022, 14,82 lei pe acțiunea de atunci = 0,93 lei pe cea de azi (o acțiune veche, 16 noi, în 2023);
    până pe 22.11.2026 coloana „brut pe cele N ale tale” înmulțea suma veche cu acțiunile de azi (verificarea
    cifrelor firmei, un document de lucru privat)."""
    rez = []
    ult = next((z for z in reversed(zile) if z.inchidere and z.inchidere_ajustata), None)
    f_azi = ult.inchidere_ajustata / ult.inchidere if ult else None
    for p in sorted(plati, key=lambda p: p.data_ex):
        inainte = next((z for z in reversed(zile) if z.data < p.data_ex and z.inchidere), None)
        # ziua dinainte trebuie să fie chiar ziua de bursă dinaintea datei ex, nu una veche
        if inainte is not None and (p.data_ex - inainte.data).days > 7:
            inainte = None
        c = inainte and inainte.inchidere
        f_ex = inainte.inchidere_ajustata / c if c and inainte.inchidere_ajustata else None
        rez.append(Dividend(p.data_ex, p.an, p.dividend, dividende_bvb.IMPOZIT.get(p.data_ex.year), c,
                            p.dividend / c if c else None, p.dividend * f_ex / f_azi if f_ex and f_azi else None))
    return tuple(rez)


def surse_pdf() -> dict:
    """(simbol, an) → (adresa documentului, baza): formularul MF (compania singură, baza goală) sau, la companiile-mamă
    străine (DIGI, PE, `fundamentale_grupuri`), raportul anual al grupului, în euro trecut în lei. Până pe 22.11.2026
    PE avea legătura goală și eticheta „compania singură, formularul MF” (verificarea cifrelor firmei)."""
    import json
    from mymoneylab import fundamentale_grupuri
    d = json.loads(fundamentale_mf.FISIER.read_text(encoding="utf-8"))
    rez = {(x["simbol"], x["an"]): (x["pdf"], "") for x in d["cifre"]}
    g = json.loads(fundamentale_grupuri.FISIER.read_text(encoding="utf-8"))
    for x in g["cifre"]:
        rez[(x["simbol"], x["an"])] = (x["pdf"], f"grupul, partea acționarilor companiei-mamă, din raportul anual "
                                                 f"(în euro, × {x['curs_eur'].replace('.', ',')} lei, cursul BNR din "
                                                 f"{date.fromisoformat(x['curs_publicat']):%d.%m.%Y})")
    return rez


def profil_cost(simbol: str) -> str:
    """Cheia profilului de cost al simbolului, din universul v2 (`univers.profil`: TVBETETF, celelalte ETF-uri,
    acțiunile); un simbol din afara universului, ca acțiune."""
    t = next((t for t in univers.incarca() if t.simbol == simbol), None)
    return univers.profil(t) if t else PROFIL


def forecast(simbol: str, jurnal=None, detalii=None) -> tuple:
    """Ultima scriere din jurnalul forecasturilor care are titlul: (ziua, {eveniment: {regula: p}}, detaliile regulii
    „ponderi egale” sau None); () dacă titlul n-a fost încă cumpărabil la nicio scriere."""
    from mymoneylab import jurnal_forecast as jp
    rr = [x for x in (jp.citeste() if jurnal is None else jurnal)
          if x.simbol == simbol and x.eveniment in jp.EVENIMENTE]      # P9 (rezultatele) are rândurile lui
    if not rr:
        return ()
    zi_ = max(x.scris for x in rr)
    pe_ev = {}
    for x in rr:
        if x.scris == zi_:
            pe_ev.setdefault(x.eveniment, {})[x.regula] = Decimal(x.p)
    det = next((x for x in (jp.citeste_detalii() if detalii is None else detalii)
                if x["simbol"] == simbol and x["scris"] == zi_ and x["regula"] == jp.REGULA), None)
    return date.fromisoformat(zi_), pe_ev, det


def construieste(simbol: str, d: dict | None = None, azi: date | None = None) -> Fisa:
    """Fișa pe datele de pe disc; `d`: portofoliul (`portofoliu.incarca_complet()`), pentru poziție și prețul de azi."""
    from mymoneylab import exercitiu_valoare_actiuni as ev
    azi = azi or date.today()
    simbol = simbol.upper()
    d = d or {}
    try:
        zile = tuple(istoric_actiuni.citeste(simbol))
    except FileNotFoundError:
        zile = ()
    if not zile:
        raise ValueError(f"{simbol} nu are istoric la BVB; alege un simbol din tabelul paginii BVB")   # B73
    ultimul = ultimul_pret(zile, d.get("preturi", {}).get(simbol))
    cant = sum(int(h["quantity"]) for h in d.get("holdings", ()) if h["symbol"] == simbol)
    poz = None
    lipsuri = []
    profil = costuri.incarca_profiluri()[profil_cost(simbol)]
    ex = executii(d.get("operatii", ()), simbol)
    if ex:
        from mymoneylab import jurnal
        ex = acelasi_ordin(ex, jurnal.citeste()[0], simbol)
    if cant:
        if sum(e.cantitate for e in ex) != cant:
            lipsuri.append(f"execuțiile din API dau {sum(e.cantitate for e in ex)} acțiuni, contul ține {cant}: "
                           "costul nu se reface")
        else:
            poz = pozitie(cant, ex, ultimul, curs_bnr.incarca(), azi, profil)
    cifre, zile_pub, fisiere = ev.incarca_cifre(), publicare.incarca(), publicare.fisiere_citite()
    sem, zile_sem = profit_12_luni.incarca()
    numere = numar_actiuni.incarca()
    args = (zile, numere, cifre, zile_pub, fisiere, sem, zile_sem, simbol)
    per_azi = per_la(max(azi, ultimul.zi) if ultimul else azi, ultimul, *args)
    per_ani = []
    for a in range(zile[0].data.year, (ultimul.zi if ultimul else zile[-1].data).year):
        z = next((x for x in reversed(zile) if x.data.year == a and x.inchidere), None)
        if z is not None:
            per_ani.append(per_la(z.data, Pret(z.data, z.inchidere, "istoricul BVB, închiderea"), *args))
    plati = dividende_bvb.incarca().get(simbol, [])
    pe_ani = ani(cifre, zile_pub, fisiere, surse_pdf(), simbol)
    return Fisa(simbol, d.get("nume", {}).get(simbol, ""), zile, ultimul, poz, per_azi, tuple(per_ani),
                pe_ani, dividende(plati, zile), lipsuri=tuple(lipsuri),
                profil=profil, forecast=forecast(simbol), trimestre=trimestre.pe_fisa(simbol),
                buget=bugete.pe_fisa(simbol, pe_ani, azi))


def _n(x, z=2, semn=False) -> str:
    from mymoneylab.raport import _n as n
    return n(x, z, semn)


def text(f: Fisa) -> list:
    r = [f"{f.simbol} {f.nume}".strip()]
    if f.ultimul:
        r.append(f"ultimul preț: {_n(f.ultimul.pret, 4)} lei, {f.ultimul.zi:%d.%m.%Y} ({f.ultimul.sursa})")
    p = f.pozitie
    if p:
        r.append(f"ții {p.cantitate} acțiuni; plătit {_n(p.platit)} lei; break-even {_n(p.break_even, 4)}")
        for e, rf in zip(p.executii, p.refacute):
            r.append(f"  {e.zi:%d.%m.%Y}: {e.cantitate} × {_n(e.pret, 4)} = API {_n(e.suma)}, comision {_n(e.comision)}; "
                     + "; ".join(f"refăcut ({x.regula}, curs {x.curs.valoare}): {_n(x.ordin.total)}, "
                                 f"diferența {_n(x.diferenta(e), 2, True)}" for x in rf))
        if p.vanzare:
            r.append(f"  vânzarea la ultimul preț: încasezi {_n(p.vanzare.total)}, câștig {_n(p.castig_fiscal, 2, True)}, "
                     f"impozit {_n(p.impozit)} ({_n(p.cota * 100, 0)}%), net {_n(p.net, 2, True)} lei")
    x = f.per_azi
    r.append(f"P/E pe 12 luni: {_n(x.valoare)} (profit {x.profit and x.profit[2]}, capitalizarea {_n(x.capitalizare, 0)})")
    if f.ani:
        a = f.ani[-1]
        r.append(f"gradul de îndatorare {a.an}: {_n(a.grad)} (publicat {a.publicat:%d.%m.%Y})")
    r.append(f"dividende: {len(f.dividende)} plăți; ultima "
             + (f"{f.dividende[-1].data_ex:%d.%m.%Y}, {_n(f.dividende[-1].brut, 4)} lei brut" if f.dividende else "—"))
    if f.forecast:
        zi_, pe_ev, det = f.forecast
        r.append(f"forecasturi din jurnal ({zi_:%d.%m.%Y}, exercițiu, netestat): " + "; ".join(
            f"{ev} " + ", ".join(f"{reg} {_n(p * 100, 1)}%" for reg, p in sorted(rr.items())) for ev, rr in pe_ev.items())
            + (f"; scorul {_n(det['scor'])}, treimea {('de jos', 'de mijloc', 'de sus')[det['treime']]}" if det else ""))
    r += [f"lipsă: {x}" for x in f.lipsuri]
    return r


def cont_la_ban(dc: dict, simboluri, ordine: dict, azi: date | None = None) -> str:
    """Forecastul 3 pe acțiunile și ETF-urile contului, pe care calculatorul Fidelis nu le socotește (datoria 25):
    costul fiecărei execuții de cumpărare, refăcut din grilă (`pozitie`, fixul o dată pe ordin), față de suma plătită
    din API, la ban, pe ambele reguli ale cursului BNR. Numai numărători. `ordine`: jurnalul ordinelor
    (`jurnal.citeste()[0]`), pentru `acelasi_ordin`."""
    cursuri, profiluri = curs_bnr.incarca(), costuri.incarca_profiluri()
    executii_ = potrivite = poz_ok = nerefacute = 0
    for s in simboluri:
        ex = executii(dc.get("operatii", ()), s)
        ex = acelasi_ordin(ex, ordine, s) if ex else ex
        cant = sum(int(h["quantity"]) for h in dc.get("holdings", ()) if h["symbol"] == s)
        p = (pozitie(cant, ex, None, cursuri, azi or date.today(), profiluri[profil_cost(s)])
             if ex and sum(e.cantitate for e in ex) == cant else None)
        if p is None:
            nerefacute += 1
            continue
        n = sum(all(r.diferenta(e) == 0 for r in rr) for e, rr in zip(p.executii, p.refacute))
        executii_, potrivite, poz_ok = executii_ + len(p.executii), potrivite + n, poz_ok + (n == len(p.executii))
    return (f"acțiuni și ETF-uri, costul refăcut din grilă = suma plătită din API, la ban, pe ambele cursuri BNR: "
            f"{potrivite} din {executii_} execuții; {poz_ok} din {len(simboluri)} poziții"
            + (f"; nerefăcute (execuțiile nu dau cantitatea): {nerefacute}" if nerefacute else ""))


def main(argv) -> int:
    """`SIMBOL`: fișa; `--cont`: proba costului pe acțiunile și ETF-urile contului (`cont_la_ban`), pe instantaneul
    API de pe disc (`py -m mymoneylab.portofoliu --api` îl reface)."""
    if not argv:
        print("py -m mymoneylab.fisa_actiune SIMBOL | --cont", file=sys.stderr)
        return 2
    from mymoneylab import portofoliu
    if argv[0] == "--cont":
        from mymoneylab import jurnal
        dc = portofoliu.incarca_complet()
        simboluri = [x.simbol for x in portofoliu.calculeaza(dc).pozitii       # motivul din proba API (B42)
                     if x.calcul is None and (x.lipsa or "").startswith("acțiune sau ETF")]
        print(cont_la_ban(dc, simboluri, jurnal.citeste()[0]))
        return 0
    try:
        f = construieste(argv[0], portofoliu.incarca_complet())
    except ValueError as ex:
        print(f"nu merge: {ex}", file=sys.stderr)
        return 1
    print("\n".join(text(f)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
