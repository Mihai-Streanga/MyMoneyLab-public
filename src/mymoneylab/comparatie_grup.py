"""Măsura comparației în grup (etapa F, pasul 5; decizia din 18.11.2026, din studiul Qlib, „scrisă de noi”;
`docs/Jurnal-forecast.md`, „Comun” la planurile F1–F4, și T4).

**Ce înseamnă**, în cuvinte obișnuite: la fiecare dată scrisă în jurnal (`jurnal_grup`), firmele au fost puse în
ordine după o regulă (F1, F4, T4, F5). După 6 și 12 luni (3 și 6 la T4) se întreabă două lucruri:
  - **cât de asemănătoare e ordinea regulii cu ordinea câștigului de după** (corelația de rang, de la −1, ordine
    întoarsă, prin 0, nicio legătură, la +1, aceeași ordine; Spearman: corelația dintre ranguri, cu egalitățile pe
    media locurilor);
  - **cât au câștigat firmele din treimea de sus față de cele din treimea de jos** (diferența câștigurilor medii, în
    puncte procentuale).
Câștigul e cel net, cu comisioanele (`jurnal_forecast.net`), pe suma de 15.000 de lei.

**Rezumatul** pe o regulă și un orizont: câte date s-au judecat, media corelațiilor, câte au ieșit pe plus, media
diferențelor. Reperul: zero. **Verdictul** se poate da abia după 24 de date judecate (la 6 luni pe F1, F4, F5; la 3 luni
pe T4), deci nu înainte de 2028; până atunci, cifrele sunt informație. Ce prag înseamnă „a trecut” nu e scris în plan:
îl hotărăște autorul înaintea primului verdict; aici nu se inventează.

**Ce nu acoperă:** scrierile lunare se suprapun (la 12 luni, 12 scrieri împart aceleași luni), deci datele nu sunt
independente; la 13–25 de firme, corelația unei date se mișcă din întâmplare cu ±0,2.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from mymoneylab.jurnal_forecast import _luni_inapoi, rang_procentual

MIN_DATE = 24
ORIZONTURI = {"F1": (6, 12), "F4": (6, 12), "F5": (6, 12), "F6": (6, 12), "T4": (3, 6),   # primul: cel al verdictului
              "F5-fond": (12, 6)}   # fondurile BET-FI: 12 luni, ca în proba pe istoric (planul BET-FI, secțiunea 4)
MIN_FIRME = 3


def corelatie_rang(scor: dict, castig: dict) -> float | None:
    """Corelația de rang (Spearman) pe firmele care au amândouă cifrele; None sub `MIN_FIRME` sau fără variație."""
    ss = [s for s in scor if scor[s] is not None and castig.get(s) is not None]
    if len(ss) < MIN_FIRME:
        return None
    a, b = rang_procentual({s: scor[s] for s in ss}), rang_procentual({s: castig[s] for s in ss})
    ma, mb = sum(a.values()) / len(ss), sum(b.values()) / len(ss)
    cov = sum((a[s] - ma) * (b[s] - mb) for s in ss)
    va, vb = sum((a[s] - ma) ** 2 for s in ss), sum((b[s] - mb) ** 2 for s in ss)
    return None if not va or not vb else cov / (va * vb) ** 0.5


def sus_minus_jos(treime: dict, castig: dict) -> float | None:
    """Câștigul mediu al treimii de sus (2) − al celei de jos (0); None dacă una e goală."""
    sus = [castig[s] for s, t in treime.items() if t == 2 and castig.get(s) is not None]
    jos = [castig[s] for s, t in treime.items() if t == 0 and castig.get(s) is not None]
    return None if not sus or not jos else sum(sus) / len(sus) - sum(jos) / len(jos)


@dataclass(frozen=True)
class Data:
    scris: date
    firme: int
    corelatie: float | None
    sus_jos: float | None


@dataclass(frozen=True)
class Rezumat:
    forecast: str
    grup: str
    luni: int
    scrise: int                 # date scrise în jurnal
    judecate: int               # date cu orizontul încheiat și cu corelație
    corelatie: float | None     # media pe date
    pe_plus: int                # câte date cu corelație peste zero
    sus_jos: float | None       # media diferențelor
    poate_judeca: bool          # cel puțin `MIN_DATE` judecate, pe orizontul verdictului


def judeca(randuri: list[dict], forecast: str, grup: str, luni: int, castig, azi: date) -> list[Data]:
    """Pe fiecare dată scrisă a grupului, cu orizontul încheiat până la `azi`: `castig(simbol, zi, luni)` → câștigul
    net sau None. Firmele fără loc (greu de vândut la F5, fără cifre) nu intră."""
    pe_zi: dict = {}
    for r in randuri:
        if r["grup"] == grup and "scor" in r.get(forecast, {}):
            pe_zi.setdefault(date.fromisoformat(r["scris"]), []).append(r)
    rez = []
    for z in sorted(pe_zi):
        if _luni_inapoi(z, -luni) > azi:
            continue
        rr = pe_zi[z]
        cs = {r["simbol"]: castig(r["simbol"], z, luni) for r in rr}
        rez.append(Data(z, sum(v is not None for v in cs.values()),
                        corelatie_rang({r["simbol"]: r[forecast]["scor"] for r in rr}, cs),
                        sus_minus_jos({r["simbol"]: r[forecast]["treime"] for r in rr}, cs)))
    return rez


def rezuma(randuri: list[dict], forecast: str, grup: str, luni: int, castig, azi: date) -> Rezumat:
    scrise = len({r["scris"] for r in randuri if r["grup"] == grup and "scor" in r.get(forecast, {})})
    dd = [x for x in judeca(randuri, forecast, grup, luni, castig, azi) if x.corelatie is not None]
    sj = [x.sus_jos for x in dd if x.sus_jos is not None]
    return Rezumat(forecast, grup, luni, scrise, len(dd),
                   sum(x.corelatie for x in dd) / len(dd) if dd else None, sum(x.corelatie > 0 for x in dd),
                   sum(sj) / len(sj) if sj else None,
                   luni == ORIZONTURI[forecast][0] and len(dd) >= MIN_DATE)


def castig_din(d: dict):
    """`castig(simbol, zi, luni)` pe datele jurnalului (`jurnal_forecast.incarca_tot()`): câștigul net cu comisioanele."""
    from mymoneylab import jurnal_forecast as jf

    def castig(s, z, luni):
        if s not in d["serii"]:
            return None
        return jf.net(d["serii"][s], d["profiluri"][s], z, luni, d["curs"](z), d["azi"])
    return castig


def _v(x: float, z: int) -> str:
    return f"{x:+.{z}f}".replace(".", ",").replace("-", "−")


def _ro(z: date) -> str:
    return f"{z:%d.%m.%Y}"


def stare(forecast: str, plan: str = "docs/Jurnal-forecast.md", randuri: list[dict] | None = None,
          azi: date | None = None, castig=None) -> str:
    """Starea jurnalului pe pagina „Forecast”, în cuvinte: câte date s-au scris, când vin primele rezultate și, după
    ele, cifrele, ca informație până la `MIN_DATE`. Datele de preț se încarcă numai când e ceva de judecat."""
    from mymoneylab import jurnal_grup
    randuri = jurnal_grup.citeste() if randuri is None else randuri
    azi = azi or date.today()
    zile = sorted({date.fromisoformat(r["scris"]) for r in randuri if "scor" in r.get(forecast, {})})
    if not zile:
        return f"neînceput: planul scris ({plan}); prima scriere pe 30.11.2026, la sfârșitul lunii, odată cu jurnalul"
    luni = ORIZONTURI[forecast]
    primul = _luni_inapoi(zile[0], -luni[0])
    grupuri = sorted({r["grup"] for r in randuri if "scor" in r.get(forecast, {})})
    t = (("o scriere" if len(zile) == 1 else f"{len(zile)} scrieri") + f" ({', '.join(grupuri)}), ultima "
         f"{_ro(zile[-1])}; ")
    if primul > azi:
        return t + f"nejudecat încă (primele rezultate după {_ro(primul)}, la {luni[0]} luni)"
    if castig is None:
        from mymoneylab import jurnal_forecast
        castig = castig_din(jurnal_forecast.incarca_tot())
    pp = []
    for g in grupuri:
        for l in luni:
            r = rezuma(randuri, forecast, g, l, castig, azi)
            if r.judecate:
                pp.append(f"{g}, la {l} luni: {r.judecate} judecate, corelația medie {_v(r.corelatie, 2)} "
                          f"({r.pe_plus} pe plus)" + (f", sus − jos {_v(r.sus_jos * 100, 1)} puncte"
                                                      if r.sus_jos is not None else ""))
    return t + ("; ".join(pp) or "nicio dată judecată încă") + f"; informație până la {MIN_DATE} de date judecate"
