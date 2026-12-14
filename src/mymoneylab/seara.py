"""Analiza de seară (datoria 17, ideea autorului): pe fiecare emisiune, ordinul de cumpărare pus seara pentru
ședința următoare, la referință și la variantele procentuale sub ea, cu randamentul și cât de des ar fi fost atins.

  - ziua datelor: cea mai nouă zi din istoricul lipit (`istoric_lipit.py`; seara, după descărcarea de la 18:15,
    ziua de azi); ședința: următoarea zi de bursă (`zile_bursa.py`); decontarea: T+2 de la ședință;
  - referința = închiderea ultimei zile cu tranzacții pe REGT („Pret referinta” de la broker);
  - variantele: `exercitiu_sub_piata.REDUCERI_DESCHIDERE`; limita = referința × (1 − r), tăiată în jos la 4
    zecimale, cât primește platforma: ordinul nu trece peste varianta lui;
  - randamentul la limită, la decontarea ședinței (`randament.py`);
  - pe istoric, în zilele de bursă de la începutul surselor emisiunii (sau de la listare) până la ziua datelor, cu
    limita pusă la fel în seara dinainte: „în zi” = minimul zilei ≤ limita; „desch.” = prima tranzacție a zilei
    ≤ limita (fișierul zilnic nu spune dacă a fost licitația de deschidere). O zi de bursă fără tranzacții e
    neatinsă. Atinsă nu înseamnă executată: volumul de la acel preț nu e în fișier, iar coada la același preț
    nu se vede.

Cifrele sunt descriptive: nicio variantă nu e aleasă aici (datoria 11). Fără verdicte și fără recomandări.

`py -m mymoneylab.seara [AAAA-LL-ZZ]`: tabelul, după randamentul la referință; cu ziua, pe datele până atunci.
"""
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

from mymoneylab import emisiuni, istoric_bvb, istoric_lipit, randament, zile_bursa
from mymoneylab.curba import cupon_majorat
from mymoneylab.exercitiu_sub_piata import REDUCERI_DESCHIDERE, zile_bursa_reg
from mymoneylab.forma import zi_ro
from mymoneylab.lichiditate import zile_de_bursa

ZECIMALE = Decimal("0.0001")


@dataclass(frozen=True)
class Varianta:
    reducere: Decimal
    limita: Decimal
    y: Decimal | None              # %, None când randamentul refuză
    in_zi: int                     # zile de bursă cu minimul ≤ limita
    la_deschidere: int             # zile de bursă cu prima tranzacție ≤ limita


@dataclass(frozen=True)
class Rand:
    simbol: str
    emisa: date
    ani: int                       # anul scadenței − anul emiterii (`emisiuni.ani`)
    scadenta: date
    zi_referintei: date
    referinta: Decimal
    zile: int                      # zilele de bursă numărate, cu o referință în seara dinainte
    variante: tuple
    refuzat: str                   # motivul, când randamentul refuză


def limita(referinta: Decimal, reducere: Decimal) -> Decimal:
    return (referinta * (1 - reducere)).quantize(ZECIMALE, rounding=ROUND_DOWN)


def atinse(zile_reg, fereastra, reducere: Decimal) -> tuple:
    """(în zi, la deschidere, zile numărate): fiecare zi de bursă cu referința din ultima închidere dinainte."""
    pe_zi = {z.zi: z for z in zile_reg}
    ref, in_zi, desch, numarate = None, 0, 0, 0
    for d in fereastra:
        if ref is not None:
            numarate += 1
            z, lim = pe_zi.get(d), limita(ref, reducere)
            if z is not None:
                in_zi += z.minim <= lim
                desch += z.deschidere <= lim
        if d in pe_zi:
            ref = pe_zi[d].inchidere
    return in_zi, desch, numarate


def sedinta_urmatoare(zi: date, calendar) -> date:
    d = zi + timedelta(days=1)
    while not calendar.lucratoare(d):
        d += timedelta(days=1)
    return d


def analiza(zi: date | None = None, dosar=istoric_bvb.DOSAR) -> tuple:
    """(ziua datelor, ședința, decontarea, [Rand] după randamentul la referință; refuzatele la urmă)."""
    lista, calendar = emisiuni.din_2025(emisiuni.incarca()), zile_bursa.incarca()
    fara = cupon_majorat(lista)                                  # fără seriile „+1 p.”, ca în raport
    lista = {s: l for s, l in lista.items() if s not in fara}
    istorice = {s: istoric_lipit.incarca(s, dosar) for s in istoric_lipit.simboluri(dosar) if s in lista}
    if zi is not None:
        istorice = {s: istoric_lipit.pana_la(i, zi) for s, i in istorice.items()}
    istorice = {s: i for s, i in istorice.items() if zile_bursa_reg(i)}
    zi = zi or max(z.zi for i in istorice.values() for z in i.zile)
    sedinta = sedinta_urmatoare(zi, calendar)
    decontare = calendar.decontare(sedinta)
    randuri = []
    for s, ist in sorted(istorice.items()):
        e, reg = lista[s].emisiune, zile_bursa_reg(ist)
        fereastra = zile_de_bursa(max(istoric_lipit.inceput(s, dosar), lista[s].listare), zi, calendar)
        ultima, variante, refuzat = reg[-1], [], ""
        for r in REDUCERI_DESCHIDERE:
            lim = limita(ultima.inchidere, r)
            try:
                y = randament.randament(e, lim, decontare)
            except ValueError as ex:
                y, refuzat = None, str(ex)
            in_zi, desch, numarate = atinse(reg, fereastra, r)
            variante.append(Varianta(r, lim, y, in_zi, desch))
        randuri.append(Rand(s, e.emisa, emisiuni.ani(e), e.scadenta, ultima.zi, ultima.inchidere, numarate,
                            tuple(variante), refuzat))
    randuri.sort(key=lambda r: (r.variante[0].y is None, -(r.variante[0].y or 0)))
    return zi, sedinta, decontare, randuri


def _n(x: Decimal, z: int) -> str:
    return f"{x:.{z}f}".replace(".", ",")


def _pc(atinse_: int, din: int) -> str:
    return f"{100 * atinse_ / din:.0f}%" if din else "—"


def coloane() -> tuple:
    pe_varianta = []
    for r in REDUCERI_DESCHIDERE:
        eticheta = "la ref." if not r else f"−{_n(r * 100, 2).rstrip('0').rstrip(',')}%"
        pe_varianta += [f"{eticheta} limita", "y %", "în zi", "desch."]
    return ("simbol", "emisă", "ani", "scadența", "referința", "ziua", "zile", *pe_varianta)


STANGA = ("simbol", "emisă", "scadența")     # coloanele aliniate la stânga; restul, cifre, la dreapta


def celule(r: Rand) -> list:
    c = [r.simbol, zi_ro(r.emisa), str(r.ani), zi_ro(r.scadenta), _n(r.referinta, 4), r.zi_referintei.strftime("%d.%m"), str(r.zile)]
    for v in r.variante:
        c += [_n(v.limita, 4), _n(v.y, 3) if v.y is not None else "—", _pc(v.in_zi, r.zile),
              _pc(v.la_deschidere, r.zile)]
    return c


def titlu(zi: date, sedinta: date, decontare: date) -> str:
    return (f"Analiza de seară: datele până la {zi_ro(zi)} inclusiv; ordinul pus pentru ședința din {zi_ro(sedinta)}, decontare "
            f"{zi_ro(decontare)} (T+2). Fără verdicte și fără recomandări.")


LEGENDA = (
    "emisă = ziua în care statul a scos titlul (ziua emiterii), aniversarea scadenței cel mult egală cu ziua listării "
    "(lista emisiunilor de pe bvb.ro); ani = pe câți ani a fost emis, anul scadenței − anul emiterii",
    "referința = prețul la care s-a încheiat ultima zi în care titlul s-a tranzacționat (închiderea ultimei zile cu "
    "tranzacții pe REGT, „Pret referinta” de la broker); ziua ei alături",
    "limita = prețul pe care l-ai pune în ordin, cu puțin sub referință: referința × (1 − r), tăiată în jos la 4 "
    "zecimale; r din variantele exercițiului „la deschidere”",
    "y % = cât câștigi pe an dacă cumperi la limită și ții titlul până la capăt (randamentul până la scadență), la "
    "decontarea ședinței",
    "zile = în câte zile din trecut s-a putut face proba (zilele de bursă din istoricul emisiunii cu o închidere în "
    "seara dinainte); o zi fără tranzacții e neatinsă",
    "în zi = în câte zile din trecut, la sută, prețul a coborât în timpul zilei până la o limită pusă la fel (% din "
    "zile cu minimul zilei ≤ limita pusă la fel în seara dinainte); desch. = la fel, dar chiar la prima tranzacție a "
    "zilei (% cu prima tranzacție ≤ limita; fișierul zilnic nu spune dacă a fost licitația)",
    "atinsă nu înseamnă executată: prețul a ajuns acolo, dar nu știm dacă au fost destule titluri și cine era înaintea "
    "ta la rând (volumul la acel preț și coada nu sunt în fișierul zilnic)",
)


def text(zi: date, sedinta: date, decontare: date, randuri) -> list:
    cap = coloane()
    lat = [max(len(cap[i]), *(len(celule(r)[i]) for r in randuri)) for i in range(len(cap))] if randuri else []
    linii = [titlu(zi, sedinta, decontare),
             "  ".join(c.ljust(w) if c in STANGA else c.rjust(w) for c, w in zip(cap, lat))]
    for r in randuri:
        linii.append("  ".join(x.ljust(w) if c in STANGA else x.rjust(w) for x, c, w in zip(celule(r), cap, lat)))
    linii += [f"{r.simbol}: randamentul refuzat — {r.refuzat}" for r in randuri if r.refuzat]
    linii += ["", "Formulele:"] + [f"  - {f}" for f in LEGENDA]
    return linii


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    zi = date.fromisoformat(argv[0]) if argv else None
    print("\n".join(text(*analiza(zi))))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.exit(main(sys.argv[1:]))
