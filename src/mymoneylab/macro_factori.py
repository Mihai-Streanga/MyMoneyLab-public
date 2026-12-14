"""Cât contează fiecare factor al scorului macro (pasul 4 al analizei macro, ideea 1; autorul, „da”, 19.11.2026).

**Ce înseamnă.** Pe trecut, pentru fiecare rând al scorului care are serie pe ani: cât din mișcarea BET merge împreună
cu mișcarea factorului (în aceeași perioadă) și dacă mișcarea factorului de ieri spune ceva despre BET-ul de mâine
(perioada următoare). **Numai descriere**: ponderile scorului nu se schimbă (probele scorului, închise,
un document de lucru privat).

**Măsura**: corelația (Pearson) între mișcarea factorului și randamentul BET, de la −1 la +1; pătratul ei, în procente,
e partea din mișcarea BET care „se potrivește” cu factorul. Alături, corelația de rang (Spearman), care nu se lasă dusă
de câteva zile extreme. **Pragul de zgomot**: 2/√n — sub el, o corelație poate ieși și din întâmplare (aproximativ, la
5%); peste el, se spune dacă merge în sensul regulii din scor (`Factor.sens`) sau invers.

**Ritmurile**:
- **pe luni**, toate cele 9 rânduri cu serie (`scor_final.MACRO`): randamentul BET pe lună (ultima închidere a lunii
  față de a lunii dinainte) și mișcarea factorului pe aceeași lună (dobânzile, inflația, VIX-ul, PIB-ul: în puncte;
  S&P 500, Brent: în %; cursul: câștigul leului, în %). **Inflația și PIB-ul se pun pe luna în care se află**, nu pe
  luna la care se referă: inflația lunii L, în luna L+1 (Eurostat și INS o dau la jumătatea lunii); PIB-ul
  trimestrului, în a doua lună după el (estimarea-semnal INS, ~45 de zile). „Luna următoare” = BET în luna de după;
- **pe zile**, S&P 500, Brent, VIX și cursul: mișcarea între două ședințe BVB la rând. Bursa americană se închide
  după BVB, deci „aceeași zi” la S&P și VIX prinde și ore de după închiderea BVB; „ziua următoare” e cea curată;
- la rândurile judecate pe nivel (VIX, PIB: `NIVEL` în scor), și **nivelul** de la sfârșitul lunii față de BET-ul
  lunii următoare.

**Ce nu acoperă**: cele 6 rânduri fără serie pe ani (deficitul, ratingul, CDS-ul, PNRR-ul, gazele TTF, FTSE/MSCI/OCDE);
dobânzile se mișcă rar (câte luni cu mișcare, la vedere: sub 10, „puține cazuri”); S&P fără scăderea inflației
americane (o mutare aproape constantă, care nu schimbă corelația); BET fără dividende (`bet-indici.json`, bvb.ro); o
corelație nu spune ce o cauzează. Perioada: cât au în comun BET și seria (BET din noiembrie 2016).

**Proba de robustețe**: aceleași măsuri pe luni, fără 2020 (criza COVID, cele mai mari mișcări din perioadă).

`py -m mymoneylab.macro_factori`: tabelul, apoi tabelul fără 2020.
"""
from __future__ import annotations

import bisect
import functools
import math
import statistics
import sys
from dataclasses import dataclass
from datetime import date

from mymoneylab import macro_scor as m

PUTINE = 10             # sub atâtea luni cu mișcare, „puține cazuri”
ZILNIC = ("sp500", "brent", "vix", "curs")
PROCENT = ("sp500", "brent", "curs")


@dataclass(frozen=True)
class Masura:
    ce: str
    ritm: str           # „lunar”, „zilnic”, „lunar, nivelul”
    n: int
    cu_miscare: int     # câte perioade factorul s-a mișcat
    r: float | None     # aceeași perioadă
    r_rang: float | None
    r_urm: float | None  # perioada următoare
    sens: int
    r_urm_rang: float | None = None
    fara: str = ""      # anul scos (lunar): „2020”, ca să se vadă cât atârnă de un an extrem

    @property
    def prag(self) -> float:
        return 2 / math.sqrt(self.n) if self.n else float("inf")

    def citire(self, r: float | None) -> str:
        if r is None:
            return "nu se aplică" if self.ritm.endswith("nivelul") else "prea puține date"
        if abs(r) < self.prag:
            return "nu se deosebește de zgomot"
        return "în sensul regulii" if (r > 0) == (self.sens > 0) else "invers decât regula"


def _corel(x: list, y: list, rang: bool = False) -> float | None:
    if len(x) < 3 or len(set(x)) < 2 or len(set(y)) < 2:
        return None
    return statistics.correlation(x, y, method="ranked" if rang else "linear")


def _luna(z: date) -> str:
    return f"{z.year:04d}-{z.month:02d}"


def _luna_plus(luna: str, k: int) -> str:
    a, l = int(luna[:4]), int(luna[5:7]) - 1 + k
    return f"{a + l // 12:04d}-{l % 12 + 1:02d}"


def la_zi(serie: dict, zi: str):
    """Ultima valoare de la sau dinainte de zi (o serie pe zile sau pe zilele de schimbare)."""
    chei = list(serie)
    i = bisect.bisect_right(chei, zi)
    return serie[chei[i - 1]] if i else None


def bet_pe_luni(bet: dict) -> dict:
    """Luna → randamentul BET (%), ultima închidere a lunii față de a lunii dinainte."""
    ultima = {}
    for z in sorted(bet):
        ultima[_luna(z)] = bet[z]
    luni = sorted(ultima)
    return {l: (ultima[l] / ultima[p] - 1) * 100 for p, l in zip(luni, luni[1:])}


def _miscare(k: str, inainte: float, acum: float) -> float:
    if k == "curs":                     # lei pe euro: câștigul leului
        return (inainte / acum - 1) * 100
    if k in PROCENT:
        return (acum / inainte - 1) * 100
    return acum - inainte


def factor_pe_luni(k: str, serie: dict, luni: list) -> tuple[dict, dict]:
    """(luna în care se află → mișcarea, luna → nivelul de la sfârșitul ei)."""
    if k == "inflatie":
        chei = sorted(serie)
        return ({_luna_plus(b, 1): serie[b] - serie[a] for a, b in zip(chei, chei[1:])},
                {_luna_plus(c, 1): serie[c] for c in chei})
    if k == "pib":
        chei = sorted(serie)
        def afla(c):                    # „2026-T3” → „2026-11”
            return _luna_plus(f"{c[:4]}-{int(c[-1]) * 3:02d}", 2)
        return ({afla(b): serie[b] - serie[a] for a, b in zip(chei, chei[1:])}, {afla(c): serie[c] for c in chei})
    nivel = {}
    for l in luni:
        v = la_zi(serie, _luna_plus(l, 1) + "-00")      # ultima valoare din luna l
        if v is not None:
            nivel[l] = v
    ll = sorted(nivel)
    return {b: _miscare(k, nivel[a], nivel[b]) for a, b in zip(ll, ll[1:])}, nivel


def _fara(luni, fara: str, pas: int = 0) -> list:
    return [l for l in luni if not fara or not (l.startswith(fara) or _luna_plus(l, pas).startswith(fara))]


def lunar(ce: str, k: str, serie: dict, bet_luni: dict, sens: int, fara: str = "") -> Masura:
    mis, _ = factor_pe_luni(k, serie, sorted(bet_luni))
    luni = _fara([l for l in sorted(mis) if l in bet_luni], fara)
    x, y = [mis[l] for l in luni], [bet_luni[l] for l in luni]
    urm = _fara([l for l in luni if _luna_plus(l, 1) in bet_luni], fara, 1)
    xu, yu = [mis[l] for l in urm], [bet_luni[_luna_plus(l, 1)] for l in urm]
    return Masura(ce, "lunar", len(luni), sum(1 for v in x if abs(v) > 1e-9), _corel(x, y), _corel(x, y, True),
                  _corel(xu, yu), sens, _corel(xu, yu, True), fara)


def nivel_lunar(ce: str, k: str, serie: dict, bet_luni: dict, sens: int, fara: str = "") -> Masura:
    _, niv = factor_pe_luni(k, serie, sorted(bet_luni))
    luni = _fara([l for l in sorted(niv) if _luna_plus(l, 1) in bet_luni], fara, 1)
    x, y = [niv[l] for l in luni], [bet_luni[_luna_plus(l, 1)] for l in luni]
    return Masura(ce, "lunar, nivelul", len(luni), len(luni), None, None, _corel(x, y), sens, _corel(x, y, True),
                  fara)


def zilnic(ce: str, k: str, serie: dict, bet: dict, sens: int) -> Masura:
    zile = sorted(bet)
    v = [la_zi(serie, z.isoformat()) for z in zile]
    f, b = [], []
    for i in range(1, len(zile)):
        if v[i] is None or v[i - 1] is None:
            f.append(None)
        else:
            f.append(_miscare(k, v[i - 1], v[i]))
        b.append((bet[zile[i]] / bet[zile[i - 1]] - 1) * 100)
    ii = [i for i in range(len(f)) if f[i] is not None]
    x, y = [f[i] for i in ii], [b[i] for i in ii]
    jj = [i for i in range(len(f) - 1) if f[i] is not None]
    xu, yu = [f[i] for i in jj], [b[i + 1] for i in jj]
    return Masura(ce, "zilnic", len(ii), sum(1 for t in x if abs(t) > 1e-12), _corel(x, y), _corel(x, y, True),
                  _corel(xu, yu), sens, _corel(xu, yu, True))


def curs_pe_zile(curs, zile) -> dict:
    """Ziua (ISO) → lei pe euro, pe zilele cu curs publicat (`curs_bnr.Cursuri`)."""
    from mymoneylab import curs_bnr
    rez = {}
    for z in sorted(d for d in curs.zile if zile[0] <= d <= zile[-1]):
        rez[z.isoformat()] = float(curs.curs("EUR", z, curs_bnr.IN_ZIUA).valoare)
    return rez


def masoara(serii: dict, bet: dict, factori=None, fara: str = "") -> list[Masura]:
    """Toate rândurile cu serie; cu `fara` (un an), numai pe luni, fără perechile care ating anul acela."""
    from mymoneylab import scor_final as sf
    bl = bet_pe_luni(bet)
    rez = []
    for f in (m.FACTORI if factori is None else factori):
        k = sf.MACRO.get(f.ce)
        if k is None or k not in serii:
            continue
        s = serii[k]
        rez.append(lunar(f.ce, k, s, bl, f.sens, fara))
        if k in ZILNIC and not fara:
            rez.append(zilnic(f.ce, k, s, bet, f.sens))
        if f.fel == m.NIVEL:
            rez.append(nivel_lunar(f.ce, k, s, bl, f.sens, fara))
    return rez


@dataclass(frozen=True)
class PeTitlu:
    """Un rând al scorului, pe luni: cât merge BET și cât merge titlul cu factorul (planul macro, pasul 7: proba pe
    TGN; titlul, cu dividendele reinvestite, ca dividendul să nu pară scădere)."""
    ce: str
    bet: Masura
    titlu: Masura
    titlu_fara_2020: Masura


def date_masurare() -> tuple[dict, dict]:
    """(seriile macro, cu cursul pe zilele BET; BET pe zile) — aceleași ca în `main`."""
    from mymoneylab import curs_bnr, serii_macro, tehnic
    bet = tehnic.bet_zilnic()
    serii = dict(serii_macro.incarca())
    serii["curs"] = curs_pe_zile(curs_bnr.incarca(), sorted(bet))
    return serii, bet


@functools.lru_cache(maxsize=8)
def pe_titlu(simbol: str, zi: date) -> tuple[PeTitlu, ...]:
    """Măsurile pe luni, BET lângă titlu, pe perioada BET (`zi` ține memoria o zi: seriile se schimbă seara)."""
    from mymoneylab import tehnic
    serii, bet = date_masurare()
    z0, z1 = min(bet), max(bet)
    s = tehnic.serie(simbol)
    titlu = {z: v for z, v in zip(s.zile, s.tr) if z0 <= z <= z1}
    luni = lambda mm: [x for x in mm if x.ritm == "lunar"]
    a, b, c = luni(masoara(serii, bet)), luni(masoara(serii, titlu)), luni(masoara(serii, titlu, fara="2020"))
    return tuple(PeTitlu(x.ce, x, y, w) for x, y, w in zip(a, b, c))


def _nr(r: float | None) -> str:
    return "—" if r is None else f"{r:+.2f}".replace(".", ",").replace("-", "−")


def tabel(mm: list[Masura]) -> list[str]:
    rr = ["| rândul | ritmul | n | cu mișcare | aceeași perioadă | % din mișcarea BET | de rang | perioada următoare "
          "| de rang, următoare | prag 2/√n |", "|---|---|---|---|---|---|---|---|---|---|"]
    for x in mm:
        putine = " (puține cazuri)" if x.ritm == "lunar" and x.cu_miscare < PUTINE else ""
        pct = "—" if x.r is None else f"{x.r * x.r * 100:.1f}".replace(".", ",")
        ritm = x.ritm + (f", fără {x.fara}" if x.fara else "")
        prag = f"{x.prag:.2f}".replace(".", ",")
        rr.append(f"| {x.ce} | {ritm} | {x.n} | {x.cu_miscare}{putine} | {_nr(x.r)}: {x.citire(x.r)} | {pct} | "
                  f"{_nr(x.r_rang)} | {_nr(x.r_urm)}: {x.citire(x.r_urm)} | {_nr(x.r_urm_rang)} | {prag} |")
    return rr


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from mymoneylab import curs_bnr, serii_macro, tehnic
    bet = tehnic.bet_zilnic()
    zile = sorted(bet)
    serii = dict(serii_macro.incarca())
    serii["curs"] = curs_pe_zile(curs_bnr.incarca(), zile)
    print(f"BET (bvb.ro, bet-indici.json): {zile[0]:%d.%m.%Y} – {zile[-1]:%d.%m.%Y}, {len(zile)} ședințe")
    print("\n".join(tabel(masoara(serii, bet))))
    print("\nFără 2020 (criza COVID), numai pe luni:")
    print("\n".join(tabel(masoara(serii, bet, fara="2020"))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
