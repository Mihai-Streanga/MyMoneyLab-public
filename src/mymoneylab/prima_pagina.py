"""Prima pagină (cererea autorului din 15.11.2026; propunerea validată: un document de lucru privat
și macheta ei): un singur tabel cu tot ce ai, acțiuni, ETF-uri și Fidelis, pe aceleași coloane, fără rânduri de
categorii; deasupra, casetele contului și ținta pe toate rândurile.

**Ce înseamnă.** Pe fiecare poziție: cât ai plătit; cât încasezi dacă vinzi acum la prețul cerut de cineva în piață
(bid), după comisioane și impozit; câștigul sau pierderea netă; prețul de la care ieși pe zero; cifrele firmei la zi
(P/E, preț/avere netă, îndatorare, dividend); prețul la care trebuie să vinzi ca să-ți rămână câștigul ales.

**Fără formule proprii de cost**; modulul doar adună:
  - acțiuni și ETF-uri: suma plătită, din execuțiile API (`fisa_actiune.construieste`); vânzarea la un preț, cu
    `fisa_actiune.vanzarea` (comisionul și fixul profilului titlului, impozitul pe câștig după vechime);
  - Fidelis: `calculator.calculeaza` (în tranșe, `calculeaza_loturi`) la prețul de vânzare, în ședința vânzării:
    încasarea cu dobânda la decontare, cupoanele încasate între timp; fără impozit;
  - P/L net la un preț S = încasarea netă la S − totalul achiziției; break-even = cel mai mic S de pe grila de 0,0001
    cu P/L ≥ 0; prețul țintei = cel mai mic S cu P/L ≥ ținta × totalul. Toate trei, din aceeași funcție (`_pl`), prin
    căutare binară: coloanele nu pot spune altceva una decât alta;
  - P/E și P/BV: o singură cifră fiecare (`alege`; decizia autorului, 16.11.2026: „rămâne doar o cifră, cea
    corectă și la zi”), din raportul cel mai nou transcris (`rezultate_la_zi`), pe partea acționarilor
    companiei-mamă, cu capitalizarea bvb.ro; cifra bvb.ro numai când bvb.ro are un raport mai nou. DY: de pe bvb.ro,
    neschimbat (`indicatori_bvb`). D/E (bvb.ro nu-l are) = gradul de îndatorare din ultimul raport anual al
    companiei singure (fișa);
  - P/E FWD: capitalizarea bvb.ro / profitul din bugetul aprobat pe anul în curs (`bugete`);
    exercițiu, netestat;
  - MIN / MAX 52S (propunerea validată de autor, 16.11.2026): cel mai mic minim și cel mai mare maxim al ședințelor din
    ultimele 52 de săptămâni din istoricul BVB (`extreme_52`), cu prețurile ajustate ca la bvb.ro: minimul și maximul
    zilei × (închiderea ajustată / închiderea). Proba, 16.11.2026, pe istoricul până la 13.11.2026: egale cu bvb.ro la
    TGN, SNN, M, TRP, FP și, cu ajustare în fereastră, la AQ, BVB, TLV; la DIGI, minimul 32,1164 față de 32,1068 pe
    bvb.ro (bvb.ro ajustează cu 0,34339, seria brokerului cu 0,34349).

Bid-ul vine din API la ora citirii (`portofoliu.bid_uri`); fără el, ultimul preț, marcat (`Rand.bid_sursa`).

**Ce nu acoperă:** bid-ul acoperă uneori mai puțin decât cantitatea ta: valoarea se socotește tot la el, cu semn
(nivelurile următoare ale cărții de ordine nu se citesc); D/E e al companiei singure, nu al grupului; P/E și P/BV
rămân pe raportul transcris până se transcrie cel nou (semnalul, din calendarul bvb.ro); capitalizarea și DY sunt cei
citiți ultima oară de pe bvb.ro (la pornirea serverului și la „Actualizează API”); FP, fond, n-are formularele
MF citite; pasul de preț real al BVB depinde de preț (aici, grila de 0,0001, ca pe fișă); MIN / MAX 52S se oprește
la ultima ședință din istoric (seara, după 19:15): ședința în curs nu intră, iar factorul de ajustare e al brokerul.
AZI (%) se socotește față de închiderea ședinței dinainte, din istoric; în ziua ex-dividend, bvb.ro scade dividendul din
prețul de referință, aici nu (`variatia_zilei`). ZILE DEȚINUTE numără zilele calendaristice de la fiecare cumpărare,
cum le numără impozitul (`impozit_actiuni.ZILE_AN`); vânzările parțiale de dinainte nu se scot din loturi.
"""
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from mymoneylab import (bugete, calculator, emisiuni, exercitiu_sub_piata, fisa_actiune, impozit_actiuni,
                         indicatori_bvb, istoric_lipit, rezultate_la_zi, univers, zile_bursa)
from mymoneylab.forma import cu_de

PAS = Decimal("0.0001")
BAN = Decimal("0.01")
TINTA_ACTIUNI = Decimal(5)        # % din totalul achiziției, valoarea de pornire la acțiuni și ETF-uri (macheta validată)
TINTA_FIDELIS = Decimal("0.30")   # la Fidelis, cea de pe „Portofoliu” (`portofoliu.TINTA`)
ACTIUNE, ETF, FIDELIS = "acțiune", "ETF", "Fidelis"
FARA_BID = "ultimul preț"
ATINSA, ATINSA_PARTIAL = "atinsă", "atinsă parțial"   # semnalul țintei (`Rand.tinta_atinsa`)
DIN_RAPORT, DIN_BVB = "raport", "bvb.ro"     # sursa cifrei unice de la P/E și P/BV (`alege`)

# Formulele, în cuvinte: tooltip-ul fiecărui cap de coloană și „Cum se calculează” din manual (`manual.formula`).
LEGENDA = (
    "PREȚ ACHIZIȚIE = totalul achiziției / cantitatea: ce te-a costat o bucată, cu toate comisioanele cumpărării; la "
    "Fidelis, prețul net mediu, fără dobânda strânsă și fără comision, ca LAST BID și BREAK-EVEN (la mouse, cel cu ele).",
    "TOTAL ACHIZIȚIE = ce ai plătit pe toată poziția, cu comisioanele: la acțiuni și ETF-uri, suma execuțiilor din "
    "contul brokerului; la Fidelis, prețul, dobânda plătită și comisionul, refăcute din calculator (la ban cu "
    "platforma).",
    "LAST BID = cea mai bună cerere de cumpărare din piață (bid), din contul brokerului, la ultima citire; la mouse, cantitatea ei. "
    "Fără bid, ultimul preț, cu „*”; cu „‹”, bid-ul cere mai puțin decât ai (valoarea se socotește tot la el).",
    "MIN / MAX 52S = cel mai mic și cel mai mare preț tranzacționat în ultimele 52 de săptămâni (364 de zile, până la "
    "ultima ședință din istoric), din minimul și maximul fiecărei ședințe, cu prețurile de dinaintea acțiunilor gratuite "
    "și a split-urilor ajustate ca la bvb.ro (× închiderea ajustată / închiderea zilei); la Fidelis, „—”.",
    "VALOARE NETĂ = cât încasezi dacă vinzi toată cantitatea la bid: cantitatea × bid − comisionul vânzării − fixul "
    "(acțiuni, ETF-uri) − impozitul pe câștig (3% după un an, 6% sub un an, din 2026; pe pierdere, zero); la Fidelis, "
    "cu dobânda la decontarea vânzării și cupoanele încasate, fără impozit.",
    "P/L NET = valoarea netă − totalul achiziției.",
    "P/L NET (%) = P/L net / totalul achiziției × 100.",
    "AZI (%) = cât s-a mișcat prețul în ultima ședință: (ultimul preț / închiderea ședinței dinainte − 1) × 100; în "
    "timpul ședinței, ultimul preț din contul brokerului, după ea, închiderea. Cifra gri: nu e din ședința de azi (la "
    "mouse, ziua ei). În ziua ex-dividend, scăderea dividendului intră în cifră (bvb.ro îl scade din referință).",
    "BREAK-EVEN = cel mai mic preț de vânzare, pe grila de 0,0001, la care P/L net ≥ 0, după toate costurile; la "
    "Fidelis, profitul din preț (operațional) ≥ 0: fără dobânda strânsă cât ai ținut titlul și fără cupoane. Verde: LAST BID ≥ break-even (vânzarea acum nu e pe pierdere); roșu: sub el.",
    "ZILE DEȚINUTE = zilele calendaristice de la cumpărare până azi, la cel mai vechi lot; cu mai multe cumpărări, "
    "„cel vechi–cel nou”. Impozitul pe câștig e 3% pe loturile ținute cel puțin 365 de zile și 6% sub (din 2026); "
    "verde: toate loturile peste un an; la Fidelis, fără impozit, numai numărătoarea.",
    "P/E = de câte ori se plătește profitul pe un an: capitalizarea bvb.ro / profitul net pe ultimele 12 luni al "
    "acționarilor companiei-mamă, din raportul cel mai nou al firmei (pe grup, când are filiale): profitul anului trecut "
    "+ profitul de la începutul anului − aceleași luni de anul trecut. O singură cifră, cea la zi; cifra bvb.ro numai "
    "când bvb.ro are un raport mai nou decât cel transcris (scris în manual). Pierdere: „—”.",
    "P/E FWD = capitalizarea bvb.ro / profitul net din bugetul aprobat de acționari pe "
    "anul în curs (BVC), al companiei singure; fără buget, „—”. Exercițiu, netestat: nu s-a încercat pe anii trecuți.",
    "P/BV = capitalizarea bvb.ro / capitalurile proprii ale acționarilor companiei-mamă, din același raport ca P/E; "
    "cifra bvb.ro numai când bvb.ro are capitaluri mai noi decât raportul transcris.",
    "D/E = datoriile (pe sub un an + pe peste un an) / capitalurile proprii, din ultimul raport anual al companiei "
    "singure (gradul de îndatorare; bvb.ro nu-l publică).",
    "DY (%) = DIVY-ul de pe bvb.ro: dividendul brut pe „An dividend” / prețul × 100.",
    "ȚINTĂ (%) = P/L net dorit (la Fidelis, profitul din preț), în % din totalul achiziției: caseta de sus o pune pe toate rândurile, caseta rândului "
    "numai pe el; la pornire, 5% la acțiuni și ETF-uri, 0,30% la Fidelis.",
    "CÂȘTIG ȚINTĂ = câștigul net, în lei, dacă vinzi toată cantitatea la PREȚ VÂNZARE: încasarea netă la prețul acela "
    "(după comisioane și impozit) − totalul achiziției; la Fidelis, profitul din preț, fără dobândă și cupoane. "
    "E ținta × totalul, plus cei câțiva bani pe care îi adaugă pasul "
    "de preț; jos, suma rândurilor.",
    "PREȚ VÂNZARE = cel mai mic preț limită, pe grila de 0,0001, la care P/L net ≥ ținta × totalul achiziției, după "
    "comisioane și impozit; la Fidelis, profitul din preț ≥ ținta × totalul achiziției, fără dobânda strânsă și fără "
    "cupoane (ca în calculator). Rândul verde, cu „✓”: ținta e atinsă, LAST BID ≥ PREȚ VÂNZARE pentru toată cantitatea; "
    "„✓‹”: prețul ajunge, dar bid-ul cere mai puțin decât ai. Fără bid în piață, niciun semnal.",
    "Sus: CASH = banii pe care îi mai poți folosi acum la un ordin nou (cash − ordinele de cumpărare active); CASH "
    "BLOCAT = ordinele de cumpărare + cumpărările nedecontate; INVESTIT = Σ totalul achiziției; VALOARE NETĂ = cashul "
    "din cont + Σ valoarea netă a pozițiilor; DEPUNERI și RETRAGERI, din lista operațiilor din cont; P/L CONT = valoarea "
    "netă − depunerile, în lei și în % din depuneri (în valoarea netă intră și cupoanele încă neplătite ale titlurilor "
    "vândute după data de referință: cine ține titlul la ea primește cuponul întreg); dedesubt, din ce se compune: pozițiile deschise = Σ valoarea "
    "netă − Σ totalul achiziției (totalul tabelului) și operațiile încheiate = cashul din cont + cupoanele de încasat + "
    "investit − depunerile "
    "(vânzările, cupoanele și dividendele încasate, rămase în cash).",
)


@dataclass(frozen=True)
class Variatie:
    """AZI (%): ultimul preț al ultimei ședințe cu preț, față de închiderea ședinței dinainte."""
    zi: date
    pret: Decimal
    zi_ref: date
    ref: Decimal

    @property
    def pc(self) -> Decimal:
        return (self.pret / self.ref - 1) * 100


def variatia_zilei(zi: date | None, pret: Decimal | None, inchideri) -> Variatie | None:
    """AZI (%) (cererea autorului, 24.11.2026: „evoluția din cursul zilei de tranzacționare […] dintr-un ochi”): `pret`,
    ultimul preț al zilei `zi` (din API în timpul ședinței, altfel închiderea), față de cea mai nouă închidere de
    dinainte de `zi` din `inchideri` ((ziua, închiderea), …). None fără una din ele."""
    if zi is None or pret is None:
        return None
    ref = max(((z, c) for z, c in inchideri if z < zi and c), default=None, key=lambda x: x[0])
    return Variatie(zi, pret, ref[0], ref[1]) if ref else None


def _variatie_fidelis(x) -> Variatie | None:
    """La Fidelis, închiderile din istoricul BVB al emisiunii, numai pe piața REGT (ca graficul)."""
    if not x.ultimul:
        return None
    try:
        zile = exercitiu_sub_piata.zile_bursa_reg(istoric_lipit.incarca(x.simbol))
    except (OSError, ValueError):
        return None
    return variatia_zilei(x.ultimul[0], x.ultimul[1], ((z.zi, z.inchidere) for z in zile))


def formula(inceput: str) -> str:
    return next(x for x in LEGENDA if x.startswith(inceput))


@dataclass(frozen=True)
class Rand:
    simbol: str
    nume: str
    fel: str                          # ACTIUNE, ETF sau FIDELIS
    cantitate: int
    total: Decimal | None             # totalul achiziției
    bid: Decimal | None
    bid_cant: int | None              # None: fără bid, prețul e ultimul preț
    bid_sursa: str                    # „bid” sau FARA_BID, cu ziua
    valoare: Decimal | None           # încasarea netă la bid
    break_even: Decimal | None
    tinta: Decimal
    pret_tinta: Decimal | None
    pe: Decimal | None = None
    pbv: Decimal | None = None
    de: Decimal | None = None
    dy: Decimal | None = None
    pe_din: str = ""                  # de unde vin P/E și P/BV (`alege`): DIN_RAPORT sau DIN_BVB; "" fără cifră
    pbv_din: str = ""
    zi_raport: date | None = None     # sfârșitul perioadei raportului transcris, când cifra e din el
    pe_fwd: Decimal | None = None     # P/E FWD: capitalizarea bvb.ro / profitul bugetat pe anul în curs
    an_fwd: int | None = None         # anul bugetului
    extreme: object = None            # Extreme pe 52 de săptămâni (`extreme_52`); None la Fidelis și fără istoric
    castig_tinta: Decimal | None = None   # P/L net la prețul țintei, în lei (cererea autorului, 17.11.2026)
    azi: object = None                # Variatie a ultimei ședințe (`variatia_zilei`; autorul, 24.11.2026); None fără preț
    cumparari: tuple = ()             # ((ziua, cantitatea), …), loturile ținute, pentru ZILE DEȚINUTE (autorul, 24.11.2026)
    zi_calcul: date | None = None     # ziua față de care se numără zilele
    pret_net: Decimal | None = None   # la Fidelis, prețul net mediu, fără dobânda strânsă și fără comision (datoria 35)
    lipsa: str = ""                   # de ce nu se calculează
    det: dict = field(default_factory=dict, compare=False, repr=False)   # obiectele calculului, pentru `pas_cu_pas`

    @property
    def pret_achizitie(self) -> Decimal | None:
        return None if self.total is None else self.total / self.cantitate

    @property
    def pret_afisat(self) -> Decimal | None:
        """PREȚ ACHIZIȚIE pe tabel: la Fidelis, prețul net, fără dobândă, comparabil cu LAST BID și BREAK-EVEN (autorul,
        datoria 35: 106,6970 cu dobânda, lângă 100,1505, cerea în aparență 106,70 la vânzare); altfel, cu comisioanele."""
        return self.pret_net if self.fel == FIDELIS and self.pret_net is not None else self.pret_achizitie

    @property
    def pl(self) -> Decimal | None:
        return None if self.valoare is None or self.total is None else self.valoare - self.total

    @property
    def pl_pc(self) -> Decimal | None:
        return None if self.pl is None or not self.total else self.pl / self.total * 100

    @property
    def zile_loturi(self) -> tuple:
        """Zilele calendaristice de la fiecare cumpărare până la `zi_calcul`, de la cel mai vechi lot."""
        if not self.cumparari or self.zi_calcul is None:
            return ()
        return tuple(sorted(((self.zi_calcul - z).days for z, _ in self.cumparari), reverse=True))

    @property
    def zile(self) -> int | None:
        """ZILE DEȚINUTE: ale celui mai vechi lot."""
        return self.zile_loturi[0] if self.zile_loturi else None

    @property
    def peste_an(self) -> bool | None:
        """True: toate loturile au cel puțin un an (cota mică la impozit); False: niciunul; None: amestecat sau fără."""
        z = self.zile_loturi
        if not z:
            return None
        sus = [x >= impozit_actiuni.ZILE_AN for x in z]
        return True if all(sus) else False if not any(sus) else None

    @property
    def peste_break_even(self) -> bool | None:
        """Bid-ul (sau ultimul preț) față de break-even (autorul, 24.11.2026: verde când e atins sau depășit, roșu când
        nu); None fără una din cifre."""
        if self.bid is None or self.break_even is None:
            return None
        return self.bid >= self.break_even

    @property
    def bid_partial(self) -> bool:
        return self.bid_cant is not None and self.bid_cant < self.cantitate

    @property
    def tinta_atinsa(self) -> str:
        """Semnalul țintei (cererea autorului, 17.11.2026; mai târziu, poate, alerte): ATINSA când un cumpărător din
        piață dă acum cel puțin PREȚ VÂNZARE pentru toată cantitatea (bid ≥ prețul țintei, cantitatea bid-ului ≥ a
        ta); ATINSA_PARTIAL când prețul ajunge, dar bid-ul cere mai puțin; "" altfel. Fără bid real (ultimul preț),
        niciun semnal: nu e nimeni care să cumpere."""
        if self.bid is None or self.bid_cant is None or self.pret_tinta is None or self.bid < self.pret_tinta:
            return ""
        return ATINSA_PARTIAL if self.bid_partial else ATINSA


@dataclass(frozen=True)
class Extreme:
    """Minimul și maximul pe 52 de săptămâni, ajustate; `brut_*` și `factor_*`: cifrele zilei, pentru manual."""
    minim: Decimal
    zi_minim: date
    maxim: Decimal
    zi_maxim: date
    de_la: date                       # prima ședință din fereastră
    pana: date                        # ultima
    sedinte: int
    ajustate: int                     # ședințe cu factorul de ajustare ≠ 1
    brut_minim: Decimal
    factor_minim: Decimal
    brut_maxim: Decimal
    factor_maxim: Decimal


SAPTAMANI_52 = timedelta(days=364)


def extreme_52(zile, azi: date | None = None) -> Extreme | None:
    """Ședințele din cele 364 de zile care se încheie la ultima ședință din istoric (cel mult `azi`), cu minim și maxim
    (zilele numai din seria ajustată nu au); prețul ajustat = prețul zilei × închiderea ajustată / închiderea. None fără
    nicio ședință."""
    zz = [z for z in zile if z.minim is not None and z.inchidere and (azi is None or z.data <= azi)]
    if not zz:
        return None
    pana = zz[-1].data
    zz = [z for z in zz if z.data > pana - SAPTAMANI_52]

    def factor(z) -> Decimal:
        return z.inchidere_ajustata / z.inchidere

    lo = min(zz, key=lambda z: z.minim * factor(z))
    hi = max(zz, key=lambda z: z.maxim * factor(z))
    q = lambda x: x.quantize(PAS, rounding="ROUND_HALF_UP")
    return Extreme(q(lo.minim * factor(lo)), lo.data, q(hi.maxim * factor(hi)), hi.data, zz[0].data, pana, len(zz),
                   sum(1 for z in zz if z.inchidere_ajustata != z.inchidere), lo.minim, factor(lo), hi.maxim,
                   factor(hi))


def fel(simbol: str, lista) -> str:
    if simbol in lista or univers.FIDELIS.match(simbol):
        return FIDELIS
    return ETF if simbol.upper().endswith("ETF") else ACTIUNE


def cel_mai_mic(pl, dorit: Decimal, pornire: Decimal | None) -> Decimal | None:
    """Cel mai mic preț S = k × 0,0001, k ≥ 1, cu pl(S) ≥ dorit; pl e nedescrescătoare în S. None peste 10 milioane."""
    hi = max(int((pornire or Decimal(1)) / PAS), 1)
    while pl(hi * PAS) < dorit:
        hi *= 2
        if hi * PAS > 10_000_000:
            return None
    lo = 0                            # pl(0) nu se cere: invariantul e pl(lo) < dorit, cu lo = 0 ca santinelă
    while hi - lo > 1:
        mij = (lo + hi) // 2
        if pl(mij * PAS) >= dorit:
            hi = mij
        else:
            lo = mij
    return hi * PAS


def tinta_rand(simbol: str, fel_: str, tinte: dict, toate: Decimal | None) -> Decimal:
    if simbol in tinte:
        return tinte[simbol]
    if toate is not None:
        return toate
    return TINTA_FIDELIS if fel_ == FIDELIS else TINTA_ACTIUNI


def _bid(d: dict, simbol: str, ultimul: tuple | None) -> tuple:
    """(prețul, cantitatea sau None, sursa): bid-ul din API; fără el, ultimul preț (ziua, prețul), marcat."""
    b = d.get("bid", {}).get(simbol)
    if b:
        return Decimal(b["pret"]), int(b["cantitate"]), "bid"
    if ultimul:
        return ultimul[1], None, f"{FARA_BID}, {ultimul[0]:%d.%m.%Y}"
    return None, None, "fără bid și fără ultimul preț"


def indicatori(f, azi: date, bvb=None) -> dict:
    """DY de pe bvb.ro (`bvb`, rândul din `indicatori_bvb`; fără rând, None), D/E din fișă (bvb.ro nu-l publică):
    gradul de îndatorare din ultimul raport anual publicat. P/E și P/BV: `alege`."""
    an = max((a for a in f.ani if a.publicat and a.publicat <= azi), key=lambda a: a.an, default=None)
    return {"de": an.grad if an else None, "dy": bvb.divy if bvb else None}


def alege(b, rez) -> dict:
    """P/E și P/BV, o singură cifră fiecare (decizia autorului, 16.11.2026: „rămâne doar o cifră, cea corectă și la
    zi”): din raportul transcris (`rezultate_la_zi`, partea acționarilor companiei-mamă), cu capitalizarea bvb.ro,
    când raportul e cel puțin la fel de nou ca data bvb.ro a cifrei; altfel cifra bvb.ro. Pierderea sau capitalurile
    negative din raport: None („—”). Fără rândul bvb.ro (fără capitalizare): nimic."""
    if b is None:
        return {}
    if not b.capitalizare:
        return {"pe": b.per, "pbv": b.pbv, "pe_din": DIN_BVB, "pbv_din": DIN_BVB}

    def una(data_bvb, din_bvb, numitor):
        if rez is not None and (data_bvb is None or rez.sfarsit >= data_bvb):
            return (b.capitalizare / numitor if numitor > 0 else None), DIN_RAPORT
        return din_bvb, DIN_BVB
    pe, pe_din = una(b.data_per, b.per, rez.profit_12_luni if rez else 0)
    pbv, pbv_din = una(b.data_capitaluri, b.pbv, rez.capitaluri if rez else 0)
    return {"pe": pe, "pbv": pbv, "pe_din": pe_din, "pbv_din": pbv_din,
            "zi_raport": rez.sfarsit if DIN_RAPORT in (pe_din, pbv_din) else None}


def anticipat(b, buget) -> dict:
    """P/E FWD (`bugete.pe_anticipat`), pe capitalizarea bvb.ro a rândului."""
    pe = bugete.pe_anticipat(b.capitalizare if b else None, buget)
    return {"pe_fwd": pe, "an_fwd": buget.an} if pe is not None else {}


def _al_titlului(f, d: dict, azi: date, bvb, rezultate, bugete_) -> tuple:
    """Ce ține de titlu, nu de poziție: bid-ul, rândul bvb.ro, raportul, bugetul și indicatorii."""
    ultimul = (f.ultimul.zi, f.ultimul.pret) if f.ultimul else None
    bid, bid_cant, sursa = _bid(d, f.simbol, ultimul)
    b, rez = (bvb or {}).get(f.simbol), (rezultate or {}).get(f.simbol)
    buget = bugete.al_anului(bugete_ or {}, f.simbol, azi)
    ind = indicatori(f, azi, b) | alege(b, rez) | anticipat(b, buget) | {"extreme": extreme_52(f.zile, azi)}
    return bid, bid_cant, sursa, b, rez, buget, ind


def capul(f, d: dict, azi: date | None = None, bvb: dict | None = None, rezultate: dict | None = None,
          bugete_: dict | None = None) -> dict:
    """Capul paginii companiei (autorul, 16.11.2026): LAST BID, MIN / MAX 52S, P/E, P/E FWD, P/BV, DY — din aceleași
    funcții ca rândul primei pagini, deci aceleași cifre; merge și pe o acțiune neținută."""
    azi = azi or date.today()
    bvb = bvb if bvb is not None else indicatori_bvb.incarca()[1]
    rezultate = rezultate if rezultate is not None else rezultate_la_zi.incarca()
    bugete_ = bugete_ if bugete_ is not None else bugete.incarca()
    bid, bid_cant, sursa, *_, ind = _al_titlului(f, d, azi, bvb, rezultate, bugete_)
    return {"bid": bid, "bid_cant": bid_cant, "bid_sursa": sursa, **ind}


def _pl_actiune(f, azi: date):
    """P/L net la vânzarea întregii poziții la prețul S, azi: comisioanele, fixul și impozitul (`fisa_actiune.vanzarea`)."""
    poz = f.pozitie
    return lambda s: fisa_actiune.vanzarea(f.profil, poz.cantitate, poz.platit, poz.executii[0].zi, poz.curs_vanzare, s,
                                           azi, azi)[4]


def tinta_actiune(f, tinta: Decimal, azi: date | None = None) -> tuple:
    """(prețul de vânzare, P/L net dorit) pentru ținta în % din totalul achiziției, pe pagina companiei (autorul,
    16.11.2026: „calculatorul de procente pentru vânzare, cum e pe prima pagină”): aceeași căutare ca pe rândul
    primei pagini, deci același preț. Fără poziție: (None, None)."""
    if f.pozitie is None:
        return None, None
    dorit = tinta / 100 * f.pozitie.platit
    return cel_mai_mic(_pl_actiune(f, azi or date.today()), dorit, f.pozitie.break_even), dorit


def _castig(pl, pret: Decimal | None) -> Decimal | None:
    """P/L net la prețul țintei, la ban: suma care rămâne în cont (cererea autorului, 17.11.2026: „suma nominală
    netă”, ca să nu socotească el procentul pe deținere)."""
    return None if pret is None else Decimal(pl(pret)).quantize(BAN, rounding="ROUND_HALF_UP")


def rand_actiune(x, d: dict, fel_: str, tinta: Decimal, azi: date, bvb: dict | None = None,
                 rezultate: dict | None = None, bugete_: dict | None = None) -> Rand:
    """Rândul unei acțiuni sau al unui ETF, din fișa lui."""
    try:
        f = fisa_actiune.construieste(x.simbol, d, azi)
    except ValueError as ex:
        return Rand(x.simbol, x.nume, fel_, x.cantitate, x.investit, None, None, "", None, None, tinta, None,
                    lipsa=str(ex))
    bid, bid_cant, sursa, b, rez, buget, ind = _al_titlului(f, d, azi, bvb, rezultate, bugete_)
    ind["azi"] = variatia_zilei(f.ultimul.zi if f.ultimul else None, f.ultimul.pret if f.ultimul else None,
                                ((z.data, z.inchidere) for z in f.zile))
    ind["zi_calcul"] = azi
    poz = f.pozitie
    if poz is None:
        return Rand(x.simbol, x.nume or f.nume, fel_, x.cantitate, x.investit, bid, bid_cant, sursa, None, None, tinta,
                    None, **ind, lipsa="; ".join(f.lipsuri) or "fără execuțiile cumpărării în API")
    ind["cumparari"] = tuple((e.zi, e.cantitate) for e in poz.executii)

    pl = _pl_actiune(f, azi)
    total = poz.platit
    pret_tinta = cel_mai_mic(pl, tinta / 100 * total, poz.break_even)
    return Rand(x.simbol, x.nume or f.nume, fel_, x.cantitate, total, bid, bid_cant, sursa,
                None if bid is None else (total + pl(bid)).quantize(BAN, rounding="ROUND_HALF_UP"), cel_mai_mic(pl, Decimal(0), poz.break_even), tinta,
                pret_tinta, **ind, castig_tinta=_castig(pl, pret_tinta),
                det={"fisa": f, "poz": poz, "pl": pl, "azi": azi, "bvb": b, "rez": rez, "buget": buget})


def _pret_net(x) -> Decimal | None:
    """Prețul net mediu al titlului Fidelis: Σ cantitate × net / Σ cantitate pe tranșe, sau netul cumpărării unice."""
    if x.loturi:
        return sum(q * n for _, n, q in x.loturi) / sum(q for _, _, q in x.loturi)
    return x.pret


def rand_fidelis(x, p, tinta: Decimal, d: dict, calendar, lista, azi: date | None = None) -> Rand:
    """Rândul unui titlu Fidelis: calculatorul la prețul de vânzare, în ședința vânzării."""
    bid, bid_cant, sursa = _bid(d, x.simbol, x.ultimul[:2] if x.ultimul else None)
    cumparari = (tuple((z, q) for z, _, q in x.loturi) if x.loturi else ((x.zi, x.cantitate),) if x.zi else ())
    noi = {"azi": _variatie_fidelis(x), "cumparari": cumparari, "zi_calcul": azi or date.today(),
           "pret_net": _pret_net(x)}
    if x.calcul is None or x.pret is None:
        return Rand(x.simbol, x.nume, FIDELIS, x.cantitate, x.investit, bid, bid_cant, sursa, None, None, tinta, None,
                    lipsa=x.lipsa or "fără calcul", **noi)

    def calcul(s: Decimal):
        if x.loturi:
            return calculator.calculeaza_loturi(x.loturi, s, simbol=x.simbol, zi_vanzare=p.zi_vanzare,
                                                calendar=calendar, lista=lista)
        return calculator.calculeaza(x.cantitate, x.pret, s, simbol=x.simbol, zi=x.zi, zi_vanzare=p.zi_vanzare,
                                     calendar=calendar, lista=lista)

    def rezultat(s: Decimal):
        return calcul(s).variante[0].rezultat

    total = x.calcul.variante[0].cumparare.total.quantize(BAN, rounding="ROUND_HALF_UP")   # cum o ia platforma

    def pl(s: Decimal) -> Decimal:
        r_ = rezultat(s)
        return (r_.vanzare.total + r_.cupoane).quantize(BAN, rounding="ROUND_HALF_UP") - total

    def din_pret(s: Decimal) -> Decimal:
        # profitul operațional: din preț, după comisioane, fără dobânda strânsă și fără cupoane — break-even-ul Fidelis
        # exclude dobânda (deciziile închise (private), 2.11.2026); cu dobânda, ținta ieșea mai jos, iar R3610A, vândut la ținta
        # de 0,30% pe 18.11.2026, a dat 0,00 din preț (autorul: „am vândut în pierdere operațională”)
        return Decimal(rezultat(s).din_pret).quantize(BAN, rounding="ROUND_HALF_UP")

    pornire = x.calcul.variante[0].break_even
    try:
        pret_tinta = cel_mai_mic(din_pret, tinta / 100 * total, pornire)
        return Rand(x.simbol, x.nume, FIDELIS, x.cantitate, total, bid, bid_cant, sursa,
                    None if bid is None else total + pl(bid), cel_mai_mic(din_pret, Decimal(0), pornire), tinta,
                    pret_tinta, castig_tinta=_castig(din_pret, pret_tinta),
                    det={"x": x, "calcul": calcul, "pl": pl, "din_pret": din_pret}, **noi)
    except ValueError as ex:
        return Rand(x.simbol, x.nume, FIDELIS, x.cantitate, total, bid, bid_cant, sursa, None, None, tinta, None,
                    lipsa=str(ex), **noi)


def randuri(d: dict, p, tinte: dict | None = None, toate: Decimal | None = None, azi: date | None = None,
            lista=None, calendar=None, bvb: dict | None = None, rezultate: dict | None = None,
            bugete_: dict | None = None) -> list:
    """Un rând pe poziție, în ordinea portofoliului (acțiunile, ETF-urile, Fidelis, fiecare după simbol). `bvb`:
    simbol → indicatorii bvb.ro; fără el, cei citiți ultima oară (`indicatori_bvb.incarca`)."""
    azi = azi or date.today()
    bvb = bvb if bvb is not None else indicatori_bvb.incarca()[1]
    rezultate = rezultate if rezultate is not None else rezultate_la_zi.incarca()
    bugete_ = bugete_ if bugete_ is not None else bugete.incarca()
    lista = lista if lista is not None else emisiuni.incarca()
    calendar = calendar or zile_bursa.incarca()
    tinte = tinte or {}
    rez = []
    for x in p.pozitii:
        f = fel(x.simbol, lista)
        t = tinta_rand(x.simbol, f, tinte, toate)
        rez.append(rand_fidelis(x, p, t, d, calendar, lista, azi) if f == FIDELIS else rand_actiune(x, d, f, t, azi, bvb, rezultate, bugete_))
    ordine = {ACTIUNE: 0, ETF: 1, FIDELIS: 2}
    return sorted(rez, key=lambda r: (ordine[r.fel], r.simbol))


@dataclass(frozen=True)
class Rezumat:
    cash: Decimal
    blocat: Decimal
    investit: Decimal
    valoare: Decimal | None           # cashul din cont + Σ valoarea netă
    depuneri: Decimal | None
    motiv: str = ""                   # de ce lipsește valoarea sau P/L-ul
    numerar: Decimal | None = None    # cashul din cont (cu ordinele deschise), cel din VALOARE NETĂ
    de_incasat: Decimal = Decimal(0)  # cupoanele titlurilor vândute după data de referință (`portofoliu.cupoane_de_incasat`)
    retrageri: Decimal = Decimal(0)   # Σ `Activity` „Out” în lei: banii scoși din cont nu mai sunt nici în cash

    @property
    def depus_net(self) -> Decimal | None:
        return None if self.depuneri is None else self.depuneri - self.retrageri

    @property
    def pl(self) -> Decimal | None:
        return None if self.valoare is None or self.depuneri is None or self.motiv else self.valoare - self.depus_net

    @property
    def pl_pc(self) -> Decimal | None:
        return None if self.pl is None or not self.depus_net else self.pl / self.depus_net * 100

    @property
    def pl_deschise(self) -> Decimal | None:
        """Totalul tabelului: Σ valoarea netă − Σ totalul achiziției (propunerea validată, 16.11.2026)."""
        return (None if self.pl is None or self.numerar is None else
                self.valoare - self.numerar - self.de_incasat - self.investit)

    @property
    def pl_incheiate(self) -> Decimal | None:
        """Restul P/L-ului contului: cashul din cont + cupoanele de încasat + investit − depunerile (vânzări, cupoane,
    dividende încasate; cupoanele titlurilor vândute după data de referință, încă neplătite)."""
        return None if self.pl_deschise is None else self.pl - self.pl_deschise


def rezumat(p, rr: list) -> Rezumat:
    investit = sum((r.total for r in rr if r.total is not None), Decimal(0))
    lipsa = [r.simbol for r in rr if r.valoare is None]
    valoare = None if lipsa else p.cash + p.de_incasat + sum((r.valoare for r in rr), Decimal(0))
    motiv = (f"fără valoarea netă la {', '.join(lipsa)}" if lipsa else
             "lipsesc depunerile: le dă numai API-ul brokerului" if p.depuneri is None else
             f"operații necunoscute în lista operațiilor din cont: {', '.join(p.necunoscute)}" if p.necunoscute else "")
    return Rezumat(p.disponibil, p.blocat, investit, valoare, p.depuneri, motiv, p.cash, p.de_incasat, p.retrageri)


# --- Calculul pas cu pas, pe cifrele autorului (cererea lui din 15.11.2026: „care sunt acele comisioane, cum ai ajuns
# la cifra aia? trebuie explicat, văzut cifrele în formulă”): manualul îl arată sub formula fiecărei coloane. Cifrele
# vin din aceleași obiecte ca tabelul (`Rand.det`), deci nu pot spune altceva decât el. ---

def _n(x, z: int = 2, semn: bool = False) -> str:
    from mymoneylab.raport import _n as n
    return "—" if x is None else n(x, z, semn)


def _pc(rata: Decimal) -> str:
    return _n(rata * 100, 2) + "%"


def _zi(z) -> str:
    return f"{z:%d.%m.%Y}" if z else "—"


def _dobanda(pret: Decimal, pe_titlu: Decimal, q: int, suma: Decimal) -> str:
    """Dobânda pe ordin, cum o socotește bursa: prețul + dobânda pe titlu, rotunjit la ban; dobânda folosită = acela
    − prețul (`costuri.brut_pe_titlu`)."""
    folosita = suma / q
    if folosita == pe_titlu:
        return f"{_n(q, 0)} × {_n(pe_titlu, 4)} = {_n(suma)} lei"
    return (f"{_n(pe_titlu, 4)} lei pe titlu; bursa rotunjește la ban prețul cu dobânda: {_n(pret, 4)} + "
            f"{_n(pe_titlu, 4)} = {_n(pret + folosita, 2)}, deci {_n(folosita, 4)} pe titlu × {_n(q, 0)} = {_n(suma)} lei")


def _total_actiune(r) -> list:
    f, poz = r.det["fisa"], r.det["poz"]
    profil = f.profil
    linii = []
    for e, refacute in zip(poz.executii, poz.refacute):
        cr = next((c for c in refacute if c.diferenta(e) == 0), refacute[0])
        o = cr.ordin
        linii.append(f"Cumpărarea din {_zi(e.zi)}: {_n(e.cantitate, 0)} × {_n(e.pret, 4)} lei = {_n(o.valoare)} lei "
                     "(valoarea)")
        linii.append(f"  + comisionul brokerului {_pc(profil.rata(False))} × {_n(o.valoare)} = {_n(o.comision)} lei")
        if o.fix:
            linii.append(f"  + comisionul fix {_n(profil.fix_eur, 2)} euro × {_n(cr.curs.valoare, 4)} lei/euro (cursul "
                         f"BNR publicat pe {_zi(cr.curs.publicat)}) = {_n(o.fix)} lei")
        elif profil.fix_eur:
            linii.append("  + comisionul fix: 0, fiindcă e a doua parte a aceluiași ordin (fixul se ia o dată pe ordin)")
        if o.asf:
            linii.append(f"  + taxa ASF {_pc(profil.asf_cumparare)} × {_n(o.valoare)} = {_n(o.asf)} lei")
        linii.append(f"  = {_n(o.total)} lei refăcut; în cont s-au luat {_n(e.suma)} lei (diferența "
                     f"{_n(cr.diferenta(e), 2, True)})")
    linii.append(f"TOTAL ACHIZIȚIE = suma luată din cont = {_n(poz.platit)} lei")
    return linii


def _total_fidelis(r) -> list:
    x = r.det["x"]
    c = x.calcul
    parti = c.loturi or (c,)
    linii = []
    for k in parti:
        o = k.variante[0].cumparare
        rata = k.profil.rata(k.aceeasi_zi)
        linii.append(f"Cumpărarea din {_zi(k.zi)}: {_n(k.cantitate, 0)} × {_n(k.pret, 4)} lei (prețul net) = "
                     f"{_n(o.valoare)} lei")
        linii.append(f"  + dobânda strânsă de la ultimul cupon, plătită vânzătorului (decontarea pe "
                     f"{_zi(k.decontare)}): {_dobanda(k.pret, k.dobanda, k.cantitate, o.dobanda)}")
        linii.append(f"  + comisionul brokerului {_pc(rata)} × ({_n(o.valoare)} + {_n(o.dobanda)}) = {_n(o.comision)} lei")
        if o.fix:
            linii.append(f"  + comisionul fix = {_n(o.fix)} lei")
        linii.append(f"  = {_n(o.total)} lei")
    linii.append(f"TOTAL ACHIZIȚIE = {_n(r.total)} lei")
    return linii


def _valoare_actiune(r, pret: Decimal, eticheta: str) -> list:
    f, poz, azi = r.det["fisa"], r.det["poz"], r.det["azi"]
    vanz, castig, cota, imp, net = fisa_actiune.vanzarea(f.profil, poz.cantitate, poz.platit, poz.executii[0].zi,
                                                         poz.curs_vanzare, pret, azi, azi)
    zile = (azi - poz.executii[0].zi).days
    linii = [f"{_n(poz.cantitate, 0)} × {_n(pret, 4)} lei ({eticheta}) = {_n(vanz.valoare)} lei",
             f"  − comisionul brokerului {_pc(f.profil.rata(False))} × {_n(vanz.valoare)} = {_n(vanz.comision)} lei"]
    if vanz.fix:
        linii.append(f"  − comisionul fix {_n(f.profil.fix_eur, 2)} euro × {_n(poz.curs_vanzare.valoare, 4)} lei/euro "
                     f"(cursul BNR publicat pe {_zi(poz.curs_vanzare.publicat)}) = {_n(vanz.fix)} lei")
    linii.append(f"  = încasezi {_n(vanz.total)} lei")
    linii.append(f"câștigul pentru impozit = {_n(vanz.total)} − {_n(poz.platit)} (ce ai plătit) = {_n(castig, 2, True)} lei")
    if castig > 0:
        linii.append(f"impozitul = {_pc(cota)} × {_n(castig)} = {_n(imp)} lei (cota {_pc(cota)}: ai cumpărat pe "
                     f"{_zi(poz.executii[0].zi)}, acum {cu_de(zile, 'zile', 'zi')}; sub 365 de zile, cota mare)")
    else:
        linii.append(f"impozitul = 0 lei: pe pierdere nu se plătește (cota ar fi {_pc(cota)})")
    linii.append(f"= {_n(vanz.total - imp)} lei rămân în cont, la ban "
                 f"{_n((vanz.total - imp).quantize(BAN, rounding='ROUND_HALF_UP'))} lei")
    return linii


def _valoare_fidelis(r, pret: Decimal, eticheta: str) -> list:
    c = r.det["calcul"](pret)
    rz = c.variante[0].rezultat
    o = rz.vanzare
    rata = c.profil.rata(c.aceeasi_zi)
    linii = [f"{_n(r.cantitate, 0)} × {_n(pret, 4)} lei ({eticheta}, prețul net) = {_n(o.valoare)} lei",
             f"  + dobânda strânsă până la decontarea vânzării ({_zi(c.decontare_vanzare)}), pe care ți-o plătește "
             f"cumpărătorul: {_dobanda(pret, c.dobanda_vanzare, r.cantitate, o.dobanda)}",
             f"  − comisionul brokerului {_pc(rata)} × ({_n(o.valoare)} + {_n(o.dobanda)}) = {_n(o.comision)} lei"]
    if o.fix:
        linii.append(f"  − comisionul fix = {_n(o.fix)} lei")
    linii.append(f"  = încasezi {_n(o.total)} lei")
    if rz.cupoane:
        linii.append(f"  + cupoanele încasate cât ai ținut titlul: {_n(rz.cupoane)} lei")
    linii.append(f"fără impozit: câștigul din titlurile de stat nu se impozitează")
    linii.append(f"= {_n(o.total + rz.cupoane)} lei, la ban {_n((o.total + rz.cupoane).quantize(BAN, rounding='ROUND_HALF_UP'))}"
                 " lei")
    return linii


def _valoare(r, pret, eticheta) -> list:
    return (_valoare_fidelis if r.fel == FIDELIS else _valoare_actiune)(r, pret, eticheta)


def _din_pret_fidelis(r, pret: Decimal) -> list:
    """Profitul din preț (operațional) la `pret`: încasarea cu cupoanele − totalul achiziției − dobânda câștigată cât ai
    ținut titlul; break-even-ul și ținta Fidelis se socotesc pe el (deciziile închise (private), 2.11.2026)."""
    rz = r.det["calcul"](pret).variante[0].rezultat
    return [f"din care dobânda câștigată cât ai ținut titlul (dobânda la vânzare − dobânda plătită la cumpărare, "
            f"plus cupoanele): {_n(rz.dobanda)} lei; ea nu intră în țintă",
            f"profitul din preț (operațional) = {_n(rz.net)} (P/L net, cu dobânda) − {_n(rz.dobanda)} (dobânda) = "
            f"{_n(rz.din_pret, 2, True)} lei"]


def _verificare(r, s: Decimal, dorit: Decimal) -> list:
    fid = r.fel == FIDELIS
    pl, ce = (r.det["din_pret"], "profitul din preț") if fid else (r.det["pl"], "P/L net")
    return [f"proba: la {_n(s, 4)}, {ce} = {_n(pl(s), 6, True)} lei, cel puțin {_n(dorit, 2, True)}; "
            f"la {_n(s - PAS, 4)} (cu 0,0001 mai jos), {ce} = {_n(pl(s - PAS), 6, True)} lei, sub "
            f"{_n(dorit, 2, True)} — deci {_n(s, 4)} e cel mai mic preț bun"]


def _bvb(r, cheie: str) -> list:
    """P/E, P/BV, DY: întâi calculul cifrei de pe pagină (`alege`: din raport sau de pe bvb.ro), apoi, pentru
    comparație, cealaltă sursă și calculul nostru pe compania singură."""
    b = r.det.get("bvb")
    if b is None:
        return [f"{r.simbol} nu e în tabelul „Indicatori” de pe bvb.ro citit (sau tabelul nu s-a citit încă): „—”"]
    citit = indicatori_bvb.incarca()[0]
    linii = [f"de pe bvb.ro, pagina „Indicatori”, citită {citit.replace('T', ' la ')}; cifrele pe "
             f"{indicatori_bvb.TIP.get(b.tip, b.tip)}",
             f"capitalizarea = {_n(b.capitalizare, 0)} lei (prețul de închidere × numărul de acțiuni)"]
    if cheie == "pp_pe":
        linii += ([f"P/E = {_n(b.per)}, pe 12 luni până la {_zi(b.data_per)}",
                   f"deci profitul net pe 12 luni = {_n(b.capitalizare, 0)} / {_n(b.per)} ≈ {_n(b.profit, 0)} lei "
                   "(bvb.ro nu-l scrie; iese din cele două cifre)"] if b.per is not None else
                  ["P/E: celulă goală pe bvb.ro"])
    elif cheie == "pp_pbv":
        linii += ([f"capitalurile proprii la {_zi(b.data_capitaluri)} = {_n(b.capitaluri, 0)} lei",
                   f"P/BV = {_n(b.capitalizare, 0)} / {_n(b.capitaluri, 0)} = "
                   f"{_n(b.capitalizare / b.capitaluri, 4)}, pe bvb.ro {_n(b.pbv)}"] if b.pbv is not None else
                  ["P/BV: celulă goală pe bvb.ro"])
    else:
        if b.divy is None:
            return linii + ["DIVY: celulă goală pe bvb.ro"]
        return linii + [f"DIVY = {_n(b.divy)}%, din dividendul pe {b.an_dividend}"]
    mf = ["", "pentru comparație, calculul nostru pe compania singură (formularele MF):"] + _indicator(r, cheie)
    raport = _din_raport(r, cheie)
    if (r.pe_din if cheie == "pp_pe" else r.pbv_din) == DIN_RAPORT:
        return (["pe pagină: cifra din raportul cel mai nou (decizia autorului, 16.11.2026: o singură cifră, cea "
                 "corectă și la zi)"] + raport + ["", "pentru comparație (nu apare pe pagină):"] + linii + mf)
    return (["pe pagină: cifra bvb.ro, " + ("fiindcă bvb.ro are un raport mai nou decât cel transcris; de transcris "
                                            "raportul nou" if raport else "fiindcă niciun raport nu e transcris")]
            + linii + raport + mf)


def _din_raport(r, cheie: str) -> list:
    """Calculul din raportul transcris cel mai nou (`rezultate_la_zi`), la P/E și P/BV: partea acționarilor
    companiei-mamă."""
    b, x = r.det.get("bvb"), r.det.get("rez")
    if x is None or b is None or cheie not in ("pp_pe", "pp_pbv"):
        return []
    grup = "grupului, partea acționarilor companiei-mamă" if x.tip == "C" else "companiei"
    linii = ["", f"din raportul {grup}, la {_zi(x.sfarsit)} (publicat pe {_zi(x.publicat)}; {x.sursa}):"]
    if cheie == "pp_pe":
        if x.luni == 12:
            linii.append(f"profitul net pe an = {_n(x.profit_12_luni, 0)} lei")
        else:
            linii.append(f"profitul net pe 12 luni = {_n(x.profit_an_trecut, 0)} (anul trecut) + "
                         f"{_n(x.profit_perioada, 0)} (primele {x.luni} luni de anul acesta) − "
                         f"{_n(x.profit_perioada_an_trecut, 0)} (aceleași luni de anul trecut) = "
                         f"{_n(x.profit_12_luni, 0)} lei")
        linii.append(f"P/E = {_n(b.capitalizare, 0)} / {_n(x.profit_12_luni, 0)} = "
                     f"{_n(b.capitalizare / x.profit_12_luni)}" if x.profit_12_luni > 0 else
                     "pierdere pe 12 luni: P/E nu are sens („—”)")
    else:
        linii.append(f"P/BV = {_n(b.capitalizare, 0)} / {_n(x.capitaluri, 0)} (capitalurile proprii) = "
                     f"{_n(b.capitalizare / x.capitaluri)}" if x.capitaluri > 0 else
                     "capitaluri proprii negative: P/BV nu are sens („—”)")
    return linii


def _anticipat(r) -> list:
    """P/E FWD: capitalizarea bvb.ro / profitul bugetat, cu sursa bugetului și ziua lui; alături, P/E-ul de pe pagină."""
    b, x, azi = r.det.get("bvb"), r.det.get("buget"), r.det["azi"]
    if x is None:
        return [f"niciun buget aprobat pe {azi.year} transcris pentru {r.simbol} (fișierele din `date/piata/bugete/`): "
                "„—”"]
    linii = [f"profitul net bugetat pe {x.an} = {_n(x.profit_net, 0)} lei (bugetul companiei, aprobat de acționari; "
             f"sursa: {x.sursa}, din {_zi(x.data)})"]
    if b is None or not b.capitalizare:
        return linii + ["capitalizarea bvb.ro lipsește: „—”"]
    linii.append(f"capitalizarea = {_n(b.capitalizare, 0)} lei (de pe bvb.ro, aceeași ca la P/E)")
    if r.pe_fwd is None:
        return linii + ["profitul bugetat e zero sau pierdere: P/E FWD nu are sens („—”)"]
    linii.append(f"P/E FWD = {_n(b.capitalizare, 0)} / {_n(x.profit_net, 0)} = {_n(r.pe_fwd)}")
    pe = r.pe if r.pe_din else b.per                  # P/E-ul de pe pagină (`alege`)
    if pe is not None:
        sens = ("negativ, deci pierdere pe ultimele 12 luni: bugetul așteaptă profit" if pe <= 0 else
                "mai mic: bugetul așteaptă un profit mai mare decât cel din ultimele 12 luni" if r.pe_fwd < pe else
                "mai mare: bugetul așteaptă un profit mai mic decât cel din ultimele 12 luni")
        linii.append(f"față de P/E-ul de pe pagină, {_n(pe)}: {sens}")
        grup = (r.det.get("rez").tip if r.pe_din == DIN_RAPORT and r.det.get("rez") else b.tip) == "C"
        if grup:
            linii.append("atenție: bugetul e al companiei singure, P/E-ul al grupului; nu se compară la virgulă")
    return linii + ["exercițiu, netestat: că P/E FWD ajută la forecast nu s-a încercat pe anii trecuți"]


def _indicator(r, cheie: str) -> list:
    f, azi = r.det["fisa"], r.det["azi"]
    per = f.per_azi
    cap = per.capitalizare
    linii = []
    if cheie in ("pp_pe", "pp_pbv"):
        if cap is None:
            return ["capitalizarea nu se poate calcula: lipsește numărul de acțiuni din buletinul BVB"]
        linii.append(f"capitalizarea = {_n(per.pret.pret, 4)} lei (ultimul preț, {_zi(per.pret.zi)}) × "
                     f"{_n(per.actiuni, 0)} acțiuni = {_n(cap, 0)} lei")
    if cheie == "pp_pe":
        if per.profit is None:
            return linii + ["profitul pe 12 luni lipsește: formularele firmei nu sunt citite"]
        sfarsit, profit, sursa = per.profit
        linii.append(f"profitul pe ultimele 12 luni = {_n(profit, 0)} lei ({sursa}, până la {_zi(sfarsit)})")
        linii.append(f"P/E = {_n(cap, 0)} / {_n(profit, 0)} = {_n(per.valoare)}" if per.valoare is not None else
                     "pierdere: P/E nu are sens, firma nu produce profit (pe ecran, „—”)")
        return linii
    an = max((a for a in f.ani if a.publicat and a.publicat <= azi), key=lambda a: a.an, default=None)
    if cheie in ("pp_pbv", "pp_de") and an is None:
        return linii + ["niciun raport anual publicat, citit"]
    if cheie == "pp_pbv":
        linii.append(f"capitalurile proprii la 31.12.{an.an} = {_n(an.capitaluri, 0)} lei (raportul anual, publicat pe "
                     f"{_zi(an.publicat)})")
        linii.append(f"P/BV = {_n(cap, 0)} / {_n(an.capitaluri, 0)} = {_n(cap / an.capitaluri)}")
        return linii
    if cheie == "pp_de":
        if an.grad is None:
            return [f"datoriile din raportul pe {an.an} nu sunt citite"]
        return [f"datoriile pe sub un an la 31.12.{an.an} = {_n(an.datorii_scurt, 0)} lei",
                f"datoriile pe peste un an = {_n(an.datorii_lung, 0)} lei",
                f"capitalurile proprii = {_n(an.capitaluri, 0)} lei (raportul anual, publicat pe {_zi(an.publicat)})",
                f"D/E = ({_n(an.datorii_scurt, 0)} + {_n(an.datorii_lung, 0)}) / {_n(an.capitaluri, 0)} = {_n(an.grad)}"]
    if cheie == "pp_dy":
        pret = f.ultimul.pret if f.ultimul else None
        dd = [x for x in f.dividende if azi - timedelta(days=365) < x.data_ex <= azi]
        linii = [f"dividend cu data ex {_zi(x.data_ex)}: {_n(x.brut, 4)} lei brut pe acțiune" for x in dd]
        if not dd:
            linii.append(f"niciun dividend cu data ex între {_zi(azi - timedelta(days=364))} și {_zi(azi)}")
        suma = sum((x.brut for x in dd), Decimal(0))
        linii.append(f"DY = {_n(suma, 4)} / {_n(pret, 4)} (ultimul preț) × 100 = {_n(suma / pret * 100) if pret else '—'}%")
        return linii
    return linii


def _extreme(r) -> list:
    """MIN / MAX 52S: fereastra, ziua și prețul fiecăruia, ajustarea când există, locul bid-ului între ele."""
    e = r.extreme
    if e is None:
        return [f"fără ședințe cu minim și maxim în istoricul {r.simbol}: „—”"]
    linii = [f"ședințele din ultimele 52 de săptămâni: {e.sedinte}, de la {_zi(e.de_la)} la {_zi(e.pana)} (istoricul "
             f"BVB, `date/piata/bvb/actiuni/{r.simbol}.csv`, minimul și maximul fiecărei ședințe)"]
    for nume, val, zi, brut, f in (("MIN", e.minim, e.zi_minim, e.brut_minim, e.factor_minim),
                                   ("MAX", e.maxim, e.zi_maxim, e.brut_maxim, e.factor_maxim)):
        cel = "cel mai mic minim" if nume == "MIN" else "cel mai mare maxim"
        if f == 1:
            linii.append(f"{nume} = {cel} = {_n(val, 4)} lei, pe {_zi(zi)}")
        else:
            linii.append(f"{nume} = {cel} = {_n(brut, 4)} lei pe {_zi(zi)} × factorul de ajustare {_n(f, 6)} "
                         f"= {_n(val, 4)} lei")
    if e.ajustate:
        linii.append(f"{e.ajustate} ședințe sunt de dinaintea unor acțiuni gratuite sau a unui split: prețurile lor se "
                     "înmulțesc cu închiderea ajustată / închiderea zilei (seria ajustată brokerului), ca să se compare "
                     "cu prețul de azi, ca la bvb.ro („pe baza prețurilor ajustate”)")
    if r.bid is not None and e.maxim > e.minim:
        loc = (r.bid - e.minim) / (e.maxim - e.minim) * 100
        linii.append(f"LAST BID {_n(r.bid, 4)} e cu {_n((r.bid / e.minim - 1) * 100)}% peste minim și cu "
                     f"{_n((1 - r.bid / e.maxim) * 100)}% sub maxim: la {_n(loc, 0)}% din drumul de la minim la maxim")
    return linii


def _azi(r) -> list:
    v = r.azi
    if v is None:
        return [f"{r.simbol}: fără ultimul preț sau fără o închidere dinainte în istoric"]
    return [f"ultimul preț: {_n(v.pret, 4)} lei, {_zi(v.zi)}; închiderea ședinței dinainte: {_n(v.ref, 4)} lei, "
            f"{_zi(v.zi_ref)}", f"AZI (%) = ({_n(v.pret, 4)} / {_n(v.ref, 4)} − 1) × 100 = {_n(v.pc, 2, True)}%"]


def _zile(r) -> list:
    if not r.cumparari or r.zi_calcul is None:
        return [f"{r.simbol}: ziua cumpărării nu se știe"]
    linii = []
    for z, q in sorted(r.cumparari):
        n = (r.zi_calcul - z).days
        cota = "" if r.fel == FIDELIS else (" — cel puțin un an, cota mică" if n >= impozit_actiuni.ZILE_AN
                                            else " — sub un an, cota mare")
        linii.append(f"{_n(q, 0)} bucăți cumpărate pe {_zi(z)}: {_n(n, 0)} zile până pe {_zi(r.zi_calcul)}{cota}")
    if r.fel == FIDELIS:
        linii.append("titlurile de stat Fidelis nu plătesc impozit pe câștig: zilele sunt numai numărătoarea")
    return linii


def pas_cu_pas(cheie: str, r) -> list:
    """Rândurile calculului unei coloane, pe rândul `r` al tabelului; [] unde coloana nu are calcul."""
    if cheie == "pp_azi":
        return _azi(r)
    if cheie == "pp_zile":
        return _zile(r)
    if r.lipsa and cheie not in ("pp_simbol", "pp_cant", "pp_min_max"):
        return [f"{r.simbol}: nu se calculează — {r.lipsa}"]
    if cheie == "pp_simbol":
        return [f"{r.simbol} = {r.nume or 'titlu de stat Fidelis'} ({r.fel})"]
    if cheie == "pp_cant":
        return [f"{_n(r.cantitate, 0)} bucăți, cum le arată contul brokerului"]
    if cheie == "pp_min_max":
        if r.fel == FIDELIS:
            return ["la titlurile de stat, „—”: prețul lor se mișcă puțin și după alte reguli (dobânda, scadența)"]
        return _extreme(r)
    total = _total_fidelis(r) if r.fel == FIDELIS else _total_actiune(r)
    if cheie == "pp_total":
        return total
    if cheie == "pp_pret_ach":
        cu = f"{_n(r.total)} / {_n(r.cantitate, 0)} = {_n(r.pret_achizitie, 4)} lei"
        if r.fel != FIDELIS or r.pret_net is None:
            return total + [f"PREȚ ACHIZIȚIE = {cu}"]
        return total + [f"PREȚ ACHIZIȚIE = prețul net mediu, fără dobânda strânsă și fără comision = {_n(r.pret_net, 4)} "
                        "lei: ca LAST BID și BREAK-EVEN, care sunt și ele prețuri fără dobândă",
                        f"cu dobânda și comisionul: TOTAL ACHIZIȚIE / cantitate = {cu}"]
    if cheie == "pp_bid":
        if r.bid_cant is None:
            return [f"fără bid în piață la citire: se ia {r.bid_sursa}, {_n(r.bid, 4)} lei"]
        return [f"bid = {_n(r.bid, 4)} lei, pentru {_n(r.bid_cant, 0)} bucăți (tu ai {_n(r.cantitate, 0)})"
                + (": cumpărătorul ia mai puțin decât ai" if r.bid_partial else "")]
    if r.bid is None:
        return ["fără bid și fără ultimul preț"]
    if cheie == "pp_valoare":
        return _valoare(r, r.bid, "bid") + [f"VALOARE NETĂ = {_n(r.valoare)} lei"]
    if cheie in ("pp_pl", "pp_pl_pc"):
        # cererea autorului (15.11.2026): „nu văd cifrele, cum ai calculat” — scăderea, cu amândouă cifrele refăcute
        linii = (["1. Cât ai plătit (TOTAL ACHIZIȚIE):"] + total + ["", "2. Cât încasezi dacă vinzi acum, la bid "
                 "(VALOARE NETĂ):"] + _valoare(r, r.bid, "bid") + [f"VALOARE NETĂ = {_n(r.valoare)} lei", "",
                 "3. Diferența:", f"P/L NET = {_n(r.valoare)} (valoarea netă) − {_n(r.total)} (totalul achiziției) = "
                 f"{_n(r.pl, 2, True)} lei" + (" (pierdere)" if r.pl < 0 else " (câștig)" if r.pl > 0 else "")])
        if cheie == "pp_pl_pc":
            linii.append(f"P/L NET (%) = {_n(r.pl, 2, True)} / {_n(r.total)} × 100 = {_n(r.pl_pc, 2, True)}%")
        return linii
    if cheie == "pp_be":
        linii = []
        if r.fel != FIDELIS:
            poz, profil = r.det["poz"], r.det["fisa"].profil
            fix = profil.fix_eur * poz.curs_vanzare.valoare
            linii.append(f"BREAK-EVEN = (ce ai plătit + comisionul fix al vânzării) / (cantitatea × (1 − comisionul "
                         f"vânzării)) = ({_n(poz.platit)} + {_n(fix)}) / ({_n(poz.cantitate, 0)} × "
                         f"{_n(1 - profil.rata(False), 4)}) = {_n(r.break_even, 4)} (în sus, la 0,0001)")
            linii.append("impozitul nu-l mută: la câștig zero, impozitul e zero")
        else:
            linii.append("la Fidelis, prețul se caută: cel mai mic preț la care profitul din preț, după comisioane, e "
                         "cel puțin zero; dobânda strânsă cât ai ținut titlul nu intră (deciziile închise (private), 2.11.2026)")
        return linii + _verificare(r, r.break_even, Decimal(0)) + ["la break-even:"] + _valoare(
            r, r.break_even, "break-even") + (_din_pret_fidelis(r, r.break_even) if r.fel == FIDELIS else [])
    if cheie == "pp_tinta":
        dorit = r.tinta / 100 * r.total
        return [f"ținta = {_n(r.tinta)}% din {_n(r.total)} lei = {_n(dorit)} lei câștig net, după toate costurile"
                + ("; la Fidelis, din preț, fără dobânda strânsă și fără cupoane" if r.fel == FIDELIS else "")]
    if cheie == "pp_castig_tinta":
        if r.pret_tinta is None or r.castig_tinta is None:
            return ["fără preț de vânzare, fără câștig"]
        dorit = r.tinta / 100 * r.total
        if r.fel == FIDELIS:
            castig = (_din_pret_fidelis(r, r.pret_tinta)[:1]
                      + [f"CÂȘTIG ȚINTĂ = profitul din preț = {_n(r.det['pl'](r.pret_tinta), 2, True)} (încasarea netă, "
                         f"cu cupoanele, − totalul achiziției) − {_n(r.det['calcul'](r.pret_tinta).variante[0].rezultat.dobanda)} "
                         f"(dobânda) = {_n(r.castig_tinta, 2, True)} lei"])
        else:
            castig = [f"CÂȘTIG ȚINTĂ = {_n(r.total + r.castig_tinta)} (încasarea netă) − {_n(r.total)} (totalul "
                      f"achiziției) = {_n(r.castig_tinta, 2, True)} lei"]
        return ([f"vrei {_n(r.tinta)}% × {_n(r.total)} = {_n(dorit)} lei câștig net"
                 + (" din preț" if r.fel == FIDELIS else "") + f"; prețul care ți-l dă: PREȚ "
                 f"VÂNZARE {_n(r.pret_tinta, 4)}", "dacă vinzi toată cantitatea la el:"]
                + _valoare(r, r.pret_tinta, "prețul țintei")
                + castig + [
                   f"cu {_n(r.castig_tinta - dorit, 2, True)} lei peste ținta exactă: prețul urcă din 0,0001 în 0,0001, "
                   "iar cel mai mic preț bun trece puțin peste ea"])
    if cheie == "pp_pret_tinta":
        if r.pret_tinta is None:
            return ["prețul nu se găsește sub 10 milioane de lei"]
        dorit = r.tinta / 100 * r.total
        linii = [f"vrei {_n(r.tinta)}% × {_n(r.total)} = {_n(dorit)} lei câștig net"]
        if r.fel != FIDELIS:
            poz, profil = r.det["poz"], r.det["fisa"].profil
            fix = profil.fix_eur * poz.curs_vanzare.valoare
            _, _, cota, _, _ = fisa_actiune.vanzarea(profil, poz.cantitate, poz.platit, poz.executii[0].zi,
                                                     poz.curs_vanzare, r.pret_tinta, r.det["azi"], r.det["azi"])
            linii.append(f"înainte de impozit îți trebuie {_n(dorit)} / (1 − {_pc(cota)}) = {_n(dorit / (1 - cota))} lei")
            linii.append(f"PREȚ VÂNZARE ≈ ({_n(poz.platit)} + {_n(fix)} + {_n(dorit / (1 - cota))}) / "
                         f"({_n(poz.cantitate, 0)} × {_n(1 - profil.rata(False), 4)}) = {_n(r.pret_tinta, 4)} (în sus, la "
                         "0,0001; impozitul se rotunjește la ban)")
        return linii + _verificare(r, r.pret_tinta, dorit) + ["la prețul acesta:"] + _valoare(
            r, r.pret_tinta, "prețul țintei") + (_din_pret_fidelis(r, r.pret_tinta) if r.fel == FIDELIS else [])
    if cheie in ("pp_pe", "pp_pe_fwd", "pp_pbv", "pp_de", "pp_dy"):
        if r.fel == FIDELIS:
            return ["la titlurile de stat nu există: statul nu are profit, avere netă sau dividende de acțiune"]
        if cheie == "pp_pe_fwd":
            return _anticipat(r)
        return _indicator(r, cheie) if cheie == "pp_de" else _bvb(r, cheie)
    return []


def pas_cu_pas_sus(cheie: str, p, rr: list, z) -> list:
    """Calculul unei casete de sus, pe tot contul."""
    if cheie == "pp_cash":
        return [f"cashul din cont = {_n(p.cash)} lei", f"  − ordinele de cumpărare deschise = {_n(p.ordine_blocate)} lei",
                f"CASH = {_n(p.disponibil)} lei"]
    if cheie == "pp_blocat":
        return [f"ordinele de cumpărare deschise = {_n(p.ordine_blocate)} lei",
                f"  + cumpărările încă nedecontate = {_n(p.nedecontat)} lei", f"CASH BLOCAT = {_n(p.blocat)} lei"]
    if cheie == "pp_investit":
        return [f"{r.simbol}: {_n(r.total)} lei" for r in rr if r.total is not None] + [
            f"INVESTIT = {_n(z.investit)} lei"]
    if cheie == "pp_valoare_neta":
        return [f"cashul din cont: {_n(p.cash)} lei"] + [
            f"  + cuponul de încasat {c.simbol}: {c.cantitate} × {_n(c.suma / c.cantitate)} = {_n(c.suma)} lei (vândut "
            f"după data de referință {_zi(c.referinta)}; se plătește pe {_zi(c.plata)})" for c in p.cupoane_de_incasat] + [
            f"  + {r.simbol}: {_n(r.valoare)} lei" for r in rr] + [
            f"VALOARE NETĂ = {_n(z.valoare)} lei" if z.valoare is not None else z.motiv]
    if cheie == "pp_depuneri":
        return [f"{_zi(zi)}: {_n(s)} lei" for zi, s in (p.lista_depuneri or ())] + [f"DEPUNERI = {_n(p.depuneri)} lei"]
    if cheie == "pp_retrageri":
        r, n = p.lista_retrageri or (), len(p.alte_operatii or ()) - len(p.lista_retrageri or ())
        return (([f"{_zi(zi)}: {_n(s)} lei" for zi, s in r] + [f"RETRAGERI = {_n(p.retrageri)} lei"]) if r else
                ["nicio retragere în lista operațiilor din cont"]) + ([f"{n} operații necunoscute în cont"] if n else [])
    if cheie == "pp_pl_total":
        if z.pl is None:
            return [z.motiv]
        return (["1. Cât ai, dacă vinzi tot acum (VALOARE NETĂ):"] + pas_cu_pas_sus("pp_valoare_neta", p, rr, z) +
                ["", "2. Cât ai depus (DEPUNERI):"] + pas_cu_pas_sus("pp_depuneri", p, rr, z) +
                (["", "   Cât ai scos (RETRAGERI):"] + pas_cu_pas_sus("pp_retrageri", p, rr, z) +
                 [f"BANII PUȘI = {_n(z.depuneri)} (depunerile) − {_n(z.retrageri)} (retragerile) = {_n(z.depus_net)} lei"]
                 if z.retrageri else []) + ["", "3. Diferența:"] + [
                f"P/L CONT = {_n(z.valoare)} (valoarea netă) − {_n(z.depus_net)} "
                f"({'banii puși' if z.retrageri else 'depunerile'}) = {_n(z.pl, 2, True)} lei",
                f"în procente: {_n(z.pl, 2, True)} / {_n(z.depus_net)} × 100 = {_n(z.pl_pc, 2, True)}%"] +
                _compunerea(z, rr))
    return []


def _compunerea(z, rr: list) -> list:
    """P/L CONT, desfăcut în ce stă în pozițiile de acum și ce s-a încheiat deja (propunerea validată, 16.11.2026)."""
    if z.pl_deschise is None:
        return []
    val = z.valoare - z.numerar - z.de_incasat
    cup = f" + cupoanele de încasat {_n(z.de_incasat)}" if z.de_incasat else ""
    return ["", "4. Din ce se compune (de aceea diferă de totalul tabelului):",
            f"pozițiile deschise = Σ valoarea netă {_n(val)} − Σ totalul achiziției {_n(z.investit)} = "
            f"{_n(z.pl_deschise, 2, True)} lei (totalul tabelului de jos)",
            f"operațiile încheiate = cashul din cont {_n(z.numerar)}{cup} + investit {_n(z.investit)} − "
            f"{'banii puși' if z.retrageri else 'depunerile'} {_n(z.depus_net)} = {_n(z.pl_incheiate, 2, True)} lei (vânzările încheiate, cupoanele și dividendele "
            "încasate, rămase în cash)",
            f"P/L CONT = {_n(z.pl_deschise, 2, True)} {'+' if z.pl_incheiate >= 0 else '−'} {_n(abs(z.pl_incheiate))} "
            f"= {_n(z.pl, 2, True)} lei"]
