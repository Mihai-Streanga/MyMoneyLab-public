"""Calendarul ca dimensiune a studiului (SPEC, „Ce face, în prima versiune”; deciziile închise (private): marcat ipoteză).

Două părți:
  - **faptele zilei**, pe o emisiune, în raport: luna; cuponul următor (`dobanda.Emisiune.cupoane`), data lui de
    referință dacă e cunoscută (`emisiuni.json`, „referinte”) și zilele până la el; ediția Fidelis în subscriere
    sau următoarea anunțată (`date/piata/editii_fidelis.json`); următoarea zi nelucrătoare BVB într-o zi de
    lucru a săptămânii și câte zile de bursă mai sunt până la ea (`zile_bursa.py`). Fapte, nu forecasturi;
  - **factorii candidați**, pe istoricul lipit al emisiunilor din 2025 încoace: variația închiderii =
    închiderea / închiderea zilei precedente cu tranzacții − 1, pe perechile de zile REGT cu cel puțin
    `VOLUM_MINIM` titluri în amândouă, grupată după lună, după subscrierea unei ediții, după ultimele
    `ZILE_SARBATOARE` zile de bursă dinaintea unei sărbători și după ultimele `FEREASTRA_REFERINTA` zile
    dinaintea cuponului emisiunii. Pe fiecare grup: perechile, mediana, media și % din perechi în scădere.
    **Ipoteză, netestat**: descriptiv, fără test de semnificație și fără perioadă de verificare; o închidere
    poate fi o singură tranzacție mică.

`py -m mymoneylab.calendar_studiu`: factorii. `py -m mymoneylab.calendar_studiu SIMBOL [AAAA-LL-ZZ]`: faptele zilei.
"""
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from statistics import median

from mymoneylab import emisiuni, istoric_bvb, istoric_lipit, zile_bursa
from mymoneylab.dobanda import FEREASTRA_REFERINTA
from mymoneylab.exercitiu_sub_piata import VOLUM_MINIM, zile_bursa_reg
from mymoneylab.forma import cu_de, zi_ro

ZILE_SARBATOARE = 3
LUNI = ("ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie",
        "octombrie", "noiembrie", "decembrie")


@dataclass(frozen=True)
class Fapte:
    zi: date
    cupon: date | None               # următoarea plată, None după ultima
    referinta: date | None           # data de referință a cuponului, când e cunoscută
    in_subscriere: emisiuni.Editie | None
    editia_urmatoare: emisiuni.Editie | None
    sarbatoare: date | None          # următoarea zi nelucrătoare de luni până vineri, din lista BVB
    zile_bursa_pana: int | None      # zilele de bursă dintre ziua faptelor și sărbătoare
    an_lipsa: int | None             # anul fără listă BVB, când sărbătoarea nu se poate găsi


def _sarbatori(calendar) -> list:
    return sorted(z for zile in calendar.ani.values() for z in zile if z.weekday() < 5)


def fapte(e, zi: date, calendar, editii) -> Fapte:
    cupon = next((c for c in e.cupoane() if c > zi), None)
    precedent = max((c for c in e.cupoane() if c <= zi), default=e.emisa)
    referinta = next((r for r in e.referinte if cupon and precedent < r < cupon), None)
    in_sub = next((ed for ed in editii if ed.inceput <= zi <= ed.sfarsit), None)
    urm = min((ed for ed in editii if ed.inceput > zi), key=lambda ed: ed.inceput, default=None)
    sarb = next((s for s in _sarbatori(calendar) if s > zi), None)
    zile, lipsa = None, None
    if sarb is None:
        lipsa = max(calendar.ani) + 1
    else:
        zile = sum(1 for k in range(1, (sarb - zi).days) if calendar.lucratoare(zi + timedelta(days=k)))
    return Fapte(zi, cupon, referinta, in_sub, urm, sarb, zile, lipsa)


def _de(n: int, cuvant: str) -> str:
    """`forma.cu_de`: de la 20 în sus, cu „de”."""
    return cu_de(n, cuvant)


def text_fapte(f: Fapte) -> list:
    rez = [f"   Luna: {LUNI[f.zi.month - 1]}."]
    if f.cupon is None:
        rez.append("   Cuponul: niciunul înainte de scadență.")
    else:
        ref = (f"data de referință {zi_ro(f.referinta)} (lista emisiunilor)" if f.referinta else
               f"data de referință necunoscută: în ultimele {FEREASTRA_REFERINTA} de zile dinaintea lui, dobânda "
               f"și randamentul se refuză")
        rez.append(f"   Cuponul următor: {zi_ro(f.cupon)}, peste {_de((f.cupon - f.zi).days, 'zile')} calendaristice; {ref}.")
    if f.in_subscriere:
        rez.append(f"   Ediția Fidelis: în subscriere, {zi_ro(f.in_subscriere.inceput)} – {zi_ro(f.in_subscriere.sfarsit)} "
                   f"(lista edițiilor Fidelis).")
    elif f.editia_urmatoare:
        rez.append(f"   Ediția Fidelis următoare: subscrierea {zi_ro(f.editia_urmatoare.inceput)} – "
                   f"{zi_ro(f.editia_urmatoare.sfarsit)} (lista edițiilor Fidelis).")
    else:
        rez.append(f"   Ediția Fidelis următoare: neanunțată în lista edițiilor după {zi_ro(f.zi)}.")
    if f.sarbatoare:
        rez.append(f"   Sărbătoarea următoare fără ședință: {zi_ro(f.sarbatoare)}, după încă {_de(f.zile_bursa_pana, 'zile')} de "
                   f"bursă (lista BVB a zilelor nelucrătoare).")
    else:
        rez.append(f"   Sărbătoarea următoare: lista BVB pe {f.an_lipsa} lipsește (se adaugă de pe pagina BVB când apare).")
    return rez


@dataclass(frozen=True)
class Grup:
    nume: str
    variatii: tuple                  # %, Decimal

    @property
    def perechi(self) -> int:
        return len(self.variatii)

    @property
    def mediana(self) -> Decimal:
        return Decimal(median(self.variatii))

    @property
    def media(self) -> Decimal:
        return sum(self.variatii) / len(self.variatii)

    @property
    def in_scadere(self) -> Decimal:
        return Decimal(100 * sum(v < 0 for v in self.variatii)) / len(self.variatii)


def _inainte_de_sarbatoare(zi: date, sarbatori, calendar) -> bool:
    s = next((s for s in sarbatori if s > zi), None)
    if s is None:
        return False
    return sum(1 for k in range(1, (s - zi).days) if calendar.lucratoare(zi + timedelta(days=k))) < ZILE_SARBATOARE


def factori(dosar=istoric_bvb.DOSAR) -> tuple:
    """(grupurile pe fiecare factor, câte emisiuni): {factor: [Grup, …]}."""
    lista, calendar = emisiuni.din_2025(emisiuni.incarca()), zile_bursa.incarca()
    editii, sarbatori = emisiuni.editii(), _sarbatori(calendar)
    pe = {"luna": {}, "ediția": {}, "sărbătoarea": {}, "cuponul": {}}
    numarate = 0
    for s in istoric_lipit.simboluri(dosar):
        if s not in lista:
            continue
        e = lista[s].emisiune
        zile = [z for z in zile_bursa_reg(istoric_lipit.incarca(s, dosar)) if z.volum >= VOLUM_MINIM]
        numarate += bool(zile)
        for p, z in zip(zile, zile[1:]):
            v = (z.inchidere / p.inchidere - 1) * 100
            cupon = next((c for c in e.cupoane() if c > z.zi), None)
            chei = {"luna": LUNI[z.zi.month - 1],
                    "ediția": "în subscriere" if any(ed.inceput <= z.zi <= ed.sfarsit for ed in editii) else "în afara ei",
                    "sărbătoarea": (f"ultimele {ZILE_SARBATOARE} zile de bursă dinainte"
                                    if _inainte_de_sarbatoare(z.zi, sarbatori, calendar) else "restul zilelor"),
                    "cuponul": (f"ultimele {FEREASTRA_REFERINTA} de zile dinainte"
                                if cupon and (cupon - z.zi).days <= FEREASTRA_REFERINTA else "restul zilelor")}
            for factor, cheie in chei.items():
                pe[factor].setdefault(cheie, []).append(v)
    ordine_luni = {n: i for i, n in enumerate(LUNI)}
    rezultat = {}
    for factor, grupuri in pe.items():
        chei = sorted(grupuri, key=lambda k: ordine_luni.get(k, 0)) if factor == "luna" else sorted(grupuri)
        rezultat[factor] = [Grup(k, tuple(grupuri[k])) for k in chei]
    return rezultat, numarate


def _n(x: Decimal, z: int = 3) -> str:
    return ("+" if x > 0 else "") + f"{x:.{z}f}".replace(".", ",")


def text_factori(rezultat, numarate: int) -> list:
    rez = ["Calendarul, factorii candidați — ipoteză, netestat: descriptiv, fără test de semnificație.",
           f"Variația = închiderea / închiderea zilei precedente cu tranzacții − 1, pe perechile de zile REGT cu cel "
           f"puțin {_de(VOLUM_MINIM, 'titluri')} în amândouă; {_de(numarate, 'emisiuni')} din 2025 încoace, istoricul lipit.",
           ""]
    for factor, grupuri in rezultat.items():
        rez.append(f"{factor[0].upper()}{factor[1:]}:")
        rez.append(f"   {'grupul':38s} {'perechi':>7s} {'mediana %':>10s} {'media %':>9s} {'în scădere':>10s}")
        for g in grupuri:
            rez.append(f"   {g.nume:38s} {g.perechi:7d} {_n(g.mediana):>10s} {_n(g.media):>9s}"
                       f" {g.in_scadere:9.0f}%")
    rez += ["", f"Sărbătorile: zilele nelucrătoare de luni până vineri din lista BVB; "
                f"ediția: subscrierea, din lista edițiilor Fidelis; cuponul: următoarea plată a emisiunii."]
    return rez


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not argv:
        print("\n".join(text_factori(*factori())))
        return 0
    e = emisiuni.incarca()[argv[0]].emisiune
    zi = date.fromisoformat(argv[1]) if len(argv) > 1 else date.today()
    print("\n".join(text_fapte(fapte(e, zi, zile_bursa.incarca(), emisiuni.editii()))))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.exit(main(sys.argv[1:]))
