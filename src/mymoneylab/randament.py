"""Zona 3: randamentul până la scadență al unui titlu Fidelis, la un preț net dat.

Convenția: ani compuși, ACT/365, socotiți de la ziua decontării (T+2, `zile_bursa`). Prețul brut =
prețul net + dobânda acumulată (`dobanda`); randamentul e rata la care fluxurile rămase (cupoanele și
nominalul la scadență), aduse la ziua decontării, dau prețul brut. Cupoanele se iau la zilele lor
nemutate pe zile de bursă. După data de referință, cuponul următor nu mai e al cumpărătorului.

Verificat pe R3202A, cu decontarea din 4.11.2026: 7,6591% la 98,20 (Brokerul, pe pagina titlului,
7,659%) și 7,7070% la 98,00 (bvb.ro, 7,71%). Perioada până la scadență cuprinde 29.02.2028: exponentul
pe 365 de zile se potrivește și peste anul bisect.

YTM-ul din formularul de ordin nu e referința: convenția lui e întrebată la suport (ghidul ordinului,
6.4).

Viteza, fără altă cifră (3 nov. 2026: grila, 34 de minute pe 76 de emisiuni, 65 din 72 s pe 3 în puterile
`Decimal` de aici):
  - același randament și același preț net se cer de multe ori (grila: 15.188 de cereri, 1.107 diferite);
    se țin minte, pe emisiune, decontare și numărul scris exact (`str`, cu zerourile lui);
  - bisecția face aceiași pași: la fiecare mijloc, întrebarea e doar de ce parte a rădăcinii e. Valoarea
    scade cu rata, deci departe de rădăcina găsită în float (mai mult de `MARJA`) răspunsul e sigur fără
    puterile `Decimal`; aproape de ea, se calculează ca înainte. Rădăcina în float se abate cu cel mult
    ~1e-13 (erorile float, ~1e-15 relativ, împărțite la panta valorii), sub `MARJA` cu trei ordine.
Proba: ieșirea fiecărei comenzi care folosește randamentul (raportul, clasamentul, curba, durata, cele cinci
exerciții), identică byte cu byte cu cea dinainte.
"""
import functools
from datetime import date
from decimal import Decimal

from mymoneylab.dobanda import ZILE_AN, Emisiune, dobanda_acumulata, perioada

PRECIZIE = Decimal("1e-12")   # pe rata anuală, ca fracție
MARJA = 1e-10                 # sub ea, față de rădăcina în float, mijlocul bisecției se judecă în Decimal


def fluxuri(e: Emisiune, decontare: date) -> list[tuple[date, Decimal]]:
    """Plățile rămase cumpărătorului: (ziua, lei pe titlu)."""
    p = perioada(e, decontare)
    plati = [(zi, e.cupon_lei) for zi in e.cupoane() if zi > decontare]
    if p.fara_cupon:
        plati = plati[1:]
    zi, ultimul = plati[-1]
    plati[-1] = (zi, ultimul + e.nominal)
    return plati


def _valoare(plati, decontare: date, rata: Decimal) -> Decimal:
    return sum(suma / (1 + rata) ** (Decimal((zi - decontare).days) / ZILE_AN) for zi, suma in plati)


def _tinut_minte(f):
    """`f(e, numar, decontare)`, ținut minte pe numărul scris exact; și refuzul (ValueError), cu același text."""
    @functools.cache
    def calcul(e, numar, decontare):
        try:
            return f(e, Decimal(numar), decontare)
        except ValueError as ex:
            return ex

    @functools.wraps(f)
    def cu_memorie(e, numar, decontare):
        if not isinstance(numar, Decimal):
            raise TypeError("prețul se dă ca Decimal")
        r = calcul(e, str(numar), decontare)
        if isinstance(r, ValueError):
            raise ValueError(*r.args)
        return r
    return cu_memorie


@_tinut_minte
def pret_net(e: Emisiune, randament: Decimal, decontare: date) -> Decimal:
    """Prețul net (lei pe titlu) la care titlul aduce `randament` (%, ani compuși)."""
    plati = fluxuri(e, decontare)
    return _valoare(plati, decontare, randament / 100) - dobanda_acumulata(e, decontare)


def _radacina_float(plati, decontare: date, brut: float) -> float:
    """Rata la care valoarea, în float, dă prețul brut: aceeași bisecție, până la capătul preciziei float."""
    zile = [((zi - decontare).days / ZILE_AN, float(suma)) for zi, suma in plati]
    jos, sus = -0.5, 1.0
    for _ in range(80):
        mijloc = (jos + sus) / 2
        if sum(s / (1 + mijloc) ** t for t, s in zile) > brut:
            jos = mijloc
        else:
            sus = mijloc
    return (jos + sus) / 2


@_tinut_minte
def randament(e: Emisiune, pret: Decimal, decontare: date) -> Decimal:
    """Randamentul până la scadență, în % pe an, nerotunjit, la prețul net `pret` (lei pe titlu)."""
    brut = pret + dobanda_acumulata(e, decontare)
    plati = fluxuri(e, decontare)
    jos, sus = Decimal("-0.5"), Decimal(1)
    if not _valoare(plati, decontare, sus) <= brut <= _valoare(plati, decontare, jos):
        raise ValueError(f"{e.simbol}: la prețul {pret}, randamentul iese din [-50%, 100%]")
    radacina = _radacina_float(plati, decontare, float(brut))
    while sus - jos > PRECIZIE:
        mijloc = (jos + sus) / 2
        if abs(float(mijloc) - radacina) > MARJA:
            peste = float(mijloc) < radacina       # valoarea scade cu rata: sub rădăcină, e peste prețul brut
        else:
            peste = _valoare(plati, decontare, mijloc) > brut
        if peste:
            jos = mijloc
        else:
            sus = mijloc
    return (jos + sus) / 2 * 100
