"""Zona 5, lichiditatea la suma autorului, din istoricul BVB, pe piața REGT.

Pe fiecare emisiune din 2025 încoace, în lei, cu istoric lipit (`istoric_lipit.py`):
  - fereastra: zilele de bursă (`zile_bursa.py`) de la prima zi acoperită de sursele emisiunii
    (`istoric_lipit.inceput`), sau de la listare, dacă e mai târziu, până la cea mai nouă zi din tot
    istoricul lipit. Istoricul BVB are numai zilele cu tranzacții; o zi de bursă din fereastră care
    lipsește e o zi fără tranzacții;
  - volumul median pe zi și numărul median de tranzacții, pe zilele cu tranzacții (ca în analiza
    manuală; pe toată fereastra, la emisiunile subțiri, mediana ar fi 0);
  - cea mai lungă pauză: cele mai multe zile de bursă consecutive fără tranzacții;
  - cantitatea autorului într-o zi = ⌊suma / (Valoare / Volum × (1 + c))⌋: prețul plătit pe titlu,
    cu dobânda acumulată, plus comisionul c din profilul „Fidelis emis din 2025”; la 10.000 de lei,
    ~96–102 titluri (suma autorului pentru Fidelis, din 8.11.2026; înainte, 5.000). O zi „acoperă” cantitatea dacă volumul ei e cel puțin atât. E o aproximare:
    volumul spune cât s-a schimbat, nu cât stătea în registrul de ordine la un preț (datoriile 6 și 8);
  - mărimea emisiunii: titlurile emise × valoarea nominală, din pagina BVB a emisiunii (`emisiuni.json`), și
    cât din emisiune s-a schimbat în fereastră (volumul total / titlurile emise). A șasea măsură din
    standardul AQR (`SPEC.md`), alături de diferența cumpărare–vânzare (`registru.py`), volum, rulaj,
    impactul în preț și zilele fără tranzacții.

Fără prag de lichiditate la Fidelis (datoria 11c, renunțarea autorului, 11.11.2026): cifrele rămân coloane.

`py -m mymoneylab.lichiditate [SUMA]`: tabelul, de la cea mai lichidă la cea mai subțire.
"""
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from statistics import median

from mymoneylab import costuri, emisiuni, istoric_bvb, istoric_lipit, zile_bursa
from mymoneylab.exercitiu_sub_piata import zile_bursa_reg
from mymoneylab.forma import zi_ro

SUMA = Decimal(10000)   # cât investește autorul în Fidelis (decizia lui, 8.11.2026; înainte 5.000)
SUMA_TEXT = f"{int(SUMA):,}".replace(",", ".")
PROFIL = "fidelis_din_2025"


@dataclass(frozen=True)
class Lichiditate:
    simbol: str
    inceput: date
    sfarsit: date
    zile_bursa: int
    zile_cu_tranzactii: int
    volum_median: Decimal
    volum_mediu: Decimal
    volum_total: int
    tranzactii_median: Decimal
    pauza_maxima: int          # zile de bursă consecutive fără tranzacții
    zile_acoperite: int        # zilele cu volumul cel puțin cât cantitatea autorului
    cantitate_min: int
    cantitate_max: int
    emise: int = 0             # titlurile emise (pagina BVB a emisiunii)
    nominal: Decimal = Decimal(0)

    @property
    def marime(self) -> Decimal:
        """Mărimea emisiunii, în lei: titlurile emise × valoarea nominală."""
        return self.emise * self.nominal

    @property
    def schimbat_din_emisiune(self) -> Decimal | None:
        """Cât la sută din titlurile emise s-au schimbat în fereastră; None fără numărul emiselor."""
        return Decimal(100) * self.volum_total / self.emise if self.emise else None

    @property
    def zile_fara_tranzactii(self) -> int:
        return self.zile_bursa - self.zile_cu_tranzactii


def cantitate(zi: istoric_bvb.Zi, suma: Decimal, comision: Decimal) -> int:
    """Câte titluri cumpără suma în ziua dată, la prețul mediu cu dobânda acumulată, cu comisionul."""
    return int(suma / (zi.valoare / zi.volum * (1 + comision)))


def zile_de_bursa(inceput: date, sfarsit: date, calendar) -> list:
    zile, zi = [], inceput
    while zi <= sfarsit:
        if calendar.lucratoare(zi):
            zile.append(zi)
        zi += timedelta(days=1)
    return zile


def masoara(simbol: str, zile, fereastra: list, suma: Decimal, comision: Decimal,
            emise: int = 0, nominal: Decimal = Decimal(0)) -> Lichiditate:
    """`zile`: zilele REGT ale emisiunii; `fereastra`: zilele de bursă în care se putea tranzacționa."""
    din_fereastra = set(fereastra)
    afara = [z.zi for z in zile if z.zi not in din_fereastra]
    if afara:
        raise ValueError(f"{simbol}: zile cu tranzacții în afara ferestrei de bursă: {afara}")
    if not zile:
        raise ValueError(f"{simbol}: nicio zi cu tranzacții pe REGT")
    cu_tranzactii = {z.zi for z in zile}
    pauza = pauza_maxima = 0
    for zi in fereastra:
        pauza = 0 if zi in cu_tranzactii else pauza + 1
        pauza_maxima = max(pauza_maxima, pauza)
    volume = [z.volum for z in zile]
    cantitati = [cantitate(z, suma, comision) for z in zile]
    return Lichiditate(
        simbol, fereastra[0], fereastra[-1], len(fereastra), len(zile),
        Decimal(median(volume)), Decimal(sum(volume)) / len(volume), sum(volume),
        Decimal(median(z.tranzactii for z in zile)), pauza_maxima,
        sum(z.volum >= q for z, q in zip(zile, cantitati)), min(cantitati), max(cantitati), emise, nominal)


def lichiditate(suma: Decimal = SUMA, dosar=istoric_bvb.DOSAR, pana_la: date | None = None):
    """Lichiditatea pe fiecare emisiune din 2025 încoace cu fișier, în ordinea simbolurilor; cu `pana_la`,
    pe zilele până atunci, fără emisiunile care n-au nicio zi până atunci."""
    lista = emisiuni.din_2025(emisiuni.incarca())
    comision = costuri.incarca_profiluri()[PROFIL].comision
    calendar = zile_bursa.incarca()
    istorice = [istoric_lipit.incarca(s, dosar) for s in istoric_lipit.simboluri(dosar) if s in lista]
    if pana_la is not None:
        istorice = [i for i in (istoric_lipit.pana_la(i, pana_la) for i in istorice) if i.zile]
    sfarsit = max(z.zi for i in istorice for z in i.zile)
    return [masoara(i.simbol, zile_bursa_reg(i), zile_de_bursa(
                max(istoric_lipit.inceput(i.simbol, dosar), lista[i.simbol].listare), sfarsit, calendar),
                suma, comision, lista[i.simbol].emise, lista[i.simbol].emisiune.nominal)
            for i in istorice]


def _nr(x: Decimal) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def _mii(x: Decimal) -> str:
    return f"{int(x):,}".replace(",", ".")


def main(argv) -> int:
    suma = Decimal(argv[0]) if argv else SUMA
    randuri = sorted(lichiditate(suma), key=lambda l: (l.volum_median, l.zile_acoperite), reverse=True)
    print(f"Lichiditatea pe REGT, la {suma} lei (cantitatea = ⌊suma / (Valoare/Volum × 1,001)⌋, pe zi).")
    print("Volumul și tranzacțiile: mediana pe zilele cu tranzacții. Acoperite: volum ≥ cantitatea zilei,"
          " din zilele de bursă. Emisiunea: titlurile emise × nominalul; schimbat: volumul total / titlurile emise.")
    print(f"{'simbol':7s} {'fereastra':23s} {'cu tr.':>9s} {'fără':>5s} {'pauză':>5s} {'vol. med.':>9s}"
          f" {'mediu':>7s} {'total':>7s} {'tr. med.':>8s} {'cant.':>6s} {'acoperite':>13s}"
          f" {'emisiunea, lei':>14s} {'schimbat':>8s}")
    for l in randuri:
        print(f"{l.simbol:7s} {zi_ro(l.inceput)} – {zi_ro(l.sfarsit)} {l.zile_cu_tranzactii:4d}/{l.zile_bursa:<4d}"
              f" {l.zile_fara_tranzactii:5d} {l.pauza_maxima:5d} {_nr(l.volum_median):>9s}"
              f" {_nr(l.volum_mediu):>7s} {l.volum_total:7d} {_nr(l.tranzactii_median):>8s}"
              f" {l.cantitate_min:3d}–{l.cantitate_max:<2d} {l.zile_acoperite:4d}/{l.zile_bursa:<3d}"
              f" {100 * l.zile_acoperite / l.zile_bursa:3.0f}% {_mii(l.marime):>14s}"
              f" {_nr(l.schimbat_din_emisiune):>7s}%")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
    sys.exit(main(sys.argv[1:]))
