"""Prețul obișnuit al firmei (etapa G, pasul 4; regula scrisă înaintea cifrelor în
un document de lucru privat, „Pasul 4: decizia autorului și regula”): prețul la care firma s-ar vinde la
nivelul ei obișnuit, adică la mediana pe 10 ani a P/E-ului și a P/BV-ului ei.

**Socoteala** (`valoare`): prețul de azi × mediana / raportul de azi, o dată cu P/E, o dată cu P/BV. Numai
informație: nu primește puncte, nu intră în scoruri, nu se scrie în jurnal (nu e un forecast nou: e partea a doua a
lui F5, spusă în lei).

**Pragul** (`MIN_ANI`): cel puțin 5 valori anuale în mediană; la P/E, numai anii cu profit; la P/BV, numai anii cu
averea netă pozitivă. Raportul de azi negativ (pierdere, avere netă negativă) nu dă preț.

**De unde.** Firmele cu fișă (`fundamental_scor.CIFRE`, BET-NG): mediana și raportul de azi ca la rândurile 14 și 15
(P/E și P/BV ca pe prima pagină; anii din `istoric`). Celelalte: anii din `exercitiu_valoare_actiuni.incarca_cifre`
(formularele MF, compania singură; băncile, situațiile individuale; DIGI, grupul), capitalizarea la sfârșitul anului
ca în strategia valorii (`exercitiu_valoare_actiuni.capitalizare`); raportul de azi pe aceeași bază: capitalizarea
bvb.ro de azi / cifra ultimului an citit.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

MIN_ANI = 5
ANI = range(2016, 2026)
PE, PBV = "P/E", "P/BV"


@dataclass(frozen=True)
class Valoare:
    fel: str                        # PE sau PBV
    pret: float                     # prețul de azi
    mediana: float | None
    ani: tuple                      # ((an, raportul), …) din mediană
    toti_anii: int                  # câți ani citiți, cu sau fără raport
    azi: float | None               # raportul de azi
    azi_ce: str                     # cum s-a socotit raportul de azi
    valoare: float | None           # prețul obișnuit; None, cu `motiv`
    motiv: str = ""

    @property
    def fata_de_azi(self) -> float | None:
        """Cu cât e prețul obișnuit față de cel de azi, %."""
        return None if self.valoare is None else (self.valoare / self.pret - 1) * 100


def mediana(xs) -> float:
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def valoare(fel: str, pret: float, ani: list, toti_anii: int, azi: float | None, azi_ce: str) -> Valoare:
    """`ani`: [(an, raportul)], numai cei cu raport pozitiv; `azi`: raportul de azi (None sau ≤ 0: fără preț)."""
    ani = tuple(sorted(ani))
    med = mediana([x for _, x in ani]) if ani else None
    baza = "anii cu profit" if fel == PE else "anii cu averea netă pozitivă"
    if len(ani) < MIN_ANI:
        motiv = f"prea puțini ani: {len(ani)} ({baza}, din {toti_anii} citiți), pragul e {MIN_ANI}"
    elif azi is None or azi <= 0:
        motiv = ("azi pe pierdere: P/E-ul de azi nu există" if fel == PE else
                 "azi cu averea netă negativă: P/BV-ul de azi nu există")
    else:
        return Valoare(fel, pret, med, ani, toti_anii, azi, azi_ce, pret * med / azi)
    return Valoare(fel, pret, med, ani, toti_anii, azi, azi_ce, None, motiv)


def _pret(simbol: str, zile: list | None = None) -> tuple:
    """(ultimul preț de închidere, ziua lui)."""
    from mymoneylab import istoric_actiuni
    zz = istoric_actiuni.citeste(simbol) if zile is None else zile
    z = next(x for x in reversed(zz) if x.inchidere)
    return float(z.inchidere), z.data


def din_fisa(simbol: str, pret: float, intrari=None) -> tuple:
    """(P/E, P/BV) pe o firmă cu fișă: aceleași cifre ca rândurile 14 și 15."""
    from mymoneylab import fundamental_scor as f
    c = f.CIFRE[simbol]
    i = intrari or f.la_zi(simbol)
    ist = f.istoric(c) if "istoric" in c else []
    pe = [(a, x) for a, x, _ in ist if x > 0]
    pb = [(a, x) for a, _, x in ist if x > 0]
    return (valoare(PE, pret, pe, len(ist), i.pe, i.pe_ce), valoare(PBV, pret, pb, len(ist), i.pbv, i.pe_ce))


def din_anuale(simbol: str, pret: float, cifre: dict, zile: list, numere: dict, preturi: dict,
               cap_azi: float | None, cap_ce: str) -> tuple:
    """(P/E, P/BV) pe o firmă fără fișă, din cifrele anuale (`cifre`: (simbol, an) → Cifre)."""
    from mymoneylab import exercitiu_valoare_actiuni as e
    anii = [a for a in ANI if (simbol, a) in cifre]
    pe, pb = [], []
    for a in anii:
        cap = e.capitalizare(zile, numere, simbol, date(a, 12, 31), preturi)
        x, y = e.masura(PE, cap, cifre[(simbol, a)]), e.masura(PBV, cap, cifre[(simbol, a)])
        pe += [(a, float(x))] if x is not None else []
        pb += [(a, float(y))] if y is not None else []
    if not anii or cap_azi is None:
        lipsa = "niciun an citit" if not anii else "fără capitalizarea bvb.ro de azi"
        return (valoare(PE, pret, pe, len(anii), None, lipsa), valoare(PBV, pret, pb, len(anii), None, lipsa))
    u = cifre[(simbol, anii[-1])]
    profit, avere = float(u.profit) / 1e6, float(u.capitaluri) / 1e6
    ce = lambda cifra, x: (f"{cap_ce}: {_mil(cap_azi)} mil. lei / {cifra} {anii[-1]} {_mil(x)} mil. lei "
                           f"(aceeași bază ca istoria)")
    return (valoare(PE, pret, pe, len(anii), cap_azi / profit if profit else None, ce("profitul", profit)),
            valoare(PBV, pret, pb, len(anii), cap_azi / avere if avere else None, ce("averea netă", avere)))


def _mil(x: float) -> str:
    return f"{x:,.1f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def pentru(simbol: str, cifre: dict | None = None, numere: dict | None = None, preturi: dict | None = None,
           bvb: tuple | None = None) -> dict:
    """{"pret", "zi", "pe": Valoare, "pbv": Valoare, "din": "fișa" sau „cifrele anuale”} pe o firmă."""
    from mymoneylab import fundamental_scor as f, istoric_actiuni
    s = simbol.upper()
    zile = istoric_actiuni.citeste(s)
    pret, zi = _pret(s, zile)
    if s in f.CIFRE:
        pe, pb = din_fisa(s, pret)
        return {"pret": pret, "zi": zi, "pe": pe, "pbv": pb, "din": "fișa"}
    from mymoneylab import exercitiu_valoare_actiuni as e, indicatori_bvb, numar_actiuni
    cifre = e.incarca_cifre() if cifre is None else cifre
    numere = numar_actiuni.incarca() if numere is None else numere
    preturi = numar_actiuni.preturi() if preturi is None else preturi
    citit, ind = indicatori_bvb.incarca() if bvb is None else bvb
    b = ind.get(s)
    cap = float(b.capitalizare) / 1e6 if b is not None and b.capitalizare else None
    pe, pb = din_anuale(s, pret, cifre, zile, numere, preturi, cap, f"capitalizarea bvb.ro din {citit[:10]}")
    return {"pret": pret, "zi": zi, "pe": pe, "pbv": pb, "din": "cifrele anuale"}


def main(argv) -> int:
    """`py -m mymoneylab.valoarea_corecta`: prețul obișnuit pe cele 33, în terminal."""
    from mymoneylab import exercitiu_valoare_actiuni as e, indicatori_bvb, istoria_firmei, numar_actiuni
    cifre, numere, preturi, bvb = e.incarca_cifre(), numar_actiuni.incarca(), numar_actiuni.preturi(), indicatori_bvb.incarca()
    for s in istoria_firmei.universul():
        d = pentru(s, cifre, numere, preturi, bvb)
        rr = []
        for v in (d["pe"], d["pbv"]):
            rr.append(f"{v.fel} {v.valoare:.2f} ({v.fata_de_azi:+.0f}%; med {v.mediana:.2f} pe {len(v.ani)} ani, azi "
                      f"{v.azi:.2f})" if v.valoare is not None else f"{v.fel} —: {v.motiv}")
        print(f"{s:9s} {d['din']:15s} preț {d['pret']:.4g} | " + " | ".join(rr))
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
