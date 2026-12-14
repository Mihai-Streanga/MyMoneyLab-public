"""Graficul prețului unei emisiuni, desenat din Python ca SVG (B30, auditul din 11.11.2026; `SPEC.md`, „Forma”:
graficele desenate din Python, fără biblioteci).

Pe fiecare zi cu tranzacții pe REGT (`istoric_lipit`, până la ziua raportului): linia leagă prețurile de închidere,
iar bara verticală a zilei merge de la minimul la maximul ei. Linia punctată e 100, prețul la care statul
răscumpără titlul la scadență. Axa de jos e timpul, cu prima și ultima zi; zilele fără tranzacții nu au punct
(linia trece peste ele). Axa din stânga: prețul, de la cel mai mic minim la cel mai mare maxim, cu 100 inclus;
etichetele: 100, minimul și maximul, fără cele care s-ar suprapune.

Desenul e numai o privire de ansamblu: cifrele, cu formula lor, sunt în raport, sub grafic.
"""
from datetime import date
from decimal import Decimal
from html import escape

from mymoneylab.forma import zi_ro

LATIME, INALTIME = 900, 260
STANGA, DREAPTA, SUS, JOS = 64, 16, 14, 34     # marginile, în px
NOMINAL = Decimal(100)


def _pret(x: Decimal) -> str:
    return f"{x:.2f}".replace(".", ",")


def _titluri(n: int) -> str:
    """„1 titlu”, „19 titluri”, „20 de titluri”."""
    m = f"{n:,}".replace(",", ".")
    return "1 titlu" if n == 1 else f"{m} de titluri" if n % 100 >= 20 or (n and n % 100 == 0) else f"{m} titluri"


def svg(zile, titlu: str = "") -> str:
    """`zile`: zilele REGT ale emisiunii (`istoric_bvb.Zi`), în orice ordine. Fără zile, șir gol."""
    zile = sorted(zile, key=lambda z: z.zi)
    if not zile:
        return ""
    jos_ = min(min(z.minim for z in zile), NOMINAL)
    sus_ = max(max(z.maxim for z in zile), NOMINAL)
    if sus_ == jos_:
        jos_, sus_ = jos_ - 1, sus_ + 1
    marja = (sus_ - jos_) / 20
    jos_, sus_ = jos_ - marja, sus_ + marja
    prima, ultima = zile[0].zi, zile[-1].zi
    zile_total = max((ultima - prima).days, 1)
    lat, inalt = LATIME - STANGA - DREAPTA, INALTIME - SUS - JOS

    def x(d: date) -> float:
        return STANGA + lat * ((d - prima).days / zile_total if len(zile) > 1 else 0.5)

    def y(p: Decimal) -> float:
        return SUS + inalt * float((sus_ - p) / (sus_ - jos_))

    bare = "".join(f'<line x1="{x(z.zi):.1f}" y1="{y(z.maxim):.1f}" x2="{x(z.zi):.1f}" y2="{y(z.minim):.1f}"/>'
                   for z in zile)
    linie = " ".join(f"{x(z.zi):.1f},{y(z.inchidere):.1f}" for z in zile)
    puncte = "".join(f'<circle cx="{x(z.zi):.1f}" cy="{y(z.inchidere):.1f}" r="2">'
                     f'<title>{zi_ro(z.zi)}: închiderea {_pret(z.inchidere)}, minimul {_pret(z.minim)}, '
                     f'maximul {_pret(z.maxim)}, {_titluri(z.volum)}</title></circle>' for z in zile)
    repere = []                                 # 100, apoi cel mai mic minim și cel mai mare maxim, fără suprapuneri
    for p in (NOMINAL, min(z.minim for z in zile), max(z.maxim for z in zile)):
        if all(abs(y(p) - y(q)) >= 12 for q in repere):
            repere.append(p)
    axa_y = "".join(f'<text x="{STANGA - 6}" y="{y(p) + 4:.1f}" text-anchor="end">{_pret(p)}</text>' for p in repere)
    axa_x = (f'<text x="{STANGA}" y="{INALTIME - 12}" text-anchor="start">{zi_ro(prima)}</text>'
             f'<text x="{LATIME - DREAPTA}" y="{INALTIME - 12}" text-anchor="end">{zi_ro(ultima)}</text>')
    return (f'<svg class="grafic" viewBox="0 0 {LATIME} {INALTIME}" width="{LATIME}" height="{INALTIME}" role="img" '
            f'aria-label="{escape(titlu or "Prețul")}" font-size="12" font-family="sans-serif">'
            f'<rect x="{STANGA}" y="{SUS}" width="{lat}" height="{inalt}" fill="none" stroke="#ccc"/>'
            f'<line x1="{STANGA}" y1="{y(NOMINAL):.1f}" x2="{LATIME - DREAPTA}" y2="{y(NOMINAL):.1f}" '
            f'stroke="#888" stroke-dasharray="4 4"/>'
            f'<g stroke="#9bb" stroke-width="2">{bare}</g>'
            f'<polyline points="{linie}" fill="none" stroke="#246" stroke-width="1.5"/>'
            f'<g fill="#246">{puncte}</g>{axa_y}{axa_x}</svg>')


def legenda(zile) -> str:
    """Textul de sub grafic: ce arată, în cuvinte, și de unde vin cifrele."""
    zile = sorted(zile, key=lambda z: z.zi)
    if not zile:
        return ""
    n = len(zile)
    zile_text = f"{n} de zile" if n % 100 >= 20 or n % 100 == 0 else ("o zi" if n == 1 else f"{n} zile")
    return (f"Prețul, în {zile_text} cu tranzacții pe REGT, {zi_ro(zile[0].zi)} – "
            f"{zi_ro(zile[-1].zi)}: linia leagă prețurile de închidere, bara fiecărei zile merge de la minimul la "
            f"maximul ei; linia punctată e 100, prețul primit la scadență. Sursa: istoricul BVB al emisiunii. "
            f"Cu mouse-ul pe un punct: cifrele zilei.")
