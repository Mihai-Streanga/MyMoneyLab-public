"""Exercițiu, netestat: ordinul de cumpărare pus zilnic sub piață (`docs/Exercitii-teorie.md`, 6),
cu zilele edițiilor despărțite de celelalte (4).

Regula, pe fiecare emisiune, pe zilele cu tranzacții pe piața REGT:
  - referința zilei = prețul mediu din ziua precedentă cu tranzacții;
  - ordinul: cumpărare la referință × (1 − reducere);
  - se socotește executat dacă minimul zilei a coborât până la el și ziua are cel puțin
    `volum_minim(cantitate)` titluri: `VOLUM_MINIM`, sau cantitatea, dacă e mai mare (decizia autorului:
    volumul acoperă cantitatea; implicit 1 titlu, pe emisiunea aleasă de el). E o limită de sus: fișierul zilnic nu spune câte titluri s-au
    tranzacționat la minim, nici al câtelea ar fi fost ordinul la coadă;
  - vânzarea: la prețul mediu al primei zile cu tranzacții de după `orizont` zile, cel mult
    `PLAFON_IESIRE` zile mai târziu (ca în analiza manuală); fără o asemenea zi, cazul nu intră;
  - rezultatul pe titlu (comisionul e proporțional, deci % e același la orice cantitate): încasat − plătit, cu dobânda la decontarea T+2, cuponul dacă a fost
    încasat pe drum și comisionul profilului „Fidelis emis din 2025” pe valoarea cu dobândă, la
    ambele capete; în procente din cât s-a plătit. Vânzarea la prețul mediu e optimistă: un
    vânzător grăbit ar lua bid-ul.
Reperul: aceeași vânzare după o cumpărare la referință în fiecare zi cu cel puțin `VOLUM_MINIM`
titluri, fără condiția de execuție. Selecția adversă se vede așa: execuțiile sub piață câștigă mai
puțin decât reducerea plus reperul, fiindcă după ele prețul scade mai des decât după o zi oarecare.

Zilele ediției: de la `ZILE_INAINTE` zile înaintea subscrierii până în ultima ei zi; dobânzile se
anunță înainte de subscriere, iar ziua anunțului nu e în date.

Variantele: `REDUCERI` × `ORIZONTURI`, toate raportate, câte au fost încercate.

Comparația cu ținerea aceleiași emisiuni (`SPEC.md`, zona 6; `--tinere`): pentru fiecare cumpărare,
rezultatul vânzării dus pe an, ((1 + r) ^ (365 / zile) − 1), cu zilele între cele două decontări,
față de randamentul ținerii până la scadență de la același preț net (zona 3), cu comisionul de
cumpărare în prețul plătit și fără comision la scadență (neverificat). Ducerea pe an presupune că
banii se pot pune iar, la fel, după fiecare vânzare.
Tot acolo, ordinul pus în randament (`PRAGURI`): la randamentul referinței plus pragul, în puncte.
Și vânzarea la prag (`PRAGURI_VANZARE`), în fereastra de `FEREASTRA_VANZARE` zile.
Și ordinul pus seara pentru licitația de deschidere (ideea autorului, `REDUCERI_DESCHIDERE`): referința
e închiderea zilei precedente cu tranzacții („Pret referinta” de la broker, cea văzută seara), iar
ordinul se socotește executat dacă prețul de deschidere a coborât până la el, la prețul lui. Fișierul
zilnic nu spune dacă prima tranzacție a fost licitația; la licitație, prețul ar fi cel mult limita.

În euro (`--eur`, datoria 21): aceleași reguli pe emisiunile Fidelis în euro din 2025 (`piata("EUR")`: lista, calendarul
cu zilele TARGET2, profilul de cost în euro, istoricul din `istoric_bvb.DOSAR_EUR`); rezultatul e în euro. Alături, în
lei, la cursul BNR (zona 10) din ziua cumpărării și din ziua vânzării (`REGULA_CURS`): (1 + r) × curs la vânzare /
curs la cumpărare − 1, dus pe an la fel. Ziua cursului e o alegere a studiului, nu a contului: schimbul valutar real
se face la cursul băncii partenere brokerului (nepublicat) și când îl faci tu; ținerea în lei nu se poate calcula
(cursul de la scadență nu se știe), deci în lei nu e comparată.
"""
import dataclasses
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from statistics import median

from mymoneylab import costuri, curs_bnr, dobanda, emisiuni, istoric_bvb, istoric_lipit, randament, zile_bursa
from mymoneylab.costuri import BAZA_CU_DOBANDA
from mymoneylab.forma import cu_de, zi_ro

REDUCERI = (Decimal("0.0025"), Decimal("0.005"), Decimal("0.01"))
PRAGURI = (Decimal("0.1"), Decimal("0.25"), Decimal("0.5"), Decimal("1"))   # puncte de randament
PRAGURI_VANZARE = (Decimal("0.1"), Decimal("0.25"), Decimal("0.5"))           # sub randamentul cumpărării
REDUCERI_DESCHIDERE = (Decimal(0), Decimal("0.001"), Decimal("0.0025"), Decimal("0.005"), Decimal("0.01"))
FEREASTRA_VANZARE = 28
ORIZONTURI = (7, 28)
VOLUM_MINIM = 10
CANTITATE = 1                  # titluri, implicit; o alege autorul
PLAFON_IESIRE = 10
ZILE_INAINTE = 10
PROFIL = "fidelis_din_2025"
PROFIL_EUR = "fidelis_eur_din_2025"
REGULA_CURS = curs_bnr.IN_ZIUA   # cursul publicat în ziua tranzacției (sau ultimul de dinainte)


@dataclass(frozen=True)
class Caz:
    zi: date
    pret: Decimal          # prețul net de cumpărare
    rezultat: Decimal      # % din cât s-a plătit
    editie: bool | None    # ziua cumpărării cade în zilele unei ediții; None: înaintea edițiilor cunoscute
    vanzare: date
    fereastra: date | None = None   # vânzarea la prag: capătul ferestrei, pentru ducerea pe an
    la_prag: bool = False


@dataclass(frozen=True)
class Piata:
    moneda: str
    lista: dict
    calendar: object
    profil: object
    dosar: Path


def piata(moneda: str = "RON") -> Piata:
    """Ce schimbă moneda: lista, calendarul, profilul de cost, dosarul istoricului (datoria 21)."""
    if moneda == "EUR":
        return Piata(moneda, emisiuni.din_2025(emisiuni.incarca(emisiuni.FISIER_EUR), "EUR"),
                     zile_bursa.incarca(moneda="EUR"), costuri.incarca_profiluri(moneda="EUR")[PROFIL_EUR],
                     istoric_bvb.DOSAR_EUR)
    if moneda != "RON":
        raise ValueError(f"moneda {moneda!r}: RON sau EUR")
    return Piata(moneda, emisiuni.din_2025(emisiuni.incarca()), zile_bursa.incarca(),
                 costuri.incarca_profiluri()[PROFIL], istoric_bvb.DOSAR)


def in_lei(caz, cursuri, calendar) -> tuple:
    """(rezultatul în lei, %; pe an, %) al unui caz în euro, la cursul BNR din ziua cumpărării și a vânzării."""
    c = cursuri.curs("EUR", caz.zi, REGULA_CURS).valoare
    v = cursuri.curs("EUR", caz.vanzare, REGULA_CURS).valoare
    r = ((1 + caz.rezultat / 100) * v / c - 1) * 100
    return r, pe_an(calendar, dataclasses.replace(caz, rezultat=r))


def zile_bursa_reg(istoric) -> list:
    return sorted((z for z in istoric.zile if z.piata == dobanda.PIATA_BURSA), key=lambda z: z.zi)


def in_editie(zi: date, editii) -> bool | None:
    """None înaintea primei ediții cunoscute (`editii_fidelis.json` începe în aprilie 2026; istoricul în euro, în 2025):
    ziua nu se poate pune nici în ediție, nici în afara lor."""
    if not editii or zi < min(e.inceput for e in editii) - timedelta(days=ZILE_INAINTE):
        return None
    return any(e.inceput - timedelta(days=ZILE_INAINTE) <= zi <= e.sfarsit for e in editii)


def volum_minim(cantitate: int) -> int:
    """Volumul zilei de la care se socotește execuția: `VOLUM_MINIM`, sau cantitatea, dacă e mai mare."""
    return max(VOLUM_MINIM, cantitate)


def iesire(zile, i: int, orizont: int):
    termen = zile[i].zi + timedelta(days=orizont)
    for z in zile[i + 1:]:
        if z.zi >= termen:
            return z if z.zi <= termen + timedelta(days=PLAFON_IESIRE) else None
    return None


def rezultat(e, profil, calendar, zi_c: date, pret_c: Decimal, zi_v: date, pret_v: Decimal) -> Decimal:
    dec_c, dec_v = calendar.decontare(zi_c), calendar.decontare(zi_v)
    dob_c, dob_v = dobanda.dobanda_acumulata(e, dec_c), dobanda.dobanda_acumulata(e, dec_v)
    c = costuri.cumparare(profil, 1, pret_c, dobanda=dob_c, baza=BAZA_CU_DOBANDA)
    v = costuri.vanzare(profil, 1, pret_v, dobanda=dob_v, baza=BAZA_CU_DOBANDA)
    # cuponul e al cui ține titlul la data de referință: cumpărat înainte, vândut după ea
    p = dobanda.perioada(e, dec_c)
    tinut_peste_referinta = dec_v >= p.cupon or dobanda.perioada(e, dec_v).fara_cupon
    cupon = e.cupon_lei if (not p.fara_cupon and tinut_peste_referinta) else 0
    return (v.total + cupon - c.total) / c.total * 100


def pret_prag(e, calendar, zi: date, ref: Decimal, prag: Decimal) -> Decimal:
    """Prețul net la care titlul aduce cu `prag` puncte peste randamentul de la referință (zona 3)."""
    dec = calendar.decontare(zi)
    return randament.pret_net(e, randament.randament(e, ref, dec) + prag, dec)


def vanzare_la_prag(e, calendar, zile, i: int, pret_c: Decimal, prag_v: Decimal, v, cantitate: int = CANTITATE):
    """Ordinul de vânzare la randamentul cumpărării minus `prag_v` puncte, pus din ziua decontării
    cumpărării; executat la prețul lui în prima zi cu cel puțin `volum_minim` titluri al cărei maxim
    ajunge la el, până la ziua `v` a ieșirii. Neexecutat: vânzarea la prețul mediu din ziua `v`.
    Întoarce (ziua, prețul, la prag)."""
    dec_c = calendar.decontare(zile[i].zi)
    tinta = randament.randament(e, pret_c, dec_c) - prag_v
    for z in zile[i + 1:]:
        if z.zi >= v.zi:
            break
        if z.zi < dec_c or z.volum < volum_minim(cantitate):
            continue
        pret_v = randament.pret_net(e, tinta, calendar.decontare(z.zi))
        if z.maxim >= pret_v:
            return z.zi, pret_v, True
    return v.zi, v.mediu, False


def cazuri(e, istoric, calendar, editii, reducere: Decimal | None, orizont: int, profil,
           prag: Decimal | None = None, prag_v: Decimal | None = None, la_deschidere: bool = False,
           cantitate: int = CANTITATE):
    """Cazurile unei variante. `reducere` și `prag` None = reperul: cumpărare la referință, în fiecare
    zi. `prag`: ordinul pus la randamentul referinței plus `prag` puncte, în loc de `reducere`.
    `prag_v`: vânzarea la prag (`vanzare_la_prag`), cu ieșirea după `orizont` zile ca plasă; pe an,
    rezultatul se duce pe toată fereastra, fiindcă banii vânduți devreme așteaptă.
    `la_deschidere`: referința e închiderea precedentă, iar execuția se judecă pe prețul de deschidere."""
    zile = zile_bursa_reg(istoric)
    gasite, refuzate = [], []
    for i in range(1, len(zile)):
        z = zile[i]
        ref = zile[i - 1].inchidere if la_deschidere else zile[i - 1].mediu
        if z.volum < volum_minim(cantitate):
            continue
        v = iesire(zile, i, orizont)
        if v is None:
            continue
        try:
            if prag is not None:
                pret = pret_prag(e, calendar, z.zi, ref, prag)
            elif reducere is not None:
                pret = ref * (1 - reducere)
            else:
                pret = ref
            if la_deschidere:
                if z.deschidere > pret:
                    continue
            elif pret != ref and z.minim > pret:
                continue
            if prag_v is None:
                zi_v, pret_v, la_prag = v.zi, v.mediu, False
            else:
                zi_v, pret_v, la_prag = vanzare_la_prag(e, calendar, zile, i, pret, prag_v, v, cantitate)
            r = rezultat(e, profil, calendar, z.zi, pret, zi_v, pret_v)
        except ValueError as ex:
            refuzate.append((z.zi, str(ex)))
            continue
        gasite.append(Caz(z.zi, pret, r, in_editie(z.zi, editii), zi_v,
                          v.zi if prag_v is not None else None, la_prag))
    return gasite, refuzate


def pe_an(calendar, caz: Caz) -> Decimal:
    """Rezultatul cazului, în % pe an, compus, ACT/365 între decontări (ca randamentul, zona 3)."""
    zile = (calendar.decontare(caz.fereastra or caz.vanzare) - calendar.decontare(caz.zi)).days
    return ((1 + caz.rezultat / 100) ** (Decimal(dobanda.ZILE_AN) / zile) - 1) * 100


def tinere(e, profil, calendar, zi_c: date, pret_c: Decimal) -> Decimal:
    """Randamentul ținerii până la scadență de la prețul `pret_c`, cu comisionul de cumpărare plătit."""
    dec = calendar.decontare(zi_c)
    dob = dobanda.dobanda_acumulata(e, dec)
    c = costuri.cumparare(profil, 1, pret_c, dobanda=dob, baza=BAZA_CU_DOBANDA)
    return randament.randament(e, c.total - dob, dec)


def _comparatie(perechi):
    """perechi: (pe an, ținere). n, mediana pe an, mediana ținerii, mediana diferenței, % peste ținere."""
    if not perechi:
        return "        0         —         —         —      —"
    dif = [a - t for a, t in perechi]
    peste = sum(1 for d in dif if d > 0) * 100 / len(dif)
    return (f"{len(perechi):9d}  {median(a for a, _ in perechi):+8.3f}  {median(t for _, t in perechi):+8.3f}  "
            f"{median(dif):+8.3f}  {peste:5.1f}%")


# Capul tabelului „la deschidere” (B24): primul rând fără cifre al blocului, celulele despărțite la două spații.
CAP_TINERE = (f"  {'varianta':49s} {'durata':6s} {'cumpărări':>9s}  {'pe an':>8s}  {'ținerea':>8s}  {'diferența':>8s}  "
              f"peste ținere   refuzate; la prag")


# Capul studiului (B24, B52): câte un titlu pe fiecare coloană, nu unul pe trei („toate zilele (n med medie)”).
CAP_STUDIU = ("  varianta" + " " * 27 + "cumpărări  mediana  media  cumpărări în ediție  mediana în ediție  media în ediție  "
              "cumpărări în afara edițiilor  mediana în afara edițiilor  media în afara edițiilor")
CAP_LEI = "  cumpărări, în lei BNR  mediana, în lei BNR  media, în lei BNR"


def pe_cantitate(simboluri, cantitate: int) -> str:
    """Rândul care spune pe ce s-a rulat: emisiunile și cantitatea, cu volumul cerut."""
    n = len(simboluri)
    pe = simboluri[0] if n == 1 else f"{n} {'de ' if n % 100 >= 20 else ''}emisiuni"
    return (f"Pe {pe}, {cantitate} {'titlu' if cantitate == 1 else 'titluri'}: zilele cu volumul de cel puțin "
            f"{volum_minim(cantitate)} titluri (cantitatea sau {VOLUM_MINIM}, care e mai mare).")


def raport_tinere(simboluri, dosar=None, cantitate: int = CANTITATE, moneda: str = "RON") -> str:
    pt = piata(moneda)
    lista, calendar, profil, dosar = pt.lista, pt.calendar, pt.profil, dosar or pt.dosar
    editii = emisiuni.editii()
    cursuri = curs_bnr.incarca() if moneda == "EUR" else None
    lei = {}                       # (orizont, nume, ani) -> [(pe an în euro, pe an în lei)]
    cumparari = [("reper, la referință", None, None)]
    cumparari += [(f"sub piață {r * 100:.2f}%", r, None) for r in REDUCERI]
    variante = [(n, r, p, None, False) for n, r, p in cumparari]
    variante += [(f"randament +{p:.2f} p.", None, p, None, False) for p in PRAGURI]
    variante += [(f"{n}, vânzare −{pv:.2f} p.", r, p, pv, False) for n, r, p in cumparari for pv in PRAGURI_VANZARE]
    variante += [(f"la deschidere {r * 100:.2f}%", r, None, None, True) for r in REDUCERI_DESCHIDERE]
    la_prag = {}                   # (nume, ani) -> câte vânzări la prag
    perechi, refuzate = {}, {}     # (orizont, nume, ani) -> [(pe an, ținere)]; (orizont, nume) -> n
    for s in simboluri:
        if s not in lista:
            continue
        e, ist = lista[s].emisiune, istoric_lipit.incarca(s, dosar)
        for orizont in ORIZONTURI:
            for nume, reducere, prag, prag_v, deschidere in variante:
                if prag_v is not None and orizont != FEREASTRA_VANZARE:
                    continue
                cz, ref = cazuri(e, ist, calendar, editii, reducere, orizont, profil, prag, prag_v, deschidere,
                                 cantitate)
                for d in (emisiuni.ani(e), None):
                    la_prag[nume, d] = la_prag.get((nume, d), 0) + sum(c.la_prag for c in cz)
                refuzate[orizont, nume] = refuzate.get((orizont, nume), 0) + len(ref)
                for c in cz:
                    p = (pe_an(calendar, c), tinere(e, profil, calendar, c.zi, c.pret))
                    perechi.setdefault((orizont, nume, emisiuni.ani(e)), []).append(p)
                    perechi.setdefault((orizont, nume, None), []).append(p)
                    if cursuri is not None:
                        q = (p[0], in_lei(c, cursuri, calendar)[1])
                        lei.setdefault((orizont, nume, emisiuni.ani(e)), []).append(q)
                        lei.setdefault((orizont, nume, None), []).append(q)
    linii = ["Studiu descriptiv, netestat: vânzarea după orizont, dusă pe an, față de ținerea până la scadență de "
             "la același preț; % pe an, după comisioane. Toate variantele, pe tot istoricul: nu alege una și n-are "
             "perioadă de verificare.",
             "Coloane: câte cumpărări, mediana pe an, mediana ținerii, mediana diferenței (pe an − ținere), "
             "cât din cazuri trec de ținere; pe rândul „toate”, zilele refuzate (fără dobândă calculabilă).",
             pe_cantitate(simboluri, cantitate), "", CAP_TINERE]
    durate = sorted({k[2] for k in perechi if k[2] is not None})
    for orizont in ORIZONTURI:
        for nume, _, _, prag_v, _ in variante:
            if prag_v is not None and orizont != FEREASTRA_VANZARE:
                continue
            for d in (None, *durate):
                eticheta = "toate" if d is None else f"{d} ani"
                linii.append(f"  {cu_de(orizont, 'zile'):>10s}, {nume:40s} {eticheta:6s} "
                             f"{_comparatie(perechi.get((orizont, nume, d), []))}"
                             + (f"   ({refuzate.get((orizont, nume), 0)} refuzate)" if d is None else "")
                             + (f"   ({la_prag.get((nume, d), 0)} la prag)" if prag_v is not None else ""))
            linii.append("")
    if cursuri is not None:
        linii += _in_lei(lei, variante, durate)
    return "\n".join(linii)


def _in_lei(lei, variante, durate) -> list:
    linii = [f"În lei, la cursul BNR EUR/RON ({REGULA_CURS}) din ziua cumpărării și a vânzării; fără comparația cu "
             "ținerea. Coloane: câte cumpărări, mediana pe an în euro, mediana pe an în lei, mediana diferenței "
             "(lei − euro).", ""]
    for orizont in ORIZONTURI:
        for nume, _, _, prag_v, _ in variante:
            if prag_v is not None and orizont != FEREASTRA_VANZARE:
                continue
            for d in (None, *durate):
                pp = lei.get((orizont, nume, d), [])
                eticheta = "toate" if d is None else f"{d} ani"
                cifre = ("    0         —         —         —" if not pp else
                         f"{len(pp):5d}  {median(a for a, _ in pp):+8.3f}  {median(b for _, b in pp):+8.3f}  "
                         f"{median(b - a for a, b in pp):+8.3f}")
                linii.append(f"  {cu_de(orizont, 'zile'):>10s}, {nume:40s} {eticheta:6s} {cifre}")
            linii.append("")
    return linii


def _rand(cz):
    if not cz:
        return "    0         —         —"
    return f"{len(cz):5d} {median(c.rezultat for c in cz):+9.3f} {sum(c.rezultat for c in cz) / len(cz):+9.3f}"


def raport(simboluri, dosar=None, cantitate: int = CANTITATE, moneda: str = "RON") -> str:
    pt = piata(moneda)
    lista, calendar, profil, dosar = pt.lista, pt.calendar, pt.profil, dosar or pt.dosar
    editii = emisiuni.editii()
    cursuri = curs_bnr.incarca() if moneda == "EUR" else None
    linii = ["Studiu descriptiv, netestat: ordinul zilnic sub piață. Rezultat pe titlu, % din cât s-a plătit, "
             "după comisioane; câte cumpărări, mediana, media. Toate variantele, pe tot istoricul: nu alege una și n-are "
             "perioadă de verificare.",
             f"Variante încercate: {len(REDUCERI)} reduceri × {len(ORIZONTURI)} orizonturi = "
             f"{len(REDUCERI) * len(ORIZONTURI)}; plus reperul pe fiecare orizont.",
             pe_cantitate(simboluri, cantitate), ""]
    for s in simboluri:
        if s not in lista:
            linii.append(f"{s}: nu e emisiune {'în euro' if moneda == 'EUR' else 'în lei'} din 2025 "
                         "(fără comision fix); sărită")
            continue
        e, ist = lista[s].emisiune, istoric_lipit.incarca(s, dosar)
        zile = zile_bursa_reg(ist)
        linii.append(f"{s} (cupon {e.cupon}%, scadență {zi_ro(e.scadenta)}; {cu_de(len(zile), 'zile')} cu tranzacții, "
                     f"{zi_ro(zile[0].zi)} – {zi_ro(zile[-1].zi)})")
        linii.append(CAP_STUDIU + (CAP_LEI if cursuri else ""))
        for orizont in ORIZONTURI:
            for reducere in (None, *REDUCERI):
                cz, ref = cazuri(e, ist, calendar, editii, reducere, orizont, profil, cantitate=cantitate)
                nume = "reper, la referință" if reducere is None else f"sub piață {reducere * 100:.2f}%"
                linii.append(f"  {cu_de(orizont, 'zile'):>10s}, {nume:20s} {_rand(cz)}   "
                             f"{_rand([c for c in cz if c.editie])}   {_rand([c for c in cz if c.editie is False])}"
                             + (f"   {_rand([_lei(c, cursuri, calendar) for c in cz])}" if cursuri else "")
                             + (f"   ({len(ref)} refuzate)" if ref else ""))
        linii.append("")
    return "\n".join(linii)


def _lei(caz, cursuri, calendar):
    return dataclasses.replace(caz, rezultat=in_lei(caz, cursuri, calendar)[0])


def argumente(argv) -> tuple:
    """(simbolurile, cantitatea) din `[SIMBOL …] [--titluri N]`; fără simboluri, toate (ca la construcție)."""
    cantitate, rest = CANTITATE, list(argv)
    if "--titluri" in rest:
        i = rest.index("--titluri")
        cantitate = int(rest[i + 1])
        del rest[i:i + 2]
    if cantitate < 1:
        raise ValueError(f"cantitatea e un număr întreg de titluri, peste zero, nu {cantitate}")
    dosar = istoric_bvb.DOSAR_EUR if "--eur" in rest else istoric_bvb.DOSAR
    return [a for a in rest if not a.startswith("--")] or istoric_lipit.simboluri(dosar), cantitate


def main(argv) -> int:
    """`--eur`: pe emisiunile în euro (datoria 21), cu rezultatul și în lei."""
    simboluri, cantitate = argumente(argv)
    moneda = "EUR" if "--eur" in argv else "RON"
    print(raport_tinere(simboluri, cantitate=cantitate, moneda=moneda) if "--tinere" in argv
          else raport(simboluri, cantitate=cantitate, moneda=moneda))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
    sys.exit(main(sys.argv[1:]))
