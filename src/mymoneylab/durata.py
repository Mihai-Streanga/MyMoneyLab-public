"""Zona 4: durata modificată a fiecărei emisiuni și efectul fiecărei ediții noi Fidelis, față de mișcarea reală.

Pe istoricul lipit (`istoric_lipit.py`), numai emisiunile din 2025 încoace, în lei, piața REGT:
  - dobânzile unei ediții: cupoanele emisiunilor emise în cel mult `ZILE_EMITERE` zile după sfârșitul
    subscrierii (`editii_fidelis.json`), pe termenul fiecăreia, în ani întregi; pe un termen, cuponul cel
    mai mic (seriile „+1 p.”, `curba.cupon_majorat`, nu sunt dobânda ediției). Ediția precedentă: grupul
    de emisiuni cu ziua emisiunii imediat dinainte;
  - dobânda ediției la t ani: interpolată liniar între termenele ei, constantă în afara lor;
  - ziua de referință: ultima zi cu tranzacții a emisiunii până la `ZILE_INAINTE` zile înaintea subscrierii
    (teoria, secțiunea 4: „cu 10 zile înainte”), cel mult `VECHIME` zile mai veche; prețul: cel mediu al
    zilei, decontarea T+2; randamentul y: zona 3 (`randament.py`);
  - durata Macaulay D = Σ t_k · VP_k / Σ VP_k, cu VP_k = flux_k / (1 + y)^t_k și t_k = zilele de la
    decontare / 365, pe fluxurile rămase (`randament.fluxuri`); Σ VP_k = prețul brut. Durata modificată
    Dm = D / (1 + y), ani compuși;
  - salturile: Δ ediție = dobânda ediției la t − dobânda ediției precedente la t (felul din SPEC: R3606A,
    7,50% → 7,75%); Δ randament = dobânda ediției la t − y. Amândouă în puncte procentuale;
  - efectul estimat, în lei pe titlu: −Dm × Δ / 100 × prețul brut (prima ordine, fără convexitate);
  - observat: prețul mediu al ultimei zile cu tranzacții până la începutul subscrierii, până la sfârșitul
    ei și până la `ZILE_DUPA` zile după (teoria: „20 de zile după”), fiecare cel mult `VECHIME` zile mai
    veche, minus prețul de referință; prețul net, deci fără dobânda care curge între timp.
Emisiunile ediției însăși nu intră (n-au preț înainte). Calculul e mecanic; cât de bine prezice judecă
autorul.

Volumul în zilele ediției (SPEC, ipoteza portantă, a doua jumătate: „și dacă volumul din acele zile acoperea 48 de
titluri”): pe fiecare emisiune cu rând, zilele de bursă de la începutul subscrierii până la `ZILE_DUPA` zile după
sfârșit (fereastra observatului), câte au volumul cel puțin cât cantitatea autorului în ziua aceea
(`lichiditate.cantitate`, la `lichiditate.SUMA`); o zi fără tranzacții nu acoperă. Alături, pe
aceleași emisiuni, cota zilelor acoperite în afara ferestrelor tuturor edițiilor, din fereastra lor de lichiditate
(`lichiditate.lichiditate`). Descriptiv: nu e un prag (datoria 11).

`py -m mymoneylab.durata`: fiecare ediție cu istoric, cu fiecare emisiune și medianele.
`py -m mymoneylab.durata SIMBOL`: numai rândurile emisiunii, pe toate edițiile.
"""
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from statistics import median

from mymoneylab import costuri, curba, emisiuni, istoric_bvb, istoric_lipit, lichiditate, randament, zile_bursa
from mymoneylab.dobanda import ZILE_AN
from mymoneylab.exercitiu_sub_piata import zile_bursa_reg
from mymoneylab.forma import zi_ro

ZILE_EMITERE = 20
ZILE_INAINTE = 10
ZILE_DUPA = 20
VECHIME = 7


@dataclass(frozen=True)
class Grup:
    """Emisiunile unei ediții: ziua emisiunii și dobânda pe termen, {ani: cupon %}."""
    emisa: date
    dobanzi: dict


@dataclass(frozen=True)
class Efect:
    simbol: str
    zi_ref: date
    pret: Decimal         # prețul mediu din ziua de referință
    brut: Decimal
    durata: Decimal       # ani rămași
    y: Decimal            # %
    macaulay: Decimal
    modificata: Decimal
    delta_editie: Decimal | None   # None: ediția precedentă nu e în date
    delta_randament: Decimal
    observat: tuple       # lei pe titlu, la începutul subscrierii, la sfârșit, după; None unde lipsește

    def estimat(self, delta) -> Decimal | None:
        return None if delta is None else -self.modificata * delta / 100 * self.brut


def termen(e) -> int:
    return round((e.scadenta - e.emisa).days / ZILE_AN)


def grupuri(lista) -> list:
    """Grupurile de emisiuni pe ziua emisiunii, în ordine; dobânda pe termen, fără seriile „+1 p.”."""
    majorate, pe_zi = curba.cupon_majorat(lista), defaultdict(lambda: defaultdict(list))
    for s, l in lista.items():
        if s not in majorate:
            pe_zi[l.emisiune.emisa][termen(l.emisiune)].append(l.emisiune.cupon)
    return [Grup(zi, {t: min(c) for t, c in sorted(pe_zi[zi].items())}) for zi in sorted(pe_zi)]


def grupul_editiei(editie, grupuri_) -> int | None:
    """Indicele grupului emis în cel mult `ZILE_EMITERE` zile după subscriere; None dacă nu e."""
    for i, g in enumerate(grupuri_):
        if editie.sfarsit < g.emisa <= editie.sfarsit + timedelta(days=ZILE_EMITERE):
            return i
    return None


def interpoleaza(dobanzi: dict, t: Decimal) -> Decimal:
    """Dobânda la t ani: liniar între termene, constantă în afara lor."""
    noduri = sorted((Decimal(k), v) for k, v in dobanzi.items())
    if t <= noduri[0][0]:
        return noduri[0][1]
    for (t0, r0), (t1, r1) in zip(noduri, noduri[1:]):
        if t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return noduri[-1][1]


def valori_prezente(e, y: Decimal, decontare: date) -> list:
    """[(ziua, t_k, fluxul, VP_k)] pe fluxurile rămase, la randamentul y (%)."""
    rezultat = []
    for zi, suma in randament.fluxuri(e, decontare):
        t = Decimal((zi - decontare).days) / ZILE_AN
        rezultat.append((zi, t, suma, suma / (1 + y / 100) ** t))
    return rezultat


def durata_modificata(e, y: Decimal, decontare: date) -> tuple:
    """(prețul brut, durata Macaulay, durata modificată), la randamentul y (%)."""
    vp = valori_prezente(e, y, decontare)
    brut = sum(v for _, _, _, v in vp)
    macaulay = sum(t * v for _, t, _, v in vp) / brut
    return brut, macaulay, macaulay / (1 + y / 100)


def _pana_la(zile, zi: date):
    """Ultima zi cu tranzacții până la `zi` inclusiv, cel mult `VECHIME` zile mai veche; altfel None."""
    gasite = [z for z in zile if z.zi <= zi and z.volum > 0]
    if not gasite or gasite[-1].zi < zi - timedelta(days=VECHIME):
        return None
    return gasite[-1]


def efecte(editie, grup: Grup, precedent: Grup | None, lista, istorice, calendar) -> tuple:
    """([Efect] pe emisiunile listate înainte, sortate după durată; {motiv: câte} pentru cele lăsate)."""
    ref_zi = editie.inceput - timedelta(days=ZILE_INAINTE)
    puncte = (editie.inceput, editie.sfarsit, editie.sfarsit + timedelta(days=ZILE_DUPA))
    rezultat, lasate = [], defaultdict(int)
    for s, ist in istorice.items():
        l = lista[s]
        if l.emisiune.emisa >= grup.emisa or l.listare > ref_zi:
            continue
        zile = zile_bursa_reg(ist)
        ref = _pana_la(zile, ref_zi)
        if ref is None:
            lasate["fără tranzacții în cele 7 zile până la referință"] += 1
            continue
        e, dec = l.emisiune, calendar.decontare(ref.zi)
        try:
            y = randament.randament(e, ref.mediu, dec)
        except ValueError:
            lasate["randament refuzat"] += 1
            continue
        brut, mac, dm = durata_modificata(e, y, dec)
        t = Decimal((e.scadenta - dec).days) / ZILE_AN
        nou = interpoleaza(grup.dobanzi, t)
        delta_ed = None if precedent is None else nou - interpoleaza(precedent.dobanzi, t)
        obs = tuple(None if (z := _pana_la(zile, p)) is None or z.zi <= ref.zi else z.mediu - ref.mediu
                    for p in puncte)
        rezultat.append(Efect(s, ref.zi, ref.mediu, brut, t, y, mac, dm, delta_ed, nou - y, obs))
    return sorted(rezultat, key=lambda x: (x.durata, x.simbol)), dict(lasate)


def fereastra_editiei(editie) -> tuple:
    """(prima zi, ultima zi) a ferestrei în care se observă efectul ediției: subscrierea și `ZILE_DUPA` zile după."""
    return editie.inceput, editie.sfarsit + timedelta(days=ZILE_DUPA)


def _acoperite(zile, zile_de_bursa, suma, comision) -> tuple:
    """(câte zile de bursă au volumul cel puțin cât cantitatea autorului, câte zile de bursă)."""
    pe_zi = {z.zi: z for z in zile if z.volum > 0}
    return (sum(1 for d in zile_de_bursa if d in pe_zi
                and pe_zi[d].volum >= lichiditate.cantitate(pe_zi[d], suma, comision)), len(zile_de_bursa))


def volum_in_editie(editie, rez, istorice, calendar, ferestre, sfarsit, inceputuri,
                    suma=lichiditate.SUMA, comision=None) -> tuple:
    """({simbol: (acoperite, zile de bursă)} în fereastra ediției; (acoperite, zile) pe aceleași emisiuni, în afara
    tuturor ferestrelor). `ferestre`: ale tuturor edițiilor; `sfarsit`: ultima zi din istoric; `inceputuri`: {simbol:
    prima zi a ferestrei de lichiditate}."""
    if comision is None:
        comision = costuri.incarca_profiluri()[lichiditate.PROFIL].comision
    de, pana = fereastra_editiei(editie)
    in_ed, afara = {}, [0, 0]
    for x in rez:
        zile = zile_bursa_reg(istorice[x.simbol])
        in_ed[x.simbol] = _acoperite(zile, lichiditate.zile_de_bursa(de, min(pana, sfarsit), calendar), suma, comision)
        rest = [d for d in lichiditate.zile_de_bursa(inceputuri[x.simbol], sfarsit, calendar)
                if not any(a <= d <= b for a, b in ferestre)]
        k, n = _acoperite(zile, rest, suma, comision)
        afara[0] += k
        afara[1] += n
    return in_ed, tuple(afara)


def _mii(x) -> str:
    return f"{int(x):,}".replace(",", ".")


def _cota(k: int, n: int) -> str:
    return f"{k}/{n} ({k / n * 100:.0f}%)" if n else f"{k}/0"


def _f(x, z=2, semn=True) -> str:
    if x is None:
        return "—"
    return f"{x:+.{z}f}" if semn else f"{x:.{z}f}"


def _acelasi_semn(rez, i_obs, delta) -> str:
    perechi = [(x.estimat(delta(x)), x.observat[i_obs]) for x in rez]
    perechi = [(e, o) for e, o in perechi if e is not None and o is not None and e != 0 and o != 0]
    return f"{sum(1 for e, o in perechi if (e > 0) == (o > 0))}/{len(perechi)}"


def _mediana(valori) -> str:
    v = [x for x in valori if x is not None]
    return _f(median(v)) if v else "—"


def _dobanzi(g: Grup) -> str:
    return ", ".join(f"{t} ani {_f(c, 2, False)}" for t, c in g.dobanzi.items())


def main(argv) -> int:
    lista = emisiuni.din_2025(emisiuni.incarca())
    calendar, grupuri_ = zile_bursa.incarca(), grupuri(lista)
    istorice = {s: istoric_lipit.incarca(s) for s in istoric_lipit.simboluri(istoric_bvb.DOSAR) if s in lista}
    numai = set(argv)
    ferestre = [fereastra_editiei(ed) for ed in emisiuni.editii()]
    sfarsit = max(z.zi for i in istorice.values() for z in i.zile)
    inceputuri = {s: max(istoric_lipit.inceput(s), lista[s].listare) for s in istorice}
    total_ed, total_afara = [0, 0], [0, 0]
    print("Efectul edițiilor, din durata modificată: estimat = −Dm × Δ / 100 × prețul brut, lei pe titlu; "
          "observat = prețul mediu − prețul mediu de referință.")
    print(f"Referința: ultima zi cu tranzacții până la {ZILE_INAINTE} zile înaintea subscrierii; observat la "
          f"începutul subscrierii (început), la sfârșit (sfârșit) și la {ZILE_DUPA} zile după (după); "
          f"fiecare cel mult {VECHIME} zile mai vechi.")
    print(f"Volumul (acop.): zilele de bursă din fereastra ediției, de la începutul subscrierii până la {ZILE_DUPA} zile "
          f"după sfârșit, în care volumul a fost cel puțin cantitatea cumpărată cu {_mii(lichiditate.SUMA)} lei ("
          f"lichiditate.cantitate); o zi fără tranzacții nu acoperă. Descriptiv, nu prag (datoria 11).")
    for ed in emisiuni.editii():
        i = grupul_editiei(ed, grupuri_)
        antet = f"\nEdiția {zi_ro(ed.inceput)} … {zi_ro(ed.sfarsit)}"
        if i is None:
            print(f"{antet}: nicio emisiune emisă în {ZILE_EMITERE} zile după subscriere în emisiuni.json")
            continue
        g, prec = grupuri_[i], (grupuri_[i - 1] if i else None)
        rez, lasate = efecte(ed, g, prec, lista, istorice, calendar)
        if numai:
            rez = [x for x in rez if x.simbol in numai]
            if not rez:
                continue
        print(f"{antet}, emisă {zi_ro(g.emisa)}: {_dobanzi(g)}")
        print(f"  precedenta, emisă {zi_ro(prec.emisa)}: {_dobanzi(prec)}" if prec else "  precedenta: nu e în date")
        if prec and set(prec.dobanzi) != set(g.dobanzi):
            print(f"  termenele s-au schimbat: {sorted(prec.dobanzi)} → {sorted(g.dobanzi)} ani; "
                  f"Δ ediție se citește cu dobânda constantă dincolo de ultimul termen")
        if not rez:
            print("  nicio emisiune cu preț de referință" + (f" ({lasate})" if lasate else ""))
            continue
        vol, afara = volum_in_editie(ed, rez, istorice, calendar, ferestre, sfarsit, inceputuri)
        print(f"  {'emisiunea':9s} {'ref.':5s} {'preț':>7s} {'t ani':>5s} {'y %':>5s} {'Dm':>5s} "
              f"{'Δ ed.':>6s} {'est.':>6s} {'Δ y':>6s} {'est.':>6s} {'început':>7s} {'sfârșit':>7s} {'după':>6s} "
              f"{'acop.':>6s}")
        for x in rez:
            print(f"  {x.simbol:9s} {x.zi_ref:%d.%m} {_f(x.pret, 2, False):>7s} {_f(x.durata, 2, False):>5s} "
                  f"{_f(x.y, 2, False):>5s} {_f(x.modificata, 2, False):>5s} {_f(x.delta_editie):>6s} "
                  f"{_f(x.estimat(x.delta_editie)):>6s} {_f(x.delta_randament):>6s} "
                  f"{_f(x.estimat(x.delta_randament)):>6s} " + " ".join(
                      f"{_f(o):>{w}s}" for o, w in zip(x.observat, (7, 7, 6))) + f" {'%d/%d' % vol[x.simbol]:>6s}")
        print(f"  {'mediana':9s} {'':5s} {'':>7s} {'':>5s} {'':>5s} {'':>5s} "
              f"{_mediana(x.delta_editie for x in rez):>6s} {_mediana(x.estimat(x.delta_editie) for x in rez):>6s} "
              f"{_mediana(x.delta_randament for x in rez):>6s} "
              f"{_mediana(x.estimat(x.delta_randament) for x in rez):>6s} " + " ".join(
                  f"{_mediana(x.observat[k] for x in rez):>{w}s}" for k, w in enumerate((7, 7, 6))))
        for nume, delta in (("est. din Δ ediție", lambda x: x.delta_editie),
                            ("est. din Δ y", lambda x: x.delta_randament)):
            print(f"  același semn, {nume} și observat (început, sfârșit, după): "
                  + ", ".join(_acelasi_semn(rez, k, delta) for k in range(3)))
        k, n = sum(v[0] for v in vol.values()), sum(v[1] for v in vol.values())
        cu_o_zi = sum(1 for v in vol.values() if v[0])
        print(f"  volumul acoperă cantitatea de la {_mii(lichiditate.SUMA)} lei în zilele ediției: {_cota(k, n)} din zilele-emisiune; "
              f"cel puțin o zi în {cu_o_zi} din {len(vol)} emisiuni; în afara edițiilor, pe aceleași: {_cota(*afara)}")
        total_ed[0] += k
        total_ed[1] += n
        total_afara[0] += afara[0]
        total_afara[1] += afara[1]
        if lasate and not numai:
            print("  lăsate: " + "; ".join(f"{m}: {n}" for m, n in lasate.items()))
    if total_ed[1]:
        print(f"\nVolumul, pe toate edițiile cu rânduri: în zilele edițiilor {_cota(*total_ed)} din zilele-emisiune; "
              f"în afara edițiilor, pe aceleași emisiuni la fiecare ediție, {_cota(*total_afara)}.")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
    sys.exit(main(sys.argv[1:]))
