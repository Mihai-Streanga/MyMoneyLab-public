"""Calculatorul ordinului (SPEC, „Cum se vede că merge”, pasul 4; zona 1): un ordin ipotetic, cantitate și preț,
dă break-even-ul și profitul net pe profilul de cost potrivit, fiecare cifră cu formula ei.

Nu are formule de cost proprii: totalurile, break-even-ul și profitul vin din `costuri.py`; dobânda acumulată, din
`dobanda.py`, la decontarea T+2 (`zile_bursa.py`); cursul, din `curs_bnr.py`. Aici se aleg intrările și se scriu
calculele la vedere:
  - profilul: al emisiunii, când se dă simbolul (Fidelis din 2025; cele de dinainte se refuză), altfel cel ales;
  - baza comisionului la Fidelis: valoarea cu dobânda, cum a luat-o brokerului pe ordinul de probă (R3202A: 0,21 lei
    pe 206,28; `docs/Ghid-ordin-Fidelis.md`, „Ce s-a lămurit”);
  - cursul comisionului fix: dat de autor sau, fără el, cel BNR pe ambele reguli de zi, cât alegerea e deschisă
    (datoria 4); când diferă, calculul apare pe fiecare. `costuri.profit` ia un singur curs: al zilei cumpărării;
  - comisionul intra-day, numai când vânzarea e în ziua cumpărării;
  - cupoanele încasate între decontarea cumpărării și a vânzării (`cupoane_incasate`) intră în profit, prin
    `costuri.profit(…, cupoane=…)`;
  - la scadență (`--la-scadenta`, cererea autorului): ținut până la capăt, se încasează nominalul și cupoanele
    plătite după decontarea cumpărării, fără comision de vânzare; profitul, pe aceleași trei rânduri, și pe an:
    compus pe zilele ținerii și cu cupoanele reinvestite la randamentul titlului (`randament.py`);
  - ținta (`--tinta P`): prețul de vânzare la care rezultatul din preț, fără dobândă, e P% din totalul cumpărării.
  - profitul în trei rânduri, de citit de sus în jos (cererea autorului): operațional (din preț: valoarea la vânzare
    − valoarea la cumpărare − costurile), cuponul câștigat (dobânda acumulată cât e ținut titlul) și totalul (suma
    lor, totalul vânzării − totalul cumpărării); fiecare și în procente din totalul cumpărării, aceeași bază ca ținta;
    `pe_scurt` dă cifrele principale, la ban, pentru cardul paginii.
La Fidelis, prețul brut pe titlu (prețul + dobânda) se rotunjește la ban înainte de înmulțire, cum ies valorile pe BVB
(`costuri.brut_pe_titlu`, decizia autorului); break-even-ul și ținta sunt atunci cel mai mic preț de pe grila de 4
zecimale care le atinge. Restul cifrelor sunt nerotunjite, cu banii alături: comisionul nu se rotunjește (Helpdesk
brokerul, 11.11.2026; `docs/Ghid-ordin-Fidelis.md`, „Răspunsul lui”, 1). Fără impozit: Fidelis e
neimpozabil; la acțiuni, baza impozitului e deschisă (datoria 13). Fără verdicte și fără recomandări.

`py -m mymoneylab.calculator CANTITATE PRET [VANZARE] [--simbol S] [--profil P] [--zi Z] [--zi-vanzare Z]
[--dobanda D] [--dobanda-vanzare D] [--curs C] [--tinta P] [--la-scadenta]`, cu `src` pe PYTHONPATH.
"""
import sys
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_CEILING, Decimal

from mymoneylab import costuri, curs_bnr, dobanda, emisiuni, randament, zile_bursa
from mymoneylab.forma import zi_ro
from mymoneylab.raport import _n

ACTIUNI, DIN_2025 = "actiuni_bvb", "fidelis_din_2025"
ETF, TVBETETF = "etf_bvb", "tvbetetf"
FARA_DOBANDA = (ACTIUNI, ETF, TVBETETF)     # acțiuni și ETF-uri: netul = prețul, comisionul pe preț
SURSA_BAZEI = ("brokerul: ordinul de probă R3202A, 0,21 lei pe 206,28; prima vânzare, R3003A, 10.11.2026: 0,73 lei "
               "pe 734,44 la cumpărare și 0,74 pe 739,06 la vânzare, fără comisionul fix")
PAS_PRET = Decimal("0.0001")          # cât primește platforma la preț
NUME_REGULI = {curs_bnr.IN_ZIUA: "în ziua tranzacției", curs_bnr.ZIUA_PRECEDENTA: "din ziua precedentă"}


@dataclass(frozen=True)
class Varianta:
    curs: tuple                       # (curs_bnr.Curs, …) cu aceeași valoare, (Decimal,) dat de autor, () fără fix
    cumparare: costuri.Ordin
    break_even: Decimal
    pret_tinta: Decimal | None        # la ținta de profit din preț, când e dată
    la_tinta: tuple | None            # (prețul țintei în sus la 4 zecimale, costuri.Rezultat la el), fără refuz
    rezultat: costuri.Rezultat | None
    la_scadenta: costuri.Rezultat | None = None   # ținut până la scadență: nominalul și cupoanele, fără vânzare
    pe_an: tuple | None = None        # la scadență: (% pe an, încasatul cu cupoanele reinvestite la y, % pe an cu el)


@dataclass(frozen=True)
class Calcul:
    profil: costuri.Profil
    cantitate: int
    pret: Decimal
    pret_vanzare: Decimal | None
    zi: date | None
    zi_vanzare: date | None
    emisiune: dobanda.Emisiune | None
    decontare: date | None
    decontare_vanzare: date | None
    dobanda: Decimal                  # pe titlu, la cumpărare
    dobanda_vanzare: Decimal
    baza: str | None
    aceeasi_zi: bool
    variante: tuple
    refuz_profit: str                 # de ce nu e profit, când e dat prețul de vânzare
    tinta: Decimal | None = None      # %, din totalul cumpărării
    scadenta: tuple | None = None     # „la scadență”: (ziua scadenței, (zilele cupoanelor încasate, …))
    y: Decimal | None = None          # la scadență: randamentul titlului la preț, %, cu care se reinvestesc cupoanele
    cupoane_incasate: tuple = ()      # zilele cupoanelor care îți revin între decontarea cumpărării și a vânzării
    loturi: tuple = ()                # cumpărările în tranșe: (Calcul pe fiecare, fără vânzare); gol la o singură cumpărare


def _valoare(curs):
    return None if not curs else curs[0] if isinstance(curs[0], Decimal) else curs[0].valoare


def calculeaza(cantitate: int, pret: Decimal, pret_vanzare: Decimal | None = None, *, simbol=None, profil=None,
               zi=None, zi_vanzare=None, dobanda_=None, dobanda_vanzare=None, curs=None, tinta=None,
               la_scadenta=False, lista=None, calendar=None, cursuri=None) -> Calcul:
    if not isinstance(cantitate, int) or isinstance(cantitate, bool) or cantitate <= 0:
        raise ValueError(f"cantitatea e un număr întreg de titluri, peste zero, nu {cantitate!r}")
    if pret is None:
        raise ValueError("lipsește prețul de cumpărare")
    for nume, x in (("prețul", pret), ("prețul de vânzare", pret_vanzare), ("cursul", curs)):
        if x is not None and (not isinstance(x, Decimal) or x <= 0):
            raise ValueError(f"{nume} e un număr peste zero, nu {x!r}")
    if tinta is not None and not isinstance(tinta, Decimal):
        raise ValueError(f"ținta e un număr de procente, nu {tinta!r}")
    if zi_vanzare and not zi:
        raise ValueError("ziua vânzării cere și ziua cumpărării")
    if la_scadenta and not simbol:
        raise ValueError("„la scadență” cere emisiunea: scadența și cupoanele vin din ea")
    if la_scadenta and (zi_vanzare or pret_vanzare is not None or tinta is not None):
        raise ValueError("„la scadență” nu e o vânzare: fără ziua vânzării, prețul de vânzare și ținta")
    if zi and zi_vanzare and zi_vanzare < zi:
        raise ValueError(f"vânzarea ({zi_ro(zi_vanzare)}) e înaintea cumpărării ({zi_ro(zi)})")
    profiluri = costuri.incarca_profiluri()
    e = dec = dec_v = None
    if simbol:
        lista = lista or emisiuni.incarca()
        if simbol not in lista:
            raise ValueError(f"{simbol}: nu e în lista emisiunilor Fidelis (cele emise înainte de 2025 sunt scoase)")
        cheie = DIN_2025
        if profil and profil != cheie:
            raise ValueError(f"{simbol} are profilul „{profiluri[cheie].nume}”, nu „{profiluri[profil].nume}”")
        if dobanda_ is not None or dobanda_vanzare is not None:
            raise ValueError(f"la {simbol}, dobânda se calculează din emisiune; nu se dă de mână")
        if not zi:
            raise ValueError(f"la {simbol}, dobânda cere ziua cumpărării")
        e, calendar = lista[simbol].emisiune, calendar or zile_bursa.incarca()
        dec = calendar.decontare(zi)
        dob = dobanda.dobanda_acumulata(e, dec)
        dec_v = calendar.decontare(zi_vanzare) if zi_vanzare else None
        dob_v = dobanda.dobanda_acumulata(e, dec_v) if dec_v else dob
    else:
        if profil not in profiluri:
            raise ValueError(f"profilul lipsește sau e necunoscut: {profil!r}; unul din {', '.join(profiluri)}")
        cheie = profil
        dob = dobanda_ if dobanda_ is not None else Decimal(0)
        dob_v = dobanda_vanzare if dobanda_vanzare is not None else dob
        if cheie in FARA_DOBANDA and (dob or dob_v):
            raise ValueError("acțiunile și ETF-urile n-au dobândă acumulată")
    p = profiluri[cheie]
    baza = None if cheie in FARA_DOBANDA else costuri.BAZA_CU_DOBANDA
    aceeasi_zi = bool(zi and zi_vanzare == zi and p.comision_aceeasi_zi is not None)

    scadenta = y = None
    if la_scadenta:
        p_c = dobanda.perioada(e, dec)
        scadenta = (e.scadenta, tuple(z for z in e.cupoane()
                                      if z > dec and not (p_c.fara_cupon and z == p_c.cupon)))
        y = randament.randament(e, pret, dec)

    refuz = ""
    incasate = cupoane_incasate(e, dec, dec_v) if e and dec and dec_v and not la_scadenta else ()
    lei_cupoane = cantitate * e.cupon_lei * len(incasate) if incasate else Decimal(0)

    if not p.fix_eur:
        grupuri = [()]
    elif curs is not None:
        grupuri = [(curs,)]
    elif not zi:
        raise ValueError(f"„{p.nume}” are comision fix în euro: cere cursul sau ziua cumpărării, pentru cursul BNR")
    else:
        cursuri = cursuri or curs_bnr.incarca()
        bnr = [cursuri.curs("EUR", zi, r) for r in curs_bnr.REGULI]
        grupuri = [tuple(bnr)] if len({c.valoare for c in bnr}) == 1 else [(c,) for c in bnr]

    variante = []
    for g in grupuri:
        k = dict(baza=baza, curs=_valoare(g), aceeasi_zi=aceeasi_zi, brut_la_ban=baza is not None)
        d = dict(dobanda_cumparare=dob, dobanda_vanzare=dob_v, **k)
        p_t = costuri.pret_tinta(p, cantitate, pret, tinta, **d) if tinta is not None else None
        la_t = None
        if p_t is not None and not refuz:
            lim = p_t.quantize(PAS_PRET, rounding=ROUND_CEILING)
            la_t = (lim, costuri.profit(p, cantitate, pret, lim, cupoane=lei_cupoane, **d))
        b = costuri.cumparare(p, cantitate, pret, dobanda=dob, **k)
        la_s = _la_scadenta(e, cantitate, b, scadenta)
        variante.append(Varianta(
            g, b, costuri.break_even(p, cantitate, pret, **d),
            p_t, la_t, costuri.profit(p, cantitate, pret, pret_vanzare, cupoane=lei_cupoane, **d)
            if pret_vanzare is not None and not refuz else None, la_s,
            _pe_an(e, cantitate, la_s, scadenta, dec, y) if la_s else None))
    return Calcul(p, cantitate, pret, pret_vanzare, zi, zi_vanzare, e, dec, dec_v, dob, dob_v, baza, aceeasi_zi,
                  tuple(variante), refuz, tinta, scadenta, y, incasate)


def calculeaza_loturi(loturi, pret_vanzare: Decimal | None = None, *, simbol, zi_vanzare, tinta=None,
                      cantitate: int | None = None, lista=None, calendar=None, cursuri=None) -> Calcul:
    """O poziție cumpărată în tranșe (cererea autorului, 9.11.2026: R3202A, 2 + 10 titluri): `loturi` = ((ziua,
    prețul net, cantitatea), …). Fiecare cumpărare se socotește cu ziua, dobânda și comisionul ei, iar totalul plătit e
    suma lor, ca în platformă; vânzarea e un singur ordin, pe `cantitate` (implicit toată poziția). La o vânzare
    parțială, partea din cumpărări e proporțională (costul mediu, ca „Cost mediu” din platformă). Break-even-ul și ținta
    sunt cel mai mic preț de pe grila de 4 zecimale la care rezultatul din preț e 0, respectiv ținta % din totalul
    plătit; dobânda nu intră, ca la o singură cumpărare. O singură tranșă trece prin `calculeaza`, neschimbat."""
    loturi = tuple(loturi)
    total_q = sum(q for _, _, q in loturi)
    n = total_q if cantitate is None else cantitate
    if not loturi or n <= 0 or n > total_q:
        raise ValueError(f"vânzarea cere între 1 și {total_q} titluri, nu {n}")
    if len(loturi) == 1:
        zi, pret, q = loturi[0]
        return calculeaza(n, pret, pret_vanzare, simbol=simbol, zi=zi, zi_vanzare=zi_vanzare, tinta=tinta,
                          lista=lista, calendar=calendar, cursuri=cursuri)
    cs = [calculeaza(q, pret, simbol=simbol, zi=zi, zi_vanzare=zi_vanzare, lista=lista, calendar=calendar,
                     cursuri=cursuri) for zi, pret, q in loturi]
    if len({c.cupoane_incasate for c in cs}) > 1:
        raise ValueError("tranșele sunt de o parte și de alta a unui cupon: dobânda ta nu se adună pe toată poziția")
    c0, v0 = cs[0], cs[0].variante[0]
    parte = Decimal(n) / total_q
    camp = ("valoare", "dobanda", "comision", "asf", "fix", "total")
    b = costuri.Ordin(*(sum((getattr(c.variante[0].cumparare, f) for c in cs), Decimal(0)) * parte for f in camp))
    dob_c = sum((q * c.dobanda for (_, _, q), c in zip(loturi, cs)), Decimal(0)) * parte
    p = c0.profil
    k = dict(baza=c0.baza, curs=_valoare(v0.curs), aceeasi_zi=all(c.aceeasi_zi for c in cs),
             brut_la_ban=c0.baza is not None)
    cup = n * c0.emisiune.cupon_lei * len(c0.cupoane_incasate) if c0.emisiune and c0.cupoane_incasate else Decimal(0)

    def rezultat(s: Decimal) -> costuri.Rezultat:
        v = costuri.vanzare(p, n, s, dobanda=c0.dobanda_vanzare, **k)
        net = v.total - b.total + cup
        dob = n * c0.dobanda_vanzare - dob_c + cup
        return costuri.Rezultat(b, v, dob, net - dob, net, cup)

    def pret_la(procent: Decimal) -> Decimal:
        tinta_lei = procent / 100 * b.total
        la_zero = rezultat(Decimal(0)).din_pret
        s = ((tinta_lei - la_zero) / (n * (1 - p.rata(k["aceeasi_zi"])))).quantize(PAS_PRET, rounding=ROUND_CEILING)
        while rezultat(s).din_pret < tinta_lei:
            s += PAS_PRET
        while rezultat(s - PAS_PRET).din_pret >= tinta_lei:
            s -= PAS_PRET
        return s

    refuz = next((c.refuz_profit for c in cs if c.refuz_profit), "")
    p_t = pret_la(tinta) if tinta is not None else None
    la_t = (p_t, rezultat(p_t)) if p_t is not None and not refuz else None
    rez = rezultat(pret_vanzare) if pret_vanzare is not None and not refuz else None
    medie = (sum((q * pr for _, pr, q in loturi), Decimal(0)) / total_q).quantize(PAS_PRET)
    return Calcul(p, n, medie, pret_vanzare, c0.zi, zi_vanzare, c0.emisiune, c0.decontare, c0.decontare_vanzare,
                  dob_c / n, c0.dobanda_vanzare, c0.baza, k["aceeasi_zi"],
                  (Varianta(v0.curs, b, pret_la(Decimal(0)), p_t, la_t, rez),), refuz, tinta, None, None,
                  c0.cupoane_incasate, tuple(cs))


def cupoane_incasate(e, decontare: date, decontare_vanzare: date) -> tuple:
    """Zilele cupoanelor care îți revin când cumperi cu decontarea `decontare` și vinzi cu `decontare_vanzare`: cuponul
    îl încasează cine ține titlul la data lui de referință. Din partea cumpărării: cuponul următor, dacă decontarea e
    înaintea datei de referință (nu `fara_cupon`), și toate de după. Din partea vânzării: cele plătite până la decontare,
    plus cuponul următor, dacă decontarea e după data de referință (`fara_cupon`: ți-l plătește emitentul după vânzare,
    iar dobânda la vânzare e negativă). Cu dobânda la vânzare și la cumpărare, totalul iese cuponul × zilele deținute /
    365, pe perioadele de câte 365 de zile."""
    if decontare_vanzare <= decontare:
        return ()
    p_c, p_v = dobanda.perioada(e, decontare), dobanda.perioada(e, decontare_vanzare)
    return tuple(z for z in e.cupoane()
                 if (z > p_c.cupon or (z == p_c.cupon and not p_c.fara_cupon))
                 and (z <= p_v.inceput or (z == p_v.cupon and p_v.fara_cupon)))


def dobanda_detinere(c: Calcul) -> Decimal | None:
    """Dobânda ta de când deții, pe toată cantitatea, fără preț: cantitatea × (dobânda la decontarea vânzării − cea
    plătită la cumpărare) + cupoanele încasate între ele; None fără emisiune sau fără ziua vânzării. Nerotunjită la ban,
    ca „Profitul din cupon” din calcul."""
    if c.emisiune is None or c.decontare_vanzare is None or c.scadenta:
        return None
    return c.cantitate * (c.dobanda_vanzare - c.dobanda) + c.cantitate * c.emisiune.cupon_lei * len(c.cupoane_incasate)


def _dob_ordin(q: int, pret: Decimal, dob: Decimal, suma: Decimal, la_ban: bool) -> str:
    """Dobânda ordinului, la vedere: cu brutul pe titlu la ban (Fidelis), altfel cantitatea × dobânda."""
    if not (la_ban and dob):
        return f"{q} × {_n(dob, 4)} = {_n(suma, 4)}"
    brut = costuri.brut_pe_titlu(pret, dob)
    return (f"{q} × (brutul la ban − prețul) = {q} × ({_n(brut, 2)} − {_n(pret, 4)}) = {_n(suma, 4)}, brutul = "
            f"{_n(pret, 4)} + {_n(dob, 4)} = {_n(pret + dob, 4)}, la ban {_n(brut, 2)} (cum ies valorile pe BVB)")


def _la_scadenta(e, cantitate: int, b: costuri.Ordin, scadenta) -> costuri.Rezultat | None:
    """Ținut până la scadență (cererea autorului): se încasează nominalul și cupoanele plătite după decontarea
    cumpărării; nu e o vânzare, deci fără comisionul de vânzare și fără fix. Taxele Depozitarului Central, pe care
    brokerul le poate colecta la cupon și la maturitate (Anexa 3A, p. 4), n-au sumă: nu intră."""
    if not scadenta:
        return None
    nominal, cupoane = cantitate * e.nominal, cantitate * e.cupon_lei * len(scadenta[1])
    zero = Decimal(0)
    s = costuri.Ordin(nominal, cupoane, zero, zero, zero, nominal + cupoane)
    din_cupon, net = cupoane - b.dobanda, s.total - b.total
    return costuri.Rezultat(b, s, din_cupon, net - din_cupon, net)


def _pe_an(e, cantitate: int, r: costuri.Rezultat, scadenta, decontare, y: Decimal) -> tuple:
    """Profitul la scadență pe an (cererea autorului), compus pe zilele ținerii: (încasat / totalul cumpărării)^(365 /
    zile) − 1, zile = scadența − decontarea cumpărării. Alături, cupoanele reinvestite la y până la scadență: fiecare
    crește cu (1 + y)^(zilele de la plata lui până la scadență / 365). Cu y randamentul la preț, încasatul reinvestit
    e prețul brut × (1 + y)^(zile / 365): pe an iese y, mai puțin cât apasă comisionul pe totalul cumpărării."""
    z = scadenta[0]
    exp = Decimal(dobanda.ZILE_AN) / (z - decontare).days
    reinvestit = cantitate * e.nominal + sum(cantitate * e.cupon_lei * (1 + y / 100) ** (Decimal((z - x).days)
                                                                                      / dobanda.ZILE_AN)
                                             for x in scadenta[1])
    return ((r.vanzare.total / r.cumparare.total) ** exp * 100 - 100, reinvestit,
            (reinvestit / r.cumparare.total) ** exp * 100 - 100)


def _pc(rata: Decimal) -> str:
    return _n(rata * 100, 2) + "%"


def _procent(x: Decimal, din: Decimal) -> str:
    return _n(x / din * 100, 2, True) + "%"


def _bani(x: Decimal) -> str:
    return f"{_n(x, 4)} (la ban {_n(x, 2)})"


def _dobanda(e, decontare, dob) -> str:
    p = dobanda.perioada(e, decontare)
    if p.fara_cupon:
        return (f"{_n(dob, 4)} lei pe titlu = −{_n(e.cupon_lei, 4)} × {(p.cupon - decontare).days} / {p.zile} "
                f"(după data de referință: −cuponul în lei × zilele până la plata din {zi_ro(p.cupon)} / {p.zile})")
    return (f"{_n(dob, 4)} lei pe titlu = {_n(e.cupon_lei, 4)} × {(decontare - p.inceput).days} / {p.zile} "
            f"(cuponul în lei × zilele de la {zi_ro(p.inceput)} până la decontare / {p.zile})")


def _curs(g) -> str:
    if not g:
        return ""
    if isinstance(g[0], Decimal):
        return f"Cursul: {_n(g[0], 4)} lei/euro, dat de autor."
    reguli = " și ".join(f"cel {NUME_REGULI[c.regula]}" for c in g)
    lipsa = "" if len(g) == len(curs_bnr.REGULI) else "; regula zilei e deschisă, datoria 4: calculul apare pe fiecare"
    return (f"Cursul: {_n(g[0].valoare, 4)} lei/euro, BNR, publicat {zi_ro(g[0].publicat)} ({reguli}, pentru {zi_ro(g[0].zi)}"
            f"{lipsa}); același pe ambele capete.")


def _cu_dobanda(c: Calcul) -> bool:
    return bool(c.emisiune or c.dobanda or c.dobanda_vanzare)


def text(c: Calcul) -> list:
    p, q, rata = c.profil, c.cantitate, c.profil.rata(c.aceeasi_zi)
    cu_dobanda = _cu_dobanda(c)
    rez = [f"Calculul ordinului: {q} × {_n(c.pret, 4)} lei, pe profilul „{p.nume}”. Fără verdicte și fără "
           f"recomandări.",
           f"Profilul: comisionul {_pc(rata)} din valoare"
           + (" (intra-day: vânzarea în ziua cumpărării)" if c.aceeasi_zi else "")
           + (f", pe valoarea cu dobânda ({SURSA_BAZEI})" if c.baza == costuri.BAZA_CU_DOBANDA else "")
           + f"; ASF {_pc(p.asf_cumparare)} la cumpărare; fix {_n(p.fix_eur, 2)} euro pe ordin, la fiecare capăt. "
             f"Sursa: {p.sursa}."]
    if c.emisiune:
        e = c.emisiune
        rez += [f"Emisiunea {e.simbol}: cuponul {_n(e.cupon)}%, emisă {zi_ro(e.emisa)}, scadența {zi_ro(e.scadenta)} "
                f"(lista emisiunilor de pe bvb.ro).",
                f"   Cumpărarea în {zi_ro(c.zi)}, decontarea {zi_ro(c.decontare)} (T+{zile_bursa.ZILE_DECONTARE}, calendarul BVB); "
                f"dobânda acumulată: {_dobanda(e, c.decontare, c.dobanda)}."]
        if c.scadenta:
            z, incasate = c.scadenta
            p_c = dobanda.perioada(e, c.decontare)
            rez.append(f"   Ținut până la scadență, {zi_ro(z)}: se încasează nominalul și cupoanele plătite după "
                       f"decontarea cumpărării, {len(incasate)}: " + ", ".join(zi_ro(x) for x in incasate)
                       + (f" (cel din {zi_ro(p_c.cupon)} nu: decontarea e după data lui de referință)"
                          if p_c.fara_cupon else "") + ".")
        elif c.decontare_vanzare:
            rez.append(f"   Vânzarea în {zi_ro(c.zi_vanzare)}, decontarea {zi_ro(c.decontare_vanzare)}; dobânda acumulată: "
                       f"{_dobanda(e, c.decontare_vanzare, c.dobanda_vanzare)}.")
        else:
            rez.append(f"   Fără ziua vânzării: dobânda la vânzare = cea la cumpărare, {_n(c.dobanda, 4)} lei.")
    elif c.dobanda or c.dobanda_vanzare:
        rez.append(f"Dobânda acumulată pe titlu, dată de autor: la cumpărare {_n(c.dobanda, 4)} lei, la vânzare "
                   f"{_n(c.dobanda_vanzare, 4)} lei.")
    pe_dob = c.baza == costuri.BAZA_CU_DOBANDA
    for v in c.variante:
        b, fix = v.cumparare, _valoare(v.curs)
        rez += ["", _curs(v.curs)] if v.curs else [""]
        sfix = f"{_n(p.fix_eur, 2)} × {_n(fix, 4)} = {_n(b.fix, 4)}" if fix else "0"
        baza_c = f"({_n(b.valoare, 4)} + {_n(b.dobanda, 4)})" if pe_dob else _n(b.valoare, 4)
        rez += [f"1. Cumpărarea: {_bani(b.total)} lei = valoarea + dobânda + comisionul + ASF + fixul.",
                f"   valoarea = {q} × {_n(c.pret, 4)} = {_n(b.valoare, 4)}; dobânda = "
                f"{_dob_ordin(q, c.pret, c.dobanda, b.dobanda, pe_dob)}; comisionul = {_pc(rata)} × {baza_c} = {_n(b.comision, 4)}; ASF = "
                f"{_pc(p.asf_cumparare)} × {_n(b.valoare, 4)} = {_n(b.asf, 4)}; fixul = {sfix}."]
        dob_v = q * c.dobanda_vanzare
        com_dob_v = rata * dob_v if pe_dob else Decimal(0)
        k = b.total - b.dobanda + com_dob_v + b.fix
        trepte = pe_dob and bool(c.dobanda_vanzare)
        grila = (" Cu brutul pe titlu la ban, rezultatul din preț urcă în trepte: prețul e cel mai mic de pe grila de 4 "
                 "zecimale la care se atinge; formula de mai jos, fără rotunjire, e punctul de plecare.") if trepte else ""
        rez += [f"2. Break-even: {_n(v.break_even, 4)} lei pe titlu = prețul de vânzare la care rezultatul din preț e "
                f"zero; dobânda nu intră.{grila}",
                f"   S = K / (cantitatea × (1 − comisionul)) = {_n(k, 4)} / ({q} × (1 − {_n(rata, 4)})); "
                f"K = totalul cumpărării − dobânda plătită + comisionul pe dobânda la vânzare + fixul la vânzare = "
                f"{_n(b.total, 4)} − {_n(b.dobanda, 4)} + {_n(com_dob_v, 4)} + {_n(b.fix, 4)}."]
        if v.pret_tinta is not None:
            lei = c.tinta / 100 * b.total
            rez += [f"   Ținta: {_n(v.pret_tinta, 4)} lei pe titlu = prețul de vânzare la care rezultatul din preț e "
                    f"{_n(c.tinta)}% din totalul cumpărării, {_n(c.tinta)}% × {_n(b.total, 4)} = {_n(lei, 4)} lei; "
                    f"dobânda nu intră{'; pe grila de 4 zecimale, ca break-even-ul' if trepte else ''}.",
                    f"   S = (ținta + K) / (cantitatea × (1 − comisionul)) = ({_n(lei, 4)} + {_n(k, 4)}) / ({q} × "
                    f"(1 − {_n(rata, 4)}))."]
            if v.la_tinta:
                lim, r = v.la_tinta
                rez.append(f"   La ținta, vânzarea la {_n(lim, 4)} (S în sus la 4 zecimale, cât primește platforma): "
                           f"{_bani(r.vanzare.total)} lei; profitul operațional {_n(r.din_pret, 4, True)} lei, "
                           f"{_procent(r.din_pret, b.total)}; din cupon {_n(r.dobanda, 4, True)} lei, "
                           f"{_procent(r.dobanda, b.total)}; net total {_n(r.net, 4, True)} lei, "
                           f"{_procent(r.net, b.total)} din totalul cumpărării.")
            elif c.refuz_profit:
                rez.append(f"   La ținta, profitul: refuzat — {c.refuz_profit}.")
        if not b.dobanda and not dob_v and not fix:
            rez.append(f"   Fără dobândă și fără fix: S = prețul × (1 + c) / (1 − c) = {_n(c.pret, 4)} × "
                       f"{_n(1 + rata, 4)} / {_n(1 - rata, 4)}.")
        if v.la_scadenta:
            r, s = v.la_scadenta, v.la_scadenta.vanzare
            rez += [f"3. La scadență, {zi_ro(c.scadenta[0])}: {_bani(s.total)} lei = nominalul + cupoanele = "
                    f"{q} × {_n(c.emisiune.nominal, 0)} + {q} × {_n(c.emisiune.cupon_lei, 4)} × {len(c.scadenta[1])}"
                    f" = {_n(s.valoare, 4)} + {_n(s.dobanda, 4)}; nu e o vânzare: fără comision și fără fix "
                    f"(„la scadență nu se aplică niciun comision”, brokerul, example.com/index.php/fidelis/8).",
                    f"   Profitul operațional: {_bani(r.din_pret)} lei = nominalul − valoarea la cumpărare − "
                    f"comisionul − ASF − fixul = {_n(s.valoare, 4)} − {_n(b.valoare, 4)} − {_n(b.comision, 4)} − "
                    f"{_n(b.asf, 4)} − {_n(b.fix, 4)}; {_procent(r.din_pret, b.total)} din totalul cumpărării.",
                    f"   Profitul din cupon: {_bani(r.dobanda)} lei = cupoanele încasate − dobânda plătită la "
                    f"cumpărare = {_n(s.dobanda, 4)} − {_n(b.dobanda, 4)}; {_procent(r.dobanda, b.total)} din "
                    f"totalul cumpărării.",
                    f"   Profitul net total: {_bani(r.net)} lei = operațional + din cupon = încasat − totalul "
                    f"cumpărării = {_n(s.total, 4)} − {_n(b.total, 4)}; {_procent(r.net, b.total)} din totalul "
                    f"cumpărării, pe toată ținerea, fără reinvestirea cupoanelor."]
            anual, reinvestit, anual_r = v.pe_an
            zile, z = (c.scadenta[0] - c.decontare).days, c.scadenta[0]
            rez += [f"   Pe an: {_n(anual, 2, True)}% (anual) = (încasat / totalul cumpărării)^(365 / zile) − 1 = "
                    f"({_n(s.total, 4)} / {_n(b.total, 4)})^(365 / {zile}) − 1; zile = scadența − decontarea "
                    f"cumpărării = {zi_ro(z)} − {zi_ro(c.decontare)}; compus, cupoanele ținute fără dobândă.",
                    f"   Pe an, cu cupoanele reinvestite la y = {_n(c.y, 4)}% (randamentul titlului la {_n(c.pret, 4)}, "
                    f"ca în raport): {_n(anual_r, 2, True)}% (anual) = (încasat reinvestit / totalul cumpărării)^(365 / "
                    f"{zile}) − 1 = ({_n(reinvestit, 4)} / {_n(b.total, 4)})^(365 / {zile}) − 1; încasat reinvestit = "
                    f"nominalul + Σ cuponul × (1 + y)^(zilele de la plata lui până la scadență / 365) = "
                    f"{_n(s.valoare, 4)} + {q} × {_n(c.emisiune.cupon_lei, 4)} × Σ {_n(1 + c.y / 100, 6)}^(zile / 365), "
                    f"zile: " + ", ".join(str((z - x).days) for x in c.scadenta[1])
                    + f"; sub y cu {_n(c.y - anual_r, 2)} puncte, cât apasă costurile cumpărării."]
        elif c.pret_vanzare is None:
            rez.append("3. Profitul: fără prețul de vânzare nu se calculează.")
        elif v.rezultat is None:
            rez.append(f"3. Profitul: refuzat — {c.refuz_profit}.")
        else:
            r, s = v.rezultat, v.rezultat.vanzare
            baza_v = f"({_n(s.valoare, 4)} + {_n(s.dobanda, 4)})" if pe_dob else _n(s.valoare, 4)
            rot = (s.dobanda - q * c.dobanda_vanzare) - (b.dobanda - q * c.dobanda)
            srot = (f" + rotunjirea la ban = (dobânda încasată − acumulată) − (dobânda plătită − acumulată) = "
                    f"({_n(s.dobanda, 4)} − {_n(q * c.dobanda_vanzare, 4)}) − ({_n(b.dobanda, 4)} − "
                    f"{_n(q * c.dobanda, 4)}) = {_n(rot, 4, True)}") if rot else ""
            rez += [f"3. Vânzarea la {_n(c.pret_vanzare, 4)}: {_bani(s.total)} lei = valoarea + dobânda − comisionul "
                    f"− fixul = {_n(s.valoare, 4)} + {_n(s.dobanda, 4)} − {_n(s.comision, 4)} − {_n(s.fix, 4)}; "
                    f"dobânda = {_dob_ordin(q, c.pret_vanzare, c.dobanda_vanzare, s.dobanda, pe_dob)}; "
                    f"comisionul = {_pc(rata)} × {baza_v}.",
                    f"   Profitul operațional: {_bani(r.din_pret)} lei = valoarea la vânzare − valoarea la cumpărare − "
                    f"comisioanele − ASF − fixul{' + rotunjirea' if rot else ''} = {_n(s.valoare, 4)} − "
                    f"{_n(b.valoare, 4)} − {_n(b.comision, 4)} − "
                    f"{_n(s.comision, 4)} − {_n(b.asf, 4)} − {_n(b.fix + s.fix, 4)}{srot}; "
                    f"{_procent(r.din_pret, b.total)} din totalul cumpărării = operațional / {_n(b.total, 4)} × 100."]
            cup = (f" + cupoanele încasate = {q} × ({_n(c.dobanda_vanzare, 4)} − {_n(c.dobanda, 4)}) + {q} × "
                   f"{_n(c.emisiune.cupon_lei, 4)} × {len(c.cupoane_incasate)} (" + ", ".join(zi_ro(z) for z in c.cupoane_incasate)
                   + ")") if c.cupoane_incasate else f" = {q} × ({_n(c.dobanda_vanzare, 4)} − {_n(c.dobanda, 4)})"
            if cu_dobanda:
                rez.append(f"   Profitul din cupon: {_bani(r.dobanda)} lei = dobânda la vânzare − dobânda la cumpărare{cup}; "
                           f"{_procent(r.dobanda, b.total)} din totalul cumpărării.")
            plus = (f" + cupoanele = {_n(s.total, 4)} − {_n(b.total, 4)} + {_n(r.cupoane, 4)}" if r.cupoane
                    else f" = {_n(s.total, 4)} − {_n(b.total, 4)}")
            rez.append(f"   Profitul net total: {_bani(r.net)} lei = operațional + din cupon = totalul vânzării − totalul "
                       f"cumpărării{plus}; {_procent(r.net, b.total)} din totalul "
                       f"cumpărării = total / {_n(b.total, 4)} × 100.")
    rez += ["", "Nu acoperă: reducerea de ziua de naștere (nu intră, decizia autorului), "
                "impozitul pe câștig la acțiuni (baza lui, încă deschisă)"
                + ("; la cupoanele încasate, taxele Depozitarului Central (Anexa 3A, p. 4, fără sumă)"
                   if c.cupoane_incasate and not c.scadenta else "")
                + ("; la scadență, taxele Depozitarului Central la cupon și la maturitate (Anexa 3A, p. 4, fără "
                   "sumă) și reinvestirea cupoanelor la alt randament decât y, cu costurile ei." if c.scadenta else ".")]
    return rez


def pe_scurt(c: Calcul) -> list:
    """[(eticheta, valoarea)]: cifrele principale din `text`, la ban, pentru o privire. Cu două cursuri (datoria 4),
    valorile pe fiecare, despărțite de „ / ”, în ordinea din `text`."""
    def pe_variante(f):
        return " / ".join(f(v) for v in c.variante)
    cu_dobanda = _cu_dobanda(c)
    rez = [("Ordinul", f"{c.cantitate} × {_n(c.pret, 4)}" + (f", {c.emisiune.simbol}" if c.emisiune else ""))]
    if len(c.variante) > 1:
        rez.append(("Cursul", pe_variante(lambda v: f"{_n(_valoare(v.curs), 4)} ({NUME_REGULI[v.curs[0].regula]})")))
    rez += [("Cumpărarea", pe_variante(lambda v: f"{_n(v.cumparare.total, 2)} lei"))]
    rez += _alcatuirea(c, lambda v: v.cumparare, "+", cu_dobanda)
    rez.append(("Break-even", pe_variante(lambda v: _n(v.break_even, 4))))
    if c.tinta is not None:
        if c.variante[0].la_tinta is None:
            rez.append((f"Ținta {_n(c.tinta)}%", pe_variante(lambda v: _n(v.pret_tinta, 4))))
        else:
            rez += _vanzarea(c, lambda v: v.la_tinta[1], f"Vânzarea la ținta {_n(c.tinta)}%, la "
                             + pe_variante(lambda v: _n(v.la_tinta[0], 4)), cu_dobanda)
    if c.scadenta:
        return rez + _la_scadenta_pe_scurt(c)
    if c.pret_vanzare is None:
        return rez
    if c.refuz_profit:
        return rez + [("Profitul", "refuzat, vezi 3.")]
    return rez + _vanzarea(c, lambda v: v.rezultat, f"Vânzarea la {_n(c.pret_vanzare, 4)}", cu_dobanda)


def _vanzarea(c: Calcul, rezultat, eticheta: str, cu_dobanda: bool) -> list:
    """Vânzarea desfăcută și profitul pe trei rânduri, de sus în jos: operațional, din cupon, net total (cererea
    autorului); la fel la prețul de vânzare dat și la ținta. `rezultat`: varianta → costuri.Rezultat."""
    def pe_variante(f):
        return " / ".join(f(v) for v in c.variante)
    rez = [(eticheta, pe_variante(lambda v: f"{_n(rezultat(v).vanzare.total, 2)} lei"))]
    rez += _alcatuirea(c, lambda v: rezultat(v).vanzare, "−", cu_dobanda)
    rez.append(("Profitul operațional", pe_variante(lambda v: _lei_procent(rezultat(v).din_pret, v))))
    if cu_dobanda:
        rez.append(("Profitul din cupon", _lei_procent(rezultat(c.variante[0]).dobanda, c.variante[0])))
    return rez + [("Profitul net total", pe_variante(lambda v: _lei_procent(rezultat(v).net, v)))]


def _la_scadenta_pe_scurt(c: Calcul) -> list:
    """Ținerea până la scadență: încasarea desfăcută și profitul pe aceleași trei rânduri ca la vânzare."""
    def pe_variante(f):
        return " / ".join(f(v) for v in c.variante)
    q, e, s = c.cantitate, c.emisiune, c.variante[0].la_scadenta.vanzare
    return [(f"La scadență, {zi_ro(c.scadenta[0])}", f"{_n(s.total, 2)} lei"),
            (f"nominalul, {q} × {_n(e.nominal, 0)}", f"{_n(s.valoare, 2)} lei"),
            (f"cupoanele, {q} × {_n(e.cupon_lei, 2)} × {len(c.scadenta[1])}", f"+{_n(s.dobanda, 2)} lei"),
            ("Profitul operațional", pe_variante(lambda v: _lei_procent(v.la_scadenta.din_pret, v))),
            ("Profitul din cupon", _lei_procent(c.variante[0].la_scadenta.dobanda, c.variante[0])),
            ("Profitul net total", pe_variante(lambda v: _lei_procent(v.la_scadenta.net, v)
                                               + f"; {_n(v.pe_an[0], 2, True)}% (anual)")),
            (f"cupoanele reinvestite la {_n(c.y, 2)}%", pe_variante(lambda v: f"{_n(v.pe_an[2], 2, True)}% (anual)"))]


def _alcatuirea(c: Calcul, ordin, semn: str, cu_dobanda: bool) -> list:
    """Rândurile din care se face totalul unui ordin (cererea autorului: explicația întreagă, nu numai dobânda);
    costurile cu semnul lor față de total, ASF-ul și fixul numai când nu sunt zero."""
    def pe_variante(f):
        return " / ".join(f(ordin(v)) for v in c.variante)
    rez = [(f"valoarea, {c.cantitate} × {_n(ordin(c.variante[0]).valoare / c.cantitate, 4)}",
            pe_variante(lambda o: f"{_n(o.valoare, 2)} lei"))]
    if cu_dobanda:
        rez.append(("dobânda acumulată", pe_variante(lambda o: f"+{_n(o.dobanda, 2)} lei")))
    rez.append(("comisionul", pe_variante(lambda o: f"{semn}{_n(o.comision, 2)} lei")))
    if any(ordin(v).asf for v in c.variante):
        rez.append(("ASF", pe_variante(lambda o: f"{semn}{_n(o.asf, 2)} lei")))
    if any(ordin(v).fix for v in c.variante):
        rez.append(("comisionul fix", pe_variante(lambda o: f"{semn}{_n(o.fix, 2)} lei")))
    return rez


def _lei_procent(x: Decimal, v: Varianta) -> str:
    """În lei, la ban, și în procente din totalul cumpărării."""
    return f"{_n(x, 2, True)} lei, {_procent(x, v.cumparare.total)}"


def _arg(argv, nume, tip=str):
    return tip(argv[argv.index(nume) + 1]) if nume in argv else None


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    la_scadenta = "--la-scadenta" in argv
    argv = [a for a in argv if a != "--la-scadenta"]
    optiuni = {"--simbol", "--profil", "--zi", "--zi-vanzare", "--dobanda", "--dobanda-vanzare", "--curs", "--tinta"}
    poz = [a for i, a in enumerate(argv) if a not in optiuni and (i == 0 or argv[i - 1] not in optiuni)]
    c = calculeaza(int(poz[0]), Decimal(poz[1]), Decimal(poz[2]) if len(poz) > 2 else None,
                   simbol=_arg(argv, "--simbol"), profil=_arg(argv, "--profil"),
                   zi=_arg(argv, "--zi", date.fromisoformat), zi_vanzare=_arg(argv, "--zi-vanzare", date.fromisoformat),
                   dobanda_=_arg(argv, "--dobanda", Decimal), dobanda_vanzare=_arg(argv, "--dobanda-vanzare", Decimal),
                   curs=_arg(argv, "--curs", Decimal), tinta=_arg(argv, "--tinta", Decimal),
                   la_scadenta=la_scadenta)
    print("\n".join(text(c)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
