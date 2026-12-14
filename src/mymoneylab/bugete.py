"""Bugetele aprobate ale firmelor (BVC, bugetul de venituri și cheltuieli): P/E FWD (forward P/E) din ele și, pe fișa
firmei, „cât s-a făcut din buget până acum” (propunerea 4 a „cifrelor firmei”, validată de autor pe 22.11.2026,
un document de lucru privat).

P/E FWD: cererea autorului din 15.11.2026 („putem calcula forward PER-ul, PER-ul prognozat pentru viitor; l-aș pune pe
pagina principală”), propunerea un document de lucru privat, ultima secțiune, cu acordul lui.

**Ce înseamnă.** P/E-ul obișnuit împarte prețul firmei la profitul ei din ultimele 12 luni, deci la trecut. P/E-ul
anticipat îl împarte la profitul pe care firma și l-a propus pentru anul în curs, în bugetul aprobat de acționari.
Mai mic decât P/E-ul de acum: firma se așteaptă la un profit mai mare; mai mare: la unul mai mic.

**Sursa** (decisă de autor, un document de lucru privat): bugetele transcrise de agent în două fișiere, în lei:
  - `bugete-2026.csv`: raportul brokerului „Agregator BVC 2026” (21.04.2026), 31 de companii, cu proba pe totalurile
    raportului (`tests/test_bugete.py`); coloana „cifra de afaceri” a raportului e, la firmele de stat, veniturile
    totale sau cele din exploatare (SNN: 5.835.364 mii = veniturile totale din BVC; TEL: 7.416.684 mii = veniturile din
    exploatare);
  - `bugete-emitenti.csv`: din documentele firmei (bugetul supus adunării acționarilor și hotărârea ei, bvb.ro și
    site-ul firmei, păstrate lângă fișier), cu pagina; toate cele 13 din BET-NG, afară de PE (`FARA_BUGET`), CFH
    (fișa CFH, 3.12.2026: lipsește din raportul brokerului, iar bugetul ei are numai profitul brut; profitul net bugetat
    = profitul brut × (1 − 16%), hotărârea autorului, scrisă în sursa rândului), EAI (fișa EAI, 4.12.2026: la fel,
    pe grup) și ATB (fișa ATB, 4.12.2026: lipsește din raportul brokerului; bugetul inițial și cel rectificat, pe
    rânduri, cel rectificat ales de autor).
    Coloanele în plus: `baza` (grupul sau compania singură), `venit_ce` (ce rând de venituri dă bugetul: veniturile
    totale, cifra de afaceri…; cifra stă în `cifra_afaceri_bugetata`), `venit_anul_trecut` și `profit_anul_trecut`
    (realizatul pe anul dinainte, din același document, unde îl dă), `sursa_anul_trecut`, `venit_ca_pe_fisa` („da”:
    rândul de venituri e același cu „veniturile” din tabelele fișei, deci se poate compara cu ele), `profit_alta_baza`
    (de ce profitul bugetat nu se compară cu profitul din tabelele fișei; gol: se compară. Fișa SFG, 4.12.2026: bugetul
    e normalizat și fără IFRS 16, fișa e cu IFRS 16, deci 22,6 mil. pe 9 luni la 72,7 bugetat ar fi amestecat bazele).
Pe același simbol și an, rândul publicat mai târziu bate rândul mai vechi (un buget rectificat, documentul firmei față
de raportul brokerului), iar cel vechi rămâne în `inainte`: la o zi dinaintea rectificării se ia bugetul de atunci.

**P/E FWD** = capitalizarea bvb.ro (aceeași din care iese P/E-ul de alături) / profitul net bugetat pe anul
în curs. Numai bugetul anului lui `azi`, publicat până la `azi`; fără el, nimic (un buget de anul trecut nu se ia).
La un profit bugetat zero sau negativ, nu are sens: nimic, cu motivul.

**Cât s-a făcut din buget** (`realizare`): bugetul față de anul trecut și cât din el s-a realizat în perioada cea mai
nouă din rapoarte („gradul de realizare” = realizatul de la începutul anului / bugetul pe tot anul).
  - Anul trecut, pe baza bugetului: din documentul bugetului, unde îl dă; altfel profitul companiei singure din
    formularul MF (tabelul „Pe ani” al fișei), sau al grupului din perioadele cumulate (`pe_trimestre`).
  - Realizatul vine din `pe_trimestre.cumulate` (ca propunerile 1 și 2), pe baza P/E-ului. Când bugetul e al companiei
    singure și fișa al grupului, gradul se arată cu baza scrisă alături și cu diferența dintre grup și companie pe anul
    trecut (cât de mult contează baza). La venituri, gradul numai când rândul bugetului e același cu al fișei
    (`venit_ca_pe_fisa`) și baza e aceeași; altfel „—”: veniturile totale din BVC cuprind și veniturile financiare și
    alte venituri, pe care fișa nu le are.
  - La un profit bugetat zero sau negativ (pierdere), gradul n-are sens: „—”. La fel la un buget **aproape zero**:
    sub `APROAPE_ZERO` (1%) din profitul de anul trecut, de pe același rând (ATB pe 2026, rectificat: 11 mii lei față de
    51,8 mil., ar fi dat 2.239%; autorul, 4.12.2026: „fă cum recomanzi”). Pragul e numai de afișare: nu intră în scor.

**Ce nu acoperă** (de spus și pe pagină): la firmele de stat bugetele sunt prudente (TGN a realizat 111% din profitul
bugetat pe semestrul I 2026), deci P/E-ul anticipat iese mai mare decât va fi; un an nu curge egal pe trimestre
(energia face mai mult iarna), deci 75% după 9 luni nu înseamnă „exact pe drum”; spre sfârșitul anului, bugetul anului
în curs spune puțin despre ce urmează.
**Exercițiu, netestat:** că ajută la forecast nu s-a încercat pe anii trecuți (bugetele vechi nu sunt în depozit).
"""
import csv
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from pathlib import Path

APROAPE_ZERO = Decimal("0.01")   # bugetul sub 1% din anul trecut: gradul „—” (numai afișarea; autorul, 4.12.2026)
DOSAR = Path(__file__).resolve().parents[2] / "date" / "piata" / "bugete"
FISIERE = (DOSAR / "bugete-2026.csv", DOSAR / "bugete-emitenti.csv")   # al doilea bate primul, pe același simbol și an
COMPANIA, GRUPUL = "compania singură", "grupul"
FARA_BUGET = {   # firmele din BET-NG care nu publică buget, cu ce s-a căutat
    "PE": "Premier Energy PLC (companie din Cipru) nu supune un buget adunării acționarilor: nimic în hotărârile "
          "adunării din 10.06.2026 și nici în raportul anual 2025 (căutat pe 23.11.2026).",
}


@dataclass(frozen=True)
class Buget:
    simbol: str
    an: int
    cifra_afaceri: Decimal | None     # rândul de venituri al bugetului, numit în `venit_ce`
    profit_net: Decimal
    sursa: str
    data: date            # ziua de la care bugetul e public (raportul, sau hotărârea adunării)
    baza: str = ""                    # COMPANIA sau GRUPUL; gol în raportul brokerului (nespus)
    venit_ce: str = "cifra de afaceri"
    venit_anul_trecut: Decimal | None = None
    profit_anul_trecut: Decimal | None = None
    sursa_anul_trecut: str = ""
    venit_ca_pe_fisa: bool = False
    profit_alta_baza: str = ""        # de ce profitul fișei nu se compară cu bugetul (gol: se compară)
    inainte: "Buget | None" = None    # versiunea dinainte pe același an (bugetul inițial, înaintea rectificării)


def _d(x: str | None) -> Decimal | None:
    return Decimal(x) if x else None


def incarca(fisiere=FISIERE) -> dict[tuple[str, int], Buget]:
    """(simbol, an) → bugetul cel mai nou publicat (cu versiunile vechi în `inainte`); un rând stricat oprește
    citirea, cu fișierul și rândul numite."""
    rez = {}
    for cale in fisiere:
        try:
            f = open(cale, encoding="utf-8", newline="")
        except FileNotFoundError:
            continue
        with f:
            for i, r in enumerate(csv.DictReader(f), 2):
                try:
                    b = Buget(r["simbol"], int(r["an"]), _d(r["cifra_afaceri_bugetata"]),
                              Decimal(r["profit_net_bugetat"]), r["sursa"], date.fromisoformat(r["data_sursei"]),
                              r.get("baza") or "", r.get("venit_ce") or "cifra de afaceri",
                              _d(r.get("venit_anul_trecut")), _d(r.get("profit_anul_trecut")),
                              r.get("sursa_anul_trecut") or "", (r.get("venit_ca_pe_fisa") or "") == "da",
                              r.get("profit_alta_baza") or "")
                except (KeyError, ValueError, ArithmeticError) as ex:
                    raise ValueError(f"{Path(cale).name}, rândul {i}: {ex}") from ex
                if not b.sursa:
                    raise ValueError(f"{Path(cale).name}, rândul {i}: sursa e obligatorie")
                if b.baza not in ("", COMPANIA, GRUPUL):
                    raise ValueError(f"{Path(cale).name}, rândul {i}: baza „{b.baza}” nu e „{COMPANIA}” sau „{GRUPUL}”")
                vechi = rez.get((b.simbol, b.an))
                if vechi is not None and vechi.data > b.data:
                    raise ValueError(f"{Path(cale).name}, rândul {i}: {b.simbol} {b.an} e publicat înaintea rândului "
                                     "pe care îl înlocuiește; rândurile merg în ordinea publicării")
                rez[(b.simbol, b.an)] = replace(b, inainte=vechi)
    return rez


def al_anului(bugete: dict, simbol: str, azi: date) -> Buget | None:
    """Bugetul anului lui `azi`, cel mai nou dintre cele publice la `azi`."""
    b = bugete.get((simbol, azi.year))
    while b is not None and b.data > azi:
        b = b.inainte
    return b


def pe_anticipat(capitalizare: Decimal | None, b: Buget | None) -> Decimal | None:
    """Capitalizarea / profitul net bugetat; None fără buget, fără capitalizare sau la profit bugetat ≤ 0."""
    if b is None or not capitalizare or b.profit_net <= 0:
        return None
    return capitalizare / b.profit_net


# ── Cât s-a făcut din buget (propunerea 4) ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Rand:
    nume: str
    anul_trecut: Decimal | None
    buget: Decimal | None
    realizat: Decimal | None          # de la începutul anului, din `pe_trimestre`; None când nu se compară
    sursa_anul_trecut: tuple = ()     # (textul, adresa)

    @property
    def variatia(self) -> Decimal | None:
        """Bugetul față de anul trecut, în procente; None când anul trecut e zero, pierdere sau lipsește."""
        if self.buget is None or not self.anul_trecut or self.anul_trecut <= 0:
            return None
        return (self.buget - self.anul_trecut) * 100 / self.anul_trecut

    @property
    def aproape_zero(self) -> bool:
        """Bugetul e pozitiv, dar sub `APROAPE_ZERO` din anul trecut (pozitiv): procentul realizat n-ar spune nimic."""
        return (self.buget is not None and self.buget > 0 and bool(self.anul_trecut) and self.anul_trecut > 0
                and self.buget < self.anul_trecut * APROAPE_ZERO)

    @property
    def grad(self) -> Decimal | None:
        """Realizatul / bugetul pe tot anul, în procente; None la buget ≤ 0 (pierdere bugetată), la buget aproape zero
        sau fără realizat."""
        if self.realizat is None or self.buget is None or self.buget <= 0 or self.aproape_zero:
            return None
        return self.realizat * 100 / self.buget


@dataclass(frozen=True)
class Realizare:
    buget: Buget
    baza_fisei: str                   # baza P/E-ului, a perioadelor `pe_trimestre`
    luni: int | None                  # perioada realizatului (3, 6, 9, 12); None fără raport pe anul bugetului
    randuri: tuple                    # Rand: veniturile, profitul net
    sursa_realizat: tuple = ()        # (textul, adresa) perioadei realizate
    grup_companie: tuple | None = None  # (profitul grupului, al companiei, adresa formularului MF) pe anul trecut,
                                        # când bugetul și fișa au baze diferite

    @property
    def baza(self) -> str:
        return self.buget.baza or self.baza_fisei


def realizare(b: Buget, cumulate: dict, baza_fisei: str, ani=()) -> Realizare:
    """Bugetul `b` față de anul trecut și de realizatul din perioadele cumulate ale fișei (`pe_trimestre.cumulate`);
    `ani`: tabelul „Pe ani” al fișei (`fisa_actiune.An`), pentru profitul companiei singure de anul trecut."""
    per = {zi: c for zi, c in cumulate.items() if zi[:1].isdigit()}
    acum = [(zi, c) for zi, c in per.items() if int(zi[:4]) == b.an]
    c = max(acum)[1] if acum else None
    trecut = next((x for z, x in per.items() if int(z[:4]) == b.an - 1 and x["luni"] == 12), None)
    mf = next((a for a in ani if a.an == b.an - 1 and not a.grup), None)
    baza = b.baza or baza_fisei
    aceeasi = baza == baza_fisei
    doc = (b.sursa_anul_trecut, "")
    if b.profit_anul_trecut is not None:
        p_trecut, p_sursa = b.profit_anul_trecut, doc
    elif baza == COMPANIA and mf is not None:
        p_trecut, p_sursa = mf.profit, (f"profitul companiei singure pe {mf.an}, din formularul depus la Ministerul "
                                        "Finanțelor (tabelul „Pe ani”)", mf.pdf)
    elif aceeasi and trecut is not None:
        p_trecut, p_sursa = Decimal(trecut["profit"]), (f'anul {b.an - 1}: {trecut["sursa"]}', trecut.get("pdf", ""))
    else:
        p_trecut, p_sursa = None, ()
    venit = Rand(b.venit_ce, b.venit_anul_trecut, b.cifra_afaceri,
                 Decimal(c["venit"]) if c is not None and b.venit_ca_pe_fisa and aceeasi else None,
                 doc if b.venit_anul_trecut is not None else ())
    profit = Rand("profitul net", p_trecut, b.profit_net,
                  Decimal(c["profit"]) if c is not None and not b.profit_alta_baza else None, p_sursa)
    gc = None
    if baza == COMPANIA and baza_fisei == GRUPUL and trecut is not None and mf is not None:
        gc = (Decimal(trecut["profit"]), mf.profit, mf.pdf)
    return Realizare(b, baza_fisei, c["luni"] if c is not None else None, (venit, profit),
                     (c["sursa"], c.get("pdf", "")) if c is not None else (), gc)


def pe_fisa(simbol: str, ani=(), azi: date | None = None, bugete: dict | None = None, dosar=None):
    """Pentru fișă: `Realizare` pe bugetul anului lui `azi`, textul din `FARA_BUGET`, sau None (fără buget în date)."""
    from mymoneylab import trimestre
    b = al_anului(bugete if bugete is not None else incarca(), simbol, azi or date.today())
    if b is None:
        return FARA_BUGET.get(simbol)
    t = (trimestre.incarca(simbol, dosar) if dosar else trimestre.incarca(simbol)).get("pe_trimestre", {})
    return realizare(b, t.get("cumulate", {}), t.get("baza", GRUPUL), ani)
